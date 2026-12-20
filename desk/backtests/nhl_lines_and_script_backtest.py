# NHL step 2 backtest (Claude, Dec 20): SOG hit chance for any line (Poisson vs negative binomial),
# and game script (projected trailing teams shoot more?). Uses the no-PP feature set from
# nhl_pp_sog_backtest.py (PP added nothing there), so it needs only player box scores.
# Usage: python3 nhl_lines_and_script_backtest.py <data dir> <out dir>
import pandas as pd, numpy as np, sys, json
from sklearn.ensemble import HistGradientBoostingRegressor as H
from scipy.stats import poisson, nbinom
D,O=sys.argv[1],sys.argv[2]
def load(box,tag):
    raw=pd.read_parquet(f'{D}/{box}'); raw['game_id']=raw.game_id.astype('int64')
    raw=raw[raw.game_id.astype(str).str[4:6]=='02']
    # team goals = sum of skater goals (file has no goalie rows; misses rare own goals, excludes shootouts)
    gk=raw[raw.position!='G'].groupby(['game_id','team_abbrev']).goals.sum().rename('gf').reset_index()
    tg=gk.merge(gk,on='game_id'); tg=tg[tg.team_abbrev_x!=tg.team_abbrev_y].rename(columns={'team_abbrev_x':'team_abbrev','team_abbrev_y':'opp','gf_x':'gf','gf_y':'ga'})
    dates=raw[['game_id','game_date','team_abbrev','home_away']].drop_duplicates(['game_id','team_abbrev'])
    tg=tg.merge(dates,on=['game_id','team_abbrev']).sort_values(['team_abbrev','game_date','game_id'])
    tg['gd']=tg.gf-tg.ga
    tg['gd_prior']=tg.groupby('team_abbrev').gd.transform(lambda s:s.shift().expanding().mean())
    tg['gp_prior']=tg.groupby('team_abbrev').cumcount()
    o=tg[['game_id','team_abbrev','gd_prior']].rename(columns={'team_abbrev':'opp','gd_prior':'opp_gd_prior'})
    tg=tg.merge(o,on=['game_id','opp'])
    tg['proj_gd']=tg.gd_prior-tg.opp_gd_prior+np.where(tg.home_away=='home',0.2,-0.2)
    b=raw[raw.position!='G'].copy(); b['player_id']=b.player_id.astype('int64')
    t=b.toi.fillna('0:00').str.split(':',expand=True).astype(float); b['toi_m']=t[0]+t[1]/60
    b=b[b.toi_m>0]; b['sog']=b.shots_on_goal.astype(float); b=b[b.sog.notna()]
    b=b.merge(tg[['game_id','team_abbrev','opp','proj_gd','gp_prior']],on=['game_id','team_abbrev'])
    g=b.groupby(['game_id','team_abbrev','game_date']).sog.sum().reset_index()
    opp=g.merge(g,on='game_id',suffixes=('','_o')); opp=opp[opp.team_abbrev!=opp.team_abbrev_o]
    opp=opp.rename(columns={'team_abbrev':'def_team','sog_o':'sa'})[['game_id','game_date','def_team','sa']].sort_values('game_date')
    opp['opp_sa_sea']=opp.groupby('def_team').sa.transform(lambda s:s.shift().expanding().mean())
    b=b.merge(opp[['game_id','def_team','opp_sa_sea']].rename(columns={'def_team':'opp'}),on=['game_id','opp'],how='left')
    b['opp_sa_rel']=b.opp_sa_sea/g.sog.mean()
    b=b.sort_values(['player_id','game_date','game_id']); gp=b.groupby('player_id')
    b['n_prior']=gp.cumcount()
    b['base']=gp.sog.transform(lambda s:s.shift().expanding().mean())
    b['sog_var']=gp.sog.transform(lambda s:s.shift().expanding().var())
    b['sog_l10']=gp.sog.transform(lambda s:s.shift().rolling(10,1).mean())
    b['toi_sea']=gp.toi_m.transform(lambda s:s.shift().expanding().mean())
    b['toi_l5']=gp.toi_m.transform(lambda s:s.shift().rolling(5,1).mean())
    b['shots_per60_sea']=b.base/b.toi_sea*60
    b['is_d']=(b.position=='D').astype(int); b['home']=(b.home_away=='home').astype(int)
    b['abs_gd']=b.proj_gd.abs(); b['tag']=tag
    return b[(b.n_prior>=8)&(b.gp_prior>=5)].reset_index(drop=True)
tr=load('nhl_player_boxscores_player_box_2026.parquet','2025-26')
te=load('nhl_player_boxscores_player_box_2027.parquet','2026-27')
F=['base','sog_l10','toi_sea','toi_l5','shots_per60_sea','is_d','home','opp_sa_rel']
res={'train':{'season':'2025-26','rows':len(tr)},'test':{'season':'2026-27','rows':len(te),'through':str(te.game_date.max())}}
for name,feats in [('v1',F),('v1_script',F+['proj_gd'])]:
    m=H(max_iter=300,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=200,random_state=0).fit(tr[feats],tr.sog-tr.base)
    te[f'proj_{name}']=(te.base+m.predict(te[feats])).clip(lower=0.05); tr[f'proj_{name}']=(tr.base+m.predict(tr[feats])).clip(lower=0.05)
r={'mae_v1':round(float((te.sog-te.proj_v1).abs().mean()),4),'mae_v1_script':round(float((te.sog-te.proj_v1_script).abs().mean()),4)}
# game script: projected underdogs (trail more) vs favourites, by size
def side(df,proj,th):
    gap=df[proj]-df.base; s=df[(gap.abs()>=th)&(df.sog!=df.base)]
    return {'n':int(len(s)),'hit':round(float(((s[proj]>s.base)==(s.sog>s.base)).mean()),3) if len(s) else None}
B=[(-9,-0.5,'big underdog (proj GD <= -0.5)'),(-0.5,0.5,'close'),(0.5,9,'big favourite (proj GD >= 0.5)')]
r['script']={lab:{'all_sog_minus_avg':round(float((x.sog-x.base).mean()),3),'beat_avg_rate':round(float((x[x.sog!=x.base].sog>x[x.sog!=x.base].base).mean()),3),'n':int(len(x)),'over_calls_v1':side(x[x.proj_v1>x.base],'proj_v1',0.3),'under_calls_v1':side(x[x.proj_v1<x.base],'proj_v1',0.3)} for lo,hi,lab in B for x in [te[(te.proj_gd>lo)&(te.proj_gd<=hi)]]}
r['calls_v1_script_model']={'over':side(te[te.proj_v1_script>te.base],'proj_v1_script',0.3),'under':side(te[te.proj_v1_script<te.base],'proj_v1_script',0.3)}
r['calls_v1_model']={'over':side(te[te.proj_v1>te.base],'proj_v1',0.3),'under':side(te[te.proj_v1<te.base],'proj_v1',0.3)}
# dispersion: one variance multiplier fit on train (var = mu * phi)
phi=float(((tr.sog-tr.proj_v1)**2).sum()/tr.proj_v1.sum()); r['dispersion_phi_train']=round(phi,3)
lines={}
for lname,lf in [('line_at_season_avg',lambda d:np.floor(d.base)+0.5),('line_1.5',lambda d:pd.Series(1.5,index=d.index)),('line_2.5',lambda d:pd.Series(2.5,index=d.index))]:
    t=te.copy(); t['line']=lf(t); mu=t.proj_v1; y=(t.sog>t.line).astype(float); k=np.floor(t.line)
    pv={'poisson':1-poisson.cdf(k,mu)}
    var=mu*max(phi,1.01); rr=mu**2/(var-mu); pv['negbin']=1-nbinom.cdf(k,rr,rr/(rr+mu))
    o={'n':int(len(t)),'actual_over_rate':round(float(y.mean()),3),'brier_base_rate':round(float(((y.mean()-y)**2).mean()),4)}
    for pn,p in pv.items():
        p=np.clip(p,0.01,0.99); o[f'brier_{pn}']=round(float(((p-y)**2).mean()),4)
        c=pd.DataFrame({'p':p,'y':y}); c['b']=pd.cut(c.p,[0,.2,.3,.4,.5,.6,.7,.8,1])
        o[f'calibration_{pn}']={str(kk):{'n':int(len(v)),'pred':round(float(v.p.mean()),3),'actual':round(float(v.y.mean()),3)} for kk,v in c.groupby('b',observed=True)}
    lines[lname]=o
r['lines']=lines
res['results']=r
json.dump(res,open(f'{O}/nhl_lines_and_script_results.json','w'),indent=1); print(json.dumps(res,indent=1))
