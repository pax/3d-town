# Brief 115 — Petromidia: explore a scene that joins the north edge of Mamaia

**For:** Sonnet. Author: session `3d-worker-2312` (Opus), 2026-12-23. **Measure, then one bare local build with the engine as it is. No engine change, no contract change, no upload.**

## Why

The owner wants to explore the Petromidia refinery and to attach it to Mamaia Nord. The author needs numbers and honest pictures to decide the extent and which engine work (tanks, columns, flare stacks) is worth a next brief.

## Known (measured by the author in the pinned OSM extract, EPSG:3844)

- The named refinery units lie at about E 789,900 to 793,400, N 321,300 to 324,000.
- The `mamaia` box is x 787,500 to 792,500, y 305,800 to 320,800, with 1,000 m tiles.
- A box over Năvodari holds 139 storage tanks (ways), 3 chimneys and 8 pipelines.

## Read first

`towns/mamaia/town.yaml` and `towns/constanta-port/town.yaml` with all comments; reports `99-fagaras-combinat.md` (sections 5 to 7), `100-constanta-port.md`, `101-mamaia-south.md`, `110-cranes-breakwaters.md`; the two backlog items "Petromidia" and neighbour scenes; `docs/specs/trails.md` only as needed for an area scene.

## Tasks

1. **Extent.** Find the port land and breakwaters of Midia harbour, the refinery, Năvodari town and the tank farms. Propose a box:
   - the south edge is exactly y 320,800;
   - the x edges lie on the lattice of `mamaia` (787,500 plus n x 1,000);
   - each side is an odd number of 1,000 m tiles.
   Say what the box cuts. Compare at most three boxes in one table. Take the smallest one that holds the refinery and the full harbour.
2. **Stock.** Count, inside the box: buildings, height and level tags, EUBUCCO match and missing area (the switch rules of report 112). Count `man_made` objects by value (storage_tank, silo, chimney, flare, pipeline, tower, works, gasometer), nodes and ways apart, with the share that has `height`, `diameter` or `content`. Say which of them the engine draws today, as what and with which height, and which it drops. List the named process units.
3. **Bare build.** Scene `petromidia`, name "Petromidia și Năvodari", with `terrain: {source: glo30, cell_m: 20}` and the settings of `mamaia` as the start. Choose the switches by your numbers. Use `eubucco_fill_roofs: pitched` only if the fill is on and the pictures of the houses are better with it. Add the entry to `viewer/public/towns/index.json` with `"draft": true`. Do not add `related` to other scenes yet.
4. **Seam.** Compare the two scenes at y 320,800: terrain height, coast line, water level, roads and buildings that cross the edge (drawn twice, or in neither). Give the numbers. This is the input for the later work on neighbour scenes that load as one place.
5. **Pictures.** Home view, refinery close, tank farm, harbour, Năvodari town, seam. Look at each one. Say what is wrong in plain words.
6. **Verdict.** Is the bare scene worth showing? Then rank the engine work by effect and cost: round tanks with a flat or domed top, columns, chimneys and flare stacks, pipe racks. For each: how many objects it changes, which data exist, what stays assumed.

## Limits

- Downloads: at most 100 MB and 60 requests in total, only from sources that the pipeline already uses (GLO-30, the MApN display service through `aerial-fetch`). Count both, and stop before you pass a limit. No Google imagery, no trail platforms, no `geoportal.ancpi.ro`.
- Never put a name, an email address or the project name in a request.
- Budgets: first view at most 3 MB gzip, whole scene at most 12 MB gzip.
- Environment for each `uv` command: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache UV_NO_SYNC=1 PYTHONPATH=<your worktree>/pipeline`. Never `uv add`, `uv remove`, `uv lock` or `uv sync`.
- Scratch and the release go to `/Volumes/geana/NAS-devbox/3d-cities/work/brief-115/`. The internal disk is nearly full.
- Work only in your own worktree and branch. Do not edit `scripts/deploy.sh` or `docs/deploy.md`: another session changes them. Do not write in the main checkout or in the release folders of other scenes.
- Other sessions build on this machine. Run one heavy command at a time. Do not stop a process that you did not start.

## Checks

The scene passes the e2e run (`TOWN=petromidia`). Two builds give the same bytes, except the `built` line. Run the tests of the parts that you touched.

## Deliver

`docs/briefs/reports/115-petromidia.md` in Simplified Technical English: a summary of at most 10 lines first, then the tables, the verdict, the paths of the pictures, what you did not check, and proposed backlog and log lines. Do not edit the backlog or the log. Say "measured" or "assumed" for each number. Commit in small chunks, only your own paths. No push.
