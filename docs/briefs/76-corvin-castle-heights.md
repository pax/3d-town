# Brief 76 — Corvin Castle: reviewed heights for its OSM outlines

**For:** Sonnet. **Folders:** `towns/hunedoara/overrides/heights.json` (new), `docs/research/` (one sheet), one report. No pipeline code.

Read first: `docs/research/corvin-castle-facts.md` (published facts and a list of Commons photos); `pipeline/pipeline/heights.py` (`load_overrides`, `assign_heights`: an override sets `height_m` and optionally `eave_m`, method `override`); `docs/specs/roofs.md` (how `cone` and `tower` roofs use the height and the eave); report 64 (Hunedoara).

## Why

OSM maps the castle as separate outlines with names (Turnul Buzdugan, Turnul Capistano, Turnul Tobosarilor, Turnul Regal (Alb), Turnul singuratic, Turnul nou de piatra, Turnul vechi de piatra, Galeriile Neboisa, Turnul Neboisa, and unnamed blocks of the palace). Today every one has a EUBUCCO estimate of 8.5 to 12.5 m. The official site gives Buzdugan 30 m, the new gate tower 22 m, the Nebojsza gallery 15 m high. The castle stands on a rock above the Zlaști; the 30 m terrain smooths the rock.

## Work

1. **List** every OSM building outline of the castle complex (on the rock, the gallery, the Nebojsza tower, the gate towers and the bridge towers) from the Hunedoara release in `/Users/pax/xdev/l/3d-town/viewer/public/towns/hunedoara/buildings.json` (read only) and the pinned OSM crop: id, name, tags (`height`, `roof:shape`, `building:levels`), area, today's height, roof shape. Map each to the names of the research notes.
2. **Heights.** Published values go in as they are. For every other outline, estimate the total height (and the eave where the roof matters) from Commons photos that show the outline beside a part with a published height (Buzdugan 30 m, new gate tower 22 m, gallery 15 m). Method: pixel ratio on the same facade plane, as in `docs/specs/landmarks.md` §5; note the photo, the pixel rows and the ratio. Label each value **published** or **photo** (±15 %). An outline without a usable photo keeps its EUBUCCO value: say so. At most 30 Commons requests, generic client, no Google imagery; photos go to `/Volumes/geana/NAS-devbox/3d-cities/research/corvin-76/`, not into the repository.
3. **Ground.** Heights in `heights.json` are above the terrain at the outline. Measure the terrain under the castle in the release (GEDTM30) against the rock top that the photos show; if the terrain is lower than the rock by more than 3 m, say so and give the difference, but do not change the terrain.
4. Write `towns/hunedoara/overrides/heights.json`: `{"way/…": {"height_m": …, "eave_m": …, "note": "<published|photo>: <source>"}}`, keys sorted. Write the sheet of step 2 to `docs/research/corvin-castle-heights.md`.
5. **Rebuild Hunedoara** into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-76/hunedoara/`. Only the castle outlines change (compare `buildings.json`: list the changed records; every other record identical). Two builds identical. Screenshots of the castle from the "Castelul Corvinilor" view (`b30 p50 z3.0 c=-606,245`) and from the opposite bearing, before and after; one photo from Commons beside the scene at a similar bearing. Look at each; say what reads and what does not.

## Output

Report `docs/briefs/reports/76-corvin-castle-heights.md`. Commit on branch `brief-76`. Do not copy the release into the main checkout.

## Rules

First run `git checkout -B brief-76 main` in your worktree. Do not edit pipeline code, specs, `docs/backlog.md`, `docs/activity-log.md`, any `town.yaml`, or files outside the folders above. If the roof rules give a poor tower roof for a value, report it; do not change `roofs.py`. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. Revert any change to `pipeline/sources.lock.json` that a build makes. Dev server port 5191 for screenshots, with symlinks to your build folder (do not commit them). Stop only processes you started, by process id. No push, no upload.
