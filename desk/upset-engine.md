# Upset Engine: desk votes behind Upset Watch

Written by Claude, Dec 19, 2026, at Denzel's direction ("Fix" on the Upset Watch gap).
Builder: Jett (main desk + index.html). This file is the spec only.

## The gap being fixed

Upset Watch v1 is computed on the page from stored data. The main desk runs no upset engine, so a flag has no analyst votes behind it. Every other call on the desk goes through the 12 analysts; upset flags must too.

## How it works

For every game, the main desk runs one upset question past the 12 analysts: **is the favorite at real risk of losing or failing to cover?**

Each analyst answers one of three ways, same as props (RULES.md Part 2.3):

* **RISK**: its own data points at the underdog. Must cite the number.
* **SAFE**: its own data backs the favorite. Must cite the number.
* **ABSTAIN**: no data. No data means no vote. Abstains are printed, never counted.

### Which analyst owns which signal

| Analyst | Votes RISK when |
|---|---|
| Line Movement | line moved 10+ cents (ML) or 1+ point (spread) toward the dog since open |
| Market | REVERSE or SHARP MONEY toward the dog (needs splits, abstains while null) |
| Bookmaker | favorite is the heavily promoted / public side (trap lens, analyst-concepts.md s.2) |
| Injury & Availability | a favorite starter or leader OUT/Doubtful, dog at full strength |
| Trade Impact | recent roster move weakens the favorite's rotation |
| Rest & Travel | favorite on B2B or 3 in 4, or long road trip, dog rested |
| Stats | favorite's road (or venue) margin is flat or negative, sample size printed |
| Trends | dog covering/winning recent form, favorite failing to cover recent form |
| Matchup | dog's scheme or pace troubles the favorite (verified COACHES data only) |
| Usage | dog's key players on a rising trajectory (last 2 vs season avg, analyst-concepts.md s.1) |
| Live Bet | abstains pregame; votes in game only |
| End of Day | votes RISK if Upset Watch has been right on this flag shape at a 55%+ rate over 20+ settled flags, SAFE if under 45%, otherwise abstains |

### Levels

* **ALARM**: RISK from 4+ analysts with data, covering at least 2 different families (market, availability, form, matchup), and RISK votes outnumber SAFE votes. Or Line Movement and Market both RISK on a REVERSE toward the dog.
* **WATCH**: RISK from 2 or 3 analysts with data, or 4+ in a single family.
* **No flag**: under 2 RISK votes, or SAFE votes outnumber RISK.

Why 2 families: line drift plus a flat road split is really one weak story told twice. Today's v1 ALARMs on TB @ TOR and SJ @ VAN are that shape and should be WATCH under this bar.

### Gates (RULES.md Part 2.4)

Before an ALARM prints:

* **Grok, news gate**: no news that kills the flag (injured player cleared, lineup confirmed).
* **Claude, data gate**: each cited number checked against the feed, timestamps under 15 minutes for lines and injuries.
* **Jett, board gate**: tally reconciled, publishes.

## What the page shows

Each flag prints the tally, for example: **ALARM, desk votes 5 RISK / 2 SAFE / 5 abstain**, then each RISK and SAFE vote with its cited number. Remove the "no desk votes behind the flags" disclaimer only once the engine output is what renders.

## Scoring and limits

* Stored daily, settled by End of Day: dog won / dog covered / favorite covered. WATCH and ALARM records kept separate, plus a record per analyst so we know whose RISK calls are worth anything.
* v1 stays display only. Using flags to cut Best Picks legs or block sets is a rule change for Denzel to approve, not part of this fix.
* An upset flag is a loss filter, not a bet on the dog. A dog bet still needs the normal 7 of 12 gate and a 3 point edge.
