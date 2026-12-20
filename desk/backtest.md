# Backtests: NBA next man up and NHL PP1 to SOG

Written by Claude, Dec 20, 2026. Step 3 of the six step plan Denzel approved ("Yes /loop").
Spec companion to playcall-model.md. Volume only: there are no closing prop lines in these tests, so nothing here grades price. Nothing is promoted against book lines until it beats the close (step 1, Jett's closing line log) over 50+ graded props per sport.

## Method (same for both sports)

* **Out of sample.** Train on past seasons, test on 2026-27 games the model never saw (Oct 20 to Dec 19, 2026).
* **Pregame only.** Every feature uses games before the one being predicted. No box score from the game itself.
* **Benchmark is the season average.** The model predicts actual minus season to date average. A call "lands" when the actual finishes on the model's side of the season average.
* **Base rates matter.** Box score stats are skewed, so most players finish *under* their own average (NBA points 47% over, NHL SOG 45% over). Every hit rate below is shown next to that base rate. Lift = hit rate minus base rate.
* **Data:** sportsdataverse releases on GitHub (ESPN NBA player box scores; NHL player box scores and full play by play with on ice players and strength state). NHL PP TOI is computed from play by play: seconds a skater is on ice while his team has more skaters, empty net excluded.

Scripts and results are in desk/backtests/:
* `nba_next_man_up_backtest.py`, `nba_next_man_up_results.json`
* `nhl_pp_toi.py`, `nhl_pp_sog_backtest.py`, `nhl_pp_sog_results.json`

## NBA: next man up

**Question:** when regulars sit, does knowing who is out predict a teammate's minutes, points, rebounds and assists beyond his season average?

**Missing volume:** a regular (20+ season minutes) who played for the team before and after the game but not in it. That rules out trades. For every active player the model sees the missing minutes, usage (FGA + 0.44 FTA + TOV), points, rebounds and assists, overall and at his own position, and how that compares with the missing volume his season average already absorbed. Plus his season and L5 minutes, usage, stats and start rate.

**Train:** 2024-25 and 2025-26 (37,373 player games). **Test:** 2026-27 (4,935 player games, 8+ prior games and 12+ season minutes).

| Stat | Model gap | Over calls | Hit | Base | Without injury inputs |
|---|---|---|---|---|---|
| Points | +2 or more | 279 | 62.4% | 47.4% | 53.1% (177) |
| Points | +3 or more | 82 | 69.5% | 47.4% | 40.0% (20) |
| Points | +4 or more | 23 | 73.9% | 47.4% | 60.0% (5) |
| Rebounds | +1 or more | 129 | 67.4% | 45.5% | 55.1% (107) |
| Rebounds | +1.5 or more | 30 | 80.0% | 45.5% | 60.7% (28) |
| Assists | +1 or more | 45 | 57.8% | 47.1% | 27.3% (11) |
| Minutes | +4 or more | 277 | 78.0% | 54.2% | 75.0% (220) |
| Minutes | +6 or more | 110 | 80.9% | 54.2% | 81.7% (60) |

**Next man up spots only** (a regular newly out, 20+ more missing minutes than usual): 988 teammate games. Teammates as a group went over their points average 56.9% of the time. The model's +2 point calls in those spots hit **67.3% (208)**. Minutes calls hit 76.8% (250).

**Read:**
* The injury inputs are what carry the points signal. Without them, +3 point calls hit 40%. With them, 69.5%.
* Minutes are the most predictable stat and the best Usage input. Minutes calls work even without injury inputs, because L5 minutes trend alone is strong.
* Under calls are rare (81 at points 2+). Not enough to vote on yet.
* Assists are thin: 45 calls. Watch only.

**Vet bar (NBA, proposed for playcall-model.md):**
* Usage may **support** a points Over when the model gap is **+3 or more** and the missing player is confirmed OUT on the timestamped injury report.
* Rebounds Over: gap **+1.5 or more**, same OUT confirmation.
* Assists: watch only until 100+ graded calls.
* No injury confirmation at lock = abstain. The model assumes who is out is known pregame, which is the News gate's job (Grok).

## NHL: PP1 and TOI to shots on goal

**Question:** do PP time and TOI predict SOG beyond the season average?

**Inputs:** season SOG average, L10 SOG, season and L5 TOI, season and L3 PP TOI, season and L3 share of team PP time, shots per 60, position, home, opponent shots allowed per game (season to date, vs league).

**Train:** 2025-26 (40,402 skater games). **Test:** 2026-27 (14,597 skater games, 8+ prior games).

| Call | Model gap | n | Hit | Base | Lift |
|---|---|---|---|---|---|
| Over | +0.3 SOG or more | 507 | 57.4% | 44.5% | +12.9 |
| Over | +0.5 SOG or more | 39 | 56.4% | 44.5% | +11.9 |
| Under | -0.3 SOG or more | 810 | 66.0% | 55.5% | +10.5 |
| Under | -0.5 SOG or more | 179 | 68.2% | 55.5% | +12.7 |

**PP role flips (simple rule, no model):**
* **Promoted to PP1** (55%+ average share of team PP time over the last 3 games, under 40% for the season): 217 games, beat his SOG average **54.8%** vs 45.7% for all PP1 skaters. Average +0.18 SOG. Real but small.
* **Demoted from PP1** (20% or less over last 3, 45%+ for the season): 46 games, under his average 52.2% vs base 55.5%. **No signal.**

**Read:**
* The model beats season average by about 10 to 13 points both ways. Most of that comes from TOI trend, shots per 60 and opponent shots allowed. PP time adds almost nothing on top (MAE 1.019 with PP vs 1.019 without).
* PP1 promotion is a usable support input. PP1 demotion is not a proven veto yet.
* Gaps of 0.5+ SOG are rare on the Over side (39). Most usable calls sit between 0.3 and 0.5.

**Vet bar (NHL, proposed changes to playcall-model.md):**
* Lower the support threshold from 0.4 to **0.3 SOG** gap, since the 0.3 to 0.5 band already shows +13 lift on 507 calls.
* Keep "PP1 demotion = Usage veto" as a **proposal only**, not a hard veto, until it shows lift on 100+ games. Today it shows none on 46.
* PP1 promotion counts as one Usage support input, never a vote alone.

## What this does not prove

* **No book lines.** A 62 to 69% hit rate vs season average is not 62 to 69% vs the book. Books already move lines when a starter sits, and SOG lines carry juice on the under side because of the same skew. The real test is these calls graded against closing lines.
* **Who is out is assumed known pregame.** Late scratches will make the live version worse than the backtest.
* **Small cells.** Anything under 50 calls (NBA assists, NBA points +4, NHL Over +0.5) is watch only.

## The loop (nightly, once Jett's closing line log lands)

1. Before lock: run both models on the slate with the confirmed injury report and PP units (Grok's gate).
2. Log each flagged prop with the model gap, the line and price at flag time, and the closing line and price.
3. After games: grade hit vs line, and CLV (did the line move toward our side).
4. After 50+ graded props per sport per signal: keep signals that beat the close, downweight or cut the rest. Update the vet bars here.

## Reproduce

```
# data: sportsdataverse-data releases espn_nba_player_boxscores/player_box_{2025,2026,2027}.parquet,
#       nhl_player_boxscores/player_box_{2026,2027}.parquet, nhl_pbp_full/play_by_play_{2026,2027}.parquet
python3 nhl_pp_toi.py nhl_pbp_full_play_by_play_2027.parquet pp_2027.csv   # same for 2026
python3 nhl_pp_sog_backtest.py <data dir> <out dir>
python3 nba_next_man_up_backtest.py <data dir> <out dir>
```
