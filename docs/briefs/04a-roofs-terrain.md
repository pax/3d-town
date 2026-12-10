# Brief 04a — Roofs v2 and terrain v2

**For:** Sonnet. **Folder:** `pipeline/` (not `pipeline/pipeline/landmarks.py`, which brief 04b owns). **Do not push.**

## Goal

Replace the v1 roofs and the v1 terrain of the pipeline with the designs in `docs/specs/roofs.md` and `docs/specs/terrain.md`. The Brașov square must read as a town of steep tiled roofs, with party walls and open courtyards, on bare-earth terrain.

## Read first

`CLAUDE.md`, `docs/specs/scene-contract.md` (v1.1), `docs/specs/roofs.md`, `docs/specs/terrain.md`, `docs/briefs/reports/01-pipeline.md`, then the code in `pipeline/pipeline/`.

## Baseline (v1, measured)

603 buildings (307 detailed). Roof shapes: flat 428 (296 are context), pyramidal 91, gabled 70, hipped 14. `scene.glb` 2,427,592 bytes, 54,185 triangles. 92 tests pass. 40 buildings are buried more than 3 m on the uphill side.

## Tasks

1. **Roofs**: implement `roofs.md` §5 and §6 in full: classification, polygon preparation with the party-wall extension, the CGAL straight skeleton through `compas_cgal==0.10.0`, the height fit, the fallback chain, and the worker process with a timeout. Write the `roof_shape` values of the contract.
2. **Terrain**: implement `terrain.md` §4 and §5: GEDTM30 by a window read, pinned in `SOURCES.json`, `terrain.source` in `town.yaml` with `glo30` as the fallback, the 10 m grid, the draped roads and squares. Add the licence lines of §6 to the manifest.
3. **Slope**: reduce the buried uphill walls. Follow the spec if it gives a rule; otherwise keep the lowest-point base and report the numbers.
4. **Checks**: turn the acceptance checks of `roofs.md` §7 and `terrain.md` §7 into `pytest` tests. Keep the existing tests green, or change a test only where the spec replaces v1 behaviour, and say so.
5. **Fixture path**: `pipeline --fixture` must write to `viewer/public/towns/fixture-py/`, not `fixture/`. The folder `fixture/` belongs to the viewer. Add `!/viewer/public/towns/fixture-py/` to `.gitignore` and commit the output.
6. **Previews**: render the four views and two zooms. Look at them (Read tool). Compare with v1 in `/Volumes/geana/NAS-devbox/3d-cities/work/preview-v1/`. Fix what is wrong before you report.

## Constraints

- The internal disk has about 550 MB free. Before any `uv` command, export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-04a` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`. Temp files go under `/Volumes/geana/NAS-devbox/3d-cities/work/`.
- Sources already pinned are in `/Volumes/geana/NAS-devbox/3d-cities/sources/`. Do not download them again.
- A parallel agent (brief 04b) adds landmark models in `pipeline/pipeline/landmarks.py` and a small hook in `build.py` and `scene.py`. Keep your edits in those two files small and local, so that the merge is simple. Do not build landmark geometry.
- Keep `scene.glb` at or below 3 MB. If the skeleton roofs exceed it, report the size and the triangle count; do not cut quality silently.
- If the spec is wrong or cannot be implemented as written, stop that item, do the rest, and report the exact problem. Do not change `docs/specs/`.
- Keep the `--debug` flag useful: log each fallback with the building id and the reason.

## Done when

The build finishes, all tests pass, and the report gives the v2 numbers next to the baseline: roof shape counts, fallback counts, solver failures and timeouts, GLB bytes, triangles, build time, buried-wall statistics, the terrain elevation at the scene origin for both sources.

## Report

Commit in small chunks. End with `docs/briefs/reports/04a-roofs-terrain.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
