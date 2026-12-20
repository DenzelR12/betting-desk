# NHL SOG sweat leg backtest (Claude, Dec 20). Same question as nba_sweat_backtest.py, for shots on goal Overs.
# Line proxy: floor(season SOG avg before the game) + 0.5, lines 1.5 to 4.5. Not real book lines. No odds, no API calls.
# SOG = SHOT + GOAL events by event_player_1 (shootouts excluded). TOI from on-ice ids in play by play.
# Sweat = after 2 periods, under half the shots needed (1.5: 0 shots, 2.5: 0-1, 3.5: 0-1, 4.5: 0-2).
# Flags declared before looking, mirroring the NBA test. Model fit on 2025-26, tested on 2026-27.
# Usage: python3 nhl_sweat_backtest.py <data dir> <out dir>
# data: sportsdataverse-data releases nhl_pbp_full/play_by_play_{2026,2027}.parquet
import pandas as pd, numpy as np, sys, json
from sklearn.linear_model import LogisticRegression
D,O=sys.argv[1],sys.argv[2]
def load(f):
    cols=['game_id','game_date','season_type','period','period_type','game_seconds','event_type','event_player_1_id','event_team_abbr',
          'home_abbr','away_abbr','home_score','away_score','home_goalie_id','away_goalie_id','home_skaters','away_skaters']+[f'{s}_on_{i}_id' for s in ['home','away'] for i in range(1,8)]
    p=pd.read_parquet(f'{D}/{f}',columns=cols)
    p=p[p.game_id.astype(str).str[4:6]=='02'].copy(); p=p[p.period_type!='SHOOTOUT']
    p['game_date']=pd.to_datetime(p.game_date)
    # TOI per player
    p=p.sort_values(['game_id','game_seconds']).reset_index(drop=True)
    p['dt']=p.groupby('game_id').game_seconds.shift(-1)-p.game_seconds
    q=p[(p.dt>0)&(p.dt<600)]
    toi=[]
    for side in ['home','away']:
        m=q.melt(id_vars=['game_id','dt',f'{side}_goalie_id',f'{side}_abbr'],value_vars=[f'{side}_on_{i}_id' for i in range(1,8)],value_name='pid').dropna(subset=['pid'])
        m=m[m.pid!=m[f'{side}_goalie_id']]
        g=m.groupby(['game_id','pid',f'{side}_abbr']).dt.sum().reset_index().rename(columns={f'{side}_abbr':'team','dt':'toi_s'})
        toi.append(g)
    t=pd.concat(toi); t['pid']=t.pid.astype('int64'); t['toi']=t.toi_s/60; t=t[t.toi>=3]
    sh=p[p.event_type.isin(['SHOT','GOAL'])&p.event_player_1_id.notna()].copy(); sh['pid']=sh.event_player_1_id.astype('int64')
    tot=sh.groupby(['game_id','pid']).size().rename('sog'); p2=sh[sh.period<=2].groupby(['game_id','pid']).size().rename('sog_p2')
    p1=sh[sh.period==1].groupby(['game_id','pid']).size().rename('sog_p1')
    b=t.merge(pd.concat([tot,p2,p1],axis=1).reset_index(),on=['game_id','pid'],how='left').fillna({'sog':0,'sog_p2':0,'sog_p1':0})
    gm=p.groupby('game_id').agg(game_date=('game_date','first'),home=('home_abbr','first'),away=('away_abbr','first'),
        hs=('home_score','max'),as_=('away_score','max')).reset_index()
    b=b.merge(gm,on='game_id'); b['opp']=np.where(b.team==b.home,b.away,b.home); b['is_home']=(b.team==b.home).astype(int)
    # team shots allowed and goal diff per game, prior games only
    ts=sh.groupby(['game_id','event_team_abbr']).size().rename('sf').reset_index().rename(columns={'event_team_abbr':'team'})
    tg=pd.concat([gm.assign(team=gm.home,opp=gm.away,gd=gm.hs-gm.as_),gm.assign(team=gm.away,opp=gm.home,gd=gm.as_-gm.hs)])[['game_id','game_date','team','opp','gd']]
    tg=tg.merge(ts.rename(columns={'team':'opp','sf':'sa'}),on=['game_id','opp'],how='left').fillna({'sa':0}).sort_values('game_date')
    tg['sa_sea']=tg.groupby('team').sa.transform(lambda x:x.shift().expanding(5).mean())
    tg['gd_sea']=tg.groupby('team').gd.transform(lambda x:x.shift().expanding(5).mean())
    tg['prev_date']=tg.groupby('team').game_date.shift()
    tg['b2b']=((tg.game_date-tg.prev_date).dt.days==1).astype(int)
    lg=tg.groupby('game_date').sa_sea.transform('mean'); tg['ofac']=tg.sa_sea/lg
    b=b.merge(tg[['game_id','team','gd_sea','b2b']],on=['game_id','team'],how='left')
    b=b.merge(tg[['game_id','team','ofac','gd_sea']].rename(columns={'team':'opp','gd_sea':'opp_gd_sea'}),on=['game_id','opp'],how='left')
    b=b.sort_values(['pid','game_date','game_id']); g=b.groupby('pid')
    b['sea']=g.sog.transform(lambda x:x.shift().expanding().mean()); b['sd']=g.sog.transform(lambda x:x.shift().expanding().std())
    b['l10']=g.sog.transform(lambda x:x.shift().rolling(10,5).mean()); b['l10med']=g.sog.transform(lambda x:x.shift().rolling(10,5).median())
    b['last']=g.sog.shift(); b['toi_sea']=g.toi.transform(lambda x:x.shift().expanding().mean()); b['toi_l5']=g.toi.transform(lambda x:x.shift().rolling(5,3).mean())
    b['n_prior']=g.cumcount()
    b=b[(b.n_prior>=8)&(b.toi_sea>=12)].copy()
    b['line']=np.floor(b.sea)+0.5; b=b[(b.line>=1.5)&(b.line<=4.5)]
    b['need']=b.line+0.5; b['adj_proj']=b.sea*b.ofac; b['cv']=b.sd/b.sea; b['mismatch']=(b.gd_sea-b.opp_gd_sea).abs()
    b=b.dropna(subset=['ofac','sd','l10','l10med','gd_sea','opp_gd_sea']).reset_index(drop=True)
    b['hit']=(b.sog>b.line).astype(int); b['sweat']=(b.sog_p2<0.5*b.need).astype(int)
    b['p1_zero']=(b.sog_p1==0).astype(int)
    return b
def rate(m,d): return {'n':int(m.sum()),'sweat_rate':round(float(d.sweat[m].mean()),3),'hit_rate':round(float(d.hit[m].mean()),3)}
tr=load('play_by_play_2026.parquet'); te=load('play_by_play_2027.parquet')
ofac_lo,ofac_lo10=float(tr.ofac.quantile(.25)),float(tr.ofac.quantile(.10)); cv_hi=float(tr.cv.quantile(2/3)); mm_hi=float(tr.mismatch.quantile(.9))
def flags(d):
    f=pd.DataFrame(index=d.index)
    f['adj_proj_below_line']=d.adj_proj<d.line
    f['top25_opp_defense']=d.ofac<=ofac_lo
    f['top10_opp_defense']=d.ofac<=ofac_lo10
    f['L10_median_below_line']=d.l10med<d.line
    f['L10_avg_1plus_above_line']=(d.l10-d.line)>=1
    f['spike_last_game_line_plus_2']=d['last']>=d.line+2
    f['high_CV_top_third']=d.cv>=cv_hi
    f['big_mismatch_top10pct']=d.mismatch>=mm_hi
    f['back_to_back']=d.b2b==1
    f['road']=d.is_home==0
    f['TOI_L5_down_2min']=(d.toi_sea-d.toi_l5)>=2
    f['line_2.5_plus']=d.line>=2.5
    return f
res={'method':'SOG Over legs, line proxy floor(season avg)+0.5 (1.5 to 4.5), sweat = after 2 periods under half the shots needed. Flags declared before looking. Fit 2025-26, test 2026-27.',
     'test_through':str(te.game_date.max().date()),'n_train':len(tr),'n_test':len(te)}
res['test_base']={'sweat_rate':round(float(te.sweat.mean()),3),'hit_rate':round(float(te.hit.mean()),3),
    'hit_if_sweat_after_2':round(float(te.hit[te.sweat==1].mean()),3),'hit_if_not_sweat_after_2':round(float(te.hit[te.sweat==0].mean()),3),
    'hit_if_0_sog_after_1':round(float(te.hit[te.p1_zero==1].mean()),3),'hit_if_1plus_sog_after_1':round(float(te.hit[te.p1_zero==0].mean()),3),
    'share_0_sog_after_1':round(float(te.p1_zero.mean()),3)}
res['by_line']={str(l):rate(te.line==l,te) for l in sorted(te.line.unique())}
f=flags(te); res['flags']={k:{'flagged':rate(f[k],te),'not_flagged':rate(~f[k],te)} for k in f.columns}
keep=f['adj_proj_below_line']|f['top10_opp_defense']
res['proposed_nba_rule_applied']={'blocked':rate(keep,te),'allowed':rate(~keep,te)}
def X(d):
    return pd.DataFrame({'gap':((d.adj_proj-d.line)/d.sd).clip(-3,3),'ofac':d.ofac,'med':((d.l10med-d.line)/d.sd).clip(-3,3),
        'l10':((d.l10-d.line)/d.sd).clip(-3,3),'cv':d.cv.clip(0,2),'mm':d.mismatch,'b2b':d.b2b,'home':d.is_home,'toi_drop':(d.toi_sea-d.toi_l5).clip(-5,5),'line':d.line})
res['model']={}
for y in ['sweat','hit']:
    m=LogisticRegression(max_iter=2000).fit(X(tr),tr[y]); pr=m.predict_proba(X(te))[:,1]
    base=np.full(len(te),tr[y].mean()); yy=te[y].values; q=pd.qcut(pr,5,labels=False)
    res['model'][y]={'brier_base':round(float(((base-yy)**2).mean()),4),'brier_model':round(float(((pr-yy)**2).mean()),4),
        'by_quintile':{int(k):{'n':int((q==k).sum()),'pred':round(float(pr[q==k].mean()),3),'actual':round(float(yy[q==k].mean()),3)} for k in range(5)},
        'coefs':{k:round(float(v),3) for k,v in zip(X(tr).columns,m.coef_[0])}}
json.dump(res,open(f'{O}/nhl_sweat_results.json','w'),indent=1); print(json.dumps(res,indent=1))
