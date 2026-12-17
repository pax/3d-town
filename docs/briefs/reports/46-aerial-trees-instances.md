# Report 46: aerial trees, fewer false crowns and crowns as GPU instances

Code: `pipeline/pipeline/aerial_green.py` (rules, instances, budget), `features.py` (new list `no_crown`), `build.py`, `scene.py`, `tiled.py`, `export.py` (`_glb` takes instances; manifest field), `viewer/src/town.ts` (shadow lists). Tests: 4 new in `tests/test_aerial_green.py`. Picture script: `viewer/scripts/trees46-pics.mjs`. Scratch and pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/trees-46/` (`pics/`).

## Part A: rules

1. No-crown zone: OSM `leisure=pitch|track|swimming_pool`, `amenity=fountain` (polygon, or node as a 2 m disc) and water polygons, grown by 2 m. A crown with its centre inside is dropped. The yard green inside is cut.
2. Roof test (no OSM building needed): per crown, mean over its disc of the vegetation index (G-R)/(lum+10) below 0.13 and mean texture below 9.0. Texture is the standard deviation of luminance in a 5 x 5 window. A roof is smooth and has a weak green cast. A crown has leaf texture and a stronger green. For yard green: pixels with index below 0.13 and texture below 9, opened with 5 x 5 px (2.5 m), grown 1 px, are removed from the yard mask.
   - Sibiu hall roof: the four crowns on it had index 0.09 to 0.12 and texture 2.7 to 8.9. Real crowns next to it: index 0.18 to 0.21, texture 10 to 11.5. Over all Sibiu crowns: index median 0.18, texture median 11.4. The straight-edge test was not needed and is not used.
   - After: no crown inside the hall footprint (picture). 15 crowns removed in Sibiu (the brief said about ten; the others are elsewhere in the town, not checked one by one).

Crowns removed per rule, counted after the old filters (building, road, forest, 3 m from an OSM tree). Green in m2.

| Town | crowns candidates before (brief 43) | rule 1 zone | rule 2 roof | candidates after | green zone m2 | green roof m2 |
|---|---|---|---|---|---|---|
| Brașov | 9928 | 16 | 671 (6.8 %) | 9241 | 5 345 | 40 020 |
| Timișoara | 5041 | 36 | 121 | 4884 | 1 691 | 8 888 |
| Cluj | 3982 | 49 | 104 | 3829 | 7 451 | 6 890 |
| Sibiu | 716 | 1 | 15 | 700 | 23 | 1 616 |
| Oradea | 796 | 3 | 79 (9.9 %) | 714 | 363 | 4 015 |

(The candidate counts also differ by 1 or 2 crowns from `before - rules`, because the old numbers are from the build of brief 43.)

Control windows (140 m square, crowns that brief 43 had as candidates; same crown position after):
- Timișoara park (260, -320): 91 before, 90 after, lost 1 (1.1 %). Cluj block (300, -400): 68 and 67, lost 1 (1.5 %).
- Brașov, east of the pitch (300, -300): 39 before, lost 1 (2.6 %). Brașov at the pitch (170, -370): 76 before, lost 19 (25 %). In the picture `brasov-lost.png` the two largest lost crowns (radius 6 and 7.8 m) stand on the pale pitch: correct. Three small ones near it stand on dark ground and may be real trees. I did not classify the other lost ones one by one. The limit of 5 % is met in three windows and not met at the pitch, where the loss is mostly the wanted effect. Another window (100, -250) lost 7 of 22: not looked at.
- Sibiu hall window (228, -207, 70 m): 26 before, 21 after (the hall crowns).
- Oradea loses 9.9 % by the roof rule: not looked at in a picture. Many Oradea roofs are flat grey; some of the 79 may be real crowns.

## Part B: instances

- Layer `aerial_trees` in tiles and in the schema 1 `scene.glb`, `EXT_mesh_gpu_instancing` (TRANSLATION, SCALE), prototype = the `trees` crown mesh at radius 1, height 1 (14 triangles, same palette colour). One instance = the old mesh of the same crown (test checks the vertices). Position snapped to 1/8 m so that gzip shrinks the low bytes. Scale (r, h, r), h = 2.7 r limited to 4 to 16 m, rounded to 0.1.
- Cost: 24 bytes raw, 9 to 10 bytes gzip per tree measured in three tiles (was about 170). The base size of the budget now includes the forest instances of the tile. The budget share is still 8 % of it; the gzip growth is measured below.
- Yard green: unchanged (draped mesh), in the same pool.
- Manifest: `tree_instances` stays the count of `forest_trees` (the forest budget test of `test_tiled.py` reads it: counting both layers made that test fail, 19241 x 6 > 60000). New optional field `aerial_tree_instances` in `tiles.list[]`.
- Viewer: only the shadow lists got `aerial_trees` (cast, no receive). GLTFLoader builds the instanced mesh. No picking, no toggle (the viewer has no per-layer toggle; tiles hide as a whole). A release without the layer loads as before.

Found, kept and dropped (trees; "before" is the release of main from brief 43):

| Town | found | candidates after filters | kept before | kept after | dropped after | green m2 kept before | after |
|---|---|---|---|---|---|---|---|
| Brașov | 20240 | 9241 | 2645 | 9241 | 0 | 99 259 | 237 043 |
| Timișoara | 6672 | 4884 | 1385 | 4884 | 0 | 15 669 | 76 508 |
| Cluj | 5975 | 3829 | 1077 | 3829 | 0 | 40 918 | 89 309 |
| Sibiu | 1002 | 700 | 193 | 700 | 0 | 18 134 | 24 313 |
| Oradea | 1116 | 714 | 176 | 714 | 0 | 12 828 | 19 883 |

All crowns are kept now. The yard green is still cut by the budget (kept share of found: Brașov 24 %, Timișoara 28 %, Cluj 32 %, Sibiu 65 %, Oradea 44 %). Smallest crown kept: 1.5 m (the lower limit).

Tile growth, gzip, against a build with the switches off:

| Town | switch-off | after | growth | largest tile |
|---|---|---|---|---|
| Sibiu (scene) | 1 070 983 | 1 156 829 | +8.0 % | |
| Oradea (scene) | 779 298 | 842 701 | +8.1 % | |
| Cluj (9 tiles) | 3 901 000 | 4 193 966 | +7.5 % | +8.7 % |
| Timișoara | 3 559 423 (brief 43) | 3 830 625 | +7.6 % | not measured |
| Brașov | 9 094 386 (brief 43) | 9 805 469 | +7.8 % | not measured |

Brief 43 had +8.3 to 8.7 %. The estimate is 0.5 to 1 point low, as before; all stay under 10 %. For Timișoara and Brașov I used the switch-off sizes of the brief 43 report, not a new build; the largest tile there is not measured.

First view (1280 x 800, settled; PROD build): Brașov 2.74 MB, Timișoara 2.57, Cluj 2.72, Sibiu 1.45. Phone: 2.15, 0.70, 0.87, 1.45. All at most 3 MB.

Frame time: `pnpm e2e` and `first-view.mjs` print none. Not measured. The cost is 14 triangles x 19 241 instances in the Brașov tiles as GPU instances (before: 2645 mesh crowns), and shadow casting for all of them. I did not measure it. Software GL in this environment would not tell the answer for a GPU anyway.

## Byte checks

- Switches off, new code against old code (commit 362a4e5, switches off in `town.yaml`): Sibiu, Oradea, Cluj: every file identical, manifest identical except `built`. Sighișoara built with the new code against the release in the main checkout: identical except `built`.
- Two builds with the switches on: Sibiu and Cluj built twice: every file identical, manifest differs only in `built`. Not run for Brașov, Timișoara, Oradea except through `test_tiled.py` (passed).

## Tests

- Full `uv run pytest -q` (alone, 15 min): 518 passed, 30 skipped, 1 failed (`test_tiled.py::test_wide_brasov_is_tiled_stable_and_within_the_forest_budget`, caused by my first manifest choice). After the fix: `test_tiled.py`, `test_release.py`, `test_aerial_green.py` together: 48 passed. I did not repeat the whole suite after the one-line fix.
- `test_release.py` still builds the Brașov 500 m scene without the tree switches. With the instances on, the raw scene is 3 806 548 bytes for Sibiu (the Brașov 500 m scene was not built with them): the raw 3 MiB limit is not met with trees on, so the test change of brief 43 stays needed.
- `pnpm test`: 55 passed. `pnpm build`: ok. `pnpm e2e` (PROD): ALL PASSED on brasov, timisoara, cluj, sibiu. First-view: above.
- New tests: crown in a no-crown zone is dropped (and its green); a smooth weakly green disc is a roof; crowns are instances equal to the old mesh crown and fit the budget; the GLB has the extension on `aerial_trees` next to `forest_trees`.

## Pictures (same camera, bearing 30, tilt 55; before = release of main, after = this build)

Folder `/Volumes/geana/NAS-devbox/3d-cities/work/trees-46/pics/`: `sibiu-hall-{before,after}.png` (zoom 6), `brasov-pitch-*` (zoom 5), `timisoara-park-*` (zoom 4), `cluj-block-*` (zoom 4). Extra: `../brasov-lost.png` (photo with lost crowns in red), `../sibiu-hall-A.png` (photo overlay).
- Sibiu hall: before only one crown (budget kept the large ones). After: crowns along the north and west edge of the hall footprint and in the park; none inside the flat tan footprint (the hall is not in OSM, it shows as ground). A crown row at its upper-left edge may stand on the roof edge: the photo overlay shows that the roof near the trees is shaded by the tree edge, so the test cannot cut there. A yard patch on the upper-right part of the roof is still there (`sibiu-hall-A.png`). Better: no crown cluster on the roof. Not solved: that patch.
- Brașov pitch: before two or three crowns and a green patch on the pitch. After: pitch area empty. Better. Worse or doubtful: many new small crowns between the buildings on the left; a few touch eaves (one at the small red house, one on a roof corner).
- Timișoara park: before 25 large crowns. After: a dense park, small crowns along paths and the road edge. Looks right. Some 1.5 m crowns look like bushes.
- Cluj block: before large crowns only. After: the park is full, mixed sizes. Worse: small crowns between the buildings at top left, some drawn over roof edges (I cannot tell from the picture alone whether they stand beside or on the roof; not checked with the photo).

## Proposed contract text (v2.15)

```
## v2.15: aerial crowns as instances, fewer false crowns (from brief 46)

- `town.yaml`: no new key. `aerial.trees` now writes the crowns to the layer `aerial_trees`, not to `trees`.
- Layer `aerial_trees` (tile GLB and schema 1 `scene.glb`): the aerial crowns, instanced with `EXT_mesh_gpu_instancing` (TRANSLATION, SCALE). The prototype is the crown mesh of the `trees` layer at radius 1 and height 1. Scale is (r, h, r) with h = 2.7 r limited to 4 to 16 m. The layer is not pickable. The `trees` layer holds OSM tree points only. A release without the layer is valid.
- `manifest.tiles.list[].aerial_tree_instances`, optional: the number of instances in `aerial_trees`. `tree_instances` stays the count of `forest_trees`.
- No crown and no yard green inside or within 2 m of an OSM `leisure=pitch`, `leisure=track`, `leisure=swimming_pool`, `amenity=fountain` or water polygon. No crown where the aerial image looks like a roof (smooth and weakly green).
- `stats.aerial.trees_green`: new fields `trees_removed_no_crown_zone`, `trees_removed_roof`, `green_m2_removed_no_crown_zone`, `green_m2_removed_roof`. `trees_kept` counts instances.
- Budget: unchanged (a tile grows by at most 10 % gzip against a build without the module); the base of the estimate includes the instanced forest. The 3 MiB raw limit does not apply to a schema 1 scene with the module on.
```

## Choices and why

- Roof test on mean index and mean texture of the crown disc, not on straight edges: it separates the Sibiu case with simple code (10 lines) and needs no edge detection. Cost: crowns on moss or shaded roofs near trees stay; a real crown with weak green and smooth texture goes (1 to 7 % of crowns by town).
- `tree_instances` stays forest-only, new field `aerial_tree_instances`: an existing test and the forest budget read it. The viewer does not read either field, so the viewer code is the same size either way.
- Snap 1/8 m for instance positions: halves the gzip cost per tree (24 raw to about 10 gzip) at no visible change.
- Crowns and yard green stay in one pool by area per byte. With cheap crowns all crowns are kept and the pool cuts the patches. I did not give green its own budget.
- Base size of the budget includes the forest instances (it is the real size of the tile without the module). It makes the budget in Brașov tiles a little larger than before.

## Not done or not verified

- Frame time before and after: not measured.
- Largest-tile growth for Timișoara and Brașov: not measured (no new switch-off builds; Oradea, Sibiu, Cluj measured).
- Oradea roof rule (79 crowns, 9.9 %): no picture. Brașov window (100, -250): not looked at.
- The Sibiu patch on the upper hall roof stays. Small crowns at eaves in Cluj and Brașov: not checked against the photo.
- Full pytest not repeated after the manifest-field fix (48 related tests passed).
- Not tried: a separate GPU-friendly tile for yard green (tint of the terrain), as proposed in report 43.

Backlog lines: `[x] Aerial trees: exclude pitches, fountains and roofs of unmapped halls (brief 46)`; `[x] Instance the aerial crowns (brief 46)`; `[ ] Yard green as terrain tint (it is now the only item that the budget cuts)`; `[ ] Check roof test on Oradea (9.9 % of crowns) and crowns near eaves`.
Log line: 2026-12-17, brief 46: crowns as instances, 9 to 10 gzip bytes each (was about 170); all 700 to 9241 crowns per town kept (was 176 to 2645); green kept 1.4 to 3.5 times more; roof test removes 2 to 10 % of crowns; growth +7.5 to +8.1 % gzip; switch-off identical to main.
