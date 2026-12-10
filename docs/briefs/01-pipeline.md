# Brief 01 — Build pipeline for the Brașov square

**For:** Sonnet. **Folder:** `pipeline/`, `towns/`. **Branch:** your worktree branch. **Do not push.**

## Goal

One command builds a real, georeferenced 3D scene of the 500 × 500 m square around Piața Sfatului, Brașov.
The output obeys `docs/specs/scene-contract.md`. A second town needs only a new `town.yaml`.

## Read first

`CLAUDE.md`, `docs/pilot-decision.md`, `docs/height-sources.md` (sections *Method* and *Rules for the demo*), `docs/specs/scene-contract.md`, `scripts/audit_heights.py` (the match rule to reuse).

## Constraints

- Python 3.12 through `uv` (`pipeline/pyproject.toml`). The system Python is 3.15 and lacks wheels. Do not install system packages.
- Put all downloads in `/Volumes/geana/NAS-devbox/3d-cities/sources/`. The limit is 30 GB in total; you need less than 1 GB. Record each file in `SOURCES.json` (URL, date, sha256, licence).
- Do not use Google data. Use only the sources below. If you need another source, stop and report.
- Do not change `docs/specs/`, `docs/*.md` or `scripts/`. If the contract blocks you, stop and report the problem.
- Add a `--debug` flag with verbose logging.

## Sources

| Need | Source |
|---|---|
| OSM | `https://download.geofabrik.de/europe/romania-latest.osm.pbf` (190 MB). Cut the crop with `osmium extract` (installed). Include relations. |
| Heights | `https://s3.eubucco.com/eubucco/v0.2/buildings/parquet/nuts_id=RO12/RO12.parquet` |
| Terrain | Copernicus GLO-30: `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N45_00_E025_00_DEM/Copernicus_DSM_COG_10_N45_00_E025_00_DEM.tif`. It is a surface model: smooth it, so that roofs do not make bumps. |

## Steps

1. `towns/brasov/town.yaml` as in the contract.
2. **Fetch**: download and pin the sources. Skip a file that exists with the same sha256.
3. **Features**: read buildings (ways and multipolygon relations, with holes), `building:part`, roads, squares and pedestrian areas, water, green areas, trees. Project to EPSG:3844 and subtract the origin. Repair invalid rings. Assign a building to the detailed square or to the buffer ring by its representative point.
4. **Heights**: apply the priority chain of the contract. Reuse the EUBUCCO match rule (IoU ≥ 0.65, unique in both directions). Store the provenance. Parse units in `height` tags.
5. **Terrain**: a regular grid mesh over square + buffer, bilinear from the smoothed DEM. Set each building base at the lowest terrain value under its footprint.
6. **Roofs (v1)**: `roof:shape` from OSM when present. Otherwise a gable along the long axis of the minimum rotated rectangle, for near-rectangular footprints. Otherwise a hipped or pyramidal cap with a low pitch. Flat for footprints over 1,500 m² without a tag. Fit the roof inside `height_m`: the EUBUCCO value is the total height. A later brief replaces this step with a better solver, so keep the roof code in one module with one entry function.
7. **Export**: `scene.glb`, `buildings.json`, `manifest.json` to `viewer/public/towns/brasov/`. Use the layer names, `_FEATURE_ID` and vertex colours of the contract. Palette: warm plaster walls with small variation by `fid`, clay-red roofs with variation by `fid`, grey context volumes, pale stone squares, muted green.
8. **Fixture**: a `--fixture` option writes a tiny synthetic release (about 6 buildings on a slope) to `viewer/public/towns/fixture/`. Commit that output. Do this step first: the viewer team waits for it.
9. **Checks**: `pytest` tests for the height chain, the roof fit (ridge ≤ `height_m`), stable `fid` over two builds, and GLB validity (reload the file, check node names and the attribute). Print a build summary: counts by `height_method`, by `roof_shape`, GLB bytes.
10. **Preview**: render four PNG views (bearings 30°, 120°, 210°, 300°, oblique) of the GLB to `pipeline/out/preview/` with an offscreen renderer or matplotlib. Look at them yourself. Fix floating buildings, buried buildings, inverted faces and missing courtyards before you report.

## Done when

- `uv run python -m pipeline build towns/brasov/town.yaml` finishes from pinned inputs and writes a valid release.
- All tests pass.
- The report gives: the build summary, the GLB size, the count by `height_method`, the problems you saw in the previews, and what you assumed without a measurement.

## Report

Commit in small chunks. End with a file `docs/briefs/reports/01-pipeline.md` (commit it) with **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md` or `docs/activity-log.md`: the overseer merges your report into them, to avoid conflicts between parallel branches.
