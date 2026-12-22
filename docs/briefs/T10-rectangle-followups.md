# Brief T10 — Făgăraș tidy-up and rectangles everywhere

Owner (2026-12-22): "yes, address all the above". The list came from the open points of brief T09 (`docs/backlog.md`, the line "T09 left"; report `docs/briefs/reports/T09-three-massifs.md`).

Out of scope: speed on phones and weak GPUs (owner, 2026-12-22: "desktop only for now"), so T09 points (1) and (3) stay open.

## Part A — Făgăraș: thumbnail and layer size (T09 points 4 and 5)

1. **Thumbnail.** Set a `thumb_camera` in `towns/fagaras-mountains/town.yaml` that shows the Bâlea part of the crest (Bâlea Lac, Transfăgărășan, Negoiu–Moldoveanu in the frame). See `thumb_camera` in `towns/hunedoara/town.yaml` for the form (contract v2.24). Choose it from 2 or 3 trial pictures. Make it with `TOWNS=fagaras-mountains node viewer/scripts/thumbs.mjs`: at most 40 KB.
2. **`layers.json` size.** In Făgăraș it is 2.5 MB gzip, mostly `protected-areas` and `uat-ancpi`. The polygon lines are simplified at 2 m, with a 5 m fallback (`LINE_SIMPLIFY_M`, `LINE_SIMPLIFY_FALLBACK_M`, `LINE_BUDGET_GZIP` in `pipeline/pipeline/layers.py`).
   - Measure first: the bytes of each layer, and the gzip size at 5, 10 and 20 m.
   - Then choose a rule that scales with the scene. For example, the fallback tolerance could grow with the scene area, so that the budget holds. Look at the lines at 10 and 20 m in a picture at the home zoom and at zoom 1: an outline must not visibly leave a ridge or a valley it follows.
   - Towns and the 13 km and 19 km scenes must keep their bytes. Check this with one rebuild of `poiana-brasov` against its current `layers.json`: the same sha256 is expected. If a 19 km scene changes, say so with numbers.
   - The tolerance is a contract matter only if it changes a key; state the rule in `docs/specs/trails.md` or in the v2.27 section as a one-line note.

## Part B — rectangles in `tracks`, `mtb` and the sea code (T09 points 6 and 7)

T09 made `size_m` a pair `[width, depth]` for an area (contract v2.38). Only the area build and the viewer follow it.

1. Find every place that reads `size_m` as one number, or that uses `half` for both axes: `pipeline/pipeline/tracks.py` (around line 226), `pipeline/pipeline/mtb.py` and the clip in `trails._pieces`, the sea code, and `scripts/mtb_trails.py` if it applies. Use one helper for the two half sides if the area build has one already (look in `tiles.py` / `build.py` from T09); do not add a second one.
2. Make each of them follow a rectangle. A square must give the same bytes as before: check with `fixture-area` and one `mtb` run on `brasov-mtb` (the `routes.json` sha256 before and after).
3. Tests:
   - a pytest that runs the `tracks` clip and the `mtb` clip on a small synthetic rectangle (extend `tests/test_rect.py`);
   - a test for the sliver fallback in `tiled._clip` (T09 point 7): a polygon that makes `clip_by_rect` raise, or a mock that raises, and the fallback result.
   Keep each new test under about 10 s.

## Rules

- Your own worktree and branch `t10-rect`. Commit in small chunks. Do not merge, push or upload.
- Environment: as in `CLAUDE.md`, with `PYTHONPATH` set to your worktree's `pipeline/`. Build output to `/Volumes/geana/NAS-devbox/3d-cities/work/T10/`. A Făgăraș build needs about 8 minutes and 7 GB memory: run it alone.
- Link the town releases into your worktree's `viewer/public/towns/` from the main checkout, for e2e. Do not copy `brasov-mtb` (a private release).
- Stop and ask when a step would change a contract key, or when a 13 km or 19 km scene changes bytes beyond `layers.json`.
- Tests at the end: the pytest suite in 3 parallel parts, vitest, `pnpm build`, and e2e on `fixture-area`, `fixture-tiled` and `fagaras-mountains` (your rebuild).

## Report

`docs/briefs/reports/T10-rectangle-followups.md`: the numbers before the choice (bytes per layer and per tolerance), the rule chosen and why, the thumbnail camera and the picture, the files changed for rectangles, the square byte checks, the test results, what you assumed. Also add an activity log entry, and close points 4 to 7 in the backlog line "T09 left".
