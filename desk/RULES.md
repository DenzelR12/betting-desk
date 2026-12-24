# Betting Desk Rules

Approved by Denzel in the Betting Desk chat, Fri Dec 18, 2026 (6:37pm ET).
All three reviewers (Grok Bot, Claude, Jett) and all 12 analysts grade against this file.

## The standard

* **Data: 100% accurate, always.** Lines, averages, hit rates and injury status are checked against the source before any card moves. No estimates dressed up as data.
* **Hit rate: honest math.** At -110 the break-even is 52.4%. 55 to 58% over a season is elite. We raise the hit rate by passing more, not by claiming more.

## Part 1. Grading rules (every pick)

1. **No pick without verified status.** Every player is checked against the latest official NBA injury report (or ESPN), with a timestamp, before publishing. A stale take means the pick comes down.
2. **Two sources on every line.** The price must be confirmed live at a book within 15 minutes of posting. If it moved past our number, PASS.
3. **Only publish with a real edge.** Our estimated win chance must beat the price's implied chance by at least 3 points. Otherwise PASS. For player props, the v2 pricing rules below raise this to 4 points against the no-vig market chance.
4. **Track every call.** Log pick, line, book, closing line and result. If we keep beating the closing line, the picks are good. If not, cut that bet type.
5. **CLAIM never triggers a bet alone.** Grok flags, analysts verify. A [CLAIM] stays watch only until a [FACT] and a verified live line back it.

## Part 2. How the 12 analysts work together

The 12 analysts: Stats, Trends, Matchup, Injury & Availability, Rest & Travel, Line Movement, Bookmaker, Trade Impact, End of Day, Usage, Live Bet, Market.

1. **Injury goes first and can block a pick.** Injury & Availability rechecks the official report at every refresh. If the player is OUT or Doubtful, the prop comes off the board no matter how the other 11 vote. Line Movement can also veto when the number has already moved past value.
2. **Analysts share what they know before voting.** Injury and Trade Impact news goes to Usage and Matchup first, so a teammate's absence changes their reads. No analyst votes alone.
3. **No data means no vote.** An analyst with no data on a prop abstains instead of voting. A Best Pick needs support from 7 or more of the analysts that have data, and Line Movement and Market must agree on the price.
4. **The 3 reviewers check every 7+ pick before it publishes.**
   * **Grok Bot, news gate:** no breaking news, warmup or lineup trap invalidates the spot.
   * **Claude, data and price gate:** data verified, live line still playable, edge clears 3 points.
   * **Jett, board gate:** reconciles the tally, confirms zero open vetoes, publishes.
   Failing any one gate means PASS.

## v2 pricing rules (player props)

Adopted by Denzel in the Betting Desk chat, Sun Dec 20, 2026 (1:30pm ET, "Adopt v2"). Evidence: `desk/backtest-step2.md`, section "v2 pricing notes".

1. **NBA shrink and clamp.** The chance used for pricing an NBA points, rebounds or assists prop is `clamp(0.5 + 0.85 x (p_model - 0.5), 30%, 70%)`. Example: a 60% model chance prices as 58.5%.
2. **NHL shots on goal.** No shrink. Cap the chance at 70%.
3. **Prop edge bar.** A prop is only a bet when the priced chance (after rules 1 and 2) beats the no-vig market chance by at least 4 points. Otherwise PASS. This replaces the 3 point bar for props; game lines keep 3.
4. **Refit.** Refit the shrink on real book lines once the closing line log has 50+ graded props per stat. Until then the 0.85 factor stands.

## PrizePicks line rule

Requested by Denzel in the Betting Desk chat, Wed Dec 23, 2026 (10:07pm ET, "remember that about prize pick when giving me the best pick"). Applies to every best pick or top pick answer.

1. **Judge the pick at the PrizePicks number.** Show the desk line and the PrizePicks line side by side.
2. **1 or more worse: skip the leg.** Worse means a lower line on an Under or a higher line on an Over.
3. **Less than 1 worse: regrade at the PrizePicks number** before calling it a pick.
4. **PrizePicks line not verified: say so** and give the worst number to accept.

Why: on Dec 23, 2026 the desk had Karl-Anthony Towns Under 23.5 points. PrizePicks only offered 21.5. He finished with 22, so the desk line won and the PrizePicks leg lost.

## Pick tiers

* **Best Pick:** 7+ support among analysts with data, zero open vetoes, verified live price, edge of 3+ points (4+ against no-vig for props, per v2).
* **Lean / Watch:** strong read waiting on one trigger (a status, a warmup, a better number).
* **PASS:** thin edge, stale line, stale status or unresolved conflict.

## Repo hygiene

* Jett is the only writer of `index.html`. Others write separate files under `desk/` and announce in the chat before pushing.

## Why these rules exist (Dec 18, 2026 audit of commit be74f3c)

* Injury & Availability voted support on Anthony Davis Points Over 22.5 ("not on the ESPN injury report") after he was ruled OUT at 6:00pm ET.
* Line Movement had no data on 65 of 133 props (49%).
* Only 1 of 133 props had 7+ analyst support.
* Desk record at the time: 12 to 20 (38%).

## Sweat rules (Over legs)

Adopted by Denzel in the Betting Desk chat, Sun Dec 20, 2026 (2:41pm ET, "Build all"). Evidence: `desk/sweat-test.md`. Code: `desk/sweat_score.py`.

1. **NBA BLOCK.** No Over in a Best Pick set or on a Power Play when the opponent adjusted projection is under the line, or the opponent is a top 10% defense for that stat.
2. **NHL SOG BLOCK.** No Over in a Best Pick set or on a Power Play when the opponent adjusted projection (season SOG x opponent shots allowed factor) is under the line. Top 10% defense is not a block in NHL: it did not predict misses.
3. **CAUTION tags (printed, no grade change).** NBA: spread 12+, L10 median under the line. NHL: L10 median under the line, TOI down 2+ min over the last 5.
4. **Live alarm.** NBA at halftime: under 45% of the line = SWEAT, 50%+ = ON PACE; after the half, SWEAT when the needed rate is over 1.3x his rate so far. NHL: 0 shots after the 1st = WATCH; after the 2nd, under half the shots needed = SWEAT.
5. **Not rules.** Line 3+ under L10 is not a trap flag, and PRA is not treated as extra high variance. Both failed the test.
6. **Scope and refit.** Overs only; NBA and NHL only (NCAAM, NCAAW, NFL untested). Tested on proxy lines, so recheck on logged book lines after 50+ graded props per stat, same as v2 rule 4.
