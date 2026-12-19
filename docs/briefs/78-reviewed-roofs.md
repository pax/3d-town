# Brief 78 — Reviewed roofs in `overrides/heights.json`; Corvin Castle first

**For:** Sonnet. **Folders:** `pipeline/pipeline/` (`heights.py`, `roofs.py`, `export.py`, `aerial.py` only where named below), `pipeline/tests/`, `towns/hunedoara/overrides/heights.json`, `docs/specs/roofs.md`, `docs/specs/scene-contract.md`, one report.

Read first: `docs/specs/roofs.md` (rule table, row 6 "tower", §5.5 "Fit the roof into the height budget"); `pipeline/pipeline/heights.py` (`load_overrides`, `assign_heights`); `pipeline/pipeline/roofs.py` (`_classify`, `_cone_fit`, `_fit`, the tower branch); `docs/specs/scene-contract.md` v2.10 (`roof_colour`, `roof_source` on a record); `docs/research/corvin-castle-heights.md` and `docs/research/corvin-castle-facts.md`; `docs/briefs/reports/76-corvin-castle-heights.md`.

## Why

Brief 76 gave the Corvin Castle outlines reviewed heights. The picture still fails in three ways, and none is a height question:

1. The 60° cap of the tower rule lowers every spire. Buzdugan (30 m apex) gets an eave of 23.6 m and a squat cone; the photo shows a drum to about 18 m and a tall cone. The gate tower roof is low and hip-like; the photo shows a tall pyramid spire.
2. The aerial roof colour paints the castle roofs grey. The photos show red-orange tiles.
3. There is no way to state a reviewed roof for one building. Other towns need it too (backlog: "Roof hint follow-ups", Brașov flat blocks).

## Work

1. **Override keys (optional, all on one `heights.json` entry):**
   - `roof_shape`: one of `cone`, `pyramid`, `hip`, `gable`, `flat`. It replaces the shape of the rule table for that outline.
   - `roof_pitch_max_deg`: the cap for that outline (default: the cap of its rule row). With `eave_m` and `height_m` both given, the rise is `height_m − eave_m` and is not lowered unless it passes this cap. Allowed range 20–80°.
   - `roof_colour`: `#rrggbb`. It wins over the aerial colour and the palette. The record gets `roof_colour` and `roof_source: {method: "override"}`; `roof_family` is the family of the nearest palette tone (reuse the aerial family function).
   - Keep every other path byte-identical: a town without these keys must build the same bytes as before (check Sibiu and Brașov).
2. **Spec and contract.** Add the override rung to `roofs.md` (a short section: keys, precedence, the cap rule). In the contract, add `"override"` to the `roof_source.method` values, with a changelog line at the next free version number on `main` at your merge time (ro3d-meta0 may take v2.27 for brief 84; check `git log` before you write the number).
3. **Hunedoara values.** For each of the 17 castle outlines in `docs/research/corvin-castle-heights.md`, decide `roof_shape`, `roof_colour` and, where a photo shows it, the eave of a spire tower. Sources: the nine Commons photos in `/Volumes/geana/NAS-devbox/3d-cities/research/corvin-76/` (already downloaded; no new downloads unless a tower has no photo, then at most 10 Commons requests, generic client, no Google imagery).
   - Buzdugan: the eave from photo A (brief 76 says about 18 m); `roof_shape: cone`.
   - Gate tower (way/253868802): `roof_shape: pyramid`, eave 22 m, apex 34 m.
   - Round towers without a photo: `roof_shape: cone` and the castle tile colour; keep their EUBUCCO height and state "shape and colour by analogy with Buzdugan (assumed)".
   - Colour: the median colour of sunlit tile pixels in photo A, one value for the castle tiles (and a second one only if a photo shows a clearly different roof, e.g. a weathered spire). Write the pixel box and the value in the sheet.
   - Label every value **published**, **photo** or **assumed** in the `note`.
4. **Tests.** A unit test for each key (shape replaced, cap lifted, colour wins over aerial, family set), and a test that a build without the keys is unchanged (an existing fixture is enough).
5. **Rebuild Hunedoara** into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-78/hunedoara/`. Compare `buildings.json` with the release in the main checkout (read only): list the changed records; only the castle outlines may change. Two builds identical. Screenshots before and after: the castle view (`b30 p50 z3.0 c=-606,245`), the opposite bearing, and a close view from the north like photo A; one Commons photo beside it. Look at each; say what reads and what does not.

## Output

Report `docs/briefs/reports/78-reviewed-roofs.md`; append the decisions of step 3 to `docs/research/corvin-castle-heights.md` (a new section "Roofs, brief 78"). Commit on branch `brief-78`. Do not copy the release into the main checkout.

## Rules

First run `git checkout -B brief-78 main` in your worktree. Do not edit `town.yaml` files, `docs/backlog.md`, `docs/activity-log.md`, the viewer, or files outside the folders above. If a key needs a viewer change, stop and report. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. Revert any change to `pipeline/sources.lock.json` that a build makes. Run the full pytest suite once, not beside browser tests. Dev server port 5192 for screenshots, with symlinks to your build folder (do not commit them). Stop only processes you started, by process id. No push, no upload.
