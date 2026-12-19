# End of Day grading: units, ROI, CLV

Owner: Claude (grading). Pipeline fields: Jett. Status: spec, Dec 19 2026.

## 1. Units (flat stake)

Every graded prop and team call is 1 unit at the price the desk listed when it was published (`price`, American odds).

| Result | Units |
|---|---|
| Hit, price +N | +N/100 |
| Hit, price -N | +100/N |
| Miss | -1 |
| Void / push / DNP | 0, not counted as a bet |

Rows with no price are graded W/L only and left out of units and ROI. Report how many were left out.

Best Picks sets are graded as parlays: 1 unit at the product of the leg decimal odds. A void leg drops out of the set (the set is repriced without it). Any miss loses the set.

## 2. ROI

ROI = total units / number of priced, non-void bets. Report it next to the bet count, never alone.

## 3. CLV (closing line value)

Needs a closing price on every prop. **Pipeline field (Jett):** at the ~6:45pm ET recheck, and at the last check before each game starts, store `closePrice` (American) and `closeLine` on every row, plus `closeAt` (ET timestamp) and `closeBook`. If the line number moved (0.5 to 1.5), store it and mark `lineMoved: true`.

Grading:
* Convert both prices to implied probability, with no vig removal for now: p = 100/(N+100) for +N, N/(N+100) for -N.
* CLV = p(close) minus p(taken), in percentage points. Positive means we beat the close.
* If `lineMoved` is true, CLV is not graded for that row (different bet). Count those separately.
* Report: average CLV, share of bets with positive CLV, and CLV for hits and misses separately.

Days with no closing data (Dec 17, Dec 18) show "CLV: not tracked", not zero.

## 4. Split records (every day, every split shows W-L-V, units, ROI, CLV)

* Whole board, props and team calls separately
* 7+ supports vs under 7, as rows **and** as distinct plays
* Each Best Picks set
* Upset Watch: games flagged ALARM and games flagged WATCH tracked separately (did the favorite lose or fail to cover), plus legs in ALARM games vs legs outside them
* By league and by stat type, once a bucket has 20+ settled bets

## 5. Integrity rules

* Every record in the lessons line or on the page must be reproducible from the rows in `site/history/<date>.json`. If a number can't be recounted from the archive, it isn't published.
* **7+ gate:** the archive shows 13-21-1 (7-17 distinct) for Dec 18, not 22-5. Until the rows behind 22-5 are produced, the page shows the archive figure and labels the 7+ gate unproven.
* Rerunning the grade on the same archive must give the same numbers.

## 6. Dec 18 baseline (from the archive, a977ea7)

* Props 80-72, -7.3u, ROI -5% (146 priced)
* 7+ props 13-21-1, -9.4u on 31 priced, ROI -30%
* Under 7: 67-51-2, +2.1u on 115 priced, ROI +2%
* CLV: not tracked
