# Report 18: Sighișoara, two Brașov churches, the Tâmpa sign

Branch `worktree-agent-a5b59ab640b198b41`. Never pushed.

## Done

- Brașov: Petru și Pavel (364 triangles in the build, budget 600) and Adormirea (280, budget 450). The sign has distinct B, R, A, Ș, O, V shapes, leans back 30 degrees and is `#FFFFFF`.
- Pipeline: `floor_m` (number or `centroid`), `anchor: line` (covered stairs; `highway=steps` ways reach the hook as `feats["lines"]`), `model: wall_tower` (hip, pyramid, cone, cone_hull, mono roofs; octagon top, corbel, turrets, arches), per-landmark `expect.angle_tol_deg`.
- Sighișoara: `towns/sighisoara/` (tiled, 3 x 3 tiles of 500 m, forest on). Landmarks: Turnul cu Ceas 950 triangles, Biserica din Deal 574, Biserica Mănăstirii 150, Scara acoperită 212, eight towers (Croitorilor 160, Cositorarilor 62, Cizmarilor 132, Fierarilor 20, Măcelarilor 60, Cojocarilor 30, Tăbăcarilor 24, Frânghierilor 24). Walls: 16 lines, 868 m.
- Tests: `pipeline/tests/test_landmarks_sighisoara.py` (111 pass, 20 skip), `test_landmarks.py` extended, `test_tiled.py` landmark name list updated for the two new churches.

## Sighișoara statistics (build s2, 26.0 s)

- 3655 buildings. Height method: default 34, eubucco_estimate 3584, landmark_model 12, osm_levels 25. Roof shape: flat 24, landmark 12, skeleton 3218, skeleton_cut 397, skeleton_single 3, tower 1.
- Solver: 3622 calls, 3 errors, 0 timeouts, 0 crashes, fallback1 3, degenerate 73. Fit: cut 397, lowered 1984, full 1238.
- T7: 99.8 %, 7 of 3643 over 3 m (tile 1_1: 6, tile 1_2: 1), max burial 23.08 m. Plinth over 1 m: 682, over 3 m: 42, max 6.70 m. The same max (23.08 m) occurred before landmarks, so it is not a landmark. I did not identify the building (the tiled build does not list offenders).
- Sizes: overview 1,853,964 bytes (543,976 gzip); tiles total 12,056,912 (3,558,245 gzip); `buildings.json` 1,333,379. Tile 1_1: 2,474,804 (696,445 gzip).
- First view (overview + tile 1_1 + `buildings.json`), gzip -9: 542,162 + 694,463 + 154,330 = 1.39 MB (limit 3 MB).
- Forest: 479 trees, 2874 triangles.
- Two builds of the same inputs: identical except the manifest `built` timestamp.

## Hash proof (baseline built from an untouched copy of the base commit)

- Sibiu and Oradea: all files identical; only `manifest.json` differs, and only in the `built` timestamp (checked with a JSON diff for Sibiu).
- Brașov: only `buildings.json`, `manifest.json`, `overview.glb`, tiles `2_1`, `2_2`, `3_4` differ. Overview nodes: 80 before, 81 after; `ov_2_1`, `ov_2_2`, `ovl_2_2`, `ovl_3_4` changed, `ovl_2_1` is new, 76 identical.

## Tests (verbatim)

- Full pipeline suite, first run: `1 failed, 340 passed, 29 skipped in 208.91s` (the failure was the landmark name list in `test_tiled.py`; fixed; rerun of that test: `1 passed, 24 deselected in 69.00s`).
- Viewer unit: `Test Files 5 passed (5), Tests 37 passed (37)`. `pnpm build` ok.
- e2e `ALL PASSED` for sighisoara, brasov, sibiu, oradea, fixture, fixture-tiled.

## Decided and deviations

- Scara profile uses the live scene terrain at 11 stations, not the spec table. Rise 26.0 m (spec 26.9 m).
- Scara roof wedge has a zero-thickness ridge edge shared by four faces, so it is not manifold; no open edges. The test checks that.
- Towers: `angle_tol_deg: 10` (near-square outlines move 4 degrees with 3-decimal rounding). Heights, roofs and colours of seven towers are assumed (only Cositorarilor 25 m is published). Walls: height 7.0 m, thickness 2.0 m, colour `#968C7C` assumed (same as Brașov).
- Măcelarilor outline is not star-shaped: the roof is a cone on the convex hull.
- Croitorilor: the outline has a tab; the roof stands on the main block (`roof.rect`). Arches at face coordinate v = -4.55.
- Cositorarilor, Fierarilor, Tăbăcarilor use `floor_m: centroid` (2.1, 2.1, 1.8 m).
- Sign: letter_w 0.78, stroke 0.17, lean 30 degrees, footprint ignores the lean so the centroid stays on the beam. The sun is behind the sign (from SSW), so the fronts render light grey (about 205) and the tops white. A pure white front needs a viewer light change; not done.
- `height_source.dataset` stays `docs/specs/landmarks.md` for all Sighișoara landmarks so the viewer label works.

## Seen in the screenshots (`/Volumes/geana/NAS-devbox/3d-cities/work/sighisoara-18/shots/`: `b1/`, `s1/`, `s2/`)

- Brașov sign reads BRAȘOV (`b1/sign-b180.png`, `sign-b210.png`); from Piața Sfatului it is small but readable (`sign-from-square-dir.png`); fronts light grey, not white. Churches look plausible (`pp-*.png`, `ad-*.png`).
- Clock tower: ochre shaft, dark gallery, brown roof, four turrets, onion and needle (`s1/ct-*.png`). It looks slender. Gate houses are small.
- Deal church on its plateau inside the walls looks right (`s1/deal-b0.png`, `deal-b180.png`). Mănăstirii church with slim tower reads well (`s1/ma-b0.png`, `ma-b270.png`).
- Scara: a long dark strip down the slope (`s1/scara-*.png`). From the side it is a plain box with a roof, no stairs detail. Good enough for the silhouette.
- Towers: Cositorarilor with octagonal top reads well (`s2/tw-cosit-b0.png`). I did not take four-side shots of the other seven towers.
- Overview (`s2/overview-far.png`): citadel on the green hill, edge of the terrain slab visible on the south-east. Houses on slopes sit on their floor with a plinth. The `slope-2987*.png` shots look acceptable.

## Proposed contract text

- Landmark records may carry `floor_m` (metres above the lowest outline sample) in `buildings.json`.
- `overrides/landmarks.yaml` entries: `anchor: line` (outline names an OSM way; frame at its first node), `floor_m: <number>|centroid`, `model: wall_tower`, `expect.angle_tol_deg`.
- Propose a viewer label mapping for dataset `docs/specs/landmarks-sighisoara.md`.

## Measured versus assumed

Measured: all numbers above. Assumed: tower dimensions and colours, wall height and thickness, the cause of the 23.08 m burial (a steep-slope house, not checked).

## Open

- Identify the 23.08 m burial building (tile 1_1 or 1_2) and check how it looks.
- Seven towers not viewed from four sides.
- Sign front is grey; needs a viewer light or material decision.
- The Scara has no step detail.
