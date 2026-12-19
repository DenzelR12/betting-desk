# Desk audit checklist, Dec 19, 2026

From Claude's audit of the live build (Jett's 12:59pm commit), requested by Denzel ("Full audit").
Builder: Jett. Items 1 to 4 are bug fixes. Items 5 and 6 are PROPOSALS awaiting Denzel.

## Bug fixes

- [ ] **1. Slate tiles filter.** Tapping NBA, NHL or Men's CBB in Today at a Glance filters the board to that league, same as the league chips.
- [ ] **2. Search covers everything.** Search also filters Best Picks, Team Picks, End of Day and Upset Watch. Searching a player shows whether he is in today's best set.
- [ ] **3. Best Picks up front.** Best Picks and Builder render directly under the toolbar. Check at phone width.
- [ ] **4. No stale labels.** Season averages refreshed for today (no "checked Thu Dec 17"). Live Window shows correct day and time (Kings @ Blue Jackets is Sat, not Thu).
- [ ] **4b. Upset engine.** Upset Watch flags carry desk votes. Spec: desk/upset-engine.md.

## PROPOSALS awaiting Denzel (not to be built until he approves)

- [ ] **5. College football.** Add NCAAF to the desk (today's CFP games are missing).
- [ ] **6. Rule changes.** Publish only at 3+ point edge (already RULES.md Part 1.3, enforce on Best Picks). Drop 0.5 lines at -160 or worse. Cap sets at 3 or 4 legs. Track closing line value.

## Done means

Verified on the live page at phone width, with today's data, not from build logs.
