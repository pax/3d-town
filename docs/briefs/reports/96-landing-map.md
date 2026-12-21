# Report 96 — Landing page as a map

Branch `brief-96`. Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-96/` (`map-1280x800.png`, `map-1920x1080.png`, `map-1024x768.png`, `map-390x844.png`, `hover-brasov-1280x800.png`, `list-1280x800.png` and `list-1280-full.png` for the old card list, `e2e-fixture.log`).

## Positions
`manifest.json` > `origin.lon/lat` (the scene origin; the landing already fetches each manifest). No change to `index.json`. A place without a valid origin shows as a card in a list under the map (`#landing-unplaced`).

## Outline
Pinned GISint layer `uat-ancpi.ro.20261221` (ANCPI UAT limits, data.gov.ro, CC BY 4.0). `scripts/make_landing_outline.py` dissolves the 3186 UATs, simplifies at 0.012 degrees, rounds to 0.01 degrees, keeps the outer ring. File `viewer/public/landing-outline.json`: 7,073 bytes, 497 points, with source and licence inside. The credit line on the landing now names ANCPI, CC BY 4.0. Enclaves are dropped; the Danube delta is part of the main ring.

## Layout method
The map rectangle is the largest one (aspect of the projected outline) that leaves at least n free card cells in a grid; the n free cells nearest to it take the cards. Cards go to cells by angle with the best cyclic shift, then a swap pass lowers a cost (1000 per line crossing, 1000 per line over another card, 300 per line near another dot, plus line length). Dots nearer than 10 px are pushed apart (Mamaia/Constanța are about 7 px apart at true scale); no random number, so two runs give the same result. The projection is equirectangular with cos 46 degrees, shared by outline and dots (`landing-map.ts`).

## Tests
- vitest: 173 pass (13 files; 10 new in `tests/landing-map.test.ts`: projection, no overlap/no covered dot for 16 real and 30 synthetic places at two widths, stability, Mamaia/Constanța apart, zero crossings for the 16, edge cases).
- e2e `TOWN=fixture`: ALL PASSED, 120 PASS. The landing block runs on any TOWN; I did not run a second town (it adds time and the landing checks do not depend on the town). New checks: map on at 1280, 16 cards without overlap (measured boxes), no card over a dot, each card has line and dot, Tab reaches 16 places, hover lights line and dot, dot click opens the town, phone: no map and index order, no outline request on phone, missing manifest + missing outline give all cards and no script error.
- `pnpm build` (strict tsc) passes.

## Shared files: exact changes
- `viewer/index.html`: the `<ul id="landing-list">` is wrapped in `<div id="landing-stage">`; the credit line gains "Conturul țării: © ANCPI, CC BY 4.0." (landing part only).
- `viewer/src/landing.css`: 24 lines added before the `@media (max-width: 600px)` rule (map rules). The existing rules are unchanged.
- `viewer/scripts/e2e.mjs`, block 15 only: two checks (ids, names) now compare sorted lists, because in map mode the DOM follows the ring clockwise (Tab walks round the map); the list below 900 px keeps index order (new phone check). New checks are inserted before `const first = ids[0]` and in the phone part. Nothing removed.
- `main.ts` and `style.css`: not touched (landing styles are in `landing.css`).
- `viewer/src/landing.ts`: import, `origin` in `Facts`, `items` and `setupMap(...)` appended.

## What I saw
- 1280 x 800: all 16 visible at once; the outline is clear; cards are 144 px wide (the old list shows 8 of 16 at about 327 px wide in the first screen, 1758 px page height). The map shows the whole offer and where each place is; the list shows the pictures far better. The map page is 700 px high and fits the screen. Honest verdict: better as an overview, worse as a picture gallery; thumbnails are 2.3x narrower, and text facts wrap to two lines.
- Crowding: the eight places near Brașov give a bunch of dots in the middle with unlabelled dots (names only where no other dot is within 52 px) and lines that fan to both sides; they do not cross, but the left side has several long near-horizontal lines. Hover lights the right line and dot (see hover picture), which is what resolves this.
- 1920 x 1080: best result. One column of cards each side plus a top row; lines long but clean; names on most dots.
- 1024 x 768: the map is small (about 400 px wide), cards dominate; still readable but the weakest wide case.
- 390 x 844: the card list as before, no outline request.
- Lines end at the nearest point of the card box, sometimes at a corner, which looks slightly arbitrary.

## Measured vs assumed
Measured: card overlaps 0, covered dots 0, crossings 0 (16 real places, unit and e2e), outline size, e2e counts. Assumed: the 900 px breakpoint; 144 x 144 cards; the map height is set from `window.innerHeight` at load and resize (not tested on very tall or very short windows beyond the four sizes). The Mamaia dot is pushed up to about 4 px from its true place. Not tested: a real second town e2e, Safari.

## Decisions for the overseer
- Default is the map from 900 px. If the owner prefers pictures, the card list can be kept as the default with the map as a view toggle.
- Wide screens with `rows` chosen from window height can leave blank space below the map (1920 x 1080).
- `docs/backlog.md` not edited (brief rule).
