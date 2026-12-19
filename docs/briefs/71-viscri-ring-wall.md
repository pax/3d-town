# Brief 71 — The Viscri ring wall is a wall, not a roofed building

**For:** Sonnet. **Folders:** `pipeline/pipeline/` (`features.py`, `walls.py`, `build.py` only where the wall polygons are chosen), `pipeline/tests/`, `towns/viscri/town.yaml`, `docs/specs/scene-contract.md` (one line in the v2.22 section, see below), one report. Check the mount of the data disk before each use.

Read first: `docs/reviews/2026-12-18-project-audit.md` ("Viscri exposes a classification problem"); `docs/briefs/reports/66-viscri.md`; contract v2.2 and v2.6 (wall polygons); `features.split_features`, `walls.is_thin`, `build.wall_setup`; the `walls:` block of `towns/brasov/town.yaml`.

## The defect

OSM `way/342740062` ("Zid fortificat") is the ring wall of the fortified church. It is tagged `building=yes`, so the pipeline gives it a footprint match of 0.989 and a 40° roof. Today a polygon becomes a wall only with `barrier=city_wall` and a building tag (v2.6), and only in a town with a `walls:` key.

## Work

1. **Look first.** Give the tags of `way/342740062` and of the five wall lines near the church (report 66), the geometry type (ring with a hole, or thin closed outline), its mean width `2A/P`, and its length. Look at the orthophoto crop and say what the outline covers.
2. **A reviewed list, not a tag rule.** Add `walls.polygons: [<osm id>, …]` to `town.yaml`: a listed polygon is a wall polygon whatever its tags, when `walls.is_thin` accepts it. A listed id that is missing or not thin is a build error with the id. Do not change how unlisted polygons are classified. Add the line to the contract v2.22 section: "`town.yaml` `walls.polygons`: OSM ids of closed polygons that are drawn as walls whatever their tags (reviewed list)."
3. **Viscri values.** Add a `walls:` block to `towns/viscri/town.yaml` with this way. Height and thickness: find a published value (Wikipedia, the Viscri heritage pages, Commons descriptions; a few requests, generic client name) or take 7.0 m by 1.5 m and mark it assumed in a YAML comment, as Brașov does.
4. **Rebuild Viscri** into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-71/viscri/`. Compare with the current release: only the ring wall changes (one record leaves `buildings.json` or becomes a wall; give the counts). Two builds give the same bytes. Screenshots of the church from two bearings, before and after, at the zoom of the audit picture; look at each.
5. **Other towns unchanged:** rebuild Sibiu and Râșnov and compare bytes (ignore `built`).

## Output

Report `docs/briefs/reports/71-viscri-ring-wall.md`: the tags and geometry, the change, the values and their source, the counts, the byte compares, the pictures, and what you did not check. Commit on branch `brief-71`. Do not copy the release into the main checkout.

## Rules

First run `git checkout -B brief-71 main` in your worktree. Do not edit `docs/backlog.md`, `docs/activity-log.md`, other spec sections, other `town.yaml` files, or the roof code. No new dependency. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. In pytest, add `-k "not solver_crash"`. Revert any change to `pipeline/sources.lock.json` that a build makes. Dev server port 5187 if you need one. No push, no upload.
