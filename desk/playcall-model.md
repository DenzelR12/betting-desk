# Play Call & Volume Model: per sport vetting

Written by Claude, Dec 20, 2026, at Denzel's direction ("Do it, and for each sport have their own way of how we vet it, use this along with everything else").
Builder: Jett (main desk + index.html). This file is the spec only. Sports: NFL, NBA, NHL, NCAAM, NCAAW. No UFL.

**Change log**
* Dec 20, 2026: three rule changes from the NBA and NHL backtests (desk/backtest.md, commit f445be5), approved by Denzel ("Yes do all"): NBA points Over gate (+3 gap and missing player confirmed OUT), NHL SOG support bar 0.4 to 0.3, PP1 demotion veto moved back to a proposal.

## The idea in one line

Predict the **volume** before the game (how many passes, runs, shots, touches a player or team will get) from signals we can see before the play, then grade props on that volume. Volume leads to opportunity, opportunity leads to a prop hit. Scoring streaks alone are trap shaped.

## How it plugs into everything else

This is a new layer, not a new desk. It feeds the analysts that already exist and follows every rule in RULES.md, analyst-concepts.md, trajectory-grading.md and upset-engine.md.

* **Usage** owns the volume projection for every sport and votes on it.
* **Matchup** owns the opponent and scheme reads (defensive shell, coverage scheme, line matching).
* **Stats / Trends** take the projection as one input next to L10/L5/L2 and the trajectory label.
* **Injury & Availability and Trade Impact** feed the "who's out, who gets the volume" bump first, before Usage votes (RULES Part 2.2).
* **Rest & Travel** feeds fatigue, rotation and goalie rest signals.
* **Live Bet** uses it only between quarters, periods and halves. Never next play: the stream delay kills it.
* **End of Day** grades the projection every night: projected vs actual volume, per sport, per signal.
* **Grok, news gate:** confirms lineups, PP units, inactives, minute caps, morning skate lines before lock.
* **Claude, data gate:** confirms every signal below has a source and a timestamp. A signal without data is an abstain, never a guess.

### The volume vote (all sports)

1. Build the projection from that sport's checklist below.
2. Compare it to the line's implied volume (or the player's season average when no volume line exists).
3. **Usage votes support** only when the projection beats the line's side by the sport's threshold below and at least 2 checklist items agree.
4. **Usage abstains** when 2 or more Tier 1 inputs are missing.
5. **Usage gets a veto** on an Over when projected volume is clearly down (player's role cut, minutes cap, backup QB, run heavy script) and on an Under when it is clearly up. This mirrors the RISING / DECLINING veto in trajectory-grading.md. (NHL PP1 demotion is not a veto; see the NHL vet rule.)
6. The projection never counts as a vote by itself toward 7 of 12. It is one analyst's direct read.

---

## NFL: run vs pass and team volume

**Feeds:** QB pass yards and attempts, completions, WR/TE targets and receptions, RB carries and rush yards, team totals.

### Tier 1: pregame (required)
* Team pass rate over expected (PROE), season to date, plus last 4 games.
* Spread and total. Big underdogs and high totals push volume to the pass. Favorites run more late.
* Starting QB confirmed (backup QB = run lean, lower pass volume).
* Inactives at 90 minutes before kickoff: OL, WR1/WR2, RB1.
* Weather: wind 15+ mph sustained or heavy snow = pass volume down, especially deep.

### Tier 2: role
* Snap share, routes run, target share, carries share, red zone share (trajectory-grading.md role metric).
* Play caller tendency by down and distance and by formation (shotgun rate, 11 personnel rate).
* Opponent defensive shell: two high safety rate pushes short passes and runs, single high pushes deep shots.
* Opponent pass and run defense, and how teams attack it (opponent's opponents' PROE).

### Tier 3: context
* Opening script tendencies for 1st quarter and 1st drive props.
* Pace: seconds per play, no huddle rate.

### Vet rule
* Projected team dropbacks vs the team's season average: **support only at a gap of 3 or more dropbacks**. At 2 the edge is thin. Translate to player props through target share or carry share.
* A pass volume Over needs Tier 1 to agree: PROE positive, game script expected to trail or a high total, QB confirmed, wind under 15.
* Never use next play run/pass for betting. Stream delay.

### Backtest (nflverse play by play, trained on 2022 to 2023, tested on 2024 to 2025 reg + post)

**Next play run or pass (69,404 test plays):**

| Model | Accuracy |
|---|---|
| Always guess pass | 60.3% |
| Situation only (down, distance, field, score, clock, timeouts) | 69.3% |
| + shotgun and no huddle | **73.1%** |
| + team PROE from last season | 73.1% (adds nothing) |

When the model is 80%+ sure (32% of plays) it is right 86 to 93% of the time. On 3rd or 4th and 7+ it is 92% pass. The hardest spot is 1st and 10 (66%).

Takeaway: the pre-snap look adds about 4 points over the situation. That is real but it is a live, seconds-before-snap signal we cannot bet in time. It is useful only as the base for pregame volume below.

**Pregame team volume (832 test team-games, week 5 onward):**

| Target | Season average error | Model error |
|---|---|---|
| Dropbacks | 6.56 | 6.29 |
| Rushes | 5.88 | 5.66 |

Model inputs: season-to-date average, PROE to date, spread, total, home. Side hit rate (does the actual land on the side the model leans vs the season average):

| Gap vs season average | Dropbacks | Rushes |
|---|---|---|
| 2+ | 65% (346 games) | 62% (350) |
| 3+ | **73%** (146) | 65% (187) |
| 4+ | **83%** (57) | 69% (90) |

Honest limits: this is against the team's season average, **not a book line**. Books already price spread and total, so the real edge vs a prop line will be smaller. It earns the right to vote, not to be called an edge. Next step is scoring it against stored closing prop lines once the desk logs them (RULES Part 1.4).

Also found: 7+ point underdogs threw **2 fewer** dropbacks than their average, not more. Bad offenses stall early. Do not assume "big dog = pass Over".

---

## NBA: who gets the shot

**Feeds:** points, rebounds, assists, PRA, 3PM, team totals.

### Tier 1: pregame (required)
* Official injury report, timestamped (RULES Part 1.1). Who's out is the single biggest volume signal.
* Projected minutes: L5 minutes trend, starter or bench, any minutes cap reported.
* Usage rate and FGA per 36, season and L5.
* Next-man bump: when a starter is out, the player's usage and FGA in past games without him (on/off). Needs 3+ games of sample, else say so.

### Tier 2: matchup
* Pace of both teams (possessions per 48). Faster game = more volume for everyone.
* Opponent scheme vs the player's play type: drop coverage feeds pull-up shooters, switching feeds isolation, blitz feeds the roll man's assists and points.
* Shot profile vs opponent allowed profile: rim / mid / 3PT frequency.
* Opponent defensive rebound rate (for rebound props) and opponent assist rate allowed.

### Tier 3: context
* Back to back, 3 in 4, travel (Rest & Travel).
* Blowout risk: spread 12+ cuts starters' 4th quarter minutes. This is the Dec 17 shape where props on big favorites went 0 for 7.
* Referee crew foul rate (FTA and pace), Grok sourced, labeled.
* Coach rotation habits: when the star sits and returns, foul trouble pull rules.

### Vet rule
* Projected minutes x usage must clear the line's implied volume by **10% or more** for support.
* **Points Over (next man up):** Usage supports only when projected points are **+3 or more** over the player's season average **and** the missing teammate is **confirmed OUT** on the timestamped official report. Questionable or doubtful does not count. (Backtest: +3 gap hit 69.5% on 82 calls vs a 47% base; the same calls without the who's out inputs hit 40%.)
* Minutes +4 or more over season average is the most reliable leg (78% on 277 calls). Rebounds +1.5 or more also clears (80% on 30). **Assists stay watch only** (45 calls) until the sample grows.
* A minutes projection under 28 on any points Over = Usage abstains unless the next-man bump is confirmed.
* Spread 12+ = Usage cannot support an Over on the favorite's starters.

---

## NHL: shots and ice time

**Feeds:** shots on goal, points, assists, goals, saves.

### Tier 1: pregame (required)
* Confirmed lines and PP units from morning skate (Grok, news gate).
* TOI and PP TOI, L5 vs season. TOI trend carries more of the edge than PP unit (backtest).
* Shot attempts per 60 (Corsi for), L10 vs season.
* Starting goalie confirmed, both teams (saves props, and opposing goalie quality for points).

### Tier 2: matchup
* Opponent shots allowed per 60 and xGA trend L10.
* Home last change: a home coach who hard matches a checking line against the player's line cuts his shots.
* Offensive zone start share and faceoff win rate.

### Tier 3: context
* Score effects: trailing teams shoot more. A big underdog's top line gets more 3rd period volume; a big favorite's top line less.
* Back to back, travel, and backup goalie on the 2nd night.

### Vet rule
* Projected shot attempts x the player's shots-on-goal rate must clear the line by **0.3 shots or more** for support. (Backtest: Overs at +0.3 hit 57.4% on 507 vs a 44.5% base; Unders at 0.3 hit 66% on 810 vs a 55.5% base.)
* **PP1 demotion is a proposal, not a veto.** The backtest showed no signal on 46 demotion games. Log it and grade it nightly; it becomes a veto only if it shows lift over 50+ graded props. PP1 promotion is a small plus (54.8% on 217), one input, not a support by itself.
* Line not confirmed at morning skate = Usage abstains until it is.

---

## NCAAM and NCAAW: college volume

**Feeds:** points, rebounds, assists, PRA, team totals.

College data is thinner, so the bar is stricter.

### Tier 1: pregame (required)
* Who's out. Use team reports and beat writers; many programs post no official report. If no timestamped source exists, Injury & Availability abstains (Grok news gate confirms).
* Minutes and starts, L5 vs season.
* Usage rate and FGA share.
* Transfers and class progression stepping into bigger roles (analyst-concepts.md, college trap shape).

### Tier 2: matchup
* Tempo of both teams (possessions per 40). College tempo spreads are much wider than NBA.
* Opponent zone rate (zones cut rim volume and raise 3PA) and press rate (raises turnovers and pace).
* Opponent defensive efficiency rank and rebound rate.
* Level gap: a power conference team vs a low major. Blowout risk cuts starters' minutes.

### Tier 3: context
* Travel and rest, conference tournament stacks of games.
* Home court is a bigger factor in college than pro.

### Vet rule
* Same 10% volume bar as NBA, **plus** at least 5 games in the current role (sample floor).
* Spread 15+ = Usage cannot support an Over on the favorite's starters.
* NCAAW: same rules, and say plainly when stat sources are missing rather than borrowing men's numbers.

---

## Data needed

| Sport | Source | In the desk now? |
|---|---|---|
| NFL | nflverse play by play (free): PROE, xpass, shotgun, no huddle; FTN charting for motion and play action; inactives | No. Backtest above ran from the public files. |
| NBA | Official injury report (have), minutes and usage game logs, on/off splits, pace, opponent scheme data | Injury yes; game log role metrics no (same gap as trajectory-grading.md s.5) |
| NHL | Morning skate lines and PP units (Grok), TOI and PP TOI logs, shot attempts per 60, starting goalies | Partial |
| NCAAM / NCAAW | Minutes and usage logs, tempo, zone and press rates | No |

Until a source lands, the matching checklist item is an abstain, printed as "no data", never guessed.

## Scoring

End of Day logs for every graded prop: projected volume, actual volume, line, result. Kept per sport and per signal, so we learn which signals carry weight. A signal that does not beat the season average over 50+ settled props gets dropped.

All backtest numbers above are vs season averages, not book lines. Books move when a starter sits, so none of these signals is called an edge until it holds over 50+ props graded against the closing line.

## Not in scope

* Next play live bets in any sport. The stream delay kills them.
* Changing the 7 of 12 bar or adding a 13th analyst. That would be a rule change for Denzel to approve.
