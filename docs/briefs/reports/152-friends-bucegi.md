# Report 152: the friends layer for the wide Bucegi

Branch `brief-152`. Not pushed, not deployed, not merged. No new key.

## Summary

- `bucegi-sud` and `bucegi-nord` have a friends file. The two files are beside the six older ones in `viewer/public/friends` of the main checkout. `bucegi` stays.
- In the joined view the layer of both scenes shows, with one row, one set of switches and one legend.
- The zone check of the two new plain files passes.
- At the border the largest gap is **1.4 m flat and 0.3 m in height**.

## Sizes and counts

| Scene | `.bin` (bytes) | Segment pieces | run | ride | hike | ski | other |
|---|---|---|---|---|---|---|---|
| bucegi-sud | 122,374 | 244 | 5 | 101 | 155 | 30 | 22 |
| bucegi-nord | 89,680 | 332 | 34 | 162 | 146 | 131 | 38 |

The type columns count the pieces that have at least one activity of that type. A piece can have several types.

## Border

The two scenes overlap by 2 km. The viewer cuts the lines of the joined scene at the box of the open scene. The check compares each cut end with the lines of the other scene at the same place.

- Largest gap: 1.4 m flat, 0.3 m in height (the northern scene open). With the southern scene open: 0.5 m and 0.1 m.
- The southern scene is wider than the northern one. A line that reaches the cut latitude outside the width of the other scene has no partner there. It is not a gap.

## Built

- `friends.py`, `friends-pack.mjs`, `deploy.sh` and contract v2.44 accept `bucegi-sud` and `bucegi-nord`. A test compares the three lists.
- Viewer: a joined area scene loads its own file when the scene loads. `outside()` in `friends-data.ts` cuts its lines at the box of the open scene. A type that only the joined scene has gets its switch then. A tap counts the lines of both scenes. Without `h` there is no request.
- `scripts/friends-e2e.mjs` has a joined case. It also failed before this work on the atlas place picker, which replaced the old town menu. The script now uses the picker. The old button "Toate orașele" is hidden, so the script clears the hash for the start page.

## Inputs

- `gis-toolbench` ran with no change and no commit: `areas-3dtown`, `select --match through` for the two scenes, `segments --friends`, and `segments --friends --kind ski`.
- The inputs are in the private folder `friends/v3`. The two plain files are in `friends/plain` with the six older ones, so that a later pack run makes all eight.
- A new selection was necessary because the older one does not list the two scenes. It holds one activity that the older one does not.
- `segments` writes a cluster list beside the zones file. It ran with a copy of the zones file, so the older list did not change.

## Checks

| Check | Result |
|---|---|
| pytest: friends and deploy tests | 31 + 2 pass |
| Vitest | 290 pass |
| `tsc` | pass |
| `scripts/friends-e2e.mjs` | pass |
| `TOWN=bucegi-sud pnpm e2e` | all pass |
| Zone check of the new plain files (vertices and a point each 1 m) | pass |
| Text search for the key in the git files of the worktree and in the scratch folder | not found |
| Real files, joined view, both scenes as the open one | two requests, no console error |

## Frame time

Real files, joined view, headless, 1280 x 800, camera in motion, median frame interval.

| Renderer | Layer on | Layer off |
|---|---|---|
| Apple M1 Pro (Metal) | 16.7 ms | 16.7 ms |
| SwiftShader (software, busy Mac) | 470 to 700 ms | 230 to 270 ms |

The GPU value is at the 60 Hz limit, so it does not show the cost of the layer. The software value shows that the layer is not free without a GPU. The software run measured "on" first and "off" second, so it is only approximate.

## Open for the owner

- **Before the link goes out:** look at `clusters-outside.geojson` (beside the zones file). It has places of repeated starts and ends that no zone hides. The list is the same as on 22 December. Some of these places are inside `bucegi-nord`.
- **Before an upload:** merge this branch into the main checkout first. The `deploy.sh` of `main` refuses the two new file names with `--friends`.

## Not checked

- No screenshot of the real segments was made or looked at. The pictures are from synthetic data.
- No phone and no touch device. No measure on a slow GPU.
- A tap on a line of the joined scene has no e2e check.
- The full pytest suite did not run. Only the friends and deploy tests ran.
- No upload and no dry run of an upload against the host.
