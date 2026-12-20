# NFL backtest for desk/playcall-model.md. Usage: python3 playcall_nfl.py <dir with nflverse pbp_2022..2025.parquet>
import pandas as pd, numpy as np, sys
from sklearn.linear_model import LogisticRegression, LinearRegression
D=sys.argv[1]
cols=['season','week','game_id','season_type','posteam','defteam','play_type','pass','rush','down','ydstogo','yardline_100','score_differential','game_seconds_remaining','half_seconds_remaining','qtr','posteam_timeouts_remaining','shotgun','no_huddle','xpass','pass_oe','qb_dropback','qb_spike','qb_kneel','spread_line','total_line','home_team','wp','pass_attempt','sack','qb_scramble']
df=pd.concat([pd.read_parquet(f"{D}/pbp_{y}.parquet",columns=cols) for y in [2022,2023,2024,2025]])
print("rows",len(df), "seasons", df.season.unique(), "max week 2025", df[df.season==2025].week.max())
p=df[(df.play_type.isin(['pass','run']))&df.down.notna()&(df.qb_spike!=1)&(df.qb_kneel!=1)].copy()
p['y']=(p['pass']==1).astype(int)
p['two_min']=(p.half_seconds_remaining<=120).astype(int)
p['sd']=p.score_differential.clip(-21,21)
p['late_sd']=p.sd*(1-p.game_seconds_remaining/3600)
for d in [1,2,3,4]: p[f'd{d}']=(p.down==d).astype(int)
p['ytg']=np.log1p(p.ydstogo)
p['rz']=(p.yardline_100<=20).astype(int); p['gl']=(p.yardline_100<=5).astype(int)
p['d3x']=p.d3*p.ytg; p['d4x']=p.d4*p.ytg; p['d2x']=p.d2*p.ytg
sit=['d2','d3','d4','ytg','d2x','d3x','d4x','yardline_100','rz','gl','sd','late_sd','two_min','posteam_timeouts_remaining','qtr','wp']
look=sit+['shotgun','no_huddle']
p=p.dropna(subset=look)
tr=p[p.season<=2023]; te=p[p.season>=2024]
print("plays train",len(tr),"test",len(te),"pass rate test",round(te.y.mean(),3))
res={}
res['always pass']=max(te.y.mean(),1-te.y.mean())
for name,f in [('situation only',sit),('situation + shotgun + no huddle',look)]:
    m=LogisticRegression(max_iter=3000).fit(tr[f],tr.y)
    pr=m.predict_proba(te[f])[:,1]; te=te.assign(**{name:pr})
    res[name]=((pr>.5)==te.y).mean()
# team tendency: prior season PROE by posteam
proe=p.groupby(['season','posteam']).pass_oe.mean().rename('proe_prev').reset_index(); proe['season']+=1
tr2=tr.merge(proe,on=['season','posteam'],how='inner'); te2=te.merge(proe,on=['season','posteam'],how='left').fillna({'proe_prev':0})
f3=look+['proe_prev']
m=LogisticRegression(max_iter=3000).fit(tr2[f3],tr2.y); pr=m.predict_proba(te2[f3])[:,1]
res['+ team PROE (prior season)']=((pr>.5)==te2.y).mean()
res['nflverse xpass (reference, not out of sample)']=((te.xpass>.5)==te.y).mean()
for k,v in res.items(): print(f"{k:50s} {v:.3f}")
# confidence buckets for full model
te2['pr']=pr
te2['conf']=np.maximum(pr,1-pr)
for lo,hi in [(.5,.6),(.6,.7),(.7,.8),(.8,.9),(.9,1.01)]:
    s=te2[(te2.conf>=lo)&(te2.conf<hi)]
    print(f"conf {lo:.1f}-{hi:.1f}: share {len(s)/len(te2):.2f} acc {((s.pr>.5)==s.y).mean():.3f}")
# situation slices
for nm,mask in [('3rd/4th & 7+',(te2.down>=3)&(te2.ydstogo>=7)),('3rd/4th & 1-2',(te2.down>=3)&(te2.ydstogo<=2)),('1st & 10',(te2.down==1)&(te2.ydstogo==10)),('under center 1st down',(te2.down==1)&(te2.shotgun==0)),('shotgun 1st down',(te2.down==1)&(te2.shotgun==1))]:
    s=te2[mask]; print(f"{nm:25s} n {len(s):6d} pass {s.y.mean():.3f} model acc {((s.pr>.5)==s.y).mean():.3f}")

# ---------- PART B: pregame team dropbacks
g=df[(df.season_type=='REG')&df.posteam.notna()]
db=g.groupby(['season','week','game_id','posteam']).agg(dropbacks=('qb_dropback','sum'),rushes=('rush','sum'),pass_oe=('pass_oe','mean'),spread=('spread_line','first'),total=('total_line','first'),home=('home_team','first')).reset_index()
db['is_home']=(db.posteam==db.home).astype(int)
db['team_spread']=np.where(db.is_home==1,db.spread,-db.spread)  # positive = team favored
db=db.sort_values(['season','posteam','week'])
grp=db.groupby(['season','posteam'])
db['n_prior']=grp.cumcount()
db['avg_db_prior']=grp.dropbacks.transform(lambda s:s.shift().expanding().mean())
db['avg_rush_prior']=grp.rushes.transform(lambda s:s.shift().expanding().mean())
db['proe_prior']=grp.pass_oe.transform(lambda s:s.shift().expanding().mean())
db['l3_db']=grp.dropbacks.transform(lambda s:s.shift().rolling(3).mean())
db=db[db.n_prior>=4].dropna(subset=['avg_db_prior','proe_prior','team_spread','total','l3_db'])
trb=db[db.season<=2023]; teb=db[db.season>=2024].copy()
print("\nteam-games train",len(trb),"test",len(teb))
out={}
for tgt,base in [('dropbacks','avg_db_prior'),('rushes','avg_rush_prior')]:
    mae0=(teb[tgt]-teb[base]).abs().mean()
    f=[base,'team_spread','total','proe_prior','is_home']
    m=LinearRegression().fit(trb[f],trb[tgt]); pr=m.predict(teb[f]); teb[tgt+'_pred']=pr
    mae1=np.abs(teb[tgt]-pr).mean()
    print(f"{tgt}: naive season-avg MAE {mae0:.2f}, model MAE {mae1:.2f}, coefs",dict(zip(f,np.round(m.coef_,2))))
    # directional: when model differs from naive by 3+
    d=pr-teb[base]
    for th in [2,3,4]:
        up=teb[d>=th]; dn=teb[d<=-th]
        hit=((up[tgt]>up[base]).sum()+(dn[tgt]<dn[base]).sum())/max(1,len(up)+len(dn))
        print(f"   model vs avg gap >= {th}: n {len(up)+len(dn)} ({len(up)} up/{len(dn)} down), side hit rate {hit:.3f}")
# spread buckets
teb['fav']=pd.cut(teb.team_spread,[-30,-7,-3,3,7,30],labels=['dog 7+','dog 3-7','pick 3','fav 3-7','fav 7+'])
print(teb.groupby('fav',observed=True).apply(lambda s:pd.Series({'n':len(s),'dropbacks_minus_avg':(s.dropbacks-s.avg_db_prior).mean(),'rush_minus_avg':(s.rushes-s.avg_rush_prior).mean()})).round(2))
