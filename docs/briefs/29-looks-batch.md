# Brief 29 — Looks batch: paths, old-town roofs, rails, waterline, parish house, group card

**For:** Sonnet. **Folder:** `pipeline/`, `viewer/`, `towns/`. **Do not push.**

The owner finds Brașov convincing and wants the look of the nine towns advanced, with no new towns. Each task below is a visible fault. Judge each by a before and after screenshot from the same camera.

## Read first

`CLAUDE.md`, `docs/specs/scene-contract.md` (v2.5 to v2.7), `docs/specs/roofs.md` (§5 and §10), `docs/specs/terrain.md` §12, `docs/reviews/2026-12-15-opus-review-three.md` (the Sighișoara list), reports 24, 27 and 28 in `docs/briefs/reports/`.

## Tasks (one task, one commit)

1. **Baseline.** Build all nine towns; record the hashes of all files except `manifest.json`, and take the "before" shots of every task.
2. **Footpaths.** `highway=path|footway|track|steps` on wooded or green ground are bright cream bands, the loudest lines on the Sighișoara citadel slopes and on Tâmpa. Draw them narrower (about 1.2 m) and in a tone near the ground under them (darker earth in forest). Paved footways in squares and streets keep their look. State the rule and the tags it uses.
3. **Old-core roofs.** Inside `roofs.old_core_radius_m` (a `town.yaml` key from brief 27; Brașov 400 m, Sibiu 300 m, Oradea 300 m) an untagged row house may use a steeper default pitch (Saxon towns: about 50 to 55°) within the same rise cap. Measure first what pitch the houses get today inside and outside the core, in Brașov, Sibiu and Sighișoara. Set `old_core_radius_m` for Sighișoara (the citadel; measure the radius from the wall ring and say what you chose). Change the pitch only if the before and after shots show a clear gain; if not, report the numbers and change nothing.
4. **Rails.** Rail strips read like roads at mid zoom (Sighișoara, Constanța yard). Give them a darker ballast tone and two thin rail lines, or sleepers if cheap; trams stay as they are. Keep the triangle count small: report the growth per town.
5. **Waterline.** The sea edge at Constanța is jagged, because the 10 m terrain mesh crosses the sea surface (`terrain.md` §12). Make the shore follow the OSM coastline: for example, lower every terrain node inside the sea polygon and add a shore strip polygon along the coastline, or cut the terrain triangles on the coastline. Choose the simplest way that gives a clean line in the port and on the beach. Rivers and lakes: say if the same fault shows there and whether your fix covers it.
6. **Parish house, Piața Sfatului** (`casa_parohiala` in `towns/brasov/overrides/landmarks.yaml`): the roof behind the facade is a flat grey surface. Give the body a pitched roof from Wikimedia Commons photos (no Google sources); state the photos, their licences and the uncertainty. Stay within 60 more triangles.
7. **Group card** (brief 28): the card shows the height of the tallest piece, which can be a small roof tower (Timișoara theatre: 34 m, main block 21 to 26 m). Show the height of the piece with the largest footprint as the main number, and the top height as a second line ("vârf ≈ 34 m"). Romanian copy, short, with diacritics. Add a way back from a single piece to its group (a link in the card). `groups` may gain a field for this: write the contract text.
8. **Wide Brașov, far view:** the hills have no trees in the overview. Add a cheap forest texture to the overview (a darker noise tone or sparse low-poly trees within a fixed budget). Report bytes and triangles before and after; the first view stays under 3 MB gzip.

## Acceptance

- For each task: the before and after shot, looked at with the Read tool, and one plain sentence on what still looks wrong. A task whose "after" is not clearly better is reverted and reported.
- Say exactly which towns and files each task changes. A town that a task does not touch gives identical bytes for that task.
- Budgets hold (first view 3 MB gzip, whole scene 12 MB gzip; Brașov is at about 9.9 MB).
- Tests for each rule on small synthetic inputs. Full pipeline suite clean in the last run; viewer unit tests; build; e2e on all nine towns and the two fixtures.

## Constraints

- Put these in one env file and source it in every command: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline`, `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`, `PYTHONPATH=<your worktree>/pipeline`, `UV_NO_SYNC=1`. Never run `uv add`, `uv remove` or `uv lock`. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/looks-29/`.
- Do not change `docs/specs/`; write the spec and contract text in the report. No Google data. No downloads except Commons pages for task 6.
- If time or context runs short, stop after a finished task and report; tasks 2, 4, 5 and 7 come first.
- Stop your background processes. Leave the nine releases in your worktree.

## Report

End with `docs/briefs/reports/29-looks-batch.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, per task. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
