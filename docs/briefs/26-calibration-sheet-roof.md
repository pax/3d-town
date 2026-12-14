# Brief 26 — Calibration sheet: record the roof, compare with the eave

**For:** Sonnet. **Folder:** `docs/calibration/`, `scripts/fit_calibration.py`, `scripts/he21_sheet.py`. **No pipeline, viewer, spec or town change. Do not push.**

## Why

Review three (finding H1, `docs/reviews/2026-12-15-opus-review-three.md`) filled the sheet with exactly the floors that our own scene implies, and `fit_calibration.py` answered "ours 3.85 m too high" and proposed a slope of 0.53. Cause: the EUBUCCO height is the ridge; the script adds only 1.5 m of roof (3 m with an attic) to the counted floors; the sheet does not record the roof. Our scene gives these 40 buildings a median roof rise of 5.6 m. The owner must not walk two hours with this sheet.

## Tasks

1. Reproduce H1 first: fill a copy of the sheet from the release (`viewer/public/towns/brasov/buildings.json`: `eave_m`, `height_m`) and run the script. Record the output.
2. Sheet: add the columns `our_eave_m` and `our_roof_rise_m` (from the release), and the empty columns `roof_type` (one of `flat`, `low`, `steep`), `roof_floors` (number of floors inside the roof: 0, 1 or 2) and `photo` (a file name; the owner takes one facade photo for each building). Keep the 40 buildings and their order; check that all 40 still match the current release by OSM id, and refresh `fid`, `our_height_m` if they moved. Keep `attic_yes_no` out if `roof_floors` replaces it; say what you chose.
3. Viewer links: the sheet uses `http://localhost:5173/`. Add a second column `geo_link` with a `geo:<lat>,<lon>` URI, and keep the OSM link; the README says which to use on the street.
4. Script: compare the counted full floors with our **eave** (`floors_full × storey + tall ground floor allowance` against `our_eave_m`), and separately the roof (`roof_type` and `roof_floors` against `our_roof_rise_m`). Report: median eave error with a bootstrap interval, the error by height class and by footprint class, the share of roofs where our type (pitched or flat) is wrong, and the total height error that follows. Storey height: report for 2.8, 3.0 and 3.3 m, and say that the result depends on it. A rule is suggested only with at least 20 rows, and only for the eave.
5. Self-tests in the script: (a) a sheet filled from our own scene gives an error near zero and no rule; (b) a sheet with a known planted offset recovers it; (c) a half-filled sheet gives "no fit"; (d) the old failure of H1 does not come back.
6. README (Simplified Technical English, one instruction per sentence): the new columns with a small picture-free definition of `flat`, `low` (under about 30°) and `steep`; how to count floors in the roof; what 40 rows can show (a median offset to about ± 1 m and a gross slope) and cannot show (a rule for one district; buildings over 18 m, of which the sheet has none).

## Constraints

- Use the environment's Python directly: `/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline/bin/python`, with `PYTHONPATH=<your worktree>/pipeline` if you import the pipeline. Do not run `uv`.
- Read the release from `/Users/pax/xdev/l/3d-town/viewer/public/towns/brasov/` (read only). Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/calib-26/`.

## Report

Commit on your branch. End with `docs/briefs/reports/26-calibration-sheet-roof.md`: **Done / Hard / Decided / Measured / Assumed / Open**, the H1 output before and after. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
