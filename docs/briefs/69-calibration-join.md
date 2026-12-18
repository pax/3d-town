# Brief 69 — The calibration fit reads the current predictions

**For:** Sonnet. **Folders:** `scripts/fit_calibration.py`, `scripts/he21_sheet.py`, `docs/calibration/`, one report.

Read first: `docs/reviews/2026-12-18-project-audit.md` finding 2; `docs/calibration/README.md`; the two scripts; the backlog line "fill `docs/calibration/brasov-floor-counts.csv`".

## The defect

The sheet `docs/calibration/brasov-floor-counts.csv` holds the owner's field observations (empty now) and our predictions (`our_*` columns) in one file. The predictions are from an older release: 16 eaves are now higher, ten by at least 0.5 m, at most 1.9 m. `fit_calibration.py` reads the old `our_eave`. A walk filled into this sheet would calibrate an old model.

## Work

1. **Split observations from predictions.** The sheet keeps the 40 rows, the identity columns and the observation columns (the owner fills these). Predictions are not read from the sheet any more.
2. **Join at fit time.** `fit_calibration.py` takes the sheet and a `buildings.json` (default: the Brașov release). It joins by OSM reference. A reference that is missing or matches more than one record is an error that names the reference. It writes the sha256 of `buildings.json` and the date into its result.
3. **Keep old predictions.** Write a snapshot of the current predictions per release to `docs/calibration/predictions/<sha12>.csv` (OSM ref, height, eave, roof type, pitch, height method). The fit can take `--predictions <file>` to compare an older model on the same observations.
4. **Keep the walk blind.** The printable walk sheet that the owner takes outside shows no predicted values. Check `docs/calibration/README.md` and the `he21_sheet.py` output for this; fix the README steps to match the new commands.
5. **Test** with a synthetic filled copy of the sheet (in the work folder, not in git): the fit runs on the current release and on the old snapshot, and gives different eave errors where the eaves changed.

## Output

Report `docs/briefs/reports/69-calibration-join.md`: the new commands, the test result, the 16 changed eaves (old, new), and what you did not check. Commit on branch `brief-69`.

## Rules

Keep the 40 chosen buildings and every value that the owner may already have typed. Do not edit `pipeline/`, `docs/specs/`, `docs/backlog.md` or `docs/activity-log.md`. No new dependency. No push, no upload.
