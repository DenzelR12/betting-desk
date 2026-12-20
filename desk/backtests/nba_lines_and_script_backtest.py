# NBA step 2 backtest (Claude, Dec 20): (1) hit chance for any line, not just "beats his average",
# and (3) game script: does a projected blowout weaken next man up calls?
# Reuses load() from nba_next_man_up_backtest.py so features are identical.
# Usage: python3 nba_lines_and_script_backtest.py <data dir> <out dir>
import pandas as pd, numpy as np, sys, json, os
from sklearn.ensemble import HistGradientBoostingRegressor as H
from scipy.stats import norm, nbinom
D,O=sys.argv[1],sys.argv[2]
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'nba_next_man_up_backtest.py')).read()
exec(src.split('\ntr=pd.concat')[0].split('D,O=sys.argv[1],sys.argv[2]')[1])  # defines STATS and load()

def add_script(p,f):
    # Pregame projected margin from season to date point differential (prior games only) + home court.
    # Proxy for the spread: no historical closing spreads are available to this desk yet.
    raw=pd.read_parquet(f'{D}/{f}'); raw=raw[raw.season_type==2]; raw['game_date']=pd.to_datetime(raw.game_date)
    g=raw[['game_id','team_id','opponent_team_id','game_date','team_score','opponent_team_score','home_away']].drop_duplicates(['game_id','team_id']).copy()
    g['diff']=g.team_score.astype(float)-g.opponent_team_score.astype(float)
    g['tot']=g.team_score.astype(float)+g.opponent_team_score.astype(float)
    g=g.sort_values(['team_id','game_date','game_id'])
    gt=g.groupby('team_id')
    g['net_prior']=gt['diff'].transform(lambda s:s.shift().expanding().mean())
    g['tot_prior']=gt['tot'].transform(lambda s:s.shift().expanding().mean())
    g['gp_prior']=gt.cumcount()
    o=g[['game_id','team_id','net_prior','tot_prior']].rename(columns={'team_id':'opponent_team_id','net_prior':'opp_net_prior','tot_prior':'opp_tot_prior'})
    g=g.merge(o,on=['game_id','opponent_team_id'],how='left')
    g['proj_margin']=(g.net_prior-g.opp_net_prior)+np.where(g.home_away=='home',2.5,-2.5)
    g['proj_total']=(g.tot_prior+g.opp_tot_prior)/2
    p=p.drop(columns=['team_id_x'],errors='ignore').merge(g[['game_id','team_id','proj_margin','proj_total','gp_prior']],on=['game_id','team_id'],how='left')
    p['abs_margin']=p.proj_margin.abs()
    return p

tr=pd.concat([add_script(load('espn_nba_player_boxscores_player_box_2025.parquet','2024-25'),'espn_nba_player_boxscores_player_box_2025.parquet'),add_script(load('espn_nba_player_boxscores_player_box_2026.parquet','2025-26'),'espn_nba_player_boxscores_player_box_2026.parquet')])
te=add_script(load('espn_nba_player_boxscores_player_box_2027.parquet','2026-27'),'espn_nba_player_boxscores_player_box_2027.parquet')
tr=tr[tr.gp_prior>=5].reset_index(drop=True); te=te[te.gp_prior>=5].reset_index(drop=True)
base=[f'{c}_{w}' for c in STATS+['usg'] for w in ['sea','l5']]+['start_rate']
MISS=['m_min','m_usg','m_pts','m_ast','m_reb','m_n','m_min_samepos','d_m_min','d_m_usg','d_m_pts','d_m_ast','d_m_reb','d_m_min_samepos']
SCRIPT=['proj_margin','abs_margin','proj_total']
res={'train':{'seasons':'2024-25, 2025-26','rows':len(tr)},'test':{'season':'2026-27','rows':len(te),'through':str(te.game_date.max().date())},'script':{},'lines':{}}
TH={'pts':3,'reb':1.5,'ast':1,'min':4}
BKT=[(0,5,'close (<5)'),(5,10,'mid (5-10)'),(10,99,'blowout risk (10+)')]
def hit(df,s,proj):
    d=df[df[s]!=df[f'{s}_sea']]
    return {'n':int(len(d)),'hit':round(float((d[s]>d[f'{s}_sea']).mean()),3) if len(d) else None}
for s in STATS:
    for name,feats in [('v1',base+MISS),('v1_script',base+MISS+SCRIPT)]:
        mdl=H(max_iter=300,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=200,random_state=0).fit(tr[feats],tr[s]-tr[f'{s}_sea'])
        te[f'proj_{s}_{name}']=te[f'{s}_sea']+mdl.predict(te[feats])
        tr[f'proj_{s}_{name}']=tr[f'{s}_sea']+mdl.predict(tr[feats])
    r={'mae_v1':round(float((te[s]-te[f'proj_{s}_v1']).abs().mean()),3),'mae_v1_script':round(float((te[s]-te[f'proj_{s}_v1_script']).abs().mean()),3)}
    th=TH[s]
    for name in ['v1','v1_script']:
        c=te[(te[f'proj_{s}_{name}']-te[f'{s}_sea'])>=th]
        r[f'over_calls_{name}']=hit(c,s,name)
        r[f'over_calls_{name}_by_margin']={lab:hit(c[(c.abs_margin>=lo)&(c.abs_margin<hi)],s,name) for lo,hi,lab in BKT}
        # favourite side vs underdog side in big margins
        big=c[c.abs_margin>=10]
        r[f'over_calls_{name}_big_margin_fav_vs_dog']={'favourite':hit(big[big.proj_margin>0],s,name),'underdog':hit(big[big.proj_margin<0],s,name)}
    allp=te[te[s]!=te[f'{s}_sea']]
    r['all_players_by_margin_base_rate']={lab:hit(allp[(allp.abs_margin>=lo)&(allp.abs_margin<hi)],s,'') for lo,hi,lab in BKT}
    # starters' minutes in projected blowouts: actual minus season average
    st=te[te.start_rate>=0.8]
    r['starters_min_minus_avg_by_margin']={lab:round(float((x['min']-x.min_sea).mean()),2) for lo,hi,lab in BKT for x in [st[(st.abs_margin>=lo)&(st.abs_margin<hi)]]}
    res['script'][s]=r

# (1) Hit chance for a line. Spread per player = SD of his prior games, shrunk toward the league SD for his mean.
#     Calibrated on train residuals: z = (actual - proj)/sd. Compare Normal vs Negative binomial for counts.
def prior_sd(df,s):
    df=df.sort_values(['athlete_id','game_date'])
    g=df.groupby(['athlete_id','team_id'])[s]
    sd=g.transform(lambda x:x.shift().expanding().std())
    n=df.n_prior.clip(lower=2)
    return sd,n
for s in ['pts','reb','ast']:
    proj=f'proj_{s}_v1'
    for df in (tr,te):
        sd,n=prior_sd(df,s); df[f'{s}_sd_raw']=sd; df[f'{s}_n']=n
    # league curve: SD as a function of projection (train only)
    k=tr[[proj,s]].dropna(); bins=pd.qcut(k[proj],20,duplicates='drop'); curve=k.groupby(bins,observed=True).apply(lambda x:pd.Series({'m':x[proj].mean(),'sd':(x[s]-x[proj]).std()}))
    def lg_sd(m): return np.interp(m,curve.m,curve.sd)
    w=15  # shrink weight in games
    for df in (tr,te):
        raw=df[f'{s}_sd_raw'].fillna(pd.Series(lg_sd(df[proj]),index=df.index)); n=df[f'{s}_n']
        df[f'{s}_sd']=np.sqrt((n*raw**2+w*lg_sd(df[proj])**2)/(n+w)).clip(lower=0.5)
    # variance scale fitted on train so z has SD 1 (corrects for the model's own error)
    z=(tr[s]-tr[proj])/tr[f'{s}_sd']; scale=float(z.std())
    out={'sd_scale_fit_on_train':round(scale,3)}
    for lname,lfun in [('line_at_season_avg',lambda d:np.floor(d[f'{s}_sea'])+0.5),('line_at_projection',lambda d:np.floor(d[proj])+0.5)]:
        t=te.copy(); t['line']=lfun(t); mu=t[proj].clip(lower=0.1); sd=t[f'{s}_sd']*scale
        p_norm=1-norm.cdf((t.line-mu)/sd)
        var=np.maximum(sd**2,mu*1.05); rr=mu**2/(var-mu); pp=rr/(rr+mu)
        p_nb=1-nbinom.cdf(np.floor(t.line),rr,pp)
        y=(t[s]>t.line).astype(float)
        o={'n':int(len(t)),'actual_over_rate':round(float(y.mean()),3)}
        for pn,pv in [('normal',p_norm),('negbin',p_nb)]:
            pv=np.clip(pv,0.01,0.99)
            o[f'brier_{pn}']=round(float(((pv-y)**2).mean()),4)
            cal=pd.DataFrame({'p':pv,'y':y}); cal['b']=pd.cut(cal.p,[0,.3,.4,.45,.5,.55,.6,.7,1])
            o[f'calibration_{pn}']={str(k):{'n':int(len(v)),'pred':round(float(v.p.mean()),3),'actual':round(float(v.y.mean()),3)} for k,v in cal.groupby('b',observed=True)}
            # bets at -110 (52.4% break even): edge = model chance minus 52.4%
            for e in [0.04,0.08]:
                ov=pv>=0.5238+e; un=(1-pv)>=0.5238+e
                n=int(ov.sum()+un.sum()); h=float((y[ov].sum()+(1-y[un]).sum())/max(n,1))
                o[f'bets_{pn}_edge>={e}']={'n':n,'hit':round(h,3),'over_n':int(ov.sum()),'over_hit':round(float(y[ov].mean()),3) if ov.sum() else None,'under_n':int(un.sum()),'under_hit':round(float(1-y[un].mean()),3) if un.sum() else None}
        o['brier_coinflip_at_base_rate']=round(float(((y.mean()-y)**2).mean()),4)
        out[lname]=o
    res['lines'][s]=out
json.dump(res,open(f'{O}/nba_lines_and_script_results.json','w'),indent=1); print(json.dumps(res,indent=1))
