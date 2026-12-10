# Spec B — Parametric landmarks: Casa Sfatului and Biserica Neagră

Status: ready for implementation · Author: brief 03 research · 10 December 2026

Each model replaces the generated volume of its OSM building. The viewer labels it **"Illustrative model"** (`height_method: landmark_model`).
Each value carries a label: **measured** (from OSM geometry or from a Commons photo, in this session), **published** (a source states it), or **assumed** (my choice).
Photo measurements are rough: about ±10% (method in §5).

## 1. Common rules

### 1.1 Local frame

Each landmark has a frame `(u, v, h)` in metres:

- Origin: the area centroid of the landmark's OSM outline way, in EPSG:3844 minus the scene origin (the contract's `x = east − origin.east`, `north − origin.north`). The pipeline computes it from the live way.
- `u` axis: direction of the long side of the minimum rotated rectangle of the **frame part** (table below), folded into (−90°, 90°] measured counter-clockwise from east. `v` = `u` turned 90° counter-clockwise.
- `h`: height above `z_base`. `z_base` = lowest terrain value under the outline (as for other buildings). Extend every wall down to `z_base − 0.5 m`.
- Conversion: `east = cx + u·cos a − v·sin a`, `north = cy + u·sin a + v·cos a`. Scene: `x = east`, `y = z_base + h` (minus origin elevation), `z = −north`.

| Landmark | Outline way | Frame part | Measured area | `a` (u from east, CCW) | `u` points to | `v` points to | Centroid (east, north) from origin |
|---|---|---|---|---|---|---|---|
| Casa Sfatului | way/287371398 | way/865772451 | 755.1 m² | −65.43° | bearing 155.4° (SSE) | bearing 65.4° (ENE) | (−4.67, +41.33) m |
| Biserica Neagră | way/866090450 | way/866090448 | 1,803.4 m² | +18.64° | bearing 71.4° (ENE, to the choir) | bearing 341.4° (NNW) | (−64.94, −110.47) m |

All OSM numbers are **measured** from `square.osm` (fetched 2026-12-10, sha256 `0ac49228…`, see `roofs.md` §2), projected with pyproj EPSG:4326 → EPSG:3844.
Guard: if the live outline area differs from this table by more than 2%, or `a` by more than 1°, stop and report. OSM has changed and the numbers need a review.

### 1.2 Suppressed objects

Do not draw these as generated buildings or parts. The landmark model replaces them.

- Casa Sfatului: way/287371398 and its parts way/865772449, way/865772450, way/865772451 (building relation 11818512).
- Biserica Neagră: way/866090450 and its parts way/866090446, way/866090447, way/866090448 (building relation 11821456).
- General rule: suppress each `building:part` whose representative point lies inside a landmark outline buffered by 1 m.

### 1.3 Primitives (write them in Python, NumPy only)

Every primitive returns a closed triangle mesh with outward normals, flat shading (no shared normals across faces), one colour, and the `fid` of the landmark.

| Primitive | Parameters |
|---|---|
| `prism(poly_uv, h0, h1)` | vertical extrusion of a polygon (holes allowed) |
| `box(u0, u1, v0, v1, h0, h1)` | `prism` of a rectangle |
| `frustum(poly_bottom, h0, poly_top, h1)` | two polygons with the same vertex count, side quads between them, caps |
| `hip_roof(rect, h_eave, h_ridge)` | ridge along the long side, equal pitch on all four faces |
| `gable_roof(rect, h_eave, h_ridge, ridge_axis)` | two slopes and two vertical gable triangles |
| `cone(poly_base, h0, apex_uv, h_apex)` | pyramid or half-pyramid: one triangle per base edge to the apex, plus the base cap |
| `octagon(cu, cv, r)` | regular octagon, one vertex at angle 22.5°, helper for towers |
| `slab(poly_uz, v0, v1)` | a vertical polygon in the (u, h) plane, extruded along `v` (for a gable façade) |
| `panel(face, rect, offset, colour)` | a thin box 0.05 m in front of a wall face, for clocks and arcades |

Budget: at most 5,000 triangles for each landmark (assumed; the scene must stay under 3 MB).

### 1.4 Output

- Layer `landmarks`, `_FEATURE_ID` = the `fid` of the outline way.
- `buildings.json`: `kind: "landmark"`, `height_method: "landmark_model"`, `height_m` = highest point of the model, `eave_m` = main eave, `roof_shape: "landmark"`. `height_source`: `{"dataset": "docs/specs/landmarks.md", "id": "<landmark id>"}`.
- Parameters: write the values of §2 and §3 to `towns/brasov/overrides/landmarks.yaml` (the contract's folder for landmark definitions). The generator reads that file. The YAML keys mirror the tables.

## 2. Casa Sfatului (Council House)

### 2.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Plan | main block 30.14 × 23.68 m (way/865772451); loggia wing 14.70 × 9.70 m (way/865772450) on the WSW side; tower 9.87 × 9.23 m (way/865772449) on the ENE side | measured | OSM |
| Entrance on the west side, tower on the east side, oldest part | — | published | `https://ro.wikipedia.org/wiki/Casa_Sfatului_din_Brașov` (CC BY-SA 4.0) |
| Floors: basement, ground floor, one upper floor, attic | — | published | same |
| Tower total height | **58 m** | published (ro.wikipedia: "Turnul are șapte etaje, 58 de metri înălțime"); photo measurement ≈ 57 m ± 4 m agrees | same; photo below |
| Conflicting heights | 49 m (Wikidata Q439345 P2048; zilesinopti.ro 2020); 40 m (OSM part tag `height=40`) | published / OSM | `https://www.wikidata.org/wiki/Q439345`, `https://zilesinopti.ro/2020/11/23/casa-sfatului-de-la-inchisoare-medievala-la-cladire-emblema-a-orasului/` |
| Tower shaft to the cornice | 39.0 m | measured (photo) | photo 1 |
| Lantern base | 47.6 m | measured (photo); 49 m in the conflict above is likely this level (assumed) | photo 1 |
| Main eave | 9.0 m | measured (photo ≈ 9.5 m; OSM part 18 − 9.5 = 8.5 m) | photo 1, OSM |
| Main ridge | 21.0 m | measured (photo ≈ 21.8 m ± 2 m; OSM part tag 18 m) | photo 1, OSM |
| Wing eave, gable apex | 8.8 m, 14.1 m (OSM part `height=13.5`) | measured (photo) | photo 1 |
| First-floor arcade of the wing | 4 arches, 4.6 m … 8.0 m | measured (photo) | photo 1 |
| Clock faces on all four sides | centre 34.5 m, 2.9 m wide | published (four faces, zilesinopti.ro); height and size measured (photo) | photo 1 |
| Tower roof: pyramid of black and yellow tiles, 1909–1910 | — | published (ro.wikipedia) | same |

Photo 1: `https://commons.wikimedia.org/wiki/File:Altes_Rathaus_Bra%C8%99ov_-_Casa_Sfatului_din_Bra%C8%99ov_(2023)_-_IMG_01.jpg` (Chainwit., CC BY 4.0), a frontal view of the WSW façade.
Photo 2: `https://commons.wikimedia.org/wiki/File:Altes_Rathaus_von_Kronstadt_von_S%C3%BCdosten.jpeg` (Aisano, FAL), a corner view with the dormers and the tower cap.

### 2.2 Decomposition (frame of §1.1; `u` SSE, `v` ENE)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| C1 | Main walls | `prism` of way/865772451: rectangle `u −15.07…15.07`, `v −11.09…12.59`, `h 0…9.0` | plaster `#E6D3A3` |
| C2 | Main roof, lower stage | `frustum`: the C1 rectangle at `h 9.0` → rectangle inset 3.18 m at `h 14.5` (60°) | clay `#B4532E` |
| C3 | Main roof, upper stage | `hip_roof` on the inset rectangle `u −11.89…11.89`, `v −7.91…9.41`, eave 14.5, ridge 21.0 (pitch 36.9°; ridge `u −3.23…3.23` at `v 0.75`) | clay `#B4532E` |
| C4 | Dormers (optional) | on C2, gabled boxes 1.3 m wide, 1.6 m high, 1.5 m deep, front face vertical, sill at `h 10.0`, centres 3.5 m apart; skip 1 m around the wing and the tower | plaster / clay |
| C5 | Wing walls | `box u −7.17…7.53`, `v −14.01…−4.24`, `h 0…8.8` | plaster `#E6D3A3` |
| C6 | Wing roof | `gable_roof` on the C5 rectangle, ridge along `v` at `u 0.18`, eave 8.8, ridge 13.5 | clay `#B4532E` |
| C7 | Baroque gable | `slab` on the WSW face, `v −14.01…−13.41`; outline in (u − 0.18, h): (−7.35, 8.8), (−6.4, 10.0), (−5.2, 11.4), (−3.6, 11.9), (−3.6, 12.7), (0, 14.1), then the mirror points | plaster `#EADBB3` |
| C8 | Arcade | `panel` on the WSW face of C5: `u −6.12…6.48`, `h 4.6…8.0`, dark `#4A4036`; five piers 0.6 m wide at `u 0.18 + {−6.3, −3.15, 0, 3.15, 6.3}`, offset 0.10 m, plaster | dark / plaster |
| T1 | Tower shaft | `box u −2.36…7.51`, `v 3.29…12.52`, `h 0…39.0`. The ENE face is flush with the main wall (`v 12.52` vs `12.59`) | plaster `#E6D3A3` |
| T2 | Cornice | `box`: T1 rectangle grown by 0.6 m, `h 39.0…39.5` | `#3E3A30` |
| T3 | Tower roof | `frustum`: T2 rectangle at `h 39.5` → square 4.2 × 4.2 m centred at (`u 2.58`, `v 7.90`) at `h 47.6` | glazed tiles `#4F5238` |
| T4 | Pinnacles (optional) | 4 `cone`s, base 0.4 × 0.4 m at the T2 corners, `h 39.5` → apex `h 42.5` | `#3E3A30` |
| T5 | Lantern | `box` 4.2 × 4.2 m, `h 47.6…50.5`, dark (open arches read as dark) | `#33332B` |
| T6 | Onion cap | stacked `frustum`s of `octagon`s centred on the tower axis: r 2.1 at 50.5 → r 2.3 at 51.4 → r 1.2 at 52.8 → r 0.25 at 54.0 | `#3A3F33` |
| T7 | Spike, ball, star | `box` 0.2 × 0.2 m, `h 54.0…58.0`; ball `octagon` r 0.35, `h 55.2…55.9` | gold `#C9A645` |
| T8 | Clock faces | `panel` 2.9 × 2.9 m on each of the four T1 faces, centre `h 34.5`, centred on the face | `#EDE8DA` |

Highest point: 58.0 m (`height_m`). Main eave: 9.0 m (`eave_m`).

### 2.3 What a visitor must recognise

- **From the WSW (the entrance side):** the projecting two-storey wing with the curved baroque gable and the four-arch arcade; the tower straight behind it.
- **From the ENE:** the tower as one full-height shaft that rises from the ground in the plane of the façade.
- **From the NNW and SSE:** the tall two-stage hipped roof with dormers; the tower at the ENE edge.
- **From every side:** a free-standing square block in the middle of the square; the tower top in this order: tiled pyramid, open lantern, onion, spike.

### 2.4 Omit

Windows, doors, the coat of arms, the "1420" sign, chimneys, the tile pattern of the tower roof (use one colour), the balcony rail at the tower base, the 1935-removed kiosks, the ground-floor portals.

## 3. Biserica Neagră (Black Church)

### 3.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Choir (east, with apse) | `u 14.88…44.91`, width 17.32 m (way/866090447 + way/866090446); 30.0 m long | measured (OSM); published 31 m long, interior 28.5 × 16.5 m | `https://ro.wikipedia.org/wiki/Biserica_Neagră` (CC BY-SA 4.0); `https://de.wikipedia.org/wiki/Schwarze_Kirche_(Brașov)` (CC BY-SA 4.0) |
| Apse | 7 sides of a 16-sided polygon | measured (OSM: 7 segments) and published (de.wikipedia) | same |
| Nave (hall church, 3 aisles of equal height, 6 bays) | `u −26.79…14.89`, width 25.67 m (way/866090448); 41.7 m long | measured (OSM); published 42 m, interior 41.6 × 22.8 m, 6 bays | same |
| West block with the tower | `u −36.41…−26.79` (9.6 m); OSM has no part for it | measured | OSM |
| Outer walls and vault tops | 21 m | published | ro.wikipedia |
| Nave ridge | 42 m | published | ro.wikipedia; also ADAC "Dachhöhe 42 m" |
| Choir ridge | about 38 m | published | ro.wikipedia |
| Tower total height | 65 m | published | ro.wikipedia infobox; Wikidata Q910124 P2048 |
| Tower raised to 44 m (only the southern of two planned west towers) | 44 m: I read it as the masonry top | published value, assumed meaning | ro.wikipedia; de.wikipedia (southern tower) |
| Clock: two dials at about 30 m, on the south and west faces | — | published | de.wikipedia (height), ro.wikipedia (faces) |
| 15 buttresses with pinnacles around the choir | — | published | ro.wikipedia, de.wikipedia |
| Overall size 89 × 38 m | does not match OSM (81.3 × 25.7 m) | published | ro.wikipedia, Wikidata P2043/P2049 |
| Implied pitches | nave 58.6° (21 m over 12.84 m), choir 63.0° (17 m over 8.66 m) | derived from published heights and measured widths | — |

The OSM outline is 7.7 m shorter than the published 89 m. Choir and nave match the published lengths, so the gap is at the west block: the published tower base is 16 m long, OSM gives 9.6 m. The published width of 38 m probably includes buttresses or porches (assumed). The model follows OSM, so that it lands on the mapped building.

Photos (evidence only): `https://commons.wikimedia.org/wiki/File:Biserica_Neagr%C4%83,_vedere_din_Pia%C8%9Ba_Sfatului,_Bra%C8%99ov,_Rom%C3%A2nia.jpg` (CC BY-SA 4.0; north flank and choir from the square), `https://commons.wikimedia.org/wiki/File:Brasov_Biserica_Neagra_detaliu_turn_si_fatada.jpg` (Kosson, CC BY-SA 3.0 ro; tower and west hip), `https://commons.wikimedia.org/wiki/File:Black_Church_Br-1.jpg` (Gikü, CC BY-SA 3.0; apse and buttresses).

### 3.2 Decomposition (frame of §1.1; `u` ENE to the choir, `v` NNW)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| B1 | Walls | `prism` of the whole outline way/866090450, `h 0…21.0` | stone `#7B7264` |
| B2 | Parapet | `prism` of (outline buffered 0.4 m, mitre) minus outline, `h 20.4…21.6` | light stone `#B7AC96` |
| B3 | Nave roof | `hip_roof` on `u −36.41…14.89`, `v −12.70…12.97`, eave 21.0, ridge 42.0 (58.6°; ridge `u −23.57…2.05` at `v 0.135`). It covers the west block too. | dark tiles `#5E4436` |
| B4 | Choir roof | `gable_roof` on `u 4.00…36.88`, `v −9.02…8.30`, ridge along `u` at `v −0.36`, eave 21.0, ridge 38.0 (63.0°). The west end hides inside B3. | dark tiles `#5E4436` |
| B5 | Apse roof | `cone`: base = the 7 apse edges through (36.81, −9.02), (40.42, −8.06), (43.29, −5.67), (44.89, −2.30), (44.91, 1.42), (43.38, 4.83), (40.54, 7.27), (36.95, 8.30) at `h 21.0`; apex (36.88, −0.36) at `h 38.0` | dark tiles `#5E4436` |
| B6 | Choir buttresses (15) | `box` 1.2 m wide, 2.0 m deep, outside the wall, `h 0…19.0`, with a 45° sloped top. 8 at the apse vertices of B5 (direction: radial from the apex), 4 on the south choir wall (`v −9.02`) at `u 18.6, 23.2, 27.8, 32.4`, 3 on the north choir wall (`v 8.30`) at `u 20.4, 25.9, 31.4` | stone `#857B6B` |
| B7 | Choir pinnacles (15) | `cone`, base 0.8 × 0.8 m on top of each B6, `h 19.0 → 25.0` | light stone `#B7AC96` |
| B8 | Nave buttresses (14) | `box` 1.2 m wide, 1.8 m deep, `h 0…18.0`, sloped top; on both long walls (`v −12.70` and `v 12.97`) at `u −26.79, −19.84, −12.89, −5.94, 1.01, 7.96, 14.91` | stone `#857B6B` |
| W1 | Tower shaft | `box u −36.41…−26.79`, `v −12.70…−2.50` (south-west corner), `h 0…44.0` | stone `#7E786C` |
| W2 | Cornice | `box`: W1 rectangle grown by 0.4 m, `h 44.0…44.6` | light stone `#B7AC96` |
| W3 | Tower roof | `frustum`: W1 rectangle grown by 0.6 m at `h 44.6` → `octagon` r 2.9 m at `h 49.0`, centred (`u −31.60`, `v −7.60`) | red-brown tiles `#7E4632` |
| W4 | Gallery | `prism` of `octagon` r 2.9, `h 49.0…53.0`, dark (open arcade) | `#2F2B27` |
| W5 | Gallery roof | `frustum`: `octagon` r 3.3 at 53.0 → r 1.6 at 54.5 | red-brown `#7E4632` |
| W6 | Spire | `cone` on `octagon` r 1.6 at 54.5 → apex 64.0 | upper spire `#5A6A62` |
| W7 | Cross | `box` 0.15 × 0.15 m, `h 64.0…65.0`; bar 0.8 m along `v` at `h 64.6` | `#3A3A3A` |
| W8 | Clock faces (2) | `panel` 3.0 × 3.0 m, centre `h 30.0`: on the south face (`v −12.70`) at `u −31.60`, and on the west face (`u −36.41`) at `v −7.60` | blue `#2D3F78`, gold rim optional |

Highest point: 65.0 m (`height_m`). Eave: 21.0 m (`eave_m`).
The split of the tower above 44 m (roof to 49.0, gallery to 53.0, spire to 64.0) is **assumed** from the proportions in the tower photo; only 44 m and 65 m are published.

### 3.3 What a visitor must recognise

- **From the north and north-east (Piața Sfatului):** a very long dark stone flank with buttresses; two huge steep roofs, the choir roof lower than the nave roof; the tower spire at the far west end.
- **From the east:** the polygonal apse with pinnacled buttresses and its cone-like roof; the higher nave hip behind it.
- **From the south (Curtea Johannes Honterus):** the tower at the left (west) end with the blue clock at mid-height; the long south flank.
- **From the west:** the triangular hip of the nave roof; the tower at the right (south) corner with the second clock.

### 3.4 Omit

Windows and tracery, statues on the buttresses, the south porch (1477) and the portals, the sacristy north of the choir, the small roof dormers, nave pinnacles, the Honterus statue, gutters, the planned north tower stump (it stays inside B1/B3).

## 4. The next three landmarks

Coordinates are OSM centroids from Nominatim (`https://nominatim.openstreetmap.org/search?format=jsonv2&q=…`, 2026-12-10). Offsets are metres from lon 25.5890, lat 45.6420 (east, north). The detailed square reaches ±250 m.

| Landmark | OSM | lon, lat | Offset (E, N) | In the 500 m square? | OSM tags of note |
|---|---|---|---|---|---|
| Turnul Alb (White Tower) | way/560348172 | 25.586475, 45.642863 | (−197 m, +96 m) | **Yes** | `height=14 m`, `roof:shape=skillion`, `historic=castle`, `castle_type=tower`; 112 m²; on the forested hill (see `terrain.md`) |
| Turnul Negru (Black Tower) | way/270789259 | 25.585640, 45.641282 | (−262 m, −80 m) | **No**: 12 m beyond the west edge, inside the 150 m buffer ring | — |
| Poarta Ecaterinei (Catherine's Gate) | way/39201232 | 25.586098, 45.639516 | (−226 m, −277 m) | **No**: 27 m beyond the south edge, inside the buffer ring | — |

Two of the five landmarks named in `docs/romanian-town-maps.md` fall in the buffer ring, where the contract draws plain grey volumes. The report proposes a contract change (allow `landmark` models in the buffer ring).

## 5. How I measured from photos

For photo 1 of Casa Sfatului: the façade width (30.14 m in OSM) gives the scale at the façade plane (35.8 px/m). The tower width (9.87 m in OSM) gives the scale at the tower face (21.7 px/m). From the two scales the camera stands about 22 m from the façade. The horizon is the image row where the ground line of the façade, lifted by an assumed camera height of 1.6 m, sits. A height is `1.6 m + (horizon row − point row) / scale at the point's depth`.
The horizon row is the largest error source: ±50 px moves the tower top by about ±2.5 m. I report these values as rough measurements, not as surveys.

## 6. Sources

- OSM © OpenStreetMap contributors, ODbL 1.0 (map request in `roofs.md` §2).
- Casa Sfatului: `https://ro.wikipedia.org/wiki/Casa_Sfatului_din_Brașov` (CC BY-SA 4.0), `https://www.wikidata.org/wiki/Q439345` (CC0), `https://zilesinopti.ro/2020/11/23/casa-sfatului-de-la-inchisoare-medievala-la-cladire-emblema-a-orasului/`.
- Biserica Neagră: `https://ro.wikipedia.org/wiki/Biserica_Neagră`, `https://de.wikipedia.org/wiki/Schwarze_Kirche_(Brașov)` (both CC BY-SA 4.0), `https://www.wikidata.org/wiki/Q910124` (CC0), `https://maps.adac.de/poi/schwarze-kirche-brasov` (via search snippet only).
- Photos on Wikimedia Commons, licences as listed above. I copied no geometry from them; I read proportions only. Local copies for review: `/Volumes/geana/NAS-devbox/3d-cities/research/photos/`.
- Frame script (not in git): `/Volumes/geana/NAS-devbox/3d-cities/research/scripts/lmframe.py`.
