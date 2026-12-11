# Independent review of the wide Brașov and the landmark set — 11 December 2026

Reviewer: Opus (read-only on code). Brief: `docs/briefs/15-review-wide.md`. Code state: `main` at `e20db22`.
Release reviewed: `viewer/public/towns/brasov/` (built 2026-12-10T23:39:46Z, 25 tiles, 5,709 buildings, 8 landmarks).

## How I checked

- I read the contract (schema 2), `landmarks.md` (Part 2), `terrain.md` §10, reports 09 and 12, the review of 2026-12-10, and `tiles.py`, `tiled.py`, `forest.py`, `export.py`, `build.py`, `scene.py`, `terrain.py`, `fetch.py`, `landmarks.py`, `town.ts`, `types.ts`, the tile parts of `main.ts`, `test_tiled.py`, `test_landmarks.py`, `test_release.py`, `e2e.mjs`.
- Scripts in `/Volumes/geana/NAS-devbox/3d-cities/work/review-15/` (read-only; they write only there):
  - `q1.py`: hashes, sizes, gzip sizes, stats, tile of every building, fids in tile layers and overview nodes, forest instances.
  - `lm.py`, `alb.py`: landmark position and orientation from the tile files.
  - `bastion_ground.py`: terrain under the bastion rings and towers.
  - `nicolae.py`: the west tip of Sfântul Nicolae against the clock tower box.
  - `q4.py`: replay of `build_town` (geometry and terrain only, no `fetch.ensure`) to find the buried buildings and to test floor rules.
  - `courtyard.py`: the courtyard test against the closed (spec-literal) bastion.
  - `dens.py`: forest surface and tree density.
  - `renders/`: the implementer's `shots.py` re-run on the current release for `bastion` and `casa`.
- Tests run: `pytest tests/test_landmarks.py tests/test_tiled.py -k "not wide_brasov and not do_not_depend"`: 101 passed. I did not run the Brașov builds: `fetch.ensure` rewrites `SOURCES.json` and `pipeline/sources.lock.json` on every build (`fetch.py:80`), and two agents share them.
- Pictures opened: renders `casa-n`, `casa-s`, `casa-e`, `ecaterinei-top`, `ecaterinei-w`, `bastion-obl`, `bastion-top`, `nicolae-w`, `nicolae-obl`; viewer shots `bastion-b045`, `bastion-close-b225`, `bastion-close-top`, `casa-b245`, `alb-b307`, `negru-b270`, `ecaterinei-b270`, `nicolae-close-b090`; wide shots `home-b030`, `home-b210`, `far`, `tampa-foot`, `sfatului`, `schei`, `warthe`. Commons photos (local copies of brief 11): Poarta Ecaterinei E1, Casa Sfatului photo 2, bastion T1, T2, T3, T5.
- Labels: **ran** = I executed code; **read** = I read the code; **seen** = in a picture; **inferred** = a conclusion I did not execute end to end; **impression** = my visual judgement, not measured.

## Count

| Severity | Count |
|---|---|
| High | 0 |
| Medium | 5 |
| Low | 12 |

## Question 1 — the tiled release against schema 2: what is correct (ran)

- **Hashes and sizes.** `sha256`, `bytes` and `gzip_bytes` match for `overview.glb`, `buildings.json` and all 25 tiles.
- **Stats.** 5,709 records; `by_height_method` and `by_roof_shape` equal the counts in `buildings.json`.
- **Tile assignment.** For every record, the tile computed from `centroid` (the representative point) equals `tile`. The manifest `buildings` count of every tile equals the records. Border rule (east or south tile) is the same in `tiles.py:29` and `town.ts:269`.
- **Fids across tiles.** Every fid of `walls`, `roofs`, `landmarks` sits in exactly one tile, the one of its record. No record lacks geometry. Every `ov_<tile>` holds only fids of that tile (5,259 buildings in the overview; the others are under 40 m²). `ov_` nodes have no NORMAL.
- **OSM references.** One OSM way has two fids (way/270789191, both `building`). No way has mixed kinds. Fid gaps 5625–5629 are the suppressed landmark parts.
- **Overview hide rule.** `town.ts:342` hides `ov_<id>` and `ovt_<id>` when tile `<id>` joins. A failed tile keeps its overview. Picking and highlight skip hidden meshes. This matches the contract.
- **Forest budget.** 10,000 instances × 6 triangles = 60,000, the cap. Every instance lies inside its tile bounds; counts match `tree_instances`. Measured density: 2.07 km² of wooded surface, one tree per 207 m² (report: 196 m² before thinning).
- **Credits and licence.** Release `licence` ODbL 1.0 with URL. OSM, EUBUCCO, GEDTM30 (the wide window `ec679d54`, sha `c57bd4151cd4`, matches `sources.lock.json`) and Copernicus lines are present with release ids and changes. The landmarks took only measurements from Commons photos and no scan data, so no extra credit is due.
- **Landmark position and orientation** (ran, `lm.py`). For all eight, a known part lands where the spec frame puts it, within 0.1 m: Casa lantern, Biserica Neagră spire, Sfântul Nicolae main spire, Ecaterinei spire, Șchei attic, Negru apex, bastion S tower apex; Turnul Alb has three bartizans on +v (hill) and one on −v (town). None is mirrored or turned by 90°.
- **Earlier review, regressions.** None found. F1 holds in the wide release (104 pitched `osm_levels` buildings, all with eave = 3 m × levels). Every non-landmark record has `floor_m`. Walls, roofs and landmarks use `FrontSide`. Centroids are representative points. The card maps `dataset` strings to labels.

## Findings

### Medium

**M1 — Medium — `pipeline/tests/test_landmarks.py:315–324`: `test_bastion_courtyard_stays_open` does not detect a closed courtyard.**
- What: the test only looks at triangles above 9.6 m. The spec-literal parts close the courtyard with caps at 7.0 m (TS1) and 8.2 m (TS2), which is the failure that the brief-12 decision fixed.
- Verified (ran, `courtyard.py`): with `open_courtyard: false` the test passes; TS1 has 9 and TS2 18 flat triangles between 6.9 and 8.3 m.
- Fix: test every triangle above the courtyard floor (for example above 1 m over `z_base`), not only those above 9.6 m.

**M2 — Medium — `viewer/scripts/e2e.mjs`: no test covers tile streaming or the overview swap.**
- What: report 09 says "`e2e.mjs` knows schema 2" and "`TOWN=fixture-tiled`: ALL PASSED". The only schema-2 line is the zoom floor (line 88). Nothing checks that a tile loads, that `ov_`/`ovt_` hide, that picking moves to the tile, or that a linked building's tile loads first.
- Verified: read.
- Fix: on `fixture-tiled`, add checks through `__town.tiles()`: the centre tile is `ready` at first frame; `ov_<id>` is hidden after `ready`; a link to a building in a far tile selects it after load.

**M3 — Medium — `pipeline/pipeline/build.py:270–273`, `pipeline/tests/test_tiled.py:285`: the wide build fails T7 silently.**
- What: 260 buildings (my replay; report 261) are buried more than 3 m (95.4 % against 98 %). `print_tiled_summary` prints this without the warning that the schema-1 path gives (`build.py:300`). No test of the wide build checks T7. The cause is the 2 m plinth cap of `terrain.md` §10, not mainly the 30 m terrain (question 4).
- Verified: ran (`q4.py`), read.
- Fix: adopt the rule of question 4, then assert T7 in the wide build test.

**M4 — Medium — `towns/brasov/overrides/landmarks.yaml` (`bastionul_tesatorilor`), `docs/specs/landmarks.md` §12: the bastion is buried on three sides, and the proposed per-edge eave fixes only one.**
- What: GEDTM30 puts the ground 9.0 m above `z_base` at the E corner and 8.9 m at the S corner; only the N corner is low (0.3 m). With the ring eave at 13.0 m, about 4 m of wall shows at E and S. In the viewer the bastion reads as a red horseshoe on the grass (`bastion-close-b225`, seen). Photos T1 and T2 show low ground and tall walls at the S corner, so there the 30 m terrain is wrong, not the model.
- Verified: ran (`bastion_ground.py`), seen, photos read.
- Fix: apply the per-edge eave of question 3 for the NE edge. For the S corner, check the ground with the INP scan before a second rise. Do not raise the S side from the DEM alone.

**M5 — Medium — report 12 "Hard" and "Open", `landmarks.md` §13.2 NI5: the overhang diagnosis is wrong, so the proposed narrow box does not fix it.**
- What: the report says the outline is at u −23.1 "at v ±2.4". It is so only for v ≥ 0. For v < 0 the outline reaches u −24.4. The overhang is one-sided: 1.22 m at the NW corner, 0 at the SW corner. The proposed box (v −1.8 … 1.8, u −23.6 … −19.3) still stands 0.53 m out at the NW corner and drops the measured 4.7 m width to 3.6 m.
- Verified: ran (`nicolae.py`; outside area: spec box 3.35 m², proposal 1.18 m², box moved east 0.18 m²).
- Fix: move the box 1.2 m east and keep its width (spec text in question 3).

### Low

**L1 — Low — `pipeline/pipeline/tiled.py:37`: the pieces of one OSM way can lie in two tiles.** way/270789191 has fid 199 in tile 1_2 and fid 200 in tile 2_2 (ran). `kind` uses the outline anchor (`build.py:170`), but the tile uses the piece. A link `s=way/270789191` selects one piece, and the other piece can still show as an overview volume. Fix: assign the tile from the same anchor point as `kind`.

**L2 — Low — `pipeline/pipeline/terrain.py:113`, `tiled.py:140`: a crack can show at the border of a loaded tile.** Tile terrain has no skirt on inner borders. The overview skirt only goes down. Where the 10 m tile is higher than the 50 m overview edge of an unloaded neighbour, the gap under the tile edge is open (inferred; not in the shots). Fix: give tile terrain a short skirt (2–3 m) on inner borders; it is hidden once the neighbour loads.

**L3 — Low — `landmarks.md` §2.2 T1 and C2: from the ENE, a roof line crosses the Casa Sfatului tower at 9 m.** T1 stands 0.07 m behind the C1 wall (v 12.52 against 12.59). The main wall hides the tower foot, and the C2 roof edge forms a thin red band across the tower face (`casa-e`, seen; my re-render shows the same). Recognition point "one full-height shaft from the ground" holds only loosely. Fix: set T1 `v` to 3.29 … 12.62, so that the tower face stands 0.03 m in front of the wall.

**L4 — Low — `landmarks.yaml`, `towers.N`: the N tower face lies 1–2 cm in front of the TS1 wall.** The tower face is at u 18.94; the S edge is at u 18.92–18.93 over the tower's v range (computed from the YAML). The 0.1 m rule of brief 12 was applied to S and E, not to N. The colours are close, so the hatching is faint (inferred). Fix: `d: [0, 7.28]`.

**L5 — Low — report 12, `landmarks-12/renders/bastion-*`: the bastion renders predate the final fix.** They are dated 01:29:19; commit `a561e6f` (TS1 hole C77) is 01:33. `bastion-obl` shows z-fighting hatching on the courtyard wall. My re-render of the current release shows none (ran). The report says "seen after the fix". Fix: re-render before the report; my renders are in `review-15/renders/`.

**L6 — Low — `pipeline/tests/test_landmarks.py:150–155`: no test catches a mirrored or turned model.** `test_model_sits_on_the_outline_centre` allows 25 m and checks x only. Fix: for each landmark, assert the position of one asymmetric part (for example the Casa lantern at u 2.58, v 7.90), as `lm.py` does.

**L7 — Low — `pipeline/tests/test_tiled.py:258`: "files that match the manifest" does not check `sha256`.** Fix: compare `hashlib.sha256` too.

**L8 — Low — `pipeline/tests/test_tiled.py:223`: `test_the_ids_of_a_tiled_scene_equal_the_ids_of_an_untiled_one` uses fids set before tiling, so it cannot fail on fid stability.** The real check is `test_building_ids_do_not_depend_on_the_tiling` (line 317), which needs a build. Fix: rename the synthetic test to what it checks (same faces per fid).

**L9 — Low — `pipeline/pipeline/forest.py:14, 48`: forest cones float 1.1–2.1 m above the ground.** The prototype ring is at 0.2 × height (7–12 m), and the drop is only 0.3 m (read, inferred). From a low tilt the cones hover, more on the downhill side. Fix: put the prototype ring at y = 0, or set the drop to 0.2 × height + 0.3.

**L10 — Low — `landmarks.md` §11.2 EC5: the main roof swallows the inner half of the Ecaterinei turrets.** EC5 starts at 10.7 m and is grown 0.4 m, so it covers the turret bodies (10.4 … 12.9 m) on their inner side. In `ecaterinei-w` the turrets look as if they sit on the roof (seen). In photo E1 the turret bodies stand free and the white wall goes up between them (impression). Fix: start EC5 at 12.0 m, or move the turret centres 0.4 m outwards; check against E1.

**L11 — Low — `landmarks.md` §12.3 TS5: the outer face of the ring is a vertical tile band.** Photos T1 and T3 show a tiled slope visible from the outside, above the white wall. This suggests an outer slope (a ridged ring roof), not a roof that is highest at the outer wall (impression). From afar the tile-coloured band looks similar, so the effect is small. Fix: check with the INP scan before changing anything.

**L12 — Low — `pipeline/pipeline/fetch.py:80`: every build writes `SOURCES.json` and `pipeline/sources.lock.json`, also when nothing changed.** The Brașov tests write into the repository through this. That is why parallel agents cannot run them. Fix: write only when the registry changed.

### Reports 09 and 12: claims that the files do not support (question 5, summary)

- Report 09, "e2e.mjs knows schema 2": only the zoom floor (M2).
- Report 12, "outline at u −23.1 at v ±2.4": only for v ≥ 0 (M5).
- Report 12, "bastion-top seen after the fix": the renders are older than the fix (L5).
- Report 12, "ENE tower as one shaft from the ground: seen": a roof line crosses it (L3).
- Report 12 left the bastion NE wall as the only burial problem; the S corner is just as buried (M4).
- The other measured numbers that I re-checked hold: triangles (4,536), tiles of the landmarks, tile byte sizes, highest points, 60,000 forest triangles, first-view bytes (buildings.json gzip 261,134).

## Question 2 — the eight landmarks against the spec

| Landmark | Recognition points | Deviations | Judgement |
|---|---|---|---|
| Casa Sfatului | WSW wing, arches, tower behind: hold (`casa-s`). NNW/SSE two-stage roof with dormers: hold (`casa-n`, `casa-s`). ENE shaft: loosely (L3). Tower top order: holds. | §8 lantern, onion, ball, arches as specified. | Good. Fix L3. |
| Biserica Neagră | Long dark flank, buttresses, lower choir, spire west: hold (`sfatului`, `home-b210`). | Colours `#8A8172`/`#6B4E3E` (overseer decision). | Good. |
| Turnul Alb | Flat face to the town, rim, small red box: hold, but in shade the tower reads grey (`alb-b307`). | None found. | Acceptable. |
| Turnul Negru | Small tapered stone tower, light glass lid: holds (`negru-b270`). | Bottom ring from YAML (decided; tested by Hausdorff). | Good. |
| Poarta Ecaterinei | Five points from above: hold (`ecaterinei-top`, now opened). White tower, dark base, arch: hold. | Turrets read as sitting on the roof (L10). | Acceptable; check L10. |
| Bastionul Țesătorilor | Ring around an open courtyard from above: holds (`bastion-close-top`; my re-render). Towers: S tall, E, N: placed as specified. White block from N/NE: fails, wall buried (M4). | Open courtyard (decided, justified). Towers 0.1 m proud (S, E; N missed: L4). | The weakest model, because of the terrain. |
| Biserica Sfântul Nicolae | West view, two needles, the rear one higher and north, four pinnacles, front turrets: hold (`nicolae-w`). Long white church, red cones: hold (`nicolae-obl`). | NI5 to NI7 stand outside the outline (M5). Flat lobes at 8 m (spec). | Good. Fix M5. |
| Poarta Șchei | Broad ochre gate, three arches, attic: hold (from report; viewer shots not opened by me). | None found in the YAML. | Not fully checked by me. |

## Question 3 — exact spec text for the two landmark changes

### 3a. Bastionul Țesătorilor: an eave level for each vertex of the ring

Add after the table of §12.3:

> **Amendment (2026-12-11, review 15): eave level for each vertex.** The ground under the outline rises 10.1 m (GEDTM30, brief 12). One eave level buries the NE wall. Each vertex `i` of M gets a rise `r_i` in metres. The same rise applies to vertex `i` of C77 and C, because the rings share the vertex order.
>
> - YAML key `rise`: a list of 11 values, in the vertex order of M. The default is 0 for each vertex.
> - Values: vertex 0 (the E corner, M (18.56, −17.43)) gets 4.0 m. All other vertices get 0. So the NE edge (vertices 0–1) and the SE edge (vertices 10–0) rise linearly towards the E corner. Label: measured for the NE edge (photo T3: "the NE wall top rises about 4 m toward the E corner"); assumed for the SE edge.
> - `loft` (§7.4) accepts a height for each vertex: in a pair `(poly_uv, h)`, `h` is a number or a list with one value for each vertex.
> - TS3: `loft` [(M, foot), (M, 9.5 + r), (C77, 9.5 + r), (C77, foot)] replaces the prism. TS4: `loft` [(C77, foot), (C77, 9.5 + r), (C, 9.5 + r), (C, foot)] replaces the prism. With all `r_i` = 0, both are the solids of the table.
> - TS5: `loft` [(M, 13.0 + r), (C, 9.5 + r), (M, 9.5 + r)].
> - TS1 and TS2 do not change.
> - TS7 (E tower): `h 0 … 20.0`, apex 23.0 (were 16.0 and 19.5), so that the tower stands above the raised eave (17.0 m) at its corner. The highest point stays 23.0 m. `eave_m` stays 13.0 m.
> - Checks: every part stays closed with outward normals; the courtyard stays open; with `rise` all 0, the model equals the model without the key.
> - Limit: this does not fix the S corner. GEDTM30 puts the ground there 8.9 m above `z_base`, but photos T1 and T2 show low ground and a tall wall at the S corner. Do not add a rise there from the terrain alone. Check the S and W sides against the INP scan first (§15.2).

Remove "the rise of the NE wall top" from §12.5 (Omit).

### 3b. Biserica Sfântul Nicolae: the clock tower box inside the outline

Replace rows NI5, NI6 and NI7 of §13.2:

> | NI5 | Clock tower | `box u −23.1 … −18.1`, `v −2.4 … 2.4`, `h 0 … 19.8` | `#E8E2D2` |
> | NI6 | Clock tower roof | `frustum` (squinch, as W3 of §3.2): NI5 rectangle grown 0.3 m at 19.8 → `octagon` r 1.0 centred (−20.6, 0.0) at 24.6; `cone` `octagon` r 1.0 at 24.6 → apex 29.4; ball `octagon` r 0.3, `h 29.3 … 29.9`; cross post `box` 0.12 m, `h 29.9 … 31.2`, bar 0.8 m along `v` at 30.7 | slate `#3E4744`; ball and cross gold `#C9A645` |
> | NI7 | Clock faces (3) | `panel` 1.9 × 1.9 m, centre `h 16.0`: on the W face (`u −23.1`) centred at `v 0`; on the N (`v 2.4`) and S (`v −2.4`) faces centred at `u −20.6` | `#F0EDE4` |

Add under the table:

> Amendment (2026-12-11, review 15): NI5 to NI7 moved 1.2 m east. Measured (OSM, pinned PBF): the west edge of the outline is at u −24.4 for v < 0, but only at u −23.0 … −23.1 for v ≥ 0. The box of Part 2 stood 1.22 m outside the outline at its NW corner. The box keeps its width of 4.8 m (photo SN2: 4.7 m) and its depth of 5.0 m. Its east 0.5 m lies inside NI9 and is hidden. The footprint test uses the 1.5 m zone for NI5 to NI7 again.

## Question 4 — the buildings more than 3 m into the slope

Measured (ran, `q4.py`, replay of the wide build on the pinned inputs): **260** generated buildings are buried more than 3 m (report: 261; one more in the build summary, not explained).

| Tile | Count | Place (approximate) |
|---|---|---|
| 1_2 | 31 | West of the centre: the Graft and the Warthe slope |
| 1_1 | 30 | North-west: Warthe |
| 2_0 | 25 | North edge: the Strajă hill (Cetățuia) |
| 4_2 | 24 | East edge (I did not identify the street; uncertain) |
| 0_3, 0_4 | 19, 19 | South-west: upper Șchei |
| 3_0 | 16 | North-east edge |
| 2_1, 1_3, 0_2 | 15, 14, 14 | Strajă foot, Șchei, west edge |
| 3_1, 2_3, 1_0 | 11, 11, 10 | — |
| others | ≤ 5 each | 2_2 (centre): 1 |

- Relief under these outlines: median 5.9 m, 90th percentile 8.2 m, max 13.9 m. Burial: median 3.9 m, max 11.9 m. Footprint median 217 m². 224 are `building=yes`, 18 `apartments`. 95 lie within 30 m of a wood.
- Terrain slope at these buildings: median 17°, 10th–90th percentile 10°–23°. A 15 m house on a 17° slope has about 5 m of relief. So the relief is the real hillside, not mainly a 30 m artefact. The 2 m plinth cap of `terrain.md` §10 causes the burial.

**Rule that fixes it with the 30 m terrain (measured on the same replay):**

| Floor rule | Over 3 m | Plinths over 3 m | Max plinth |
|---|---|---|---|
| Now: `min(median, z_low + 2)` | 260 | 0 | 2.0 m |
| Cap 3 m | 171 | 3 | 3.0 m |
| Cap 4 m | 156 | 114 | 4.0 m |
| **Burial cap: `z_floor = max(min(median, z_low + 2), min(z_high − 3, z_low + 5))`** | **30** | **121** | **5.0 m** |
| Burial cap without the 5 m limit | 2 | 121 | 10.9 m |

Recommendation: the burial-cap rule with a 5 m plinth limit. It keeps the present floor where burial is small, and lifts the floor on steep plots until the uphill side shows at most 3 m. On the downhill side, 121 houses show a plinth of 3–5 m: a walk-out basement storey, common on the Șchei and Warthe slopes. Then T7 passes (30 of 5,701 = 99.5 %). Write it into `terrain.md` §10 first.

**Data that would do better:** a 1–5 m terrain model would show the terraces cut for each house. The candidate is the ANCPI LiDAR terrain model (LAKI); I do not know its coverage of Brașov or its licence, so check both first. OSM `building:min_level` or `building:levels` on the slope houses would also tell how many storeys show downhill.

## Question 6 — what a resident of Brașov would notice first

Ranked by how fast a local would see it in the shots. Each line says what is verified and what is my impression.

1. **Tâmpa has no "BRAȘOV" sign, and it does not read as a mountain.** Verified: OSM has only a point for the sign, so nothing is drawn (`landmarks.md` §15.1). In `far.png` the 360 m hill looks like a gentle green slope (impression). The sign is the best-known sight from the town. A six-letter model on Tâmpa would fix the first half.
2. **The town walls are missing.** Verified: `features.py` reads no `barrier=city_wall` or `historic` ways. In `tampa-foot.png` the old town ends in a bare beige strip where the wall along Aleea Tiberiu Brediceanu and the walk below Tâmpa stand. Only the towers and bastions that are buildings show.
3. **Houses sunk into the slopes, and a flattened Weavers' Bastion.** Verified: 260 houses are buried more than 3 m, up to 11.9 m (Warthe, Strajă, upper Șchei). The bastion shows only about 4 m of wall on its E and S sides (M4, `bastion-close-b225`).
4. **Bare beige ground and one roof palette everywhere.** Seen: parks and promenades without mapped trees, such as the strip below Tâmpa, read as empty fields. Every pitched roof is the same terracotta, from the old town to the newer villa districts (impression: real roofs vary much more, with brown, grey and metal roofs).
5. **Familiar churches as plain blocks, and an odd Catherine's Gate crown.** Verified: Biserica Sf. Petru și Pavel (tower) and the Orthodox church on Piața Sfatului (domes) are generated volumes (`landmarks.md` §15.1 lists them as candidates). Seen: the Ecaterinei turrets sit in the roof instead of standing free at the corners (L10; impression against photo E1).

## Not checked

- The viewer in a browser; I relied on the shots. The seam crack (L2) is inferred.
- The two Brașov build tests and the tests that build Sibiu (they write `SOURCES.json`).
- Poarta Șchei viewer shots, the `sel-*` card shots, `home-b120`, `home-b300`.
- The INP scans (they need a login).
