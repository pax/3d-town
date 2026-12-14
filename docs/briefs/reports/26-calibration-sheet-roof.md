# Report 26 — Calibration sheet: record the roof, compare with the eave

Branch `worktree-agent-a34819e9497185b8a`. Files changed: `docs/calibration/` (README, CSV), `scripts/fit_calibration.py`, `scripts/he21_sheet.py`, this report. The worktree was behind `main`, so I fast-forwarded it to `main` first (the brief and the review were only there).

## Done

- Reproduced H1 on the old sheet and script (filled with `floors = max(1, round(eave_m / 3))`, no attic, no tall ground floor). Output kept in `/Volumes/geana/NAS-devbox/3d-cities/work/calib-26/` (`h1_before.txt`, `h1_after.txt`, `selftest.txt`).
- All 40 OSM ids resolve in the current release `viewer/public/towns/brasov/buildings.json`. `fid` and `our_height_m` did not move for any row (0 of 40).
- Sheet: new columns, `geo_link`, `he21_sheet.py --refresh` (see below).
- `fit_calibration.py` rewritten: eave and roof compared separately, storey sensitivity, bootstrap intervals, four self-tests.
- README rewritten (Simplified Technical English).

## H1 output, before and after (same kind of self-filled sheet)

| | before (old script) | after (new script) |
|---|---|---|
| Median error | ours minus observed +3.85 m (all of "total height") | our eave minus observed +0.36 m, 95% interval [-0.34, +0.86] |
| Rule | linear, slope 0.531 (interval 0.0 to 0.7), leave-one-out 0.88 m against 3.85 m | none. Failed checks: gain 0.07 m (< 0.5), interval includes 0, sign differs between storey 2.8 (+0.78) and 3.3 (-0.35) |
| Roof | not recorded | 0 of 40 wrong flat/pitched; indicative total error +0.36 m |

The +0.36 m is the rounding of whole floors (floors from `round(eave / 3)`), not a model error.

## Final column list

`fid, osm_id, district, street_address, lon, lat, footprint_m2, geo_link, osm_link, viewer_link` (identity)
then the owner columns `floors_full, ground_floor_tall_yes_no, roof_type, roof_floors, photo, note`
then `our_height_m, our_eave_m, our_roof_rise_m, our_roof_type, our_roof_pitch_deg, height_method`.

## What the script reports

- Eave: median of (our_eave_m minus observed eave) with a bootstrap 95% interval (2000 resamples); by our height class, by footprint class, by district; the median and interval at storey 2.8, 3.0 and 3.3 m; rank correlation; offset and linear (Theil-Sen) candidates with leave-one-out error.
- Roof: share wrong as flat-or-pitched, share wrong as class, confusion counts, our median rise by the owner's roof type and by `roof_floors`, and an indicative total height error.
- Assumptions text, what 40 rows show and do not show, and warnings (bad `roof_type`, blank tall-ground answer, no photo name).
- A rule is suggested only for the eave, only when all four hold: n >= 20 rows with floors; the best candidate beats "no change" by >= 0.5 m of leave-one-out median error; the 95% interval (offset) or slope interval excludes "no change"; the median error has the same sign at storey 2.8 and 3.3 m. Otherwise it prints "No rule advised" and names the failed checks. Fewer than 8 rows gives "No fit".

## Self-test output (verbatim, `--selftest`)

```
(a) own scene: {"eave": {"n": 40, "median": 0.36, "median_abs": 0.9, "p90_abs": 1.4, "median_ci95": [-0.34, 0.86]}, "storey_sens": {"2.8": {"median": 0.78, "median_ci95": [0.1, 1.07]}, "3.0": {"median": 0.36, "median_ci95": [-0.34, 0.86]}, "3.3": {"median": -0.35, "median_ci95": [-0.97, 0.38]}}, "roof_wrong_flat_or_pitched": 0.0, "total": 0.36, "advice": "No rule advised. Failed checks: gain_ge_0.5, interval_excludes_no_change, same_sign_at_storey_2.8_and_3.3."}
(b) planted +2.0 m: {"eave": {"n": 40, "median": 1.59, "median_abs": 1.59, "p90_abs": 3.31, "median_ci95": [1.16, 2.2]}, "offset": {"add_m": -1.59, "add_m_ci95": [-2.2, -1.16]}, "rule_checks": {"rows_ge_20": true, "gain_m": 1.59, "gain_ge_0.5": true, "interval_excludes_no_change": true, "same_sign_at_storey_2.8_and_3.3": true}, "advice": "Candidate rule for the EAVE: linear. Leave-one-out median error 0.0 m against 1.59 m now. It holds for a storey of 3.0 m. Check the by_* tables before use. One town, 40 buildings, none above 18 m."}
(c) 5 rows: Fewer than 8 rows with floors (5). No fit.
(c) 15 rows: No rule advised. Failed checks: rows_ge_20.
(d) roof +3 m: {"eave_median": 0.36, "advice": "No rule advised. Failed checks: gain_ge_0.5, interval_excludes_no_change, same_sign_at_storey_2.8_and_3.3."}
selftest ok
```

(b) recovers +1.59 m for a planted +2.0 m. The shortfall comes from `max(1, ...)`: the smallest buildings (eave about 3.7 m) cannot lose a floor. The test accepts 1.5 to 2.5 m. (b) picked "linear" with leave-one-out 0.0 m: the planted floors are discrete, so many rows tie. Do not read that 0.0 as a real accuracy.

## README changes

- Two-part framing (wall and roof). New columns defined: `roof_type` (`flat`, `low` under about 30 degrees, `steep`), `roof_floors` (0, 1 or 2, one per row of dormers or roof windows), `photo`.
- `attic_yes_no` removed; `roof_floors` replaces it. The old rule "count an attic floor in `floors_full` when it has full-size windows" is gone: a floor in the roof now goes in `roof_floors`, and `floors_full` ends at the eave. A set-back top floor with a normal wall counts in `floors_full`.
- Street use: `geo_link` first, `osm_link` second, `viewer_link` only after filling (it shows our height).
- "Before you walk": hide the `our_` columns and `height_method` (anchoring, review three small point).
- How the result is used, with the four rule conditions and the storey dependence. "What 40 rows can show / cannot show" lists.
- Refresh instruction for after a rebuild.

## Decided

- `roof_floors` replaces `attic_yes_no`: one question less, and the attic is a roof question.
- Owner columns come first, `our_*` last, so the printout hides them. The brief said to keep the order of buildings, not of columns.
- Added `our_roof_type` and `our_roof_pitch_deg` (from `roof_shape` and `roof_pitch_deg`). Reason: the release has all 40 roofs as `skeleton`/`skeleton_cut` with pitch 35 to 50 degrees, so our class is `steep` for all 40. The roof test then asks only "is the real roof flat or low?". This is a finding: our scene has no flat or low roof among the 40.
- Total height error: roof error is 0 where the owner's class equals ours; assumed rise (flat 0.5, low 2.0, steep 4.5 m, +1.5 m per roof floor on steep) only where classes differ. Without this rule a perfect sheet would show a 1.1 m total error from the assumed rises alone.
- Extra rule condition: same sign of the median error at storey 2.8 and 3.3 m. It makes the "depends on the storey height" statement binding, not only text. Cost: a real offset smaller than about 0.3 m x floors cannot give a rule. That is acceptable.
- `he21_sheet.py` got `--refresh <buildings.json>` in place of re-running the selection: the selection reads an older release copy (`work/evidence-21/rel`), and a re-run could pick other buildings. `--refresh` keeps the 40 and the owner columns. I used it to rebuild the CSV; I did not re-run the full selection.
- Self-tests use the committed CSV only (it carries `our_eave_m` and `our_roof_rise_m`), so they need no release.

## Measured

- 40 of 40 OSM ids resolve; 0 fid or height changes.
- Release roof rise: median 5.64 m on `roof_floors=0` self-fill; all 40 `steep`.
- Old script on the self-filled sheet: +3.85 m, slope 0.531 (reproduces review three).
- New script on the self-filled sheet and self-tests: values above.

## Assumed

- Storey 3.0 m (also 2.8 and 3.3), tall ground floor +1.5 m, assumed roof rises above. All are guesses, none measured.
- `our_eave_m` is measured from the release floor level (`floor_m`, the plinth), not from the pavement. The owner counts from the pavement. Plinths in the sheet are 0.05 to 2.2 m (`floor_m`); I did not model this.
- The owner can tell `low` from `steep` at 30 degrees from the pavement. The README tells them to write `steep` and "unsure" when in doubt. I did not test this on a person.
- `roof_floors` as rows of dormers/roof windows is my rule. It is not checked against the scene.

## Open

- The script cannot test our roof rise in metres; the sheet records classes. If `roof_floors` >= 1 shows a median `our_roof_rise_m` no higher than for 0, our roofs ignore attics. The script prints this table, but it is for a person to read.
- Anchoring is reduced (hidden columns) but not removed: the owner can still open `viewer_link`.
- I did not run the walk, test the `geo:` links on a phone, or run `uv` or the pipeline.
