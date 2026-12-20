# Role-change flags: settlement and evidence bar

Status: spec, adopted for measurement on 2026-12-20 (owner "Commit", m_ab323a4121174eff).
Scope: v1 role-change scan (built by Jett). v1 changes NO grades, caps, or set-selection math.
Flags are stored and settled nightly to build a track record first.

Summary: settle every flag at EOD and record whether the role actually showed up.
A pattern must reach 50 settled flags over 10+ slates, and its worst-case hit rate
must beat the payout breakeven, before any leg from it can anchor a set.

## 1. EOD settlement (per flag)

Store and settle:

- **Result vs the line at flag time:** HIT, MISS or PUSH.
- **VOID instead of graded** if:
  - the flagged player DNPs, or plays under half his projected minutes for a non-role reason (injury, ejection), or
  - the teammate's OUT status was reversed before lock.
- **Role realized?** Did his minutes, usage or snaps actually rise past his season average?
  This separates "role came true but the line was fair" from "role never came true".
  Different failures, different fixes.
- **CLV:** line at flag time vs closing line. A move toward our side is evidence of mispricing, even on a miss.
- **Control:** that night's hit rate for all unflagged props of the same sport + market + side.
  A flag counts as edge only if it beats the control, not 50%.

## 2. Pattern key

`sport + market + side + trigger` where trigger is `split` (with/without split) or `usage` (Usage read).
Each key keeps its own record. NBA points Overs from a split are a different pattern
from NFL rush yards from a Usage read.

## 3. Bar before a pattern may ANCHOR a set

All of:

- **50+ settled flags** (matches the 50-case rule for new features).
- **Spread out:** 10+ different slates, 30+ different OUT-player events, no single player
  over 20% of the flags. Three legs off one injury on one night are one event, not three.
- **Hit rate:** Wilson 95% lower bound clears the per-leg breakeven of the entry type being built.
  Example: 35 of 50 (70%) gives a floor of about 56%. That clears a 6-pick Power
  (about 54.7% per leg) but not a 2-pick Power (about 57.7%).
- **Beats the control by 5+ points.**
- **CLV positive on 55%+** of flags.
- **Role realized on 70%+** of flags. If not, the scan is picking the wrong player;
  fix upstream, do not lower the bar.

## 4. 7+ of 12 bar or its own bar?

Standing rule (owner): 7+ of 12 makes a top pick, and borrowed Tier 3 fallback supports
do not count toward the 7. That rule stays in force.

Measurement in v1: track two buckets per pattern, **flag + 7+** and **flag + under 7**.
Each is measured against the bar in section 3. Reason: the role edge sits where
season-average analysts lag, so role legs may often grade under 7.

**Owner decision (open):** whether a graduated "flag + under 7" pattern may ever anchor
a set without the 7+ bar. That is a rule change and is the owner's call. Until then,
only "flag + 7+" can anchor.

Rules that hold either way: no OUT or GTD vetoes, sweat rule clear (no BLOCK),
live price verified, at most 1 role anchor per set.

## 5. Anti-overfitting

- Thresholds are locked before counting starts. Only flags logged after the lock count. Nothing backfilled.
- Changing any threshold resets that pattern's count to zero.
- Demotion: if the rolling last 30 settled flags drop under breakeven, the pattern returns to watch only.
- No graduation on one night (the 10-slate minimum forces this).
- Rough timing: NBA could reach 50 in 2 to 4 weeks; NFL will take most of the season.

## 6. Social early-warning (Grok feed)

`CLAIM/SOCIAL` alerts may put a player on watch and log the line at alert time for CLV.
They never anchor a set and never count as FACT until the official injury report or
lineup confirms. Only FACT-triggered flags are settled into a pattern's record.

## 7. Fields on each stored flag

- flag-time line, closing line
- final stat, minutes or snaps
- OUT player ID
- pattern key
- desk vote count (and which bucket: 7+ or under 7)
- OUT status at lock
- settlement: HIT / MISS / PUSH / VOID, role_realized (bool), control hit rate for the night
