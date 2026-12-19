# Brief 90 — A rampart profile for town walls; Alba Carolina first

**For:** Sonnet. **Folders:** `pipeline/pipeline/walls.py` (and its call in `build.py`), `pipeline/tests/`, `towns/alba-iulia/town.yaml` (the `walls:` block only), `docs/specs/scene-contract.md` (a v2.x entry), one report.

Read first: `pipeline/pipeline/walls.py` (`wall_mesh`, `tile_mesh`, the groups of brief 22); contract §v2.2 and the later wall entries (`walls_city` layer); `towns/alba-iulia/town.yaml` (`walls:` block, 2026-12-19); the activity-log entry "Alba Iulia: the cathedrals are groups; the star fort walls drawn".

Brief numbers: 67–79 were the overseer's, 80–89 are ro3d-meta0's; this brief starts the overseer's range 90–99.

## Why

The Alba Carolina fort (46 `barrier=city_wall` ways, 13.6 km in the scene) is drawn as free-standing walls, 8 m high and 3 m thick. The real works are earth ramparts: a steep masonry face toward the ditch, a wide earth bank behind it, and a grassed top. From above, the fort reads as green star-shaped banks with a brick edge, not as thin walls.

## Work

1. **Profile key.** `walls.profile: wall` (default, the ribbon of today, byte-identical) or `rampart`. A rampart has these keys (all optional, defaults in brackets): `height_m` (masonry face), `top_m` (width of the flat top) [6], `slope_m` (horizontal run of the inner earth slope) [10], `face_colour`, `earth_colour` [a grass tone of the palette]. The face is vertical; the top is flat at ground + `height_m`; the inner slope falls to the ground.
2. **Which side is outside.** Decide by geometry, not by tags: the outer side of a line is the side away from the centroid of the fort, taken as the centroid of all rampart lines of the town (assumed: true for a star fort and its outworks). Record in the report how many segments have `two_sided=no` in OSM and whether the OSM wiki convention for that tag agrees with the geometric rule (at most 3 web requests).
3. **Mesh.** Per station: the outer foot, the outer top, the inner top, the inner foot (4 points; the ribbon has 4 too, so the vertex count grows little). Faces: the masonry face, the top, the earth slope; the ends of open lines closed. Flat shading, no NORMAL, as the layer is today. Clip at tile borders as today.
4. **Alba Iulia values.** `height_m` 8.0 (assumed, as now), `top_m` and `slope_m` from one measurement: the width of the green bank in the aerial image that the project already pins for Alba Iulia (read only, no fetch), on three bastions; write the boxes. `face_colour`: the brick-and-stone tone of today (`#9C8B76`) or a better one from the same image.
5. **Budget.** The Alba Iulia first view is 2.72 MB of 3 MB today. Measure it after the change; if it passes 3 MB, raise the station step for rampart lines and say what you chose.
6. **Tests:** default profile byte-identical (Brașov, Sighișoara, Alba Iulia with `profile: wall`); a rampart mesh is closed, its top is at ground + `height_m`, the face is on the outer side for a simple square fort.
7. **Rebuild Alba Iulia** into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-90/alba-iulia/`; two builds identical; e2e `TOWN=alba-iulia` against your build. Screenshots: home view, and a close view of one bastion from two bearings, before and after. Look at each; say what reads.

## Output

Report `docs/briefs/reports/90-rampart-profile.md`. Commit on branch `brief-90`. Do not copy the release into the main checkout.

## Rules

First run `git checkout -B brief-90 main` in your worktree. Do not edit other `town.yaml` files, other specs, `docs/backlog.md`, `docs/activity-log.md`, the viewer, or files outside the folders above. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. Revert any change to `pipeline/sources.lock.json` that a build makes. Run the full pytest suite once, not beside browser tests. Dev server port 5194 for screenshots and e2e, with symlinks to your build folder (do not commit them). Stop only processes you started, by process id. No push, no upload. No new downloads.
