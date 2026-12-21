# Brief T08 — Smaller area scenes: overview terrain as a height grid, forest trees made in the viewer

Track T (area scenes). Spec `docs/specs/trails.md`. Contract `docs/specs/scene-contract.md` (v2.31, v2.35). Owner request 2026-12-21: "optimize as suggested, terrain grid then trees".

## Why

The private scene `brasov-mtb` (13 × 13 km, 169 tiles of 1 km) is 64.5 MB gzip; the first view is about 7 MB gzip. Measured on its build (activity log, 2026-12-21, "MTB trails of Brașov"):

- `overview.glb` 5.5 MB gzip. Of that, the terrain nodes `ovt_*` are 3.3 MB, the building nodes `ov_*` 2.5 MB.
- Tiles: in a sample of 24 tiles, `forest` (the instanced `forest_trees`: TRANSLATION and SCALE for each tree) is about 30 % of the gzip bytes. The tree mesh is one cone; the data is one position and one size for each tree.

## Part A — overview terrain as a height grid (do first)

Goal: the overview terrain costs a fraction of 3.3 MB, with the same picture.

1. Measure first: bytes (raw and gzip) of `ovt_*` in `brasov-mtb` and `poiana-brasov`, and what they hold (positions, normals, uv, colours, indices).
2. Proposal (change it if your measurement says so, and say why): the pipeline writes the coarse terrain grid of the overview as one file, for example `overview-terrain.bin` with a small header (grid size, cell, origin, height offset and scale) and heights as `uint16`, quantised to 0.1 m or finer. The viewer builds the mesh: positions, uv for the land cover texture (v2.35), normals from the grid. The `ovt_<tile>` split by tile must keep working for the switch between overview and tile (`lod.ts`, `town.ts`), so build one mesh piece for each tile, or show why one mesh is enough.
3. Same picture: compare screenshots before and after (home view and two closer views, summer and winter, `brasov-mtb` and `poiana-brasov`). The ridge line and the land cover must not move. The skirt on the outer edge stays.
4. Change the contract first: a new section after v2.35, "proposed". The overview of a town (not an area) does not change.

## Part B — forest trees made in the viewer (after A)

Goal: the tiles do not store one position for each forest tree.

1. Measure: the share of `forest_trees` in all 169 tiles of `brasov-mtb`, raw and gzip.
2. Today `pipeline/pipeline/forest.py` scatters the trees from a seed and the wooded ground (`scatter`, `cap_per_tile`, `sizes`), and the piste bands remove trees near them (`trails.cut_trees`). The proposal: the tile carries the wooded ground (it already has the `forest` layer, the ground polygons) and the seed; the viewer scatters the trees with the same rules. The trees need not be the same trees as today, but the density, the size range, the cap per tile and the cut along piste bands must hold. Write the rule into the contract so that both sides can follow it.
3. If the scatter in the viewer costs too much time when a tile loads (measure it; the target is under 30 ms for the densest tile on a desktop, headless numbers are fine with a note), keep the stored positions but quantise them (`int16` in the tile, metres from the tile centre), and report both numbers.
4. Two builds of the same inputs still give identical bytes.

## Limits

- Work on your own branch in your own worktree. Do not merge to `main`, do not push, do not upload.
- Do not change the look of towns (schema 1 and schema 2 town releases). `fixture-area` and `fixture-tiled` must keep passing their e2e checks; update the fixture only through the pipeline (`--fixture`), and say what changed.
- Large data stays on `/Volumes/geana`. The internal disk is nearly full.
- Stop and ask when a step would change a rule of `trails.md` sections 1 to 13 beyond what this brief says, or a dependency (a new npm or Python package).

## How to check

- Build `towns/brasov-mtb/town.yaml` and `towns/poiana-brasov/town.yaml` into a folder on `/Volumes/geana/NAS-devbox/3d-cities/work/T08/` (not into `viewer/public/towns/`). Link them into your worktree's `viewer/public/towns/` to view them; git ignores those links. The browser test also needs the towns of `towns/index.json` in that folder: link them from `/Users/pax/xdev/l/3d-town/viewer/public/towns/`.
- `uv run pytest -q` (split the files into two or three parallel runs; the full run takes about 20 minutes in one process), `pnpm test`, `pnpm build`, `TOWN=fixture-area pnpm e2e`, `TOWN=poiana-brasov pnpm e2e`.
- Report in `docs/briefs/reports/T08-lean-area.md`: bytes before and after (raw and gzip; first view and whole release, for both scenes), build time, load time of the first view and of one dense tile (headless), the screenshots you compared, what you measured and what you assumed. Add the activity log entry and the backlog line.
