# NHL PP1 role -> shots on goal, out of sample. Train 2025-26, test 2026-27 to date.
# Usage: python3 nhl_pp_sog_backtest.py <data dir> <out dir>
import pandas as pd, numpy as np, sys, json
from sklearn.ensemble import HistGradientBoostingRegressor as H
from scipy.stats import poisson
D,O=sys.argv[1],sys.argv[2]
def load(box,pp,tag):
    b=pd.read_parquet(f'{D}/{box}'); b=b[b.position!='G'].copy()
    b['game_id']=b.game_id.astype('int64'); b['player_id']=b.player_id.astype('int64')
    b=b[b.game_id.astype(str).str[4:6]=='02']
    t=b.toi.fillna('0:00').str.split(':',expand=True).astype(float); b['toi_m']=t[0]+t[1]/60
    b=b[b.toi_m>0]
    p=pd.read_csv(f'{D}/{pp}')
    b=b.merge(p[['game_id','player_id','pp_sec']],on=['game_id','player_id'],how='left')
    tp=p.groupby(['game_id','side']).team_pp_sec.first().reset_index().rename(columns={'side':'home_away'})
    b=b.merge(tp,on=['game_id','home_away'],how='left')
    b['pp_sec']=b.pp_sec.fillna(0); b['team_pp_sec']=b.team_pp_sec.fillna(0)
    b['pp_m']=b.pp_sec/60
    b['pp_share']=np.where(b.team_pp_sec>0,b.pp_sec/b.team_pp_sec.replace(0,np.nan),np.nan)
    b['sog']=b.shots_on_goal.astype(float); b['tag']=tag; b=b[b.sog.notna()]
    # opponent shots allowed per game, prior games only
    g=b.groupby(['game_id','team_abbrev','game_date']).sog.sum().reset_index()
    opp=g.merge(g,on='game_id',suffixes=('','_o')); opp=opp[opp.team_abbrev!=opp.team_abbrev_o]
    opp=opp.rename(columns={'team_abbrev':'def_team','sog_o':'sa'})[['game_id','game_date','def_team','sa']].sort_values('game_date')
    opp['opp_sa_sea']=opp.groupby('def_team').sa.transform(lambda s:s.shift().expanding().mean())
    lg=g.sog.mean()
    b=b.merge(g[['game_id','team_abbrev']].merge(g[['game_id','team_abbrev']],on='game_id').query('team_abbrev_x!=team_abbrev_y').rename(columns={'team_abbrev_x':'team_abbrev','team_abbrev_y':'opp'}),on=['game_id','team_abbrev'])
    b=b.merge(opp[['game_id','def_team','opp_sa_sea']].rename(columns={'def_team':'opp'}),on=['game_id','opp'],how='left')
    b['opp_sa_rel']=b.opp_sa_sea/lg
    b=b.sort_values(['player_id','game_date','game_id'])
    gp=b.groupby('player_id')
    sh=lambda c,f: gp[c].transform(f)
    b['n_prior']=gp.cumcount()
    b['base']=sh('sog',lambda s:s.shift().expanding().mean())
    b['sog_l10']=sh('sog',lambda s:s.shift().rolling(10,1).mean())
    b['toi_sea']=sh('toi_m',lambda s:s.shift().expanding().mean())
    b['toi_l5']=sh('toi_m',lambda s:s.shift().rolling(5,1).mean())
    b['pp_sea']=sh('pp_m',lambda s:s.shift().expanding().mean())
    b['pp_l3']=sh('pp_m',lambda s:s.shift().rolling(3,1).mean())
    b['ppsh_sea']=sh('pp_share',lambda s:s.shift().expanding().mean())
    b['ppsh_l3']=sh('pp_share',lambda s:s.shift().rolling(3,1).mean())
    b['shots_per60_sea']=b.base/b.toi_sea*60
    b['is_d']=(b.position=='D').astype(int); b['home']=(b.home_away=='home').astype(int)
    b=b[b.sog.notna()]
    return b[b.n_prior>=8].copy()
tr=load('nhl_player_boxscores_player_box_2026.parquet','pp_2026.csv','2025-26')
te=load('nhl_player_boxscores_player_box_2027.parquet','pp_2027.csv','2026-27')
F=['base','sog_l10','toi_sea','toi_l5','pp_sea','pp_l3','ppsh_sea','ppsh_l3','shots_per60_sea','is_d','home','opp_sa_rel']
NOPP=['base','sog_l10','toi_sea','toi_l5','shots_per60_sea','is_d','home','opp_sa_rel']
res={'train':{'season':'2025-26','rows':len(tr)},'test':{'season':'2026-27','rows':len(te),'through':str(te.game_date.max())}}
for name,feats in [('full',F),('no_pp',NOPP)]:
    m=H(max_iter=300,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=200,random_state=0).fit(tr[feats],tr.sog-tr.base)
    te[f'proj_{name}']=te.base+m.predict(te[feats])
r={}
r['mae_season_avg']=float((te.sog-te.base).abs().mean())
for name in ['full','no_pp']: r[f'mae_{name}']=float((te.sog-te[f'proj_{name}']).abs().mean())
def side(df,proj,th):
    gap=df[proj]-df.base; s=df[gap.abs()>=th]; s=s[s.sog!=s.base]
    hit=((s[proj]>s.base)==(s.sog>s.base)).mean() if len(s) else np.nan
    return {'n':int(len(s)),'hit':round(float(hit),3)}
r['side_vs_season_avg']={f'gap>={t}':{'full':side(te,'proj_full',t),'no_pp':side(te,'proj_no_pp',t)} for t in [0.3,0.5,0.75]}
# pseudo line: x.5 below the season average, Poisson on projection. NOT a real edge test: the under skew inflates it.
te['line']=np.floor(te.base)+0.5
def lines(proj,edge):
    p_over=1-poisson.cdf(np.floor(te.line),te[proj]); imp=0.5238
    o=te[p_over>=imp+edge]; u=te[(1-p_over)>=imp+edge]
    ho=(o.sog>o.line).mean(); hu=(u.sog<u.line).mean()
    n=len(o)+len(u); h=((o.sog>o.line).sum()+(u.sog<u.line).sum())/max(n,1)
    return {'n':int(n),'hit':round(float(h),3),'over_n':int(len(o)),'over_hit':round(float(ho),3) if len(o) else None,'under_n':int(len(u)),'under_hit':round(float(hu),3) if len(u) else None}
r['pseudo_line_-110']={f'edge>={e}':{'full':lines('proj_full',e),'no_pp':lines('proj_no_pp',e)} for e in [0.03,0.06,0.10]}
# PP1 role flips (rule, no model)
up=te[(te.ppsh_l3>=0.55)&(te.ppsh_sea<0.40)]; dn=te[(te.ppsh_l3<=0.20)&(te.ppsh_sea>=0.45)]
r['pp1_promoted']={'n':int(len(up)),'avg_sog_minus_season_avg':round(float((up.sog-up.base).mean()),3),'beat_season_avg':round(float((up.sog>up.base).mean()),3)}
r['pp1_demoted']={'n':int(len(dn)),'avg_sog_minus_season_avg':round(float((dn.sog-dn.base).mean()),3),'under_season_avg':round(float((dn.sog<dn.base).mean()),3)}
allr=te.sog>te.base; r['base_rate_beat_season_avg']=round(float(allr.mean()),3)
res['results']=r
json.dump(res,open(f'{O}/nhl_pp_sog_results.json','w'),indent=1); print(json.dumps(res,indent=1))
te[['game_date','game_id','team_abbrev','opp','player_name','position','base','sog_l10','toi_l5','pp_l3','ppsh_l3','proj_full','sog']].round(3).to_csv(f'{O}/nhl_pp_sog_test_2026-27.csv',index=False)
