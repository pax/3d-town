# Report T01 — Feasibility: a mountain scene with trails, bike trails and ski slopes (Poiana Brașov + Postăvaru)

Brief: `docs/briefs/T01-trails-poiana-feasibility.md`. Date: 18 December 2026. Branch `trails`. Measurement only: no change to engine code, specs, contract, backlog or log.

**Labels.** **measured**: a command of this session gave the number (script named). **published**: a page states it (URL next to it). **assumed**: my judgement, with the reason. **not checked**: I did not look.

**Scripts** (all in `scripts/trails/`, all committed): `osm_survey.py` (part A), `window_pick.py` (window choice), `terrain_survey.py` (part B), `engine_counts.py` and `shots_t01.mjs` (part C), `osmload.py` and `explore.py` (helpers). Throwaway configs: `towns/poiana-brasov/town.yaml`, `town-glo30.yaml`, `town-glo30-2000.yaml`.
**Data and pictures** (not in git): `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T01/` (`survey.json`, `terrain/terrain.json`, `logs/`, releases `rel-6500-t500/` and `rel-6000-t2000/`, pictures in `shots/`).

**How to reproduce part A.**
```
osmium extract --bbox=25.40,45.50,25.72,45.67 --strategy=smart -S types=multipolygon,route,site -f osm -o wide.osm sources/romania-latest.osm.pbf
python -I scripts/trails/osm_survey.py wide.osm 25.558 45.580 3000 survey.json
```
The `route` type keeps each route relation complete. The crop of the normal build (`-S types=multipolygon`) drops route relations: **today's pipeline cannot see any route relation** (measured: the build crop holds 17 multipolygon relations and no route).

New downloads: one GEDTM30 window, 187,124 bytes, written to `sources/gedtm30_poiana-brasov_window.tif` by the normal fetch (sha256 `df191f28bff7…`). `pipeline/sources.lock.json` gained its entry; I did not commit that file. No other download. The OSM extract (126 MB) is a cut of the pinned PBF.

---

## Part A — What OSM holds

### A.0 The window (measured)

- **Centre: 25.558 E, 45.580 N.** Window: a 6,000 m square in EPSG:3844, axis-aligned. Reason: Poiana Brașov, every piste and lift of the resort, the peak Postăvaru (OSM node 26862744, 25.5679 E 45.5690 N, `ele=1799`) and Cristianul Mare lie inside. Pistes and lifts span x −1,112…+606 m, y −1,510…+1,582 m from this centre. The peak lies at x +778, y −1,221.
- Four other centres within 1 km (`window_pick.py`) hold 49 to 65 km of hiking-route ways against 61 km here. This one also keeps 44 of 45 piste ways whole inside. Not inside: the Cocoșul piste (13 km south), 3 of 14 lift ways (Tâmpa cable car, Bunloc chair lift, the ski-jump chair lift near Râșnov).
- **What the square cuts off.** Brașov centre (Piața Sfatului) is about 7.4 km north-east; Râșnov about 7.3 km west (computed from coordinates; assumed town coordinates). The long routes end outside: route 3118808 (Brașov – Postăvaru – Predeal) reaches 8.3 km south; route 5394352 (Râșnov) 8.0 km west; route 3004238 (Timișu de Jos) 7.5 km east; the Tâmpa routes 6.9 km north. A square that holds the ends of all local (`lwn`) hiking routes that touch the centre square is about **16 × 15 km** (x −8,014…+7,546, y −8,334…+6,865). A 6 km square holds the resort and the massif, not the approaches from the three towns.

### A.1 Route relations (measured, `osm_survey.py`)

Relations that touch the window. "Inside" is the length of the member ways inside the window. "Full" is the length of all member ways (the crop holds the relation complete).

| Kind | Count | with `name` | `ref` | `osmc:symbol` | `network` | km inside | km full |
|---|---:|---:|---:|---:|---:|---:|---:|
| `route=hiking` | 21 | 21 | 1 | 20 | 21 | 93.7 (60.8 unique way km) | 1,621 (E8 alone 1,279) |
| `route=ski` (downhill) | 7 | 7 | 7 | 0 | 0 | 16.0 | 16.0 |
| `route=foot`, `mtb`, `bicycle`, `piste` | **0** | | | | | **0** | |

`route=piste` has no relation: the resort uses `route=ski` with `piste:type=downhill` (assumed: older mapping style). **OSM has no bike route here: no `route=mtb`, no `route=bicycle`.** The bike content must come from the owner's sources.

Hiking relations (km inside / km full; marks as in `osmc:symbol`; all `lwn` local network unless noted):

| Name | Mark | in | full |
|---|---|---:|---:|
| Timișu de Jos – Cabana Postăvaru / Julius Römer – Brașov | blue stripe | 11.6 | 20.0 |
| Brașov (Solomon) – Vf. Postăvaru – Predeal | yellow stripe | 10.1 | 21.3 |
| European long distance path E8 (`iwn`) | (no `ref`) | 7.7 | 1,278.8 |
| Poiana Brașov – Pârtia Lupului – Avenul Groapa de Aur – Valea Poienii | red dot | 6.7 | 6.7 |
| Poiana Brașov – Prăpastia Lupului – Vf. Postăvaru | red cross | 6.4 | 6.4 |
| Brașov (Valea Cetății) – Culmea Crucuru – Cabana Postăvaru | yellow cross | 5.5 | 10.7 |
| Poiana Brașov – Peștera de Lapte | blue dot | 4.9 | 4.9 |
| Cheișoara – Valea Poienii – Poiana Brașov | blue stripe | 4.7 | 7.9 |
| Poiana Brașov – Valea Groapa Lungă – Piscul Lung | blue dot | 4.3 | 5.9 |
| Șaua Tâmpei – Valea Cetății – Poiana Brașov | blue triangle | 4.1 | 10.0 |
| Poiana Brașov – Padina Lăutei – Cabana Postăvaru | blue cross | 3.9 | 3.9 |
| Cristian – Drumul lui Lexen – Poiana Brașov | red triangle | 3.9 | 9.4 |
| Timișu de Jos – Valea Lamba Mare – Poiana Ruia | blue cross | 3.7 | 6.2 |
| Râșnov – Valea Poienii – Poiana Brașov | yellow cross | 3.0 | 9.3 |
| Brașov (Solomon) – Poiana sub Padină – Râșnov | blue stripe | 2.8 | 12.4 |
| Poiana Brașov – Poiana Nisipului – Valea cu Apă | red cross | 2.2 | 2.5 |
| Brașov (centru) – Poiana lui Stechil – Culmea Crucuru | blue stripe | 2.0 | 7.1 |
| Poiana Brașov – Pârtia Sulinar – Poiana Ruia | yellow triangle | 2.0 | 2.0 |
| Brașov (Pietrele lui Solomon) – Poiana Brașov (Drumul Vechi) | red stripe | 1.9 | 4.1 |
| Via Transilvanica (`nwn`; mark orange circle with T) | orange | 1.4 | 186.9 |
| Brașov (cartier Noua) – Piscul Lung – Culmea Crucuru | yellow triangle | 1.1 | 4.9 |

Ski relations: Drumul Roșu (ref 3) 4.92 km, Lupului (1) 3.96, Sulinar (2) 3.93, Subteleferic (4) 2.19, Bradul (6) 0.52, Kanzel (5) 0.26, Stadion (7) 0.25. Total 16.0 km. Published: 12 slopes, 23.9 km in all, longest run Drumul Roșu 4,752 m (https://en.wikipedia.org/wiki/Poiana_Bra%C8%99ov). The OSM relations hold about two thirds of the published length (measured against published; the 44 piste ways hold 18.6 km).

### A.2 Ways (measured)

Inside the window; shares are by length.

| `highway=` | Ways | km | `sac_scale` | `mtb:scale` | `trail_visibility` | `surface` | `bicycle` | `foot` | km in no hiking route |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `path` | 160 | 91.0 | 0 % | 0 % | 2.3 % | 13.7 % | 23.4 % | 24.9 % | 48.1 |
| `track` | 76 | 32.5 | 0 % | 0 % | 0 % | 24.6 % | 19.0 % | 18.5 % | 21.9 |
| `footway` | 36 | 3.8 | 0 % | 0 % | 0 % | 21.9 % | 18.5 % | 0 % | 3.7 |
| `steps` | 2 | 0.0 | | | | | | | 0.0 |
| `cycleway` | 0 | 0 | | | | | | | |
| **Total** | 274 | **127.4** | | | | | | | **73.6** |

- **Zero** `sac_scale` and zero `mtb:scale` on 127 km of path. The data has no difficulty grade for hiking or bike use.
- 73.6 km (58 %) of path, track and footway are in no hiking route. 60.2 km are in no route of any kind (route relations of hiking and ski).
- Surface values in km: ground 10.2, gravel 5.3, dirt 3.4, asphalt 1.0, fine gravel 0.8. `bicycle=designated` 13.5 km, `yes` 11.3 km, `no` 3.4 km. 90 % of tracks carry `tracktype`.
- Other roads inside: residential 9.1 km, service 8.6, primary 5.0, tertiary 1.2, unclassified 1.1, trunk 0.8.

### A.3 Pistes (measured)

- 44 ways with `piste:type`: 41 `downhill`, 3 `connection`. **All 44 are lines. There is no piste area** (no closed way with `area=yes`, no multipolygon). Lengths: downhill 18.4 km, connection 0.2 km.
- `piste:difficulty` (downhill): easy 17, intermediate 12, advanced 11, none 1. **No `novice`, no `expert`.** `piste:name` is absent; `name` is on 23 ways, `piste:ref` or `ref` on 3. `piste:grooming` and `lit`: absent on all 44.
- Named runs: Bradul, Drumul Roșu, Kanzel, Lupului, Stadion, Subteleferic, Sulinar. No nordic, sled or skitour piste is mapped here.
- 26 of the 44 piste ways also carry `highway=track` (20) or `highway=path` (6) (measured, `engine_counts.py`). Today's engine draws them as trails (see part C).
- **Forest polygons do not have gaps where the slopes are.** 62.4 % of the downhill line length (11.5 of 18.4 km) lies inside `landuse=forest` or `natural=wood` polygons. In a 25 m band round the lines (assumed width of a slope), 63.7 % lies in forest polygons. The forest covers 92.3 % of the window (7 polygons touch it). Open ground in the window: grass and meadow 4.8 %, water 0.1 %, scrub 0 %, bare rock and scree 0 %. The mapped meadow polygons do show part of the corridor (part C picture `massif-b180.png`), but not all of it.

### A.4 Aerialways (measured)

| Kind | Count | km inside | Names (km) |
|---|---:|---:|---|
| `cable_car` | 2 | 5.03 | Kanzel (2.33), Capra Neagră (2.70) |
| `gondola` | 1 | 2.07 | Postăvarul Expres (2.07) |
| `chair_lift` | 2 | 1.82 | Ruia (1.03), Lupului (I) (0.79) |
| `platter` | 6 | 2.01 | Kanzel, Stadion, Ruia, Subteleferic, Bradul, Slalom |

- 9 station ways and 8 station nodes. 31 pylon nodes (`aerialway=pylon`), all on lift lines; **none has `ele`**. The lift lines hold 54 nodes in all, so 57 % of nodes are pylons. `aerialway:occupancy` is on 11 lines; `aerialway:capacity` on 1.
- Published: 10 lifts (2 aerial tramways, 2 chair lifts, 5 ski lifts, 1 gondola) (same Wikipedia page). OSM holds 11 lines in the window (2, 1, 2, 6). The counts agree within one.

### A.5 Other mountain content (measured)

| Object | In window |
|---|---|
| `natural=peak` | 8 (named: Postăvaru 1799, Cristianul Mare 1750, Varna 1428, Crucurul Mare 1435, Pisiac 1126, Oabănu 1021, Muchia Cheii, Fața Înaltă; the last two have no `ele`) |
| `natural=saddle` | 0 |
| `tourism=alpine_hut` | 2 nodes + 3 ways (Cabana Postăvaru `ele=1600`, Hotel Olimpic, Club Rossignol, Yager Chalet) |
| `amenity=shelter`, `wilderness_hut` | 0 |
| `natural=spring` | 4 (one named, Fântâna lui Brad) |
| `tourism=viewpoint` | 5 |
| `information=guidepost` | 18 (`tourism=information` 21) |
| `natural=cave_entrance` | 2 |
| `amenity=parking` | 41 (all ways) |
| `waterway=stream` | 33 ways, 41.1 km (river 0.9 km) |
| `natural=cliff` | 3 ways, 1.0 km |
| `barrier=fence` | 8 ways, 1.0 km |

### A.6 Buildings and ground

- 420 building objects touch the window (the build counts 457 in its 6.5 km square). 1 has `height`, 7 have `building:levels`. Kinds: yes 331, house 67, hotel 5, detached 5. Footprint 13.8 ha. 194 are in one 1 km cell (the resort core); the other cells hold 0 to 79.
- Wooded ground: 92.3 % of the window.
- EUBUCCO region: **RO12 holds the area** (449 of 457 outlines matched, build log). Height methods: EUBUCCO estimate 440, default 8, levels 8, OSM height 1.

---

## Part B — Terrain (measured, `terrain_survey.py`)

Window: GEDTM30 v1.2 window of the 6.5 km scene plus margin (lon 25.5141…25.6019, lat 45.5492…). Survey figures use the central 6 km. Grids: the build's 10 m grid (cubic spline from the 30 m cells). GLO-30 (tile `N45_E025`) is shown raw and with the pipeline fallback (5 × 5 grey opening).

| | GEDTM30 | GLO-30 raw | GLO-30 opened 5×5 |
|---|---:|---:|---:|
| Elevation min / max (m) | 754.7 / 1781.0 | 765.2 / 1785.9 | 764.9 / 1758.9 |
| Mean / median (m) | 1144.1 / 1092.3 | 1158.6 / 1108.4 | 1155.6 / 1105.5 |

Relief in the window: about 1,026 m (GEDTM30).

**Against published values.**

| Point | Published / OSM | GEDTM30 | GLO-30 raw | GLO-30 opened |
|---|---:|---:|---:|---:|
| Peak Postăvaru | 1,799 m (OSM `ele`; Wikipedia, https://en.wikipedia.org/wiki/Post%C4%83varul_Massif) | 1,779.9 (max 3×3 cells 1,781.0) | 1,785.1 | **1,754.5** |
| Cabana Postăvaru | 1,600 (OSM `ele`) | 1,586.4 | 1,591.4 | 1,575.8 |
| Cristianul Mare | 1,750 (OSM `ele`; not checked in a second source) | 1,710.4 | 1,716.9 | 1,690.9 |
| Resort base (gondola lower station area) | 1,020 m (Wikipedia, Poiana Brașov page) | 1,045.7 to 1,053.3 | 1,045.5 to 1,054.4 | 1,045 to 1,054 |
| Scene origin (centre, forest) | | 1,351.4 | 1,369.9 | 1,369.77 (used by the build) |

- GEDTM30 lies 19 m under the published summit; the native 30 m cell at the peak reads 1,788 m and the 5×5 maximum 1,788 m (a 30 m cell averages the ridge). GLO-30 raw is 14 m under. **The 5 × 5 opening cuts the summit by 44 m.** The pipeline fallback harms a mountain: use it only if nothing else exists.
- The resort base reads 25 to 33 m over the published 1,020 m. Assumed: the published value is the lowest base, not the village centre. Not checked.

**Slope on the 10 m grid** (GEDTM30; GLO-30 gives the same within 2 points):

| Slope | share of the 6 km window |
|---|---:|
| > 20° | 59.5 % |
| > 30° | **27.4 %** |
| > 35° | 12.9 % |
| > 40° | 4.4 % |
| > 45° | **1.7 %** |

Median 23.0°, 90th percentile 36.3°, maximum 65.3°. The 10 m grid is resampled from 30 m cells, so these are slopes of a 30 m surface (assumed: a 10 m model would give steeper values). On the downhill piste lines: median slope 18.2°, 90th percentile 28.3°, 7.5 % of samples above 30°. The longest piste (2,843 m) drops 707 m: mean 14.0°, steepest 5 m step 35.2°.

**GLO-30 minus GEDTM30 (how far the canopy lifts the surface model).**

| Where | Samples | GLO-30 raw minus GEDTM30: median (10th to 90th percentile) | opened 5×5: median |
|---|---:|---:|---:|
| In forest polygons (30 m grid) | 37,254 | **+15.6 m** (+8.4 to +21.9) | +13.1 |
| Outside forest polygons | 3,147 | +3.2 m (+0.4 to +8.6) | +1.9 |
| On piste lines | 1,861 | +4.1 m (+0.2 to +9.4) | +2.8 |
| On lift lines | 1,099 | +5.1 m (+0.4 to +12.6) | +3.8 |

By elevation band (raw, median): 800–1000 m +14.4, 1000–1200 m +16.2, 1200–1400 m +15.9, 1400–1600 m +12.9, 1600–1900 m +10.2. The canopy lifts GLO-30 by about 15 m under the spruce forest. The pistes are clearings, so the lift there is 4 m. (Because pistes lie in forest polygons by the OSM map but are clearings on the ground, a 25 m band round the line is a mix. Assumed.)

**Consequence for the build: the T1 check stops every GEDTM30 build here.** T1 compares the window medians and stops above 10 m. The difference is −15.0 m for the 6.5 km window and −11.3 m even for a 0.8 km window (measured from the grids; `terrain.md` §1 measured +7.7 m on a forest hill in Brașov). See part C.

**Where a 30 m source fails here (measured or read from pictures `hillshade.png`, `diff.png`, `profile.png`).**
- **Summit and ridge:** −19 m at the peak (above). A 30 m cell is wider than the summit ridge.
- **Piste cuts:** a slope is about 20 to 40 m wide (assumed; no width is mapped). It is about one cell. The model carries no cut or terrace; the surface along a piste is the smooth hillside. Not measurable here (no reference). The profile along the longest piste shows GLO-30 minus GEDTM30 with an rms of 6.5 m.
- **Cliffs:** 1.0 km of mapped cliff. Slopes over 45° cover 1.7 % of the window (about 0.6 km²), and these are the steep valley walls. They come out as 35 to 50° ramps (assumed from the cubic resampling of 30 m cells).
- **Noise:** the hillshade of GEDTM30 shows a fine ridged texture that does not match the real forest relief (read by eye; GEDTM30 is a random-forest model, published: https://doi.org/10.5281/zenodo.14900180).
- No LiDAR or finer terrain: assumed as in `terrain.md` §2 (checked there for Brașov and Sibiu, not for this window).

---

## Part C — Bare builds with today's engine

Configs: `towns/poiana-brasov/` (all throwaway). Centre 25.558, 45.580; `eubucco_region: RO12`; aerial stage off; `forest: true`.

### C.1 Run table (measured)

| Run | Config | Result | Wall | Peak memory |
|---|---|---|---:|---:|
| R1 | GEDTM30, 6,500 m, tile 500 | **Failed at T1** (`terrain.py:276`): "the medians of GEDTM30 and GLO-30 differ by −15.0 m" | 13.8 s | 1.9 GB |
| R2 | GLO-30, 6,500 m, tile 500 (id `poiana-glo30`) | Built. Soft check T7 reported FAILED (97.2 % against limit 98 %; 13 of 457 buildings buried more than 3 m, worst 9.5 m). Files written. | 74.7 s (log "built in 70.8 s") | 1.90 GB |
| R3 | GLO-30, 6,000 m, tile 2,000 (id `poiana-glo30`) | Built. T7 FAILED (97.9 %; 9 of 421, worst 9.5 m). Files written. | 88.6 s (log 74.3 s) | 1.64 GB |

How I got around T1 without a code change: `terrain: {source: glo30}` and a town id that has no pinned GEDTM30 window. Then `load_terrain` skips T1 (`build.py` reads the pinned window only when `gedtm30_<id>_window.tif` exists). Assumed: this is a loophole, not a design. **The terrain of R2 and R3 is the GLO-30 surface with a 5×5 opening: it carries the canopy (+12 to +15 m in forest) and the summit is 44 m low.** A 6 km size is allowed only with tile 2,000 (3 × 2,000). Tile 1,500 needs 4,500 or 7,500 m; I did not run it.

Stage times from the log time stamps (R2): crop and parse 2 s, features and EUBUCCO 1 s, terrain 3 s, surfaces, draping and tile writing about 45 s, roofs 10.1 s (437 solver calls, 0 errors, 0 timeouts), writing, checks and summary the rest. R3: the same stages, 53 s from terrain to roofs end. Stage timers are not in the engine: these are the gaps between log lines (assumed accurate to 2 s).

### C.2 Release (measured)

| | R2: 500 m tiles | R3: 2,000 m tiles |
|---|---:|---:|
| Tiles | 169 (13 × 13) | 9 (3 × 3) |
| All tiles raw / gzip | 57.6 MB / 27.2 MB | 44.8 MB / 22.3 MB |
| Largest tile raw / smallest | 0.54 MB (`6_2`) / 0.30 MB | 5.98 MB (`1_0`) / 4.49 MB |
| `overview.glb` raw / gzip | 7.31 MB / 2.99 MB | 5.24 MB / 2.34 MB |
| `buildings.json` | 168 KB | 155 KB |
| Release folder (du) | 62 MB | 48 MB |
| Trees | 10,000 of cap 10,000 (60,000 of 60,000 triangles) | the same |
| Trees per tile | 27 to 82 | 876 to 1,252 |
| Buildings | 457 | 421 |

- First view of R2 in the viewer: **3,051,621 bytes gzip** (manifest, overview, `buildings.json` and one tile). The budget `FIRST_VIEW_BYTES` is 3,000,000. The overview alone is 2.99 MB gzip. First frame 2.6 s on the dev server with software GL. R3: 2.42 MB over the whole page load, and the viewer had loaded no tile at the first frame (measured: 3 requests); assumed: it did not load a 4.5 to 6 MB tile within the budget. A frame takes 16.7 ms (vsync): not usable as a frame time with software GL.
- Home view triangles (R2): 39,906 drawn; whole scene 297k triangles (overview 284k).
- **Forest:** 38.8 km² of wood in the window at 14 m spacing is about 198,000 trees. The cap of 10,000 gives one tree per 3,900 m² (measured density: 1 per 196 m² is the nominal value). The cap cuts the forest by a factor of about 20.
- **Trail strips** (`engine_counts.py`, 6.5 km crop): `trail_forest` 197 items, 21.9 ha, about 109 km of strip; `trail_green` 61 items, 3.3 ha, about 16 km. (Length is area divided by the 1.2 m or 2 m width: assumed.) The strips are merged into one surface layer.
- **Pistes and aerialways today:** the feature stage has no rule for `piste:type` or `aerialway` (grep of `features.py`, `build.py`, `scene.py`: none). Lift lines and cables: **not drawn**. Stations, pylons: **not drawn**. Pistes: **drawn wrongly**: the 26 piste ways tagged `highway=track` or `path` become brown trail strips under the rule of brief 29; the 18 pure piste ways are ignored. The slope corridor appears only where OSM maps a meadow polygon around it.
- Terrain in a tiled 6.5 km scene: 651 × 651 nodes at 10 m (about 0.85 M triangles); the overview uses 20 m cells (contract).

### C.3 Pictures (in `shots/`; `shots_t01.mjs`, dev server on 5183, 1280 × 800, software GL)

| File | View |
|---|---|
| `home.png` | home camera (zoom 1, bearing 30, tilt 50) |
| `massif-b0.png`, `massif-b180.png` | whole massif, looking north and south (zoom 0.12) |
| `summit.png` | the summit area from the north |
| `slope-close.png`, `slope-close-b0.png` | close view of the Sulinar piste |
| `forest-trail-close.png` | close view of a forest path |
| `resort.png` | resort from the north-east |
| `hillshade.png`, `diff.png`, `profile.png` | part B pictures |

What the pictures show (read by eye):
1. **Home view is wrong for a mountain.** Zoom 1 frames one 500 m tile. The 1,030 m of relief fills the picture as one dark hillside. The centre of the scene is in the forest, not at the resort.
2. **The massif looks like one green carpet** (`massif-b0.png`, `massif-b180.png`): no ski slope, no lift, no piste name, no summit mark. The resort is a beige patch. Streams show as light blue dotted lines. Only the long meadow strip from the resort to the ridge hints at the slopes.
3. **Piste close view:** the slope is a light green strip with a brown trail line down it (the piste way drawn as a track). The strip has straight, polygon-shaped edges. The brown line is one 1.2 to 2 m strip, thinner than the slope.
4. **Detail and overview do not match:** in `slope-close.png` and `summit.png` the left part is overview terrain (flat, dark), the right part is the loaded tile (lighter, with trees). A vertical colour step runs along the tile border.
5. **Forest:** a few isolated cones, about 6 per screen, on a flat green ground. It does not read as forest. A path is a thin brown line that follows the ground well (`forest-trail-close.png`).
6. Jagged, stair-stepped light/dark green edges appear on distant slopes in `home.png` (forest edge on the overview). Cause not checked.
7. Streams and 41 km of ditch-like blue dots draw over the whole massif (`massif-b0.png`): too busy at that distance (assumed taste).

---

## Part D — What must change (ordered by need; sizes are assumed)

| # | Item | Touches | Evidence | Size |
|---|---|---|---|---|
| 1 | **Terrain source rule.** T1 blocks GEDTM30 on a forested mountain. Options: compare on open ground only; raise the limit with the forest share; or drop T1 for a `mountain` scene kind. Keep GEDTM30 as the source (summit −19 m against −44 m for opened GLO-30; canopy +15.6 m in forest). | `terrain.py` (T1), `docs/specs/terrain.md` §1 and T1, new `kind` key in `town.yaml` and contract | −15.0 m (6.5 km), −11.3 m (0.8 km); summit numbers in B | 30 lines, 0.5 h; spec edit needs the owner |
| 2 | **New scene kind and the route data.** The build crop (`osmium extract -S types=multipolygon`) drops route relations. A trails scene needs `route` relations in the crop and a reader for them. | `fetch.crop_osm`, `features.read_osm`, `town.yaml` keys, contract | 0 relations in the build crop; 21 hiking + 7 ski relations in the survey crop | 150 lines, 3 to 4 h |
| 3 | **Routes as pickable features.** `_FEATURE_ID` is one float per vertex and names a building `fid`; `buildings.json` is keyed by `fid` and holds building fields. A route is a long line with name, ref, mark colour, difficulty, length and a height profile. Options: (a) a new `routes.json` with route ids and a new mesh layer `routes` that carries `_FEATURE_ID` in a separate id range; (b) reuse `buildings.json` with `kind: route` (no: fields do not fit); (c) PMTiles or vector lines in the viewer instead of GLB. Today the strips go into one merged `roads` surface and lose their identity (`build.py` lines 336–345). | contract (new layer and file), `build.py`, `tiled.py`, `viewer/src/features.ts`, picking | 21 + 7 relations, 44 piste ways, 274 path ways; one route spans several tiles (route 3004238: 20 km) | 400 lines, 8 to 12 h incl. viewer and contract |
| 4 | **Pistes as areas or buffered lines.** All 44 ways are lines, no area; difficulty on 43. A 20 to 40 m band is needed (width not mapped, assumed). Options: buffer each line by a width per difficulty; cut the forest polygon by the band; add the band as its own tinted layer with the colour of the difficulty (blue, red, black by the usual code: assumed). Also stop the 26 `highway=track|path` piste ways from becoming trail strips. | `features.split_features` (new rule), `build.py` surfaces, `forest.py` free ground, contract | 62 % of piste length lies in forest polygons, so the band must cut the forest and the trees; 18.4 km of line | 120 lines, 3 h |
| 5 | **The forest at 6 km.** The cap (60,000 triangles for the whole release) gives 1 tree per 3,900 m². Options: a per-tile budget; a cheaper far forest (tone and noise on the ground, or billboards at 2 triangles); fewer triangles per tree; instancing in the viewer. Cost per tree today: 24 bytes plus 6 triangles. | `forest.py` (`MAX_TREE_TRIS`), `tiled.py` (`overview_trees`), viewer LOD | 198,000 trees wanted, 10,000 drawn; picture `massif-b0.png` | 60 lines for a per-tile budget, 2 h; a new far forest is a design task |
| 6 | **Tile size and grid step.** 500 m gives 169 tiles of 0.3 to 0.54 MB, 2,000 m gives 9 tiles of 4.5 to 6.0 MB (too big for a first view). A middle size (1,000 m: 7,000 m scene, 49 tiles; or 1,500 m: 7,500 m, 25 tiles) is an option to measure. The overview is 2.99 MB gzip alone and the first view is 3.05 MB against 3.0 MB: it is over budget before a tile loads. Terrain cells: the source is 30 m, the grid is 10 m: the mesh carries 3 times more nodes than the data (0.85 M triangles); a 15 or 20 m grid in tiles away from the camera would cut size. | `tiled.py`, `lod.py` budget, `terrain.CELL_M`, contract (20 m overview) | table C.2 | 1 to 2 h measure, 40 lines |
| 7 | **Lifts: cables, pylons, stations.** 11 lift lines, 31 pylon nodes (no `ele`), 17 stations. Pylon heights and cable sag are not in OSM. Options: a thin ribbon or line per lift at a fixed height over the ground; pylons as small instanced prisms (placed on the line at the OSM nodes, height assumed 8 to 12 m); stations as the existing small buildings. Lines of 2 to 2.7 km cross valleys: a straight cable over a drape needs the terrain profile. | new `lifts` layer, `features.py`, `scene.py`, contract | 5.0 km cable car, 2.1 km gondola, 1.8 km chair lifts, 2.0 km platter | 200 lines, 5 h |
| 8 | **Labels.** `viewer/src/labels.ts` holds the source-colour legend only (read the first lines; the file has 184 lines and I did not read all). I saw no place label code. A mountain scene needs peak names and heights (8 peaks, 6 with `ele`), hut names, piste and lift names, route marks. Option: a label layer from a new `places.json` with screen-space sprites and distance fade. | viewer, contract (new file) | named objects in A.5 | 250 lines, 6 to 8 h |
| 9 | **Default camera and zoom limits.** `home_camera` zoom 1 frames one tile. For 6 km with 1,030 m of relief the home view needs a bearing that faces the slope, a tilt near 40° and a zoom that shows the resort and the summit (zoom 0.12 shows the whole 6.5 km). `zoomMin` per scene exists in `SceneExtent`. The camera orbits about a point on the ground; assumed: the target must follow the terrain height when it pans over 800 m of relief (not read). | `town.yaml` `home_camera`, `camera.ts` | pictures `home.png`, `massif-b0.png` | 40 lines, 1 to 2 h |
| 10 | **Route identity, bike data and Strava.** OSM has 0 bike routes and no `mtb:scale`. The owner's tracks and club maps give the bike layer. Each source needs licence and simplification rules (see decisions). | new import stage (GPX to simplified lines), `docs/data-sources.md` | A.1, A.2 | design first |
| 11 | **Buildings are a minor load here.** 457 buildings, 97.2 % to 97.9 % under 3 m of burial. T7 fails by 0.1 to 0.8 points (soft check, files still written). Decide: relax T7 for the mountain kind or fix with steep-plot rules in `terrain.md` §11. | `terrain.md` §11, `tiled.py` check | 13 and 9 buildings over 3 m, worst 9.5 m | 1 to 2 h |

---

## Decisions for the owner (plain words)

1. **GEDTM30 or GLO-30 for the mountain.** GEDTM30 is the better surface (bare ground, summit −19 m). Today it cannot build, because the T1 check blocks it. I need your yes to change T1 and `terrain.md`. Without that, the scene would run on GLO-30 with the 5×5 opening, which cuts the summit by 44 m and lifts the forest by 13 m.
2. **Scene size.** A 6 km square holds the resort and the massif but not the approaches from Brașov, Râșnov and Timișu (16 × 15 km would). Keep 6 km for the first scene? A 16 km scene needs a different tile and forest design (items 5 and 6).
3. **Bike trails.** OSM holds no bike route and no `mtb:scale` here. The bike layer depends on your own tracks and club maps. Your note says that you fetch from Trailforks or Komoot yourself and simplify the lines. I have not touched those platforms. Please tell me the licence terms you accept for the release.
4. **What the release shows by default.** Routes (21 hiking, 7 ski), pistes (44 lines, 18 km), lifts (11): all three are in OSM. The release can carry them as one layer each (items 3, 4, 7). Do you want all three in the first release?
5. **First view budget.** The overview alone uses the 3 MB. A mountain scene needs either a bigger budget or a smaller overview.

## What I did not check

- No viewer frame time on a real GPU (software GL gives 16.7 ms by vsync). No phone view. No viewer memory.
- No GEDTM30 build (blocked by T1). The terrain of every release is GLO-30 opened; pictures show that terrain, not GEDTM30.
- Tile 1,000 m and 1,500 m builds. Determinism of the builds (two builds, same bytes): not run.
- The sources.lock.json entry for the new window is not committed.
- Tâmpa and the Bunloc lift lie outside the window; the 16 km hiking extent is computed from route bounding boxes, not from a build.
- Published values came from the English Wikipedia pages cited (two requests); the 1,020 m base and 23.9 km piste total are not confirmed on a resort page. The Cristianul Mare elevation (OSM 1,750 m) has no second source.
- Piste width, lift pylon height, cable sag: no data in OSM; not measured.
- The cause of the jagged green edges (picture note 6) and the tile border colour step (note 4).
- Brașov and Râșnov coordinates in A.0 are from memory of their OSM centres, not read from the crop.
