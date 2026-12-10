# Report 04a — Roofs v2 and terrain v2

Branch: `worktree-agent-a7a127b4317103b02`. Not pushed.

Build command (from `pipeline/`):

```sh
export UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-04a
export UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache
uv run python -m pipeline build ../towns/brasov/town.yaml [--debug]
uv run python -m pipeline --fixture      # writes viewer/public/towns/fixture-py/
uv run pytest
```

## Done

- `roofs.py` is new: `build(buildings, terrain, cfg) -> list[RoofResult]`. It implements spec sections 5.1 to 5.9 and 6. Row-aware straight skeleton with the 20 m party-wall extension, CGAL through `compas_cgal==0.10.0` in one long-lived spawned worker (10 s timeout, restart after a crash or a timeout), hole sanitiser (4.2), height fit (keep pitch, lower to 35 degrees, cut flat), directional gable, skillion, tag rules, flat roofs with parapet, fallback chain. `--debug` logs each fallback with the building id and the reason.
- `terrain.py` is rewritten: 10 m grid aligned to the origin, NW-SE diagonal, barycentric `height()`, skirt 10 m below the lowest node, drape by cutting with the terrain triangles (STRtree) and `constrained_delaunay_triangles`, `outline_samples()` for the base, `load_terrain()` for GEDTM30 and the GLO-30 fallback (5 x 5 grey opening, no blur), T1 check inside the loader.
- `fetch.ensure_gedtm30()` reads a window of the cloud file (4,294 bytes), saves it in `sources/gedtm30_brasov_window.tif`, pins URL, bounds, ETag, Last-Modified, sha256, date and licence in `SOURCES.json`. Later builds read the saved window.
- `town.yaml` has `terrain: {source: gedtm30}`. The manifest carries the GEDTM30 licence line and the Copernicus notice. With `glo30` it carries the Copernicus notice alone.
- `scene.py`: `add_building(b, roof, terrain, layers, seed)` takes a `RoofResult`. `build_scene` calls `roofs.build` once for all buildings. `building_base()` samples the outline.
- `build.py`: terrain block, credits, draping offsets (roads and squares +0.10 m, green and water +0.05 m), summary lines for the roof solver. `heights.py`: one import and one line (`is_flat`).
- `pipeline --fixture` writes `viewer/public/towns/fixture-py/` (committed, `.gitignore` line added).
- 57 tests (v1: 92). Roof checks R1 to R9, terrain checks T1 to T6, crash and timeout of the worker, fallback chain, GLO-30 build.

## Numbers: v2 next to the v1 baseline

| Quantity | v1 | v2 |
|---|---|---|
| Buildings | 603 (307 detailed) | 603 (307 detailed) |
| Roof shapes | flat 428 (296 context), pyramidal 91, gabled 70, hipped 14 | flat 296 (all context), skeleton 270, skeleton_cut 25, skeleton_single 1 (a tower), gabled 5, pyramidal 3, hipped 1, mansard 1, skillion 1 |
| Fit of the 307 detailed roofs | not applicable | full pitch 111, pitch lowered 162, flat top 28 (25 skeleton, 3 tagged), tag rule 6 |
| Solver calls / errors / timeouts / crashes | not applicable | 301 / 0 / 0 / 0 (0 worker restarts) |
| Fallback 1 / 2 / 3 | not applicable | 0 / 0 / 0 |
| Party-wall edges found | not applicable | 1,112 |
| Triangles removed as degenerate (R7) | not counted | 16 (threshold 1e-6 m2, see Decided) |
| `scene.glb` | 2,427,592 bytes | 2,461,872 bytes (limit 3 MB) |
| Triangles | 54,185 | 53,056 (terrain 14,784, roads 14,080, walls 7,034, roofs 6,652, context 6,103, green 3,936, water 267, trees 192) |
| `buildings.json` | 187,537 bytes | 188,417 bytes |
| Build time (after the downloads) | 2.7 s | 3.9 s (roof step 1.66 s; limit R10 60 s) |
| Buried walls (highest terrain under the footprint minus base): median / p95 / max | 0.98 / 3.34 / 10.55 m | 0.94 / 3.48 / 10.95 m |
| Buildings buried more than 3 m | 40 | 45 (GEDTM30), 50 (GLO-30 fallback) |

Terrain elevation at the scene origin, from `terrain_h(0, 0)`: **587.52 m with GEDTM30**, **586.27 m with the GLO-30 fallback**. The spec measured the DEM cell at 586.0 m and 585.5 m. The cubic-spline resampling to the 10 m grid gives the higher value (bilinear gives 586.99 m). Both lie in the T2 range 584 to 590 m. T1: GEDTM30 median 596.9 m, GLO-30 median 598.9 m, difference -2.0 m (limit 10 m). The elevation range of the 840 m terrain is 577.0 to 688.3 m (GEDTM30).

The spec predicted 111 full, 155 lowered, 24 cut and 3 fallbacks on the 293 untagged buildings. The build gives 111 full and no fallback. The other numbers differ a little (lowered 162, cut 25 of the skeleton roofs) because the building set and the tagged buildings differ.

## Tests (verbatim)

```
tests/test_release.py ....                                               [ 15%]
tests/test_roofs.py ........................................             [ 85%]
tests/test_terrain.py ........                                           [100%]

============================= 57 passed in 30.47s ==============================
```

Changed tests, where the spec replaces v1 behaviour:

- `test_roofs.py` is new. The v1 tests of `build_roof`, `pick_shape` and `_roof_faces` are gone, because those functions are gone. The v1 property tests (ridge at or below `height_m`, nothing below the eave, roof area equals footprint area) live on as R1 to R4 for five footprints and four heights.
- `test_release.py::check_release`: terrain faces may have a horizontal normal (the skirt, T5). Added `check_scene_v2` (R1, R2, R3, R5, R6, T3, T4, T5 on the real GLB) for the fixture and for Brașov. The Brașov test also checks R4, R7 to R10, T2, T6 and the licence lines.

## What I saw in the previews

Files: `/Volumes/geana/NAS-devbox/3d-cities/work/preview-v2/` with `view-030.png`, `view-120.png`, `view-210.png`, `view-300.png`, `plan.png`, `zoom-030.png`, `zoom-210.png`. v1: `/Volumes/geana/NAS-devbox/3d-cities/work/preview-v1/` (same names). I opened `view-030`, `view-120`, `view-210`, `plan`, `zoom-030`, `zoom-210` and the fixture zoom. I did not open `view-300`.

- The old town reads as steep tiled roofs. Rows of narrow houses have ridges parallel to the street, with vertical gables on the party walls and hips at the row ends. v1 showed flat boxes and low gables with dark crease triangles. The crease triangles are gone.
- Courtyard blocks keep open yards with eaves on all sides. No roof covers a courtyard (test `test_courtyard_stays_open_and_has_eaves`).
- No roof pokes above `height_m` (R1, 0 violations on 307 buildings). No hole shows with back-face culling.
- The terrain is a calmer surface than v1: the hill west of the square lies lower (bare earth instead of canopy). A grey-brown skirt closes the edge like the side of a model base. Facets of the 10 m triangles are visible on flat shading. Roads and green follow the surface.
- Weak spots: the Black Church is a steep gabled box with a round apse (a landmark model is the job of brief 04b). Some tall narrow roofs in the north-west block look strange from one side (long thin footprints with a deep skeleton). The hill buildings still show buried uphill walls.

## Hard

- Zero-area cells: `polygonize` returns slivers where skeleton nodes nearly coincide. 5 of 306 solver calls failed the check "cells = contour edges" (30 cells for 29 edges and similar). Dropping cells under 1e-4 m2 fixed all five.
- Seams (R5): 5 buildings had edges with 1 or 4 triangles. Cause: a skeleton node 0.3 mm from another vertex made a sliver piece, and removing slivers under 1e-4 m2 opened the surface. I raised the sliver limit to 1e-6 m2 (see Decided).
- The first test weld was a rounding grid. It failed on vertices 0.8 mm apart in z. The test weld now merges vertices within 1 mm with a k-d tree and drops triangles that collapse.
- A one-off script without `if __name__ == "__main__":` made the spawned worker run the build again and hang the shell. The `SolverPool` docstring now says so.

## Decided

1. **Flat roof and parapet.** Spec 5.7 says "top at z_base + h" plus a 0.3 m parapet. R1 says no roof vertex above `height_m`. Both cannot hold. The deck lies at `h - 0.3`, the parapet top at `h`, `eave_m = h - 0.3`. Cost of the alternative: a parapet above `height_m` breaks R1 and the brief ("roofs must not poke above"). In Brașov no detailed building has a flat roof (the 296 flat roofs are context), so this does not show yet.
2. **Sliver limit 1e-6 m2 instead of 1e-4 m2 (R7).** Removing larger slivers opens seams (R5). Normals stay exact: pieces are planar and built in float64. Cost: 16 sliver triangles stay in the mesh that the spec would remove.
3. **Zero-area skeleton cells (< 1e-4 m2) are dropped** before the cell count check (spec 5.3 does not say this).
4. **Tried and rejected:** cleaning the extended polygon (collinear vertices removed) gave 10 fallbacks instead of 5. Snapping pieces to a 1 mm grid broke the weld, because each plane gives a different z at the moved point.
5. **Wall strips instead of triangulating in the (along, z) plane.** The strip between two consecutive profile vertices is two triangles. The result is the same polygon, with fewer failure modes.
6. **Pitched roofs need `r_max >= 0.5 m`**, else flat (heights near 3 m). Spec 5.5 is silent.
7. **Context buildings** are plain flat volumes (no parapet, no solver), as in v1. They count in the party-wall test.
8. **Landmarks:** `kind == "landmark"` is treated as a normal building (placeholder in the `landmarks` layer, as v1). Spec row 1 says "none here". Brief 04b must skip the roof of landmark buildings in `build_scene` when it adds its models.
9. **`eave_hint` is unused.** The spec fits the roof inside `height_m` only. `heights.py` still sets it for `osm_levels`.
10. **Terrain** reaches 420 m (400 m context ring + 20 m). Roads and green are clipped to it. The GEDTM30 window is always pinned (the T1 check needs it for `glo30` too). The window has a 150 m margin.
11. **Drape offsets:** roads and squares +0.10 m, green and water +0.05 m (spec 5.7). v1 used 0.12, 0.08, 0.05.
12. **Skirt colour:** terrain colour times 0.8 (assumed style).
13. **Base:** minimum terrain height over outline vertices, a sample every 2 m, and the extra wall vertices (gable corners); walls start 0.3 m lower. A gable corner 1.2 cm below the minimum broke T3 before I added the wall vertices.
14. **Slope (brief task 3):** the spec gives the rule (lowest outline sample, 0.3 m drop). I applied it. It does not reduce the buried walls (see Open).
15. **`building:part` handling** stays as v1 (parts are own buildings, parent keeps the rest, `min_height` ignored). Brașov has 6 part ways, all on the two landmarks.
16. The street rule (skillion and fallback 2) uses the union of the road and plaza surfaces from `surfaces`, not raw OSM highways. This needed no change in `build.py`.

## Measured

All numbers in the table above, from the build of the pinned inputs. In addition:

- CGAL crashes on two holes that touch at a point: the worker died, the pool restarted it and went on (test `test_worker_survives_a_solver_crash_on_touching_holes`). The 0.10 m hole shrink then solves it.
- Cubic spline against bilinear on the 10 m grid: mean difference 0.24 m, maximum 3.96 m.
- GEDTM30 window: 37 x 53 cells, median 596.9 m, minimum 576.1 m. The raw values are metres (no scale applied).
- Determinism: two builds give the same `scene.glb` and `buildings.json` bytes (test).
- GLO-30 fallback build: 2,461,828 bytes, buried walls median 0.81, p95 3.83, max 9.43 m, 50 buildings over 3 m.

## Assumed

- Pitch 50 degrees and the other pitches of spec 5.1 (spec values, not checked).
- EUBUCCO height is the total height (spec and contract).
- The viewer keeps back-face culling on (party walls face opposite ways on one line). I did not test the viewer.
- GEDTM30 is better than GLO-30 on the hill. There is no ground truth, and GEDTM30 uses GLO-30 as one input.
- T6 (Turnul Alb base within 5 m of GEDTM30) passed without a warning. I did not print the two values.

## Open

- **Buried uphill walls are not reduced.** The spec rule gives 45 buildings over 3 m (v1: 40). A real fix needs a terraced or stepped base, a spec change. I did not invent one.
- **Merge with 04b:** `scene.add_building` has a new signature, `_wall_quads`, `_roof_faces` and `pick_shape` are gone, `build_scene` builds roofs for all buildings. A landmark building must be skipped there (Decided 8).
- **No detailed building is flat in Brașov**, so the parapet code runs only in tests and in the fixture.
- Roof pitch, the street rule and the 20 m extension are unverified against real roofs (spec section 8). Ten houses reviewed by a local reader would settle the pitch.
- Origin elevation is 587.52 m (GEDTM30). The DEM cell value is 586.0 m. A bilinear grid would give 586.99 m. Check against a surveyed point if one exists.
- The viewer should set `polygonOffset` on `roads`, `green` and `water` (spec 5.7, second guard).
- ANCPI 5 m terrain remains unreachable (spec 8). Nothing changed there.
