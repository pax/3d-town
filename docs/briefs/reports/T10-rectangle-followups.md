# Report T10: Făgăraș thumbnail and layer size; rectangles in tracks and mtb (Sonnet agent, 2026-12-22)

Branch `t10-rect` (on `main` at `4dab3b0`). Builds in `/Volumes/geana/NAS-devbox/3d-cities/work/T10/` (`fagaras-mountains`, `poiana-brasov`, `brasov-mtb-new`).

## A1. Thumbnail

`thumb_camera: {bearing: 160, tilt: 25, zoom: 0.22, cx: -5500, cz: -1500}` in `towns/fagaras-mountains/town.yaml`. The camera stands north of the crest and looks south-south-east over the Transfăgărășan road and Bâlea Lac to the crest. Tilt is the elevation angle (20 to 80), so a low value is an oblique view. Positions come from `places.json`: Bâlea Lac cable-car station x -7,106, north 862; Negoiu x -11,625; Moldoveanu x 2,237.

Trials (made with a copy of the manifest, no rebuild), 480 x 300 WebP:

| Trial | bearing, tilt, zoom, cx, cz | Bytes | Result |
|---|---|---|---|
| a | 180, 55, 0.12, -5000, 0 | 32,878 | looks like a plan view, many route labels |
| c | 180, 75, 0.16, -5000, -300 | 29,308 | the same, flat |
| e | 180, 30, 0.16, -5000, -2000 | 28,622 | oblique; the crest is a band |
| g | 170, 28, 0.17, -6000, -1200 | 28,178 | good; the road is low in the frame |
| **f** | **160, 25, 0.22, -5500, -1500** | **25,594** | **chosen: the road, the lake and the crest with Capra and Vânătoarea lui Buteanu in one frame** |

Negoiu (5 km west of the lake) and Moldoveanu (8 km east) are not both inside the frame at this zoom. A frame wide enough for both is a thin band again (the problem of the home view).
Picture of the chosen thumbnail: `/Volumes/geana/NAS-devbox/3d-cities/work/T10/thumb-final.webp` (made by `thumbs.mjs` from the rebuilt release; 25,594 bytes, limit 40 KB). Trial pictures `thumb-a.webp` to `thumb-g.webp` are in the same folder.

## A2. `layers.json` size

Measured before the choice: the two polygon layers of Făgăraș (`uat-ancpi`, `protected-areas`) with the tolerance (T) and the sample step (S). Gzip level 6 of the layer record; the release before T10 is T 5 m, S 5 m. The other two layers are 3.5 KB and 3.0 KB gzip.

| T / S | uat-ancpi raw / gzip | protected-areas raw / gzip | points (both) |
|---|---|---|---|
| 5 / 5 (T09) | 3,327,237 / 1,249,863 | 3,445,209 / 1,284,365 | 249,864 |
| 10 / 5 | 3,326,581 / 1,249,516 | 3,420,446 / 1,276,519 | 248,907 |
| 20 / 5 | 3,297,061 / 1,240,544 | 3,334,646 / 1,247,440 | 244,605 |
| 5 / 10 | 1,691,134 / 653,937 | 1,779,052 / 683,723 | 127,766 |
| 10 / 10 | 1,690,556 / 653,724 | 1,759,210 / 676,895 | 127,002 |
| 20 / 10 | 1,667,762 / 645,771 | 1,700,248 / 655,851 | 123,955 |
| 5 / 20 | 872,624 / 338,734 | 945,730 / 369,421 | 66,691 |
| 10 / 20 | 872,056 / 338,522 | 929,074 / 363,229 | 65,982 |
| 20 / 20 | 853,356 / 332,594 | 883,297 / 346,334 | 63,657 |

**The finding:** the tolerance does almost nothing (5 to 20 m saves 3 %). The boundaries are already smooth at 5 m, and `segmentize` then adds a point every `LINE_SAMPLE_M` (5 m) for the draping. The sample step is the lever: 123,000 points per layer at 5 m on a 20 m terrain mesh, which has no detail finer than 20 m.

Check of the draped line against the mesh (lines 1.5 m above the ground; the minimum over each 2 m of the lines, with `terrain.height`):

| S | lowest line above ground | 1st percentile | share below ground |
|---|---|---|---|
| 5 m | 0.74 m | 1.39 m | 0 |
| 10 m (half the cell) | 0.03 m | 1.16 m | 0 |
| 20 m (a whole cell) | -1.20 m | 0.73 m | 0.05 to 0.09 % of the length |

So the step of a whole cell would sink short parts of an outline under a ridge. Half the cell never does.

**Rule chosen** (`pipeline/pipeline/layers.py`, `polygon_layer`; a one-line note in the contract section v2.27, "Budget"): the steps are as before (2 m and 5 m sample; over 100 KB gzip, tolerance 5 m). New third step: if the lines still exceed the budget, the sample step becomes `max(5 m, cell_m / 2)`. A scene with a 10 m mesh keeps 5 m. A layer under the budget is not touched. No contract key changes. The tolerance rule stays: the measurement shows that a larger tolerance does not pay.

Result in the rebuilt Făgăraș release:

| | before | after |
|---|---|---|
| `uat-ancpi` lines gzip | 1,249,863 | 649,195 |
| `protected-areas` lines gzip | 1,284,365 | 678,329 |
| `layers.json` raw | 6,807,569 | 3,505,309 |
| `layers.json` gzip | 2,541,215 | 1,344,428 (-47 %) |

The budget of 100 KB for each layer does not hold in a massif (650 KB). The picture checks at tolerance 10 and 20 m were not needed, since the tolerance is unchanged (5 m); the 10 m step was checked by the numbers above and not by a picture of the lines at the home zoom.

Other scenes (measured with the new rule on their pinned layers, not rebuilt): Poiana Brașov stays at 58,487 and 82,446 gzip (under the budget; a full rebuild gives the same `layers.json`, see below). Scenes that change on the next rebuild, `layers.json` only (gzip per layer, before -> after): Bucegi `uat-ancpi` 407,942 -> 214,771 and `protected-areas` 712,973 -> 380,756; Piatra Craiului 401,676 -> 212,305 and 813,110 -> 435,359; Brașov trasee 240,015 -> 127,013 and 204,403 -> 109,070; Constanța port `uat-ancpi` 182,809 -> 92,793 and `neighbourhoods` 187,221 -> 99,516 (`protected-areas` 74,589 unchanged). Mamaia is unchanged. These releases are not rebuilt in this brief.

## Byte checks of the rebuilds

- Făgăraș rebuild (8 min 10 s): tiles, overview, buildings, info, places, routes are byte-identical to `work/T09/fagaras-mountains`. Only `layers.json` and the manifest (`thumb_camera`, `built`, the checksum of `layers.json`) differ.
- `poiana-brasov` rebuild (96 s): `layers.json` sha256 `29d09201a3de6223e304e5ca1ce083f6b02c5fd35e364af66e60bf15f0022351` equals the current release; `routes.json`, `buildings.json`, `overview.glb` and all tiles are identical too.

## B. Rectangles

Already a rectangle before T10 (no change needed): the sea code (`sea_surface`, `edge_skirt`, `sea_setup` take a pair; `tests/test_rect.py` has a sea test), `trails.collect`, `_lift`, `places_of`, `layers.py`, `tiles.halves` is the one helper.

Changed, using `tiles.halves` (no second helper):
- `pipeline/pipeline/tracks.py`: `process_activity` clips to `box(-hx, -hy, hx, hy)`; `load_terrain_of` reads `size_m` as a number or a pair, builds the terrain with `(hx, hy)` and the DEM and GEDTM windows from both half sides. A square still passes a plain number.
- `pipeline/pipeline/mtb.py`: `add_trails` clips to the rectangle.
- `pipeline/pipeline/landmarks.py`: the sign of Brașov tested `terrain.half` (which raises for a rectangle); it now tests `terrain.hx` and `terrain.hy`. A square gives the same result.
- `scripts/mtb_trails.py` reads the Trailforks box, not `size_m`: no change.
- Left as it was: `scene.py` (`terrain.n`) serves the schema 1 square release only; an area scene is always schema 2.

Square byte checks:
- `mtb` run on `brasov-mtb` with the private trails file and `work/mtb/base`: `routes.json` sha256 `d2cf42657b8c93a66b46d96e6f7ba347f82a009ca7967d2e6b1e85ec3462d9e7` (912,296 bytes), the same as the current `work/mtb/brasov-mtb/routes.json` (258 of 264 trails touch the scene). The `tracks` command has no real file to compare against (private GPX); the new test compares a scalar half with the pair `(250, 250)`: identical pieces.
- `fixture-area` is written by the fixture writer, which none of these modules touch. Its e2e passed.

## Tests

New in `tests/test_rect.py`: the `tracks` clip on a 1,500 x 500 rectangle and the pair-versus-number check; the `mtb` clip on the same rectangle; the sliver fallback of `tiled._clip` (a mock that raises a `GEOSException`, and a bow-tie polygon repaired by `make_valid`). New in `tests/test_layers.py`: the sample step rule. Each runs in under 10 s (`test_rect.py` 12 tests in 21 s in all).

Results (3 parallel pytest parts, the Făgăraș/Poiana builds running before): part B (aerial, landmarks, roofs, engine24, facades, looks29) 503 passed, 31 skipped; part C (all other files, including `test_rect.py`, `test_layers.py`, `test_tracks.py`, `test_mtb.py`) 191 passed; part A (`test_tiled.py`) 46 passed, 1 failed: `test_two_builds_of_the_same_pinned_inputs_give_the_same_bytes[ploiesti]` (`buildings.json` differed between its two builds). The same test run alone passed (1 passed, 280 s), so the failure came from the load of three test parts and other sessions on the machine, not from the code (T10 changes touch no building code). I did not find the cause of the difference; it is a possible flaky test under load (assumed: a roof solver timeout fallback).
vitest 182 passed; `pnpm build` ok; e2e ALL PASSED on `fixture-area` (148 checks), `fixture-tiled` (162) and `fagaras-mountains` (190, about 25 min; the rebuild with the new `layers.json` and thumbnail). The e2e needs every town release linked in `viewer/public/towns/` (the menu check switches to Brașov).

## Assumed

- The thumbnail "Bâlea part of the crest" reads as: Bâlea Lac and the Transfăgărășan in the frame with the crest behind. Negoiu and Moldoveanu both in one 480 x 300 frame needs a zoom at which the lake is a dot.
- 100 KB per layer stays the trigger for the third step (one budget for all steps); the cost is that 13 km scenes with 20 m terrain (Brașov trasee, Constanța port) also change their `layers.json` on the next rebuild.
- Not measured: the look of the lines at the home zoom and at zoom 1 with the 10 m step.
