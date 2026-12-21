# Report T05 — Area scene: polish batch

Brief: `docs/briefs/T05-polish.md`. Date: 19 December 2026. Branch `trails`. Session: Sonnet 5.5.

Labels: **measured** (a command of this session gave the number), **assumed** (my judgement), **not checked**.

Commits (one for each item): `98eadf2` (1), `c2572eb` (2), `8ed936f` (3), `f2aeeb1` (4), `2d6a511` (5), `de51212` (6), `5ca2f6c` (7), `f97ee4c` (8), `9d8f407` (e2e fix after the framing). This report follows in its own commit.

Release: `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T05/release/`, linked as `viewer/public/towns/poiana-brasov`. Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T05/shots/` (`before-T03/`, `after-T05/`, summer and winter, desktop 1280 × 800 and phone 390 × 844; item folders `wv1..3`, `after3`, `after4`, `after5`, `after6`, `before8`, `after8`). I looked at the ones named below.

## 1. Lift cable under the ground

**Changed.** `trails._lift`: after the supports of section 5.2, a span with a clearance under 3 m (`MIN_CLEARANCE_M`) and a length of at least 60 m (`MIN_SPAN_M`) gets a support at its lowest-clearance point (height of the lift kind). The two halves are tested again until each span has 3 m or is shorter than 60 m. A vertex carries `added`; the lift record has `n_added`; `stats.routes.supports_added` counts them. The build log shows the added supports.

**Measured (clearance of each lift, from the build logs).** Only area scenes change.

| Lift | Span max before → after | Lowest clearance before → after | Added |
|---|---|---|---:|
| Kanzel (cable car) | 957 → 957 m | 4.0 → 4.0 m | 0 |
| Capra Neagră (cable car) | 827 → 827 m | 3.8 → 3.8 m | 0 |
| Ruia (chair) | 296 → 296 m | 3.7 → 3.7 m | 0 |
| **Postăvarul Expres (gondola)** | 474 → 396 m | **−0.9 → 4.0 m** (9 samples under the ground → 0) | **1** |
| Kanzel (platter) | 55 m | 2.4 → 2.4 m (all spans under 60 m: no change by the rule) | 0 |
| Stadion (platter) | 61 m | 3.7 → 3.7 m | 0 |
| Lupului (I) (chair) | 155 m | 4.0 → 4.0 m | 0 |
| Ruia (platter) | 63 → 63 m | 1.9 → 3.6 m | 1 |
| Subteleferic (platter) | 56 m | 3.9 → 3.9 m | 0 |
| Bradul (platter) | 58 m | 4.0 → 4.0 m | 0 |
| Slalom (platter) | 65 m | 3.6 → 3.6 m | 0 |

`supports_added` = 2; supports 61 (was 59). Release changes: `manifest.json`, `routes.json`, tiles `3_3` and `3_4` (the lifts layer); the other 50 files are identical to the T03 release (measured with `cmp.sh`).

**Identity (measured).** Brașov and Sibiu rebuilt with this code: all files identical to `trails-T02/after/` (28 and 3 files, 0 differences; manifest compared without `built`).

**Tests.** `tests/test_trails.py`: 30 passed. The old test "a cable over a ridge is not corrected" is replaced by "added supports until 3 m or a short span" and a test for a short span and a clear cable.

## 2. Winter bands at the home zoom

**Variants compared** (pictures in `shots/wv1..3`, home and slopes): (1) dark wooded ground: snow share x0.3 where the albedo is dark (luminance under about 0.18 to 0.26), tree frost 0.2 instead of 0.5; (2) variant 1 plus white 0.99 for the bands and a pale blend of 0.45 instead of 0.62 on open ground; (3) variant 2 plus another 25 % darkening of wooded ground. A thin dark band edge was **not** tried: the overview mesh has no edge data and a tile edge would need geometry.

**Kept: variant 2.** Variant 1 left the open ground too pale; variant 3 made the forest nearly black and lost the winter feeling. In `slopes.png` (zoom 1.3) the bands are white on a dark forest and read clearly. At the home zoom the bands of the main resort slopes are a visible pale strip against the dark forest, which they were not before (`before-T03/winter/home.png` against `after-T05/winter/home.png`).

**Still wrong.** At the home zoom the bands are narrow (30 m on a 40 m overview grid) and show only where several pistes lie together. The thin ones are lost. The scene as a whole looks less snowy than before; I judged the contrast more useful (assumed; a taste decision for the owner). The luminance threshold assumes that vertex colours reach the shader in linear space; I did not verify this, I saw that the forest was caught and the meadow was not.

## 3. Label overlap

**Changed.** `chooseLabels`: a label box has a margin of 3 px, and the marker dot of each placed label is an obstacle (before: boxes only). The test runs on each frame, so a hidden label shows again when there is room (unit test). At the home view the label "Yager Chalet" (hut, lower priority than the peak Postăvaru and next to Cabana Postăvaru) is now hidden; no two labels touch (`after3/home.png`). Unit tests: margin, marker dot, reappearance (3 new).

**Not checked.** Other zoom levels by picture: the home view and one zoomed view only.

## 4. Elevation profile

**Changed.** `routeProfile`, `profileSvg`, `profileIndexAt` in `routes.ts` (pure, tested: 4 tests). The card of a route with a `chain` shows an SVG: distance on x, height on y, minimum and maximum labelled, length at the right. A hover (mouse) or a touch on the profile draws a cursor on the SVG and an orange dot on the route in the scene (`Trails.probe`). A mouse leaving clears the dot; a touch keeps it until the route changes. No chain, no profile. Height is the line vertex height plus `origin.elevation` of the manifest.

**Picture:** `after4/route.png` (the profile of Prăpastia Lupului with the cursor at 60 % and the dot on the route).

**Weak.** The profile covers the chain, which covers at least 90 % of the route: 5.93 km against 6.44 km in the card for that route. The card does not say this (spec section 11 notes it). The profile uses the simplified 3D vertices (0.5 m tolerance), so its minimum and maximum can differ by under 1 m from the card.

## 5. Phone: the route is above the sheet

**Changed.** `frameRoute` in `main.ts`, called after a click on a line. Free area: above the sheet on a phone, right of the card on desktop. The view moves when less than 95 % (phone) or 50 % (desktop) of the route vertices lie in the free area; it zooms out when the route is larger than the free area, then pans (two passes, because the ground height under the centre changes). A route that a link names does not move the view.

**Pictures.** `after5/phone.png` and `phone-c.png` (a 13 km route: the whole route above the sheet), `after5/desk-off.png` (desktop, route mostly off screen: framed right of the card). `after-T05/summer/phone-click.png` and the winter one: the red route above the sheet.

**Weak.** The phone sheet is tall now (46 % of the height, with the profile): on a small phone the free area is about 55 % of the screen. The route end at the scene edge is cut by the scene, not by the framing. The e2e checks that click twice had to recompute the line position after the first click (the view moves); this is a changed behaviour that I recorded in section 11 of the spec.

## 6. Legend size

**Changed.** The legend (inside the layer menu) lists only the marks and piste colours of the lines drawn in the view now. A line has the colour of its first route, so only that route counts (`Trails.routesOnScreen`). It rebuilds when the menu opens and 250 ms after the view changes. The heading is "Legendă (ce se vede pe ecran)". At the home view all 13 marks and 3 piste colours still show (16 rows); at zoom 1.3 on the resort 6 marks and 3 piste colours (`after6/menu-phone-zoom.png`).

**Weak.** The home view still shows the full legend. I did not fold it.

## 7. `fixture-area`

**Changed.** Building 3 of the fixture moves from (45, 5) to (−10, −15), south of the other two and between them in x, so that it lies low on the phone screen of the e2e check. The phone check now passes (`fixture-area`: 122 checks pass, 0 fail). The fixture writer reproduces the committed bytes before the move (only the manifest differs, by `supports_added`). After the move 4 files change: `buildings.json`, `manifest.json`, `overview.glb`, `tiles/1_1.glb`; the other files are as before. The old fixtures `fixture`, `fixture-tiled`, `fixture-py` are unchanged.

## 8. Piste lines in summer

**Measured by picture.** 7 hiking lines share a way with a piste line (`way/78140471`, `361418354`, `365303796`, `365303797`, `365303801`, `694701330`, `694701331`). In summer the hiking route (casing, core) already read well over the thin piste line (`before8/over-summer.png`). In winter the black piste line hid the hiking line: the hiking core and the piste had the same render order. **Changed:** piste lines now draw first (order 0), under the casing (1) and the core (2). `after8/over-winter.png`: the red route is readable on the white band. Spec section 11 records the line order.

## Tests

- Pipeline: `tests/test_trails.py` 30 passed. Full suite (once, in the background, log `work/trails-T05/logs/pytest-full.log`): 583 passed, 31 skipped, 0 failed, 19 min.
- Viewer: `pnpm test` 87 passed (7 new). `tsc --noEmit` and `vite build` (to a scratch folder, deleted; no `viewer/dist`) pass.
- e2e (`PORT=5183 TOWN=<id> node scripts/e2e.mjs`, logs in `work/trails-T05/logs/`): `fixture` 92 passed, `fixture-tiled` 102 passed, `brasov` 117 passed, `fixture-area` 122 passed, `poiana-brasov` 135 passed. No failures in the last runs. New checks: the profile shows with a chain and not without; the hover marks the route; the mark goes away; the routes in the view include the selected one. Two earlier runs failed (a stale click position after the view moved); both were test code, see the commit `9d8f407` and `5ca2f6c`.

## Deviations

All in `docs/specs/trails.md` section 11 (six new entries): added lift supports; winter look on wooded ground; line order; labels with margin and marker dots; framing of a selected route; profile; legend.

## What I did not do or did not check

- No real device or GPU; headless Chromium with software GL. Touch on the profile uses the same pointer events as the mouse; I tested the mouse only.
- No frame-time measurement after the changes. The legend rebuild loops over 223 lines (about 10,000 vertices); I did not time it.
- The thin dark edge of a winter band (item 2) is not tried.
- A route that a link names is not framed on a phone: the sheet can hide it (decision: the link defines the view).
- Winter look: no test against other terrain; the thresholds are for Poiana Brașov.
- The legend is not folded at the home view.
- The brief did not ask for a backlog or log entry; I made none (per the rules).
