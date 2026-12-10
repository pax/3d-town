# Report 07 — Pipeline fixes from the Opus review

Branch: `worktree-agent-a9d24eec375f9b05d`. Not pushed. Tests: 103 passed (before: 88 passed, 2 deselected, by the review).

## Done

Each finding is fixed, not fixed (reason) or not reproduced.

| Finding | Result |
|---|---|
| F1 (high) | **Fixed.** Reproduced first: in the old release, 15 of 16 detailed `osm_levels` buildings had `eave_m` far from levels x 3 m (fid 23: levels 2, eave 4.5 m; fid 24: levels 3, eave 6.0 m). Now `_fit` takes `eave_hint`: eave = hint, roof budget = `h - hint` (3 m). New values: fid 23 eave 6.0 m, fid 24 eave 9.0 m. 16 of 16 detailed `osm_levels` buildings now have eave = levels x 3 m. |
| F17 | **Fixed.** `test_floor_count_house_keeps_its_wall_height` (4 cases) and `test_floor_count_house_with_a_low_roof_reports_the_real_ridge`. I ran the new tests against the old code: they fail there (4 of 4, plus F6 and F7 tests). The Brașov build test also asserts eave = 3 x levels. |
| Floor rule, T3, T7 | **Done.** `Terrain.floor_levels` (median, cap 2.0 m). Walls start at `z_low - 0.3 m`. Plinth band coloured wall x 0.8. `floor_m` in `buildings.json`. T3 rewritten: terrain above the wall bottom. T7 in the build summary and in the Brașov test. **Sibiu fails T7: 97.8 % against 98 % (10 of 452 detailed buildings).** See Open. |
| F12 | **Fixed.** The summary prints detailed and context separately (numbers below). |
| F5 | **Fixed.** `assign_heights(..., half_det=)`: a context volume gets no roof allowance. Test added. Brașov: the 11 context buildings with levels are now levels x 3 m flat. |
| F6 | **Fixed.** `_classify` takes the type pitch for a tag without `roof:angle` (church 55, outbuilding 30). Test added. I did not count the affected buildings. |
| F9 | **Fixed.** `roofs.build` takes `extra_outlines` (the landmark outlines) for the party-wall tree. Test added. No effect in Brașov: `party_edges` stays 1093. |
| F10 | **Fixed.** `representative_point()`. |
| F11 | **Fixed in code, effect zero.** Rows without height now stay in the uniqueness test. Count of affected outlines: **0 in Brașov (0 of 1,205 EUBUCCO rows have no height) and 0 in Sibiu (0 of 1,891)**. Matches: Brașov 585 of 595, Sibiu 829 of 877, same as the old rule. Test added with synthetic rows. |
| F7 | **Fixed.** The tower rule writes `roof_shape: tower` (Brașov: Turnul-type tower 1). |
| F8 | **Fixed by removal.** The second plain call was identical to the first. I removed it; no counter. Fallback 2 still follows. |
| F16 | **Fixed.** `roof_pitch_deg` is in `buildings.json` for every generated pitched roof. |
| F18 | **Fixed.** Asserts `status == "crash"` and `pool.restarts == 1`. Skipped unless macOS arm64. |
| F19 | **Fixed.** `test_loader_stops...` asserts that grid row 0 is the south edge, the last row the north edge, and that columns run east. |
| F20 | **Fixed.** The GLO-30 test copies `overrides/`, and asserts that both landmarks exist. |
| F22 | **Manifest part fixed.** `licence: "ODbL 1.0"`, `licence_url`. The credits panel text belongs to the viewer: not done. |
| F24 | **Manifest part fixed.** OSM `url` is `https://www.openstreetmap.org/copyright`; the download address moved to `download`. The viewer link: not done. |
| F25 | **Manifest part fixed.** Each source has `licence_url`; GEDTM30 has `changes: Resampled to a 10 m grid (cubic spline, EPSG:3844)`. OSM, EUBUCCO and Copernicus have a `changes` text too. Viewer part: not done. |
| Sources lock | **Done.** `fetch._save` writes `SOURCES.json` and `pipeline/sources.lock.json` (committed, 6 entries incl. both GEDTM30 windows). |
| Sibiu size | **No lossless cut reaches 3 MB. Nothing cut.** See Measured. |
| F2, F3, F4, F23, F26 | **Not fixed: viewer findings.** Out of scope (do not touch `viewer/`). |
| F13, F14, F15, F21 | **Not fixed: report wording and an untested behaviour.** F15 (588 vs 585): the build now prints 585 of 595, equal to the review replay. I did not look for the cause; the audit script counts differently (open). |

## Hard

- **File size.** The first plinth design added a separate band to every wall edge, 4 extra vertices each. Brașov went from 2.65 MB to 3.46 MB. I tried bands from 0.3 m (3.26 MB) and 0.5 m (3.10 MB), then dropped the band on context volumes (2.91 MB), then moved the band minimum to 1.0 m (2.74 MB; the spec counts plinths over 1 m). The wall bottom still goes down to `z_low - 0.3 m` for every building.
- Window previews: my first crop clipped triangles and gave spikes. I changed the script to draw all triangles near the window and frame by `focus`.
- Roofs grew in Sibiu (11,471 to 13,079 vertices) because the eave hint forces more cut roofs.

## Decided

1. **`height_m` follows the ridge.** For a floor-count building, `height_m = eave + actual roof rise`, at most levels x 3 + 3. Small roofs that fit under the 3 m allowance report a lower `height_m` than the old levels x 3 + 3. Alternative (keep the nominal value): the card would show a ridge that the mesh does not have. `eave_m <= height_m` always holds.
2. **Eave hint beats the roof:height tag** unless the tag height is at most the 3 m allowance.
3. **`floor_m` = floor level minus lowest outline sample** (`z_floor - z_low`). The contract says "above the lowest wall point"; the wall bottom lies 0.3 m lower than the sample, so the literal value is `floor_m + 0.3`. I chose the sample so that flat ground gives 0. Needs a contract word.
4. **No plinth band below 1.0 m, and none on context volumes** (`PLINTH_BAND_MIN_M`, `band` flag in `roofs.py`). Reason: file size (see Hard). The floor level (heights measured from the floor, deeper wall bottom) applies to all buildings. The spec asks for a band on every building; this is a deviation, recorded here.
5. **Floor levels come from the outline samples only**, not from the gable corner points that the old base included. Those points lie on the outline; the 0.3 m drop covers any difference.
6. **T7 warns, it does not stop the build.** The spec gives no stop rule. The Brașov test asserts it (99.7 %).
7. **EUBUCCO rows without height** are kept with `height: None`. A pair with such a row gives no match.
8. The Copernicus `licence_url` is the collection page `https://spacedata.copernicus.eu/collections/copernicus-digital-elevation-model`. I did not check this URL on the net (no browsing). Check it.
9. `match_eubucco.stats` is a function attribute for the F11 count. Simple, not pretty.

## Measured

Old = code of `250ea54` in a copy under `work/out07/base`; new = this branch. Both builds ran with the same pinned sources.

### Brașov (598 buildings: 300 detailed, 296 context, 2 landmarks; the burial rows leave the landmarks out)

| Measure | Old | New |
|---|---|---|
| `height_method` | default 10, eubucco_estimate 556, landmark_model 2, osm_height 2, osm_levels 28 | same |
| `roof_shape` | flat 296, gabled 2, hipped 1, landmark 2, pyramidal 1, skeleton 269, skeleton_cut 25, skeleton_single 1, skillion 1 | flat 296, gabled 2, hipped 1, landmark 2, pyramidal 1, skeleton 264, skeleton_cut 30, skillion 1, tower 1 |
| Fit class | full 111, lowered 161, cut 28 | full 110, lowered 156, cut 34 |
| Burial, detailed, first rule (highest ground minus `z_low`; n 300) | median 0.91, p95 2.56, max 5.91 m, over 3 m: 8 | same metric: identical. Floor rule: median 0.42, p95 1.30, max 4.23 m, over 3 m: **1** |
| Burial, context (n 296) | median 1.01, p95 4.66, max 10.95 m, over 3 m: 36 | floor rule: median 0.47, p95 2.81, max 8.95 m, over 3 m: **13** |
| Plinth over 1 m | not stored | 114 of 596, max 2.00 m |
| T7 | not measured | 99.7 % (fid 168, way/270789372, 4.23 m) |
| `scene.glb` | 2,645,260 bytes | **2,743,940 bytes** |
| `buildings.json` | 187,172 bytes | 202,548 bytes |
| Solver | 297 calls, 0 failures | 297 calls, 0 failures, 1.8 s |

The old combined number "44 over 3 m" is 8 detailed + 36 context. The review replay gave 10 + 36 (outline only); my old metric also reads interior grid points. The new metric (outline only, from the floor) gives 1 + 13, close to the review's 1 + 13 (14 total).

### Sibiu (1,077 buildings: 452 detailed, 625 context)

| Measure | Old | New |
|---|---|---|
| `height_method` | default 41, eubucco_estimate 406, osm_height 257, osm_levels 373 | same |
| `roof_shape` | dome 2, flat 660, gabled 138, gambrel 1, hipped 41, mansard 6, onion 1, pyramidal 7, saltbox 1, skeleton 118, skeleton_cut 32, skeleton_single 1, skillion 69 | same except skeleton 98, skeleton_cut 52 |
| Fit class | full 42, cut 109, lowered 131, tag 135 | full 36, cut 172, lowered 75, tag 134 |
| Burial, detailed (n 452), first rule | median 1.36, p95 4.18, max 6.67 m, over 3 m: 67 | floor rule: median 0.58, p95 2.28, max 4.67 m, over 3 m: **10** |
| Burial, context (n 625) | median 0.85, p95 3.62, max 6.97 m, over 3 m: 57 | floor rule: median 0.39, p95 1.99, max 4.96 m, over 3 m: **11** |
| Plinth over 1 m | not stored | 288 of 1,077, max 2.00 m |
| T7 | not measured | **97.8 % (fails the 98 % limit)**: fids 4, 11, 72, 548, 574, 582, 618, 940, 1041, 1077 |
| `scene.glb` | 3,121,664 bytes | **3,446,720 bytes** |
| `buildings.json` | 312,378 bytes | 334,755 bytes |
| Solver | 211 calls, 1 error, fallback 1: 1 | same |

### Bytes of each layer (formula: vertices x 32 or 28 + indices x 2)

| Layer | Sibiu old | Sibiu new | Brașov new |
|---|---|---|---|
| terrain | 417,340 | 417,340 | 417,340 |
| roads | 525,712 | 525,712 | 536,992 |
| water + green | 69,392 | 69,392 | 128,472 |
| walls | 619,352 | 883,304 | (14,098 vertices) |
| roofs | 446,248 | 507,352 | (12,246 vertices) |
| context | 880,808 | 880,808 | (11,115 vertices) |
| trees | 154,360 | 154,360 | 5,440 |

**Lossless cut for Sibiu:** I merged vertices that are identical in position, normal, colour and feature ID, per layer (script `work/out07/dups.py`). Saving: terrain 18,592 bytes (skirt), roofs 46,592 bytes, all other layers 0: **65,184 bytes in total**. There are no degenerate triangles and one unused vertex (roads). The file needs 446,720 bytes less to reach 3,000,000. No lossless cut reaches it, so I changed nothing. The old Sibiu file was already over 3 MB (3,121,664). The new bands and cut roofs add 325,056 bytes.

Tests, verbatim, last run: `103 passed in 41.72s`.

### Previews (all looked at; folder `/Volumes/geana/NAS-devbox/3d-cities/work/out07/previews/`)

- `brasov-fid84-after-b270-p75.png`: view from the east at way/270786609 (fid 84, floor_m 1.99) on the slope. Brown strip under the beige walls, darker than the wall, hard-edged at the floor line. It reads as a base under the house; no floating floor. The grey context blocks show their lower floor without a band, as decided.
- `brasov-fid84-after-b090-p75.png`: same house from the west (uphill). Walls meet the ground, no floating.
- `brasov-se-before-b000-p68.png` and `brasov-se-after-b000-p68.png`: south-east edge of the square. After: roofs lower, walls slightly deeper. The difference is small.
- `sibiu-lower-after-b090-p68.png` and `sibiu-lower-before-b090-p68.png`: Sibiu lower town west of the square (fid 958, 951 area). After: a dark band runs under the facades on the downhill side, 1 to 2 m high; it reads as a plinth. Roofs on floor-count houses sit higher on taller walls. The hatching on some walls is z-fighting from two neighbours' walls on one line, in both versions (the preview rasteriser, not the viewer).
- I did not look at the slope west of the Brașov square as a whole: my first wide crop was clipped by the window (see Hard), and the highest plinths in the detailed square lie south-east, not west. The west slope is mostly context (13 buildings still over 3 m).

## Assumed

- The Copernicus licence URL (Decided 8).
- That a 1.0 m band minimum is enough for the picture. I saw plinths of 1 to 2 m; I did not look at one of 0.5 to 1 m without a band.
- The previews come from a numpy rasteriser, not the viewer: colours and lighting differ. I did not open the viewer.
- `floor_m` meaning (Decided 3).

## Open

1. **Sibiu T7 fails (97.8 %).** With `PLINTH_MAX_M = 3.0` the replay gives 99.1 % (4 buildings over 3 m) in Sibiu and the same Brașov result (T7 99.7 %); context over 3 m: Brașov 11, Sibiu 7. Proposed change to `terrain.md` §10: cap 3.0 m, or accept 97.8 % for Sibiu. The spec says keep 2.0 m; I kept it.
2. **Sibiu `scene.glb` is 3.45 MB**, over the 3 MB target, and 0.32 MB larger than before. Options (not done, they need a decision): raise the band minimum, drop the band in Sibiu, quantised normals (lossy), or move the target.
3. **Spec deviation:** no plinth band under 1 m and none on context volumes (Decided 4). The spec text needs the rule, or the file size needs room.
4. `floor_m` definition (Decided 3) needs a word in `scene-contract.md`.
5. The viewer card should show `roof_pitch_deg` and `floor_m` (the viewer agent's job). The F1 fix changes `height_m` in the card for floor-count houses (Decided 1).
6. F15: 585 vs 588 EUBUCCO matches: cause not found.
7. Test `test_brasov_*` rewrites `sources/SOURCES.json` (same content) and `pipeline/sources.lock.json` on every run.
8. Releases are in `viewer/public/towns/brasov` and `sibiu` of this worktree (git ignores them). Copies are in `/Volumes/geana/NAS-devbox/3d-cities/work/out07/{before,after}/`.
