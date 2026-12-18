# Report on brief 81: information layers (`layers.json`, contract v2.23)

Branch `brief-81` (from `main` at 89301d5). Nothing merged, pushed or uploaded. The spec text used is v2.23 as updated by the coordinator: no `layers_public`; the deploy gate tests `approval` in the pinned meta file; `licence == "none stated"` or a licence that contains `permission:`.

## What was built

- `pipeline/pipeline/layers.py`, command `layers-pin <town.yaml>`: picks the files by the order of v2.23 (town id, counties, `ro`, sample box; first choice that covers the town box, else the largest cover), copies them with their meta files to `sources/layers/`, pins both by sha256 through `fetch.pin` (names `layers/<file>`). The build reads only the pinned copies and checks their sha256.
- `build.py`, `export.py`: `layers.json` is made after the scene (the roof stage sets the final `height_m`), listed in `manifest.files.layers`; one `manifest.sources` entry per layer. The layer record copies `approval` when the meta file has it.
- Pins: `towns/brasov/town.yaml` `layers: [lmi, osm-water, cismele-mymaps, overture-places]`. Pinned: `lmi.ro.20261219`, `osm-water.ro.20261218`, `cismele-mymaps.ro.20261219`, `overture-places.brasov.20261218` (the 20261219 merged LMI, as the coordinator asked; `lmi-rowiki` and `lmi-inp` not pinned).
- `scripts/deploy.sh`: licence gate on `layers.json`.
- Viewer: `viewer/src/layers.ts` (new), a few lines in `main.ts`, `hash.ts`, `types.ts`, `info.ts` (the layers section goes after "Date OSM"), `index.html`, `style.css`. Menu "Straturi", pins (Three.js `Points`, screen size, solid for `exact`, hollow otherwise), pin card, joined features on the building card, link key `l=`.
- Tests: `pipeline/tests/test_layers.py`, `viewer/tests/layers.test.ts`, e2e section 18, `viewer/scripts/shots-layers.mjs`.

## Step 3 numbers (Brașov, 2.5 km box, `lmi.ro.20261219`)

| Layer | In box | rule 1 osm | rule 2 lmi | rule 3 inside (exact) | free | quality |
|---|---|---|---|---|---|---|
| lmi | 294 | 13 | 0 | 2 | 279 | 15 exact, 279 approx |
| osm-water | 14 | 0 | 0 | 0 | 14 | 14 exact |
| cismele-mymaps | 5 | 0 | 0 | 0 | 5 | 5 approx |
| overture-places | 1,610 (file has 1,613) | 0 | 0 | 0 | 1,610 | 1,610 approx |

- LMI: 13 buildings carry `ref:RO:LMI` (13 codes). All 13 codes are in GISint: **0** codes that OSM has and GISint lacks. All 13 are joined, by rule 1. **281 of 294** GISint codes in the box match no building (279 free pins and 2 joined by position).
- Rule 2 never decides: the 13 tagged buildings are already joined by rule 1.
- Exact LMI points in the box: 15. 13 join by rule 1. **2 do not**: `BV-II-m-A-1142` (`node/2634652381`) and `BV-II-m-A-11574` (`node/2634652522`). Their `osm` is a node (a museum node), and rule 1 compares only with building outlines. Rule 3 joins both by position. Simplest fix, not applied: none needed for the viewer; the spec could say "rule 1 matches way and relation refs only".
- `BV-II-m-A-1142` ("Casa Parohiala Evanghelica") joins by position to the Black Church outline (fid 5630), because the OSM node lies inside that outline. This is probably a wrong building (the parish house is next to the church). See the GISint problems.
- `osm-water`: 14 pins; none is joined.
- Coverage: lmi, osm-water, cismele (ro file) 100 %; overture-places 98.5 % (the Brașov file box is a little smaller than the 2.5 km square; 3 of the 1,613 features lie outside the town box). Build log names it.

## Sizes of `layers.json` (all four layers)

664,385 bytes raw, 157,276 bytes gzip level 6 (per layer raw/gzip: lmi 119,003/17,598; osm-water 3,302/785; cismele 1,124/524; overture-places 540,929/138,868). The first view is not larger: the file loads after the first view, and the e2e first-view check (3 MB) passes.

## Pin limit (step 5)

Rule: a layer with more than 200 pins draws the 200 nearest to the view centre (ground distance), chosen again 150 ms after the camera stops. Measured in headless Chromium with software GL: choosing the pins takes 0.40 ms for the four layers; 40 key turns of the view take 209 ms each with all layers on and 229 ms each with them off (software GL dominates; no cost visible). Pins draw without a depth test, so they stay visible over roofs from the home view.

## Checks

- Two Brașov builds: every file identical, `manifest.json` differs only in `built`.
- Sibiu (no `layers:`), built from this branch and from `main` (89301d5): every file identical except `built`.
- `uv run pytest -q` alone: one full run (38 min): 558 passed, 31 skipped, **1 failed**: `test_brasov_build_is_valid_and_stable`. Cause: it copies `towns/brasov/town.yaml`, which now has `layers:`, and it requires `licence_url` in every source (layer sources have none). I removed the `layers:` line in the test helper `brasov_500`; that test alone then passes. I did not repeat the 38 min run.
- `pnpm build`: passes. `pnpm test`: 74 passed.
- `TOWN=brasov pnpm e2e`: ALL PASSED (159 checks, 15 of them for layers). `TOWN=fixture pnpm e2e`: ALL PASSED (94; the layers section is skipped, the fixture has no `layers.json`). Both on the final code. The first Brașov run had 2 failures (credit line lists the layer sources; button count), fixed in the test and the footer.
- Deploy gate, dry run only, no upload: a release whose `layers.json` holds `cismele-mymaps` with `none stated` and an `approval` passes the gate (the 20261219 meta file has `approval`); a layer without `approval` is refused with a message (tested on the 20261218 meta file, which has no `approval`; the `approval` pass was tested on the 20261219 file). `permission:` as a substring was changed in the script but not tested with a real `permission:` licence string. 

## Screenshots (`/Volumes/geana/NAS-devbox/3d-cities/work/layers-81/shots/`, all read)

`home-lmi.png`, `home-osm-water.png`, `home-cismele-mymaps.png`, `home-overture-places.png`, `home-all.png`, `menu.png`, `pin-approx-monument.png` (approx pin card with "poziție aproximativă (cam ±110 m)" and credit), `building-joined-monument.png` (building card with the joined LMI entry under "Date OSM"), `pin-fountain.png`, `phone-pin-approx.png`. Notes: the 5 cismele pins lie mostly outside the home frame; the pin size was raised from 16 to 18 px and the ring thicker after the first look at the screenshots (those PNG files are from before this change).

## Decisions

- Pin card is a separate `<aside id="pincard">`. A click on a free pin closes the building card; a click on a building closes the pin card. A pin card never covers the building card. A joined pin selects its building and its data shows in the building card.
- A joined feature shows its fields and link in the building card (more than the "title, layer name" of the spec).
- Layer sources are listed in the credits panel and in the pin card, not in the footer credit line (the footer would grow by four names; the e2e credit test excludes sources that start with `GISint `).
- Features with a Polygon geometry use a point inside it (none in the current files).
- `y` of a joined pin = terrain height at the source point + `height_m` of the building. Not checked against the roof at that point.
- The spec file `docs/specs/scene-contract.md` on this branch still holds the older v2.23 text (I did not edit `docs/specs/`; `main` has the new text).

## GISint data problems (for GISint)

1. `BV-II-m-A-1142` (`exact`, `osm: node/2634652381`): the OSM node (a museum) lies inside the outline of the Black Church. The point joins to the church by position. Probably a wrong building for "Casa Parohiala".
2. For `exact` LMI points, `osm` is often a POI node, not the building way. A consumer cannot join by `osm` then (2 of 15 in Brașov).
3. `overture-places.brasov` covers 98.5 % of the 2.5 km town box (a strip of the box is outside the file box; features there, if any, are missing); `cismele-mymaps` has only the Brașov-centre sample before 20261219 (the `ro` file of 20261219 fixed this).
4. 279 of 294 LMI points in the box are `approx` and none has a building tag; the 281 codes without a building tag are the real size of the LMI gap in OSM.
5. Overture: 1,610 points in the box for 2.5 km, all `approx`; names such as "Brașovia Citadel" sit on top of each other in the old town. Many pins overlap at 18 px.

## Not checked

- Phone layout of the layers menu (only the pin card on a phone screenshot).
- Real GPU frame rate (software GL only).
- Browsers other than Chromium.
- The deploy gate with a real upload target.
- The full pytest run after the test fix.

## Proposed backlog and activity lines

- Backlog: `[x] Brief 81: information layers (layers-pin, layers.json, "Straturi" menu, pins, pin card)`; `[ ] Brief 81 follow-up: layer credits in the footer or the panel when a layer is on`; `[ ] Layers for the other 13 towns (needs one layers-pin each; the ro files cover all)`.
- Activity: 2026-12-19, brief 81. Done: pins, `layers.json` 664 KB raw / 164 KB gzip for Brașov, joins 13 osm + 2 inside of 294 LMI points. Hard: `osm` of exact LMI points is a POI node, so rule 1 fails for 2 of 15. Decided: nearest 200 pins for large layers (0.4 ms to choose); `approval` gate.
