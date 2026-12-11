# Brief 19 — Independent height checks: landmark scans and the Urban Atlas raster

**For:** Sonnet. **Output:** a report and two measuring scripts. **No change to pipeline code, specs or town files. Do not push.**

## Goal

Two new sources arrived on 2026-12-11. Use them to measure how wrong our heights are.

1. **Landmarks.** `/Volumes/geana/NAS-devbox/3d-cities/sources/inp-scans/` holds ten photogrammetry scans (GLB, CC BY 4.0, heritage institute) of the Brașov landmarks; see its `README.md`. For each, compare the scan with our parametric model.
2. **Ordinary buildings.** `/Volumes/geana/NAS-devbox/3d-cities/sources/urban-atlas-bbh-2021/` holds the Copernicus Urban Atlas Building Block Height 2021 rasters (10 m) for Brașov, Sibiu and Oradea. Compare them with the heights in our releases, by height method.

## Read first

`CLAUDE.md`, `docs/data-sources.md` (the Urban Atlas entry in section 5 and the INP entry in 5.6), `docs/specs/landmarks.md` (sections 1 to 16 for the values in use, section 15.2 on scale), `towns/brasov/overrides/landmarks.yaml`, `docs/specs/scene-contract.md` (`buildings.json` fields), `docs/briefs/reports/17-landmark-specs-3.md` (how the Opus agent scaled two scans to OSM outlines).

## Task A — landmark scans

- A scan has no reliable scale or orientation. Fit each one to the OSM outline of its building (pinned PBF in `/Volumes/geana/NAS-devbox/3d-cities/sources/`): find the up axis, take the footprint of the scan at a low slice, fit scale and rotation to the outline, and report the fit error. Cross-check the scale with one published dimension where the spec gives one.
- Measure for each landmark: top height, main eave and ridge heights, tower plan sizes and positions, each as scan value, spec value, difference. For Bastionul Țesătorilor: the plan position of each corner tower and the wall top along the ring (this settles the open tower corners). For the town wall near the bastion and Turnul Alb, if the scan includes wall stubs: wall height and thickness.
- State the uncertainty of each scan value (scale fit, ground level choice).
- Write the proposed new values as a YAML fragment in the report. Do not edit `landmarks.yaml`.

## Task B — Urban Atlas raster against our heights

- Read the product's documentation inside the zip first: what a pixel value means (height above ground of what, which year, nodata, units). Quote it.
- Releases: build them or use the ones in `viewer/public/towns/` of the main checkout at `/Users/pax/xdev/l/3d-town` (read only). Footprints: recompute from the pipeline, or from the pinned sources with the pipeline's own functions.
- For each building with at least 3 raster pixels mostly inside its footprint: a robust raster height (say which statistic and why: the raster mixes roof, courtyard and street). Compare with our `height_m`, split by `height_method` and by footprint size class. Report n, median difference, median absolute difference, 90th percentile, and a scatter plot per town.
- Answer plainly: is the EUBUCCO estimate biased, and by how much? Is the `default` height worse or better than the raster? For Oradea: would the raster be a better source than the default for the 331 default buildings, and what rule would you propose (with its measured error on buildings where a one-to-one EUBUCCO match exists)?
- Check the roof question: the pipeline treats the EUBUCCO height as the ridge. Does the raster support ridge or eave?

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command. Never run `uv add`, `uv remove` or `uv lock`. If a library is missing (for example `trimesh`), use `uv run --with <package>`; do not change the project files.
- Another agent builds towns in a worktree. Do not run a pipeline build that writes into `/Users/pax/xdev/l/3d-town/viewer/public/towns/`. Build into `/Volumes/geana/NAS-devbox/3d-cities/work/checks-19/` if you need a build.
- Work files and plots under `/Volumes/geana/NAS-devbox/3d-cities/work/checks-19/`. Scripts go to `scripts/check_landmark_scans.py` and `scripts/check_urban_atlas.py`; JSON results to `docs/evidence/`.
- No Google data. No downloads beyond Python packages.
- Look at your plots and at one rendered overlay per landmark (scan outline over OSM outline) with the Read tool before you report.

## Report

Commit on your branch. End with `docs/briefs/reports/19-height-checks.md`: **Done / Hard / Decided / Measured / Assumed / Open**, the table of landmark differences, the table by height method for each town, the proposed YAML values, and the proposed rule for Oradea. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
