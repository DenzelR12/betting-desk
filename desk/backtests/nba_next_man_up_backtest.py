# NBA next man up: when regulars sit, who absorbs minutes/usage/points. Out of sample.
# Train 2024-25 + 2025-26, test 2026-27 to date. Usage: python3 nba_next_man_up_backtest.py <data dir> <out dir>
import pandas as pd, numpy as np, sys, json
from sklearn.ensemble import HistGradientBoostingRegressor as H
D,O=sys.argv[1],sys.argv[2]
STATS=['pts','reb','ast','min']
def load(f,tag):
    b=pd.read_parquet(f'{D}/{f}'); b=b[b.season_type==2].copy()
    b=b.rename(columns={'points':'pts','rebounds':'reb','assists':'ast','minutes':'min'})
    b['played']=(~b.did_not_play.fillna(False))&(b['min'].fillna(0)>0)
    b['usg']=b.field_goals_attempted.fillna(0)+0.44*b.free_throws_attempted.fillna(0)+b.turnovers.fillna(0)
    b['pos']=b.athlete_position_abbreviation.fillna('F').str[-1].map({'G':'G','F':'F','C':'C'}).fillna('F')
    b['game_date']=pd.to_datetime(b.game_date)
    games=b[['game_id','team_id','game_date']].drop_duplicates().sort_values(['team_id','game_date','game_id'])
    games['gnum']=games.groupby('team_id').cumcount()
    p=b[b.played].copy()
    p=p.merge(games[['game_id','team_id','gnum']],on=['game_id','team_id'])
    p=p.sort_values(['athlete_id','game_date'])
    g=p.groupby(['athlete_id','team_id'])
    for c in STATS+['usg']:
        p[f'{c}_sea']=g[c].transform(lambda s:s.shift().expanding().mean())
        p[f'{c}_l5']=g[c].transform(lambda s:s.shift().rolling(5,1).mean())
    p['n_prior']=g.cumcount(); p['start_rate']=g.starter.transform(lambda s:s.shift().expanding().mean().astype(float))
    # regulars: played for team, avg min >=20, and played for the team again later (rules out trades/releases; roster status is known pregame)
    last_seen=p.groupby(['athlete_id','team_id']).gnum.max().rename('last_g')
    first_seen=p.groupby(['athlete_id','team_id']).gnum.min().rename('first_g')
    played=set(zip(p.athlete_id,p.team_id,p.gnum))
    snap=p.set_index(['athlete_id','team_id']).join(last_seen).join(first_seen).reset_index().sort_values('gnum')
    for c in ['min','usg','pts','ast','reb']:
        snap[f'{c}_after']=snap.groupby(['athlete_id','team_id'])[c].transform(lambda s:s.expanding().mean())
    miss=[]
    for tid,tg in games.groupby('team_id'):
        sn=snap[snap.team_id==tid]
        for gn,gid in zip(tg.gnum,tg.game_id):
            prior=sn[sn.gnum<gn]
            if prior.empty: continue
            last=prior.groupby('athlete_id').tail(1)
            last=last[(last.min_after>=20)&(last.last_g>gn)&(last.first_g<gn)]
            out=last.loc[np.array([(a,tid,gn) not in played for a in last.athlete_id],dtype=bool)]
            for pos in ['ALL','G','F','C']:
                o=out if pos=='ALL' else out[out.pos==pos]
                miss.append({'game_id':gid,'team_id':tid,'pos':pos,'m_min':o.min_after.sum(),'m_usg':o.usg_after.sum(),'m_pts':o.pts_after.sum(),'m_ast':o.ast_after.sum(),'m_reb':o.reb_after.sum(),'m_n':len(o)})
    m=pd.DataFrame(miss)
    allm=m[m.pos=='ALL'].drop(columns='pos')
    p=p.merge(allm,on=['game_id','team_id'],how='left')
    pm=m[m.pos!='ALL'][['game_id','team_id','pos','m_min']].rename(columns={'m_min':'m_min_samepos'})
    p=p.merge(pm,on=['game_id','team_id','pos'],how='left')
    for c in ['m_min','m_usg','m_pts','m_ast','m_reb','m_n','m_min_samepos']: p[c]=p[c].fillna(0)
    p=p.sort_values(['athlete_id','game_date'])
    g=p.groupby(['athlete_id','team_id'])
    for c in ['m_min','m_usg','m_pts','m_ast','m_reb','m_min_samepos']:
        p[f'{c}_prior']=g[c].transform(lambda s:s.shift().expanding().mean())
        p[f'd_{c}']=p[c]-p[f'{c}_prior']   # missing volume vs what the season average already saw
    p['tag']=tag
    return p[(p.n_prior>=8)&(p.min_sea>=12)].copy()
tr=pd.concat([load('espn_nba_player_boxscores_player_box_2025.parquet','2024-25'),load('espn_nba_player_boxscores_player_box_2026.parquet','2025-26')])
te=load('espn_nba_player_boxscores_player_box_2027.parquet','2026-27')
base=[f'{c}_{w}' for c in STATS+['usg'] for w in ['sea','l5']]+['start_rate']
MISS=['m_min','m_usg','m_pts','m_ast','m_reb','m_n','m_min_samepos','d_m_min','d_m_usg','d_m_pts','d_m_ast','d_m_reb','d_m_min_samepos']
res={'train':{'seasons':'2024-25, 2025-26','rows':len(tr)},'test':{'season':'2026-27','rows':len(te),'through':str(te.game_date.max().date())},'results':{}}
for s in STATS:
    r={}
    for name,feats in [('with_missing',base+MISS),('no_missing',base)]:
        mdl=H(max_iter=300,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=200,random_state=0).fit(tr[feats],tr[s]-tr[f'{s}_sea'])
        te[f'proj_{s}_{name}']=te[f'{s}_sea']+mdl.predict(te[feats])
        r[f'mae_{name}']=round(float((te[s]-te[f'proj_{s}_{name}']).abs().mean()),3)
    r['mae_season_avg']=round(float((te[s]-te[f'{s}_sea']).abs().mean()),3)
    t=te[te[s]!=te[f'{s}_sea']]
    r['base_over_rate']=round(float((t[s]>t[f'{s}_sea']).mean()),3)
    ths={'pts':[2,3,4],'reb':[1,1.5,2],'ast':[1,1.5,2],'min':[3,4,6]}[s]
    for th in ths:
        for name in ['with_missing','no_missing']:
            gap=t[f'proj_{s}_{name}']-t[f'{s}_sea']
            o=t[gap>=th]; u=t[gap<=-th]
            r[f'gap>={th}_{name}']={'over_n':int(len(o)),'over_hit':round(float((o[s]>o[f'{s}_sea']).mean()),3) if len(o) else None,'under_n':int(len(u)),'under_hit':round(float((u[s]<u[f'{s}_sea']).mean()),3) if len(u) else None}
    nm=t[t.d_m_min>=20]  # next man up spots: a regular is newly out
    gap=nm[f'proj_{s}_with_missing']-nm[f'{s}_sea']
    o=nm[gap>=ths[0]]
    r['next_man_up_spots']={'rows':int(len(nm)),'over_rate_all':round(float((nm[s]>nm[f'{s}_sea']).mean()),3),'model_over_n':int(len(o)),'model_over_hit':round(float((o[s]>o[f'{s}_sea']).mean()),3) if len(o) else None,'avg_bump_actual':round(float((nm[s]-nm[f'{s}_sea']).mean()),2)}
    res['results'][s]=r
json.dump(res,open(f'{O}/nba_next_man_up_results.json','w'),indent=1); print(json.dumps(res,indent=1))
cols=['game_date','game_id','team_abbreviation','athlete_display_name','pos','m_n','m_min','d_m_min']+[c for s in STATS for c in (f'{s}_sea',f'proj_{s}_with_missing',s)]
te[cols].round(2).to_csv(f'{O}/nba_next_man_up_test_2026-27.csv',index=False)
