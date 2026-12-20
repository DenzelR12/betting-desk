# NFL run/pass walk-forward check (2025 and 2026 holdouts) for desk/playcall-gates.md. Usage: python3 nfl_playcall_backtest.py <dir with nflverse pbp_YYYY, ftn_YYYY, part_YYYY parquet files>
import pandas as pd, numpy as np, sys, json, re
from sklearn.ensemble import HistGradientBoostingClassifier as H
from sklearn.metrics import log_loss, brier_score_loss
D=sys.argv[1]
cols=['game_id','play_id','season','week','season_type','posteam','defteam','play_type','pass','rush','qb_kneel','qb_spike',
 'down','ydstogo','yardline_100','score_differential','game_seconds_remaining','half_seconds_remaining','qtr',
 'posteam_timeouts_remaining','defteam_timeouts_remaining','wp','shotgun','no_huddle','xpass','two_point_attempt','game_date']
frames=[]
for y in range(2022,2027):
    p=pd.read_parquet(f'{D}/pbp_{y}.parquet',columns=cols)
    p=p[p.play_type.isin(['pass','run'])&(p.qb_kneel==0)&(p.qb_spike==0)&p.down.notna()&(p.two_point_attempt==0)]
    f=pd.read_parquet(f'{D}/ftn_{y}.parquet',columns=['nflverse_game_id','nflverse_play_id','n_offense_backfield','n_defense_box','is_motion','qb_location'])
    f=f.rename(columns={'nflverse_game_id':'game_id','nflverse_play_id':'play_id'})
    f['play_id']=pd.to_numeric(f.play_id,errors='coerce')
    p=p.merge(f.drop_duplicates(['game_id','play_id']),on=['game_id','play_id'],how='left')
    try:
        q=pd.read_parquet(f'{D}/part_{y}.parquet',columns=['nflverse_game_id','play_id','offense_personnel','defenders_in_box','offense_formation'])
        q=q.rename(columns={'nflverse_game_id':'game_id'})
        p=p.merge(q.drop_duplicates(['game_id','play_id']),on=['game_id','play_id'],how='left')
    except Exception: pass
    frames.append(p)
d=pd.concat(frames,ignore_index=True)
d['y']=(d['pass']==1).astype(int)
def cnt(s,k):
    if not isinstance(s,str): return np.nan
    m=re.search(r'(\d) '+k+r'\b',s); return int(m.group(1)) if m else 0
d['n_wr']=d.offense_personnel.map(lambda s:cnt(s,'WR'))
d['n_te']=d.offense_personnel.map(lambda s:cnt(s,'TE'))
d['n_rb']=d.offense_personnel.map(lambda s:cnt(s,'RB')+cnt(s,'FB') if isinstance(s,str) else np.nan)
d['empty']=(d.n_offense_backfield==0).astype(float).where(d.n_offense_backfield.notna())
d['is_motion']=d['is_motion'].astype(float)
SIT=['down','ydstogo','yardline_100','score_differential','game_seconds_remaining','half_seconds_remaining','qtr','posteam_timeouts_remaining','defteam_timeouts_remaining','wp']
LOOK=['shotgun','no_huddle']
FTN=['n_offense_backfield','n_defense_box','is_motion','empty']
PERS=['n_wr','n_te','n_rb','defenders_in_box']
d=d.sort_values(['season','week','game_id','play_id'])
def fit(tr,feats):
    m=H(max_iter=300,learning_rate=0.08,max_leaf_nodes=31,random_state=0); m.fit(tr[feats],tr.y); return m
def proe_prior(d,sitm):
    # residual pass rate per team-game from a situation model trained only on earlier seasons, averaged over PRIOR games in the same season
    out=[]
    for s,g in d.groupby('season'):
        g=g.copy(); g['res']=g.y-sitm[s].predict_proba(g[SIT])[:,1]
        tg=g.groupby(['posteam','game_id','week']).res.agg(['sum','count']).reset_index().sort_values('week')
        tg['cs']=tg.groupby('posteam')['sum'].cumsum()-tg['sum']; tg['cc']=tg.groupby('posteam')['count'].cumsum()-tg['count']
        tg['proe_prior']=(tg.cs/tg.cc).where(tg.cc>=150)
        out.append(g.merge(tg[['posteam','game_id','proe_prior']],on=['posteam','game_id'],how='left'))
    return pd.concat(out)
sitm={s:fit(d[d.season<s],SIT) for s in range(2023,2027)}
sitm[2022]=fit(d[d.season==2022],SIT)  # in-sample, only a training-year feature
d=proe_prior(d,sitm)
def ev(name,m,te,feats):
    p=m.predict_proba(te[feats])[:,1]
    return dict(model=name,n=len(te),acc=round(((p>.5)==te.y).mean()*100,1),logloss=round(log_loss(te.y,p),4),brier=round(brier_score_loss(te.y,p),4))
res={}
for test,fs in [(2025,{'A situation':SIT,'B +shotgun/no-huddle':SIT+LOOK,'C +FTN motion/backfield/box':SIT+LOOK+FTN,'D +personnel':SIT+LOOK+FTN+PERS,'E +team PROE prior':SIT+LOOK+FTN+PERS+['proe_prior']}),
                (2026,{'A situation':SIT,'B +shotgun/no-huddle':SIT+LOOK,'C +FTN motion/backfield/box':SIT+LOOK+FTN,'E +team PROE prior':SIT+LOOK+FTN+['proe_prior']})]:
    tr=d[d.season<test]; te=d[d.season==test]
    if test==2026: te=te[te.season_type=='REG']
    rows=[dict(model='base: always pass',n=len(te),acc=round(max(te.y.mean(),1-te.y.mean())*100,1))]
    xp=te.xpass.notna()
    rows.append(dict(model='ref: nflverse xpass (not walk-forward)',n=int(xp.sum()),acc=round(((te.xpass[xp]>.5)==te.y[xp]).mean()*100,1)))
    for k,f in fs.items(): rows.append(ev(k,fit(tr,f),te,f))
    best=list(fs.values())[-1]; m=fit(tr,best); ms=fit(tr,SIT)
    te=te.copy(); te['pb']=m.predict_proba(te[best])[:,1]; te['ps']=ms.predict_proba(te[SIT])[:,1]
    sl={'early downs (1st/2nd)':te.down<=2,'3rd/4th down':te.down>=3,'1st & 10':(te.down==1)&(te.ydstogo==10),'neutral script (wp .2-.8, Q1-3)':te.wp.between(.2,.8)&(te.qtr<=3)}
    res[test]=dict(rows=rows,slices={k:dict(n=int(v.sum()),sit=round(((te.ps[v]>.5)==te.y[v]).mean()*100,1),full=round(((te.pb[v]>.5)==te.y[v]).mean()*100,1)) for k,v in sl.items()},
       coverage=dict(ftn=round(te.n_offense_backfield.notna().mean()*100,1),personnel=round(te.n_wr.notna().mean()*100,1),proe=round(te.proe_prior.notna().mean()*100,1)))
    b=pd.cut(np.maximum(te.pb,1-te.pb),[.5,.6,.7,.8,.9,1.0001])
    res[test]['conf']={str(k):dict(n=int((b==k).sum()),acc=round((((te.pb>.5)==te.y)[b==k]).mean()*100,1)) for k in b.cat.categories}
# Game level: does in-season PROE prior carry into the next game?
g=d[d.season>=2025].copy(); g['ps']=np.nan
for s in (2025,2026): g.loc[g.season==s,'ps']=sitm[s].predict_proba(g.loc[g.season==s,SIT])[:,1]
tg=g.groupby(['season','posteam','game_id']).agg(passes=('y','sum'),plays=('y','size'),exp=('ps','sum'),proe_prior=('proe_prior','first')).dropna()
tg['proe_game']=(tg.passes-tg.exp)/tg.plays
c=tg[['proe_prior','proe_game']].corr().iloc[0,1]
tg['tier']=pd.qcut(tg.proe_prior,3,labels=['low PROE','mid','high PROE'])
res['game']=dict(n_games=len(tg),corr_prior_vs_next=round(c,3),by_tier=tg.groupby('tier',observed=True).agg(pass_att=('passes','mean'),plays=('plays','mean'),proe_next=('proe_game','mean')).round(3).reset_index().to_dict('records'))
print(json.dumps(res,indent=1,default=str))
