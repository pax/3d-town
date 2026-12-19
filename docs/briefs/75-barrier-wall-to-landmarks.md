# Brief 75 — Landmarks read `barrier=wall` lines from OSM

**For:** Sonnet. **Folders:** `pipeline/pipeline/features.py`, `pipeline/pipeline/fortified.py`, `pipeline/pipeline/landmarks.py` (only to pass the lines through), `pipeline/tests/`, `towns/viscri/overrides/landmarks.yaml`, `docs/specs/landmarks-viscri.md` (only its "As built" section), one report.

Read first: `docs/briefs/reports/73-viscri-fortified-church.md` (the low-wall deviation); `docs/specs/landmarks-viscri.md` §2 (`low_wall`) and §9; `features.split_features`; how `apply_landmarks` gets its inputs in `build.py`.

## Work

1. `features.split_features` keeps the OSM ways tagged `barrier=wall` (open lines and closed rings) as a list of lines with their OSM id, in local metres, as it does for other line features. They reach `apply_landmarks` and the `fortified_church` model. Nothing else uses them; no other layer changes.
2. The `low_wall` part takes its lines from these OSM lines (those within `low_wall.max_m` of the ring outline), not from the copy in the YAML. Remove the copy and its length guard from `towns/viscri/overrides/landmarks.yaml`. Keep `max_m` 40 m (report 73).
3. Rebuild Viscri into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-75/viscri/` and compare with the release in `/Users/pax/xdev/l/3d-town/viewer/public/towns/viscri/` (read only): the `.glb` files are identical, or differ only where the low wall is, by rounding; say which. Rebuild Sibiu and Brașov and compare bytes (ignore `built`): identical. Two builds of Viscri identical.
4. Write the change in the "As built" section of the spec (one or two lines).

## Output

Report `docs/briefs/reports/75-barrier-wall-to-landmarks.md`: the change, the tests, the byte compares, and what you did not check. Commit on branch `brief-75`.

## Rules

First run `git checkout -B brief-75 main` in your worktree. Do not edit `docs/backlog.md`, `docs/activity-log.md`, other spec sections, any `town.yaml`, or files outside the folders above. No network request. No new dependency. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`; in pytest add `-k "not solver_crash"`. A Brașov build needs the pinned layer copies on the data disk (`sources/layers/`). Revert any change to `pipeline/sources.lock.json` that a build makes. Stop only processes you started, by process id. No push, no upload.
