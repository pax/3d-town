# Report 39 — Windows, clean version

Branch `worktree-agent-a4cb1689c72fed7b1`. Not pushed. First agent built the pipeline and shader parts; it stopped when `/Volumes/geana` was unmounted. A second agent finished the viewer work, the measurements and the tests, without that disk.

## Done

- **Pipeline** (`facades.py` new, `roofs.py`, `scene.py`, `tiled.py`, `export.py`): the `walls` layer carries the vertex attribute `_WALL`. Wall runs, party walls and the building class come from the pipeline.
- **Viewer** (`fx.ts`, `town.ts`): the wall shader centres whole window bays on each wall run; stone plinth tone; no pattern on classes 0, on party walls, on landmark models; off under the source overlay.
- A release without `_WALL` renders with plain walls (checked on a copy of the old Cluj release): `ensureWallAttribute` gives zeros, the shader draws nothing.

## The attribute (contract text, see the end)

`_WALL`: four unsigned 16-bit integers per vertex, not normalised, on the `walls` layer only (schema 1 `scene.glb` and schema 2 tiles).

| Component | Meaning |
|---|---|
| x | Offset c of the wall coordinate: (c + 2048 m) in 1/16 m. `u = X*tx + Z*tz + c`, with (tx, tz) = (nz, -nx) / abs(nx, nz) from the unit normal of the face. c is constant on a face (good for gzip); the vertex shader forms u. |
| y | Length of the wall run, 1/16 m. 0 means no run: no pattern (parapet inner side, run of 4095 m or more, offset out of range). |
| z | Height above the building floor: (z + 32 m) in 1/64 m. The plinth lies below 0. |
| w | bits 0-8 eave height above the floor in 1/4 m; bits 9-11 class; bit 12 shop level; bit 13 party wall. |

A wall run is a chain of outline edges that bend by less than 15 degrees (and drift less than 30 degrees from the first edge): one facade for the layout.

Classes (`facades.py`): 0 none, 1 house, 2 old core (pitched roof kept by the roof rule), 3 grid, 4 hall.
- Class 0 (no windows): `building` in a list of outbuildings, sheds, garages, ruins, bunkers, towers, silos, places of worship, stadiums; `man_made`, `tower:type`, `castle_type`, `power`; `amenity` parking, toilets, shelter, place_of_worship; area under 30 m2; eave under 3.5 m.
- Class 4 (hall, sparse strip): `building` industrial, warehouse, retail, supermarket, manufacture, factory, storage; or commercial with at most 2 floors, 600 m2 or more, eave 9 m or less; or untagged with at most 2 floors, 1000 m2 or more, eave 9 m or less, flat roof. Never when the roof is kept pitched (old core).
- Class 3 (grid): `building` school, kindergarten, hospital, university, college, office, hotel, public, civic, government, dormitory with eave 6 m or more; flat roof with 5 floors or more (levels tag, else eave / 2.8 m); apartments with eave 9 m or more.
- Class 2: kept pitched roof; shop level from tags or eave 6.4 m or more. Ground floor 4.0 m, upper floors 3.4 m, denser bays (assumed values, brief 39).
- Class 1: all other buildings. Shop level (bit 12): `shop=*`, `amenity` restaurant, cafe, bar, pub, fast_food, bank, pharmacy, marketplace, ice_cream, or `building=retail`.
- Party wall: at least half of the probe points (every 1.5 m, 0.5 m outside the edge) lie inside another building outline. Party faces get no windows.
- Plinth: below the floor line, the shader mixes 50% of a grey-brown stone tone (0.30, 0.275, 0.24), darker towards the ground. Only where a run exists.

Class share of wall vertices with a run (measured from the releases): Brasov 0:10.9 1:76.9 2:9.3 3:2.7 4:0.1 %; Cluj 0:8.3 1:68.1 3:21.7 4:1.8; Timisoara 0:10.7 1:57.3 3:29.6 4:2.4; Sighisoara 0:33.6 1:52.2 2:13.3 3:0.8 4:0.2. Party-wall share 21-26 %. Class 2 is rare in Brasov (9 %) because few buildings have `keep_pitched`: old-core houses mostly read as class 1.

## What I changed after the takeover

1. `fx.ts` had an uncommitted edit that matched the final pipeline encoding (offset c, vertex-stage wall coordinate, 1/16 m and 1/64 m steps). The committed `fx.ts` still read the old encoding. I checked it against `facades.py` and the shots (bays centred, no cut windows), then committed it.
2. Fade: full pattern above 11 px per period, none below 5 px (was 10 and 3.6). At 3.6-5 px the pattern read as fine dots (seen in a 12-frame rotation at z 3). Shader cache key `fx-win-3`.
3. Plinth tone only where a run exists (`L > 0`). Before, a release without `_WALL` got all walls in stone tone (z = 0 gives h = -32).
4. **Bug in `roofs.py`:** `wall_meta` was inserted in the middle of the `RoofResult` dataclass; the positional calls then put `level` into `wall_meta` and `reason` into `level`. 7 pipeline tests failed. I moved the field to the end. Geometry and `buildings.json` of the nine releases are not affected (checked: records identical to `main`); the build report fields `level` and `reason` were wrong in builds made before this fix.
5. `test_facades.py` followed the 1/16 m encoding (it still tested 1/32 m) and now checks that u runs from 0 to the run length.

## Measured

**Gzip bytes** (level 6) of the `.glb` files against the main checkout (`/Users/pax/xdev/l/3d-town/viewer/public/towns/`, same aerial roof colour: the colours matched, see the proof):

| Town | Tiles main | Tiles new | Growth | Whole release `.glb` |
|---|---|---|---|---|
| Brasov | 8 679 364 | 9 097 565 | +4.8 % | +4.1 % |
| Cluj | 3 753 027 | 3 897 608 | +3.9 % | +3.4 % |
| Timisoara | 3 463 698 | 3 559 484 | +2.8 % | +2.5 % |
| Sighisoara | 3 697 029 | 3 913 326 | +5.9 % | +5.1 % |
| Iasi | 3 361 335 | 3 505 193 | +4.3 % | +3.7 % |
| Ploiesti | 3 045 395 | 3 196 871 | +5.0 % | +4.2 % |
| Constanta | 2 210 270 | 2 265 953 | +2.5 % | +2.3 % |
| Sibiu (one file) | - | - | - | +3.6 % |
| Oradea (one file) | - | - | - | +2.1 % |

All within the budget (at most +8 % on tiles). Largest: Sighisoara +5.9 %.

**Geometry proof** (`/Users/pax/xdev/l/3d-town/tmp/local-39/geomproof.py`, own glTF reader): for Cluj (10 files), Sighisoara (10), Sibiu (1), Brasov (26), Timisoara (10), every mesh primitive of every `.glb` was compared with the main checkout: POSITION, COLOR_0, NORMAL, `_FEATURE_ID`, indices, array equality. Result: no difference; the only new attribute is `_WALL`. Brasov and Timisoara match too, so the releases carry the aerial roof colour. `buildings.json` records (Cluj, Sibiu, Sighisoara, Brasov) are identical; the manifests differ in `built` and the tile/file sizes only. The script was checked against a negative case (tile 0_1 against 0_0 reports differences).

**First view** (e2e, limit 3 MB compressed): Brasov 2.71 MB, Cluj 2.59 MB, Timisoara 2.89 MB, Sighisoara 2.68 MB, fixture 0.32 MB, fixture-tiled 0.41 MB. All pass. (Main values were not measured; the growth is below 8 % in tiles.)

**Rotation** (Cluj, 12 frames of 1 degree, z 2, 3, 4.5, `?fx=off` as reference): mean absolute luminance change per step with windows on 10.16 (z 3), 11.79 (z 2), 8.43 (z 4.5); off 10.18 and 11.90. Spread per run under 0.35. No flicker spike. Montages show clean windows at z 4.5, none at z 3.

**Tests:**
- Viewer unit: `Test Files 5 passed (5)`, `Tests 55 passed (55)`.
- `pnpm build`: `tsc --noEmit` and `vite build` ok.
- E2E, all `ALL PASSED`: fixture, fixture-tiled, brasov, cluj, timisoara, sighisoara (windows on by default; off under the overlay; on again after; off when the link opens with the overlay; first view under 3 MB; selection, highlight, reload, shared link).
- Pipeline (local venv, `PYTHONPATH` = worktree `pipeline/`): `483 passed, 37 skipped`. The skips: 30 are landmark tests that need a model that is not set (`one model`), 7 need the pinned sources (`pinned sources are not on this machine`: `test_release.py` 2, `test_terrain.py` 1, `test_tiled.py` 4). No failure. Before change 4 above: `7 failed, 476 passed`.

## Shots

All in `/Users/pax/xdev/l/3d-town/tmp/local-39/shots/` (git ignores `tmp/`), 1280 x 800, b=30 p=45, each opened and looked at unless marked. `-on` = default, `-off` = `?fx=off`.

- Brasov centre: `bc-street-on.png`, `bc-street-off.png` (z 8, c 0,0), `bc2-street-on.png`, `bc2-street-off.png` (z 8, c 70,-20; off not opened), `bc-district-on.png` (z 2.5; not opened), `lad1..lad5.png` (zoom ladder z 1.2, 2, 3, 5, 10; opened lad3).
- Brasov block area (Astra blocks, c 1200,960): `bb-block-on.png` (opened), `bb-block-off.png`.
- Cluj: `cj-street-on/off.png` (church, c 0,0; on opened), `cj2-street-on/off.png` (houses, c -160,160; on opened), `cj-district-on.png` (opened).
- Timisoara: `ti-street-on/off.png` (z 7, c 0,-240; on opened), `ti-district-on.png`.
- Sighisoara citadel: `sgc-street-on/off.png` (z 7, c 100,0; both opened), `sgc-district-on.png` (opened), `sg-street-on/off.png` (z 8, c 0,0; on opened), `sg-district-on.png`.
- Phone 390 x 844: `phone-on.png` (opened), `phone-off.png`.
- Old release without `_WALL`: `old-cluj.png` (opened).
- Rotation montages: `rot-on3-montage2.png`, `rot-on45-montage.png` (opened); the 60 frames are in `../rot/`.

What I saw and what still looks wrong:
- **Streets (Brasov, Cluj, Timisoara, Sighisoara):** windows are whole, centred on each facade with equal margins, no cut window at a corner. Low contrast; calm. Good.
- **Blocks (Brasov Astra, Timisoara):** regular grids; read as block of flats at once. The grey-blue windows on the blocks are a little darker than on the houses; acceptable. Roofs of the blocks are flat grey, plain.
- **Brasov old core:** rows of small windows under the eaves; the ground floor is taller. Many facades read as class 1 not 2 (see above), so the bays are not as dense as the brief proposed.
- **Sighisoara:** houses with a very low eave show one window row and a plain wall under a tall roof; looks right. About one third of wall vertices are class 0 (small outbuildings), which look plain on purpose.
- **Landmarks look bare** beside windowed neighbours: Casa Sfatului (Brasov; only the arcade and roof details), the Cluj church St Michael (large plain buttressed walls), the Sighisoara clock tower and the church on the hill, the Brasov parish house. Towers and city-wall bastions are plain by nature. All 28 models have no pattern; I did not change them (brief). I did not open shots of Biserica Neagra, Domul Timisoara or the Orthodox cathedral.
- **Fade:** from about z 3 (Brasov) windows are gone; between z 3 and 4.5 a faint pattern appears. At z 2.5 districts show only roofs. The phone shot at z 5 has nearly no windows (periods under 5 px): same look as off.
- **Cut at party walls and gables:** blank by design.
- **Windows are painted, not lit or recessed;** they read as openings only at street zoom.
- **Plinth:** a quiet darker base at the foot of walls on slopes; not a heavy band any more. I did not check a very steep plot.
- Light cream patches (small flat roofs) on Sighisoara and Cluj shots are geometry; they appear the same with `?fx=off`.

## Hard

- No disk: I could not rebuild, so every pipeline change after the releases were built (`RoofResult` order fix) is proven by the unit tests, not by a new release.
- The e2e runs are slow (software GL, 3 to 6 minutes per town) and were run partly in parallel with a broken `fx.ts` (a back tick in a shader comment broke the template string). The Brasov, Cluj and fixture-tiled results above come from a clean re-run.

## Decided

- Fade end moved to 5 px per period (dots below that).
- Plinth tone only with a run (old releases unchanged); a release without `_WALL` shows plain walls, no windows.
- `wall_meta` last in the dataclass instead of making all calls keyword calls: smallest change.
- Did not touch class thresholds or colours after the shots: they look calm and right.
- Did not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`: the contract text is below for the owner.

## Assumed

- Floor heights 4.0 / 3.4 m (class 2), 2.8-3.0 m others: from the brief, not measured.
- The two-build byte identity holds: the pipeline has no new randomness (the builder is deterministic and the new code uses no hash or time), but I did not build twice.
- Gzip level 6 is close to the server's.

## Open

- Class 2 is rare in Brasov: if denser old-core bays are wanted, the class needs another test than `keep_pitched` (for example the town's old-core polygon).
- Windows are not lit or recessed; a normal-map or small inset would help at street zoom (not done).
- The `fixture-py` release was regenerated with the new writer (commit `ae8f6ea`).

## Needs geana

- Rebuild of the nine towns with the `RoofResult` fix (the releases in the worktree were built with the wrong `level` and `reason`; geometry and `buildings.json` are not affected).
- The two-build byte identity check.
- The full pipeline suite with the pinned sources (7 tests skip: release, terrain, tiled).
- Real baselines "from `main`" (task 1): I used the main checkout releases as they are.
- Build report statistics of the rebuilt towns.

## Contract text to add (scene-contract.md, v2.11)

> **`_WALL` (layer `walls`).** A vertex attribute with four unsigned 16-bit integers (not normalised). x: offset c of the wall coordinate, (c + 2048 m) in 1/16 m; the distance along the wall run of a point at scene (X, Z) is `u = X*tx + Z*tz + c`, with (tx, tz) = (nz, -nx) / length of (nx, nz) from the unit face normal. y: length of the wall run in 1/16 m; 0 means no pattern. z: height above the building floor, (z + 32 m) in 1/64 m; the plinth lies below 0. w: bits 0-8 eave height above the floor in 1/4 m; bits 9-11 building class (0 none, 1 house, 2 old core, 3 grid, 4 hall); bit 12 shop level; bit 13 party wall. A wall run is a chain of outline edges that bend by less than 15 degrees. A viewer may draw windows on classes 1 to 4 outside party walls. A release without `_WALL` has no window pattern. Windows are not drawn on landmark models.
