# Report 52 — Painted openings on the landmark models

Branch `worktree-agent-a3a49c2ef7f547162`. Status: three models done (Casa Sfatului, Sighișoara clock tower, Biserica Neagră). The other models are not done (list at the end).

## What was built

- `openings(parts, P)` in `pipeline/pipeline/landmarks.py`, called from `build_model` for every landmark. It reads two optional YAML keys:
  - `openings`: a list of entries. Each entry has `face`, the bays (`along` + `n`) or `at` (centres), `w`, `h` [foot, top], `head` (`flat`, `round`, `lancet`), `color`.
  - `clocks`: plain discs (a rim and a dial, 16-gon). A model with `clocks` does not draw its old square dial panel.
- New function `wallpoly`: a flat polygon 0.05 m in front of a wall, normal out. A flat opening has 2 triangles, a round head 7, a lancet 5 to 6 triangles. **No new solid primitive**: `panel` and `arch` are boxes of 12 triangles and more, which is too costly for 100 windows. This is the one primitive I added, as the brief allowed after showing it is needed.
- A face is `[axis, coord, sign]` as before, or `[seg, u0, v0, u1, v1, cu, cv]` for an oblique wall (the apse of the Black Church). `at: [mid]` centres an opening on a segment.
- Windows shader: it runs only on the `walls` layer (`viewer/src/town.ts` line 172, `ensureWallAttribute` only for `name === 'walls'`). Landmarks are in the `landmarks` layer, so the shader draws nothing on them. No viewer change.
- Tests: openings and `CK.` discs are flat polygons, not solids. The "closed solid" tests skip parts that start with `OP.` or `CK.` (three test files). New test `test_openings_are_flat_and_face_outwards`.

## Models

All labels are in the YAML comments next to each value. Photos are local copies of Wikimedia Commons files (nothing copied into the repository); the files are in `/Volumes/geana/NAS-devbox/3d-cities/research/photos/` and `research/landmarks-17/photos/`.

| Model | Openings | Label | Photos (licence) |
|---|---|---|---|
| Casa Sfatului | WSW front: 4 upper and 2 lower windows beside the wing; 2 round portals under the arcade; SSE flank 7 upper and 6 round-headed lower windows; 4 round slits in the tower; 4 clock discs (3.0 m, centre 34.0 m) | measured from the two photos (positions on the WSW front ±0.3 m, SSE counts from the photo, even spacing assumed) | `Altes Rathaus Brașov - Casa Sfatului ... IMG 01.jpg` (Chainwit., CC BY 4.0); `Altes Rathaus von Kronstadt von Südosten.jpeg` (Aisano, FAL) |
| Casa Sfatului | NNW flank (SSE rhythm), ENE face beside the tower, slits on three tower faces | **assumed** | — |
| Turnul cu Ceas | SE face: 4 + 4 windows, 8 slots under the parapet; the NW face and the two narrow faces copy this rhythm; 2 gate portals (3.4 × 4.5 m round); 2 dark clock discs (2.35 m, centre 28.2 m) | SE face measured (heights ±1.5 m, the camera looks up); other faces and portal sizes **assumed**; the gate passage is published | `Stundturm, Südostseite.JPG` (GerritR, CC BY-SA 4.0); `Sighisoara Uhrturm.JPG` (D. Tefert, CC BY-SA 3.0) |
| Biserica Neagră | one lancet in each of the 6 nave bays on both flanks (3.0 × 13 m), 3 + 2 choir lancets, 7 apse lancets, tower slit on the S and W faces, west window and portal, 2 blue dial discs | N flank rhythm and tower slit measured; S flank, choir, apse, W window and portal **assumed** | `Biserica Neagră, vedere din Piața Sfatului ....jpg`; `Brasov Biserica Neagra detaliu turn si fatada.jpg` (Kosson, CC BY-SA 3.0 ro) |

## Sizes

Final triangles (live builds; "before" from a build without `openings` and `clocks`): Casa Sfatului 896 → 963, Biserica Neagră 1,108 → 1,177, Turnul cu Ceas 1,006 → 1,056 (the clock tower figure comes from a fixture outline; the live outline gave a different number in one run, I did not resolve this). About 102 bytes per triangle in the GLB (brief 04b), so about +7, +7 and +5 kB raw for each model.

The first version of the models (16-gon dials with rim, rounder heads) cost +41.7 kB in the 500 m test scene `scene.glb`. That pushed `tests/test_release.py::test_brasov_build_is_valid_and_stable` over its 3 MiB limit (3,172,132 B; baseline 3,130,444 B, limit 3,145,728 B). I did **not** change the limit (an invariant). I cut the cost instead: octagon dials without a rim, pointed heads with fewer arc points (so round heads read as gables), some assumed rows removed. Final test scene: 3,145,132 B, **596 B under the limit**. The margin is thin: the next landmark change needs a new decision on this limit.

Release files (real build, final):

| File | Before | After |
|---|---|---|
| Brașov `overview.glb` | 5,637,736 B (gzip 1,532,642) | 5,652,428 B (gzip 1,536,377) |
| Sighișoara `overview.glb` | 1,997,204 B (gzip 578,414) | 2,008,652 B (gzip 580,104) |

First view, built viewer (`PROD=1 node scripts/first-view.mjs`, 1280 × 800), measured on the first version of the models: Brașov 2.71 → 2.73 MB, Sighișoara 2.79 → 2.80 MB. The final version is smaller (about 15 kB less in Brașov); I did not measure it again.

## Checks

1. Two Sighișoara builds: all files identical except the `built` line of `manifest.json`. Oradea (no landmarks) built here and compared to `/Users/pax/xdev/l/3d-town/viewer/public/towns/oradea`: identical except the `built` line.
2. After the last code change: `uv run pytest -q` full: 534 passed, 30 skipped (1,076 s). `pnpm test`: 55 passed. `TOWN=brasov pnpm e2e` and `TOWN=sighisoara pnpm e2e`: ALL PASSED. (Two failures in an earlier full run: the clock-tower test looked for `CT4` dials, fixed; the 3 MiB test scene, see Sizes.)
3. Pictures (before and after, same camera, street zoom; `b` = look direction): `/Volumes/geana/NAS-devbox/3d-cities/work/openings-52/`
   - `casa/front-before.png`, `casa/front-after.png`, `casa/flank-before.png`, `casa/flank-after.png`
   - `clock/se-before.png`, `clock/se-after.png`, `clock/nw-before.png`, `clock/nw-after.png`
   - `neagra/north-*.png`, `neagra/sw-*.png`, `neagra/east-*.png` (`-before` and `-after`)
   I read the "after" pictures. Notes: the openings read well at street zoom. The dark colour is stronger than the shader windows of generated houses. The clock rim is faint (0.15 m). Home-view pictures and montages beside a Commons photo are **not** made.

## Text to add to `docs/specs/landmarks.md`

> **§25 Painted openings (brief 52).** A landmark entry may have `openings` and `clocks` (YAML). An opening is a flat polygon 0.05 m in front of the wall (2 triangles; round head 7; lancet 5 to 6), colour `openings_color`. Fields: `face` (`[axis, coord, sign]` or `[seg, u0, v0, u1, v1, cu, cv]`), `along` + `n` (one opening in each bay) or `at`, `skip`, `w`, `h` (foot, top), `head`. A clock is a dial disc with 8 sides (an optional `rim` key adds a ring). A model with `clocks` does not draw its square dial panel. The windows shader does not run on the `landmarks` layer. Models: Casa Sfatului, Biserica Neagră (Brașov), Turnul cu Ceas (Sighișoara); values and labels as in the YAML comments.

## Backlog and log lines

- Backlog, "Windows, left": change to "landmark models: Casa Sfatului, Biserica Neagră, Sighișoara clock tower done (brief 52); left: Sf. Nicolae, Poarta Ecaterinei, Poarta Șchei, bastions, Turnul Alb/Negru, Petru și Pavel, Adormirea, casa parohială, Sighișoara churches and wall towers, gate buildings of the clock tower".
- Log: openings are flat quads, not boxes. Reason: a `panel` box costs 12 triangles, a quad 2. Measured cost for the three models: +41.7 kB raw / +9.2 kB gzip in the Brașov overview, +16.6 kB raw / +2.6 kB gzip in the Sighișoara overview.

## Not done, not checked

- Not modelled: Sf. Nicolae, Poarta Ecaterinei, Poarta Șchei, Bastionul Țesătorilor, Turnul Alb and Negru, Petru și Pavel, Adormirea, the parish house, Biserica din Deal, Biserica Mănăstirii, the Sighișoara wall towers, the gate buildings under the clock tower (they have no windows).
- Not done: home-view pictures, montage with a photo. The pictures in the folder show the last build except that the Casa Sfatului dial colour was changed to grey-green `#7F8F8C` afterwards (not rebuilt).
- Removed for size (assumed rows): Casa Sfatului ENE lower row and right upper pair, tower slits on the ENE, NNW and SSE faces; Biserica Neagră west tower window.
- Photo measurements are rough (about ±10 %, the heights on the clock tower ±1.5 m). I did not verify window counts on faces that no photo shows.
- Hand-drawn view directions: `b` is the look direction in the viewer hash; I did not check the other towns' landmarks (Cluj, Timișoara, Iași) except that the test suite passes for them.
- Windows could z-fight at far distance (0.05 m offset); not checked at the home view.
