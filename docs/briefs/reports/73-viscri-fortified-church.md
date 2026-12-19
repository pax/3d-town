# Report 73 — the Viscri fortified church

Branch `brief-73` (base `f913c6b`). Labels: **measured** = a command of this session gave it; **assumed** = my judgement; **not checked** = section 8. Pictures, logs and scripts: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-73/` (`pics/`, `b-*.log`, `m1.py`..`m3.py`, `aer.py`, `shot.mjs`). The plan, the photo and their licence line: `/Volumes/geana/NAS-devbox/3d-cities/research/viscri-73/` (Commons, CC BY-SA 4.0, generic client name, 4 requests).

## 1. Measures (all in the spec section 9)

- **Frame (measured).** Church `way/342740064`: 256.8 m², angle -1.21 degrees, 29.74 x 9.98 m, centroid (-421.16, -60.41); 1.97 m east and 0.06 m north of the node. `expect` = area 256.8, angle -1.21.
- **Plan fit (measured).** Scale 0.0840 m/px. Tower 2 residual 3.24 m (over the 3 m limit). Towers 3 to 6: centre distance to their ring bulge 1.7, 1.5, 2.7, 4.1 m; each plan rectangle touches the ring outline. Tower 6 (4.1 m) and tower 2 (3.24 m) miss. Decision: OSM wins, so the five towers use the minimum rectangle of their OSM bulge and the gate uses the OSM outline.
- **Relief (measured, GEDTM30 10 m grid).** Church 0 to 1.63 m; keep 1.11 to 1.63; ring -2.78 to 1.45; towers 3 to 6 and gate between -2.80 and 1.24. The grid puts the church at about 573 m; the published height is 581 m (BW). The grid smooths the mound.
- **Aerial check (measured, with an assumed lean).** The orthophoto shows the red hall roof 11.4 m north of the centre of the OSM church outline (picture `pics/aerial-church.png`, 12 px/m, outlines drawn at the fitted shift of 0.25 m west and 1.5 m north). The town shift is already in that picture. Lean of the roof over a 4.5 m eave: about 0.33 m per metre of height (assumed from the 1.5 m shift of the town's own eaves), so 2 to 3 m for the 8 to 15 m hall. **About 7 to 9 m stay unexplained.** The towers show the same: tower 3 roof about 9 m, tower 6 about 10 m, tower 5 about 6 to 9 m north of their bulges (read by eye). The ring band itself fits the photo. So the church group probably lies 7 to 9 m south of the real building in OSM, or the lean is much larger than the town fit says. I changed no OSM data; the model follows OSM. A later brief can move the group with an override once an owner decides.

## 2. Build

- Model `fortified_church` in `pipeline/pipeline/fortified.py`; hook (nine lines) in `apply_landmarks`; values in `towns/viscri/overrides/landmarks.yaml`; spec section 9.
- Parts: keep (stone, gallery, pyramid, finial), hall (eave 8 m, 55 degrees, straight skeleton in the worker), 7 buttresses, the ring (outer wall, lean-to band cut by the towers, inner wall), towers 3 to 6, the gate with painted arch and two loopholes, two pieces of the low wall.
- **585 triangles** (budget about 2,000).
- **Records:** 449 before, 447 after (3 suppressed, 1 landmark). Landmark record: `way/342740064`, fid 2, `height_m` 31.0, tile 0_1.
- **Suppressed (measured):** fid 1 `way/342740062` building (the ring, 8.8 m, 779 m²); fid 2 `way/342740064` building (the church, 9.4 m, 257 m²); fid 3 `way/342740069` building (the gate, 8.0 m, 86 m²). The zone "inside the ring hull plus 2 m" removed nothing else.
- **First view (measured, `first-view.mjs`, same code, with and without the YAML):** desktop 1280 x 800: 3,210,504 B before, 3,230,590 B after, **+20,086 B**; phone 390 x 844: 1,833,125 B before, 1,845,827 B after, **+12,702 B**. Limit 50 KB. (The desktop figure was over the shared budget before the change too.) By file: overview.glb +12.8 KB gzip, tile 0_1 +6.2 KB.

## 3. Pictures (what reads, against spec section 5)

Files in `pics/`: `home.png`, `vN/vE/vS/vW.png` (camera bearing 0, 90, 180, 270; pitch 35; building centred), `front.png`, `front2.png`, `sheet-front.png` (the Frontansicht photo beside the scene, bearing 310), `aerial-church.png`.

- **Reads:** from the home view a white enclosure with a red roof all round on the hill; the grey keep rising at the west end with a dark gallery and a red pyramid roof; the steep red roof of the church inside; the towers with dark galleries and steep pyramid roofs; the south house with two roofs side by side (as in the photo); the gate arch and the two slits; the buttresses round the apse; a low wall with a red cap at the field edge.
- **Does not read, or differs from the photo:** (1) the pyramid roofs are plain; in the photo they flare at the eaves and the galleries are deeper; (2) the whole is a plain white box set: no loopholes, windows, plaster texture or arcades (spec section 6 omits them); (3) the east house is a large blank white block with a plain red roof; (4) the church sits south of the courtyard centre because OSM puts it there (see the aerial check); (5) the low wall draws only two pieces, and a red line at some bearings; (6) walls in shade look grey, as for every landmark.
- I did not compare the four bearings with photos of the north, west and east sides: no photo was looked at for them.

## 4. Byte compares (measured)

- Viscri, two builds with the new code: every file identical; `manifest.json` differs only in `built`.
- Sibiu and Sighișoara, new code against the code of `f913c6b`: every file identical; `manifest.json` differs only in `built`.
- `sources.lock.json`: no change (`git status` clean after the builds).

## 5. Tests

`pipeline/tests/test_landmarks_viscri.py` (13 tests, 4 s on a warm worker): guard stops a church 10 % larger, one turned 3 degrees, a ring 10 % larger; live outline passes the guard; the lean-to never slopes outward on a plane (3 %), a 6 % plane and a 7 m mound; the hall roof stays in the outline and has the ridge of 55 degrees; two builds give the same bytes; budget, parts and keep height; the hook suppresses the three ways and a shed inside the ring and keeps one outside. Full suite: see section 7.

## 6. Decisions I made (the owner is away)

1. OSM wins over the plan for the tower rectangles (tower 6 misses by 4.1 m). Reversible: the numbers are in the YAML.
2. The low wall lines are copied into the YAML, because `features.py` is outside the brief's folders. `max_m` 40 m, not 25 m, since nothing lies within 25 m. Reversible; a later brief should let `features.py` pass `barrier=wall` lines to the landmarks.
3. The wall thickness of 1.2 m is not modelled (no separate cap).
4. The band repair raises the outer edge where the ground rises inward (9 repairs, at most 1.5 m). I chose this over lowering the eave, which would put it under the ground.
5. The build stops (`LandmarkError`) on ground steeper than about 6 to 10 percent under the ring: no silent wrong roof. Real Viscri needs 9 repairs and passes.
6. The record keeps the church's OSM id and `height_m` 31.0 over the keep base.

## 7. Full test run

`uv run pytest -q -k "not solver_crash"`, run alone after the last code change: 569 passed, 30 skipped, 1 deselected in 1504 s (`pytest.log` in the work folder).

## 8. Not checked

- No survey height of any part: all heights are the spec values (photo or assumed).
- The north, east and west sides against photos; the sheet covers the south-east only.
- The viewer's e2e (`pnpm e2e`) and unit tests: not run (no viewer change). The first view was measured with `first-view.mjs`.
- The aerial offset of the towers was read by eye from one crop; only the hall roof offset (11.4 m) was measured by pixel rows. The lean of 0.33 is assumed from the town fit.
- The mobile first view of the church at close zoom; the tile edge: the church lies in tile 0_1 only.
- The solver fallback (gable roof) is not tested; the solver did not fail in the final builds (one retry on the first call in the first build, when the machine was busy).
