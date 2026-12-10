# Report 05 — Repeat in Sibiu

Branch: `worktree-agent-a7005b54af6a3b800`. Not pushed.

Result: **Sibiu builds with zero engine changes.** One new file, `towns/sibiu/town.yaml`. The Brașov output is byte-identical before and after.

Build command (from `pipeline/`):

```sh
export UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-05
export UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache
uv run python -m pipeline build ../towns/sibiu/town.yaml [--debug]
```

## Done

- **Centre.** OSM `way/24536785`: `place=square`, `highway=pedestrian`, `area=yes`, name "Piața Mare" (de: "Großer Ring"), 73 nodes, area 15,317 m2, valid polygon. Found by `osmium tags-filter` on the pinned PBF. Centroid in EPSG:3844: E 434190.95, N 477789.70. In WGS84: **lon 24.151778, lat 45.796690**. (Other ways named "Piața Mare" are pedestrian or service streets; I took the area.)
- `towns/sibiu/town.yaml`: same shape as Brașov, `eubucco_region: RO12`, `terrain: {source: gedtm30}`, no overrides folder, no landmarks file. The pipeline handles a missing landmarks file as designed.
- Release in `viewer/public/towns/sibiu/` (git ignores it). Sources added: GLO-30 tile `N45_E024` (43,180,219 bytes; the build always reads the tile at the centre) and the GEDTM30 window `gedtm30_sibiu_window.tif` (3,600 bytes, bounds 24.144367, 45.791506, 24.159188, 45.801873). `fetch.ensure` pinned both in `SOURCES.json`, which lives on the NAS, not in git. The window passes T1: median 418.4 m, GLO-30 419.0 m, difference -0.6 m.
- Previews and viewer shots, all looked at (see "What I saw").

## Engine changes

**None.** File / lines / reason / minutes: not applicable. Nothing failed, so I changed no engine code. All the work took about 15 minutes of wall time from the first build to the last test run (estimate from log timestamps 23:27 to 23:35, not a stopwatch).

Brașov `scene.glb` and `buildings.json`, built before any Sibiu work and again after all Sibiu work:

| File | sha256 before | sha256 after |
|---|---|---|
| `scene.glb` | `4421c0c30f9fe8a826089bd4f18303997b5e7bcd67273ba447c2d1510c3c3f5f` | `4421c0c30f9fe8a826089bd4f18303997b5e7bcd67273ba447c2d1510c3c3f5f` |
| `buildings.json` | `d69246873e9b674c26301f562fdd467f66a6cd8ef3471379b60e5ae8f7422614` | `d69246873e9b674c26301f562fdd467f66a6cd8ef3471379b60e5ae8f7422614` |

Sibiu: `scene.glb` `2c458cc158493c30ac35174a836b0301d6906a71d716726f0560dda597853e36`, `buildings.json` `1f54c254c51ab3b12688534df838c06f976748b415f3ba46a234c1c9b2dae75d`. A second build with `--debug` into another folder gave the same two hashes (deterministic).

## Comparison

Brașov from the build in this worktree (landmarks of 04b merged). Both: 500 m square, 150 m buffer, GEDTM30.

| Quantity | Brașov | Sibiu |
|---|---|---|
| Buildings (detailed / context) | 598 (300 / 296) | 1,077 (452 / 625) |
| Height methods | eubucco_estimate 556, osm_levels 28, default 10, osm_height 2, landmark_model 2 | eubucco_estimate 406, osm_levels 373, osm_height 257, default 41 |
| EUBUCCO match, outlines matched | 585 of 595 (98.3 %) | 829 of 877 (94.5 %) |
| Roof shapes | flat 296, skeleton 269, skeleton_cut 25, skeleton_single 1, gabled 2, hipped 1, pyramidal 1, skillion 1, landmark 2 | flat 660, gabled 138, skeleton 118, skeleton_cut 32, skillion 69, hipped 41, pyramidal 7, mansard 6, dome 2, gambrel 1, onion 1, saltbox 1, skeleton_single 1 |
| Roof fit (detailed) | full 111, lowered 161, cut 28 | full 42, lowered 131, cut 109, tag rule 135 |
| Solver calls / errors / timeouts / crashes | 297 / 0 / 0 / 0 | 211 / 1 / 0 / 0 |
| Fallbacks 1 / 2 / 3 | 0 / 0 / 0 | 1 / 0 / 0 |
| Party-wall edges | 1,093 | 2,387 |
| `scene.glb` bytes | 2,645,260 | **3,121,664** (contract target 3 MB) |
| `buildings.json` bytes | 187,172 | 312,378 |
| Triangles | 54,688 | 64,331 |
| Build time (sources already local) | 4.1 s (7.4 s on the first run) | 17.2 s, with a 43 MB tile download, a crop and a GEDTM30 window read; roof step 1.6 s |
| Buried walls: median / p95 / max | 0.94 / 3.48 / 10.95 m | 1.05 / 3.92 / 6.97 m |
| Buildings buried over 3 m | 44 of 598 (7 %) | 124 of 1,077 (12 %) |
| Terrain relief inside the 500 m square | 60.8 m | 24.2 m |
| Origin elevation | 587.52 m | 425.37 m |

Triangles per layer, Sibiu: terrain 14,784, roads 13,987, context 12,494, walls 9,106, roofs 6,598, trees 5,448, green 1,875, water 39.

## Tests (verbatim)

```
tests/test_heights.py .....                                              [  5%]
tests/test_landmarks.py .................................                [ 42%]
tests/test_release.py ....                                               [ 46%]
tests/test_roofs.py ........................................             [ 91%]
tests/test_terrain.py ........                                           [100%]

============================= 90 passed in 32.87s ==============================
```

No test reads the Sibiu release. T2 (origin elevation 584 to 590 m) and T6 (Turnul Alb) are Brașov-only checks in the tests, so Sibiu has no automated terrain check beyond T1 inside the loader.

## What I saw

Files, preview (pipeline preview, back faces culled): `/Volumes/geana/NAS-devbox/3d-cities/work/sibiu-05/preview/` with `view-030.png`, `view-120.png`, `view-210.png`, `view-300.png`, `plan.png`, `zoom-030.png`, `zoom-210.png`. I opened all except `view-300.png`.
Files, viewer (Playwright): `/Volumes/geana/NAS-devbox/3d-cities/work/sibiu-05/shots/` with `bearing-0/30/120/210/300.png`, `selected.png`, `overlay.png`, `phone.png`, `phone-selected.png`, `metrics.json`. I opened `bearing-30`, `selected`, `overlay`. I did not open the two phone shots or `bearing-0/120/210/300`.

Reads well:
- Piața Mare, the Piața Mică and the church square read as open plazas with the right outlines. Rows of narrow houses have ridges parallel to the street. Courtyard blocks keep open yards.
- The Evangelical cathedral (west of the square) comes out as a recognisable large church with a tall spire. The reason is not the engine: OSM has `building:part` ways with heights for it. The Catholic church on the square shows a steep gabled nave with a tower.
- The Council Tower (fid 830, way/1590517586, 42 m; I took it for the Council Tower from its position and height, not from a name) is a thin grey square shaft with a small yellow dome on top. It has no baroque cap. The roof shape is `dome`, from the OSM tag.
- Colours work: 118 + 32 skeleton roofs plus 138 tagged gabled roofs give a coherent red-tile town. The height overlay shows the centre is mostly tagged or level-based (blue, teal) and the outer ring is EUBUCCO (orange). That is a useful split to show.

Looks wrong or weak, specific to Sibiu:
- **No dormers.** No "eyes of Sibiu" anywhere. The roofs are plain planes. As expected; the roof spec has no dormer element.
- **Terraces and the upper/lower town.** The relief in the square is only 24 m, in a smooth slope to the south-west. The 30 m model and the 10 m mesh show a soft ramp, not the steep step between Piața Mare and the lower town (Podul Minciunilor side). I cannot say how far the real step is lost, because I have no ground truth. In the view from bearing 120 the lower-town houses just follow the ramp. Buried walls: 124 buildings over 3 m (12 %), more than Brașov (7 %), but the maximum is lower (6.97 m versus 10.95 m).
- **Large church blocks and public buildings** (Brukenthal-area palaces, the Evangelical cathedral complex) come out as red-roofed blocks with the correct outline but without towers, pediments or arcades. The cathedral is the exception (OSM parts).
- **Context ring is plain grey.** The ring holds 625 volumes. At 1,077 buildings the scene is denser than Brașov and the grey wall of context reads heavy in the 210 and 120 views.
- Some courtyard roofs show pale flat rectangles at the roof level (zoom-210, top left). These are tagged flat or skillion parts, not holes. I did not check each one.
- The Council Tower is a name-less building in the data ("Clădire fără nume"). The viewer shows no name for the main sights of the square.

## Hard

- Finding "Piața Mare" needed a filter on ways and relations only. A filter on all objects returned the address nodes of the square first.
- Water has 39 vertices only (a small feature). I did not check which OSM objects they are.
- `TOWN=sibiu pnpm shots` fails with `building 0 not found` at the "selected" step. The script defaults `FID` to 4 for the fixture and to 0 for every other town, and fids start at 1. I ran `FID=830 TOWN=sibiu pnpm shots` (fid 830 is the Council Tower) and it passed. I did not change the viewer.

## Decided

1. **Centre = centroid of the `place=square` area way/24536785**, not of the service streets of the same name. The area is the square the brief names.
2. **Six decimals for the centre** (24.151778, 45.796690). Brașov uses four. Four decimals would move the centre by up to 6 m from the centroid.
3. **No engine change for the 3.12 MB GLB.** The contract (scene-contract section on size) says "at most 3 MB for the 500 m scene" as a target. Sibiu exceeds it by 4 %. A cut (fewer trees, fewer context volumes) would be a design change and would risk the Brașov bytes. Open item.
4. **Downloaded the GLO-30 tile `N45_E024`** (43 MB). The build reads it at every run for the Copernicus credit and for the T1 comparison, even with `terrain: gedtm30`. This is small and pinned by the pipeline, so I did not ask.
5. **Did not add a Sibiu test.** The brief limits changes to `towns/sibiu/` and the engine only when needed.
6. **FID 830 for the viewer shots**, the only fid of a tall building that the "selected" camera sees.

## Measured

- All numbers in the comparison table, from `build` of the pinned inputs.
- Terrain relief inside the 500 m square, from the terrain mesh nodes: Brașov 60.8 m, Sibiu 24.2 m. Whole 840 m mesh: Sibiu -26.0 to +11.8 m around the origin.
- The one solver error: fid 60 (way/96119417), "17 cells for 16 contour edges" on the extended polygon, handled by fallback 1 (`skeleton_single`). No crash.
- Determinism: two Sibiu builds gave identical hashes.

## Assumed

- Origin elevation 425.37 m is correct. The T1 median of the window is 418.4 m, and from memory the square lies near 415 m. That memory is not a source. If true, GEDTM30 with cubic-spline resampling is about 10 m high at the origin, inside the published RMSE of 10.69 m (terrain spec). I did not check against a surveyed point.
- EUBUCCO match rate 94.5 % is lower than Brașov (98.3 %). I did not investigate the 48 unmatched outlines. Possible causes: split footprints, newer OSM geometry, or EUBUCCO gaps.
- The 135 roofs that follow a tag rule are right. I looked at none of them one by one.
- Old-town reading of the preview is a visual judgement only, with no reference photographs.

## Open

- **Size:** `scene.glb` is 3,121,664 bytes against the contract target of 3 MB. A second dense town will meet this again. A decision is needed: raise the target, or thin trees and context volumes (trees 5,448 and context 12,494 triangles).
- **Viewer, a second town needs:** (a) a town switch or list (the default town is hard-coded `brasov`; `#t=sibiu` works through the hash, `home_camera` comes from the manifest); (b) `shots.mjs` and `e2e.mjs` need a valid default `FID` per town; (c) the credits and the name already come from the manifest, which works.
- **Terrain check for other towns:** T2 and T6 name Brașov values. A town-neutral T2 (for example, origin elevation within 10 m of the window median) is a spec change. I did not write it.
- **Landmarks for Sibiu:** no file. The Council Tower, the Evangelical cathedral and the Catholic church are generated volumes. Only the cathedral looks good, because of OSM parts.
- **Dormers:** a roof-spec item if the "eyes of Sibiu" matter. Needs a design.
- **Terraces:** the 30 m terrain cannot show the escarpment. ANCPI 5 m or a LiDAR source is still unreachable (terrain spec section 8).
- **Mixed pinned sources:** `SOURCES.json` is outside git. It now holds the Sibiu GLO-30 tile and window. Back up or version it.
