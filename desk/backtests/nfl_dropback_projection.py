# Usage: python3 nfl_dropback_projection.py (run in a dir with nflverse play_by_play_2026.parquet as pbp_2026.parquet and games.csv). PROE column is percent.
import pandas as pd, numpy as np
from sklearn.linear_model import LinearRegression
p=pd.read_parquet('pbp_2026.parquet',columns=['season_type','week','game_id','posteam','qb_dropback','pass_oe','play_type','qb_spike','qb_kneel','home_team','away_team','spread_line','total_line'])
p=p[p.season_type=='REG']
pl=p[p.play_type.isin(['pass','run'])&(p.qb_spike!=1)&(p.qb_kneel!=1)]
tg=pl.groupby(['game_id','week','posteam']).agg(db=('qb_dropback','sum'),proe=('pass_oe','mean')).reset_index()
g=p.groupby('game_id').agg(home=('home_team','first'),sl=('spread_line','first'),tot=('total_line','first')).reset_index()
tg=tg.merge(g,on='game_id'); tg['margin']=np.where(tg.posteam==tg.home,tg.sl,-tg.sl)
tg=tg.sort_values('week')
tg['avg_db']=tg.groupby('posteam').db.transform(lambda s:s.shift().expanding().mean())
tg['proe_td']=tg.groupby('posteam').proe.transform(lambda s:s.shift().expanding().mean())
tg['n']=tg.groupby('posteam').cumcount()
tr=tg[tg.n>=4].dropna()
F=['avg_db','proe_td','margin','tot']
m=LinearRegression().fit(tr[F],tr.db)
print('weeks',tg.week.max(),'train games',len(tr),'coef',dict(zip(F,m.coef_.round(3))))
# out-of-sample check: train weeks<=9 test 10+
a=tr[tr.week<=9]; b=tr[tr.week>=10]; m2=LinearRegression().fit(a[F],a.db); b=b.assign(pr=m2.predict(b[F]))
b['gap']=b.pr-b.avg_db
for k in [2,3,4]:
    s=b[b.gap.abs()>=k]; print(f'holdout wk10+ gap>={k}: n={len(s)} right side {(np.sign(s.db-s.avg_db)==np.sign(s.gap)).mean():.0%}')
last=tg.groupby('posteam').agg(avg_db=('db','mean'),proe_td=('proe','mean'),n=('db','size'))
gm=pd.read_csv('games.csv'); t=gm[gm.gameday=='2026-12-20']
rows=[]
for _,r in t.iterrows():
    for team,opp,mg in [(r.home_team,r.away_team,r.spread_line),(r.away_team,r.home_team,-r.spread_line)]:
        x=last.loc[team]; pr=m.predict(pd.DataFrame([[x.avg_db,x.proe_td,mg,r.total_line]],columns=F))[0]
        rows.append(dict(team=team,opp=opp,kick=r.gametime,margin=mg,total=r.total_line,avg=round(x.avg_db,1),proe_pct=round(x.proe_td,2),proj=round(pr,1),gap=round(pr-x.avg_db,1)))
o=pd.DataFrame(rows).sort_values('gap'); print(o.to_string(index=False)); o.to_csv('wk15_proj.csv',index=False)
