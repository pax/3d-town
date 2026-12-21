# Report 93: a join mode for each layer

Branch `brief-93`. Contract v2.33. Data and pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-93/` (`before/`, `after/`, `shots/`, logs).

## Built

- `JOIN_MODE` in `pipeline/pipeline/layers.py`: `stops: none`, `permits: place`, `schools: place`; any other layer is `identity`. `join_all(..., mode)`.
  - `none`: no join; the feature stays free, also inside an outline and within 5 m of one.
  - `place`: a hit by `osm`, `lmi` or `inside` is written as `within`. The `precision_m` limit applies to the hit by position only.
- `pick` returns `([], 0)` when the best file set covers 0 % of the box. `layers-pin` warns and pins nothing; `build_layers` leaves the layer out. A layer with no file at all, or no pin, still fails.
- Viewer: 13 distinct layer colours (there were 8; a town now has up to 12 layers). No menu row for a layer with 0 features (a polygon layer with an "around" line keeps its row).
- `layers:` of the 14 towns gets `stops, rail-stations, hospitals, schools` (Cluj also `permits`). Poiana Brașov is unchanged. All 14 are pinned (`layers-pin`).

## What the data says about `osm` and `precision_m`

- Permits (Cluj, 2,127): all 740 `osm` matches have `precision_m` 400. A match by position is out of the question (400 > 50), so the `osm` match must be kept. In the town box: 181 permits, 86 with `osm`, all 86 became `within`. The other 95 have no `osm` and stay free.
- Schools (16,302): the `osm` matches are 2,115 exact (`osm-name`, a node, `precision_m` none) and 909 geocoded with `precision_m` 100 (address). Both kinds must be kept; the 100 m ones would fail the 50 m limit otherwise. Brașov: 9 with `osm`, Cluj: 23.
- Hospitals, stops, rail stations: all exact, `osm` is a node or way, no `precision_m`.
- A reference like `node/...` never matches a building (buildings carry ways). Such a point is joined by `inside` or `within` by position.

## Features and joins in the town box (new layers)

| Town | Layer | Features | osm | inside | within | free |
|---|---|---|---|---|---|---|
| Brașov | stops | 40 | 0 | 0 | 0 | 40 |
| Brașov | rail-stations | 0 | | | | |
| Brașov | hospitals | 143 | 9 | 4 | 130 | 0 |
| Brașov | schools | 15 | 0 | 0 | 8 | 7 |
| Cluj | stops | 31 | 0 | 0 | 0 | 31 |
| Cluj | rail-stations | 0 | | | | |
| Cluj | hospitals | 8 | 2 | 2 | 3 | 1 |
| Cluj | schools | 35 | 0 | 0 | 17 | 18 |
| Cluj | permits | 181 | 0 | 0 | 86 | 95 |
| Viscri | stops / rail-stations / hospitals | 0 | | | | |
| Viscri | schools | 1 | 0 | 0 | 1 | 0 |
| Râșnov (extra build, for the station picture) | stops 11, rail-stations 1 (free), hospitals 0, schools 8 (3 within, 5 free) | | | | | |

(`osm` and `lmi` stay 0 in `place` and `none` layers by design: those hits count under `within`.)

- Rail stations: of the 14 towns only Râșnov (Râșnov) and Timișoara (Halta Timișoara Centru) have a station inside the scene box. The Brașov and Cluj stations lie outside it (about 2.5 km and 1.7 km from the centre). The picture uses Râșnov.
- The Râșnov station is an OSM node on the track, so it is free (`identity` finds no building). The brief assumed an `osm` way for the building: true only for some stations.
- Brașov hospitals: 130 `within` come from `medical_unit` points of one large hospital complex; the busiest building card has 46 `within` rows.

## Sizes

| Town | `layers.json` before (raw / gzip) | after (raw / gzip) |
|---|---|---|
| Viscri | 86,249 / 34,097 | 87,892 / 34,887 |
| Brașov | 914,958 / 224,628 | 980,015 / 232,438 |
| Cluj | 1,035,150 / 244,954 | 1,136,312 / 261,000 |

First view (e2e, gzip level 6, budget 3 MB): Brașov 2.76 MB, Cluj 2.67 MB, Viscri 1.83 MB. `layers.json` is not in the first view (the file lists show manifest, buildings, overview, tiles only).

## Byte checks

Brașov, Cluj, Viscri built from `main` code ("before") and from the branch ("after") on the same pins. Every file in the release (overview, all tiles, `buildings.json`, `info.json`) is identical; only `layers.json` and `manifest.json` differ.

## Tests

- pytest: 686 passed, 31 skipped (full suite, once, 20 min). `tests/test_layers.py` has 19 tests (4 new: mode table, `none`, `place`, zero cover).
- vitest: 129 tests (1 new: 13 distinct colours).
- e2e: Brașov 210 pass 0 fail; Cluj 169 pass 0 fail; Viscri 167 pass 0 fail. I changed three e2e checks: the menu count (empty layers have no row), the "layer off shows no rows" expectation (after "Arată toate" the card keeps every row; the old expectation only held when a building had 8 rows or fewer, and the Brașov hospital building has 46), and I added checks that a stop has no `fid` and that permits and schools join only by `within`.

## Pictures (`shots/`, 1280 and 390 wide)

- `stops-brasov-*`, `stops-brasov-card-*`: Livada Poștei in Brașov. The stops are small olive circles, none on a roof. The card shows Linii, Operator, Adăpost, Bancă, Acces. Fine.
- `station-rasnov-*`: a brown circle on the track; the card says "Gări și halte (OpenStreetMap, mersul trenurilor 2026-2027)" and "Trenuri în mersul trenurilor 28". It does not say that 28 is a count for the whole timetable, not for one day. See "For the overseer".
- `permit-building-cluj-*`: a building keeps "Clădire fără nume" and its OSM address; the permits show under "În această clădire (poziție aproximativă)" with the layer title. No name, no status.
- `permits-stack-cluj-*`: see the stack count below.
- `school-brasov-*`: a free school circle with its card ("poziție din adresă sau nume (cam ±100 m)"). `school-building-cluj-*`: a school on a building card as a `within` row.
- `hospital-building-brasov-*`: identity join; the card lists the hospital under "Straturi de informații".
- `menu-cluj-1280`: 9 rows, each with its own colour; "Cerc plin / cerc gol" note shown. The hospital mustard and the Overture orange are close; the school slate and the permit indigo are close. They differ, but not by much.

## Stacking of permits

In Cluj 95 permits are free. They sit on 71 distinct points; 21 points hold 2 or more circles (45 circles), at most 4 on one point. The circles overlap exactly, so the map shows one circle for the whole stack, and a click opens only one card. The other permits of the stack are not reachable from the map. The brief set no grouping; I built none.

## Measured and assumed

Measured: all counts above, sizes, byte equality, first view, test results. Assumed: that hiding a menu row for a layer with 0 features is wanted (the brief demands it for 0 % cover only; I extended it to 0 features because an empty row "Gări și halte 0" is useless; osm-water and uat-ancpi of towns with 0 features lose their row too, and the existing e2e count was changed to match). Reversible with one line in `buildMenu`.

## For the overseer

1. Rail-station note: no `note` mechanism exists in `layers.json` (the build does not copy the meta `notes`; the viewer has no note field). I built none, as ordered. The layer title says "mersul trenurilor 2026-2027" but not "whole timetable, not a day". Options: add an optional `note` string to the layer (contract change, one line in `build_layers`, one in `featureBody`), or ask GISint to rename the field to "Trenuri în tot mersul 2026-2027".
2. Stacked permits: a grouping or a spread of coincident circles is needed before `permits` goes public (21 stacks in the Cluj box).
3. Few rail stations fall in the boxes (2 of 14 towns). A wider box or a station search would be a separate decision.
4. Sources: the pins went to the shared sources folder and `pipeline/sources.lock.json` changed (committed).
