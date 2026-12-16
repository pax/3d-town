# Porting gaps: what stops a town outside Romania

First version · 15 December 2026 · Brief 40. Updated 16 December 2026 · Brief 42 (gaps 1, 2, 3, 4, 9, 10 and 12 done; test build run).

This file lists the places in the code that assume Romania. For each gap, it gives the file and the function, the effect, and the smallest change. Brief 42 made the changes for gaps 1, 2, 3 (steps 1 to 3), 4, 9, 10 and 12. The other gaps are still proposals. Each "Where" list shows the code of brief 40, before brief 42.

**How to read the labels.**

- **measured**: a command in this session gave the number. The command is next to it.
- **read**: we read the code. We did not run it on a town outside Romania.
- **assumed**: our judgement. We say why.

**Test status (brief 42, run on 16 December 2026).** One test town outside Romania was built: Luxembourg, old town (`towns/luxembourg/town.yaml`). It has `crs: EPSG:32632`, `osm.url` of the Luxembourg extract (48,163,925 bytes), `heights: {source: none}` and `terrain: {source: glo30}`. It built to a 500 m scene in one file (831 buildings; heights: 252 from OSM floor counts, 14 from OSM height tags, 565 default). The build found two more gaps, both fixed in brief 42:

- `terrain.source: glo30` needed a pinned GEDTM30 window for the T1 check. Without it, `load_terrain` stopped on `rasterio.open(None)`. Now the check is skipped and the GLO-30 window comes from the scene square.
- A build wrote its pins into the Romanian `pipeline/sources.lock.json`. Now `town.yaml` can name its own lock file (`sources_lock`; Luxembourg uses `pipeline/sources.lock.luxembourg.json`).

Not tested: a town outside Europe, a town with a coast (gap 9 is a key without a measurement), a window across a whole-degree line (gap 4 is tested on synthetic tiles only), and the viewer text in another language (gap 8).

**Rule for all proposals.** A new `town.yaml` key gets a default that gives the current behaviour. Then the nine Romanian towns build to the same bytes as before. Check this with the two-build byte check (`README.md`, section 6).

## Summary

| # | Gap | Blocks a build outside Romania? | Smallest change |
|---|---|---|---|
| 1 | Metric grid fixed to Stereo 70 (EPSG:3844) | Outside Europe: yes (distortion). In the EU: works with a scale error | `crs` key in `town.yaml` |
| 2 | OSM extract fixed to Romania | Yes | `osm.url` key in `town.yaml` |
| 3 | EUBUCCO is required | Outside the EU: yes | `heights.source` key; an adapter for other height files |
| 4 | Terrain reads one GLO-30 tile | Only near a whole-degree line (assumed) | Read a mosaic of the tiles that touch the window |
| 5 | Aerial stage reads one Romanian service | No (the stage is off by default) | Keep it off; later, service settings in `town.yaml` |
| 6 | Romanian names and a misspelled tag key in the roof rules | No (wrong roofs, not a failure) | Name prefixes and heritage keys in `town.yaml`; fix the key spelling |
| 7 | Height and roof defaults from a Brașov study | No | Optional `heights.level_m` and `heights.default_m` |
| 8 | Viewer text is Romanian | No | A strings table for each language |
| 9 | Sea level fixed at 0 m | Only for a coast where the terrain model has another sea level | `sea.level_m` key |
| 10 | Deploy check requires EUBUCCO | Yes, for `scripts/deploy.sh` | Require EUBUCCO only when a height uses it |
| 11 | Landmarks are Python code | No | None. The guide explains it |
| 12 | `pnpm e2e` fails on a clean machine | Yes, for the check | Fix the menu step of `viewer/scripts/e2e.mjs` |
| 13 | Data folder default is a local path of the project | No (set `TOWN3D_ROOT`) | None. The guide explains it |

## 1. The metric grid: Stereo 70 (EPSG:3844)

**Done (brief 42).** `town.yaml` `crs` (default `EPSG:3844`). `to_local_transformer`, `read_osm`, `load_terrain`, `_eubucco_fill` and the transformers in `build_town` take it. `manifest.origin.crs` and the text of `frame_note` and `_credits` carry it. The EUBUCCO match stays in EPSG:3035. The aerial stage stops the build when `crs` is not `EPSG:3844`. The fixtures keep 3844.

**Where (read).**

- `pipeline/pipeline/features.py`, `to_local_transformer`: `Transformer.from_crs(4326, 3844)`. Every footprint, road and point goes through it.
- `pipeline/pipeline/build.py`, `build_town`: the transformer `back` (3844 to 4326) for the crop box and the terrain window; the transformer `to3035` (3844 to 3035) for the EUBUCCO match.
- `pipeline/pipeline/build.py`, `_eubucco_fill`: the transformer from 3035 to 3844.
- `pipeline/pipeline/terrain.py`, `load_terrain`: `reproject(..., dst_crs="EPSG:3844")`.
- `pipeline/pipeline/export.py`, `write_release` and `write_tiled_release`: `"origin": {**origin, "crs": "EPSG:3844"}`.
- `pipeline/pipeline/aerial.py`, `window_bbox`, `_piece_url`, `fetch_town`, `Ortho`: the service is asked in EPSG:3844.
- `pipeline/pipeline/build.py`, `frame_note` and `_credits`: the text "Stereo 70" and "EPSG:3844".
- `docs/specs/scene-contract.md`, *Coordinates*: "EPSG:3844 (Stereo 70) for all towns".
- `pipeline/pipeline/fixture.py`: the fixtures also use 3844. Keep them as they are.

The viewer does not read `origin.crs` (read: no use in `viewer/src/`). The viewer needs no change.

**Effect (measured).** Stereo 70 is an oblique stereographic projection centred on Romania. It is defined everywhere, so a build outside Romania does not stop. But the scale error and the grid rotation grow with the distance. We computed them with `pyproj.Proj("EPSG:3844").get_factors(lon, lat)`:

| Place | Scale factor | Grid north against true north |
|---|---:|---:|
| Brașov | 0.99977 | 0.42° |
| Budapest | 1.00120 | −4.34° |
| Vienna | 1.00276 | −6.33° |
| Amsterdam | 1.01605 | −15.30° |
| Lisbon | 1.05331 | −23.43° |
| New York | 1.44339 | −77.68° |
| Sydney | 7.72818 | 30.97° |

- The scale factor applies to the footprints and the roads. It does not apply to the heights. In Amsterdam, a 20 m wide building becomes 20.3 m wide, and its height stays the same.
- The grid rotation turns the whole scene. The viewer compass then points to grid north, not to true north.
- So: in central Europe the error is small. In western Europe it is visible. Outside Europe the scene is wrong.

**Smallest change (proposal).**

1. Add a key `crs` to `town.yaml`, for example `crs: EPSG:32633` (UTM zone 33 N). The default is `EPSG:3844`.
2. Change `features.to_local_transformer` to take the CRS. All other places above take the CRS from the same config.
3. Write `cfg["crs"]` into `manifest.origin.crs`.
4. Change the text of `frame_note` and of the `_credits` "changes" lines to name the CRS of the town.
5. Update `docs/specs/scene-contract.md`, *Coordinates*, first.

For a new town, use the UTM zone of the centre: EPSG:326NN in the north, EPSG:327NN in the south, with NN = floor((lon + 180) / 6) + 1. A transverse Mercator projection has a scale factor between 0.9996 and about 1.001 inside its zone (from the definition of UTM). A town of 2.5 km does not see this error.

**The EUBUCCO match stays in EPSG:3035.** EUBUCCO stores its geometry and `bbox` in EPSG:3035 (`docs/data-sources.md`, section 5.1). EPSG:3035 is an equal-area grid for Europe, so the intersection over union is correct there. Keep it for EUBUCCO. Do not move the Romanian match to another CRS: a border case can change, and the Romanian bytes change. A height source outside Europe (gap 3) can match in the local CRS of the town.

## 2. The OSM extract: Romania only

**Done (brief 42).** `town.yaml` `osm: {url}`. `build_town` passes it to `fetch.ensure`; `_credits` takes the extract name from the URL (`romania-latest` for the default, so the Romanian manifests stay as they were). Run on Luxembourg.

**Where (read).**

- `pipeline/pipeline/fetch.py`: `OSM_URL = "https://download.geofabrik.de/europe/romania-latest.osm.pbf"`.
- `pipeline/pipeline/build.py`, `build_town`: `fetch.ensure(fetch.OSM_URL, ...)`.
- `pipeline/pipeline/build.py`, `_credits`: the text "Geofabrik romania-latest".

**Effect.** The build downloads the Romania file (335,114,886 bytes in `pipeline/sources.lock.json`) and crops it. A centre outside Romania gives an empty crop. The build then has no buildings.

Do not put another file under the name `romania-latest.osm.pbf`. The pin records the wrong source, and the credit line names Romania.

**Smallest change (proposal).**

1. Add a key `osm: {url: <Geofabrik .osm.pbf URL>}` to `town.yaml`. The default is the current Romania URL.
2. In `build_town`, call `fetch.ensure(cfg_url, ...)`.
3. In `_credits`, write the file name of the URL, not "romania-latest".

`fetch.ensure` already pins any file by its name and sha256. Two towns in one country share one file.

## 3. Building heights: EUBUCCO is required

**Done (brief 42), steps 1 to 3.** `town.yaml` `heights: {source: eubucco | none}`. With `none`, `build_town` reads no EUBUCCO file, `eubucco_region` is not required, `_credits` does not list EUBUCCO, and `eubucco_fill` or `eubucco_transfer` stop the build with a message. Run on Luxembourg. Steps 4 to 6 (an adapter for another height file, the licence filter, new method values) are not done.

**Where (read).**

- `pipeline/pipeline/build.py`, `build_town`: `cfg["eubucco_region"]` (a `KeyError` when the key is missing), then `fetch.ensure(fetch.EUBUCCO_URL.format(...))`, `load_eubucco`, `match_eubucco`. The EUBUCCO step always runs.
- `pipeline/pipeline/heights.py`, `load_eubucco`: reads the v0.2 columns `id`, `bbox`, `geometry`, `height`, `height_source`, `height_confidence_lower`, `height_confidence_upper`, with the `bbox` in EPSG:3035.
- `pipeline/pipeline/build.py`, `_credits`: always lists EUBUCCO.
- `viewer/src/labels.ts`: the labels of the methods `eubucco_estimate` and `eubucco_area` name EUBUCCO.

**Effect.**

- In the EU, Norway, Switzerland and the UK, the build works when `eubucco_region` holds the NUTS 2 code of the centre (for example `NL33`). We checked that a non-Romanian file answers (measured: HTTP 200 on `nuts_id=NL33/NL33.parquet`, 15 December 2026). Together with gap 1, the match then runs on footprints with a scale error. The intersection over union is a ratio, so a uniform scale error does not change it (assumed).
- Outside the EUBUCCO area, no file exists. The build stops.

**Smallest change (proposal).**

1. Add a key `heights: {source: eubucco | none}`. The default is `eubucco` when `eubucco_region` is set.
2. With `none`, skip the EUBUCCO fetch and the match. The chain then uses OSM heights, OSM levels and the defaults (`heights.assign_heights` already handles an empty match).
3. List in `_credits` only the sources that the build used.
4. Later brief: an adapter for another height file. `load_eubucco` returns a list of rows `{id, geom, height, source, interval}`. A reader for 3D-GloBFP, the Microsoft heights or Overture can return the same rows. The match then works without other changes. Read `sources-worldwide.md` for the limits of each source before you write an adapter. The project measured that 3D-GloBFP does not match OSM outlines well (`docs/backlog.md`, *Verified limits*).
5. **Licence filter.** EUBUCCO has two licence exceptions: rows with `geometry_source` `gov-czechia-prague` (CC BY-SA) and `gov-italy-abruzzo` (CC BY-NC) (published, <https://docs.eubucco.com/latest/license/>, checked 2026-12-15). `load_eubucco` does not read `geometry_source`, so a town in Prague or Abruzzo takes these rows. Romania has neither source. Proposal: read the column and drop these two sources, or stop the build when they occur.
6. Rename the method values only if the contract changes. A new source can use a new method value, for example `estimate_3dglobfp`. Change `docs/specs/scene-contract.md` first. The viewer `labels.ts` then needs a label.

## 4. Terrain: one GLO-30 tile

**Done (brief 42).** `fetch.dem_urls` lists every GLO-30 tile that touches the terrain window; `fetch.ensure_dem_tiles` pins them and leaves out a tile that does not exist (HTTP 403 or 404). `terrain.read_window` merges several tiles to one mosaic (`rasterio.merge`). The unit test uses synthetic tiles. A real window across a whole-degree line was **not run**. One assumption: tiles at 50 degrees north and beyond have fewer columns; `merge` then resamples to the first tile (not checked). The nine Romanian towns read one tile each and build to the same bytes.

**Where (read).**

- `pipeline/pipeline/fetch.py`, `dem_url`: one 1° × 1° tile, chosen from the centre.
- `pipeline/pipeline/build.py`, `build_town`: the build always fetches that tile. With `terrain: {source: gedtm30}`, the tile serves only for test T1 (the medians of GEDTM30 and GLO-30 must agree within 10 m).
- `pipeline/pipeline/terrain.py`, `load_terrain` and `read_window`: read the window from that one tile.

**Effect.**

- GEDTM30 v1.2 covers the land from about 65° S to 85° N (published, Zenodo record 18887460). GLO-30 covers the world, without ocean tiles (published, AWS registry). So the two sources work outside Romania.
- A scene that crosses a whole-degree line of latitude or longitude needs two or four tiles. The code reads one. We assume that the window is then cut at the tile edge: `load_terrain` stops with "the terrain grid reaches beyond the DEM window" (source `glo30`), or test T1 compares a part of the window (source `gedtm30`). **Not tested.** No Romanian town crosses such a line.
- A centre in a 1° cell without land has no GLO-30 tile. The download returns an error (assumed).

**Smallest change (proposal).** In `fetch`, return every tile that the window touches. In `load_terrain`, read them as one mosaic (`rasterio.merge.merge`). For one tile the result is the same, so the Romanian bytes stay the same (assumed; check it).

## 5. Aerial roof colour: one Romanian service

**Where (read).** `pipeline/pipeline/aerial.py`: `DATASET`, `SERVICE` (the MApN service `Ortofoto/RGBS42S70`), `LICENCE`, `CREDIT`, `PX_M`, and the functions `window_bbox`, `_piece_url`, `fetch_town` and `Ortho` (all in EPSG:3844). The roof families (`family`, `RED_A`, `BROWN_A`, `GREY_C`, `FAMILY_REF`) are tuned on Brașov and Timișoara images.

**Effect.** None for a build: the stage runs only with `aerial: {roof_colour: true}`. Without the key, a build does not read this module.

**Smallest change (proposal).** Keep the stage off outside Romania. A later brief can add `aerial: {service, crs, px_m, licence, credit}` for an ArcGIS `export` service of another country. The colour thresholds then need a new measurement, as in `docs/briefs/reports/36-aerial-1.md`.

## 6. Romanian names and tags in the roof rules

**Where (read).**

- `pipeline/pipeline/roofs.py`, `_classify`: `name.startswith("Turnul ")` makes a small building a tower.
- `pipeline/pipeline/roofs.py`, `_one`: `name.startswith("Bastionul ")` keeps a roof on a large round building.
- `pipeline/pipeline/roofs.py`: `HERITAGE_KEYS = {"historic", "heritage", "wikidata", "wikipedia", "ref:RO:LMI"}`.

**Defect found (measured, taginfo API, 15 December 2026).** OSM has **0** objects with the key `ref:RO:LMI` and **2,748** with `ref:RO:lmi` (526 nodes, 2,135 ways, 87 relations). `docs/data-sources.md` also names `ref:RO:lmi`. So the heritage key in `HERITAGE_KEYS` never matches. A building with only the LMI code does not keep the heritage rule today. The fix can change the roofs of Romanian towns. It needs its own brief and screenshots.

**Effect outside Romania.** No failure. A tower named "Tower of …" or "Torre …" does not get the tower rule from its name. It still gets the rule from `building=tower`, `man_made=tower` or `tower:type`.

**Smallest change (proposal).** Add `roofs: {tower_name_prefixes: [...], bastion_name_prefixes: [...], heritage_keys: [...]}` to `town.yaml`. The defaults are the current Romanian values. A town in another country lists its own prefixes and its own heritage key (for example a national monument reference).

## 7. Height and roof defaults

**Where (read).**

- `pipeline/pipeline/heights.py`: `LEVEL_M = 3.0`, `DEFAULT_M = 8.0`, `ROOF_ALLOWANCE = 3.0`. The source is the Brașov noise study (`docs/height-sources.md`).
- `pipeline/pipeline/facades.py`: `FLOOR_M = 2.8` for the window pattern.
- `pipeline/pipeline/scene.py`: `PALETTE`, the wall and roof tones. The tones fit Romanian towns (assumed).

**Effect.** No failure. Old towns with high floors, or towns with low floors, get heights that are too low or too high.

**Smallest change (proposal).** Optional keys `heights: {level_m, default_m}`. Keep the palette. A town with other roofs can use the aerial stage later (gap 5).

## 8. Viewer text in Romanian

**Where (read).**

- `viewer/index.html`: `<html lang="ro">`, the card, the legend and the help text.
- `viewer/src/labels.ts`: `METHODS`, `KINDS`, the dataset labels, the credit line "Conține date …", `PART_KIND`.
- `viewer/src/main.ts`: the card texts, for example "Clădire fără nume".
- `viewer/scripts/e2e.mjs`: checks Romanian text, for example `/încărca/`.
- `viewer/public/towns/index.json`: the fixture name "Scenă de probă".

**Effect.** No failure. A visitor who does not read Romanian cannot read the card or the credits.

**Smallest change (proposal).** Move every visible string to one table for each language in `labels.ts` (most strings are there already). Choose the language from a manifest key or from the browser language, with Romanian as the default. Keep the e2e checks for each language.

## 9. Sea level

**Done (brief 42).** `town.yaml` `sea: {level_m}` (default 0) goes to `sea.sea_y`. Tested on a number only; no coastal town outside Romania was built.

**Where (read).** `pipeline/pipeline/sea.py`: `SEA_LEVEL_M = 0.0`, used by `sea_y`. The value was measured on the Black Sea at Constanța in GEDTM30.

**Effect.** A coastal town where the terrain model gives another sea surface gets a sea that floats or sinks (assumed). No failure.

**Smallest change (proposal).** An optional key `sea: {level_m}`. Measure the median terrain over the sea for the new town first.

## 10. The deploy check requires EUBUCCO

**Done (brief 42).** `scripts/deploy.sh` requires EUBUCCO in the credits only when `stats.by_height_method` holds a `eubucco_*` method. Checked by reading the script and `bash -n`; `scripts/deploy.sh` was not run (it sends files).

**Where (read).** `scripts/deploy.sh`, the manifest check (about line 125): it requires the sources "OpenStreetMap", "EUBUCCO" and a terrain source (GEDTM30 or Copernicus).

**Effect.** A release without EUBUCCO cannot go through the deploy script.

**Smallest change (proposal).** Require EUBUCCO only when `stats.by_height_method` holds `eubucco_estimate` or `eubucco_area`.

## 11. Landmarks are Python code

**Where (read).** `pipeline/pipeline/landmarks.py`, `MODELS`: each landmark is a Python function. `towns/<id>/overrides/landmarks.yaml` gives its numbers. The key of the YAML entry (or its `model` value) names the function.

**Effect.** Not specific to Romania. A new landmark needs a spec, a function and a test. `README.md`, section 5.4, explains the steps.

**Smallest change.** None.

## 12. `pnpm e2e` fails on a clean machine

**Done (brief 42).** Cause: the town menu is still open at that step when no other town is built, and the second click on `#town-btn` closed it. `viewer/scripts/e2e.mjs` now clicks the button only when the menu is hidden. `TOWN=fixture pnpm e2e` on a tree with no built Romanian town: ALL PASSED.

**Where (measured).** `TOWN=fixture pnpm e2e` on 15 December 2026 in this worktree: 32 checks print PASS (one of them is a skip: "no other town is built"), then the step "menu entry of a missing town shows the error message" stops with a Playwright `TimeoutError` (the menu button is "not visible"). The step runs only when `towns/index.json` lists a town that has no release. On a clean machine, no town is built, so the step always runs.

**Smallest change (proposal).** Find why the menu button is hidden in that step of `viewer/scripts/e2e.mjs` (probably the state of the menu after the previous step; not checked). Until then, a clean machine can run the unit tests and the build.

## 13. The data folder

**Where (read).** `pipeline/pipeline/fetch.py`: `ROOT = Path(os.environ.get("TOWN3D_ROOT", <a local path of the project>))`. `SOURCES = ROOT / "sources"`, `WORK = ROOT / "work"`. `aerial.source_dir` uses the same root. Several docs name the local path.

**Effect.** None when the reader sets `TOWN3D_ROOT`. Without it, the pipeline writes to a path that does not exist on another machine.

**Smallest change.** None. `README.md` tells the reader to set `TOWN3D_ROOT`. A later change can default to a folder in the repository that git ignores.

## Order of the work (proposal)

1. Gaps 1 and 2 (`crs`, `osm.url`) in one brief. With them, a town in the EU builds correctly with EUBUCCO.
2. Gap 3, step 1 to 3 (`heights.source: none`). With it, a town anywhere builds with OSM heights and the defaults.
3. Gap 12 (e2e) and gap 10 (deploy check).
4. Then the test build of the guide: one EU town and one town outside Europe. Record each step that fails in this file.
5. Gaps 4, 6, 7, 8 and 9 when a test town needs them. Gap 3, step 4 (an adapter) only after a measurement on the test town.
