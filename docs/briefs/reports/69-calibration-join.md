# Report 69 — The calibration fit reads the current predictions

Branch `brief-69`.

## Change

- The sheet `docs/calibration/brasov-floor-counts.csv` has 16 columns now: identity and the owner's observations. It has no `our_*` column and no `height_method`. All 40 rows and their order are kept. No observation was typed yet, so no owner value was lost (checked by assertion before the rewrite).
- `scripts/fit_calibration.py` joins predictions at fit time by OSM reference. A missing reference, or one with more than one record, stops the script and names the reference. The result carries `predictions.{file, sha256, date}`.
- `scripts/he21_sheet.py --snapshot <buildings.json>` writes `docs/calibration/predictions/<sha12>.csv` (OSM ref, height, eave, roof type, pitch, height method) for the 40 rows. `--refresh` is gone.
- Snapshots in git: `647de592c193.csv` (release built 2026-12-18) and `legacy-2026-12-15.csv` (the old `our_*` values, taken from the old sheet; the old release file is gone, so no hash).
- README steps fixed (blind walk, new commands).

## Commands

```sh
PY=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline/bin/python
$PY -I scripts/he21_sheet.py --snapshot <release>/buildings.json
$PY -I scripts/fit_calibration.py <sheet> [--buildings <buildings.json> | --predictions <snapshot.csv>] [--json out.json]
$PY -I scripts/fit_calibration.py --selftest
```

Default `--buildings` is `viewer/public/towns/brasov/buildings.json` in the repo (absent in a worktree: pass it).

## Test

- `--selftest` passes. It uses the legacy snapshot as a fixed model. New checks: (e) a missing and a duplicated reference give an error that names the reference; (f) two models on the same observations give different eave errors.
- Synthetic filled sheet (`/Volumes/geana/NAS-devbox/3d-cities/work/brief-69/filled.csv`, not in git; floors = round(old eave / 3)). Median eave error (ours minus observed), storey 3.0 m, 40 rows:
  - current release (sha256 647de592...): +0.65 m, CI95 [0.07, 0.93]; by our height 12-15 m: +1.40 m
  - legacy snapshot: +0.36 m, CI95 [-0.34, 0.86]; 12-15 m: +0.90 m
  - Different, as required. Neither run advises a rule.

## The 16 changed eaves (old to new, metres)

way/270789206 7.17 to 7.4; way/271979147 7.28 to 8.1; way/272885513 7.0 to 8.0; way/272860049 6.9 to 7.8; way/272886876 7.1 to 8.2; way/272866301 6.45 to 6.9; way/222701539 7.5 to 9.0; way/272865376 7.6 to 9.2; way/272865566 6.5 to 7.0; way/271102975 6.3 to 6.6; way/271094559 6.2 to 6.4; way/271391385 7.34 to 7.5; way/660949812 6.1 to 6.2; way/271445961 8.5 to 9.8; way/271100681 7.9 to 9.8; way/271445947 10.51 to 11.7.

All 40 refs match exactly one record in the current release.

## Not checked

- `docs/reviews/2026-12-18-project-audit.md` finding 2 is not in my worktree; I worked from the brief text. The brief file itself was read from the main checkout and is not committed here.
- `viewer_link` still opens the viewer, which shows our height. The README warns; the sheet cannot hide it.
- The synthetic sheet tests the code path, not the model. Floors there come from the old eave, so its errors say nothing about real accuracy.
- Not run: `he21_sheet.py` selection (needs the evidence-21 work files), only `--snapshot`.
- The old `--refresh` users: none found in the repo outside docs of earlier briefs (historic text left unchanged).
