# Backtest step 2 (Dec 20, Claude): hit chance for a line, and game script

Companion to backtest.md. Approved by Denzel ("Yes", Dec 20 12:41pm ET). Same 2026-27 test window (Oct 20 to Dec 19) and features as backtest.md, and the same volume only caveat: nothing here grades price.

Scripts in desk/backtests/: `nba_lines_and_script_backtest.py`, `nhl_lines_and_script_backtest.py`. Each writes its `_results.json` when run.

## Hit chance for any line

Each projection now comes with a spread, so the desk can say "Over 15.5 hits 46%" instead of "he beats his average". Graded with Brier score (lower is better) and a calibration table (predicted chance vs how often it actually happened) on 2026-27 games.

**NBA (points, rebounds, assists).** Spread per player = SD of his own prior games, shrunk toward the league SD for his projection (15 game weight), scaled on train.
* **Use negative binomial, not a normal curve.** The normal curve overstates Over chances by about 4 to 6 points across the middle (says 52%, actually 48%; says 57%, actually 50% for rebounds). Negative binomial has the lower Brier for all three stats and is within about 3 points in the 35 to 60% range.
* Negative binomial is too low in the tails: when it says under 30%, the Over actually lands 35 to 40%. **Rule: clamp NBA chances to 30 to 70%** until we calibrate on real lines.
* Pseudo line hit rates (line at x.5 near the season average) look like 59 to 64% but are inflated by the under skew, same caveat as backtest.md. Not an edge.

**NHL (SOG).** Poisson and negative binomial (variance 1.11 x mean, fit on train) are both well calibrated, within about 2 points at 1.5, 2.5 and season average lines. Negative binomial is marginally better. One soft spot: at 2.5, chances above 70% land about 64 to 65% (about 100 cases). **Rule: cap NHL SOG chances at 70%.** This run uses the no PP feature set (PP added nothing in backtest.md).

**What this unlocks:** once the closing line log has prices, every flagged prop gets model chance minus no-vig market chance. That is the number to grade, not "beat his average".

## Game script (projected blowouts)

No historical closing spreads are available to the desk, so the proxy is the season to date point (goal) differential gap plus home edge, prior games only. A real spread will be sharper.

* **NBA: no evidence that projected blowouts weaken next man up calls.** +3 points Over calls: close games (<5) 66.7% (30), mid 75% (12), 10+ 70% (40). Minutes +4 calls are strongest in projected blowouts, 83% (118). Starters' minutes did not drop in projected blowouts (+0.45 vs average). Adding the margin to the model barely moves error (points MAE 4.762 to 4.751).
* **NHL: projected trailing teams do not shoot more than their averages** (big underdogs -0.04 SOG vs average, big favourites +0.05). Adding projected goal difference made error slightly worse (MAE 1.0193 to 1.0203).
* **Decision:** no game script veto or vote. Log the spread on every flagged prop and retest with real closing spreads after 50+ graded props in 10+ point spread games.

## Sharp book yardstick

Not wired. Candidates found: OddsPapi advertises a free key covering 300+ books with free historical odds; PinnWire and OddsPush sell Pinnacle feeds. Whether any free key includes Pinnacle player props is not verified. Signing up for any key is Denzel's call.

## v2 pricing notes: calibration rerun (Dec 20, Claude)

Approved by Denzel ("Rerun", Dec 20 1:11pm ET). Script: `nba_points_calibration.py`, results in `nba_points_calibration_results.json`. Public box scores only, zero API credits.

Method, stricter than the first pass: the shrink is fitted on 2025-26 with a model trained on 2024-25 only, then checked on 2026-27 games (through Dec 19, 4,935 rows) with the desk model trained on 2024-25 + 2025-26. Shrink means `p_used = 0.5 + (1 - a) x (p_model - 0.5)`.

| Stat | Line | Shrink a | Brier base rate | Brier raw | Brier shrunk |
|---|---|---|---|---|---|
| Points | season avg | 0.11 | 0.2492 | 0.2451 | 0.2447 |
| Points | projection | 0.21 | 0.2485 | 0.2490 | 0.2482 |
| Rebounds | season avg | 0.16 | 0.2474 | 0.2437 | 0.2434 |
| Rebounds | projection | 0.09 | 0.2474 | 0.2460 | 0.2458 |
| Assists | season avg | 0.19 | 0.2486 | 0.2422 | 0.2415 |
| Assists | projection | 0.05 | 0.2475 | 0.2443 | 0.2441 |

What it means:
* **The 2 point pull toward 50% for NBA points holds.** A fitted 0.11 to 0.21 shrink moves a 60% to about 58 to 59% and a 65% to about 62 to 63%. Shrinking improves Brier for every stat and line on unseen games.
* **Correction to the first pass:** at lines set near our own projection, raw NBA points chances do **not** beat a flat base rate guess (0.2490 vs 0.2485). Only the shrunk version does, and barely. There the model is close to a coin flip, so a points edge needs a line well away from our projection.
* **Middle band runs low:** points chances of 45 to 50% land about 50 to 51%, and 55 to 60% land about 63% (270 cases). Not fixed by shrinking. Watch it once real lines are logged.
* Tails stay unreliable on small samples (under 30% and over 70% have under 110 cases each). Keep the 30 to 70% clamp.

**v2 rules (adopted by Denzel, Dec 20 1:30pm ET; official text in `desk/RULES.md`):**
1. NBA chance used for pricing = clamp(0.5 + 0.85 x (p_model - 0.5), 30%, 70%) for points. Use 0.85 for rebounds and assists too, until closing line data says otherwise.
2. NHL SOG: no shrink (already within 1 to 2 pts), cap at 70%.
3. A prop is only priced as a bet when shrunk chance minus no-vig market chance is at least 4 points.
4. Refit the shrink on real book lines once the closing line log has 50+ graded props per stat.

Sharp book check, same as before: SGO free tier has no Pinnacle. The Odds API free key (500 credits a month) has Pinnacle game lines but no Pinnacle props. Free prop yardstick: no-vig US book consensus. Signing up for any key is Denzel's call; nothing has been signed up.

## Reproduce

```
# data: sportsdataverse-data releases espn_nba_player_boxscores/player_box_{2025,2026,2027}.parquet,
#       nhl_player_boxscores/player_box_{2026,2027}.parquet
python3 nba_lines_and_script_backtest.py <data dir> <out dir>   # needs nba_next_man_up_backtest.py beside it
python3 nhl_lines_and_script_backtest.py <data dir> <out dir>
python3 nba_points_calibration.py <data dir> <out dir>          # needs nba_next_man_up_backtest.py beside it
```
