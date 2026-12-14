# Brief 24 — Engine: sea, rails, bridges, and the faults that five new towns showed

**For:** Sonnet. **Folder:** `pipeline/`, `viewer/`, `towns/`. **Do not push.**

## Read first

`CLAUDE.md`, `docs/briefs/reports/23-five-towns-bare.md` (the engine problems, with files and functions), `docs/specs/scene-contract.md`, `docs/specs/terrain.md`, `pipeline/pipeline/features.py`, `build.py`, `scene.py`, `tiled.py`, `docs/briefs/reports/14-height-transfer.md` (Oradea river and bridges).

## Rules to build (the overseer's design; record a deviation with its reason)

1. **Sea.** OSM maps the sea as `natural=coastline` lines with land on the left of the way direction. In the scene box, cut the box with the coastline ways and keep the pieces on the right side as sea. Draw the sea in the `water` layer as one flat surface at the sea level of the terrain model (measure it; say what GEDTM30 holds over the sea). The terrain under the sea must not show through or stand above it. Piers, breakwaters and quays (`man_made=pier|breakwater|groyne|quay`) stand on the sea as low grey volumes or strips. A scene with no coastline way must give identical bytes.
2. **Rails.** `railway=rail|light_rail|narrow_gauge` (not tunnel, not abandoned): a ballast strip 3.0 m wide for each track, in a new `rails` layer, draped like roads. `railway=tram`: two thin dark lines or one 1.4 m strip on the road, visible at home zoom, not louder than the road. `landuse=railway`: a quiet ground tone. All colours in the palette.
3. **Bridges.** A way with `bridge=*` (roads and rails): a deck from the terrain height at one end to the terrain height at the other end, straight in between, 0.6 m thick, with side faces, at least 1.5 m above the water or ground at mid-span where the terrain allows. Water and banks pass below. No piers. The road surface outside the bridge meets the deck without a step.
4. **Parent building with parts.** When `building:part` pieces cover a building, the parent leaves the scene and `buildings.json`, so a landmark override keyed by the parent id finds nothing, and a click shows a part id. Keep one record for the parent: the parts are drawn, and all of them carry the parent's `fid`. Say what changes for Brașov and Sibiu (they have parts too) and show before and after.
5. **Small towers.** `man_made=lighthouse|tower|chimney` and `tower:type=*` outlines between 2 m² and the 8 m² minimum piece: keep them, with the tower roof shape and the tagged or default height (state the default).
6. **EUBUCCO-only footprints** (`eubucco_fill`): square the jagged machine outline (simplify with a tolerance of about 1.5 m and snap near-right angles) before drawing; keep the flat roof. Show Ploiești and Iași before and after.
7. **Viewer checks:** `chooseBuilding` must pick a building without a neighbour inside 10 m of its centroid, so that the click check is stable (Timișoara failed).
8. **Tiled build summary:** print the centre in both frames, and fix or document the y-sign of `centroid` against the viewer `c=` parameter, so that shots land where intended.

## Acceptance

- Constanța shows the sea, the port piers and the beach edge; shots from four bearings. Oradea, Cluj and Timișoara show bridges with water below; Iași and Timișoara show tram lines; Constanța and Ploiești show rails.
- Brașov, Sibiu, Sighișoara: say exactly which files change and why (rails and bridges exist there too). No change is allowed in a tile that has no rail, bridge, coastline, small tower or parted building: prove it for three such tiles.
- Budgets hold: first view at most 3 MB gzip, whole scene at most 12 MB gzip.
- Tests for each rule, on small synthetic inputs. Full suite clean in the last run. Viewer unit tests; e2e for all nine towns and the two fixtures.
- Look at the shots (Read tool) and say plainly what still looks wrong.

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command, and `PYTHONPATH=<your worktree>/pipeline`. Never run `uv add`, `uv remove` or `uv lock`. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/engine-24/`.
- Do not change `docs/specs/`; write the contract and spec text in the report. No Google data. No new downloads.
- Commit after each rule. Stop your background processes before you report.

## Report

End with `docs/briefs/reports/24-engine-sea-rail-bridges.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, old and new statistics for each town, test results verbatim, shot paths. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
