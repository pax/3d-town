# Report P03: historical photos, placement tool

Branch `photos-p03` (from `main` at caac38d). Contract v2.34 needed no change.

## Built

- `viewer/src/photo-place.ts` (new, own chunk of 12.2 kB, loads only with `?place=photos`): panel, placing, conversion, localStorage, CSV out and in.
- Hooks: `main.ts` (dynamic import, `placeHit`, one line in `pickAt`, the panel counts in `freeArea`), `types.ts` (`origin` fields), `style.css`, `e2e.mjs` (section 20), `tests/photo-place.test.ts` (13 tests).
- `pipeline/photos.py`: `read_local` reads the CSV with `;` or `,` (the header line decides) and strips header spaces. One new test.
- `docs/photos-workflow.md`: the loop for a person.

## Behaviour

- The camera point and the subject are separate. Each can be set, replaced, cleared or skipped alone. A camera point alone can take a direction by hand.
- A click takes the nearest hit of the buildings and the terrain (raycast, not a flat plane). A building gives its OSM reference (a group: the id of the group). "clădirea nu mai există" stores the point only. A building without an OSM reference stores the point.
- The catalogue layer is switched off when the tool opens, so invented cones do not show. A demo position counts as missing in the filter and the counts, is never prefilled, and never exported. A subject that comes from a linked place does not count as a subject of the photo.
- State is kept in WGS84, per town, in localStorage (key `place-photos:<town>`).
- Export: UTF-8 BOM, `;`, decimal point, exact headers, CRLF. With both points the direction is the true bearing between them. The file loads again and gives the same bytes.

## Measured

| | result |
|---|---|
| Conversion error, linear model vs pyproj (EPSG:3844 to WGS84, geodesic), 11 x 11 points over the 2.5 km box | worst 0.42 m at the corner (1250, 1250) |
| Same, 5 x 5 grid in the unit test, both directions | 0.42 m each way |
| Bearing, true north vs pyproj geodesic | within 0.05 degrees on three lines (90.41, 0.43, 45.42) |
| `pnpm test` | 161 passed, 12 files (13 new) |
| `pytest` (whole suite) | 714 passed, 31 skipped, 21 min; `tests/test_photos.py` 28 passed |
| `pnpm build` | ok; main chunk 748.6 kB (P02: 747.1 kB), tool chunk 12.2 kB |
| e2e `fixture-tiled` | 162 PASS, 0 FAIL |
| e2e `fixture` | 111 PASS, 0 FAIL |
| e2e `brasov` (copy of the release) | 257 PASS, 0 FAIL |

## The whole loop (Brașov copy, three clicked photos, test values, not committed)

Three photos: camera and building subject; camera alone with a direction by hand; subject alone as a lost building. Real mouse clicks, export through the button, the CSV saved as `overrides/photo-cameras.csv`, `photos` run on the copy of the release.

- Camera points: 0.017 m and 0.025 m from the place shown in the tool.
- Subject as a point: 0.01 m.
- Subject as a building: 0.0 m here, because the click was at the building centre. In general the pipeline uses the centroid of the building, so the difference is the distance of the click from the centroid.
- Cone axis: the pipeline reads the true bearing as a grid bearing, and the grid is turned 0.43 degrees at Brașov. The cone tip differs by 0.27 m at 40 m. The line to the subject is unchanged.

## Screenshots

Folder `/Volumes/geana/NAS-devbox/3d-cities/work/photos-P03/shots/`; each name exists as `-1280x800.png` and `-390x844.png`: `01-start` (the layer is off, no invented cone), `02-placed` (three photos loaded from the CSV, the first open: cone, line, panel), `03-arming` (filter "fără punct", photo chosen, camera armed). Logs: `.../photos-P03/e2e-final-*.log`. Test release copy: `.../photos-P03/brasov`; the three test CSV values: `.../photos-P03/out-bv2/`.

## Weak

- A click on a roof stores the roof point, not the ground below it. For a camera point on a street this is fine; the e2e check allows 15 px for it.
- The conversion is linear. The error is 0.42 m at the box corner; a larger box would need a second-order term.
- A building subject becomes the centroid in the release, not the clicked point (see above). The tool draws the clicked point.
- The pipeline does not remove the grid convergence from a bearing. Not changed: it needs a decision on the contract text ("0 = north").
- The "clădirea nu mai există" box is not in the CSV (no column): after a reload from CSV a subject without OSM sets the box again, but a lost building that has an OSM value in the file would not.
- On a phone the panel is a bottom sheet that scrolls; it works but is cramped. Not tested on a real phone, only a 390 x 844 page.
- No undo; "Șterge" clears one point. No per-photo note field.
- The photo image is not shown in the tool (the contract has no image yet).

## Assumed

- Photos are keyed by `Cod inventariere` = the photo `id` of `photos.json` (true in the Brașov file, apostrophes included).
- A camera or subject from the release with position `catalogue` or `local` counts as set; the tool shows it as "în catalog" and does not copy it.
- The panel is at the left; on a width under 600 px it is a bottom sheet (the same break as the cards).
- With both points the tool exports the direction between them, also if a catalogue bearing exists later: the catalogue wins by the contract rule.
- `pnpm install --offline` made `node_modules` in the worktree; `viewer/public/towns/brasov` is a symlink to the copy on `/Volumes/geana`; neither is committed.
