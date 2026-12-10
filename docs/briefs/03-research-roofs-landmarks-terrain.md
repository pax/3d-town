# Brief 03 — Research and specs: roofs, landmarks, terrain

**For:** Opus. **Folder:** `docs/specs/` (new files only). **Branch:** your worktree branch. **Do not push.**

## Goal

Three specs that a Sonnet agent can implement without more research. The pipeline (brief 01) builds a first version with simple gables and a 30 m terrain grid in parallel. Your specs drive the second version.

## Read first

`CLAUDE.md`, `docs/pilot-decision.md`, `docs/height-sources.md`, `docs/specs/scene-contract.md`, `docs/briefs/01-pipeline.md`, and the sections *A data stack that can travel* and *Make incomplete data look like the town* of `docs/romanian-town-maps.md`.

## Rules

- Verify each fact against a source that you fetched in this session. Give the URL. Mark each value as **measured**, **published** or **assumed**.
- No Google-derived geometry or measurements (Maps, Earth, Street View). Photos on Wikimedia Commons, Wikipedia, OSM, official and heritage documents are allowed as evidence; state the licence when you take numbers from them.
- Downloads go to `/Volumes/geana/NAS-devbox/3d-cities/research/`. Keep them under 5 GB. No paid APIs.
- You can fetch the live OSM data for the square (`https://api.openstreetmap.org/api/0.6/map?bbox=25.584,45.638,25.594,45.645`, one request) to inspect footprints, relations, `building:part` and `roof:*` tags.
- Do not write pipeline code. Small throwaway scripts for measurement are fine; keep them out of git.

## Spec A — `docs/specs/roofs.md`

Question: how does the pipeline produce roofs that make the old town of Brașov recognisable, on irregular medieval plots with courtyards?

- Measure the real footprints of the square: count, share that is near-rectangular, share with holes, share of multipolygon relations, shared-wall rows, existing `roof:*` tags.
- Compare the options: gable on the long axis, straight skeleton (name a maintained Python library that installs with `uv` on macOS arm64 and Python 3.12, and prove it by an install and a run on 20 real footprints), hipped cap, and row-house rules (ridge parallel to the street for a row with shared walls).
- Decide one algorithm with a fallback chain and exact parameters: pitch by building type (Transylvanian Saxon town houses are steep), eave height from total height, treatment of courtyards, of towers and of flat modern buildings.
- Define acceptance checks that a script can run (no roof above `height_m`, no open mesh, failure rate of the solver below a stated limit).

## Spec B — `docs/specs/landmarks.md`

Parametric models, written in code, for **Casa Sfatului** and **Biserica Neagră**. Each model replaces the generated volume and carries the label "Illustrative model".

- For each landmark: the OSM objects (ids, parts), the footprint dimensions measured from OSM, published heights (tower, nave ridge, eave) with sources, and a decomposition into primitives (boxes, prisms, pyramids, buttresses, spire) with dimensions in metres relative to the OSM footprint and its orientation.
- State what a visitor must recognise from each of the four sides, and which details to omit.
- Add a short list for the next three landmarks (Turnul Alb, Turnul Negru, Poarta Ecaterinei) with coordinates and whether each is inside the 500 m square around lon 25.5890, lat 45.6420.

## Spec C — `docs/specs/terrain.md`

Question: is there terrain better than Copernicus GLO-30 that the project can download now and redistribute as a derived mesh?

- Check the ANCPI terrain download service (`https://geoportal.ancpi.ro/hosted_services/rest/services/Descarcare/MNT_tiles/MapServer`) and any ANCPI LiDAR product for Brașov and Sibiu: does a tile exist, at which resolution, can a script download it, and under which terms. Check also EU-DEM/other open options at 10 m or better. Report what you could not reach.
- If a better open source exists, give the exact download recipe and the licence line. If not, specify how to treat GLO-30 for a 500 m scene (smoothing, interpolation, vertical exaggeration yes or no) and how to pin streets and building bases to it.

## Report

Commit each spec. End with `docs/briefs/reports/03-research.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, plus the decisions that need the owner. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
