# NBA sweat leg backtest (Claude, Dec 20). Do the proposed pregame flags (Claude/Jett/Grok, Dec 20 chat)
# predict a leg being behind at halftime ("sweat") or missing? Over legs only.
# Lines are a proxy: floor(season avg before the game) + 0.5, same as nba_points_calibration.py. No odds, no API calls.
# Sweat = first half stat below 45% of the line (needs 55%+ of the line after halftime).
# Thresholds are the ones proposed in chat, declared before looking. A logistic model is fit on 2025-26, checked on 2026-27.
# Usage: python3 nba_sweat_backtest.py <data dir> <out dir>
# data: sportsdataverse-data espn_nba_player_boxscores/player_box_{2026,2027}.parquet, espn_nba_pbp/play_by_play_{2026,2027}.parquet
import pandas as pd, numpy as np, sys, json
from sklearn.linear_model import LogisticRegression
D,O=sys.argv[1],sys.argv[2]
STATS=['pts','reb','ast','pra']
def half1(f):
    c=['game_id','period_number','scoring_play','score_value','athlete_id_1','athlete_id_2','type_text','text','shooting_play',
       'game_spread','home_favorite','home_team_id','away_team_id']
    p=pd.read_parquet(f'{D}/{f}',columns=c)
    spr=p.groupby('game_id').agg(spread=('game_spread','first'),home_fav=('home_favorite','first'),home=('home_team_id','first')).reset_index()
    h=p[p.period_number<=2]
    pts=h[h.scoring_play==True].groupby(['game_id','athlete_id_1']).score_value.sum().rename('h1_pts')
    ast=h[(h.scoring_play==True)&h.text.str.contains('assists',na=False)].groupby(['game_id','athlete_id_2']).size().rename('h1_ast')
    reb=h[h.type_text.str.contains('Rebound',na=False)&~h.text.str.contains('team rebound',case=False,na=False)].groupby(['game_id','athlete_id_1']).size().rename('h1_reb')
    out=pd.concat([pts.rename_axis(['game_id','athlete_id']),ast.rename_axis(['game_id','athlete_id']),reb.rename_axis(['game_id','athlete_id'])],axis=1).fillna(0).reset_index()
    out['athlete_id']=out.athlete_id.astype('int64'); out['h1_pra']=out.h1_pts+out.h1_reb+out.h1_ast
    return out,spr
def load(box,pbp):
    b=pd.read_parquet(f'{D}/{box}'); b=b[b.season_type==2].copy()
    b=b.rename(columns={'points':'pts','rebounds':'reb','assists':'ast','minutes':'min'})
    b=b[(~b.did_not_play.fillna(False))&(b['min'].fillna(0)>0)].copy()
    b['pra']=b.pts+b.reb+b.ast; b['game_date']=pd.to_datetime(b.game_date); b['athlete_id']=b.athlete_id.astype('int64')
    b=b.sort_values(['athlete_id','game_date'])
    g=b.groupby('athlete_id')
    for s in STATS+['min']:
        b[f'{s}_sea']=g[s].transform(lambda x:x.shift().expanding().mean())
    for s in STATS:
        b[f'{s}_sd']=g[s].transform(lambda x:x.shift().expanding().std())
        b[f'{s}_l10']=g[s].transform(lambda x:x.shift().rolling(10,5).mean())
        b[f'{s}_l10med']=g[s].transform(lambda x:x.shift().rolling(10,5).median())
        b[f'{s}_last']=g[s].shift()
    b['n_prior']=g.cumcount()
    # opponent allowed per game before this date, relative to league
    tg=b.groupby(['game_id','game_date','opponent_team_id'])[STATS].sum().reset_index().sort_values('game_date')
    for s in STATS:
        tg[f'{s}_allow']=tg.groupby('opponent_team_id')[s].transform(lambda x:x.shift().expanding(5).mean())
    lg=tg.groupby('game_date')[[f'{s}_allow' for s in STATS]].transform('mean')
    for s in STATS: tg[f'{s}_ofac']=tg[f'{s}_allow']/lg[f'{s}_allow']
    b=b.merge(tg[['game_id','opponent_team_id']+[f'{s}_ofac' for s in STATS]],on=['game_id','opponent_team_id'],how='left')
    h1,spr=half1(pbp)
    b=b.merge(spr.dropna(subset=['home','spread']),on='game_id',how='inner').merge(h1,on=['game_id','athlete_id'],how='left')  # games with no play by play are dropped
    for s in STATS: b[f'h1_{s}']=b[f'h1_{s}'].fillna(0)
    ishome=b.team_id.astype('int64')==b.home.astype('int64')
    fav=np.where(ishome,b.home_fav,~b.home_fav.astype(bool))
    b['abs_spread']=b.spread.abs(); b['team_dog_by']=np.where(fav,-1,1)*b.abs_spread
    b=b[(b.n_prior>=8)&(b.min_sea>=20)]
    rows=[]
    MINL={'pts':8.5,'reb':3.5,'ast':2.5,'pra':15.5}; GAP={'pts':3,'reb':1.5,'ast':1.5,'pra':3}
    for s in STATS:
        d=b[[c for c in b.columns if not any(c.startswith(t+'_') for t in STATS if t!=s)]].copy()
        d['stat']=s; d['line']=np.floor(d[f'{s}_sea'])+0.5; d=d[d.line>=MINL[s]]
        d['actual']=d[s]; d['h1']=d[f'h1_{s}']; d['sd']=d[f'{s}_sd']; d['ofac']=d[f'{s}_ofac']
        d['adj_proj']=d[f'{s}_sea']*d.ofac; d['cushion']=(d.adj_proj-d.line)/d.sd; d['cv']=d.sd/d[f'{s}_sea']
        d['l10']=d[f'{s}_l10']; d['l10med']=d[f'{s}_l10med']; d['last']=d[f'{s}_last']; d['gap_thr']=GAP[s]
        rows.append(d[['game_id','game_date','athlete_display_name','stat','line','actual','h1','sd','ofac','adj_proj','cushion','cv',
                       'l10','l10med','last','gap_thr','abs_spread','team_dog_by']])
    d=pd.concat(rows).dropna(subset=['ofac','sd','l10','abs_spread']).reset_index(drop=True)
    d['hit']=(d.actual>d.line).astype(int); d['sweat']=(d.h1<0.45*d.line).astype(int)
    d['clean']=(d.h1>=0.5*d.line).astype(int)
    return d
def flags(d,cv_hi,ofac_lo,ofac_lo10):
    f=pd.DataFrame(index=d.index)
    f['thin_cushion_lt_0.5']=d.cushion<0.5
    f['line_3plus_below_L10']=(d.l10-d.line)>=d.gap_thr
    f['top25_opp_defense']=d.ofac<=ofac_lo
    f['adj_proj_below_line']=d.adj_proj<d.line
    f['combo_stat_PRA']=d.stat=='pra'
    f['spread_12plus']=d.abs_spread>=12
    f['spread_8.5plus']=d.abs_spread>=8.5
    f['team_dog_8.5plus']=d.team_dog_by>=8.5
    f['L10_median_below_line']=d.l10med<d.line
    f['high_CV_top_third']=d.cv>=cv_hi
    f['spike_last_game_1.3x_line']=d['last']>=1.3*d.line
    f['top10_opp_defense']=d.ofac<=ofac_lo10
    jett=30*(d.cushion<0.5)+15*((d.cushion>=0.5)&(d.cushion<1))+20*f['line_3plus_below_L10']+20*f['adj_proj_below_line']+15*f['combo_stat_PRA']+15*f['spread_12plus']
    grok=f['top10_opp_defense'].astype(int)+f['spread_8.5plus']+f['L10_median_below_line']+f['high_CV_top_third']+(f['spike_last_game_1.3x_line']&((d.line-d.l10med)>=1.5))
    return f,jett,grok
def rate(m,d): return {'n':int(m.sum()),'sweat_rate':round(float(d.sweat[m].mean()),3),'hit_rate':round(float(d.hit[m].mean()),3)}
tr=load('espn_nba_player_boxscores_player_box_2026.parquet','espn_nba_pbp_play_by_play_2026.parquet')
te=load('espn_nba_player_boxscores_player_box_2027.parquet','espn_nba_pbp_play_by_play_2027.parquet')
cv_hi={s:float(tr[tr.stat==s].cv.quantile(2/3)) for s in STATS}
th=lambda d:d.stat.map(cv_hi)
ofac_lo,ofac_lo10=float(tr.ofac.quantile(.25)),float(tr.ofac.quantile(.10))
res={'method':'Over legs, line proxy = floor(season avg)+0.5, sweat = 1st half < 45% of line. Flags declared before looking. Model fit on 2025-26, tested on 2026-27.',
     'test_through':str(te.game_date.max().date()),'n_train':len(tr),'n_test':len(te)}
# sanity: sweat -> final
res['test_base']={'sweat_rate':round(float(te.sweat.mean()),3),'hit_rate':round(float(te.hit.mean()),3),
    'hit_rate_if_sweat':round(float(te.hit[te.sweat==1].mean()),3),'hit_rate_if_clean_at_half':round(float(te.hit[te.clean==1].mean()),3)}
res['by_stat']={s:rate(te.stat==s,te) for s in STATS}
te2=te.copy(); te2['cv_hi']=te2.stat.map(cv_hi)
f,jett,grok=flags(te2.assign(cv=te2.cv),te2.cv_hi,ofac_lo,ofac_lo10)
f['high_CV_top_third']=te2.cv>=te2.cv_hi
res['flags']={k:{'flagged':rate(f[k],te),'not_flagged':rate(~f[k],te)} for k in f.columns}
res['jett_score']={b:rate(m,te) for b,m in [('under_40',jett<40),('40_69',(jett>=40)&(jett<70)),('70_plus',jett>=70)]}
res['grok_count']={b:rate(m,te) for b,m in [('0_1',grok<=1),('2',grok==2),('3_plus',grok>=3)]}
# model: does a fitted combination beat base rate out of sample?
def X(d):
    x=pd.DataFrame({'cushion':d.cushion.clip(-3,3),'gap':((d.l10-d.line)/d.sd).clip(-3,3),'ofac':d.ofac,'cv':d.cv.clip(0,2),
        'spread':d.abs_spread,'dog':d.team_dog_by,'med':((d.l10med-d.line)/d.sd).clip(-3,3),'spike':((d['last']-d.line)/d.sd).clip(-3,5)})
    for s in STATS: x[f'is_{s}']=(d.stat==s).astype(int)
    return x
res['model']={}
for y in ['sweat','hit']:
    m=LogisticRegression(max_iter=2000).fit(X(tr),tr[y]); p=m.predict_proba(X(te))[:,1]
    base=np.full(len(te),tr[y].mean()); yy=te[y].values
    q=pd.qcut(p,5,labels=False)
    res['model'][y]={'brier_base':round(float(((base-yy)**2).mean()),4),'brier_model':round(float(((p-yy)**2).mean()),4),
        'by_quintile':{int(k):{'n':int((q==k).sum()),'pred':round(float(p[q==k].mean()),3),'actual':round(float(yy[q==k].mean()),3)} for k in range(5)},
        'coefs':{k:round(float(v),3) for k,v in zip(X(tr).columns,m.coef_[0])}}
json.dump(res,open(f'{O}/nba_sweat_results.json','w'),indent=1); print(json.dumps(res,indent=1))
