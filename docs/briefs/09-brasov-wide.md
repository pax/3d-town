# Brief 09 — Brașov, wider area

**For:** Sonnet. **Folder:** `pipeline/`, `towns/brasov/`, `viewer/`. **Do not push.**

## Goal

The owner wants a wider and better Brașov (decision of 2026-12-11). Grow the detailed scene from 500 × 500 m to the historic centre: about 2 × 2 km around Piața Sfatului, from Tâmpa to the Warthe hill, with Șchei to the south-west and the new centre to the north-east. The 500 m scene must stay as fast as it is on a phone-sized budget.

## Read first

`CLAUDE.md`, `docs/specs/scene-contract.md`, `docs/specs/roofs.md`, `docs/specs/terrain.md`, `docs/briefs/reports/07-review-fixes-pipeline.md`, `docs/briefs/reports/08-review-fixes-viewer.md`, `docs/romanian-town-maps.md` (sections *From geographic files to a browser scene* and *What the team should measure*).

## Phase A — measure before you design

1. Build Brașov at `size_m` 1000, 1500 and 2000 (buffer 300), each into a work folder on the NAS, with no code change. Record for each: buildings, EUBUCCO match rate, solver calls, errors, timeouts, crashes, fallbacks, build time, raw and gzip bytes of each layer, triangles, burial statistics.
2. Load the 2000 m build in the viewer (`pnpm shots`, `pnpm e2e`). Record load time, draw calls, pick time, and the frame time of a scripted orbit.
3. Look at the previews and shots. List what breaks at this size: the forest of Tâmpa (a bare green slope?), large modern blocks, the railway, wide roads, missing trees.

## Phase B — make the wide scene good

Choose from the measurements. The targets: first view at most 3 MB gzip, the whole scene at most 12 MB gzip, a pick under 8 ms, no visible stall on rotate in the headless test.

- If one GLB meets the targets, keep one GLB.
- If not, split the detail into square tiles (500 m), with one coarse overview GLB that loads first. This needs contract v2: **write the proposed contract change in your report and implement it in both pipeline and viewer in the same branch**, with the old single-file release still loading (schema 1). Keep `fid` and OSM references stable across tiles. A building belongs to one tile by its representative point.
- Forest: Tâmpa and the Warthe hill are wooded. Draw `natural=wood` and `landuse=forest` as a darker green surface with instanced or merged low-cost trees at a fixed density and a fixed seed. Keep the tree triangles within a stated budget.
- Landmarks stay as they are. The towers in the wider area come in brief 11.
- Fix the duplicate OSM way (fids 100 and 101: one way listed as context and as building).

## Constraints

- Data and Python environments on the NAS: export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command. Work folders under `/Volumes/geana/NAS-devbox/3d-cities/work/`.
- The Sibiu build must still work and its bytes must not change, unless the change is intended (say which).
- No Google data. No new source beyond the pinned ones and a larger terrain window.
- All tests green. Add tests for what you add (tile assignment, stable ids across tiles, the forest budget).
- Look at your screenshots (Read tool) from four bearings, at home zoom and zoomed into three places: Piața Sfatului, Șchei, the foot of Tâmpa.

## Done when

`towns/brasov/town.yaml` builds the wide scene, the viewer loads it within the targets (or the report says by how much it misses and why), and the 500 m view around the square looks at least as good as before.

## Report

Commit in small chunks. End with `docs/briefs/reports/09-brasov-wide.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, with the Phase A table. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
