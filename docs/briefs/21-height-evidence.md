# Brief 21 — Height evidence: a second estimate, OSM floor counts, and a calibration sheet

**For:** Sonnet. **Output:** a report, scripts, evidence JSON and one calibration sheet. **No change to pipeline code, specs or town files. Do not push.**

## Why

Brief 19 found that the EUBUCCO v0.2 heights, which carry almost every building, are probably too high and follow footprint area more than real height. The evidence was one unvalidated 10 m raster. The owner decided (2026-12-15): keep the heights for now, get more evidence, and calibrate Brașov on real floor counts. This brief gathers the evidence that needs no fieldwork, and prepares the fieldwork sheet.

## Read first

`CLAUDE.md`, `docs/briefs/reports/19-height-checks.md`, `docs/data-sources.md` (the 3D-GloBFP and EUBUCCO entries in section 5), `docs/height-sources.md`, `docs/specs/scene-contract.md` (`buildings.json`), `pipeline/pipeline/heights.py`, `scripts/check_urban_atlas.py`.

## Tasks

1. **3D-GloBFP.** Download the archive that holds Romania (1.47 GB, Zenodo; the link is in `docs/data-sources.md`) to `/Volumes/geana/NAS-devbox/3d-cities/sources/3d-globfp/`. Record URL, size, sha256, licence and credit in a `README.md` there. Crop to the four scenes (Brașov, Sibiu, Oradea, Sighișoara). Read its documentation: what the height means (roof top, mean, eave?), the year, the method, and whether it shares inputs with EUBUCCO.
2. **Three-way comparison** for each town, on buildings matched to our footprints (state the match rule): our `height_m` by `height_method`, 3D-GloBFP, and the Urban Atlas raster (reuse brief 19). Report n, median difference, median absolute difference, 90th percentile, rank correlations with each other and with footprint area. Plots.
3. **OSM floor counts as partial ground truth.** In the pinned Romania PBF, find every building in the four towns' wider area (use a window of about 10 km, not only the scene) that has `building:levels` (and `roof:levels`, `height` where present) AND a one-to-one EUBUCCO match. Compare the EUBUCCO height with `levels × 3.0 m + roof allowance` (state the allowance and test 2.8, 3.0, 3.2 m per level). Report by town and by level count. Say how trustworthy the tags look (round numbers, one mapper, default values).
4. **Plain conclusion**, with the limits: is EUBUCCO biased in each town, by how much, and does the bias depend on footprint area or on height? Propose a correction rule only if at least two sources agree; give its measured error. Do not apply it.
5. **Calibration sheet for Brașov.** Choose 40 buildings for the owner to check on site or from their own photos: spread over footprint size classes, EUBUCCO height classes and districts (old town, Șchei, the new centre), visible from a public street, no landmarks. Write `docs/calibration/brasov-floor-counts.csv` with: fid, OSM id, street address or nearest street name (from OSM), lon, lat, footprint area, our height, height method, a viewer link (`http://localhost:5173/#t=brasov&s=way/<id>` form as the contract defines it), an OpenStreetMap link, and empty columns `floors_full`, `attic_yes_no`, `ground_floor_tall_yes_no`, `note`. Add a short `docs/calibration/README.md` in Simplified Technical English that tells the owner how to fill it (one instruction per sentence) and how the result will be used. Also write the script that will fit the correction from a filled sheet (`scripts/fit_calibration.py`), tested on a synthetic filled sheet.

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command, and `PYTHONPATH=<your worktree>/pipeline` so that you import your own copy of the pipeline. Never run `uv add`, `uv remove` or `uv lock`; use `uv run --with <package>` for extras.
- Do not run a pipeline build that writes into `/Users/pax/xdev/l/3d-town/viewer/public/towns/`. Read the releases there (copy them to your work folder first).
- Work files and plots under `/Volumes/geana/NAS-devbox/3d-cities/work/evidence-21/`. Scripts in `scripts/`, JSON in `docs/evidence/`.
- The download is the only large one allowed. No Google data. No street-level imagery services.
- Look at your plots (Read tool) before you report. State what each comparison can and cannot show; no source here is ground truth except, partly, the floor tags.

## Report

Commit on your branch. End with `docs/briefs/reports/21-height-evidence.md`: **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
