# Brief 14 — Height transfer by area, EUBUCCO-only footprints, Oradea

**For:** Sonnet. **Folder:** `pipeline/`, `towns/oradea/`. **Do not push.**

## Goal

Unblock the towns where the one-to-one EUBUCCO match fails or where OSM lacks outlines (`docs/data-sources.md` section 2). Then build Oradea, the hard case of the pilot.

## Read first

`CLAUDE.md`, `docs/data-sources.md` (sections 1, 2, 4 and the EUBUCCO entry), `docs/height-sources.md` (the Oradea paragraph and *Rules for the demo*), `docs/specs/scene-contract.md`, `docs/reviews/2026-12-10-opus-review.md` (F11), `scripts/coverage_matrix.py`, then `pipeline/pipeline/heights.py` and `features.py`.

## Tasks

1. **Area-weighted transfer**: a new `height_method`, `eubucco_area`, after `eubucco_estimate` and before `default` in the priority chain. An OSM outline with no better height takes the area-weighted mean of the EUBUCCO heights that overlap it, when EUBUCCO polygons cover at least half of its area. Do not take a height across a courtyard or from a neighbour: only the overlap inside the outline counts. Store the provenance: the EUBUCCO ids, the covered share, the spread of the contributing heights.
2. **EUBUCCO-only footprints**: a `town.yaml` switch `eubucco_fill: true`. A EUBUCCO building that overlaps no OSM building (stated threshold) enters the scene with `kind: building`, an `osm` value of `null`, a `source` field that names EUBUCCO and its id, and a simple roof rule (these outlines are rough machine outlines; say what you chose). Default off, so that Brașov and Sibiu do not change.
3. **Contract**: write the proposed text for the new method, its Romanian label and the new fields in your report. Add the label to the viewer (`viewer/src/labels.ts` and its test) with an overlay colour; touch no other viewer file.
4. **Validate before you trust it**: in Brașov and Sibiu, where one-to-one matches exist, compute the area-weighted height for the same buildings and report the difference to the one-to-one height (median, 90th percentile). This is the only accuracy evidence available.
5. **Oradea**: `towns/oradea/town.yaml`, 500 m, schema 1, centre from OSM (Piața Unirii; take it from the data), `eubucco_region: RO11` (pinned in `/Volumes/geana/NAS-devbox/3d-cities/sources/eubucco/`), terrain window as the terrain spec says. Build with and without the two new switches. Report the counts by `height_method`, the roof statistics, the solver failures, the river and the bridges (how they look), and add the town to `viewer/public/towns/index.json`.
6. Tests for both rules, including the courtyard case and a building split in two EUBUCCO polygons.

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/transfer-14/`.
- The Brașov and Sibiu bytes must not change with the default settings. Prove it with hashes (Brașov: `buildings.json` and three tile files).
- Another agent changes the overview export and `viewer/src/` in parallel. In the viewer, touch only `labels.ts`, its test and `towns/index.json`.
- No Google data. No new downloads beyond a terrain window.
- Look at the previews and the viewer shots of Oradea (Read tool).

## Report

Commit in small chunks. End with `docs/briefs/reports/14-height-transfer.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md`, `docs/activity-log.md` or `docs/specs/`.
