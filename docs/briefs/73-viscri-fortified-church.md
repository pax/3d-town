# Brief 73 — Build the Viscri fortified church

**For:** Sonnet. **Folders:** `pipeline/pipeline/landmarks.py` (or a new module `pipeline/pipeline/fortified.py` that `landmarks.py` registers in `MODELS`), `pipeline/tests/`, `towns/viscri/overrides/landmarks.yaml` (new), `docs/specs/landmarks-viscri.md` (only a new section "As built in brief 73" at the end), one report. Check the mount of the data disk before each use.

Read first: `docs/specs/landmarks-viscri.md` (the spec; follow it); `docs/specs/landmarks.md` §1 (frame, suppression, primitives, output), §5 (photo measures), §18.2 and §25 (painted openings); `docs/research/viscri-church-facts.md`; `docs/briefs/reports/66-viscri.md` and `71-viscri-ring-wall.md`; `pipeline/pipeline/landmarks.py` (`MODELS`, `build_model`, `apply_landmarks`, the `wall_tower` model) and `towns/sighisoara/overrides/landmarks.yaml` as the pattern.

## Work

1. **Measure** what the spec leaves to the brief: the `expect` values of the frame; the plan fit of §3 (scale, residual of tower 2, the distance of towers 3 to 6 to the ring bulges); the relief under each part (§4); the aerial check of §8 (is the large roof north of the church outline explained by the photo shift and relief displacement?). Put the plan image in `/Volumes/geana/NAS-devbox/3d-cities/research/viscri-73/` (download it once from Commons, generic client) with its licence line.
2. **Build** the `fortified_church` model with the part types of spec §2 and the values of §3. The lean-to band of the ring is the one new primitive: triangulate the band between its outer and inner edges, outer vertices at `wall_h`, inner at `eave_h`, tower footprints cut out. The hall roof uses the straight skeleton through the existing worker pool, never in the main process. Painted openings: the gate arch only (and a few loopholes on the gate side if cheap).
3. **Suppress** per spec §3 and list what was removed (ids, kind, height).
4. **Rebuild Viscri** into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-73/viscri/`. Two builds give the same bytes. Give: triangles of the model, first-view bytes before and after (spec §7 limit), the count of records (landmark record and suppressed ones).
5. **Look:** screenshots of the church from four bearings (N, E, S, W) at the zoom of the audit picture, and the home view; a side-by-side sheet with the Frontansicht photo and the same bearing in the scene. Look at each and say what reads and what does not, against spec §5.
6. **Other towns unchanged:** rebuild Sibiu and Sighișoara and compare bytes (ignore `built`).
7. Tests: the frame guard on Viscri; the band roof never slopes outward; the model is deterministic.

If a spec value proves impossible (a part does not fit inside its outline, a tower misses its bulge by more than 3 m), choose the reversible option that keeps OSM as the truth, write the deviation in the "As built" section with the reason, and go on.

## Output

Report `docs/briefs/reports/73-viscri-fortified-church.md`: the measures, the build, the pictures and what you saw, the byte compares, and what you did not check. Commit on branch `brief-73`. Do not copy the release into the main checkout.

## Rules

First run `git checkout -B brief-73 main` in your worktree. Do not edit `docs/backlog.md`, `docs/activity-log.md`, other spec files, any `town.yaml`, or files outside the folders above. Web: Wikimedia Commons only, at most 20 requests, generic client name, no project or personal data; no Google imagery. No new dependency. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`; in pytest add `-k "not solver_crash"`. Revert any change to `pipeline/sources.lock.json` that a build makes. For screenshots, start your own dev server on port 5189 with symlinks to your build folder (do not commit them). Stop only processes you started, by process id. No push, no upload.
