# Brief 121: Catedrala Sf. Ioan Botezătorul in the fortress scene, and both models in the town `fagaras`

Owner, 2026-12-23: put the Orthodox cathedral near the fortress into the fortress scene; then give the town map of Făgăraș simplified models of both.
**Base:** `main`. **Branch:** `monument-cetatea-fagaras` (the same worktree). Local only: no push, no upload.
Read: `.claude/commands/monument.md`, report `monument-cetatea-fagaras.md`, `docs/specs/mesh-landmarks.md`, and `towns/rasnov/overrides/` as the example.

## Part A: the cathedral on the monument page `cetatea-fagaras`
- OSM: `way/403871217`, about 180 m north-west of the fortress. Take the plan from OSM. Take proportions and heights from the pictures in `tmp/images/cetatea-fagaras/` (indices 00, 27, 28, 29, 36, 37, 38; index 34 shows the fortress and the cathedral together). Solve cameras where it is possible, as for the fortress. The release height of 14.1 m is an estimate and is much too low.
- Search one published height (Wikipedia, the parish or the press; a few requests, no imagery). Say which height you use and why.
- It must be recognisable: the cross plan with rounded gables on four sides, the horizontal cream and red-brown bands, the tall drum with narrow windows, the ribbed gold main dome with its cross, the four small gold domes on turrets, the apse with its half dome, the entrance with arches and stair, the two small gilded kiosks in front.
- Extend the surroundings (ground, streets, moat edge, houses, trees) so that the cathedral does not stand on an empty edge. The houses that touch its square belong to the scene.
- Add one view "Catedrala" with a caption, and one view that shows both buildings. Romanian copy: short sentences. Update the credits and the note on the page. Keep the present views and links working: add new views at the end.
- The fortress itself stays the same.

## Part B: the town `fagaras`
- Make lighter versions of both models from the same `build.py` and write them with `write_mesh` to `towns/fagaras/overrides/` with `meshes.yaml`. Target: fortress at most 8,000 triangles, cathedral at most 4,000; lighter `overview` parts for each.
- The fortress has walls, bastions and a moat. The town terrain has cells of 10 m. Decide between a model with its own ground (`relief`) and one whose feet follow the terrain, and say why. The moat of the town (OSM water) and the bridges must fit the walls: no floating wall, no water through a wall.
- `replaces` or `clear` removes the old blocks of the fortress, its towers and the cathedral. No double geometry.
- Rebuild `fagaras` from a clean commit into `work/monument-cetatea-fagaras/release/fagaras`. The present release is from 2026-12-21: first build the town without the meshes, and list what the newer code alone changes. Then compare with the meshes. Report each change that the models do not explain.
- First view at most 3 MB.

## Checks
- `node experiments/scene/build.mjs` for the id, then `check.mjs` (with `TOWN3D_TOWNS_DIR` set to the towns of the main checkout), all passed. Two builds of the model and two of the town give the same bytes.
- pytest: all mesh and landmark tests, then the full suite in parts that run side by side. e2e for `fagaras`.
- Overlay of the cathedral edges on at least two photos; look at it. Pictures of each new view at 1300 and 390 px, and of the town: home view, close to both models, from above, winter, "Lut". Look at all of them and correct what is wrong before you report.

## Limits
- The pictures have no known author; some carry a watermark. Use them for measurement only: no commit, no texture, no copy outside `tmp/` and the work folder. The only image that may go into git is the page thumbnail, a render of the model.
- Do not change `viewer/src/`, `pipeline/pipeline/roofs.py` or the main checkout. Other sessions work there.

## Report
Add a section "Cathedral and town" to `docs/briefs/reports/monument-cetatea-fagaras.md`: evidence, dimensions with their quality, triangles, bytes, checks, limits, and lines for the backlog and the log. Do not edit those two files.
