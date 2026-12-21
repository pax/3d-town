# Report T02 — Area scene, part 1: scene kind, terrain rule, tile size, forest

Brief: `docs/briefs/T02-area-scale.md`. Date: 18 December 2026. Branch `trails`. Session: Sonnet 5.5.

**Labels.** **measured**: a command of this session gave the number. **assumed**: my judgement. **not checked**: I did not look.

**Result.** `towns/poiana-brasov/town.yaml` builds with GEDTM30 as a 7 km area scene (7 × 7 tiles of 1,000 m, grid step 20 m). The overview is 790,408 B gzip. The largest tile is 392,821 B gzip. The home view loads 823,365 B gzip against the 3 MB budget. The release holds 225,719 trees. Brașov and Sibiu build to the same bytes as before.

## 1. What changed

Commits: `d8710ab` (pipeline), `247f827` (town and pin), `12795dd` (viewer). The commit of the report and `trails.md` follows them.

| File | Change |
|---|---|
| `pipeline/pipeline/build.py` | `kind` (`town` default, `area`); checks that an area has tiles and forest; `terrain.cell_m` (default 10, must divide half the scene size); the wooded polygons go to `load_terrain` for an area (T1 on open ground); the per-tile tree cap for an area; no forest cones and soft colours in the overview of an area; T7 is information for an area. |
| `pipeline/pipeline/terrain.py` | `t1_open_ground()` and the `open_ground` argument of `load_terrain()`. A town keeps the old check and the old log line. |
| `pipeline/pipeline/forest.py` | `MAX_TILE_TREES = 6000`; `cap_per_tile()`; `scatter(max_trees=None)` has no cap. |
| `pipeline/pipeline/tiled.py` | `build_overview(area=...)`: 3 × 3 colour stencil for each overview node; water narrower than 6 m leaves the overview. Default off: a town builds as before. |
| `pipeline/pipeline/export.py` | `manifest.kind = "area"` only for an area. `home_camera.target` passes through (the manifest copies `home_camera` from `town.yaml`). |
| `towns/poiana-brasov/town.yaml` | One config: GEDTM30, `kind: area`, 7,000 m, tile 1,000 m, `cell_m: 20`, home camera. The two other throwaway configs of T01 are deleted. |
| `pipeline/sources.lock.json` | The GEDTM30 window of T01 and a second, wider window (the 7 km scene needs 7.15 km; the fetch pinned `gedtm30_poiana-brasov_window_b27da7e9.tif`, 215,089 B, sha256 `d661e7c1e4f0df45e60182c9b9d82a7014c510c14a8b71223065e4f345cd5173`). The source is the open GEDTM30 file, the normal fetch path. No other download. |
| `viewer/src/camera.ts`, `town.ts`, `main.ts`, `types.ts` | `home_camera.target`; `groundHeightAt()` (a ray down on the overview terrain); `SceneExtent.groundAt`: the orbit target follows the terrain under the view centre, after a pan too; area zoom floor; `manifest.kind`. A town takes the old code path. |
| `viewer/public/towns/index.json` | `poiana-brasov` with `kind: "area"`. |
| `viewer/scripts/e2e.mjs` | `PORT` sets the server port; the checks read the home bearing, the zoom floor and the building centre from the release. No check is weaker for a town. |
| `docs/specs/trails.md` §11 | Five entries (see section 7). |
| tests | Pipeline: 8 new tests. Viewer: 2 new tests. See section 5. |

## 2. T1 on open ground

Measured (`logs/final-poiana-a.log`): 73,231 GEDTM30 cells lie in the scene square. 6,113 (8.3 %) lie outside the wooded polygons. T1 compared those 6,113 cells.

| | Median |
|---|---:|
| GEDTM30, open ground | 945.1 m |
| GLO-30 (raw), open ground | 948.3 m |
| Difference | −3.2 m (limit 10 m; passes) |

T01 measured +3.2 m (GLO-30 minus GEDTM30) outside forest: the same value. The town rule gave −15.0 m for this window and stopped the build.

The wooded polygons are known before the terrain loads (the feature stage runs first), so no stage changed its order. The check runs on the GEDTM30 cells whose centre lies inside the scene square. The fallback (fewer than 200 open cells: all cells, limit 25 m, warning) has a test and did not run here.

## 3. Cell 10 m against 20 m (tile 1,000 m, 7,000 m scene)

Same code, same inputs; two builds. The cell-10 numbers come from the final code (`build-c10b.log`).

| | cell 10 (overview 20 m) | **cell 20 (overview 40 m)** |
|---|---:|---:|
| Tiles | 49 | 49 |
| Tile bytes, raw, total | 67,831,264 | 25,507,772 |
| Tile bytes, gzip, total | 34,394,814 | 13,799,200 |
| Tile gzip: smallest / median / largest | 625,634 / 685,793 / 881,932 | 235,134 / 269,861 / 392,821 |
| Tiles over 0.8 MB gzip | 3 | 0 |
| Overview raw / gzip | 5,201,864 / 2,611,237 | 1,897,800 / 790,408 |
| Terrain triangles in the overview | 264,600 | 71,050 |
| Build time (log line) | 85.5 s | 38.9 s (36.6 s on the first run) |
| Build wall time, peak memory | 110.8 s, 1.73 GB | 51.7 s (while a test run used the machine), 0.89 GB |
| First view, home (gzip, over the wire) | 2.61 MB + manifest and `buildings.json` | 0.82 MB |

Pictures in `shots/cmp-c10/` and `shots/cmp-c20/` (views `ridge-far`, `ridge-near`, `resort`, `slope`; same camera):

- **Ridge lines:** the skyline and the ridges do not differ in a way that I can see. The 20 m overview is softer on the meadow edges (40 m cells), not on the relief.
- **Buildings and roads:** in `resort` and `slope` the buildings, roads and pools stand in the same places and on the same ground in both. No building floats or sinks in the 20 m picture that does not in the 10 m picture.
- **Buildings burial (T7, information):** 96.8 % (16 of 506 over 3 m, worst 8.1 m) at both cell sizes: the numbers are the same, so the grid step is not the cause. 13 of 457 in T01 was GLO-30.
- **Budget:** at cell 10 the viewer loaded only part of the tiles in the `resort` view, because the first-view budget of 3 MB ran out. At cell 20 it loaded all tiles of the screen.

**Decision: keep 20 m** (the brief's rule: buildings and roads sit correctly, ridges do not visibly change). Reason: 20 m halves the build, cuts the tiles to 40 % of the bytes and brings the overview inside 1.0 MB. Cost of the alternative (10 m): three tiles over 0.8 MB, an overview of 2.6 MB. Not checked: a 10 m grid might show a steep gully better. The source has 30 m cells, so 20 m is still finer than the data.

## 4. Tiles, overview, forest

**Tiles of 1,000 m (cell 20).** Raw / gzip: smallest 423,108 / 235,134; median 482,640 / 269,861; largest 1,030,324 / 392,821 (tile `3_4`, the resort). No tile exceeds 0.8 MB gzip. Layers of the heaviest tile (gzip of each layer alone): roads 141 KB (5,683 triangles: path strips and resort roads), forest instances 73 KB, terrain 71 KB, forest ground 61 KB, green 23 KB. A forest-only tile (`5_5`): 232 KB.

At cell 10 the heaviest tile `3_4` is 881,932 B gzip: terrain 273 KB, roads 224 KB, forest ground 217 KB, instances 73 KB, green 69 KB. The cut that helps is the one taken: the 20 m grid (terrain, forest ground and green all follow the terrain triangles).

**Overview (area).** No forest cones. Terrain at 2 × `cell_m`. Main roads by class as before. I also took the rule from the brief for streams: water narrower than 6 m leaves the overview (streams are 2.5 m wide; rivers 8 m stay). Measured: the picture `massif-b0` of T01 had blue dashes along every stream. They are gone. Overview gzip: 936,755 B before the two overview rules (stencil colours and water rule), 790,408 B after (target at most 1.0 MB: met). `ovs` (roads and water) is 45 KB gzip alone.

**Forest.** 225,719 trees in the release (1,354,314 triangles when all are drawn; the viewer draws only the loaded tiles). **Densest tile: 5,100 trees** (tile `0_0`; cap 6,000). The cap never binds at the 14 m spacing: 1,000 m × 1,000 m / 196 m² is at most about 5,100. The cap is code and test and protects a denser setting. The release cap of 10,000 trees applies to towns only. Tree bytes: 24 per tree, 73 KB gzip in the densest tile. A close forest picture (`08-forest-close.png`) reads as forest.

## 5. Checks

**Byte identity (most important).** I built Sibiu and Brașov into the scratch folder before my first engine change (`base/`) and after my last (`after/`), and compared the sha256 of every release file. The `manifest.json` carries a `built` time stamp; I compared it without that key (all other keys equal). All 31 files are equal. The last engine change was `tiled.py` (the `area` argument); the "after" builds ran on the final code. Hashes (sha256, same before and after):

```
## sibiu
a5afd62881a1820ee449a673048f08a8677e502d1393f1dc6cc3131847ae63e9  buildings.json
686e0b0247599259298a89cf156fa21cfa51d3de258de1c39d7a228cdd6f178a  scene.glb
## brasov
647de592c193ccc4929a3f2543d3bc7c68fec3a0209c242d95f3ff2596fee8fb  buildings.json
07d8b15d33ed2d670976a935714ad5dee7d69db170c6d1a19ea5e895fbb3a86d  overview.glb
d2fafb8345343dd63ccda242bdbbac8d8d7d57513a80a8085be06ebd6127d603  tiles/0_0.glb
edf2e64b0baf2c10acfc66ae17b4777836f2a238f7e1df05930755039b16246f  tiles/0_1.glb
b247473073320b937ac38039e71a986445f210ccbc7c373436db1a1a04d55828  tiles/0_2.glb
43a8539ee3fcdcf35687af1483aecaa60ad24a5bd6e13691bfd7b5e5ac1d67e4  tiles/0_3.glb
97f5319fa7d3422c639f84608ca3e3d621c99654f6e64ecf522c1d27692ba337  tiles/0_4.glb
776886d5ee2c7a2beca26fbb9e290469b409a4acc689b161be01430ee84f61d2  tiles/1_0.glb
e4c8b1ae37fa16d192a17bf162162c80d7b95371865106f43e46c50f434688fa  tiles/1_1.glb
9bba76a51d7e14908e781c0b598e93d5a4cd4bcee47ff5d1238d47b25f4389da  tiles/1_2.glb
0364b62c80f093cfd4a6c0faa38526634425f4b82bb86bd1054013515df2f2f9  tiles/1_3.glb
ca1476417bfd91d6975db3b9709ec4c7fae6e31d8c1e955a863cffbc3595378f  tiles/1_4.glb
e083202915494c46ab83c658612c7d0dbd148ebbf830b0fee3c7aef7b4ee388e  tiles/2_0.glb
7bb8cab7fb832b89d3c834295d287f54ae6c36ec9e7649351d7dd18eba01b112  tiles/2_1.glb
2c87f1139b35c3d4bcb211f231259bbccb28eeabb737a2ed0a7c60c7daa8b16e  tiles/2_2.glb
33332dd7360d9956aab87518ea76bef4dfb9240ff5d30688eaad54ae75125d71  tiles/2_3.glb
7be0455d1f60c9535c9bd06b2c08550082e3fa6af941feb28acb51fc7ff43da6  tiles/2_4.glb
1506f2e9701bd6506c2ea4c039b088bdecec3779ba3e82096a722080f0012744  tiles/3_0.glb
c6ca7dc68b45c466ddf05b5dfb3738ea66bf89b25208b9238d4094d9cf6b26dd  tiles/3_1.glb
10d91e15ecbecf7d45cd42af28e54ac94ebe2e85dfc637ecca7520647cce297d  tiles/3_2.glb
e086e94e096b52518777d8060dc62cea1d5a5718b056be589c800a59dfaa4594  tiles/3_3.glb
f46f3682d6a4a90a3dfae1d33c1d91f120ce33eaa3f99d1633c4e3a0ae735055  tiles/3_4.glb
2abc1ffe619f4b2626ccc6bc8c9bcb9465ea19e56c66d9c5a29c497a6aeac4d6  tiles/4_0.glb
2271d4e60971ddc740414e82c01e758ff8a4c823214b1069354c3fa0b66d5375  tiles/4_1.glb
415d113d7288cb1ec52af36abe0c3a5caf2e3780515f01bd9c129351abbcf90d  tiles/4_2.glb
cc75786157df2c542de5692c2c8be061afc6fa69afcd39c2ff8f3fcf68ca2ce6  tiles/4_3.glb
52abe8c361d863c288c3c421d69617f439a598776cd8a610422f1f742f530341  tiles/4_4.glb
```

**Tests.**

- Pipeline: `uv run pytest -q`: **553 passed, 30 skipped, 0 failed** (22 min 4 s). This run started before the coordinator's instruction, so it included `test_worker_survives_a_solver_crash_on_touching_holes`. From then on the test is deselected (`-k "not solver_crash"`), the test file is unchanged, and I ran no further full suite. The solver-crash test passed in the run above.
- Viewer: `pnpm test` 58 passed (5 files); `pnpm build` passes (strict `tsc`).
- New pipeline tests: T1 on open ground (passes where the town rule stops; stops a wrong source; the fallback to all cells warns), `cell_m` (10 and 20 give the same surface; nodes follow the step), the per-tile cap, `kind` and `home_camera.target` in the manifest (and no `kind` for a town), no overview cones for an area, a soft overview blends the forest edge, an area overview drops streams and keeps rivers, `kind`/`cell_m` input checks, T7 as information. New viewer tests: the orbit target follows the terrain under the view centre, also after a pan; a fixed height without the callback.
- `TOWN=brasov pnpm e2e`: **117 PASS, ALL PASSED** (the "after" release, server on port 5183).
- `TOWN=poiana-brasov pnpm e2e`: **110 PASS, 0 FAIL, 1 SKIP** (the "parts" check has no group of three pieces here). Three checks assumed a town and failed at first: the bearing after key presses (hard-coded 30), the zoom floor (hard-coded 0.7) and the phone check (view centred on the origin, where the area has no building). I changed them to read the release (home bearing, kind, centre of the buildings). A town gets the same values as before (0.7, home bearing of its manifest, origin).
- **Determinism:** two builds of Poiana Brașov (`final-a`, `final-b`) give the same bytes in all 52 files (manifest compared without `built`).

**First view of Poiana Brașov** (gzip over the wire, dev server, 1280 × 800, software GL):

| View | Tiles loaded | Wire at the end | Note |
|---|---:|---:|---|
| Home | 0 | 823,365 B | manifest 5 KB, overview 790 KB, `buildings.json` 23 KB. The metres-per-pixel of the home view (about 6.8) is over the load limit of 1.2, so no tile loads. 27 % of the 3 MB budget. |
| Resort (zoom 1.6) | 4 | 2,169,983 B | |
| Summit, near (zoom 1.6) | 5 | 2,387,544 B | |
| Forest, close (zoom 5) | 4 | 2,079,110 B | |

The e2e check "first view: at most 3 MB" reads 1.01 MB. At cell 10 the same first view needs 2.6 MB for the overview alone.

## 6. Pictures

In `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T02/shots/` (1280 × 800, software GL; made with `scripts/trails/shots_t01.mjs`, views in `views-final.json`). I looked at each.

| File | Shows | What is wrong |
|---|---|---|
| `01-home.png` | The home view: the resort at the bottom, the meadow strip from the resort up to the ridge, Postăvaru and the south ridge behind, the whole square nearly in frame. | It is the overview only (no tile): the resort is soft at this zoom. The empty band at the left is the edge of the scene (the target lies east of the centre). No label, no summit mark: later briefs. |
| `02-massif-north.png`, `03-massif-south.png` | The whole massif: `02` from the south (camera looks north), `03` from the north-north-east (camera looks south-south-west). | A dark green carpet, as in T01. The meadow strips and the resort are the only structure. No piste, lift or route yet (brief T03). The scene skirt at the south edge is brown and flat. |
| `04-summit-ridge.png`, `05-summit-near.png` | The ridge in the overview, then near with five tiles loaded. | The tile shows the forest, the meadow of the ridge and the stream. The overview patch at the top left of `05` is smooth and has no trees: it reads as a different material from the tile with trees. Mean colour of an overview patch and of a tile patch differs by 3 to 4 % (R 71.6 against 73.6; measured on `edge3.png` of the scratch folder), so the step is mostly texture. |
| `06-resort.png` | The resort, all tiles loaded. | Buildings, roads and pools sit on the ground. Meadow edges against forest are straight polygon edges. |
| `07-slope-close.png` | The resort edge from the east at zoom 3. | The pistes are not drawn (the T01 gap: they come in brief T03). A brown trail strip crosses the meadow where OSM maps a piste as a track. |
| `08-forest-close.png` | Trees at zoom 5. | Reads as forest. Light green ground between dark cones; a path crosses it. All trees have the same shape. |

Comparison pictures: `shots/cmp-c10/` and `shots/cmp-c20/`; earlier test pictures in `shots/c20*`.

## 7. Picture notes 4 and 6 of report T01

- **Note 6, jagged forest edge on the overview: cause found, fixed.** The overview colours each terrain node by one test (inside the forest polygon or not) and interpolates between nodes. A node is 40 m apart at cell 20 (20 m at cell 10), so each edge became a stair of 40 m steps. Fix: each node takes the mean colour of 3 × 3 points over the cell round it (`OVERVIEW_SOFT_TAPS`). The edge blends over one cell. The change is for an area only (`area=True`); the town overview is byte for byte as before (byte identity above). Test: the colour jump at an edge is split over two nodes (step under 0.8 of the sharp step).
- **Note 4, colour step at the border between overview and tile: cause found; not fixed.** It is not a palette error. Measured (a pixel mean over a patch of 360 × 70 px on each side of the border, `edge3.png`): overview (71.6, 98.5, 60.0), tile (73.6, 102.6, 61.4): 3 to 4 % apart. The step the eye sees is texture and shading: the tile has instanced cones and 10/20 m terrain normals, the overview has neither. In T01 the overview also carried the forest darkening factor (0.90) and forest cones for a town; an area has no cones, so the darkening has no work to do. A fix (a different tone factor for an area, or a tile fade) is a design task: it needs a picture test at several zooms. I report it and do not change it. A town is untouched.

## 8. Deviations (recorded in `docs/specs/trails.md` §11)

1. The overview of an area: stencil colours and the 6 m water rule (not in section 2).
2. `zoomMin` of an area: 1.2 × tile_m / size_m = 0.171 (0.7 × gave 0.1; the whole square filled 36 % of the screen width).
3. A second GEDTM30 window (7.15 km needed).
4. The tile cap does not bind (5,100 against 6,000).
5. Tile 1,000 m, cell 20: measured against 10; section 2 stays as written.

## 9. What failed, and what I assumed

**Failed or went wrong:**

- Two of my new terrain tests were wrong at first (the raster fixture gave under 200 open cells, and the town-rule case did not exceed 10 m). The first full `pytest` run showed them as the two `F`. I fixed the tests. The same run then gave no output for 11 min, while the long Brașov tests of `test_tiled.py` ran (a later run of `test_terrain.py` and `test_tiled.py` took 19 min 37 s with two builds beside it). I stopped that first run and ran again.
- A pytest run I started without the environment variables created `pipeline/.venv` (438 MB) on the internal disk. I deleted it. All later runs used the shared environment.
- `pnpm build` copies `viewer/public/towns/` (symlinks followed) into `viewer/dist/`: 217 MB on the internal disk. I deleted `dist/`. (git ignores it.)
- The first e2e run for Poiana Brașov had 3 failures that came from town-only assumptions in the checks (section 5).
- A comment I put in the middle of a line of `main.ts` broke the file for one shots run; fixed in the same hour.

**Assumed, not measured:**

- The home camera (bearing 180, tilt 35, zoom 0.22, target x 300, z −200) is my choice from four pictures; the resort sits near x −300, z −1,700 and the peak near x +780, z +1,220 (scene coordinates). Another owner taste may differ.
- The `zoomMin` factor of 1.2 comes from one measurement of the scene width at zoom 0.1; I did not measure it at other aspect ratios or on a phone.
- The orbit target follows the overview terrain (40 m cells), not the tile terrain. The difference is a few metres. I did not measure it. The shadow box uses the same height.
- A real GPU: all pictures use software GL. No frame time. No phone view of the area. No viewer memory.
- Sibiu and Brașov were the two identity checks, as the brief says. The other 11 towns were not rebuilt. The code path for a town is the old one; the new arguments default to the old values (assumed from the diff, plus the two identical builds).
- The 6 m water rule drops all streams in the overview, also named ones. A hiking-map reader may want them at massif zoom. Not decided here.
- Per-tile trees are random, with no variation in the cone shape.

**Not checked:** the T7 burial of the 16 buildings against pictures (information only); the sources of the 16 over 3 m; other zoom ratios on the aspect of a tablet; the `Line2` layer and picking (brief T03).
