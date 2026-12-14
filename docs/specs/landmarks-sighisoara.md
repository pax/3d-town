# Spec — Sighișoara: scene and landmarks

Status: ready for implementation · Author: brief 17 research · 11 December 2026

This file is self-contained. It uses only the common rules of `landmarks.md`: §1 (frame, suppressed objects, primitives, output) and §7 (evidence, `axis_fold`, `loft`, `arch`, rotated box, budget).
Each value carries a label: **measured** (OSM geometry, terrain or a Commons photo, in this session), **published** (a source states it), or **assumed** (my choice). Photo values are rough: about ±10 %.

## 1. Scene

### 1.1 Data

- OSM: extract of the pinned `romania-latest.osm.pbf` (sha256 `09719ad0…`), box lon 24.765 … 24.820, lat 46.200 … 46.240, made with `osmium extract -s smart`. Copy: `/Volumes/geana/NAS-devbox/3d-cities/research/landmarks-17/osm/sighisoara-4km.osm.pbf` (sha256 `7da0a17e…`). 8,241 building areas.
- Terrain: GEDTM30 v1.2 window by `/vsicurl`, recipe of `terrain.md` §4: lon 24.7718 … 24.8138, lat 46.2051 … 46.2351, 108 × 151 cells; min, median, max 338.3, 380.6, 543.5 m. Copy: `research/landmarks-17/terrain/gedtm30_sighisoara_window.tif` (sha256 `c7cdf3d3…`). Not pinned in `sources/` yet, and not checked against GLO-30 (the N46E024 tile is not in `sources/`). The build agent must pin a window and run the check of `terrain.md` §6 first.
- Projection pyproj EPSG:4326 → EPSG:3844, as for Brașov.

### 1.2 Centre (measured)

The citadel is the union of the 7 `barrier=city_wall` ways. Their convex hull has 87,252 m², spans 309 m (E–W) × 472 m (N–S), and its centroid is lon 24.79194, lat 46.21933. Piața Cetății (the citadel square) has its centroid at lon 24.79257, lat 46.21998, 85 m NE of it.

**Centre: lon 24.7919, lat 46.2193** (the hull centroid, rounded). Terrain there: 387.5 m.

### 1.3 Size (measured)

| Scene, centred on the hull | Buildings | With `height` or `building:levels` | Terrain min … max (relief) | Citadel inside |
|---|---|---|---|---|
| 500 m (schema 1) | 556 | 25 | 342.5 … 432.7 m (90 m) | 100 %, but only 10 … 15 m margin N and S |
| 700 m | 877 | — | 90 m | 100 % |
| 1,000 m | 1,714 | — | 90 m | 100 % |
| **1,500 m (schema 2, 3 × 3 tiles of 500 m)** | **3,745** | 26 | 342.0 … 478.1 m (136 m), median 356.1 m | 100 % |

Centred on Piața Cetății instead: 500 m gives 535 buildings and cuts 5 % of the citadel (84 m relief); 1,500 m gives 3,603 buildings (130 m relief). So I keep the hull centroid.
Inside the hull: 263 buildings, terrain 368.5 … 432.6 m (median 383.4 m).

**Recommendation: the tiled 1.5 km scene** (`size_m: 1500`, `tile_m: 500`, `buffer_m: 0`, `forest: true`, `eubucco_region: RO12`; Mureș county is in the Centru region RO12).

- The centre tile is the 500 m scene. It loads first, so the first view costs the same.
- A 500 m square cuts the outer slopes of the citadel hill 10 … 15 m beyond the wall, and it drops the lower town: Piața Hermann Oberth, the river Târnava Mare, the views up to the hill. A visitor sees the citadel from below; the 500 m scene has no "below".
- 3,745 buildings is 66 % of Brașov's 5,709. The Brașov pipeline handles that.
- Only 26 buildings have a tagged height. Heights come from EUBUCCO RO12 and the defaults (`docs/data-sources.md`).
- The citadel hill and the Dealul Școlii are wooded. Keep `forest: true`.

## 2. Common rules for Sighișoara

### 2.1 Frames and guards

Frame rule of `landmarks.md` §1.1. Origin of the scene: lon 24.7919, lat 46.2193.

| Landmark (YAML key) | Outline way | Measured area | `a` (u from east, CCW) | `u` points to | `v` points to | Centroid (east, north) from origin | Rectangle sides, ratio | `axis_fold` |
|---|---|---|---|---|---|---|---|---|
| Turnul cu Ceas (`turnul_cu_ceas`) | way/264048674 | 302.4 m² | −54.58° | bearing 144.6° (SE, the lower town) | bearing 54.6° (NE) | (+111.91, −5.53) m | 26.71 × 18.66 m, 1.43 | no |
| Biserica din Deal (`biserica_din_deal`) | way/264051096 | 1,090.8 m² | +21.15° | bearing 68.8° (ENE, the choir) | bearing 338.8° (NNW) | (−102.64, −184.86) m | 57.73 × 28.22 m, 2.05 | no |
| Biserica Mănăstirii (`biserica_manastirii`) | way/240337345 | 780.6 m² | −20.24° | bearing 110.2° (ESE, the choir) | bearing 20.2° (NNE) | (+121.65, +39.15) m | 44.29 × 19.52 m, 2.27 | no |
| Scara acoperită (`scara_acoperita`) | way/19545147 (a line) | — | −114.29° | bearing 204.3° (SSW, up the stairs) | bearing 114.3° (ESE) | first node (−22.00, −39.49) m | length 104.45 m | — |

Guard: as `landmarks.md` §1.1 (area 2 %, angle 1°). For the Scara: length 2 %, bearing 1° (§6.1).

Suppressed objects: only the outline way itself. Measured: no other building or `building:part` has its representative point inside an outline buffered 1 m. Neighbours that touch stay generated buildings: way/264045088, way/264045127, way/264045146 and way/264047011 touch Turnul cu Ceas. Way/264045088 (58.7 m²) fills the courtyard notch of the clock tower outline.

### 2.2 Terrain under the outlines and the floor level

The ground under three outlines rises more than 3 m (measured; GEDTM30 window of §1.1, bilinear, samples every 2 m on the outline). Values are the terrain above `z_base` at the outline vertices.

| Landmark | `z_base` | Relief | Low side | High side |
|---|---|---|---|---|
| Turnul cu Ceas | 370.4 m | 8.2 m | SE end (`u` 12.7 … 14.8): 0.0 … 0.5 m; E block 0.1 … 2.6 m | NW face (`u` ≈ −10.8): 7.0 … 8.2 m; N wing 4.5 … 6.3 m; S wing 4.6 … 6.4 m |
| Biserica din Deal | 423.7 m | 9.4 m | E end (`u` 26 … 32): 0.0 … 1.1 m | S side west of `u` −1: 8.0 … 9.5 m; W end 3.0 … 7.9 m; N side 3.0 … 4.6 m |
| Biserica Mănăstirii | 372.3 m | 9.3 m | E end (`u` 21.4 … 23.7): 0.0 … 0.8 m | W end (`u` −20.6): 8.9 … 9.3 m; S middle (`u` 4.4) 5.3 m |
| Scara acoperită | 390.9 m | 26.9 m | bottom (NE) | top (SW); profile in §6.2 |

**Decision: a level floor, not an eave rise per vertex.** A church and a gate tower have level eaves. An eave that follows the terrain would tilt the roofs by 8 … 9 m. The bastion of `landmarks.md` §17.1 is a different case: its wall top follows the slope. Here GEDTM30 also smooths the hill edges. The photos show level ground along the walls of both churches (photos DE2, MA1).

New YAML key **`floor_m`** (default 0):

- The heights of the tables are above the floor. The generator adds `floor_m` to every height.
- A part that the table starts at `h 0` starts at the foot: absolute `z_base − foot_m`. So nothing floats, and the downhill side shows a tall plinth (the hill or the terrace).
- `buildings.json`: `height_m` and `eave_m` above the floor; `floor_m` as for generated buildings (`terrain.md` §10). The viewer then shows 64 m for the clock tower.
- Brașov landmarks keep `floor_m` 0.

Values (measured, terrain at a reference point minus `z_base`):

| Landmark | Reference point | `floor_m` | Burial on the high side | Plinth on the low side |
|---|---|---|---|---|
| Turnul cu Ceas | centre of the tower (CT1) | 6.7 | 0.9 m at the NW face | up to 6.7 m (annex, SE end) |
| Biserica din Deal | outline centroid | 6.7 | up to 2.8 m (SW corner) | up to 6.7 m (choir end) |
| Biserica Mănăstirii | outline centroid | 6.1 | up to 3.2 m (W end) | up to 6.1 m (choir end) |

The floor rule of `terrain.md` §11 gives 5.0 m for all three. That buries the high side by 3.2 … 4.5 m. A landmark stands where its ground is, so I take the reference point instead.

### 2.3 Primitives

Only the primitives of `landmarks.md` §1.3 and §7.4: `prism`, `box`, `frustum` (repeated vertices allowed), `hip_roof`, `gable_roof`, `cone`, `loft` (a height for each vertex allowed, §17.1), `octagon`, `slab`, `panel`, `place`. Two pipeline extensions are new: `floor_m` (§2.2) and the line anchor (§6.1). No new primitive.

### 2.4 Footprint check (measured)

Script `verify17.py` (§9) tests every part footprint of §3 … §5 with shapely against its outline in the frame. All parts pass: the largest distance outside is 0.00 m (tolerance 0.02 m). Output: `research/landmarks-17/verify_out.txt`.

## 3. Turnul cu Ceas (the Clock Tower)

### 3.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Outline | 55-vertex outline of the whole gate complex: the tower, the gate buildings, a courtyard notch on the SE side (`u` −2.5 … 8.5, `v` −4.3 … 1.4). OSM tag `height=64`. | measured | OSM |
| Gate passage | way/19546136 (`tunnel=building_passage`) runs along `u` from (−11.0, 1.0) to (−2.0, 0.8), then to the street (way/19546062) at the SE. Piața Muzeului (way/31962069) lies to the NW. | measured | OSM |
| Total height | 64 m | published | OSM `height=64`; Wikidata Q1557132; `https://en.wikipedia.org/wiki/Sighișoara_Clock_Tower`; `https://ro.wikipedia.org/wiki/Turnul_cu_Ceas_din_Sighișoara` (CC BY-SA 4.0) |
| Height split | 30 m to the "base of the roof", 34 m of roof | published | en Wikipedia |
| Base | 12 × 8.66 m; walls 2.35 m thick | published | en Wikipedia |
| Tower box | `u −10.75 … −2.55` (8.2 m), `v −8.35 … 3.65` (12.0 m). The passage crosses the box at `v` 0.8 … 1.0. | measured (OSM: 12 m wide as published; the deepest box of that width between the west edge and the courtyard notch; my reading of an irregular outline) | OSM |
| Storeys | five storeys; the third storey has machicolation consoles; the fifth storey is set 1.4 m in, with an open gallery around it | published | `https://hu.wikipedia.org/wiki/Segesvári_óratorony` (CC BY-SA 4.0) |
| Roof | baroque roof of 1677, glazed tiles (1894); a pyramid with a lantern, two onions and a spire; four corner turrets 12.5 m high; a gilded ball of 1 m | published | en, hu Wikipedia |
| Clock faces | two, NW (upper town) and SE (lower town); 2.3 m (en), 2.40 m (ro); 2.35 m in photo CT1 | published; measured | en, ro Wikipedia; photo CT1 |
| Heights (photo CT1) | slotted storey 21.7 … 26.6 m; clock centre 28.2 m; parapet 30.0 … 31.4 m; roof eave 32.7 m; pyramid top 39.1 m; lantern 39.1 … 41.7 m; onion 41.7 … 46.5 m (4.8 m wide at 43.9 m); small onion 48.4 … 51.2 m (2.5 m wide at 49.7 m); spire base 52.7 m; ball 61.5 … 62.5 m; top 64.0 m; turret tops 42.5 m | measured (photo CT1: near-frontal SE face, 31 px/m from the 12.0 m face, 26.7 px/m above the eave; slotted storey from photo CT2) | photos CT1, CT2 |
| Colours | light ochre stone and plaster; roof of red, yellow and green glazed tiles (reads as brown-red at a distance); dark metal onions and spire; gold ball | measured (photos) | photos CT1 … CT3 |

Photo CT1: `https://commons.wikimedia.org/wiki/File:Sighisoara_Uhrturm.JPG` (Dominik Tefert, CC BY-SA 3.0). Photo CT2: `https://commons.wikimedia.org/wiki/File:Sighișoara_Clock_Tower_2026.jpg` (Irimia florin, CC BY-SA 4.0). Photo CT3: `https://commons.wikimedia.org/wiki/File:Clock_Tower,_Sighisoara_(54933917800).jpg` (Jocelyn Erskine-Kellie, CC BY-SA 4.0), oblique, for the arrangement only.

Conflicts:

- Base depth: 8.66 m published, 8.2 m in the model. The outline allows 8.2 m with the passage inside the box. I keep the outline.
- "Base of the roof" at 30 m: I read it as the top of the masonry (the gallery floor). The timber crown of 1677 (gallery, arcade, roof) is the 34 m "roof". Photo CT1 agrees within 7 %, and 30 + 12.5 = 42.5 m for the turret tops matches the photo (42.7 m).
- Overhang: the real roof eave overhangs the gallery by about 0.6 m. An overhang would leave the outline by 0.3 … 0.6 m on the NW and SE faces. I omit it.

### 3.2 Decomposition (frame of §2.1; `u` SE to the lower town, `v` NE; `floor_m` 6.7; tower centre (−6.65, −2.35))

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| CT1 | Shaft | `box u −10.75 … −2.55`, `v −8.35 … 3.65`, `h 0 … 21.7` | ochre `#D2C3A0` |
| CT2 | Machicolation storey | the CT1 rectangle, `h 21.7 … 26.6` | darker `#B8A784` |
| CT3 | Clock storey | the CT1 rectangle, `h 26.6 … 30.0` | ochre `#D2C3A0` |
| CT4 | Clock faces (2) | `panel` 2.35 × 2.35 m, centre `h 28.2`, centred at `v −2.35`, on the NW face `("u", −10.75, −1)` and the SE face `("u", −2.55, +1)` | dial `#2F3A4A` |
| CT5 | Parapet | the CT1 rectangle, `h 30.0 … 31.4` | ochre `#D2C3A0` |
| CT6 | Gallery (arcade in shadow) | `box u −9.35 … −3.95`, `v −6.95 … 2.25` (CT1 inset 1.4 m), `h 31.4 … 32.7` | dark `#4A3B2E` |
| CT7 | Roof skirt | `frustum`: the CT1 rectangle at 32.7 → rectangle `u −8.95 … −4.35`, `v −6.55 … 1.85` (inset 1.8 m) at 34.0 | tiles `#8C5A3C` |
| CT8 | Pyramid | `frustum`: the CT7 top rectangle at 34.0 → square `u −8.80 … −4.50`, `v −4.50 … −0.20` (4.3 m) at 39.1 | tiles `#8C5A3C` |
| CT9 | Lantern | `prism` `octagon` r 2.33 centred (−6.65, −2.35), `h 39.1 … 41.7` | metal `#5C5A55` |
| CT10 | Onion | `frustum` `octagon` r 2.33 at 41.7 → r 2.60 at 43.9; `frustum` r 2.60 at 43.9 → r 0.60 at 46.5 | metal `#5C5A55` |
| CT11 | Neck | `prism` `octagon` r 0.60, `h 46.5 … 48.4` | metal `#5C5A55` |
| CT12 | Small onion | `frustum` `octagon` r 0.60 at 48.4 → r 1.35 at 49.7; `frustum` r 1.35 at 49.7 → r 0.30 at 51.2 | metal `#5C5A55` |
| CT13 | Spire | `prism` `octagon` r 0.30, `h 51.2 … 52.7`; `cone` `octagon` r 0.45 at 52.7 → apex 61.5 | metal `#5C5A55` |
| CT14 | Finial | as `_finial`: ball `octagon` r 0.50, `h 61.5 … 62.5`; post `box` 0.10 m, `h 62.5 … 64.0`; bar 0.8 m along `v` at 63.4 | gold `#C9A645` |
| CT15 | Corner turrets (4) | centres (−9.65, 2.55), (−3.65, 2.55), (−3.65, −7.25), (−9.65, −7.25): `frustum` square 2.2 m at 32.7 → square 1.0 m at 35.6; `prism` `octagon` r 0.50, `h 35.6 … 36.8`; `frustum` `octagon` r 0.50 at 36.8 → r 0.70 at 37.6; `cone` `octagon` r 0.70 at 37.6 → apex 39.1; spike `box` 0.08 m, `h 39.1 … 42.5` | pyramid `#8C5A3C`; drum and onion `#5C5A55`; spike `#C9A645` |
| CT16 | Gate buildings | `prism` of (outline minus the CT1 rectangle), `h 0 … 5.3`. Compute the polygon with shapely `difference`; measured: one polygon, 61 vertices, 204.0 m². | plaster `#E2D3B4` |
| CT17 | Gate roofs (3) | `hip_roof`, eave 5.3, ridge 7.8: A `u −7.3 … 6.5`, `v 3.9 … 6.4`; B `u 8.5 … 13.3`, `v −2.0 … 6.2`; C `u −2.4 … 2.2`, `v −9.4 … −5.3` | tiles `#A85A3E` |

Highest point: 64.0 m above the floor (70.7 m above `z_base`). Eave: 32.7 m. About 1,010 triangles (CT15 about 380, CT16 about 240).

Checks (measured, `verify17.py`):
- Every footprint lies inside the outline. CT1 stands 0.0 … 0.3 m inside the courtyard edge at `u` −2.55.
- Turrets clear of the roof: each turret square lies inside the CT1 rectangle (centre inset 1.1 m). The skirt CT7 is at most 34.0 m under a turret. CT8 reaches 35.0 m only at the inner corner of the turret square. So the drum, the onion and the spike (35.6 … 42.5 m) stand fully above the roof, and the outer faces of the turret pyramid show from 32.7 m. The inner faces of the pyramid emerge from the skirt, as on the real tower.
- CT16 has its own heights over very different ground: 5.3 m above the floor is 6 … 7.5 m above the N wing ground and 9.4 … 12 m above the E block ground. Assumed; the gate buildings have two to three storeys.

Assumed: the colours, the octagonal plan of the lantern and the onions, the gate building height, the three roof rectangles of CT17.

### 3.3 What a visitor must recognise

- **From the lower town (SE, Str. Turnului):** a tall square tower on the hill edge; a clock under a dark gallery; a steep coloured pyramid roof; four small corner spires around a lantern, an onion, a smaller onion and a needle with a gold ball.
- **From Piața Muzeului (NW):** the same tower, with the gate passage at the foot and the clock face above.
- **From 300 m and from the new town:** the highest point of the town: a needle with four small spires at its base.

### 3.4 Omit

The clock figures and the hands, the machicolation consoles (a colour band instead), windows and loopholes, the roof overhang, the coloured tile pattern, the museum, the courtyard (Zwinger) details, the weathercock (a cross bar instead).

## 4. Biserica din Deal (Church on the Hill)

### 4.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Outline | 99 vertices with the buttresses mapped. Nave `u −25.5 … 12.3`, `v −10.3 … 11.6` (buttresses to −14.9 and 13.3); choir `u 12.3 … 26`, `v −7.1 … 5.7`; polygonal apse to `u` 32.2 | measured | OSM |
| Layout | gothic hall church, 1345–1525; length 53 m, the choir one third; north aisle 5.2 m wide, south aisle 3 m; crypt under the choir; portals N (1495) and S (1525); a romanesque chapel and a donjon inside the walls | published | `https://ro.wikipedia.org/wiki/Biserica_din_Deal_din_Sighișoara` (CC BY-SA 4.0) |
| Bell tower | square base 11 m; prism 24 m; 42 m with the roof, the lantern (foișor) and the spire; the spire leans and is curved | published | ro Wikipedia |
| Tower position | at the west end, on the axis; it rises 1 m above the nave ridge and 6 … 7 m above the slopes beside it; low hipped roof, a dark open lantern, a red tiled needle spire with a ball | measured (photos DE1, DE2) | photos |
| Tower box | `u −23.4 … −12.4`, `v −5.5 … 5.5`; its west face is 0.2 m in front of the nave roof end | measured (OSM west edge; the box is 11 m as published) | OSM |
| Nave | eave 12.0 m, ridge 23.0 m (the ridge meets the tower 1 m below its 24 m top) | measured (photo DE2, ±15 %) and assumed pitch | photo DE2 |
| Choir | eave 12.0 m (as the nave in photo DE3), ridge 19.5 m (pitch 55°); steep polygonal hip over the apse; buttresses about two thirds of the wall | measured (photo DE3, ±15 %); assumed pitch | photo DE3 |
| Height split of the tower | hipped roof 24.0 … 26.0 m, lantern 26.0 … 29.6 m (3.5 m wide), spire 29.6 … 41.3 m, ball and spike to 42.0 m | proportions measured (photos DE1, DE2); total published | photos; ro Wikipedia |
| Colours | cream-ochre plaster, stone plinth, red-brown tiles on the nave, darker tiles on the choir, dark wooden lantern | measured (photos) | photos |

Photo DE1: `https://commons.wikimedia.org/wiki/File:Bergkirche_Sighişoara.jpg` (Diether, CC BY-SA 3.0), from the west below the hill. Photo DE2: `https://commons.wikimedia.org/wiki/File:Biserica_din_deal,_Sighișoara_02.jpg` (Nicubunu, CC BY-SA 3.0 ro), north side. Photo DE3: `https://commons.wikimedia.org/wiki/File:Biserica_din_deal,_Sighișoara_01.jpg` (Nicubunu, CC BY-SA 3.0 ro), the choir from the east.

Conflict: photos DE1 and DE2 look up steeply. They put the roof, the lantern and the spire at 8 … 10 m above the 24 m tower top, not 18 m. A steep view shortens the top parts by about half. I keep the published 42 m and use the photos only for the proportions of the three top parts.

### 4.2 Decomposition (frame of §2.1; `u` ENE to the choir, `v` NNW; `floor_m` 6.7)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| DE1 | Walls and buttresses | `prism` of the whole outline, `h 0 … 9.0` | plaster `#E6D7B5` |
| DE2 | Upper walls | `prism` of (−23.2, −10.05), (12.25, −10.05), (12.25, −5.6), (26.0, −5.6), (27.6, −4.5), (29.5, −2.6), (29.8, 1.5), (28.9, 2.4), (27.3, 4.3), (26.0, 4.85), (12.25, 4.85), (12.25, 11.25), (−23.2, 11.25), `h 9.0 … 12.0` | plaster `#E6D7B5` |
| DE3 | Nave roof | `gable_roof` on `u −23.2 … 12.25`, `v −10.05 … 11.25`, ridge along `u`, eave 12.0, ridge 23.0 | tiles `#9C5238` |
| DE4 | Choir roof | `gable_roof` on `u 12.25 … 26.0`, `v −5.6 … 4.85`, ridge along `u`, eave 12.0, ridge 19.5 | tiles `#7A4E3A` |
| DE5 | Apse roof | `cone`: base (26.0, −5.6), (27.6, −4.5), (29.5, −2.6), (29.8, 1.5), (28.9, 2.4), (27.3, 4.3), (26.0, 4.85) at 12.0; apex (26.0, −0.375) at 19.5 | tiles `#7A4E3A` |
| DE6 | Tower | `box u −23.4 … −12.4`, `v −5.5 … 5.5`, `h 0 … 24.0` | plaster `#E6D7B5` |
| DE7 | Tower roof | `frustum`: the DE6 rectangle at 24.0 → square `u −19.65 … −16.15`, `v −1.75 … 1.75` at 26.0 | tiles `#9C5238` |
| DE8 | Lantern | `box u −19.65 … −16.15`, `v −1.75 … 1.75`, `h 26.0 … 29.6` | dark wood `#4A3B2E` |
| DE9 | Spire | `frustum` (squinch): the DE8 rectangle grown 0.4 m at 29.6 → `octagon` r 1.0 centred (−17.9, 0.0) at 31.0; `cone` `octagon` r 1.0 at 31.0 → apex 41.3 | tiles `#9C5238` |
| DE10 | Finial | ball `octagon` r 0.30, `h 41.3 … 41.8`; spike `box` 0.08 m, `h 41.8 … 42.0` | metal `#5C5A55` |
| DE11 | South lean-to | `frustum`: bottom ring (13.2, −10.3), (17.6, −10.3), (17.6, −5.6), (13.2, −5.6) at 9.0 → top ring (13.2, −5.6), (17.6, −5.6), (17.6, −5.6), (13.2, −5.6) at 11.0 | tiles `#9C5238` |

Highest point: 42.0 m above the floor. Eave: 12.0 m. About 600 triangles (DE1 about 390, from the 99-vertex outline).
Checks (measured): every footprint lies inside the outline. The tower shows 1.0 m of wall above the nave ridge and 6.7 … 7.3 m above the roof slopes at its sides.
Flat leftovers at 9.0 m: the strips west of `u` −23.2 beside the tower (about 2 m wide) and the buttress tops. Accepted.
Assumed: the roof pitches, the tower on the axis, the lean-to on the south annex (`u` 13 … 18), the colours. Omitted on purpose: the lean of the spire.

### 4.3 What a visitor must recognise

- **From Piața Cetății and the clock tower (NE, below):** on the highest hill, a long church with a big red roof; at the west end a square tower that barely clears the ridge, with a small dark lantern and a thin red spire.
- **From the lower town and the north bank:** the church above the trees, with the steep dark choir roof at the east end.
- **From 300 m:** a long roof with a needle at its west end, 50 m above the citadel square.

### 4.4 Omit

Buttress tops and set-offs, windows, portals, the crypt entrance, the cemetery and its wall, the curved and leaning spire, the dormer vents, the trees around the church (the forest layer covers the slopes).

## 5. Biserica Mănăstirii (Monastery Church)

### 5.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Outline | 9 vertices: nave `u −20.6 … 4.4`, `v −10.25 … 9.27`; choir `u 4.4 … 21.4`, `v −7.12 … 9.27`; a block `u 21.4 … 23.7`, `v −7.12 … −0.52` at the SE end. The north wall is straight. | measured | OSM |
| Layout | former Dominican church, gothic hall church 1492–1515; burnt 1676, rebuilt 1678–1679 with galleries; choir to the NE (the axis deviates 4°); length 44.5 m; naves 12.6 and 13.2 m wide; original vaults in the choir and the sacristy | published | `https://de.wikipedia.org/wiki/Schäßburger_Klosterkirche` (CC BY-SA 4.0, after H. Fabini 2013); `https://ro.wikipedia.org/wiki/Biserica_Mănăstirii_din_Sighișoara` |
| Length check | 44.5 m published, 44.3 m in OSM | measured | OSM |
| Width conflict | 12.6 / 13.2 m published (inner widths, I assume) against 19.5 m (nave) and 16.4 m (choir) in OSM, which include the walls and the buttresses. I keep OSM. | measured | OSM |
| Nave | eave 10.5 m; ridge 24.0 m; steep hip at the west end; the east gable wall rises above the choir roof | measured (photo MA2: a door of 2.0 m assumed gives 37 px/m at the west end; roof-to-wall ratio 1.32; ±15 %) | photo MA2 |
| Choir | eave 10.5 m, ridge 21.8 m (same pitch, 54°); polygonal apse with a hipped roof | measured (photo MA1, ±15 %) | photo MA1 |
| Tower | a slender square tower (about 2.7 m) on the north side of the choir, east of the nave gable; shaft to about 24 m, then a pointed spire; ball at about 29 m | measured (photo MA1: 29.5 px/m from the choir eave at 10.5 m; ±15 %); position assumed (±2 m) | photo MA1 |
| Colours | grey-ochre weathered plaster, brown-red old tiles, a reddish tower | measured (photos) | photos |

Photo MA1: `https://commons.wikimedia.org/wiki/File:Biserica_Manastirii_din_Sighisoara.JPG` (Cezar Suceveanu, CC BY-SA 4.0), north side with the choir and the tower. Photo MA2: `https://commons.wikimedia.org/wiki/File:Sighisoara_Biserica_Manastirii.JPG` (Andrei kokelburg, CC BY-SA 3.0 ro), the nave from the north.

### 5.2 Decomposition (frame of §2.1; `u` ESE to the choir, `v` NNE; `floor_m` 6.1)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| MA1 | Walls | `prism` of the whole outline, `h 0 … 10.5` | plaster `#CFC3A6` |
| MA2 | Nave roof | `gable_roof` on `u −14.55 … 4.38`, `v −10.25 … 9.27`, ridge along `u`, eave 10.5, ridge 24.0. Its east gable triangle stands above the choir roof. | tiles `#8E5A44` |
| MA3 | West hip | `cone`: base (−14.55, −10.25), (−20.55, −10.25), (−20.55, 9.27), (−14.55, 9.27) at 10.5; apex (−14.55, −0.49) at 24.0 (its side faces lie in the MA2 slopes) | tiles `#8E5A44` |
| MA4 | Choir roof | `gable_roof` on `u 4.38 … 18.0`, `v −7.12 … 9.27`, ridge along `u`, eave 10.5, ridge 21.8 | tiles `#8E5A44` |
| MA5 | Apse roof | `cone`: base (18.0, −7.12), (21.38, −4.0), (21.38, 6.15), (18.0, 9.27) at 10.5; apex (18.0, 1.075) at 21.8 | tiles `#8E5A44` |
| MA6 | Sacristy roof | `hip_roof` on `u 21.38 … 23.71`, `v −7.12 … −0.52`, eave 10.5, ridge 12.0 | tiles `#8E5A44` |
| MA7 | Tower | `box u 7.2 … 9.9`, `v 5.6 … 8.3`, `h 0 … 24.0` | brick ochre `#B07A5A` |
| MA8 | Spire | `frustum` (squinch): the MA7 rectangle grown 0.2 m at 24.0 → `octagon` r 0.9 centred (8.55, 6.95) at 25.0; `cone` `octagon` r 0.9 at 25.0 → apex 28.8 | tiles `#8E5A44` |
| MA9 | Finial | ball `octagon` r 0.20, `h 28.8 … 29.2`; spike `box` 0.06 m, `h 29.2 … 29.6` | metal `#5C5A55` |

Highest point: 29.6 m above the floor. Eave: 10.5 m. About 170 triangles.
Checks (measured): every footprint lies inside the outline. The tower stands 8.4 … 12.2 m above the MA4 slope at its faces. The nave gable (24.0 m) shows 2.2 m above the choir ridge.
Flat leftovers at 10.5 m: two triangles beside the apse cone (about 5 m² each). Accepted.
Assumed: the tower position along `u` (photo, ±2 m), the roof pitches, the apse shape (OSM has a stepped end, not a polygon), the colours.

### 5.3 What a visitor must recognise

- **From the park on the north side and from Piața Muzeului:** a big, steep, brown-red roof with a hipped west end; a lower choir roof to the east; a slim tower with a needle spire at the junction.
- **From the lower town (E):** the church on the hill edge beside the clock tower, its choir end above the slope.
- **From 300 m:** a large roof mass next to the clock tower, lower than it, with a small spire.

### 5.4 Omit

The buttresses, the two rows of gallery windows, the dormer vents, the chimneys, the low annex at the west end (a separate OSM building or none), the inscription.

## 6. Scara acoperită (the Covered Stairway)

### 6.1 Line anchor (pipeline extension)

The Scara is not a building in OSM. It is way/19545147, `highway=steps`, a straight line of 2 nodes, `step_count=172`, `construction_date=1642`, Wikidata Q25111031. `apply_landmarks` knows only polygon outlines. New YAML keys:

- `anchor: line` and `outline: way/19545147`.
- Frame: origin = the first node (the bottom, NE, at Str. Școlii near Piața Cetății). `u` = the unit vector from the first node to the last node. `v` = `u` turned 90° CCW. `z_base` = terrain at the first node (it is the lowest sample).
- `expect: {length_m: 104.45, bearing_deg: 204.29, start: [−22.00, −39.49]}`. Guard: length 2 %, bearing 1°. Do not fold the angle: the direction matters.
- `_FEATURE_ID` = the fid of the way, so that a click selects it. Suppress nothing. `buildings.json`: `kind: "landmark"`, `height_m` 4.0 (above the stairs), `eave_m` 2.4.
- Measured: the line runs from lon 24.7916161, lat 46.2189441 (scene −22.00, −39.49) to lon 24.7910624, lat 46.2180864 (scene −64.97, −134.70). Other steps continue to the school (way/1307230433 and others); they stay as they are.

### 6.2 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Length | 104.45 m | measured | OSM |
| Rise | 26.9 m (390.9 → 417.8 m) | measured | GEDTM30 |
| Check | 172 steps of 0.156 m rise and 0.61 m run fit 26.9 m and 104.45 m | measured | OSM tags, GEDTM30 |
| Profile (terrain above `z_base` at `u` = 0, 10.44, 20.89, 31.33, 41.78, 52.22, 62.67, 73.11, 83.56, 94.00, 104.45 m) | 0.0, 1.4, 3.5, 5.9, 8.5, 10.7, 13.1, 15.8, 19.5, 23.2, 26.9 m | measured | GEDTM30 |
| Built | 1642 (1656 in the ro infobox); 300 steps at first, 172 (OSM) or 174 (en) now; wooden, covered | published | `https://ro.wikipedia.org/wiki/Scara_acoperită_din_Sighișoara`, `https://en.wikipedia.org/wiki/Scholars'_Stairs` (CC BY-SA 4.0) |
| Section | stone side walls, slatted timber sides, a steep timber gable roof; about 3.2 m wide, eave 2.4 m and ridge 4.0 m above the steps | assumed (photo SA1, inside view, no scale) | photo SA1 |
| Colours | dark brown timber, grey-brown shingles | measured (photo SA1) | photo SA1 |

Photo SA1: `https://commons.wikimedia.org/wiki/File:Scholars'_Stairs.jpg` (Xhulia Likaj, CC BY-SA 4.0).

### 6.3 Decomposition (line frame of §6.1; `u` up the stairs, `v` ESE)

Let `z_i` be the profile of §6.2 at `u_i` (11 points).

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| SA1 | Gallery body | `slab`: the polygon in (`u`, `h`) through (`u_i`, `z_i` − 1.0) for i = 0 … 10, then (`u_i`, `z_i` + 2.4) for i = 10 … 0; extruded along `v` from −1.6 to 1.6 | timber `#5E4632` |
| SA2 | Roof | `loft` of 3 rings, each with 22 vertices in this order: (`u_i`, −1.75) for i = 0 … 10, then (`u_i`, +1.75) for i = 10 … 0. Ring 1: heights `z_i` + 2.4 (eave). Ring 2: the same points with `v` = 0, heights `z_i` + 4.0 (ridge). Ring 3: as ring 1, heights `z_i` + 2.15 (soffit). | shingles `#5A4C40` |

SA2 is a closed shell: ring 1 → ring 2 is the roof, ring 2 → ring 3 the hidden underside, ring 3 → ring 1 a 0.25 m fascia. It overhangs the body by 0.15 m on each side. Highest point: 4.0 m above the stairs (30.9 m above `z_base` at the top). About 220 triangles.
The foot is 1.0 m below the profile, not 0.5 m: the scene terrain mesh can differ from the bilinear profile by up to about 1 m between grid points.

### 6.4 What a visitor must recognise

- **From Piața Cetății and Str. Școlii (bottom):** a dark covered timber gallery that climbs the hill to the SSW.
- **From the lower town and from the Biserica din Deal:** a long straight dark roof line on the wooded slope between the citadel square and the church.

### 6.5 Omit

The steps, the stone walls inside, the slats and the windows, the bend and the landings at the top, the lower and upper doors.

## 7. Citadel towers (short list)

Nine towers remain of fourteen (ro Wikipedia, `Cetatea_Sighișoara`). The clock tower is §3. Values: OSM (measured), relief from GEDTM30 (measured), shapes from en Wikipedia (published, CC BY-SA 4.0). Centroids are metres east and north of the scene origin.

| Tower | OSM | Wikidata | Area, plan | Centroid | Relief | Shape (published) | Is a shared tower model enough? |
|---|---|---|---|---|---|---|---|
| Turnul Croitorilor (Tailors') | way/264045160 | Q25231010 | 123.7 m², 33 vertices, 14.7 × 11.3 m | (−55, +99) | 2.4 m | massive gate tower opposite the clock tower, two passages, two storeys | No: it is a gate with two passages. A small own model (box, hipped roof, two dark arches with `arch`). |
| Turnul Cositorarilor (Tinsmiths') | way/264050077 | Q24971732 | 56.7 m², 8 vertices, 8.6 × 7.2 m | (+26, −121) | 3.9 m | 25 m, four storeys; square base, pentagonal brick trunk, octagonal top storey, hexagonal roof, a small bastion | No: the octagonal top and the tall spire roof are its identity. A small own model. |
| Turnul Cizmarilor (Bootmakers') | way/223840501 | Q25231009 | 102.1 m², 9 vertices, 11.4 × 11.1 m | (+5, +218) | 2.3 m | pentagonal plan, about 10 m across, low; baroque roof with two small lookout turrets (SE and NW) | Partly: the shared model with a hipped roof, plus two small turrets (`_turret`). |
| Turnul Fierarilor (Ironsmiths') | way/223840502 | Q25111028 | 142.9 m², 6 vertices, 14.6 × 9.8 m | (+158, +28) | 4.4 m (+v side high) | trapezoid plan, flanking tower on the wall behind the Monastery Church; two defence storeys; strong roof | Yes, with `floor_m` (relief over 3 m; the town side is high). |
| Turnul Măcelarilor (Butchers') | way/264044894 | Q25305441 | 35.9 m², 14 vertices, 9.5 × 6.6 m | (−138, −62) | 3.2 m | hexagonal plan, three storeys | Yes: the shared model on the outline polygon with a `cone` roof. |
| Turnul Cojocarilor (Furriers') | way/264048661 | Q25111027 | 16.4 m², 5 vertices, 4.6 × 4.0 m | (−130, −31) | 1.2 m | square, four levels, the top level wider with machicolations | Yes. OSM maps it smaller than the published description suggests; check the outline. |
| Turnul Tăbăcarilor (Tanners') | way/264049811 | Q24971882 | 65.4 m², 7 vertices, 11.9 × 6.3 m | (+48, −76) | 3.1 m | square plan, a mono-pitch roof | Yes, with a mono-pitch roof (a `frustum` wedge as PP7 of `landmarks.md` §19.2). |
| Turnul Frânghierilor (Ropemakers') | way/264050905 | Q25111029 | 49.5 m², 9 vertices, 10.0 × 5.1 m | (−149, −175) | 2.9 m | square prism; inhabited (the cemetery keeper's house) on the Dealul Școlii | Yes. |

Shared model (proposal, not specified here): `prism` of the outline to a wall height, then a `hip_roof` on the minimum rectangle or a `cone` on the outline, with one height pair each. It needs a new YAML key `model: wall_tower`, so that many YAML entries use one function. No tower except Cositorarilor (25 m) has a published height. A photo measurement per tower is the next step.

## 8. Budget

| Landmark | Triangles (estimate) | Budget | Raw bytes (estimate, 102 B per triangle) |
|---|---|---|---|
| Turnul cu Ceas | 1,010 | 1,200 | 103 kB |
| Biserica din Deal | 600 | 800 | 61 kB |
| Biserica Mănăstirii | 170 | 300 | 17 kB |
| Scara acoperită | 220 | 300 | 22 kB |
| **Sighișoara, four landmarks** | **about 2,000** | **2,600** | **about 0.2 MB** |

The layer limit of 10,000 triangles per town (`landmarks.md` §7.5) leaves room for the towers of §7 (about 150 triangles each for a shared model).

## 9. Sources

- OSM © OpenStreetMap contributors, ODbL 1.0 (pinned PBF of `sources/SOURCES.json`, extract of §1.1).
- GEDTM30 v1.2 (CC BY 4.0), window of §1.1.
- Wikipedia pages (CC BY-SA 4.0), fetched 2026-12-11: ro `Turnul_cu_Ceas_din_Sighișoara`, `Biserica_din_Deal_din_Sighișoara`, `Biserica_Mănăstirii_din_Sighișoara`, `Scara_acoperită_din_Sighișoara`, `Cetatea_Sighișoara`; en `Sighișoara_Clock_Tower`, `Scholars'_Stairs`, `Monastery_Church,_Sighișoara` and the pages of the eight towers; de `Stundturm_(Sighișoara)`, `Schäßburger_Klosterkirche`; hu `Segesvári_óratorony`. Copies: `research/landmarks-17/web/`.
- Wikidata (CC0): Q1557132, Q18378645, Q25111031 and the tower items of §7.
- Commons photos, licences as listed in §3 … §6. I read proportions only; I copied no geometry. Copies and `LICENCES.txt`: `research/landmarks-17/photos/`.
- No INP scan of Sighișoara exists on Commons or Sketchfab (searched 2026-12-11).
- Scripts (not in git): `/private/tmp/claude-501/s/422993064509/scratchpad/lm17/` (`osm17.py`, `scene17.py`, `relief17.py`, `gedtm17.py`, `verify17.py`, `towers17.py`, `inside17.py`, `commons17.py`). `research/` means `/Volumes/geana/NAS-devbox/3d-cities/research/`.


## Amendments

- 2026-12-15, brief 22: the Scara acoperită is three closed parts (SA1 board walls, SA2 gabled roof, SA3 posts); six wall towers have new values from Commons photos; `wall_tower` may combine `corbel` and `roof: pyramid`. The text is in `docs/specs/landmarks.md` §24; the values are in `towns/sighisoara/overrides/landmarks.yaml`.
- 2026-12-11, brief 18: deviations as built are in `docs/briefs/reports/18-sighisoara-and-churches.md`.
