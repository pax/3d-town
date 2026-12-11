# Brief 13 — Far-zoom detail levels, roads in the overview, robust viewer checks

**For:** Sonnet. **Folder:** `pipeline/` (overview export only), `viewer/`. **Do not push.**

## Goal

The 2.5 km Brașov scene loads all 25 tiles at far zoom (654,000 triangles, 8.4 MB gzip). Make the far view cheap, and make the first view complete.

## Read first

`CLAUDE.md`, `docs/specs/scene-contract.md` (section *Schema 2*), `docs/briefs/reports/09-brasov-wide.md`, `docs/briefs/reports/12-landmarks-wide.md`, then `viewer/src/` and the overview code in `pipeline/pipeline/`.

## Tasks

1. **Detail levels**: the viewer loads and shows a tile only when the camera is close enough for the detail to matter; farther away it shows the overview for that tile. Unload (dispose geometry) tiles that are far and out of view, with a memory budget. State the rule and its numbers. Selection by link must still load the tile of the selected building.
2. **Overview quality**: add main roads and water to the overview, and landmark silhouettes (the eight landmark models are small: keep them in the overview at full detail, so that the skyline is right from afar). Improve the overview terrain if the size allows. Budget: the first view stays at most 3 MB gzip.
3. **Pitched roofs in the overview** only if the budget allows; otherwise flat volumes with the roof colour. Measure and decide.
4. **Viewer checks**: replace fixed waits in `viewer/scripts/e2e.mjs` by waits on a condition (frame counter, state change), so that the suite passes on the wide scene under software GL. `TOWN=brasov pnpm e2e` must pass three times in a row.
5. **Measure** before and after: triangles and draw calls at home zoom and at far zoom, bytes loaded for a far view, orbit frame time, memory after a pan across the town and back.

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/lod-13/`.
- Another agent changes `pipeline/pipeline/heights.py` and `features.py` in parallel. Do not touch those files. Tile contents (buildings, roofs) must not change; only the overview changes. Prove it with tile hashes before and after.
- Schema 1 releases (Sibiu, fixtures) still load. Contract changes: propose them in the report and implement them.
- Look at the screenshots (Read tool): far, home, and the transition while zooming. A visible pop is acceptable; a hole or a doubled building is not.
- Stop your background processes before you report.

## Report

Commit in small chunks. End with `docs/briefs/reports/13-wide-lod.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md`, `docs/activity-log.md` or `docs/specs/`.
