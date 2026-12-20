# Mobile / tablet UX fix (Claude, Dec 20 2026)

Display only. No data, grades, caps, filters or set math change.
Files: `desk/mobile-ux.css`, `desk/mobile-ux.js`. Jett wires them into index.html (RULES.md: Jett is the only index.html writer).

## What was broken (measured with Playwright: iPhone 13, Pixel 5, iPad Mini, 1366 desktop)
* Page rendered 690px wide on a 390px iPhone, so the browser shrank everything. After: 390px.
* Page length on iPhone: 452,804px. After: about 23,300px.
* Best Picks of the Day sat about 38,200px down, behind Upset Watch and Role Change (17k px each). After: about 2,400px, first section after the glance.
* Sticky nav on phone: 224px tall wrapped block, and the toolbar overlapped it. After: 52px swipeable row with the toolbar under it.
* `#opportunities` is missing `</section>`, so every later section was nested inside it. After: un-nested.
* Nav jumps landed behind the sticky bars. After: land right below them.

## Causes
1. Prop card tag row (`<div style="display:flex;gap:6px;...;flex-shrink:0">`) never wraps, so CONTESTED, Capped and ROLE CHANGE tags pushed cards wide.
2. Flex children with default `min-width:auto` let that stretch reach `<main>`.
3. `#opportunities` has no closing tag (index.html around line 567).
4. Mobile `.topnav` uses `flex-wrap: wrap` (16 links = 5 rows).

## What the layer does
* CSS: `min-width:0` on the flex chain, wrap the tag row, `overflow-x: clip`, one column glance on phone, swipeable nav, toolbar offset under nav, 12.5px text floor, 40px tap targets, tables scroll inside themselves.
* JS: lift nested sections out of `#opportunities`; move `#best` to the top; measure sticky heights for scroll offsets; nav click opens collapsed sections; clamp very long sections (Upset Watch, Role Change, Opportunities, Matchups, Board, Team Picks, EOD, Help) to about 2 screens with a Show all button; any search or league filter removes the clamp so no match is hidden; current section highlighted in the nav; back to top button.

## Wiring (small edits for Jett)
1. In `<head>`, after the main `<style>`: `<link rel="stylesheet" href="desk/mobile-ux.css">`
2. Before `</body>`, after the last inline script: `<script src="desk/mobile-ux.js"></script>`
3. Add `</section>` after `<div id="sharpbody" ...></div>` in `#opportunities` (the JS also fixes this at runtime, but the source should be right).

Tested: no page errors; search "mcdavid" shows all 14 matching cards with clamps off; Clear restores clamps; Show all expands.
