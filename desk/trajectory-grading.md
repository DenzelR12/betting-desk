# Trajectory + Trap Grading Spec

Grading side spec for desk/analyst-concepts.md. Written by Claude, Dec 19, 2026, at Denzel's direction. Applies to NBA, NFL, NHL, NCAAM, NCAAW, every player.

## 1. Trajectory label (every graded prop)

Compute two deltas:

- **In season:** `T_in = (L5 - season avg) / season avg` on the stat, and the same on the role metric.
- **Season over season:** `T_yoy = (this season role metric - last season role metric) / last season role metric`.

Label:

- **RISING:** role metric T_in >= +10% or T_yoy >= +15%, and L5 stat >= season avg.
- **DECLINING:** role metric T_in <= -10% or T_yoy <= -15%, and L5 stat <= season avg.
- **FLAT:** anything else.

Role metric by sport: NBA minutes + usage + FGA. NFL snap %, routes, targets, carries, red zone touches. NHL TOI, PP TOI, line slot. College minutes, starts, usage, plus a transfer / class flag.

## 2. How the label changes the grade

- **Projection:** RISING uses `0.5*L5 + 0.3*L10 + 0.2*season` instead of the season average. DECLINING uses the same weights. FLAT keeps the current blend.
- **Under/Less on RISING:** Stats and Trends cannot vote support. Usage gets a veto. The take must say "season average is stale, role is growing".
- **Over/More on DECLINING:** same rule, mirrored.
- **Over on RISING / Under on DECLINING:** may count as the trajectory reason for support, but never alone.

## 3. Trap shape

- Bookmaker and Market mark a leg **PROMOTED** when Grok flags it as a community or feed favorite (labeled Grok social) or the book is running a promo on it.
- **TRAP SHAPE = Under/Less + RISING + PROMOTED.** It is printed on the card and barred from Best Picks and every set.
- PROMOTED alone: Bookmaker and Market need a direct reason beyond the average before support.
- Opportunities: an RLM move toward a PROMOTED side is labeled "herd", not an opportunity.

## 4. Counting rule (fix found Dec 19)

"No direct read / Tier 3 borrowed evidence" votes do not count toward the 7 of 12 bar. On the 5:59am ET board, 81 of 365 support votes were borrowed. Arrinten Page PRA More 20.5 showed 8 of 12 but only 2 were direct reads.

## 5. Data needed (not in the stores yet)

1. Per game logs this season with the role metric (not just stat averages). Board today has only sa, L10, L5, L2 on the stat.
2. Last season per game averages of the stat and the role metric, per player.
3. Rookie / transfer / class year flag.
4. Grok PROMOTED flags keyed by player + stat + side.
5. Saturday GAMECTX and MARKET splits, so team calls and RLM Opportunities exist for the day.

## 6. Interim, until the data lands

Use the stat as a proxy: L5 vs season avg at +/-15% gives RISING / DECLINING, labeled "stat proxy, role data missing". Never guess a prior season number.
