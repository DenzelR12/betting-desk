# NBA hit chance calibration (Claude, Dec 20, rerun). Does the negative binomial hit chance from
# nba_lines_and_script_backtest.py match reality, and how far should NBA points chances be pulled toward 50%?
# Honest fit: the shrink is fitted on 2025-26 using a model trained on 2024-25 only, then checked on 2026-27
# with the desk model (trained 2024-25 + 2025-26). No odds, no API calls: public box scores only.
# Usage: python3 nba_points_calibration.py <data dir> <out dir>   (needs nba_next_man_up_backtest.py beside it)
import pandas as pd, numpy as np, sys, json, os
from sklearn.ensemble import HistGradientBoostingRegressor as H
from scipy.stats import nbinom
D,O=sys.argv[1],sys.argv[2]
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'nba_next_man_up_backtest.py')).read()
exec(src.split('\ntr=pd.concat')[0].split('D,O=sys.argv[1],sys.argv[2]')[1])  # defines STATS and load()
F='espn_nba_player_boxscores_player_box_{}.parquet'
s24,s25,s26=load(F.format(2025),'2024-25'),load(F.format(2026),'2025-26'),load(F.format(2027),'2026-27')
base=[f'{c}_{w}' for c in STATS+['usg'] for w in ['sea','l5']]+['start_rate']
MISS=['m_min','m_usg','m_pts','m_ast','m_reb','m_n','m_min_samepos','d_m_min','d_m_usg','d_m_pts','d_m_ast','d_m_reb','d_m_min_samepos']
FE=base+MISS
def fit(tr,s): return H(max_iter=300,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=200,random_state=0).fit(tr[FE],tr[s]-tr[f'{s}_sea'])
def add_sd(df,s,proj):
    df=df.sort_values(['athlete_id','game_date']).copy()
    df[f'{s}_sd_raw']=df.groupby(['athlete_id','team_id'])[s].transform(lambda x:x.shift().expanding().std())
    df[f'{s}_n']=df.n_prior.clip(lower=2); return df
def chances(fit_df,ev_df,s):
    """Same method as nba_lines_and_script_backtest.py: shrunk per player SD, scale fit on fit_df, negative binomial."""
    proj=f'proj_{s}'
    k=fit_df[[proj,s]].dropna(); bins=pd.qcut(k[proj],20,duplicates='drop')
    curve=k.groupby(bins,observed=True).apply(lambda x:pd.Series({'m':x[proj].mean(),'sd':(x[s]-x[proj]).std()}))
    lg=lambda m:np.interp(m,curve.m,curve.sd); w=15
    for df in (fit_df,ev_df):
        raw=df[f'{s}_sd_raw'].fillna(pd.Series(lg(df[proj]),index=df.index)); n=df[f'{s}_n']
        df[f'{s}_sd']=np.sqrt((n*raw**2+w*lg(df[proj])**2)/(n+w)).clip(lower=0.5)
    scale=float(((fit_df[s]-fit_df[proj])/fit_df[f'{s}_sd']).std())
    out={}
    for lname,lf in [('season_avg',lambda d:np.floor(d[f'{s}_sea'])+0.5),('projection',lambda d:np.floor(d[proj])+0.5)]:
        t=ev_df; line=lf(t); mu=t[proj].clip(lower=0.1); sd=t[f'{s}_sd']*scale
        var=np.maximum(sd**2,mu*1.05); rr=mu**2/(var-mu); pp=rr/(rr+mu)
        out[lname]=(np.clip(1-nbinom.cdf(np.floor(line),rr,pp),0.01,0.99),(t[s]>line).astype(float).values)
    return out
def cal_table(p,y):
    c=pd.DataFrame({'p':p,'y':y}); c['b']=pd.cut(c.p,[0,.3,.35,.4,.45,.5,.55,.6,.65,.7,1])
    return {str(k):{'n':int(len(v)),'pred':round(float(v.p.mean()),3),'actual':round(float(v.y.mean()),3),'gap_pts':round(100*float(v.y.mean()-v.p.mean()),1)} for k,v in c.groupby('b',observed=True)}
def brier(p,y): return round(float(((p-y)**2).mean()),4)
def shrink(p,a): return 0.5+(1-a)*(p-0.5)
def best_a(p,y):
    grid=np.round(np.arange(0,0.301,0.01),2); b=[((shrink(p,a)-y)**2).mean() for a in grid]; return float(grid[int(np.argmin(b))])
res={'method':'shrink fit on 2025-26 (model trained 2024-25 only); checked on 2026-27 (model trained 2024-25 + 2025-26)',
     'test_through':str(s26.game_date.max().date()),'stats':{}}
for s in ['pts','reb','ast']:
    # fit stage: train 2024-25, evaluate 2025-26
    a_tr,a_va=s24.copy(),s25.copy(); m=fit(a_tr,s)
    for d in (a_tr,a_va): d[f'proj_{s}']=d[f'{s}_sea']+m.predict(d[FE])
    a_tr,a_va=add_sd(a_tr,s,f'proj_{s}'),add_sd(a_va,s,f'proj_{s}')
    va=chances(a_tr,a_va,s)
    # check stage: desk model, train 2024-25 + 2025-26, test 2026-27
    b_tr,b_te=pd.concat([s24,s25]).reset_index(drop=True),s26.copy(); m=fit(b_tr,s)
    for d in (b_tr,b_te): d[f'proj_{s}']=d[f'{s}_sea']+m.predict(d[FE])
    b_tr,b_te=add_sd(b_tr,s,f'proj_{s}'),add_sd(b_te,s,f'proj_{s}')
    te=chances(b_tr,b_te,s)
    r={}
    for ln in ['season_avg','projection']:
        pv,yv=va[ln]; a=best_a(pv,yv); pt,yt=te[ln]
        r[f'line_at_{ln}']={'shrink_fit_on_2025_26':a,'n_fit':int(len(yv)),'n_test':int(len(yt)),'actual_over_rate_test':round(float(yt.mean()),3),
            'brier_base_rate':brier(np.full_like(pt,yt.mean()),yt),'brier_raw':brier(pt,yt),'brier_shrunk':brier(shrink(pt,a),yt),
            'calibration_raw':cal_table(pt,yt),'calibration_shrunk':cal_table(shrink(pt,a),yt)}
    res['stats'][s]=r
json.dump(res,open(f'{O}/nba_points_calibration_results.json','w'),indent=1); print(json.dumps(res,indent=1))
