# Report 13: far-zoom detail levels, richer overview, condition-based checks

Branch `worktree-agent-a92f996b0979f280c`. Never pushed.

## Done

- Viewer unloads and loads tiles by screen scale (rule below). Code: `viewer/src/lod.ts` (pure rule, unit tested), `TileLoader.update/unload` in `viewer/src/town.ts`, `settleView` in `viewer/src/main.ts`.
- Overview (`pipeline/pipeline/tiled.py`): terrain every second node (20 m cells, was 50 m), main roads and water as draped nodes `ovs_<tile>`, large pedestrian squares, the eight landmark models at full detail as `ovl_<tile>`, building volumes `ov_<tile>` (landmarks no longer have a volume). `export.py`: `ovs_` has no NORMAL. `build.py`: passes `surfaces` to `build_overview`.
- Viewer checks: no fixed waits left in the logic of `e2e.mjs`; `__town.quiet()` and `waitQuiet`/`settle` in `lib.mjs`.
- New checks (e2e section 10): far view loads no tile; zoom in loads; zoom out unloads and frees geometry; a link from afar loads only the tile of the building; clearing the selection unloads it.
- New tools: `viewer/scripts/lod-measure.mjs` (before/after numbers), hook `__town.memory()`.
- Small viewer fix found by the checks: the glide speed now reads `getCoalescedEvents()`, because a slow frame merged all moves of a flick into one event and the glide never started.

## The rule (scale = metres of ground per CSS pixel, "mpp"; the camera is orthographic)

| Constant | Value | Meaning |
|---|---|---|
| `LOAD_MPP` | 1.2 | at or below this scale, tiles may load (desktop 1280x800: zoom >= 0.625; home zoom 1 is 0.75 m/px) |
| `KEEP_MPP` | 1.6 | above this, every tile unloads (zoom < 0.47); between 1.2 and 1.6 nothing loads, loaded tiles stay (hysteresis) |
| `LOAD_MARGIN_M` | 120 | tiles meeting the screen ground box plus 120 m load, nearest to the view centre first |
| `MAX_DETAIL` | 12 | at most this many tiles load for one view |
| `KEEP_MARGIN_M` | 200 | a loaded tile stays while it meets the screen box plus 200 m |
| `MAX_RESIDENT` | 12 | memory budget: above 12 loaded tiles, the farthest from the view centre unload |
| pinned | - | the tile of the selected building always loads and stays (link or click) |

An unloaded tile shows its overview pieces again (`ovt_`, `ovs_`, `ovl_`, `ov_`); a loaded tile hides all four in the same step. Unload = remove the group, `geometry.dispose()` (and `InstancedMesh.dispose()` for forest trees), drop pick tables, subtract triangles. Materials are shared and stay. A tile that finishes loading after the view moved on is dropped. Render on demand is kept: `settleView` runs 180 ms after a camera change; nothing runs when idle.

## Measured (headless SwiftShader, 1280x800; load average was high from other jobs, so compare, do not trust absolutes)

Method: `viewer/scripts/lod-measure.mjs`, same script on both sides. Before = baseline viewer plus the old overview file (kept as `overview-before.glb`). "Drawn" = triangles and calls of one frame without shadow pass, after waiting for the loader. Far = `z=0.3` (2.5 m/px), home = `z=1`.

| | Before | After |
|---|---|---|
| Far: tiles loaded | 25 | 0 |
| Far: drawn triangles / draw calls | 579,420 / 174 | 117,454 / 74 |
| Far: gzip loaded | 9.39 MB | 1.42 MB (overview 1.16 + buildings.json 0.26) |
| Far: orbit frame median / p95 | 466 / 908 ms | 91 / 103 ms |
| Far: JS heap, GPU geometries | 55.8 MB, 222 | 20.1 MB, 74 |
| Home: tiles loaded | 9 | 9 |
| Home: drawn triangles / calls | 205,290 / 67 | 207,630 / 67 |
| Home: gzip loaded (settled) | 4.13 MB | 4.58 MB (the overview is 0.45 MB larger) |
| Home: orbit median / p95 | 162 / 175 ms | 148 / 160 ms |
| First view at home zoom (overview + buildings.json + tile 2_2) | 1.43 MB | 1.88 MB (budget 3 MB) |
| After pan round the town (11 stops, 1000 m ring) and back to the centre: tiles resident | 25 | 12 |
| same: GPU geometries / JS heap | 212 / 55.9 MB | 155 / 38.8 MB |
| same: peak tiles resident | 25 | 12 |

Overview file: 2.68 MB raw, 0.714 MB gzip before; 4.0 MB raw (sum of nodes: terrain 1.19, surfaces 0.21, volumes 2.43, landmarks 0.49), 1.162 MB gzip after. Landmarks cost 4,536 triangles.

### Tile hash proof

SHA-256 of the 25 tile GLBs and `buildings.json` before the change and after the final build: `diff` of the two lists is empty (identical). Lists: `/Volumes/geana/NAS-devbox/3d-cities/work/lod-13/hash-before.txt`, `hash-after.txt`. Sibiu `scene.glb` `eb8983842c5859f9bb55c0a8708f9544b2745983c318879a3d1901c9686cf23e` and `buildings.json` `8cf31dc7f73e6511a80098950d40dba619862c10d42375f10cca1902f0149d01` are unchanged from reports 09 and 12.

### Tests

- `TOWN=brasov pnpm e2e`: `ALL PASSED` three times in a row (runs 1, 2, 3; logs `e2e-brasov-{1,2,3}.txt`). Runs 1 to 3 used the same files (the commit after run 1 only recorded them).
- `fixture`: ALL PASSED (LOD section skipped, single file). `fixture-tiled`: ALL PASSED (LOD section skipped: tiles of 120 m show detail even at the lowest zoom, 0.77 m/px). `sibiu`: ALL PASSED (built here first; hashes above).
- Viewer unit: `Test Files 5 passed (5)`, `Tests 32 passed (32)`. `pnpm build`: ok.
- Pipeline: `173 passed in 198.68s (0:03:18)`.

## Screenshots (`/Volumes/geana/NAS-devbox/3d-cities/work/lod-13/shots/`)

`far.png`, `far-b200.png`, `skyline.png` (b250, tilt 25), `min.png` (lowest zoom), `home.png`, `sw1.png` (z 0.55), `sw2.png` (z 0.62, last overview step), `sw3.png` (z 0.64, first detail step), `sw4.png` (z 0.75).

Seen: far view reads the whole square with main roads, the park, the river, water, shadows of the volumes, forest on both hills; Biserica Neagră (dark) and the spire of Casa Sfatului are visible; on the skyline view the church spire stands out. sw2 to sw3: pop of roofs (flat tops to pitched roofs) and trees appear; no hole, no doubled building, tile edges continuous. sw4 and home: normal detail. I did not open `far-b200.png`, `sw1.png`.

## Hard

- The e2e glide test failed on every slow run. Cause: Chromium merges pointer moves per frame, so the viewer saw one move and no speed. Fixed in the viewer (coalesced events) and in the test (CDP mouse events with their own time stamps, and `button: left` on release).
- A load average of 60+ from other jobs made `openView` time out at 30 s and left stuck test processes; I raised the load wait to 120 s and killed the leftovers.
- Roads on a 20 m terrain gave 670 kB raw of slivers; opening pedestrian areas (radius 3 m) cut `ovs_` to 207 kB.

## Decided

- Rule by screen scale, not camera distance: the camera is orthographic, so scale is the only distance that matters for detail.
- Hysteresis (1.2 load, 1.6 keep; 120 m load, 200 m keep margins) so a tile does not flip at the edge. Cost: a longer lived tile between the two thresholds.
- Terrain step 2 (20 m) instead of 5: +0.4 MB gzip. First view is 1.88 MB, inside 3 MB. Step 3 does not divide the 50 nodes of a tile.
- "Main roads" = road polygons opened by a 6.6 m circle (tertiary and wider). `features.py` carries no road class and is off limits, so width stands in for class. Residential streets (6 m) drop out; some wide residential or laned streets stay.
- Pedestrian squares: opened by 3 m, at least 600 m2. Paths and trails stay out (first try kept all trails and cost 0.46 MB more).
- Landmarks sit in `ovl_<tile>` with normals and no `ov_` volume (no doubled model).
- Overview volumes now cast shadows (cheap: the shadow map renders once per change).
- Pitched roofs in the overview: not done, flat volumes with the roof colour stay. Reason: the budget would allow it (about 1.1 MB free in the first view), but the far view reads well without them (screenshots) and a ridge fit for 5,000 outlines is new geometry code with a risk of visible faults at 2.5 m/px. Not measured as a prototype.
- Pinning the selected tile also applies to a click at far zoom: that tile then loads (a visible pop).

## Contract text proposed (not written to `docs/specs/`)

Schema 2, `overview.glb`: per tile `ovt_<id>` (terrain, 20 m cells, vertex colours, skirts), `ovs_<id>` (main roads, large squares and water draped on that terrain, vertex colours, no NORMAL), `ovl_<id>` (landmark models at full detail, with `_FEATURE_ID`, with NORMAL), `ov_<id>` (flat-top volumes of the other buildings, no NORMAL, with `_FEATURE_ID`). The viewer hides all four when tile `<id>` is loaded and shows them again when it unloads. The viewer may load a tile only when it is close enough for the detail to matter and may unload it at any time; the overview must show the town without any tile.

## Assumed

- SwiftShader times say nothing absolute about a phone; heap numbers are JS heap only, GPU memory is not measured (geometry count stands in).
- Thresholds 1.2 and 1.6 m/px come from the look of sw1 to sw3 and from the tile count (about 12 at the switch), not from a user test. On a phone (portrait) the same scale is reached at a lower zoom number, so the switch happens earlier in zoom terms.
- `gzip_bytes` figures come from the manifest (level 6); `buildings.json` gzip measured with Node zlib level 6.

## Open

- First load of a tile after an unload fetches the file again (HTTP cache decides); there is no in-memory cache.
- The roads of the overview are not the road classes: wide residential streets can appear, narrow tertiary roads can drop out.
- Overview terrain is still smooth (20 m); the hills show no trees from afar.
- `pipeline/sources.lock.json` is changed by a build (new pinned entries for RO11 and a Copernicus tile); I reverted it and did not commit it. Someone should decide if it belongs in git.
- `shots.mjs` (not the e2e suite) had one fixed wait; it now uses `settle`. `lod-measure.mjs` keeps one 450 ms wait because it must also run on the old viewer, which has no `quiet`.
