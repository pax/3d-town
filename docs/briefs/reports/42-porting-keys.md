# Report 42: porting keys

Date: 16 December 2026. Sonnet. Brief: `docs/briefs/42-porting-keys.md`.

## Done

- Gap 1 `crs`, gap 2 `osm.url`, gap 3 `heights.source` (steps 1 to 3), gap 4 GLO-30 mosaic, gap 9 `sea.level_m`, gap 10 deploy check, gap 12 e2e menu step. Details in `docs/guide/porting-gaps.md`.
- Extra key `sources_lock` (see Choices).
- Tests: `pipeline/tests/test_porting.py` (9 tests: one per key, the mosaic, a full build of a synthetic town with a UTM `crs`, the defaults).

## Byte check

Baseline: nine towns built from a copy of the code before any change (`work/porting-42/base`). After: built from the final code (`work/porting-42/after`). Every file is identical, `built` line of `manifest.json` excepted: sibiu 3 files, oradea 3, sighisoara 12, cluj 12, constanta 12, iasi 12, timisoara 12, ploiesti 12, brasov 28.

## Test town

Luxembourg, old town, centre lon 6.1299, lat 49.6112. `crs EPSG:32632`, `osm.url` Geofabrik `europe/luxembourg-latest.osm.pbf` (48,163,925 bytes), `heights: none`, `terrain: glo30`, 500 m, one file, buffer 150 m. 831 buildings (528 detailed, 303 context): 252 OSM floor counts, 14 OSM heights, 565 default. Pins in `pipeline/sources.lock.luxembourg.json`. Release in `work/porting-42/lux` (not in git, not in `index.json`). Build time 129 s (with the downloads). T7 99.2 %.

Screenshots: `/Volumes/geana/NAS-devbox/3d-cities/work/porting-42/shots/luxembourg-overview.png` and `luxembourg-close.png`. Overview: the old town with red-tile pitched roofs in the centre, grey flat-roofed context blocks around it, plazas, trees, a river in the valley on two sides, ground that falls to the river, no floating or buried volumes that I could see. Close view with the height-source overlay: red (default) for most buildings, teal (floor count) for the rest, a few blue; the legend shows 14 / 252 / 565 and the credit line shows OpenStreetMap and Copernicus DEM (no EUBUCCO). No console errors.

## Tests

`uv run pytest -q`: 501 passed, 30 skipped. `pnpm test`: 55 passed. `pnpm build`: ok. `pnpm e2e`: fixture ALL PASSED; brasov 93 PASS, ALL PASSED; luxembourg 88 PASS, ALL PASSED.

## Proposed text for `docs/specs/scene-contract.md`

Coordinates: "The metric grid is `town.yaml` `crs` (default EPSG:3844, Stereo 70). `manifest.origin.crs` names it. `origin.east` and `origin.north` are in that grid. The EUBUCCO match runs in EPSG:3035 for every town."

Manifest sources: "A release lists a source only when the build used it. EUBUCCO is absent when `town.yaml` has `heights: {source: none}`; then no `height_method` starts with `eubucco`. The OpenStreetMap entry names the extract of `osm.url`. The GLO-30 entry lists every tile that the build read."

town.yaml (if the spec lists keys): `crs`, `osm: {url}`, `heights: {source: eubucco | none}`, `sea: {level_m}`, `sources_lock`.

## Backlog and log lines (proposed)

- `[x]` Porting keys (`crs`, `osm.url`, `heights.source`, GLO-30 mosaic, `sea.level_m`, deploy check, e2e menu step). Brief 42.
- `[ ]` Test build outside Europe, a coastal town, and a real window across a whole-degree line.
- `[ ]` Gap 3 steps 4 to 6 (height adapters; EUBUCCO licence filter for Prague and Abruzzo rows).
- Log, 2026-12-16, Porting keys. Done: seven gaps; nine Romanian towns byte-identical; Luxembourg built (831 buildings). Hard: glo30 needed a pinned GEDTM30 window; pins landed in the Romanian lock. Decided: skip T1 without a GEDTM window; `sources_lock` key.

## Choices

- GLO-30 tile choice uses the same window as GEDTM30 (square + 150 m), so Romanian towns keep one tile. A missing tile (403 or 404) is skipped.
- Without a pinned GEDTM30 window, `glo30` skips test T1 (no second source to compare). Cost of the alternative: a GEDTM30 download for each new town, which the brief did not allow.
- `sources_lock` (not in the brief): the brief required separate pins; `fetch.LOCK` is a module variable, so `build_town` sets it for one build and restores it. Alternative: a global flag in `fetch`; worse for tests.
- `eubucco_fill` and `eubucco_transfer` with `heights: none` stop the build. The aerial stage stops with a `crs` other than EPSG:3844.
- The test town used UTM 32 N, as the brief asked. Luxembourg also has its own grid (EPSG:2169); not tried.

## Not done or not verified

- A window across a whole-degree line: tested on synthetic tiles only. Mixed pixel size of GLO-30 tiles north of 50 degrees: not checked (`merge` resamples to the first tile).
- `scripts/deploy.sh` was read and syntax-checked (`bash -n`), not run.
- The test `test_tiled.py` determinism did not fail in the full run.
- Spec, backlog and activity log not edited, as the brief says.
