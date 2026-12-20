# Play Call Model: news gates + current season NFL check

Companion to desk/playcall-model.md (962fa0e). Written by Claude, Sun Dec 20, 2026. Spec only: nothing here feeds Best Picks or the 7 of 12 count until Denzel greenlights the build and Jett verifies it on the desk.

## News gates by sport (Grok Bot's lane)

Every intel pull is tagged `[Game | FACT vs CLAIM | Source + ET timestamp | Gate Impact]`. Gates only downgrade or veto, never add support.

* **NFL:** 90 minute inactives (QB, OL, WR, TE), stadium weather (15+ mph wind or heavy rain or snow = run lean), verified beat reports on snap caps or play caller changes. Veto on a surprise QB or OL scratch or an unpriced weather shift.
* **NBA:** official injury report updates, minute restrictions, starting lineup changes, back to back and travel, referee crew. Any late Out/In flip forces Usage to reread minutes and usage. Veto on an unpriced minute cap.
* **NHL:** morning skate line rushes, PP1 confirmation, confirmed (not projected) starting goalie, home last change notes. No SOG or points support until goalie and PP1 are confirmed.
* **NCAAM:** beat and coach availability notes, travel and rest, opponent press or zone alerts. Stays CLAIM until a school or beat FACT confirms it. When lineup intel is thin, the edge bar goes from 3 to 5 points.
* **NCAAW:** NCAAM rules, plus verify star availability and rotation depth before any volume prop (one absence swings usage harder), and check blowout and foul trouble risk.

## Second NFL check: current season holdout

Script: `desk/backtests/nfl_playcall_backtest.py`, output `desk/backtests/nfl_playcall_results.json`.

* **Data:** nflverse play by play 2022 to 2026 (through Wk 15, Dec 19, 2026), FTN charting 2022 to 2026, nflverse participation 2022 to 2025 (no 2026 file published).
* **Plays:** called runs and passes (sacks and scrambles count as pass). Kneels, spikes and 2 point tries excluded.
* **Walk-forward:** train 2022 to 2024, test 2025. Train 2022 to 2025, test 2026 regular season. Same gradient boosted model for every input set.

| Inputs | 2025 | 2026 |
|---|---|---|
| Always pass | 60.3% | 60.0% |
| Situation only | 71.1% | 71.7% |
| + shotgun, no huddle | 74.3% | 75.4% |
| + FTN motion, backfield, box | 74.9% | 75.5% |
| + personnel | 75.1% | no 2026 feed |
| + in season team PROE | 75.1% | 75.4% |

* Confirms 962fa0e on this season's games: the pre-snap look adds 3 to 4 points over the situation. Motion, box count and personnel add under 1 more.
* 1st and 10 improves the most: 62% to 68%. 3rd and 4th down is already 86 to 88% from the situation.
* Calibrated: plays the model calls 90%+ hit 95.5% in both years. nflverse's own xpass scores 71.4% and 71.8%, matching our situation model, which checks the pipeline.
* **In season PROE carries over:** a team's PROE in earlier games this season (min 150 plays, no lookahead) correlates 0.36 with its PROE in the next game (800 team games, 2025 and 2026). Top third of teams averaged 38.9 dropbacks vs 35.5 for the bottom third. So PROE to date belongs in the dropback projection even though it adds nothing to a single play call.
* Limits: dropbacks include sacks and scrambles. No book lines in this test, so it shows the volume read is real, not that it beats the book. That still needs logged closing lines and CLV (eod-grading.md).
