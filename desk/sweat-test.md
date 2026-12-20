# Sweat leg test (Claude, Dec 20 2026)

Question from the owner: can we tell pregame which legs will sweat, and avoid them?
Script: `desk/backtests/nba_sweat_backtest.py`. Results: `desk/backtests/nba_sweat_results.json`. Zero API credits.

## Setup
* NBA Over legs (pts, reb, ast, PRA), players averaging 20+ min with 8+ prior games.
* Line proxy: floor(season average before the game) + 0.5. **Not real book lines.**
* Sweat = first half stat under 45% of the line (from ESPN play by play; play by play points match box scores 99.9%).
* Flags use the thresholds proposed in chat, declared before looking. Model fit on 2025-26 (43,243 legs), tested on 2026-27 through Dec 19 (11,161 legs).

## Results (2026-27 test)
* Base: 46.6% of legs sweat at half. Sweat at half hits 19%; clean at half (50%+ of the line) hits 74%.
* **Works:** opponent adjusted projection below the line: hit 43.6% vs 50.1%. Top 10% opposing defense for that stat: hit 42.3% vs 47.1%, sweat 52% vs 46%. Top 25%: hit 44.3% vs 47.4%. L10 median below line: hit 44.0% vs 49.0%. Spread 12+: hit 43.0% vs 46.9%.
* **Does not work:** line 3+ under L10 (the Rancik "trap"): those legs hit **more**, 53.1% vs 46.3% (n=326). Spike last game: hit more (49.7% vs 45.6%). PRA sweats **less** than single stats (41% vs 48%). Team dog 8.5+, spread 8.5+, high CV: no real effect on hit rate.
* Cushion under 0.5 flags 99.7% of legs: books set lines near projection, so the threshold as written tags everything.
* Jett score: under 40 hits 50.2%, 40-69 hits 45.0%, 70+ hits 47.3% (n=300). 70+ bucket does not separate.
* Grok count: 0-1 hits 47.3%, 2 hits 44.7%, 3+ hits 46.4%. Not monotonic.
* Fitted model beats base rate out of sample. Sweat Brier 0.2457 vs 0.2489; hit Brier 0.2462 vs 0.2488. Best fifth of legs hits 53.5%, worst fifth 38.7%.

## Desk archive check (Dec 18-19, 237 graded legs, small)
* Season avg clears the line by 10 to 25% (Overs; mirrored for Unders): 72% hit. 25%+: 76%. 0 to 10%: 48%. At or under: 43%.
* varianceClass HIGH 65% (43), LOW 71% (48), STANDARD 52% (94). No sign HIGH legs miss more.

## Caveats
Proxy lines are not book lines. A real line already prices the matchup, so the line gap result may flip on real lines. Recheck on logged book lines after 50+ graded props per stat (same as v2 rule 4). NHL SOG not tested yet.
