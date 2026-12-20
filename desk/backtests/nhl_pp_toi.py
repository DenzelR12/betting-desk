# Per player per game power play TOI from sportsdataverse nhl_pbp_full. Usage: python3 nhl_pp_toi.py <pbp.parquet> <out.csv>
import pandas as pd, numpy as np, sys
cols=['game_id','game_seconds','period','home_skaters','away_skaters','empty_net','extra_attacker','event_type']+[f'{s}_on_{i}_id' for s in ['home','away'] for i in range(1,8)]+['home_goalie_id','away_goalie_id','game_date','season_type']
d=pd.read_parquet(sys.argv[1],columns=cols)
d=d[d.season_type.astype(str).isin(['R','2','02'])|d.game_id.astype(str).str[4:6].eq('02')]
d=d.sort_values(['game_id','game_seconds']).reset_index(drop=True)
d['dt']=d.groupby('game_id').game_seconds.shift(-1)-d.game_seconds
d=d[(d.dt>0)&(d.dt<600)]
out=[]
for side,opp in [('home','away'),('away','home')]:
    pp=d[(d[f'{side}_skaters']>d[f'{opp}_skaters'])&(d[f'{opp}_skaters']>=3)&(d[f'{side}_skaters']<=5)]
    team=pp.groupby('game_id').dt.sum().rename('team_pp_sec')
    m=pp.melt(id_vars=['game_id','dt',f'{side}_goalie_id'],value_vars=[f'{side}_on_{i}_id' for i in range(1,8)],value_name='player_id').dropna(subset=['player_id'])
    m=m[m.player_id!=m[f'{side}_goalie_id']]
    g=m.groupby(['game_id','player_id']).dt.sum().rename('pp_sec').reset_index().merge(team.reset_index(),on='game_id')
    g['side']=side; out.append(g)
o=pd.concat(out); o['player_id']=o.player_id.astype('int64'); o.to_csv(sys.argv[2],index=False); print(o.shape, o.pp_sec.describe())
