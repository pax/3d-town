# Brief 40 — Reproduction guide, worldwide (first version)

**For:** Opus. **Folder:** `docs/guide/` (new), one report in `docs/briefs/reports/40-reproduction-guide.md`. **No code changes.** The external disk is not mounted: do not build a town, do not download data sets.

## Goal

A reader outside the project takes the repository from a clean machine to a built town, in any country. The owner asked for this (backlog, "Reproduction guide").

## Read first

`CLAUDE.md`, `docs/backlog.md` (the guide line and *Verified limits*), `docs/data-sources.md`, `docs/height-sources.md`, `docs/specs/scene-contract.md`, `docs/deploy.md`, `towns/brasov/town.yaml`, `towns/sibiu/town.yaml`, `pipeline/pipeline/__main__.py`, `fetch.py`, `features.py`, `heights.py`, `terrain.py`, `aerial.py`, `pipeline/sources.lock.json`.

## Deliverables

1. `docs/guide/README.md`: requirements (Python 3.12 with `uv`, Node with `pnpm`, disk space measured from `sources.lock.json`); the steps from clone to a town in the viewer; how to add a town (`town.yaml`, `index.json`, optional overrides); how to check a build (tests, screenshots, two-build byte check); how to publish (`docs/deploy.md`). Use paths and variables that are not the owner's: no host name, no user name, no `/Volumes/...` path except as an example that the text marks as local.
2. `docs/guide/sources-worldwide.md`: for each input (footprints, heights, terrain, aerial image), what the pipeline uses in Romania and what replaces it in the rest of the EU and outside Europe. For each alternative: coverage, licence, attribution text, known limits, and the format difference that the pipeline must handle. Candidates named in the backlog: Geofabrik extracts, EUBUCCO, 3D-GloBFP, Overture, Microsoft and Google open building data, GEDTM30, Copernicus GLO-30. Check each licence and coverage claim at its primary source (web search allowed, tens of requests at most). Mark each claim as checked (with the URL and date) or as not checked. Google Open Buildings: state its licence as published; do not recommend a use that the project rules forbid (`CLAUDE.md`, "Google").
3. `docs/guide/porting-gaps.md`: what in the code stops a town outside Romania today. Read the code; give file and function for each gap. Expected gaps: the projection (Stereo 70, EPSG:3844, and EPSG:3035 in matching), the EUBUCCO region file, the MApN aerial service, Romanian defaults in roofs or text, the pinned Romania PBF. For each gap: the smallest change, as a proposal for a later Sonnet brief (for example a `crs` setting in `town.yaml`). Do not make the change.

## Rules

- Simplified Technical English. Short sentences. The reader does not know this project.
- A step that you did not run is marked "not run". The pipeline cannot run now (sources are on the unmounted disk); the viewer commands and `uv run pytest -q` with a local environment can.
- Do not edit the backlog or the activity log; put proposed lines in the report.
- Commit in small chunks on your branch. Do not push.
