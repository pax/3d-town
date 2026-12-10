# Report 09: wider Brașov (2.5 km, tiles, overview, forest)

Branch `worktree-agent-ab1e11033c82bd0b7`. Never pushed.

## Done

- Phase A: measured 1000, 1500 and 2000 m with the unchanged code (table below).
- Design chosen from the numbers: tiles of 500 m, an overview file, one global `buildings.json`, instanced forest. Contract v2 (proposal below).
- Pipeline: `tiles.py`, `tiled.py`, `forest.py`, changes in `terrain.py`, `export.py`, `features.py`, `fetch.py`, `scene.py`, `build.py`.
- Viewer: manifest schema 2, `TileLoader`, overview swap, view-fitted shadow, camera extent for hills, schema 1 still loads.
- `towns/brasov/town.yaml` is now 2500 m (tiles 5 x 5), forest on. The old 500 m scene is built by the test helper `brasov_500`.
- Duplicate OSM way fixed: the pieces of one outline now share one kind. In the wide build way/270789191 gives fids 199 and 200, both `building`. No OSM id has pieces of mixed kind (checked over all 5709 records).
- Crop cache is now keyed by the bbox too (a wider scene of the same town id reused a stale small crop).
- A larger GEDTM30 window is pinned when the old one does not cover the bounds (`gedtm30_brasov_window_ec679d54.tif`, `pipeline/sources.lock.json` updated).
- Tests: tile assignment, ids stable across tiles, forest budget, instancing, normals and skirts of tile borders, release consistency, wide build determinism.
- Tools: `viewer/scripts/views.mjs` (named views), `perf.mjs` waits for tiles, `e2e.mjs` knows schema 2, synthetic tiled fixture `viewer/public/towns/fixture-tiled/`.

## Phase A table (code unchanged, ids `brasov-<size>`, buffer 300 m)

| size_m | buildings (detailed/context) | EUBUCCO match | solver calls / errors / timeouts / crashes / fallbacks | build time (RSS) | glb raw / gzip | buildings.json raw / gzip | first view gzip (glb+json) | triangles |
|---|---|---|---|---|---|---|---|---|
| 1000 | 2187 (838/1347) | 98.8 % | 817 / 0 / 0 / 0 / 0 | 25.8 s (2.6 GB) | 8.67 MB / 3.03 MB | 734 KB / 92 KB | 3.12 MB | 189,842 |
| 1500 | 4143 (1871/2270) | 99.1 % | 1840 / 0 / 0 / 0 / 0 | 33.1 s (2.7 GB) | 15.5 MB / 5.16 MB | 1.40 MB / 180 KB | 5.34 MB | 331,682 |
| 2000 | 6116 (3709/2405) | 99.3 % | 3663 / 0 / 0 / 0 / 0 | 40.9 s (3.0 GB) | 24.2 MB / 8.01 MB | 2.09 MB / 272 KB | 8.28 MB | 513,507 |

Viewer, headless SwiftShader:

| scene | load | draw calls | pick median (max) | orbit median / p95 | triangles |
|---|---|---|---|---|---|
| 500 m baseline | 1258 ms | 14 | 1.1 ms (3.1) | 95 / 147 ms | 56,154 |
| 1000 | 1252 ms | 14 | 3.3 ms (5.4) | 170 / 566 ms | 189,842 |
| 2000 | 1701 ms | 14 | 10.3 ms (13.2) | 328 / 450 ms | 513,507 |

Reading: one GLB passes the 12 MB whole-scene target at 2 km (8.3 MB gzip) but fails the 3 MB first view already at 1 km, and fails the 8 ms pick at 2 km. `e2e` on the 2 km single GLB failed the pick test (median 10.5 ms). So tiles and an overview are required. Roads and terrain dominate the bytes (2.29 and 1.82 MB gzip at 2 km). Burial test T7 fails at every size (95.3, 93.6, 94.5 % against 98 %).

## Design and its justification

- 5 x 5 tiles of 500 m, tile (2,2) is the old 500 m square. A building lives in the tile of its representative point and keeps its fid.
- Overview (0.71 MB gzip): coarse terrain (50 m) coloured by cover, flat-top extruded volumes without normals. The viewer hides the overview of a tile when the tile loads. The first overview design was 1.59 MB gzip; shared vertices, no normals, 2 m simplification and 40 m2 minimum area gave 0.71 MB.
- Viewer loads the centre tile before it removes the loading screen, then the tiles in the view box plus 120 m, three at a time. Picking uses only loaded tiles (this removes the pick cost: 0.7 ms median at home zoom).
- Forest: surface in a darker green plus instanced 6-triangle cones (`EXT_mesh_gpu_instancing`), 14 m jittered grid, cap of 10,000 trees (60,000 triangles, 21 % of the 281,000 triangles of the home view; the cap was hit, so trees are thinned). One tree per 196 m2 over the wooded area.

## Final numbers against targets

| target | result |
|---|---|
| first view gzip <= 3 MB | 1.43 MB (overview 0.714 + buildings.json 0.261 + centre tile 0.452) |
| whole scene gzip <= 12 MB | 9.36 MB (0.714 + 0.261 + 8.389 for 25 tiles) |
| pick < 8 ms | 0.7 ms median, 2.3 max at home zoom (e2e: 0.90 ms median) |
| no stall on rotate | orbit 150 ms median, 217 p95, 690 max at home zoom, SwiftShader. At far zoom (z 0.3, all 25 tiles, 654k triangles): 447 median, 483 p95. See open problems |
| load time | 1.93 s to first frame (SwiftShader; the 500 m baseline is 1.26 s) |
| build time | 32.1 s, 1.05 GB RSS (500 m: unchanged order; Phase A 2 km: 40.9 s) |

## Solver failures (wide build, 5604 calls)

5 errors, all `ValueError: N cells for M contour edges` on the `ext` polygon, all handled by fallback 1: way/272860298, way/272860793, way/272864955, way/272865777, way/272882183. 0 timeouts, 0 crashes, 0 restarts, fallback 2 and 3: 0. Phase A 1000, 1500 and 2000 m: no errors. One earlier run on a stale small crop showed 3 timeouts and restarts; they did not repeat on the same data and I could not reproduce them.

## Sibiu hashes

Before (baseline build before any change) and after (final code, rebuilt): identical.

- `scene.glb` `eb8983842c5859f9bb55c0a8708f9544b2745983c318879a3d1901c9686cf23e`
- `buildings.json` `8cf31dc7f73e6511a80098950d40dba619862c10d42375f10cca1902f0149d01`

The anchor rule applies only when an outline gives more than one piece, so Sibiu does not change.

## Tests (verbatim)

- Pipeline: `120 passed in 198.08s (0:03:18)`
- Viewer unit: `Test Files 4 passed (4)`, `Tests 26 passed (26)`
- e2e `TOWN=fixture`: `ALL PASSED`. `TOWN=fixture-tiled`: `ALL PASSED`.
- e2e `TOWN=brasov` (wide, SwiftShader): 1 FAILED: "view glides on after the flick" (the known flaky test of report 08; with 150 ms frames the glide does not advance). In one earlier run "compass resets north" also failed (700 ms wait too short for slow frames). The pick test passes.

## Contract v2 proposal (not written to `docs/specs/`)

- `town.yaml`: `tile_m` (tile side, metres) and `forest` (bool). `size_m` must be an odd multiple of `tile_m`; `buffer_m` must be 0. Tile (2,2) of a 5 x 5 grid is centred on the origin.
- `manifest.json` `schema: 2`: `files.scene` is replaced by `files.overview` and `tiles: {tile_m, grid, list[{id, i, j, bounds, path, bytes, sha256, gzip_bytes, buildings, tree_instances}]}`. Tile id is `"i_j"`; i counts from the west edge, j from the north edge. Bounds are scene coordinates.
- `buildings.json` stays global and keeps schema 1 records; each record gains `"tile"`. Fids do not depend on the tiling.
- Tile GLB layers: terrain, roads, water, green, forest, walls, roofs, landmarks, trees, and `forest_trees` (instanced with `EXT_mesh_gpu_instancing`, TRANSLATION and SCALE). Terrain tiles use normals from the whole grid. Skirts only on the outer edge of the scene.
- `overview.glb`: per tile `ovt_<id>` (terrain, vertex colours, skirts on four sides) and `ov_<id>` (volumes, no NORMAL, flat-shaded, with `_FEATURE_ID`). The viewer hides both when the tile loads.
- Schema 1 releases load as before.

## Screenshots

Folder `/Volumes/geana/NAS-devbox/3d-cities/work/wide-09/shots/final/`: `home-b030.png`, `home-b120.png`, `home-b210.png`, `home-b300.png`, `sfatului.png`, `schei.png`, `tampa-foot.png`, `far.png`, `warthe.png`. Older steps: `shots/t1`, `t2`, `t3`; 500 m baseline `shots/t2/before-home30.png`.

Seen: the 500 m area around the square looks as good as before and is richer (the grey context ring is now real buildings with roofs). The Tâmpa slope is dark-green forest with cone trees and trails, not bare. Șchei and the Warthe hill show houses on the slope with surrounding forest. The far view reads the whole 2.5 km square with forest on both hills. Cones read as trees at home zoom and as texture at far zoom.

## Hard

- A stale crop cache gave a wrong first wide build. Found by counting outlines (769 instead of about 5700).
- Burial T7 fails on steep ground: it is a 30 m terrain limit, not a roof bug.
- The first overview was too big (1.59 MB gzip) and needed a redesign.
- The camera target used the middle of min and max height. With hills 400 m high this put the pivot in the air; the extent now has `targetY` from the overview terrain near the start view.

## Decided

- Tile size 500 m so that tile (2,2) equals the old square: the 500 m area stays unchanged.
- Buffer 0 for tiled scenes: no apron, because tiles cover the area.
- Forest cap 60,000 triangles (a cone of 6 triangles): a hard budget that cannot exceed the town.
- Fixture `fixture-tiled` is committed (small, 9 tiles) so schema 2 has a test without sources.
- `zoomMin` of a tiled scene is `0.7 * tile_m / size_m` (zoom 1 = one tile).

## Measured

All numbers above. Perf is headless SwiftShader. Gzip sizes are per file (`gzip_bytes` in the manifest).

## Assumed

- Orbit frame time in SwiftShader says nothing absolute about a phone GPU.
- The forest cap at 10,000 trees looks good enough; I did not test a 16 m spacing.
- The 5 solver errors give a visibly acceptable fallback; I looked at none of them zoomed.

## Open

- No LOD swap at far zoom: all 25 tiles load (8.4 MB gzip, 654k triangles, 447 ms orbit in SwiftShader). The overview could replace the tile walls and roofs beyond a distance.
- Roads are not in the overview, so the first view shows no roads away from the centre until tiles load.
- Overview terrain is blobby at 50 m cells.
- T7 burial: 95.4 % against 98 % (261 buildings over 3 m).
- e2e glide test is flaky and fails on the wide scene; the compass test can fail on slow frames.
- Forest budget is hit; trees thin out randomly.
- `docs/specs/` and `towns/index.json` are not updated; the proposal above is the text.
- The pinned extra window sits in `sources/`; `pipeline/sources.lock.json` lists it.
