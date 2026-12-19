# Brief 79 — Corvin Castle: the gate tower and the Nebojsza tower as landmark towers

**For:** Sonnet. **Folders:** `pipeline/pipeline/fortified.py`, `pipeline/pipeline/landmarks.py` (the model hook only), `pipeline/tests/`, `towns/hunedoara/overrides/` (`landmarks.yaml` new, `heights.json`), `docs/specs/landmarks-hunedoara.md` (§8 "As built" only), one report.

Read first: `docs/specs/landmarks-hunedoara.md` (the spec of this brief); `docs/specs/landmarks-viscri.md` §2 and §9 (the family that this reuses); `pipeline/pipeline/fortified.py` (`tower`, `pyramid`, `finial`, `build_fortified`); the `fortified_church` hook in `pipeline/pipeline/landmarks.py`; `towns/viscri/overrides/landmarks.yaml` (format); `docs/research/corvin-castle-heights.md`.

## Work

1. **Model `castle_towers`** as the spec §2 says: one landmark record for each tower, each built with `tower()`; add `roof_base: hull` to `tower()` (default: the old behaviour, so that Viscri stays byte-identical).
2. **Colours.** Measure the wall and timber medians in photo A (`/Volumes/geana/NAS-devbox/3d-cities/research/corvin-76/panorama3.jpg`; sunlit boxes; write the boxes). Check photo C for a gallery band on the Nebojsza tower; follow the spec rule if it has none.
3. **YAML** `towns/hunedoara/overrides/landmarks.yaml` with the values of spec §3, the guard areas (live), and the suppression. Remove the `heights.json` entries of the two outlines.
4. **Tests:** the guard; `roof_base: hull` on a notched outline gives one apex and a closed mesh; Viscri builds byte-identical (run its build twice against the release in the main checkout, read only).
5. **Rebuild Hunedoara** into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-79/hunedoara/`. Compare `buildings.json` with the release in the main checkout: only the two tower records may change (kind `landmark`, the method of a landmark). Two builds identical. Screenshots: the castle view (`b30 p50 z3.0 c=-606,245`), the opposite bearing, and the close view from the north beside photo A. Look at each; say whether the spec §4 test passes.
6. Write spec §8 "As built" (values that differ from §3, with the reason).

## Output

Report `docs/briefs/reports/79-corvin-towers.md`. Commit on branch `brief-79`. Do not copy the release into the main checkout.

## Rules

First run `git checkout -B brief-79 main` in your worktree. Do not edit other specs, `town.yaml` files, `docs/backlog.md`, `docs/activity-log.md`, the viewer, or files outside the folders above. If the landmark hook cannot hold one record for each tower, use one landmark entry for each tower and say so. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. Revert any change to `pipeline/sources.lock.json` that a build makes. Run the full pytest suite once, not beside browser tests. Dev server port 5193 for screenshots, with symlinks to your build folder (do not commit them). Stop only processes you started, by process id. No push, no upload. No new downloads.
