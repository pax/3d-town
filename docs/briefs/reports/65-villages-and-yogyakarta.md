# Report 65 — Feasibility: Saxon villages of Transylvania, and Yogyakarta

Brief: `docs/briefs/65-villages-and-yogyakarta.md`. Date: 18 December 2026. Research only: no change to the pipeline, the towns, the specs, the backlog or the log. No release was built.

**Labels.** **measured**: a command of this session gave the number (script and output named). **published**: a page states it (URL next to it). **from project docs**: an earlier brief measured or checked it (file named). **assumed**: my judgement, with the reason. **not verified**: I could not confirm it.

**Scripts and outputs.**

- `scripts/villages65.py` (committed): reuses `scripts/coverage_matrix.py` (same window, same match rule, same readiness rule) for 15 villages. The 1 × 1 km window (EPSG:3035) is centred on the fortified church (an OSM object), not on a place node. It adds building tags and sizes, the extent of the village, the green areas, the relief from Copernicus GLO-30, and one orthophoto window per village with an overlay. Output: `/Volumes/geana/NAS-devbox/3d-cities/work/feas-65/villages65.json`; orthophoto windows and overlays: `/Volumes/geana/NAS-devbox/3d-cities/work/feas-65/ortho/`.
- `scripts/yogya65.py` (committed): OSM and Microsoft footprints in central Yogyakarta. Output: `/Volumes/geana/NAS-devbox/3d-cities/work/feas-65/yogya/yogya65.json`.
- Inputs: the pinned `romania-latest.osm.pbf` (335,114,886 bytes) and `RO12.parquet` (all 15 villages are in NUTS 2 region RO12 Centru, so **no new EUBUCCO region was needed**). New downloads, all in `work/feas-65/` and none pinned: two GLO-30 tiles (N46 E025 for Viscri and Dârjiu, N45 E023 for Câlnic; 85 MB), 15 orthophoto windows (117 MB), the Java OSM extract (900,736,519 bytes), one Microsoft footprint file (55 MB), one GLO-30 tile S08 E110 (46 MB, by mistake fetched twice; the copy is deleted), the 3D-GloBFP grid file 2210 (534 MB; reason: it is the only CC BY per-building height candidate for Yogyakarta), small index files. Total about 1.79 GB, under the 2 GB limit. The unpacked 3D-GloBFP file takes 1.8 GB more disk.

---

## Part A — Saxon villages with fortified churches

### A.1 Data readiness (measured)

Window 1 × 1 km around the church. Rule of `docs/data-sources.md` §2: **ready** = at least 150 OSM buildings, height-ready share ≥ 90 % and EUBUCCO area missing in OSM ≤ 5 %; **one step** = ≥ 60 % and ≤ 15 %; else **blocked**. The match rates measure footprint matching in a 1 km window. They do not measure height accuracy.

| Village | UNESCO | OSM bldgs | `height` / `levels` tags | EUBUCCO bldgs (OSM / Microsoft geometry) | 1:1 match | Height-ready | EUBUCCO area missing in OSM | EUBUCCO median height (interval width) | Readiness |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Viscri | yes | 281 | 0 / 55 | 300 (280 / 20) | 225 / 226 | 99.6 % | 1.2 % | 6.9 m (2.0 m) | **ready** |
| Biertan | yes | 450 | 0 / 0 | 628 (412 / 216) | 432 / 450 | 96.0 % | 8.0 % | 6.5 m (1.2 m) | one step (barns) |
| Prejmer | yes | 938 | 10 / 1 | 1144 (927 / 217) | 921 / 927 | 99.4 % | 12.3 % | 6.7 m (3.0 m) | one step (barns) |
| Saschiz | yes | 293 | 0 / 0 | 413 (272 / 141) | 270 / 293 | 92.2 % | 12.7 % | 6.9 m (1.6 m) | one step (barns) |
| Câlnic | yes | 299 | 0 / 0 | 316 (18 / 298) | 16 / 298 | 5.4 % | 17.9 % | 8.4 m (4.2 m) | blocked (match fails) |
| Valea Viilor | yes | 17 | 0 / 2 | 536 (17 / 519) | 15 / 15 | — | 1004 % | 7.1 m (1.8 m) | blocked (OSM nearly empty) |
| Dârjiu | yes | 241 | 0 / 1 | 394 (239 / 155) | 238 / 240 | 99.2 % | 48.9 % | 7.3 m (1.9 m) | blocked (barns missing) |
| Cincșor | no | 452 | 15 / 1 | 555 (450 / 105) | 436 / 437 | 99.8 % | 7.9 % | 6.4 m (1.6 m) | one step |
| Hărman | no | 1039 | 13 / 4 | 1208 (1038 / 170) | 1022 / 1024 | 99.8 % | 5.2 % | 7.1 m (3.1 m) | one step |
| Meșendorf | no | 225 | 9 / 0 | 257 (225 / 32) | 216 / 216 | 100 % | 7.7 % | 6.4 m (1.9 m) | one step |
| Cisnădioara | no | 408 | 13 / 2 | 525 (263 / 262) | 266 / 393 | 68.9 % | 12.5 % | 6.9 m (2.0 m) | one step |
| Copșa Mare | no | 151 | 0 / 0 | 278 (17 / 261) | 103 / 151 | 68.2 % | 39.4 % | 6.4 m (1.1 m) | blocked |
| Mălâncrav | no | 25 | 0 / 0 | 367 (16 / 351) | 18 / 25 | — | 712 % | 6.9 m (1.5 m) | blocked (OSM nearly empty) |
| Alma Vii | no | 71 | 0 / 3 | 304 (42 / 262) | 46 / 68 | — | 165 % | 6.3 m (1.2 m) | blocked (OSM nearly empty) |
| Richiș | no | 59 | 0 / 0 | 363 (59 / 304) | 59 / 59 | — | 341 % | 7.1 m (1.4 m) | blocked (OSM nearly empty) |

Notes (measured unless marked):

- Where EUBUCCO took its geometry from OSM, the one-to-one match is almost automatic (Viscri 225 of 226). That shows that the EUBUCCO row exists. It says nothing about the accuracy of the height (EUBUCCO heights in Romania are 99.7 % ML estimates, from project docs).
- **Câlnic** has 299 OSM outlines and 298 Microsoft outlines in EUBUCCO, but only 16 match one to one. In the overlay, the OSM outlines sit a few metres off the roofs (measured by eye). The area rule would cover 229 of 298 outlines (77 %, the "half covered" upper bound; the brief-14 transfer reached much less than this bound in Oradea, so read it as a ceiling).
- **Dârjiu, Copșa Mare** and the "one step" villages: the missing EUBUCCO area is mostly the barns and sheds behind the houses (overlays, measured by eye). OSM maps the house on the street and often not the barn.
- **Valea Viilor, Mălâncrav, Alma Vii, Richiș**: OSM has 17 to 71 buildings, EUBUCCO 304 to 536 Microsoft outlines. Only OSM mapping or `eubucco_fill` can fill them. `eubucco_fill` gives each added building a **flat roof** (`scene-contract.md` v1.3). A village of flat-roofed blocks is the wrong picture (assumed), so `eubucco_fill` is not a fix for villages.
- Tagged heights are rare. Viscri has 55 `building:levels` and 16 `roof:shape` tags (six of them `half-hipped` around the church). Cincșor, Meșendorf and Hărman have 9 to 15 `height` tags, mostly on the church and its towers.
- **Footprints against the 0.5 m orthophoto** (MApN RGBS42S70, one 2000 × 2000 px window per village, 7.3 to 8.9 MB each, fetched one at a time with a 3 s pause; measured by eye on the overlays of Viscri, Biertan, Dârjiu and Câlnic): the houses along the streets are complete in Viscri and Biertan; small sheds and some rear barns are missing; Dârjiu misses most barns; Câlnic outlines are offset from the roofs. The OSM outlines in Viscri sit 2 to 5 m off the roofs (by eye); the aerial shift fit of brief 53 handles such shifts in towns. The image covers all 15 villages (measured), so the aerial stages (roof colour, trees, yard green) can run.

### A.2 What a village needs that a town does not

**Shape of the village (measured, OSM buildings within 1.5 km of the church, 5th to 95th percentile along the main axes):**

| Village | Buildings within 1.5 km | Long axis × short axis | Share inside the 1 km window |
|---|---:|---|---:|
| Viscri | 462 | 1249 × 367 m | 61 % |
| Biertan | 680 | 1360 × 703 m | 66 % |
| Prejmer | 2006 | 1650 × 1253 m | 47 % |
| Saschiz | 663 | 1736 × 672 m | 44 % |
| Câlnic | 529 | 1626 × 638 m | 57 % |
| Dârjiu | 295 | 1225 × 834 m | 82 % |
| Valea Viilor | 26 (OSM only) | — | — |
| Cincșor | 542 | 1001 × 654 m | 83 % |
| Hărman | 3488 | 2003 × 1797 m | 30 % |

- A 1 km square cuts the linear villages. A **1.5 km square, tiled in 500 m tiles** (the shape of Sighișoara today) holds Viscri, Biertan, Saschiz, Câlnic and Dârjiu. It needs no code. About half of the nine tiles are fields and forest (assumed from the overlays), so the release is larger than needed, but the villages are small (281 to 450 buildings in the 1 km window), so the size does not matter (assumed).
- A rotated rectangle (for example 1.5 × 0.5 km along the street of Viscri) would fit better. `size_m` is one number today (a square), so a rectangle is new code. Low priority (assumed).

**Pipeline stages (read from the code; effect on villages assumed unless marked):**

| Stage | Fits? | Why |
|---|---|---|
| Roofs, row-aware skeleton (`roofs.md`) | partly | Village houses stand free, with the gable end on the street. A free rectangle gets a **hipped** roof from the skeleton. The typical Saxon house has a steep gable or a half-hip on the street side. Viscri tags `half-hipped` on 6 houses, and the tag rule handles them. Most outlines have no tag. A rule "small free-standing house with a short side on the street → gable or half-hip across the street" is new code, but small (the street-edge test exists for fallback 2). |
| Deep-plot ridge (brief 61) | no effect | It needs party walls on both long sides. Village houses have none. |
| Heights | mostly | EUBUCCO gives 6.3 to 8.4 m medians, which fits one-storey houses with a steep roof (assumed). Barns without a match get the 8 m default; real barns are 6 to 9 m (assumed). The church gets a EUBUCCO estimate or 8 m: wrong by 10 to 40 m for the tower (assumed; Biertan tower is far over 8 m). |
| Yard green, ground tint (briefs 48, 49) | yes | They read the 0.5 m image, which covers every village (measured). |
| Trees from the photo (briefs 43, 46) | yes | Orchards and gardens are large in villages: OSM orchards 27 ha in Saschiz, 35 ha in Mălâncrav, 55 ha in Meșendorf (measured, in the 1 km window). |
| Forest (`forest.py`) | yes | Natural=wood / landuse=forest: 4 to 33 ha per window (measured). `landuse=orchard` goes to `green`, not to the forest stage, so orchards get no trees unless the photo stage puts them there (read). |
| Walls (`walls.py`) | partly | It reads `barrier=city_wall` and `historic=citywalls|castle_wall` (read). Câlnic, Cincșor, Hărman, Meșendorf, Mălâncrav, Copșa Mare, Richiș and Cisnădioara use `barrier=city_wall` (measured, within 120 m of the church). **Biertan (22 segments), Viscri, Saschiz, Dârjiu, Valea Viilor and Alma Vii tag the ring as `barrier=wall`**, which the stage ignores. A `town.yaml` key to read `barrier=wall` near a landmark is a small change; reading all `barrier=wall` would also draw garden walls (assumed). |
| Terrain, 30 m | partly | Relief in the 1 km window (GLO-30 DSM, 5th to 95th percentile): 7 to 8 m in Prejmer and Hărman (flat), 53 to 108 m in the hill villages, 138 m in Cisnădioara and Meșendorf (measured). A 30 m grid gives the valley and the hills. A church mound of 50 to 100 m across is 2 to 3 cells, so it comes out smoothed (assumed). The measure "church minus the 100–250 m ring" is not reliable: the DSM holds the church itself (Biertan +17.5 m, Viscri +21.8 m, Cisnădioara +66.4 m, which is a real hill). Under a tall church the 5 × 5 filter of `terrain.py` lowers the bump, but a DTM (GEDTM30) is the right source here (assumed). |

### A.3 The fortified church: one model family?

**Assumed, from the plans and photos named below and the existing models:** one parametric family is enough for the seven UNESCO sites if it has these parts, each switched on or off per village:

1. **Hall church**: nave (length, width, eave, ridge), choir with a polygonal apse, roof pitch. `biserica_din_deal` (Sighișoara) already builds a hall church with a west tower.
2. **West tower**: square, height, top type (pyramid, helm, or a wooden **defence gallery** on brackets with a hipped cap).
3. **Defence storey** over the choir or the nave (Valea Viilor, Saschiz, Câlnic have one; assumed from published photos): a raised wall block with slots, under the roof.
4. **Ring wall**: take the line from OSM (`barrier=wall` or `city_wall`), with height and thickness per village; one or more rings (Biertan has three, assumed from published plans).
5. **Towers in the ring**: take the outline from OSM (`man_made=tower`, `tower:type=defensive`: defensive towers within 120 m of the church: Biertan 4, Dârjiu 5, Cincșor 7, Câlnic 1, measured; osmium exports a closed way twice, as a line and as an area, so I halved the raw counts), with height and roof per tower. `wall_tower` exists.
6. **Prejmer** is the exception: a round ring of storage cells in several storeys around the church. It needs its own part (a ring of cells), not just a wall.

**Sources for the measures:**

| Village | INP scan (Sketchfab account `cimec`) | Plan on Wikimedia Commons (file in the main category) | Wikidata LMI code |
|---|---|---|---|
| Viscri | no | `File:Grundriss der Kirchenburg.jpg` | BV-II-a-A-11843 |
| Biertan | no | not verified (Commons search was "too busy", and the category name was not found) | not verified |
| Prejmer | **yes: "Biserica fortificata de la Prejmer", CC BY, downloadable** | `File:Planul ansamblului fortificat de la Prejmer.jpg` | BV-II-a-A-11745 |
| Saschiz | no | `File:Planul fortificatiei din Saschiz.jpg` (also Wikidata P3311) | MS-II-a-A-15782 |
| Câlnic | no | `File:Calnic-Plan.jpg`, `File:Planul fortificatiei din Calnic.jpg` | AB-II-a-A-00196 |
| Valea Viilor | no | none in the main category (subcategories not checked) | SB-II-a-A-12582 |
| Dârjiu | no | not verified | not verified |
| Cincșor | no | `File:Planul fortificatiei din Cincsor, Brasov.jpg` | BV-II-a-A-11634 |
| Mălâncrav | no | `File:Planul bisericii evanghelice din Malancrav.svg`, `File:Planul fortificatiei din Malancrav.svg` | SB-II-a-A-12416 |

Measured: Sketchfab search API, account `cimec`, 15 queries (`work/feas-65/sketchfab_cimec.json`); Commons `categorymembers` API; Wikidata `wbgetentities`. The licences of the Commons plan files were **not checked**. The plans give the ground plan; heights must come from published measures, the INP scan (Prejmer only) or the photos (assumed). The UNESCO nomination file (<https://whc.unesco.org/en/list/596>) was **not read**.

### A.4 Ranking and recommendation

Ranked by readiness first, then by how recognisable the village is without a church model (assumed: the street of gable-end houses, the hill and the green carry the picture; the church as a plain block is the weak point).

1. **Viscri** — ready (99.6 %, 1.2 % missing), the only "ready" village. One street on a slope, the church at the end on a rise, 55 floor counts and 6 half-hip tags in OSM, the ring mapped (as `barrier=wall`). Recognisable without a church model: medium (the white church is the landmark). Needs the GLO-30 tile N46 E025 pinned (downloaded here, not pinned).
2. **Biertan** — one step (96 %, 8 % missing: barns). The most famous site. The church on its hill with three rings dominates the picture, so it needs the church model more than Viscri. OSM has 4 defensive towers and a bell tower, and the rings as `barrier=wall` (22 raw objects within 120 m).
3. **Saschiz** or **Prejmer** — one step (barns, 12 to 13 % missing). Saschiz: the Sighișoara-like clock tower stands apart from the church; Prejmer: flat and large, but it has the only INP scan, which can check the model family.

Blocked for now: Câlnic (match fails; needs the area transfer), Dârjiu (barns missing in OSM), Valea Viilor (OSM nearly empty).

**Order of work (proposal):**

1. Viscri bare, 1.5 km tiled, `aerial` on, no new code. It shows if the village picture works (hipped roofs on free houses, orchards, the 30 m hill).
2. If the picture works: a small roof rule for free-standing gable-end houses, and `barrier=wall` near a landmark for the ring walls. Each with screenshots.
3. A spec for the fortified-church family (A.3), then Viscri and Biertan models; Prejmer later, checked against its INP scan.
4. Biertan accepts the barns as missing (one step), or someone maps them in OSM. Do not use `eubucco_fill` in villages (flat roofs).

One more village gap (read): `facades.py` skips the window pattern only for named types (`barn`, `shed` and others). Village barns are tagged `building=yes` (409 of 450 outlines in Biertan are `yes`, measured), so barns get windows. A size or depth rule would be new code (assumed small).

---

## Part B — Yogyakarta, Indonesia

**Window.** Centre lon 110.3640, lat −7.8020 (my choice: between the Kraton and the south end of Malioboro). Squares of 1.5 km and 2.5 km in UTM 49 S (EPSG:32749). The 1.5 km square holds the Kraton and the south end of Malioboro (Titik Nol). Taman Sari (about −7.810) lies just outside its south edge; the 2.5 km square holds all three (assumed from the coordinates; not checked against the outlines).

### B.1 Footprints (measured)

- **Extract.** Geofabrik `asia/indonesia/java-latest.osm.pbf` → `java-261217.osm.pbf`, **900,736,519 bytes**, Last-Modified 2026-12-18, sha256 `e648a2e2…a588f8a6`. The whole of Indonesia is 1,744,674,578 bytes. Use the Java extract (half the size).
- **OSM buildings:** **8,947** in the 1.5 km square, 28,332 in the 2.5 km square. That is about 4,000 buildings per km², against 833 in the 1 km window of Brașov and 1,650 in Sighișoara (`docs/evidence/coverage-matrix.json`). Median outline 80 m² (90th percentile 200 m²). OSM outlines cover 47 % of the square. 99 % are `building=yes`.
- **Completeness.** Microsoft footprints (release 2026-02-03, quadkey 310013122, 55 MB): 1,890 polygons in the 1.5 km square, with about the same area as OSM (1.12 against 1.06 km²), but larger (median 161 m²): Microsoft merges the dense houses into blocks. Microsoft area that OSM does not have: **1.7 %** of the OSM area (1.5 % in the 2.5 km square). By the project rule (≤ 5 %), OSM is complete here. 6,801 of 8,947 OSM outlines (76 %) are at least half covered by Microsoft polygons. I did not compare against imagery: no open image covers the window (B.4).
- **Tags.** `height` on 656 buildings (7.3 %), `building:levels` on 332 (3.7 %; 244 of them are 1 level), `roof:shape` on 538 (6.0 %; 508 `hipped`). The height values cluster at 6 to 8 m (`7.5` is the most common value). `building:part`: 7.
- **Trees and green:** 181 `natural=tree` nodes; parks, woods and grass 4.5 ha (in the 1.5 km square).

### B.2 Heights

EUBUCCO does not cover Indonesia (from project docs).

| Source | What it holds for the window | Licence | Use? |
|---|---|---|---|
| **3D-GloBFP** | The pinned folder `sources/3d-globfp/` holds **only the Europe archive `Portugal_Romania_San_Marino.rar` (Romania extracted)**; nothing for Indonesia (measured). The global v2 is on figshare by grid cell; Yogyakarta is grid 2210 (110.0–111.25 E, 8.75–7.5 S), file `2210_110.0_-8.75_111.25_-7.5_ID.zip`, 533,948,679 bytes, 7,116,069 polygons (measured). In the 1.5 km square: 11,829 polygons, height median **4.7 m, 10th to 90th percentile 4.3 to 5.4 m**. One-to-one match with OSM (IoU ≥ 0.65, unique): **849 of 8,947 (9.5 %)** (measured). | CC BY 4.0 on the Zenodo concept record 15487006 (measured, API); the figshare article states no licence (API value `null`, measured) | **No.** Almost one value for all buildings, and few matches. It adds nothing over a default. |
| Microsoft building heights | All 1,890 polygons in the square have `height = -1` (no estimate) (measured) | CDLA Permissive 2.0 (from project docs) | No: no heights here. |
| GlobalBuildingAtlas | Global 3 m height raster and LoD1 | Heights and LoD1: **CC BY-NC 4.0** (from project docs, `docs/data-sources.md` §3) | No: non-commercial. |
| GHSL built-up height (GHS-BUILT-H) | 100 m grid, 2018 | reuse with acknowledgement (from project docs) | No for buildings: too coarse. A check of the district mean at most. |
| Google Open Buildings 2.5D Temporal | covers South-East Asia; 4 m effective resolution, yearly 2016–2023 (from project docs, `docs/guide/sources-worldwide.md` §2.5, checked there on 2026-12-15) | CC BY 4.0 or ODbL, at your choice (same) | **Excluded** by the project rule on Google, unless the owner decides otherwise. |

**What the chain needs to accept a non-EUBUCCO estimate (read):** `heights: {source: none}` works today (brief 42). An estimate from another file needs an adapter that returns the rows of `heights.load_eubucco` (`porting-gaps.md` gap 3, step 4), a new `height_method` value in `docs/specs/scene-contract.md` (the values `eubucco_estimate` and `eubucco_area` name EUBUCCO), a label in `viewer/src/labels.ts`, and a credit entry in `build._credits`. EUBUCCO is named in `build.py` (`eubucco_region`, `_eubucco_fill`, `_credits`), `heights.py` and `fetch.py`. **For Yogyakarta no candidate source is worth an adapter** (table above), so the first scene uses OSM `height` (7 %), OSM levels (4 %) and the default.

**Default height.** 8 m without levels is too tall for the one-storey kampung houses (assumed: 3D-GloBFP says about 4.7 m, the OSM tags 6 to 8 m, probably to the ridge). Optional `heights.default_m` and `level_m` keys (gap 7) are not built. They are a small config change.

### B.3 Terrain (measured)

GLO-30 tile S08 E110 exists (46,029,148 bytes, downloaded). In the 1.5 km square the DSM runs from 94 to 123 m (5th–95th percentile range 13.9 m); the north edge is about 10 m higher than the south edge (0.7 %). In the 2.5 km square: 21 m range, about 19 m north to south. The two river valleys (Code, Winongo) lie near the east and west edges (assumed from the map). GEDTM30 covers 65° S to 85° N (from project docs). **The terrain is gentle; it matters little.** Either `glo30` or `gedtm30` works.

### B.4 Aerial image

- **OpenAerialMap:** 27 images in a 0.4° box around the city, **0 in the window** (measured, API `meta?bbox=110.34,-7.83,110.39,-7.78`). The nearest are drone images of the UGM campus, 3 km north (2017–2020). OAM imagery is CC BY 4.0 (from project docs).
- **BIG (Badan Informasi Geospasial):** I found no open download of a 0.5 m orthophoto with terms that allow derivation (not verified; one web search; a snippet says that the BIG revenue regulation PP 49/2019 lists paid geospatial products, <https://peraturan.go.id/files/pp49-2019bt.pdf>, not read).
- Esri, Bing, Google: not allowed (project rule, from project docs).
- **So the scene has no aerial stages:** palette roofs, no trees from the photo, no yard green, no ground tint. With 4.5 ha of mapped green and 181 tree nodes, the city looks bare and grey-red, although the real kampungs have many trees (assumed). The palette red and brown tile tones fit Javanese clay roofs better than one would expect (assumed); corrugated metal roofs would be missing.

### B.5 Fit of our rules (read; effects assumed)

| Topic | What is wrong for Yogyakarta | Config or code |
|---|---|---|
| Default heights | 8 m for an untagged building; kampung houses are about 4 to 5 m | config, after a small code change (`heights.default_m`, gap 7) |
| Roof rules | Most roofs are hipped clay tile (`limasan`); 508 of 538 roof tags say `hipped`, and the tag rule handles them. The row-aware skeleton puts vertical gables on party walls; in dense kampungs that is mostly right. **Joglo** roofs (a steep high centre over a shallow outer roof) and the tiered `tajug` mosque roofs need new roof types | joglo/tajug: new code, or landmark models |
| Kraton pavilions (`bangsal`, `pendopo`) | open-sided halls on columns; the pipeline gives walls with windows. `building=roof` is dropped by `features.py` today | new code (an open-hall part) or landmark models |
| Window shader | rows of European windows on every wall; kampung houses have few windows | config if a type list is enough; else code |
| Palette | probably acceptable for clay roofs; no tone for metal sheet | config |
| Trees | `forest.py` puts one generic crown; tropical trees (palms, the banyans of the alun-alun) look different | new code (a second tree form), small |
| Landmarks | Kraton, Taman Sari, Masjid Gedhe, Tugu: none has a model or a scan in the project | new specs and code, like every town |
| Density | 9,000 buildings in 1.5 km, 5 times the Brașov density; the roof solver runs once per building | no change expected; build time and tile size not measured |

### B.6 Does it encumber us?

**What is already region-neutral (brief 42, from project docs):** `crs`, `osm.url`, `heights.source: none`, `terrain.source: glo30`, a separate `sources_lock` per town, the credits list only the used sources, the deploy check needs EUBUCCO only when a height uses it. Luxembourg built with these keys.

**What is still Romanian:** the viewer text (`<html lang="ro">`, `labels.ts`, card texts; gap 8), the roof name prefixes and heritage keys (gap 6; no failure), the default heights (gap 7), the aerial stage (refuses a CRS other than EPSG:3844; off is fine). Not tested: a town outside Europe, a UTM south zone (EPSG:327xx) (`docs/backlog.md`, porting line).

**Estimate of the first bare scene (assumed):**

- Downloads: 0.9 GB (Java extract) + 46 MB (GLO-30) + a small GEDTM30 window. Disk about 1 GB. (Already on the data disk in `work/feas-65/yogya/`, not pinned.)
- Agent work: 2 to 4 hours for `town.yaml`, the build at 1.5 km tiled, the screenshots and the fixes of what breaks first (the southern UTM zone and the density are the risks). Plus 1 to 2 hours for `heights.default_m`. Plus 4 to 8 hours for an English strings table in the viewer, if foreign visitors must read the card.
- Result: a dense field of low hipped roofs with 7 % tagged heights, no aerial detail, no landmarks. Recognisable from the street grid and the Kraton square, not from the buildings (assumed).

**Cost to keep a second country working (assumed):** one more `town.yaml` and lock file in the two-builds check (the Java extract is 0.9 GB, so each re-pin is a large download); a test that a non-EUBUCCO, non-3844 town builds (Luxembourg already covers most of it); each change to a Romania-tuned rule (roof colour, aerial, windows) must keep the Yogyakarta look acceptable, or the town must switch the rule off. The main cost is attention: rules tuned for Saxon towns will look wrong there, and every look brief would need a second check.

**Recommendation: do not do it now. Do it after one specific refactor, if the owner still wants it.** The data allow a bare scene (OSM footprints are complete), but no open height source and no open image exist for the centre, so the scene would show what our project does least well (heights by default, no aerial detail), and the Javanese buildings need new roof and pavilion code. The refactor first: `heights.default_m` / `level_m` (gap 7) and the viewer strings table (gap 8). Both help every foreign town. Then a bare Yogyakarta at 1.5 km in about half a day of agent work, as a porting test, not as a showcase.

---

## Decisions for the owner

1. **Villages: start with Viscri?** A bare Viscri at 1.5 km with the aerial stages, no new code. If yes, Biertan next, and then a spec for the fortified-church family. (Recommended: yes.)
2. **Barns missing in OSM (Biertan, Saschiz, Prejmer, Dârjiu):** accept the gap, or map the barns in OSM (manual work by people, not by the pipeline). Do not use `eubucco_fill` in villages: it gives flat roofs.
3. **Ring walls tagged `barrier=wall`** (Biertan, Viscri, Saschiz, Dârjiu): allow the walls stage to read `barrier=wall` near a landmark? It is a small change, but it touches the walls rule.
4. **Yogyakarta:** wait until `heights.default_m` and the English viewer text exist, then build it as a porting test? Or drop it? (Recommended: wait.)
5. **Google Open Buildings 2.5D** is the only height source with real values for Yogyakarta. The project rule excludes it. Keep the rule? (Recommended: keep it.)

## What I did not check

- The accuracy of any EUBUCCO height in the villages (the match only proves that a row exists).
- The licences of the Commons plan files; plans for Biertan and Dârjiu (Commons search answered "too busy"); the UNESCO nomination file.
- Footprint completeness by eye in 11 of the 15 villages (overlays exist for all 15 in `work/feas-65/ortho/`; I looked at Viscri, Biertan, Dârjiu and Câlnic).
- The church-mound measure: the 30 m DSM includes the church, so the numbers in A.2 are not the mound height.
- Yogyakarta: footprints against any image; the Kraton outlines and names; the BIG terms; a real build (southern UTM zone, density, build time); the CRS of the 3D-GloBFP shapefile beyond its `.prj` (WGS 84) and only the first ring of each polygon was read.
- Nothing is pinned. The downloads stay in `work/feas-65/` and can be deleted (3.4 GB on disk, measured with `du`, including the unpacked 3D-GloBFP grid file).
