# Brief 116: Petromidia, tanks, chimneys, spheres and roof colour

**For:** Sonnet. **Author:** session `3d-worker-2312` (Opus), 2026-12-23. **Branch and worktree:** `brief-116`, `.claude/worktrees/brief-116`.
**Owner's yes:** 2026-12-23, for this work and for the photo download from MApN (12 requests, about 130 to 190 MB). Local only: no push, no upload.

## Why

The bare scene (report 115) does not read as a refinery. Small tanks have red cone roofs, about 19 open wastewater basins stand as 12 m drums, and there is no skyline.

## Read first

Report 115 (sections 2, 5, 6, 7); brief and report 110; `pipeline/pipeline/cranes.py` with its tests and its hooks in `build.py`: it is the pattern to follow; contract sections v2.49 to v2.52; `docs/specs/roofs.md` section 10. The photo crops are in `work/brief-115/pics/`, the reference photo is pinned as `petromidia-ref`.

## Part A: tanks and basins

1. A round outline with `man_made=storage_tank` (also `silo`, `gasometer`) gets its own look: a cylinder, a flat or slightly domed top, white or light grey, never a red cone. Decide "round" from the outline, not from the tag alone. It stays a building: same id, same record, same height source.
2. This changes other scenes that have such tanks. Put it behind a key in `town.yaml` (proposal: `industry: {tanks: true}`). Without the key all bytes stay as before.
3. Basins: go through all 138 tank ways on the photo. Write the reviewed list of open basins by OSM id, with a reason, in `towns/petromidia/`. Draw a basin as a low rim with water or as nothing: take the simpler one that looks right. Use an existing skip or override key if there is one. The two "chimney" ways at the terminal look like open basins: check them too.

## Part B: skyline, from a reviewed list

`towns/petromidia/overrides/industry.yaml`, one record for each object that you see on the photo: `kind` (`chimney`, `flare`, `cooling_tower`, `sphere`, `vessel`), `at` ([x, y] local metres, y north, at the BASE, not at the leaning top), `height_m`, `diameter_m`, `colour`, optional `bearing` and `length_m` (horizontal vessels), `osm`, `source`, and `assumed` where a value is assumed.

1. Chimneys, the flare and the cooling tower. The largest chimney is not in OSM: on `photo-process.png` it leans and has a long shadow. The cooling tower has an OSM outline and is a 10 m drum today: the model must replace that building without a double.
2. Heights from shadows: calibrate the ratio on something with a known or independent height in the same photo flight. If that is not possible, say so and mark all heights as assumed.
3. Spheres and pressure vessels: OSM has 61 `gasometer` nodes and 189 tank nodes. Check the positions on the photo. A row of horizontal vessels can need one record for each vessel. Leave out what you cannot identify, and count it.
4. Models: `industry.py`, simple, deterministic. At most 150 triangles for a chimney, flare or vessel, 300 for a sphere or the cooling tower. Red and white bands only where the photo shows them. Not a building: no `_FEATURE_ID`, no record in `buildings.json`, one tile by the base point. Objects over 30 m also go into the overview.
5. A bad record stops the build with a clear message.

## Part C: roof colour

Run `aerial-fetch` once for the full box, then use `aerial: {roof_colour: true}` as `mamaia` does. At most 15 requests and 200 MB: stop before a limit. The download can run while you do part A. Check that tanks and flat industrial roofs take sensible colours.

## Not in this brief

Process columns, pipe racks, the south breakwater, `related` links, other scenes.

## Limits

- Downloads: only part C. No Google imagery, no trail platforms, no `geoportal.ancpi.ro`. Never put a name, an email address or the project name in a request.
- Budgets: first view at most 3 MB gzip, whole scene at most 12 MB gzip.
- Proposed contract text (v2.53) goes in the report. Do not edit the contract, the backlog, the activity log, `scripts/deploy.sh` or `docs/deploy.md`.
- Environment for each `uv` command: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache UV_NO_SYNC=1 PYTHONPATH=<your worktree>/pipeline`. Never `uv add`, `uv remove`, `uv lock` or `uv sync`.
- Scratch and release in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-116/`. At most two heavy processes at a time. Commit before you build the final release: the manifest names its commit.

## Checks

- Tests: each kind (size, triangles, determinism), a bad record, the tank look, one tile for each object, unchanged bytes without the new keys (`fixture-py` and one real scene with tanks, for example `fagaras-combinat`).
- The full `pytest`, `pnpm test`, and `TOWN=petromidia pnpm e2e`. Report 115 lists four card checks that fail because a tile is not loaded: confirm the cause, do not change the script.
- Two builds with the same bytes, except the `built` line.
- Pictures in `work/brief-116/pics/`: the same views as report 115, before and after side by side, and the skyline from Mamaia's side. Look at each one, and fix what looks wrong.

## Deliver

`docs/briefs/reports/116-petromidia-industry.md`: a summary of at most 10 lines, counts by kind, what is measured and what is assumed, bytes, checks, what you did not check, proposed contract, backlog and log lines.

**Stop and ask** when a step changes the bytes of another scene, needs a dependency, or passes a limit.
