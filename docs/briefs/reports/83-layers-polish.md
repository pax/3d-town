# Report on brief 83: layer labels, safer join, pins on the roof, layers in all towns (contract v2.25)

Branch `brief-83` (from local `main`). Nothing merged, pushed or uploaded. Builds and screenshots are in `/Volumes/geana/NAS-devbox/3d-cities/work/layers-83/` (`mine/`, `mine2/`, `base/`, `shots/`, logs).

## What was done

- `pipeline/pipeline/layers.py`: `kind_label` is copied; join rule 3 skips a building with another LMI code (`_other_code`); a joined pin has `xz` = representative point of the building (same as `centroid`), `y` = terrain there + `height_m`, and `src_xz` = the source point; `licence_url` on layer sources (`licence_url()`; first known licence in the text; none for `none stated`).
- Test: the `layers:` strip in `brasov_500` (`test_release.py`) is removed. The test needed one change: it required `licence_url` in every source, but the cismele layer is `none stated`, so it has none by v2.25. The check now skips `none stated`.
- Viewer: `kind_label` shown as "<layer> · <label>"; without a label, the layer title only (`kindText`). The English `kind` is never shown. `src_xz` is in the type only and is not used in the drawing. The pin card does not say "poziția sursei" (choice: the card already says "poziție exactă/aproximativă"; the source point of a joined pin is the building, so a second position would confuse).
- `layers:` (same four layers) in the 13 other Romanian towns. `towns/luxembourg` is not a Romanian town and has no GISint data: not changed (assumption).
- Pinned (all 14 towns): `lmi.ro.20261219d` (coordinator's later instruction; I first pinned `20261219b` and rebuilt everything after the switch), `osm-water.ro.20261219`, `cismele-mymaps.ro.20261219b`, `overture-places.<town>.20261219`. For Brașov the `lmi` choice is the `ro` file (the order of v2.23 puts `ro` before a sample box).

## Numbers (built with `lmi.ro.20261219d`)

| Town | Layer | In box | osm | lmi | inside | free | kind_label |
|---|---|---|---|---|---|---|---|
| Brașov | lmi | 294 | 15 | 0 | 0 | 279 | 294 |
| Brașov | osm-water | 14 | 0 | 0 | 0 | 14 | 14 |
| Brașov | cismele-mymaps | 5 | 0 | 0 | 0 | 5 | 5 |
| Brașov | overture-places | 1,610 | 0 | 0 | 0 | 1,610 | 1,536 (95 %) |
| Sibiu | lmi | 160 | 4 | 0 | 1 | 155 | 160 |
| Sibiu | osm-water | 7 | 0 | 0 | 0 | 7 | 7 |
| Sibiu | cismele-mymaps | 1 | 0 | 0 | 0 | 1 | 1 |
| Sibiu | overture-places | 695 | 0 | 0 | 0 | 695 | 669 |
| Viscri | lmi | 6 | 0 | 0 | 0 | 6 | 6 |
| Viscri | osm-water | 0 | | | | | |
| Viscri | cismele-mymaps | 0 | | | | | |
| Viscri | overture-places | 26 | 0 | 0 | 0 | 26 | 25 |

Sibiu: the one `inside` join is `SB-II-m-A-12094` (Brukenthal Palace, `node/2634652230`, exact): the building has no LMI code, so the guard lets it join.

Overture coverage of the town box (the file box is smaller than the town box): Brașov 98.5 %, Alba Iulia 96.5, Cluj 96.6, Constanța 91.8, Fagaraș 99.8, Hunedoara 95.0, Iași 93.9, Oradea 92.9, Ploiești 97.5, Râșnov 98.8, Sibiu 97.9, Sighișoara 99.4, Timișoara 91.4, Viscri 99.7. The pin and the build log name the gap. Other layers: 100 %.

## Brașov against report 81

Report 81: lmi 13 `osm` + 2 `inside` of 294. Now: 15 `osm` + 0 `inside`.
- `BV-II-m-A-1142`: GISint now gives `osm: way/866090450` (was `node/2634652381`). It joins by rule 1, to fid 5630. **In our OSM extract, `way/866090450` is "Biserica Neagră" (the Black Church, 65 m). The feature is "Casa Parohială Evanghelică". The join is by the reference of GISint, so the monument card is on the Black Church. Same building as before, now by rule 1. For GISint to check: the way id may be the church outline.**
- `BV-II-m-A-11574`: `osm: way/270786589` joins by rule 1 to fid 164 (no name, 16.6 m, address Piața Sfatului 15). Before: `inside`. Correct building.
- The rule-3 guard does not fire in Brașov (no `inside` join is left). Unit test `test_inside_skips_a_building_with_another_lmi_code` covers it.
- `url` on moved features: with `lmi.ro.20261219b` one feature (1142) had a `url` to the OSM node while `osm` was a way. With `20261219d` the count is **0** in the three towns (Brașov, Sibiu, Viscri).

## `layers.json` sizes (raw / gzip level 6)

Brașov 717,793 / 162,610 (report 81: 664,385 / 157,276; the labels add 8 %). Sibiu 321,392 / 71,051. Viscri 13,448 / 3,937.

## Checks

- Two Brașov builds: every file identical; `manifest.json` differs only in `built`.
- Brașov, Sibiu, Viscri against builds from `main` (worktree at the tip of `main`): every `.glb`, `buildings.json`, `info.json` identical. Differences: `layers.json` (Brașov, content; Sibiu, Viscri new) and `manifest.json` (`built`, the `files.layers` entry and the layer sources for Sibiu and Viscri).
- `uv run pytest -q` (alone, full): 560 passed, 31 skipped, 1 failed (`test_brasov_build_is_valid_and_stable`, `licence_url` of the cismele source; see above). After the test fix that test alone passes (39 s). I did not repeat the 21 min full run.
- `pnpm build`: passes. `pnpm test`: 75 passed.
- `TOWN=brasov pnpm e2e`: ALL PASSED (161 checks; two new: pin card label, joined pin = centroid). `TOWN=fixture pnpm e2e`: ALL PASSED (94). The fixture run was before the last change to one e2e check (the label check is in the layers section, which the fixture skips).

## Screenshots (all read), `/Volumes/geana/NAS-devbox/3d-cities/work/layers-83/shots/`

- `joined-card-closius.png`: building card of fid 164 with "Casele Closius - Hiemesch - Giesel / Monumente istorice (LMI) · Monument".
- `overture-free-pin-card.png`: free Overture pin card "Puncte de interes (Overture Maps) · Pod". Its field "Categorie: bridge" is English: it is a field value from GISint, not `kind`.
- `joined-pin-roof-p80-closius.png`, `joined-pin-roof-p80-neagra.png`: the solid red pin sits on the roof of the building (viewed from above, `p=80`).
- `joined-pin-roof-low-tilt-closius.png`, `joined-pin-roof-low-tilt-neagra.png`: `p=12`, which the viewer clamps to 20. The joined pin is hard to tell from the many other pins there.

## Why the main checkout's `sources.lock.json` changed (coordinator message)

I could not reproduce a write to the main checkout. `fetch.LOCK` is `Path(__file__).parents[1] / "sources.lock.json"`, so it follows the code that runs: with `PYTHONPATH` set to the worktree's `pipeline/`, it is the worktree file (checked). Without `PYTHONPATH` the venv has no `pipeline` package (import fails), so the venv does not point at the main checkout. My pin entries are in the worktree file and committed. Most likely cause (assumed, not proven): one of my early `export PYTHONPATH=$PWD/pipeline` lines ran while the shell was in a different folder, or another session ran a pin there. I did not touch the main checkout.

## Assumed, not checked

- `y` of a joined pin = terrain at the representative point + `height_m`. Not compared with the real roof height at that point (the screenshots show the pin on the roof).
- `licence_url` for `CC BY-SA 4.0` and `Apache-2.0` is by the same text match; no layer has them today.
- Not checked: the 11 other towns were pinned but not built; phone layout; real GPU; browsers other than Chromium.
- Overture "Categorie" values are English (GISint data).

## Proposed backlog and activity lines

- Backlog: `[x] Brief 83: layer labels, safer join, pins on the roof, layers in all towns (v2.25)`; `[ ] Build the other 11 towns with layers (pinned, not built)`; `[ ] GISint: BV-II-m-A-1142 names way/866090450, which is the Black Church in our OSM`; `[ ] Overture field values in English (Categorie)`.
- Activity: 2026-12-19, brief 83. Done: v2.25 (kind_label, LMI-safe join, pin on the roof, licence_url); layers in 14 towns; Brașov lmi 15 osm + 0 inside; layers.json Brașov 718 KB / 163 KB gzip. Hard: 1142 now joins by `osm` to a way that is the Black Church. Decided: no "poziția sursei" line in the card.
