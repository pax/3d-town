# Brief 94 — Mamaia as its own scene: first build and measurements

**For:** Sonnet. **Folders:** `towns/mamaia/` (new), `viewer/public/towns/index.json` (one entry, only at the end and only if the acceptance below holds), `pipeline/sources.lock.json` (through the pipeline's own fetch and pin commands only), one report. No code change is expected.

Read first: `CLAUDE.md`; `towns/constanta/town.yaml`; `towns/poiana-brasov/town.yaml` and `docs/specs/trails.md` §1–§4 (what `kind: area` means: 1 km tiles, `terrain.cell_m`, a cap of trees for each tile, a home view with a target); `towns/brasov/town.yaml` (a wide town scene: 2.5 km, 25 tiles of 500 m); `docs/specs/scene-contract.md` (schema 2, v2.31); `docs/specs/terrain.md` (the sea); the backlog lines "Constanța: trees stand on the water", "Sea: the waterline is jagged" and "Tall blocks".

## Why

Owner, 2026-12-21: extend the coast beyond Constanța with Mamaia, as a scene of its own in the town menu. Mamaia is a resort strip about 8 km long and 300 m to 1 km wide, between the Black Sea and Lake Siutghiol, north of Constanța. Scenes are square, so a scene that holds the strip is mostly water. No scene of this shape exists yet: this brief finds out what it costs and how it looks.

## Work

1. **Extent, from OSM (the pinned Romania extract, no new download).** Find the strip: from the south end (Pescărie, the Aqua Magic area and the south end of the gondola) to the north end of the resort (before Năvodari). Give the bounding box of the hotels and the beach in metres, the centre, and the smallest square that holds it with a margin of 300 m. The size must be an odd multiple of the tile size.
2. **Scene shape.** Two candidates; build both if the first works, otherwise say why not:
   - **A, town scene with large tiles:** `kind` absent, `tile_m: 1000` (or 500 if 1000 is refused), `forest: false`.
   - **B, area scene:** `kind: area`, `tile_m: 1000`, `terrain.cell_m: 20`, `forest: true` (the code requires it). An area scene collects routes, pistes and lifts: report what it finds (the Mamaia gondola `aerialway=gondola`, cycle paths, the promenade).
   Do not change code to make a shape work. If a shape needs a code or contract change, stop that shape and report the exact refusal or fault.
3. **Sources.** The terrain window and the aerial image of the box may not be pinned. The pipeline's own fetch of a terrain window is allowed (small). The aerial fetch (`aerial-fetch`) of this box is larger than a 1.5 km town: estimate the number of requests and the bytes first. If it needs more than about 300 requests or 500 MB, do not fetch: build without the aerial stages (as a town without aerial colours) and report the estimate; the overseer asks the owner. EUBUCCO region: find the right NUTS 2 code for Constanța county from `towns/constanta/town.yaml`.
4. **Layers.** Use the `layers:` line of Constanța. A layer with no file for this box is left out with a warning (brief 93); report which.
5. **Measure** for each shape that builds: build time, tiles, buildings, the share of each height method (how many hotels get a default or a low floor-count height; list the 15 largest footprints with name, OSM levels and the height used), triangles, raw and gzip size of the overview and of the largest tile, the first-view size from `TOWN=mamaia pnpm e2e` (budget 3 MB), e2e result, solver crashes. Two builds of the same inputs give identical bytes: check it once for the chosen shape.
6. **Look.** Screenshots at 1280×800 and 390×844: the home view, the south end, the middle (the hotels between sea and lake), the north end, the lake shore, the beach, the gondola line if present. Say for each what reads well and what is wrong. Check in particular: trees on the sea or on the lake (the Constanța fault); the waterline on both sides; whether Lake Siutghiol is drawn as water; the beach (no sand tone exists: report how it looks); hotels that read too low.
7. **Home view.** Propose a `home_camera` (with `target`) that shows the strip between the two waters, and two or three `views` (as in `towns/hunedoara/town.yaml`).
8. **Recommend** one shape, with the numbers. Leave `towns/mamaia/town.yaml` in that shape. Add the entry to `viewer/public/towns/index.json` only if e2e passes and the first view is within the budget.

## Output

Report `docs/briefs/reports/94-mamaia-scene.md`. Commit on branch `brief-94`. Build into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-94/`. Do not copy a release into the main checkout.

## Rules

First run `git checkout -B brief-94 main` in your worktree. Do not edit pipeline or viewer code, specs, other towns, `docs/backlog.md`, `docs/activity-log.md`. Another session (3dro-px0) works on `build.py`, `export.py`, `main.ts` and `e2e.mjs` for a photo layer: one more reason not to touch code. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. Run builds one after another. `pnpm e2e` uses the fixed port 5198: if it cannot bind, wait and try again; do not stop a process you did not start. Dev server port 5196 for screenshots, with symlinks to your build folder (do not commit them). The Mac has about 8 GB free: keep builds on the data disk. No push, no upload. No Google imagery. No download except the pipeline's own pinned fetches under the limits of step 3.
