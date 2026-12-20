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

## NHL SOG (added Dec 20, after "Build all")
Script: `desk/backtests/nhl_sweat_backtest.py`. Results: `desk/backtests/nhl_sweat_results.json`. Data: sportsdataverse NHL full play by play (free). Zero API credits.

* Setup: SOG Over legs, skaters averaging 12+ min TOI with 8+ prior games. Line proxy floor(season SOG avg) + 0.5, lines 1.5 to 4.5. Sweat = after 2 periods, under half the shots needed. Fit 2025-26 (28,996 legs), test 2026-27 through Dec 19 (10,413 legs).
* Base: 44.7% sweat after 2, 40.3% hit (proxy lines skew low for SOG).
* **Live:** 0 shots after the 1st (57% of legs) hits 23.8% vs 62.3% with 1+. Sweat after 2 hits 10.4% vs 64.4%.
* **Works:** opponent adjusted projection under line: hit 35.8% vs 47.3%. L10 median under line: 37.7% vs 44.3%. TOI L5 down 2+ min: 33.9% vs 40.6% (n=514). Top 25% shot suppression defense: 37.3% vs 41.5%. Road: 38.6% vs 42.0%.
* **Does not work:** top 10% defense (38.3% vs 40.5%, sweat rate identical), big team mismatch, back to back, high CV.
* **Same as NBA:** L10 avg 1+ above line and a spike last game hit **more**, not less. Not trap flags.
* NBA style rule applied to NHL: blocked legs hit 36.2%, allowed legs 47.2%.
* Model beats base out of sample: hit Brier 0.2356 vs 0.2406. Best fifth hits 50.8%, worst fifth 30.1%.
