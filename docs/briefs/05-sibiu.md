# Brief 05 — Repeat in Sibiu

**For:** Sonnet. **Folder:** `towns/sibiu/`, and `pipeline/` only where a change is unavoidable. **Do not push.**

## Goal

Measure how much of the Brașov work transfers. Build a 500 × 500 m scene of central Sibiu with the same pipeline and a new `town.yaml`. Each change to the engine is a finding: log it.

## Read first

`CLAUDE.md`, `docs/pilot-decision.md`, `docs/specs/scene-contract.md`, `docs/specs/roofs.md`, `docs/specs/terrain.md`, the reports in `docs/briefs/reports/`, then `towns/brasov/` and `pipeline/pipeline/`.

## Tasks

1. **Centre**: find Piața Mare in the pinned Romania PBF (a named `place=square` or pedestrian area). Use its centroid as the centre. Do not use a coordinate from memory. Report the OSM id and the coordinate.
2. **`towns/sibiu/town.yaml`**: same shape as Brașov. `eubucco_region: RO12`. No landmarks file.
3. **Build** the release into `viewer/public/towns/sibiu/`. The terrain tile for Sibiu can differ from the tile for Brașov: fetch and pin what the terrain spec needs (small).
4. **Engine changes**: if the build fails or gives a wrong result, fix the engine in the smallest way that keeps the Brașov output byte-identical (prove it with the sha256 of the Brașov `scene.glb` before and after). Log each change: file, lines, reason, minutes spent.
5. **Compare** Sibiu with Brașov in one table: buildings, height methods, EUBUCCO match rate, roof shapes, fallbacks, solver failures, GLB bytes, triangles, build time, buried walls.
6. **Previews**: four views and two zooms. Look at them (Read tool). List what looks wrong and is specific to Sibiu (terraces between the upper and the lower town, the dormers called "the eyes of Sibiu" are absent, large church blocks).
7. **Viewer**: in `viewer/`, run `pnpm install` and `TOWN=sibiu pnpm shots`. Look at the images. Do not change viewer code; report what a second town needs from the viewer (for example a town switch).

## Constraints

- The internal disk has about 550 MB free. Before any `uv` command, export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-05` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`. Temp files go under `/Volumes/geana/NAS-devbox/3d-cities/work/`.
- No Google data. No new source beyond the pinned ones and the terrain window.
- Do not change `docs/specs/`. If Sibiu needs a contract or spec change, report it.

## Done when

Sibiu builds and loads in the viewer, the Brașov output is unchanged, all tests pass, and the report has the comparison table and the list of engine changes with time spent.

## Report

Commit in small chunks. End with `docs/briefs/reports/05-sibiu.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
