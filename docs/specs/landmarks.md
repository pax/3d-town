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

---

# Part 2 — Wider Brașov (brief 11, 11 December 2026)

Status: ready for implementation (brief 12) · Author: brief 11 research · 11 December 2026

Part 2 adds six landmarks for the 2 × 2 km scene and polish changes for the two existing models. §1 stays valid. §7 adds rules on top of §1. Where §8 gives a new value for a row of §2.2 or §3.2, the value of §8 wins.
The labels are the same as in Part 1: **measured** (OSM geometry or a Commons photo, in this session), **published** (a source states it, URL fetched in this session), **assumed** (my choice).

## 7. Common rules for Part 2

### 7.1 Evidence

- OSM: extract of the pinned `romania-latest.osm.pbf` (sha256 `09719ad0…`, 2026-12-10), box lon 25.570…25.608, lat 45.628…45.656, made with `osmium extract -s smart`. Copy: `/Volumes/geana/NAS-devbox/3d-cities/research/landmarks-11/osm/brasov-2km.osm.pbf` (sha256 `8fbbcf48…`). Projection pyproj EPSG:4326 → EPSG:3844, origin lon 25.5890, lat 45.6420 (as `town.yaml`).
- Check of Part 1: the same extract gives Casa Sfatului 755.1 m², `a` −65.43°, and Biserica Neagră 1,803.4 m², `a` +18.64°. Both match §1.1. The frame method is reproducible from the pinned PBF.
- Published heights: no Wikidata item of the six landmarks has a height (P2048) (queried 2026-12-11). Only Turnul Alb and Turnul Negru have a published height. The other heights are photo measurements.
- Photo method: as §5. I take the scale from a length in the photo plane that OSM or a source gives. I give each photo, its scale and its error below. When a camera looks up, I correct with the tilt from the convergence of vertical edges (Biserica Sfântul Nicolae). Photo values are rough: about ±10 %, ±15 % for Biserica Sfântul Nicolae and Bastionul Țesătorilor.
- Heights are above the downhill or front ground, where the photos stand. That ground is close to `z_base` (lowest terrain under the outline, §1.1). So the model heights apply from `z_base` without a correction.
- INP scans: the heritage institute (account `cimec` on Sketchfab) publishes a scan of each of the eight landmarks under CC BY 4.0, marked downloadable (§15.2). The download needs a Sketchfab login (the API answers HTTP 401). I did not create an account, so no value in Part 2 comes from a scan. I used two scan thumbnails (Bastionul Țesătorilor, Biserica Sfântul Nicolae) only to check the layout: they agree with §12 and §13.

### 7.2 Frames and guards

Frame rule of §1.1. For all six landmarks the frame part is the outline way itself.

| Landmark (YAML key) | Outline way | Measured area | `a` (u from east, CCW) | `u` points to | `v` points to | Centroid (east, north) from origin | Rectangle sides, ratio | `axis_fold` |
|---|---|---|---|---|---|---|---|---|
| Turnul Alb (`turnul_alb`) | way/560348172 | 111.7 m² | +52.80° | bearing 37.2° (NE) | bearing 307.2° (NW, the hill) | (−197.28, +94.51) m | 16.05 × 8.90 m, 1.80 | no |
| Turnul Negru (`turnul_negru`) | way/270789259 | 37.2 m² | +37.84° | bearing 52.2° (NE) | bearing 322.2° (NW) | (−261.29, −81.74) m | 6.51 × 5.86 m, 1.11 | **90** |
| Poarta Ecaterinei (`poarta_ecaterinei`) | way/39201232 | 87.5 m² | −66.03° | bearing 156.0° (SSE) | bearing 66.0° (ENE, the town) | (−224.16, −277.66) m | 9.54 × 9.22 m, 1.035 | **90** |
| Bastionul Țesătorilor (`bastionul_tesatorilor`) | way/37576374 | 1,315.5 m² | +45.69° | bearing 44.3° (NE) | bearing 314.3° (NW) | (+0.59, −565.95) m | 42.96 × 38.87 m, 1.105 | **90** |
| Biserica Sfântul Nicolae (`biserica_sf_nicolae`) | way/272882595 | 837.0 m² | +13.20° | bearing 76.8° (E, the altar) | bearing 346.8° (N) | (−573.82, −707.71) m | 54.33 × 26.03 m, 2.09 | no |
| Poarta Șchei (`poarta_schei`) | way/39201270 | 127.1 m² | −57.79° | bearing 147.8° (SSE) | bearing 57.8° (ENE, the town) | (−203.31, −317.83) m | 14.25 × 9.05 m, 1.57 | no |

Guard: as §1.1 (area 2 %, angle 1°). All six lie inside the 2 × 2 km square (|east|, |north| ≤ 1,000 m).

**New key `axis_fold` (for outlines that are almost square).** When the two sides of the minimum rotated rectangle differ by less than about 15 %, a small OSM edit can swap the long side. Then `a` jumps by 90° and the guard stops the build, although the building did not change. For a landmark with `expect.axis_fold: 90`, the generator does this:

1. Compute `a_raw` as in §1.1.
2. Among `a_raw + k·90°` (k = −2 … 2), take the value nearest to `expect.angle_deg` (difference folded into (−180°, 180°]).
3. Apply the angle guard to that value, and use that value as `a`.

Without the key, the behaviour stays as in §1.1. Casa Sfatului (ratio 1.27) and Biserica Neagră (1.62) do not need the key.

### 7.3 Suppressed objects

None of the six outlines has `building:part` ways, relations or other closed ways inside (measured: no closed way has its representative point inside the outline buffered 1 m). Suppress only the outline way itself. The general rule of §1.2 stays.
Neighbours that touch an outline stay generated buildings: way/39201305 and way/270789208 (both touch Poarta Ecaterinei), way/270789247 and way/1081152262 (touch Poarta Șchei).

### 7.4 New primitive and two composites

| Primitive | Parameters |
|---|---|
| `loft(rings)` | `rings`: a list of K ≥ 3 pairs `(poly_uv, h)`, all polygons with the same vertex count and the same vertex order. For each pair of consecutive rings, and for the last and the first ring, add one quad per edge (two triangles). No caps. The result is a closed tube around the courtyard. Fix the orientation with the signed volume, as `_fix` does. |

`loft` is needed for the ring roof of Bastionul Țesătorilor: `frustum` closes the top with a cap, which would cover the courtyard. About 10 lines of code.

Composite **`arch(face, a0, a1, h_spring, dark, wall, h0=0, top=None, offset=0.0, segments=8)`** (a round-headed opening, from `panel` and `slab`; no new primitive):

- `r = (a1 − a0) / 2`, `ac = (a0 + a1) / 2`, crown `h_c = h_spring + r`. `top` defaults to `h_c + 0.3`.
- Dark panel: `panel(face, (a0, a1, h0, h_c), offset)` in colour `dark`. If `h0` is 0, the panel starts at the foot (as other parts).
- Spandrel: a `slab` in colour `wall`. Its polygon in (along, h) is `(a0, top)`, `(a0, h_spring)`, then the arc points `(ac + r·cos θ, h_spring + r·sin θ)` for θ = 180° − k·180°/`segments`, k = 1 … `segments` − 1, then `(a1, h_spring)`, `(a1, top)`. It reaches from 0.02 m inside the wall to `offset + 0.10` m in front of the wall, so it stands 0.05 m in front of the dark panel.
- `top` must be above `h_c`, or the polygon pinches at the crown.
- On a face with `axis = u` the slab runs in (v, h): build it in (u, h) and swap u and v, as `_swap` does.
- About 52 triangles for each arch (8 segments).

Composite **rotated box**: `place(box(d0, d1, s0, s1, h0, h1), pu, pv, nu, nv)`, with the existing `place()` of the dormers. A pyramid on it: `cone` on the 4 corners of the grown top rectangle, apex at its centre, then `place()`.

### 7.5 Budget

Measured in brief 04b: 1,798 landmark triangles added 183,964 bytes to `scene.glb`, so **102 bytes per triangle**.

| Landmark | Triangles (estimate) | Raw bytes (estimate) |
|---|---|---|
| Casa Sfatului, with §8.1 | 708 measured (04b) + about 180 = 890 | 91 kB |
| Biserica Neagră, with §8.2 | 1,090 measured (04b) + about 20 = 1,110 | 113 kB |
| Turnul Alb | 230 | 23 kB |
| Turnul Negru | 30 | 3 kB |
| Poarta Ecaterinei | 530 | 54 kB |
| Bastionul Țesătorilor | 520 | 53 kB |
| Biserica Sfântul Nicolae | 1,150 | 117 kB |
| Poarta Șchei | 400 | 41 kB |
| **All eight** | **about 4,860** | **about 0.5 MB** |

Budget (assumed): at most 1,500 triangles for each new landmark, at most **6,000** for the eight together, and at most **10,000** for the whole `landmarks` layer when later candidates (§15) come in (about 1.0 MB raw). The 5,000 limit of §1.3 stays the upper bound for one landmark. A test checks the sum.

## 8. Polish of the two existing models

### 8.1 Casa Sfatului

Evidence: photo 1 of §2.1 (Chainwit., CC BY 4.0), the tower top cropped and enlarged. Scales: 21.7 px/m at the tower face (§5), 19.3 px/m at the tower axis (4.6 m farther), horizon row 1,235 (from the cornice at 39.5 m). With these, the photo gives the star top at 57.3 m (spec 58.0) and the ball at 55.3 … 56.2 m (spec 55.2 … 55.9). So the method agrees with Part 1.

| Item | Measured (photo 1) | Part 1 value | Finding |
|---|---|---|---|
| Lantern (plinth and body) | 48.1 … 51.6 m, 4.3 m wide | T5 47.6 … 50.5 m, 4.2 m | lantern about 0.6 m too low |
| Onion base | 51.6 m, 3.3 m across the flats (r 1.79 m) | r 2.1 m at 50.5 m (3.9 m across) | the model onion is as wide as the lantern: no step, so it does not read as a separate cap |
| Onion widest | 52.6 m, 3.4 m across (r 1.84 m) | r 2.3 m at 51.4 m | — |
| Onion upper | 53.5 m, 1.4 m across (r 0.75 m) | r 1.2 m at 52.8 m | — |
| Neck | 54.1 m, 0.5 m across (r 0.28 m) | r 0.25 m at 54.0 m | agrees |
| Ball | 55.3 … 56.2 m, 0.87 m across | r 0.35 m, 55.2 … 55.9 m | ball a little small |
| Arcade | 4 round arches; piers about 0.28 of the opening | dark panel with rectangular openings (report 04b) | arches must be round |

Changes (YAML keys of `casa_sfatului`):

| # | Part | New value | Label |
|---|---|---|---|
| T5 | Lantern | `h 47.6 … 51.0` (size 4.2 m unchanged) | measured (photo 1) |
| T6 | Onion | stack `(r, h)`: (1.80, 51.0), (1.90, 51.7), (1.75, 52.4), (0.80, 53.3), (0.28, 54.0) | measured (photo 1) |
| T6 | Onion colour | `#4E5A4C`, lighter than the lantern `#33332B`, so that the cap separates from the lantern | assumed |
| T7 | Ball | `ball_r 0.45` (h unchanged) | measured (photo 1) |
| C8 | Round arches | Keep the dark panel and the 5 piers. Add 4 spandrels with `arch` (§7.4): face `("v", −14.01, −1)`; openings `u` [−5.82, −3.27], [−2.67, −0.12], [0.48, 3.03], [3.63, 6.18] (between the pier faces, 2.55 m wide); `h_spring 6.60`, crown 7.875, `top 8.0`; spandrel colour = `pier_color`; no extra dark panel (C8 already is the dark panel). Spandrel front 0.15 m in front of the wall, flush with the piers. | measured (photo 1: semicircular heads); spring height assumed so that the crown stays 0.125 m under the panel top |

Highest point and eave do not change. About 180 more triangles.

### 8.2 Biserica Neagră

Evidence: OSM and the apse photo of §3.1 (Gikü, CC BY-SA 3.0). §3.1 keeps the published "7 sides of a 16-sided polygon"; the OSM geometry below gives about half of a 14-sided polygon. The model follows OSM.
The 8 apse vertices lie on a circle of r 8.67 m, centre (`u 36.43`, `v −0.36`). That radius equals the half width of the choir (8.66 m). Part 1 puts the apse apex on the chord (`u 36.88`), 0.45 m east of the centre. The photo shows a smooth half-cone: the facets meet the choir ridge at one point, behind a tracery parapet.

Changes (YAML keys of `biserica_neagra`):

| # | Part | New value | Label |
|---|---|---|---|
| B4 | Choir roof | `u 4.00 … 36.43` (ridge ends at the apse centre) | measured (OSM circle fit) |
| B5 | Apse roof | `cone`, eave 21.0, apex (36.43, −0.36) at 38.0. Base, 17 points: (36.43, −9.02), (36.81, −9.02), (38.67, −8.74), (40.42, −8.06), (41.98, −7.02), (43.29, −5.67), (44.27, −4.07), (44.89, −2.30), (45.10, −0.44), (44.91, 1.42), (44.33, 3.21), (43.38, 4.83), (42.09, 6.21), (40.54, 7.27), (38.80, 7.98), (36.95, 8.30), (36.43, 8.30). The 7 added points lie on the fitted circle, halfway between the OSM vertices: 14 facets read as a cone. The first and the last triangle continue the choir slopes; the closing triangle at `u 36.43` lies in the plane of the B4 gable end and stays hidden. | measured (OSM) and derived |
| B6 | Apse buttresses | New key `apse_points`: the 8 OSM apse vertices of Part 1. Place the apse buttresses only there, radial from the new apex. The code now uses every B5 base point; with 17 points it would place 17 buttresses. | derived |
| — | Suppression | Add way/1552524394 to `suppress`. It is a new closed way (`man_made=tower`, `tower:type=bell_tower`, `height=56.5`, no `building` tag) on the tower footprint. The pipeline does not draw it today (only `building` and `building:part`), so this is a guard for later. Its `height=56.5` conflicts with the published 65 m; §3 keeps 65 m. | measured (OSM) |

The midpoints stand at most 0.20 m outside the wall line. The parapet B2 (0.4 m) covers them.
Note: `landmarks.yaml` uses the colours of the 04b proposal (`#8A8172`, `#6B4E3E`), not the colours of §3.2. I did not change §3.2; the owner can confirm the YAML colours.

## 9. Turnul Alb (White Tower)

### 9.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Plan | D shape: flat side 16.05 m on `v −3.70`, facing −v (bearing 127°, SE, the town); round side to +v (the hill); depth 8.90 m. Ring (u, v): (−8.02, −3.70), (−7.96, −0.32), (−5.36, 2.89), (−0.94, 5.20), (3.16, 4.67), (6.39, 1.88), (7.87, −0.86), (8.03, −3.70) | measured | OSM |
| Plan, published | semicircular / horseshoe plan, largest width 19.2 m | published | `https://ro.wikipedia.org/wiki/Turnul_Alb_din_Brașov` (CC BY-SA 4.0) |
| Conflict | width 19.2 m (published) vs 16.05 m (OSM chord). I follow OSM, so that the model lands on the mapped building. | — | — |
| Height | "between 14 and 20 m"; OSM `height=14 m` | published; OSM | ro.wikipedia; OSM |
| Front wall top (town side) | 15.7 m above the foot of the stair, parapet about 0.9 m more; the back rim is about 1.4 m higher than the front rim (skillion roof) | measured (photo A1; vertical scale 20.4 px/m from the published door sill height 5.4 m = 110 px) | photo A1 |
| Door sill | 5.4 m above ground, reached by a ladder | published | ro.wikipedia |
| Levels, balconies | 5 levels; 4 balconies on the upper gallery: 3 larger to the hill, 1 smaller to the town | published | ro.wikipedia |
| Bartizan on the town side | 11.8 … 13.7 m, roof to about 14.4 m, 2.0 m wide | measured (photo A1) | photo A1 |
| Walls | limestone, plastered, white; 4 m thick at the base | published; OSM `building:colour=#ffffff` | ro.wikipedia |
| Roof | glass roof, low skillion, inside a crenellated rim. OSM: `roof:shape=skillion`, `roof:material=tar_paper` (the material tag is out of date per photo A1) | measured (photo A1); OSM | photo A1 |
| Terrain | GEDTM30 under the outline: 625.9 … 629.4 m (relief 3.5 m). The photos show a steeper slope on the hill side. | measured | `sources/gedtm30_brasov_window.tif` |
| INP scan | "Turnul Alb - Brașov", 778,429 faces, CC BY 4.0 | published | `https://sketchfab.com/3d-models/ff94be409e5b4deb8510f1495c18f8f5` |

Photo A1: `https://commons.wikimedia.org/wiki/File:BV_WhiteTower2.jpg` (Whitepixels, CC0), from Tâmpa, the flat town side. Photo A2: `https://commons.wikimedia.org/wiki/File:BRS-05-14-TurnulAlb01.jpg` (Gitanes232, CC BY-SA 4.0), the round hill side with the bartizans. Photo A3: `https://commons.wikimedia.org/wiki/File:White_Tower,_Bra%C8%99ov.jpg` (Yair-haklai, CC BY-SA 4.0), the round side from the path.
Decision: walls to 16.0 m, rim to 17.0 m. Reason: the photo gives 15.7 m + 0.9 m at the front; this is inside the published 14 … 20 m. The skillion rise of 1.4 m is left out (assumed flat roof).

### 9.2 Decomposition (frame of §7.2; `u` NE, `v` NW = the hill)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| AL1 | Walls | `prism` of the outline, `h 0 … 16.0` | white plaster `#EEEBE3` |
| AL2 | Rim | `prism` of the outline with a hole = the ring inset 0.8 m: (7.18, −2.90), (7.08, −1.08), (5.76, 1.37), (2.82, 3.91), (−0.79, 4.37), (−4.84, 2.26), (−7.17, −0.61), (−7.21, −2.90); `h 16.0 … 17.0`. A solid band; the merlon gaps are left out. | `#EEEBE3` |
| AL3 | Glass roof | `prism` of the 0.8 m inset ring, `h 16.0 … 16.2` | grey glass `#8E989C` |
| AL4 | Bartizans, hill side (3) | Rotated box (§7.4): `d −0.3 … 1.2` (outward, 0.3 m into the wall), `s −1.5 … 1.5`, `h 12.0 … 14.6`; `gable_roof` on the same rectangle, ridge along `d`, eave 14.6, ridge 15.4. Anchor and outward normal: (5.58, 2.58) n (0.654, 0.757); (0.00, 5.08) n (0.128, 0.992); (−5.60, 2.60) n (−0.777, 0.629). These are the outline points at 45°, 90° and 135° from (0, −3.0). | walls `#EEEBE3`, roof tiles `#B5583A` |
| AL5 | Bartizan, town side (1) | Rotated box: anchor (0.00, −3.70), n (0, −1); `d −0.3 … 1.2`, `s −1.0 … 1.0`, `h 11.8 … 13.7`; `gable_roof`, ridge along `d`, eave 13.7, ridge 14.4 | as AL4 |

Highest point: 17.0 m (`height_m`). Eave: 16.0 m (`eave_m`). About 230 triangles.
Positions of the hill-side bartizans are assumed (photo A2 shows three, evenly spread on the round side); their heights are assumed from photo A2 proportions.

### 9.3 What a visitor must recognise

- **From the town (SE; Piața Sfatului is about 220 m away):** a white tower on the wooded slope above the Graft; the flat face toward the viewer; a crenellated rim; one small red-roofed box at the top centre.
- **From the hill (NW; the path from Turnul Negru):** the round white back with three red-roofed bartizans under the rim.
- **From Tâmpa (above):** the D-shaped plan; a grey roof inside a white rim.

### 9.4 Omit

The merlons as separate teeth, loopholes, windows, the door and its stair, the corbels, the red pent roofs on the ends of the flat face, the flag, the skillion slope, the palisade and bridge traces toward Bastionul Graft.

## 10. Turnul Negru (Black Tower)

### 10.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Plan | almost square, sides 6.45, 5.71, 6.42, 5.86 m; ring (u, v): (−3.25, −2.97), (3.20, −2.81), (3.26, 2.89), (−3.16, 2.89) | measured | OSM |
| Plan, published | square base of 50 m²; walls about 7 m long and 1.7 m thick | published | `https://ro.wikipedia.org/wiki/Turnul_Negru_din_Brașov` (CC BY-SA 4.0) |
| Conflict | 50 m² (published) vs 37.2 m² (OSM). The OSM area fits the photos better than 7 m sides (assumed). I follow OSM. | — | — |
| Height | 10.6 m (published); OSM `height=11`, `3dr:height1=2` (unknown key, perhaps a roof height; assumed) | published; OSM | ro.wikipedia; OSM |
| Height, photo | masonry about 13 m ± 2 m above the downhill rock foot | measured (photo N1, oblique; scale from the projected diagonal width) | photo N1 |
| Walls | natural stone, light grey in the photos; battered, about 0.3–0.4 m per side over the height | published (stone); measured (photo N1) | ro.wikipedia; photo N1 |
| Roof | glass pyramid with wide eaves over a glazed band (after 1993–1995; the original roof was a shingled pyramid). OSM `roof:shape=pyramidal`, `roof:material=glass` | published; measured (photo N1, N2) | ro.wikipedia; photos |
| Glazed band, eaves | band about 0.15 of the masonry height (1.6 m); eaves about 0.9 m out; low pitch | measured (photo N1) | photo N1 |
| Terrain | GEDTM30 relief under the outline 2.4 m (602.8 … 605.2 m) | measured | GEDTM30 |
| INP scan | "Turnul Negru - Brașov", 2,702,334 faces, CC BY 4.0 | published | `https://sketchfab.com/3d-models/cc01492e51de4ae6a57fcc5f68ba7bd7` |

Photo N1: `https://commons.wikimedia.org/wiki/File:Bra%C8%99ov_-_Turnul_Negru_(2023)_01.jpg` (Chainwit., CC BY 4.0). Photo N2: `https://commons.wikimedia.org/wiki/File:BV_Black_Tower_2.jpg` (Whitepixels, CC0).
Decision: masonry top at 11.0 m. Reason: the published 10.6 m and the OSM 11 m agree within 0.4 m; the photo value (13 ± 2 m) is too rough to overrule them.

### 10.2 Decomposition (frame of §7.2; the model is symmetric, so the axis does not matter)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| NG1 | Shaft | `frustum`: the outline ring at `h 0` (foot −0.5) → ring inset 0.35 m at `h 11.0`: (−2.89, −2.61), (2.85, −2.47), (2.91, 2.54), (−2.82, 2.54) | stone `#A9A293` |
| NG2 | Glazed band | `prism` of the NG1 top ring, `h 11.0 … 12.6` | glass `#6F8A93` |
| NG3 | Glass roof | `cone`: base = NG1 top ring grown 0.9 m: (−3.81, −3.53), (3.74, −3.35), (3.82, 3.44), (−3.70, 3.44) at `h 12.6`; apex (0.01, 0.00) at 13.9 | light glass `#A9BCC2` |

Highest point: 13.9 m. Eave: 12.6 m. About 30 triangles.

### 10.3 What a visitor must recognise

- **From the town (E; Piața Sfatului is about 270 m away; the Graft below):** a small square grey stone tower on the wooded slope, a little tapered, with a light glass lid with wide eaves.
- **From every side:** the same. Nothing on the tower depends on the side.

### 10.4 Omit

Loopholes, the stair to the entrance, the "SECOLUL XV" letters, the mullions of the glass, the rock outcrop under the tower.

## 11. Poarta Ecaterinei (Catherine's Gate)

### 11.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Plan | rectangle `u −4.77 … 4.77`, `v −4.62 … 4.60` (all 6 OSM vertices lie on it) | measured | OSM |
| Plan, published | 9.2 × 8.3 m; "nearly square"; 9.20 m westward projection, 8.30 m width | published | ro.wikipedia `https://ro.wikipedia.org/wiki/Poarta_Ecaterinei_din_Brașov` (CC BY-SA 4.0); `https://hu.wikipedia.org/wiki/Katalin-kapu`; G. Nussbächer, Karpatenrundschau 2009, `https://forumkronstadt.ro/karpatenrundschau-artikel/artikel/450-jahre-katharinentor-in-kronstadt/` |
| Conflict | 9.54 × 9.22 m (OSM) vs 9.2 × 8.3 m (published). Photo E1 supports OSM: with the OSM face width as the scale, the west arch measures 3.76 m, the published value is 3.80 m. I follow OSM. | measured | photo E1 |
| Passage | along `v`; OSM footway way/79043267 (`tunnel=building_passage`) at `u` 0.05 … 0.44. Published: "a little south of the middle axis" (+u is SSE). Arch centre `u 0.25`. | measured; published | OSM; Nussbächer |
| West arch (outside, −v face) | 3.80 m wide, 3.35 m (published "height"; I read it as the impost, assumed); photo: spring 2.6 m, crown 4.5 m | published; measured (photo E1) | ro.wikipedia, hu.wikipedia; photo E1 |
| East arch (town, +v face) | 4.10 m wide, 3.80 m (published "height") | published | same |
| Levels | 3 levels; 4 round corner turrets on the upper level; a pointed main roof in the middle; five spires with weathervanes (1971) | published | Nussbächer; de.wikipedia `https://de.wikipedia.org/wiki/Katharinentor_(Kronstadt)` |
| West face base | rusticated sandstone, 14 courses; photo: to 6.3 m | published; measured (photo E1) | Nussbächer; photo E1 |
| Heights (photo E1) | main eave 10.7 m; turret corbel bottom 8.8 m; turret body 10.4 … 12.9 m, r 1.55 m; turret cone apex 16.5 m; turret spike 18.4 m; main roof kink 14.7 m (square 3.65 m); main tile apex 22.2 m; spike top 25.0 m | measured (photo E1: 37 px/m at the façade from the OSM width 9.54 m; camera about 25 m away from the field of view; depth correction for the turrets ×1.06 and the spire ×1.18) | photo E1 |
| Total height, published | none found | — | — |
| INP scan | "Poarta Ecaterinei (Porta Valachica) - Brașov", 477,867 faces, CC BY 4.0 | published | `https://sketchfab.com/3d-models/1971cb91c6354867b6c3714624306ecc` |

Photo E1: `https://commons.wikimedia.org/wiki/File:Bra%C8%99ov,_Poarta_Ecaterinei,_from_the_west,_2024.jpg` (Antimuonium, CC BY-SA 4.0), frontal west view. Photo E2: `https://commons.wikimedia.org/wiki/File:Bra%C8%99ov_-_Poarta_Ecaterinei_(2023)_-_img_01.jpg` (Chainwit., CC BY 4.0), the east side.

### 11.2 Decomposition (frame of §7.2; `u` SSE, `v` ENE = the town)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| EC1 | Walls | `box u −4.77 … 4.77`, `v −4.62 … 4.60`, `h 0 … 10.7` | white plaster `#E9E5D8` |
| EC2 | Rusticated base | `panel` on the west face `("v", −4.62, −1)`, `u −4.77 … 4.77`, `h 0 … 6.3`, offset 0.10 | sandstone `#8C7D69` |
| EC3 | West arch | `arch` (§7.4) on the face `("v", −4.62, −1)`, `u −1.65 … 2.15`, `h_spring 2.6` (crown 4.5), offset 0.15 (in front of EC2), `top 4.8`; spandrel colour = EC2 | dark `#2B2724` |
| EC4 | East arch | `arch` on the face `("v", 4.60, +1)`, `u −1.80 … 2.30`, `h_spring 2.6` (crown 4.65), `top 4.95`; spandrel colour = EC1 | dark `#2B2724` |
| EC5 | Main roof, lower stage | `frustum`: EC1 rectangle grown 0.4 m at `h 10.7` → square 3.66 m centred (0.00, −0.01) at `h 14.7` | tiles `#8E4B33` |
| EC6 | Spire | `cone`: the 3.66 m square at `h 14.7` → apex (0.00, −0.01) at `h 22.2` | tiles `#8E4B33` |
| EC7 | Finial | `box` 0.15 × 0.15 m, `h 22.2 … 25.0`; ball `octagon` r 0.25, `h 23.0 … 23.5` | `#3B3B3B` |
| EC8 | Corner turrets (4) | Centres (±3.37, −3.22) and (±3.37, 3.20) (corners inset 1.4 m). Each: corbel `frustum` `octagon` r 0.60 at 8.8 → r 1.55 at 10.4; body `prism` `octagon` r 1.55, `h 10.4 … 12.9`; roof `cone` on `octagon` r 1.70 at 12.9 → apex 16.5; spike `box` 0.10 × 0.10 m, `h 16.5 … 18.4` | body `#E9E5D8`, roof `#8E4B33`, spike `#3B3B3B` |

Highest point: 25.0 m. Eave: 10.7 m. About 530 triangles.
Assumed: the east arch spring (2.6 m, as the west), the corner inset 1.4 m (photo E1 gives 1.7 m to the turret centre on the west face; 1.4 m lets the turrets stand 0.03–0.18 m proud of the faces, as in photo E2).

### 11.3 What a visitor must recognise

- **From the west (outside the wall, Str. Poarta Șchei and the park):** a white square tower with a dark stone base and an arch; four round turrets with pointed tiled cones at the upper corners; a tall central spire. Five points in all.
- **From the town (east):** the same crown of five points over the lower roofs; the larger east arch.
- **From Tâmpa:** five spikes over a small square.

### 11.4 Omit

The inscriptions and the coat of arms, the triangular slots of the drawbridge chains, windows and loopholes, the weathervanes (except the central spike), the tile pattern, the adjoining houses (they stay generated), the lost round tower "Puppes" at the south corner.

## 12. Bastionul Țesătorilor (Weavers' Bastion)

### 12.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Plan | 15-vertex outline: a straight NE side (`u ≈ 18.9`, 36.6 m), a straight SE side (E corner (18.85, −20.03) → S corner (−17.66, −13.05), 37.2 m), a curved side SW–W–NW, a 7.2 × 2.2 m projection at the N corner (`u 11.76 … 18.94`, `v 16.57 … 18.84`) | measured | OSM |
| Plan, published | hexagonal, 1,616 m² | published | `https://ro.wikipedia.org/wiki/Bastionul_Țesătorilor_din_Brașov` (CC BY-SA 4.0) |
| Conflict | 1,616 m² (published) vs 1,315.5 m² (OSM). The published value may include the moat side (assumed). I follow OSM. | — | — |
| Levels, galleries | 4 levels; oak galleries on 3 and 4 levels inside the walls, around a courtyard | published; measured (photo T4, scan thumbnail) | ro.wikipedia; photo T4 |
| Walls | 4 m thick at the base, 1 m at the 4th level (also "1.5 … 4 m" on the same page) | published (conflict inside the page; not used, the model is solid) | ro.wikipedia |
| Towers | two guard towers, NE and SE; "three turrets dominate the top" | published | ro.wikipedia |
| Towers, measured | three square towers with pyramid roofs: a tall one at the S corner, smaller ones at the E and N corners | measured (photos T1–T3, scan thumbnail); corner assignment assumed (see below) | photos |
| Outer wall | a second wall on the SW side (1554): a lower stone wall with a tiled pent roof in front of the main wall | published; measured (photos T1, T2) | ro.wikipedia; photos |
| Roof | a ring roof, high at the outer wall, sloping down into the courtyard | measured (photo T4, scan thumbnail) | photo T4 |
| NE wall | top about 11.4 m above its foot at the N end; ground rises about 7.5 m along the NE side to the E corner; E tower eave about 8.6 m, apex about 12 m above its own foot | measured (photo T3; scale 14 px/m from the OSM NE side 39 m) | photo T3 |
| Height, published | none found | — | — |
| Terrain | outside the GEDTM30 window (brief 09 widens it). GLO-30 relief 14 m includes the building: not usable. | measured | — |
| INP scan | "Bastionul țesătorilor - Brașov", 1,658,893 faces, CC BY 4.0 | published | `https://sketchfab.com/3d-models/a71e855fc6604d4cb4638ac888682ac8` |

Photos: T1 `https://commons.wikimedia.org/wiki/File:Bastionul_%C5%A2es%C4%83torilor_-_Weberbastei_-_Tak%C3%A1csok_b%C3%A1sty%C3%A1ja.JPG` (Pudelek, CC BY-SA 3.0), the curved side from the W with the tennis courts; T2 `https://commons.wikimedia.org/wiki/File:RO_BV_Bra%C8%99ov_Bastionul_%C8%9Aes%C4%83torilor_1.JPG` (Firilacroco, CC BY-SA 3.0 ro), the S corner and the SE wall; T3 `https://commons.wikimedia.org/wiki/File:Bastionul_%C8%9Aes%C4%83torilor,_Bra%C8%99ov_-_panoramio.jpg` (Andrei Dan Suciu, CC BY 3.0), the NE side from the park; T4 `https://commons.wikimedia.org/wiki/File:BV_TesatorilorInterior1.jpg` (Whitepixels, CC0), the courtyard; T5 `https://commons.wikimedia.org/wiki/File:BVModel_BastTesatori.jpg` (Whitepixels, CC0), the 1896 town model.
Corner assignment: OSM puts the tennis courts (way/271055683, way/271055682) at `v +32 … +60`, NW of the bastion. In T1 they are in the left foreground, so T1 looks east at the curved side, and its right (tall) tower stands at the S corner. T3 shows two small towers at the ends of a straight wall with the town wall going on from the right end: the NE side, with towers at the E and N corners. This matches "NE and SE" only loosely. The owner or the implementer should check it in a top view against the INP scan (§15.2).
Decision: one eave level for the ring (13.0 m outside). In reality the NE wall top rises about 4 m toward the E corner (photo T3). A single level keeps the ring roof one `loft`.

### 12.2 Rings (frame of §7.2)

All rings have 11 vertices in the same order (counter-clockwise), so that `frustum` and `loft` can join them.

- **S** (simplified outline; the N projection becomes the N tower; collinear vertices dropped): (18.85, −20.03), (18.93, 16.57), (8.77, 16.77), (2.59, 17.06), (−5.84, 16.44), (−14.99, 14.40), (−19.67, 10.65), (−22.82, 5.60), (−24.02, 0.18), (−22.22, −6.75), (−17.66, −13.05). Area 1,298.9 m².
- **M** (main wall; S inset 2.5 m on every edge except the NE edge, which is inset 0.3 m): (18.56, −17.43), (18.62, 14.08), (8.69, 14.27), (2.62, 14.56), (−5.47, 13.96), (−13.88, 12.09), (−17.77, 8.97), (−20.47, 4.64), (−21.45, 0.23), (−19.92, −5.67), (−16.22, −10.78). Area 1,040.1 m².
- **C77** (M inset 7.7 m): (10.88, −8.12), (10.91, 6.53), (8.43, 6.57), (2.73, 6.84), (−4.35, 6.32), (−10.46, 4.96), (−11.94, 3.78), (−13.24, 1.69), (−13.53, 0.37), (−12.83, −2.33), (−11.77, −3.79).
- **C** (courtyard; M inset 8.0 m): (10.58, −7.76), (10.61, 6.23), (8.42, 6.27), (2.73, 6.54), (−4.30, 6.02), (−10.33, 4.68), (−11.71, 3.57), (−12.96, 1.57), (−13.22, 0.38), (−12.55, −2.20), (−11.60, −3.52). Area 264.2 m².

The insets are offsets of the edge lines, intersected at each vertex; no edge disappears (checked). The 8 m ring depth is assumed (galleries plus walls, photo T4).

### 12.3 Decomposition

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| TS1 | Outer lower wall | `prism` of S, `h 0 … 7.0` | plaster `#DCD6C8` |
| TS2 | Pent roof of the outer wall | `frustum`: S at `h 7.0` → M at `h 8.2` | tiles `#A4563B` |
| TS3 | Main ring walls | `prism` of M with the hole C77, `h 0 … 9.5` | plaster `#E4DFD3` |
| TS4 | Galleries (courtyard face) | `prism` of C77 with the hole C, `h 0 … 9.5` | dark wood `#5E554B` |
| TS5 | Ring roof | `loft` [(M, 13.0), (C, 9.5), (M, 9.5)]: the outer face M 9.5 → 13.0 continues the wall, the roof slopes from M at 13.0 down to C at 9.5 (about 24°), the underside lies flat on TS3 and TS4 | tiles `#A4563B` (one colour; the outer band is tile-coloured, acceptable) |
| TS6 | S tower (tall) | Rotated box (§7.4): corner `(pu, pv)` = (−16.22, −10.78) (M's S vertex), `n` = (0.9822, −0.1878) (along the SE wall to the E), `d 0 … 6.0`, `s 0 … 6.0` (with `place()`, `s` runs along (0.1878, 0.9822), into the bastion), `h 0 … 18.0`; pyramid: `cone` on the top square grown 0.3 m at 18.0 → apex at the centre at 23.0 | walls `#E4DFD3`, roof `#A4563B` |
| TS7 | E tower | `box u 13.56 … 18.56`, `v −17.43 … −12.43`, `h 0 … 16.0`; pyramid grown 0.3 m, apex 19.5 | as TS6 |
| TS8 | N tower | `box u 11.76 … 18.94`, `v 11.66 … 18.84` (on the OSM projection), `h 0 … 14.5`; pyramid grown 0.3 m, apex 17.5 | as TS6 |

Highest point: 23.0 m. Eave: 13.0 m. About 520 triangles.
TS5 has a tile-coloured outer band from 9.5 to 13.0 m. If that reads wrong, split TS5 into a white `prism` of (M minus C77) from 9.5 to 13.0 m and a 2-ring roof; that needs a closed solid again, so keep the single loft first and look at the previews.
Heights: 13.0 m outside (photo T3 gives 11.4 m above the N foot; the lowest ground, on the ditch side, is assumed about 1.5 m lower), towers from photos T1–T3 with the 13.0 m wall as the scale (assumed, ±15 %).

### 12.4 What a visitor must recognise

- **From Tâmpa and the cable car (above):** a ring of red roof around an open courtyard. Keep the courtyard open; this is the main view.
- **From the town side (N and NE, Str. George Coșbuc and the park):** a white polygonal fortress block with a red ring roof, square towers with pyramid roofs at the corners.
- **From the W and S (the tennis courts, the Șchei side):** the curved side with the lower outer wall and its tiled ledge; the tall tower at the S corner.

### 12.5 Omit

Loopholes and windows, the dates on the walls, the gallery arcade at the top of the SE wall, the stone and brick texture of the outer wall, the rise of the NE wall top, the 1800 guild rooms, the town walls (barrier ways, not buildings), the Olimpia building.

## 13. Biserica Sfântul Nicolae (Șchei)

### 13.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Plan | 76-vertex outline: west front `u −24.5 … −18.9`; chapels S (`u −18.7 … −7.4`, `v −13.8 … −6.3`) and N (`u −19.9 … −4.5`, `v 5.1 … 10.9`); nave `u −4.5 … 16.9`, `v` about −6.0 … 6.1; north porch `u 2.1 … 7.4`, `v 6.0 … 9.3`; east end `u 16.9 … 29.8` with three round lobes (N, E, S) | measured | OSM |
| Layout, published | rectangular nave with a round apse to the east; two side chapels, N (1733–1738) and S (1750–1752); at the front a larger tower whose roof carries four turrets, and a smaller tower over the entrance flanked by two turrets; clock tower 1751 | published | `https://ro.wikipedia.org/wiki/Biserica_Sfântul_Nicolae_din_Șcheii_Brașovului`, `https://en.wikipedia.org/wiki/St._Nicholas_Church,_Brașov` (CC BY-SA 4.0); `https://ceasuripentruromania.ro/articles/058-biserica-sf-nicolae-schei.html` |
| Height, published | none found (ro, en, hu Wikipedia, Wikidata, web search) | — | — |
| Clock tower front width | 4.7 m (porch base, with pilasters) | measured (photo SN2: a person at the door, 1.75 m assumed) | photo SN2 |
| Heights (photo SN1) | clock tower: clock centre 16.0 m, cornice 19.8 m, roof kink 24.6 m, ball 29.4 m, cross top 31.2 m. Main tower: cornice 23.2 m, pinnacle tips 30.0 m, spire kink 32.6 m, ball 43.5 m, cross top 46.5 m. Front turrets: body top 13.1 m, spire 17.7 m | measured (photo SN1: scale 38.3 px/m from the 4.7 m width; camera tilt 18.7° from the convergence of the tower edges; focal length about 1,400 px (assumed field of view; it puts the horizon at the 1.6 m row, which checks it); distance 36.5 m; depth offsets: clock tower +2.5 m, main tower front +6 m, centre +9.5 m) | photo SN1 |
| Main tower position | 2.5 m north of the axis (centre `v` +2.5) | measured (photos SN1, SN2: the main spire stands left of the clock spire in two frontal views; rough) | photos |
| Colours | white-grey plaster, dark slate spires, red tiled cones on the chapels and the east lobes | measured (photos) | photos |
| INP scan | "Biserica Sfântul Nicolae - Brașov", 2,389,008 faces, CC BY 4.0 | published | `https://sketchfab.com/3d-models/1594c5c12122434a868f8cbef73456ef` |

Photo SN1: `https://commons.wikimedia.org/wiki/File:Biserica_Sf%C3%A2ntul_Nicolae_%C5%9Echeii_Bra%C5%9Fovului_-_imagine_frontal%C4%83.JPG` (Brigaela, CC BY-SA 3.0 ro), frontal west view. Photo SN2: `https://commons.wikimedia.org/wiki/File:Biserica_Sf%C3%A2ntul_Nicolae_din_Bra%C8%99ov_(2023)_-_img_08.jpg` (Chainwit., CC BY 4.0), west front with a person; not used for heights (the image is cropped, so its pinhole geometry is unknown). Photo SN3: `https://commons.wikimedia.org/wiki/File:Biserica_Sf%C3%A2ntul_Nicolae_din_Bra%C8%99ov,_vedere_laterala.jpg` (Mihai Raducanu, CC BY-SA 4.0), side view from the south.
Wrong turn, recorded: a first pass took the porch as 7.6 m wide (the OSM west bump) and gave a clock tower of 27.5 m and a cross top of 53 m. The person in photo SN2 shows the porch is 4.7 m wide; all heights fell by about a third.

### 13.2 Decomposition (frame of §7.2; `u` E to the altar, `v` N)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| NI1 | Walls | `prism` of the whole outline, `h 0 … 8.0` (chapels, porch and lobes at one height) | plaster `#E3DCCB` |
| NI2 | Nave roof | `gable_roof` on `u −12.8 … 23.6`, `v −6.0 … 6.1`, ridge along `u`, eave 8.0, ridge 15.5 | tiles `#A85A3E` |
| NI3 | East apse roof | `cone`: base (23.60, −6.00), (27.88, −4.23), (29.65, 0.05), (27.88, 4.33), (23.60, 6.10) at 8.0; apex (23.60, 0.05) at 15.5 | tiles `#A85A3E` |
| NI4 | Chapel roofs | `hip_roof` S: `u −18.7 … −7.4`, `v −13.8 … −6.0`, eave 8.0, ridge 11.5; N: `u −19.9 … −4.6`, `v 6.1 … 10.9`, eave 8.0, ridge 11.0 | tiles `#A85A3E` |
| NI5 | Clock tower | `box u −24.3 … −19.3`, `v −2.4 … 2.4`, `h 0 … 19.8` | `#E8E2D2` |
| NI6 | Clock tower roof | `frustum` (squinch, as W3 of §3.2): NI5 rectangle grown 0.3 m at 19.8 → `octagon` r 1.0 centred (−21.8, 0.0) at 24.6; `cone` `octagon` r 1.0 at 24.6 → apex 29.4; ball `octagon` r 0.3, `h 29.3 … 29.9`; cross post `box` 0.12 m, `h 29.9 … 31.2`, bar 0.8 m along `v` at 30.7 | slate `#3E4744`; ball and cross gold `#C9A645` |
| NI7 | Clock faces (3) | `panel` 1.9 × 1.9 m, centre `h 16.0`, centred on the W (`u −24.3`), N (`v 2.4`) and S (`v −2.4`) faces of NI5 | `#F0EDE4` |
| NI8 | Front turrets (2) | at (−21.0, −4.0) and (−21.0, 4.0): `prism` `octagon` r 0.9, `h 0 … 13.1`; `cone` `octagon` r 1.0 at 13.1 → apex 17.7; spike `box` 0.10 m, `h 17.7 … 19.0` | body `#E3DCCB`, spire `#3E4744`, spike `#C9A645` |
| NI9 | Main tower | `box u −18.6 … −12.6`, `v −0.5 … 5.5`, `h 0 … 23.2`; cornice: the rectangle grown 0.3 m, `h 23.2 … 23.6` | `#E8E2D2`; cornice `#CFC6B0` |
| NI10 | Main spire | `frustum` (squinch): the cornice rectangle at 23.6 → `octagon` r 2.2 centred (−15.6, 2.5) at 27.0; `frustum` `octagon` r 2.2 at 27.0 → r 1.1 at 32.6; `cone` r 1.1 at 32.6 → apex 43.0; ball `octagon` r 0.4, `h 43.0 … 43.8`; cross post `box` 0.15 m, `h 43.8 … 46.5`, bar 1.2 m along `v` at 45.6 | slate `#3E4744`; ball and cross `#C9A645` |
| NI11 | Pinnacles (4) | at (−18.2, −0.1), (−13.0, −0.1), (−13.0, 5.1), (−18.2, 5.1): `prism` `octagon` r 0.6, `h 23.6 … 26.0`; `cone` `octagon` r 0.65 at 26.0 → apex 30.0 | body `#E8E2D2`, cone `#3E4744` |
| NI12 | Chapel turrets (2) | at (−13.0, −10.0) and (−12.0, 8.5): `prism` `octagon` r 1.8, `h 8.0 … 13.0`; `cone` `octagon` r 1.95 at 13.0 → apex 18.0 | body `#E3DCCB`, cone `#A85A3E` |
| NI13 | East turret | at (20.2, 0.05): `prism` `octagon` r 2.0, `h 8.0 … 17.5`; `cone` `octagon` r 2.15 at 17.5 → apex 22.0 | as NI12 |

Highest point: 46.5 m. Eave: 8.0 m. About 1,150 triangles (NI1 alone about 300, from the 76-vertex outline).
Assumed: the positions of NI12 and NI13 (photo SN3 and the scan thumbnail show a tiled-cone turret on a chapel and one at the east end; the exact places are not measured), the one wall height of NI1, the nave and chapel roof pitches, the 6 m main tower plan (photo SN3 gives 1.2 × the clock tower width).

### 13.3 What a visitor must recognise

- **From Piața Unirii and Str. Prundului (west):** the clock tower in front of the main tower; two dark needle spires, the rear one higher and set to the north, ringed by four small spires; two small spires at the front corners.
- **From the slopes of Șchei and from Tâmpa:** a long white church with a red tiled roof; the dark spires at the west end; red tiled cones on the chapels and at the east end.
- **From the old town (about 900 m):** the highest point of Șchei: a dark needle above the roofs.

### 13.4 Omit

Murals, the stone portal, windows, the clock hands, the enclosure wall and the cemetery, the cells, the "Prima Școală Românească" (a separate generated building), the half-cones of the N and S lobes (flat at 8.0 m), the north porch roof, the crosses on the small spires.

## 14. Poarta Șchei (Șchei Gate)

### 14.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Plan | rectangle `u −7.06 … 7.18`, `v −4.50 … 4.55` (8 OSM vertices, collinear on it) | measured | OSM |
| Passages | along `v`: road way/271473113 (`tunnel=building_passage`) at `u` 0.0 … 0.3; footway way/1081152274 (`tunnel=building_passage`) at `u` −5.4 … −5.8. A third opening at about `u` +5.7 shows in the photos; OSM has no way through it. | measured | OSM; photo S1 |
| Form | neoclassical triumphal arch of stone and brick; three arches: a large central one for vehicles, two smaller side ones for pedestrians; 1827–1828; roof structure replaced after 1977 | published | `https://ro.wikipedia.org/wiki/Poarta_Șchei_din_Brașov` (CC BY-SA 4.0); `https://turism.brasovcity.ro/index.php/obiective/detail_en/19` (via search result) |
| Dimensions, published | none found | — | — |
| Heights and arches (photo S1) | cornice 9.4 m; low tiled roof; attic block top about 11.4 m (set back; 12 m after the depth correction); central arch 3.3 m wide, crown 5.8 m; side arches 1.6 m wide, crown 3.3 m | measured (photo S1: 43 px/m from the OSM width 14.24 m; near-frontal) | photo S1 |
| Colour | ochre plaster, red tiles | measured (photo S1) | photo S1 |
| INP scan | "Poarta Schei - Brașov", 861,963 faces, CC BY 4.0 | published | `https://sketchfab.com/3d-models/a51b1692fe3943079419721feb62a217` |

Photo S1: `https://commons.wikimedia.org/wiki/File:Bra%C8%99ov,_Poarta_Schei,_from_the_west,_2024.jpg` (Antimuonium, CC BY-SA 4.0), the outside (Șchei) face.

### 14.2 Decomposition (frame of §7.2; `u` SSE, `v` ENE = the town; the Șchei side is −v)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| SC1 | Body | `box u −7.06 … 7.18`, `v −4.50 … 4.55`, `h 0 … 9.4` | ochre `#D8BE86` |
| SC2 | Roof | `frustum`: the SC1 rectangle at 9.4 → rectangle inset 1.8 m (`u −5.26 … 5.38`, `v −2.70 … 2.75`) at 10.4 | tiles `#B4593A` |
| SC3 | Attic | `box u −6.6 … 6.7`, `v −1.5 … 1.5`, `h 9.4 … 12.0` | light ochre `#DDC791` |
| SC4 | Arches, both faces (6) | `arch` (§7.4) on `("v", −4.50, −1)` and on `("v", 4.55, +1)`: central `u −1.50 … 1.90`, `h_spring 4.1` (crown 5.8); side `u −6.40 … −4.80` and `u 4.90 … 6.50`, `h_spring 2.5` (crown 3.3); spandrel colour = SC1 | dark `#2E2A26` |

Highest point: 12.0 m. Eave: 9.4 m. About 400 triangles.
Assumed: the attic depth (3.0 m), the arches on the town face (same as the Șchei face), the right side arch position (symmetric).

### 14.3 What a visitor must recognise

- **From the Șchei side (SW; the street from Biserica Sfântul Nicolae):** a broad ochre gate across the street; three arches, the central one large; a flat attic block on top.
- **From the town side (NE):** the same, at the end of Str. Poarta Șchei.
- At 300 m it is a low ochre block with a dark central arch on the street axis.

### 14.4 Omit

The inscriptions, the battered side pylons, the entablature and its triglyphs, the school next to it.

## 15. Further candidates and the INP scans

### 15.1 Short list inside the 2 × 2 km square

Offsets are OSM centroids (measured), metres east and north of the origin.

| Candidate | OSM | Offset (E, N) | Area | INP scan | Is a generated volume good enough? |
|---|---|---|---|---|---|
| Bastionul Graft | way/270789372 | (−126, +58) | 428.4 m² | yes | No, partly: it bridges the Graft brook below Turnul Alb. A box with a hipped roof and a dark arch over the brook would read. Small model. |
| Bastionul Fierarilor | way/270789271 | (−243, −149) | 757.1 m² | no (not found) | Yes, with a reviewed height and a hipped roof. |
| Sinagoga Neologă (Beth Israel) | way/270789225 | (−87, −300) | 497.8 m² | yes ("Sinagoga Belt Israel") | Probably yes: it stands in a courtyard (address Str. Poarta Schei 29). Not researched further. |
| Biserica Sfânta Treime | way/272866522 | (−1053, −1193) | 423.6 m² | — | Outside the square (53 m west, 193 m south of its corner). Drop. The "Sfânta Treime – Cetate" church (node/2907876692) lies in way/270789214 (`building=church`, no name, 1,384.5 m², at (−136, −49)); that area is too large for one church: check the mapping first. INP has "Biserica Sfânta Treime din Cetate". |
| Tâmpa cable car, lower station | way/243966776 | (+329, −336) | 148.8 m² | no | Yes (`ele=640`). |
| Tâmpa cable car, upper station | way/243966777 | (+624, −706) | 133.5 m² | no | Yes (`building:levels=3`, `roof:shape=saltbox`, `ele=960`). The cable (way/37576367) could be a thin line later. |
| "Brașov" sign on Tâmpa | node/11151033893 (`tourism=attraction`); node/295148065 (disused viewpoint) | (+354, −816) | point | no | No: OSM has only a point, so nothing is drawn. The letters are the best-known sight from the town. No published letter size found (searched); a Commons photo measurement is needed. Worth a small model (six letter boxes or one panel). |
| Cetățuia de pe Strajă | way/29603043 (`historic=fortress`, `barrier=city_wall`, no `building`) | (+217, +814) | 4,712 m² inside the ring | yes | No: the wall ring is not a building, so nothing is drawn. A low wall ring with corner bastions would read from Tâmpa. Check the buildings inside first. |
| Biserica Romano-Catolică Sf. Petru și Pavel | way/271476824 | (0, +285) | 898.4 m² | yes | No: it has a tower that a generated volume flattens. Candidate after the gates. |
| Biserica Adormirea Maicii Domnului (Piața Sfatului) | way/314375354 | (+46, +116) | 376.4 m² | yes | Partly: it stands in a courtyard on the square, with domes. Candidate. |
| Wall towers: Turnul Vânătorilor and 4 unnamed, Turnul Măcelarilor | way/271103805, way/271103807, way/1081152259, way/1081152260, way/1081152261, way/314376454 | (+311, −227) … (−200, −82) | 43–62 m² | Turnul Funarilor, Turnul Acarilor, Turnul pulberăriei, Turnul Porții Tâmpa (names do not map 1:1 to OSM) | Mostly: one shared "wall tower" model (box and pyramid roof, one height each) would fit all. |
| Bastionul Funarilor, Bastionul Postăvarilor | way/843403215, way/843403214 | (+287, −259), (+674, +29) | 813.3, 189.9 m² | Postăvarilor yes | Yes, with a height review. |

### 15.2 INP scans of the eight landmarks

The INP (account `cimec`) publishes 41 models that match "Brașov" (Sketchfab API search, 2026-12-11), all "CC Attribution" (CC BY 4.0, `http://creativecommons.org/licenses/by/4.0/`), all with `isDownloadable: true`. The project credit in each description: "Monumente de patrimoniu 3D ale Municipiului Brașov", co-financed by Primăria Brașov, made by SFX iReality Media; "INP hosts the model but does not vouch for the information".

| Landmark | Model | Faces | Licence checked |
|---|---|---|---|
| Casa Sfatului | `https://sketchfab.com/3d-models/51c9ea88b31f4f21a49383b28ba147da` | 1,812,941 | CC BY 4.0, downloadable |
| Biserica Neagră | `https://sketchfab.com/3d-models/8458157f7a71408189c4d630ce82133b` | 3,505,496 | CC BY 4.0, downloadable |
| Turnul Alb | `https://sketchfab.com/3d-models/ff94be409e5b4deb8510f1495c18f8f5` | 778,429 | CC BY 4.0, downloadable |
| Turnul Negru | `https://sketchfab.com/3d-models/cc01492e51de4ae6a57fcc5f68ba7bd7` | 2,702,334 | CC BY 4.0, downloadable |
| Poarta Ecaterinei | `https://sketchfab.com/3d-models/1971cb91c6354867b6c3714624306ecc` | 477,867 | CC BY 4.0, downloadable |
| Bastionul Țesătorilor | `https://sketchfab.com/3d-models/a71e855fc6604d4cb4638ac888682ac8` | 1,658,893 | CC BY 4.0, downloadable |
| Biserica Sfântul Nicolae | `https://sketchfab.com/3d-models/1594c5c12122434a868f8cbef73456ef` | 2,389,008 | CC BY 4.0, downloadable |
| Poarta Șchei | `https://sketchfab.com/3d-models/a51b1692fe3943079419721feb62a217` | 861,963 | CC BY 4.0, downloadable |

The download endpoint needs a login (HTTP 401). The public metadata has no dimensions. So the scans did not give values here.
Use for the owner: with a login, one download per landmark can check the photo values of Part 2 (heights, tower positions of §12 and §13) in an afternoon. The parametric models stay; the scans are a measurement source, not a replacement (a scan has 0.5–3.5 M faces against a budget of 1,500 triangles).

## 16. Sources (Part 2)

- OSM © OpenStreetMap contributors, ODbL 1.0 (pinned PBF of `sources/SOURCES.json`).
- GEDTM30 v1.2 (CC BY 4.0) and Copernicus GLO-30 for the terrain checks (§6 of `terrain.md`).
- Wikipedia pages (CC BY-SA 4.0), fetched 2026-12-11: ro `Turnul_Alb_din_Brașov`, `Turnul_Negru_din_Brașov`, `Poarta_Ecaterinei_din_Brașov`, `Bastionul_Țesătorilor_din_Brașov`, `Poarta_Șchei_din_Brașov`, `Biserica_Sfântul_Nicolae_din_Șcheii_Brașovului`; de `Katharinentor_(Kronstadt)`; hu `Katalin-kapu`, `Szent_Miklós-templom_(Brassó)`; en `St._Nicholas_Church,_Brașov`.
- Wikidata (CC0): Q997089, Q750784, Q542499, Q1316258, Q1086906, Q718353 (no P2048 height).
- G. Nussbächer, "450 Jahre Katharinentor in Kronstadt", Karpatenrundschau, 26.11.2009: `https://forumkronstadt.ro/karpatenrundschau-artikel/artikel/450-jahre-katharinentor-in-kronstadt/` (also `https://kulturstiftung.org/zeitstrahl/das-katharinentor-in-kronstadt`).
- `https://ceasuripentruromania.ro/articles/058-biserica-sf-nicolae-schei.html` (towers of Biserica Sfântul Nicolae).
- Commons photos, licences as listed in §9–§14 and §8. I read proportions only; I copied no geometry. Local copies and `LICENCES.txt`: `/Volumes/geana/NAS-devbox/3d-cities/research/landmarks-11/photos/`.
- INP models on Sketchfab (CC BY 4.0): metadata only, §15.2. API answers saved in `/Volumes/geana/NAS-devbox/3d-cities/research/landmarks-11/web/`.
- Scripts (not in git): `/private/tmp/claude-501/s/422993064509/scratchpad/lm11/` (`osm_frames.py`, `osm_more.py`, `terrain_relief.py`, `geom.py`, `tes.py`, `commons_get.py`); a copy is kept in `/Volumes/geana/NAS-devbox/3d-cities/research/landmarks-11/scripts/`.


## 17. Amendments from the review of 2026-12-11 (accepted by the overseer)

Source: `docs/reviews/2026-12-11-opus-review-wide.md`, question 3. These texts replace the parts of §12.3 and §13.2 that they name. Also from that review: L3 (Casa Sfatului tower T1 moves 0.07 m, flush with the C1 wall), L4 (bastion N tower 0.1 m out, as the S and E towers), L10 (Poarta Ecaterinei: the main roof EC5 must not cover the inner half of the four turrets; start the turrets outside the grown roof or lower the roof growth to 0), L11 (bastion ring roof TS5: a visible outward tile slope above the wall, not a vertical band).

### 17.1 Bastionul Țesătorilor: an eave level for each vertex of the ring

Add after the table of §12.3:

> **Amendment (2026-12-11, review 15): eave level for each vertex.** The ground under the outline rises 10.1 m (GEDTM30, brief 12). One eave level buries the NE wall. Each vertex `i` of M gets a rise `r_i` in metres. The same rise applies to vertex `i` of C77 and C, because the rings share the vertex order.
>
> - YAML key `rise`: a list of 11 values, in the vertex order of M. The default is 0 for each vertex.
> - Values: vertex 0 (the E corner, M (18.56, −17.43)) gets 4.0 m. All other vertices get 0. So the NE edge (vertices 0–1) and the SE edge (vertices 10–0) rise linearly towards the E corner. Label: measured for the NE edge (photo T3: "the NE wall top rises about 4 m toward the E corner"); assumed for the SE edge.
> - `loft` (§7.4) accepts a height for each vertex: in a pair `(poly_uv, h)`, `h` is a number or a list with one value for each vertex.
> - TS3: `loft` [(M, foot), (M, 9.5 + r), (C77, 9.5 + r), (C77, foot)] replaces the prism. TS4: `loft` [(C77, foot), (C77, 9.5 + r), (C, 9.5 + r), (C, foot)] replaces the prism. With all `r_i` = 0, both are the solids of the table.
> - TS5: `loft` [(M, 13.0 + r), (C, 9.5 + r), (M, 9.5 + r)].
> - TS1 and TS2 do not change.
> - TS7 (E tower): `h 0 … 20.0`, apex 23.0 (were 16.0 and 19.5), so that the tower stands above the raised eave (17.0 m) at its corner. The highest point stays 23.0 m. `eave_m` stays 13.0 m.
> - Checks: every part stays closed with outward normals; the courtyard stays open; with `rise` all 0, the model equals the model without the key.
> - Limit: this does not fix the S corner. GEDTM30 puts the ground there 8.9 m above `z_base`, but photos T1 and T2 show low ground and a tall wall at the S corner. Do not add a rise there from the terrain alone. Check the S and W sides against the INP scan first (§15.2).

Remove "the rise of the NE wall top" from §12.5 (Omit).

### 17.2 Biserica Sfântul Nicolae: the clock tower box inside the outline

Replace rows NI5, NI6 and NI7 of §13.2:

> | NI5 | Clock tower | `box u −23.1 … −18.1`, `v −2.4 … 2.4`, `h 0 … 19.8` | `#E8E2D2` |
> | NI6 | Clock tower roof | `frustum` (squinch, as W3 of §3.2): NI5 rectangle grown 0.3 m at 19.8 → `octagon` r 1.0 centred (−20.6, 0.0) at 24.6; `cone` `octagon` r 1.0 at 24.6 → apex 29.4; ball `octagon` r 0.3, `h 29.3 … 29.9`; cross post `box` 0.12 m, `h 29.9 … 31.2`, bar 0.8 m along `v` at 30.7 | slate `#3E4744`; ball and cross gold `#C9A645` |
> | NI7 | Clock faces (3) | `panel` 1.9 × 1.9 m, centre `h 16.0`: on the W face (`u −23.1`) centred at `v 0`; on the N (`v 2.4`) and S (`v −2.4`) faces centred at `u −20.6` | `#F0EDE4` |

Add under the table:

> Amendment (2026-12-11, review 15): NI5 to NI7 moved 1.2 m east. Measured (OSM, pinned PBF): the west edge of the outline is at u −24.4 for v < 0, but only at u −23.0 … −23.1 for v ≥ 0. The box of Part 2 stood 1.22 m outside the outline at its NW corner. The box keeps its width of 4.8 m (photo SN2: 4.7 m) and its depth of 5.0 m. Its east 0.5 m lies inside NI9 and is hidden. The footprint test uses the 1.5 m zone for NI5 to NI7 again.

# Part 3 — Two more Brașov churches (brief 17, 2026-12-11)

## 18. Common rules for Part 3

### 18.1 Evidence

- OSM: the same extract as §7.1 (`brasov-2km.osm.pbf`, sha256 `8fbbcf48…`), origin lon 25.5890, lat 45.6420.
- **INP scans on Wikimedia Commons, without a login.** The heritage institute's Brașov scans are also on Commons as binary STL files, CC BY 4.0. This removes the login blocker of §15.2. All eight Brașov landmarks of Part 1 and Part 2 have a file there (for example `File:Casa Sfatului - Brașov - 51c9ea88b31f4f21a49383b28ba147da.stl`).
- I downloaded two scans (sha256 below). I read them with NumPy. I did not copy any mesh into the scene. I read dimensions only, as from a photo.
  - Petru și Pavel: `https://commons.wikimedia.org/wiki/File:Biserica_Romano-Catolică_Sfinții_Petru_și_Pavel_-_bc6e0e04ca0342c9b4afd5540cf2c168.stl`, 1,206,048 triangles, sha256 `159717ac…`.
  - Adormirea: `https://commons.wikimedia.org/wiki/File:Biserica_„Adormirea_Maicii_Domnului”_-_Braşov_-_4a0353a7585c49e987209989a3098265.stl`, 4,113,820 triangles, sha256 `e54e2eaa…`.
- **Scan units are not metres.** Each scan has its own scale. I fit the scale `s`, a rotation and a shift so that the footprint of the scan points 5 to 14 units above the ground matches the OSM outline in the frame (intersection over union, Nelder–Mead). Then `h = s · (z − z_ground)`.
  - Petru și Pavel: `s` = 0.745, IoU 0.865. Check: the nave length is 30.2 m in the scan and 30.5 m in OSM; the nave roof width is 19.0 m in the scan and 18.8 m in OSM. After the fit I moved the scan +1.6 m along `u`, so that its west end lies on the OSM west end.
  - Adormirea: `s` = 0.941, IoU 0.885. Check: the length at the cornice is 32.3 m in the scan and 32.5 m in OSM.
  - Calibration check: the Poarta Ecaterinei scan (Commons, same series), scaled to the published plan of 9.2 m (§11.1), gives a top of about 25 m. The photo value of §11 is 25.0 m.
- Error of a scan value: about ±3 % (the scale fit), so ±1.2 m on the Petru și Pavel cross. This is better than the ±10 % of the photo values in Part 2.
- Label in the tables: **measured (scan)**. Positions in plan follow the OSM outline where the scan and OSM differ, because every part must stay inside the outline.
- Photos for colours: listed in each section, licences in `research/landmarks-17/photos/LICENCES.txt`.
- Scripts (not in git): `/private/tmp/claude-501/s/422993064509/scratchpad/lm17/` (`stl17.py`, `scanfit17.py`, `prof17.py`, `ground17.py`, `verify17.py`, `relief17.py`). Data: `/Volumes/geana/NAS-devbox/3d-cities/research/landmarks-17/`.

### 18.2 Frames and guards

Frame rule of §1.1. The frame part is the outline way itself.

| Landmark (YAML key) | Outline way | Measured area | `a` (u from east, CCW) | `u` points to | `v` points to | Centroid (east, north) from origin | Rectangle sides, ratio | `axis_fold` |
|---|---|---|---|---|---|---|---|---|
| Biserica Sf. Petru și Pavel (`biserica_petru_pavel`) | way/271476824 | 898.4 m² | −12.52° | bearing 102.5° (ESE, the street front) | bearing 12.5° (NNE) | (+0.44, +284.70) m | 46.45 × 24.76 m, 1.88 | no |
| Biserica Adormirea Maicii Domnului (`biserica_adormirea`) | way/314375354 | 376.4 m² | +56.41° | bearing 33.6° (NE, the altar) | bearing 303.6° (NW) | (+46.45, +115.55) m | 32.49 × 12.49 m, 2.60 | no |

Guard: as §1.1 (area 2 %, angle 1°).

Suppressed objects: only the outline way itself. Measured: no other building or `building:part` has its representative point inside either outline buffered 1 m. Neighbours that touch stay generated buildings: way/315261378 and relation 13474961 (touch Petru și Pavel); way/314375353 (the parish house on the square) and way/270786599 (touch Adormirea).

### 18.3 Terrain

GEDTM30 window `sources/gedtm30_brasov_window_ec679d54.tif`, bilinear, samples every 2 m on the outline (measured):

| Landmark | `z_base` | Highest sample | Relief |
|---|---|---|---|
| Petru și Pavel | 585.5 m | 587.1 m | 1.5 m |
| Adormirea | 590.2 m | 592.8 m | 2.7 m |

Both reliefs are below 3 m. No vertex needs an eave rise. The scan agrees: the ground beside Petru și Pavel is 0.9 to 1.1 m above the street at its front.

## 19. Biserica Romano-Catolică Sfinții Petru și Pavel

### 19.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Plan | 16-vertex outline: west choir end `u −23.0 … −17.7`, `v −7.2 … 5.7`; wide part (sacristy N, oratory S) `u −17.7 … −7.05`, `v −12.5 … 12.2`; nave `u −7.05 … 23.4`, `v −9.3 … 9.5`; street front at `u` 23.1 … 23.4 | measured | OSM |
| Layout | baroque, 1776–1782, architect K. J. Lamasch; one tower; the altar faces west; gothicising choir with a 5/8 closure; a two-storey sacristy and an oratory flank the choir; the tribune is on the street side | published | `https://ro.wikipedia.org/wiki/Biserica_Sfinții_Petru_și_Pavel_din_Brașov` (CC BY-SA 4.0) |
| Height, published | none found (ro Wikipedia, Wikidata) | — | — |
| Nave | eave 13.0 m, ridge 24.0 m at `v` 0.1; walls 17.9 m apart, roof 19.0 m wide | measured (scan) | §18.1 |
| Choir and apse | walls `v ±5.7`, eave 13.0 m, ridge 19.8 m; the ridge ends at `u` −19.8; polygonal closure to `u` −22.9 | measured (scan) | §18.1 |
| Wide part | annexes `v` 6.5 … 11.4 on both sides with lean-to roofs: 9.3 m at the outer wall, about 12.6 m at the choir wall | measured (scan) | §18.1 |
| Tower | 5.5 × 5.5 m, centred on the axis, flush with the street front; cornice 27.2 … 27.8 m (6.6 m wide); concave cap to 3.4 m at 29.9 m; neck to 30.6 m; bulb 4.3 m wide at 31.9 m; 2.5 m at 34.0 m; lantern to 34.8 m; ball 37.2 … 37.8 m; cross top 39.8 m | measured (scan) | §18.1 |
| Front blocks | two blocks on the street gable, `v` ±7.5 … ±9.3, 13.0 … 16.6 m | measured (scan) | §18.1 |
| Colours | ochre walls with white trim, red-brown tiles, silver-grey metal cap | measured (photo) | photo PP1 |
| Scan vs OSM | the scan is 1.4 m shorter than OSM at wall level; at the cornice and the front steps it fills the outline within 0.5 m. OSM traced the roof outline. I keep the OSM outline for the walls. | measured | §18.1 |

Photo PP1: `https://commons.wikimedia.org/wiki/File:MuresenilorCatholicChurch.jpg` (Whitepixels, CC0), view from Tâmpa. Photo PP2: `https://commons.wikimedia.org/wiki/File:BV_StrMuresenilor_church.jpg` (Whitepixels, CC0), street front.

### 19.2 Decomposition (frame of §18.2; `u` ESE to the street, `v` NNE; the altar is at −u)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| PP1 | Lower body | `prism` of the whole outline, `h 0 … 9.3` | ochre `#DCC08A` |
| PP2 | Nave walls | `box u −7.05 … 23.08`, `v −9.27 … 9.53`, `h 9.3 … 13.0` | ochre `#DCC08A` |
| PP3 | Choir walls | `prism` of (−7.05, −5.6), (−20.7, −5.6), (−23.0, −2.3), (−23.0, 2.3), (−20.7, 5.6), (−7.05, 5.6), `h 9.3 … 13.0` | ochre `#DCC08A` |
| PP4 | Nave roof | `gable_roof` on `u −7.05 … 23.08`, `v −9.27 … 9.53`, ridge along `u`, eave 13.0, ridge 24.0. Its east gable triangle is the street gable. | tiles `#A0563A` |
| PP5 | Choir roof | `gable_roof` on `u −19.8 … −7.05`, `v −5.6 … 5.6`, ridge along `u`, eave 13.0, ridge 19.8 | tiles `#A0563A` |
| PP6 | Apse roof | `cone`: base (−19.8, −5.6), (−20.7, −5.6), (−23.0, −2.3), (−23.0, 2.3), (−20.7, 5.6), (−19.8, 5.6) at 13.0; apex (−19.8, 0.0) at 19.8 | tiles `#A0563A` |
| PP7 | North lean-to | `frustum`: bottom ring (−17.7, 12.24), (−7.55, 12.24), (−7.55, 5.6), (−17.7, 5.6) at 9.3 → top ring (−17.7, 5.6), (−7.55, 5.6), (−7.55, 5.6), (−17.7, 5.6) at 12.6 (a wedge; repeated vertices allowed) | tiles `#A0563A` |
| PP8 | South lean-to | as PP7: bottom ring (−17.27, −12.52), (−7.05, −12.52), (−7.05, −5.6), (−17.27, −5.6) at 9.3 → top ring on the `v −5.6` edge at 12.6 | tiles `#A0563A` |
| PP9 | Tower | `box u 17.55 … 23.05`, `v −2.77 … 2.73`, `h 0 … 27.2` | ochre `#DCC08A` |
| PP10 | Tower cornice | the PP9 rectangle grown 0.55 m, `h 27.2 … 27.8` | white `#EEE8DA` |
| PP11 | Tower cap | `frustum` (squinch, as NI6): the PP9 rectangle grown 0.10 m at 27.8 → `octagon` r 1.84 centred (20.30, −0.02) at 29.9; `prism` `octagon` r 1.84, `h 29.9 … 30.6`; `frustum` `octagon` r 1.84 at 30.6 → r 2.33 at 31.9; `frustum` r 2.33 at 31.9 → r 1.35 at 34.0; `frustum` r 1.35 at 34.0 → r 0.42 at 34.8; `cone` `octagon` r 0.42 at 34.8 → apex 37.2 | metal `#BFC3C6` |
| PP12 | Finial | as `_finial`: ball `octagon` r 0.30, `h 37.2 … 37.8`; cross post `box` 0.12 m, `h 37.8 … 39.8`; bar 1.1 m along `v` at 39.1 | gold `#C9A645` |
| PP13 | Front blocks (2) | `box u 21.9 … 23.0`, `v −9.2 … −7.5` and `box u 21.9 … 23.3`, `v 7.6 … 9.3`, both `h 13.0 … 16.6` | white `#EEE8DA` |

Highest point: 39.8 m. Eave: 13.0 m. About 400 triangles.
Checks (script `verify17.py`, measured): every part footprint lies inside the outline; the largest distance outside is 0.00 m. The tower stands 0.14 … 0.24 m inside the street edge. PP13 rises 1.5 … 3.6 m above the PP4 slope, so it does not drown in the roof.
Assumed: the octagonal plan of the cap (the scan gives equal widths along `u` and `v`; I did not test the diagonals), one eave for the nave and the choir, the colours.

### 19.3 What a visitor must recognise

- **From Str. Mureșenilor (ESE):** an ochre baroque front with a tower in its centre; the tower carries a silver bell-shaped cap, a bulb and a cross. Two white blocks stand at the ends of the gable.
- **From Tâmpa and the citadel hill (above):** a long red roof; a lower roof over the west part, with lean-to roofs on both sides; the polygonal end of the choir; the tower at the street end.
- **From 300 m:** a silver cap above the roofs of Str. Mureșenilor.

### 19.4 Omit

Windows, pilasters and the volutes of the front, the clock dials, the small cross on the choir end (scan: 21.9 m), the ground-floor annexes outside the outline (north and south), the front steps, the hip of the nave roof at its west end (a 1.3 m run; the model has a gable there).

## 20. Biserica Adormirea Maicii Domnului (Piața Sfatului)

### 20.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Plan | 9-vertex outline: nave `u −16.05 … 12.4`, `v −5.4 … 6.0` (the south edge widens to −6.5 at the east end); polygonal apse to `u` 16.4 | measured | OSM |
| Layout | Orthodox church, 1895–1896, architect G. Bruss, neo-Byzantine; built in the courtyard behind the houses of the square; floor area 27 × 12.5 m; three bells | published | `https://ro.wikipedia.org/wiki/Biserica_„Adormirea_Maicii_Domnului_(Cetate)”_din_Brașov`; `https://hu.wikipedia.org/wiki/Főtéri_ortodox_templom_(Brassó)` (CC BY-SA 4.0) |
| Height, published | none found | — | — |
| Nave | eave 6.8 m (cornice 6.8 … 7.2 m), ridge 13.9 m; roof width 12.0 m | measured (scan) | §18.1 |
| Transept | arms at `u` 4.05 … 8.95 (4.9 m), walls at `v ±8.05`; hipped roofs, ridge 12.1 m along `v`, crosses on the hips | measured (scan) | §18.1 |
| Transept vs OSM | the arms stand 2.1 … 2.6 m beyond the OSM outline on each side. OSM does not map them. | measured | §18.1, OSM |
| Apse roof | half-cone from the ridge end at `u` ≈ 10.5 to the apse eave | measured (scan) | §18.1 |
| Tower | square 4.25 m, centred (−12.70, 0.19), 1.2 m behind the west front; body to 17.1 m; flared cornice 6.4 m wide at 17.1 … 17.6 m; concave transition to an octagon 4.2 m across at 19.4 m; octagonal belfry to 22.4 m; cornice 4.75 m to 22.8 m; dome 3.9 m at 22.8 m, 3.3 m at 24.5 m, 2.3 m at 25.6 m, top 26.9 m; knob and ball to 28.6 m; cross 2.2 m wide at 32.0 m; top 33.6 m | measured (scan) | §18.1 |
| Central dome | none on the outside (the scan shows no dome over the crossing; the "central cupola" of ro Wikipedia is an inner vault) | measured (scan) | §18.1 |
| Colours | apricot walls, cream trim, silver-grey dome | measured (photo) | photo AD1 |

Photo AD1: `https://commons.wikimedia.org/wiki/File:RO_BV_Council_Square_church_1.jpg` (Whitepixels, CC0), the west front from the courtyard.

### 20.2 Decomposition (frame of §18.2; `u` NE to the altar, `v` NW)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| AD1 | Body | `prism` of the whole outline, `h 0 … 6.8` | apricot `#EFC793` |
| AD2 | Nave roof | `gable_roof` on `u −16.05 … 10.5`, `v −5.36 … 5.94`, ridge along `u`, eave 6.8, ridge 13.9 | tiles `#A85A3E` |
| AD3 | Apse roof | `cone`: base (10.5, −5.36), (12.47, −6.46), (15.27, −4.84), (16.33, −2.41), (16.44, 1.50), (15.26, 4.17), (12.37, 6.02), (10.5, 5.94) at 6.8; apex (10.5, 0.29) at 13.9 | tiles `#A85A3E` |
| AD4 | Transept roof | `hip_roof` on `u 4.05 … 8.95`, `v −5.3 … 5.9` (ridge along `v`), eave 6.8, ridge 12.1 | tiles `#A85A3E` |
| AD5 | Tower | `box u −14.82 … −10.57`, `v −1.96 … 2.35`, `h 0 … 17.1` | apricot `#EFC793` |
| AD6 | Tower cornice | the AD5 rectangle grown 1.07 m, `h 17.1 … 17.6` | cream `#F3EAD6` |
| AD7 | Transition | `frustum` (squinch): the AD6 rectangle at 17.6 → `octagon` r 2.27 centred (−12.70, 0.19) at 19.4 | metal `#A3A9AE` |
| AD8 | Belfry | `prism` `octagon` r 2.27, `h 19.4 … 22.4`; cornice `prism` `octagon` r 2.57, `h 22.4 … 22.8` | apricot `#EFC793`; cornice cream `#F3EAD6` |
| AD9 | Dome | `frustum` `octagon` r 2.11 at 22.8 → r 1.79 at 24.5; `frustum` r 1.79 at 24.5 → r 1.24 at 25.6; `cone` r 1.24 at 25.6 → apex 26.9 | metal `#A3A9AE` |
| AD10 | Finial | as `_finial`: ball `octagon` r 0.45, `h 27.6 … 28.6`; cross post `box` 0.15 m, `h 26.9 … 33.6`; bar 2.2 m along `v` at 32.0 | gold `#C9A645` |

Highest point: 33.6 m. Eave: 6.8 m. About 300 triangles.
Checks (`verify17.py`, measured): every part footprint lies inside the outline. The AD2 rectangle leaves a sliver of flat roof, 0 … 1.1 m wide, along the south edge, because the outline widens to the east. The AD4 hip roof rises above the AD2 slopes (its end faces are steeper: 65° against 49°), so the transept reads from the long sides.
Assumed: the roof colour (no photo of the roof in this session), the octagonal plan of the belfry and the dome (the photo shows an octagonal belfry), the transept inside the outline.

### 20.3 What a visitor must recognise

- **From the courtyard (the passage from Piața Sfatului):** an apricot front with a square tower; on it an octagonal belfry and a silver dome with a cross.
- **From Tâmpa:** a short church with a cross roof at its east third, the tower at the SW end and a polygonal apse at the NE end.
- **From the square:** only the dome and the cross above the parish house (way/314375353).

### 20.4 Omit

The transept arms beyond the outline, the crosses on the transept, windows, the arcaded frieze, the porch canopy, the inner vault, the octagonal tower of the parish house (a separate building; see §21).

## 21. Budget and open points of Part 3

| Landmark | Triangles (estimate) | Raw bytes (estimate) |
|---|---|---|
| Biserica Sf. Petru și Pavel | 400 | 41 kB |
| Biserica Adormirea | 300 | 31 kB |
| Brașov landmarks with these two | 4,536 measured (brief 12) + 700 = about 5,240 | about 0.53 MB |

The ten Brașov landmarks stay under the 6,000 limit of §7.5. Budget per landmark: 600 (Petru și Pavel) and 450 (Adormirea).

Open points:

- **OSM omits the transept of Adormirea** (2.1 … 2.6 m on each side, measured from the scan). An OSM edit would let a later spec draw the arms. This spec keeps them inside the outline.
- **The parish house tower** (way/314375353, on the square, octagonal tower rebuilt in 1973, published on ro Wikipedia) is a generated block now. It is the tower that visitors on the square see. It is a candidate for a small model; the owner decides.
- **The scans can check Part 2.** The Commons files of §18.1 need no login. One afternoon per landmark can check the photo heights of §9–§14 against the scans, with the method of §18.1.


## 22. As built in brief 16 (accepted 2026-12-11)

- `landmarks.md`: section "BRAȘOV sign": letters from boxes and slabs on posts, `brasov_sign` key in the overrides YAML (node, text, facing, letter_h 5.0 assumed, letter_w, gap, stroke, depth, lift, post, colours). Ring roof option `ridge_t`. EC5 option `base` (square side, 4.0 m).
- `terrain.md` and a new "walls" section: wall = ribbon along the OSM line, station every 6 m, top at ground + height, bottom 0.6 m under the lower side, end caps only at true ends, stretches inside building footprints are cut.


## 23. Corrections from the INP scans (brief 20, accepted 2026-12-15)

Source: `docs/briefs/reports/19-height-checks.md` and `towns/brasov/overrides/landmarks.yaml` (each changed line carries a "brief 20" comment). These values replace the ones in the sections named. A scan value has the uncertainty of its scale fit; values are rounded to 0.5 m.

| Landmark | Part | Before | Now | Evidence |
|---|---|---|---|---|
| Casa Sfatului (§2) | top | 58.0 | 49.0 | scan 48.65 ± 1.6 m; Wikidata 49 m |
| Casa Sfatului | tower shaft top (T1) | 39.0 | 36.5 | scan roof eave 36.2 m; 38.85 m is the lantern ledge |
| Casa Sfatului | roof, lantern, onion, spire | 39.5 … 58.0 | 37.0 … 49.0 | rescaled to the scan proportions |
| Biserica Neagră (§3) | eave | 21.0 | 22.5 | scan 23.5 minus an eave bias of 1 m |
| Biserica Neagră | nave ridge / choir ridge | 42.0 / 38.0 | 40.0 / 35.8 | scan 40.04 / 35.75 |
| Turnul Negru | shaft top / apex | 12.6 / 13.9 | 14.0 / 16.0 | scan 14.3 / 16.6 ± 0.7 |
| Poarta Ecaterinei | top | 25.0 | 26.5 | scan 27.5 ± 1.2 |
| Biserica Sfântul Nicolae | top / nave ridge / clock tower apex | 46.5 / 15.5 / 29.4 | 47.5 / 17.8 / 32.2 | scan 47.9 / 18.35 / west tower 35.3 |
| Bastionul Țesătorilor (§12) | tall tower | S corner (−16.22, −10.78) | W/SW arc, corner (−23.29, −0.46) | scan apex (−20.9, −2.7) ± 1.5 m |
| Bastionul Țesătorilor | E tower | corner v −17.43 | corner v −12.20 | scan apex (16.6, −9.7) ± 1.5 m |

Unchanged for lack of a good fit: Turnul Alb, Poarta Șchei, Sfinții Petru și Pavel, Adormirea. The bastion tower layout of §12.1 is no longer "unverified".


## 24. As built in brief 22 (accepted 2026-12-15)

Source: `docs/briefs/reports/22-polish-brasov-sighisoara.md`. The values live in `towns/brasov/overrides/landmarks.yaml`, `towns/sighisoara/overrides/landmarks.yaml` and `towns/brasov/town.yaml` (`walls`). The Sighișoara items below also amend `docs/specs/landmarks-sighisoara.md`.

- `docs/specs/landmarks.md`: add `casa_parohiala` (parts body, roof, cornice, tower, tower.belfry, dome stack, dome.cone, cross.post, cross.bar; parameters as in `towns/brasov/overrides/landmarks.yaml`). Change the Șchei heights (SC1 10.0, SC2 10.0-11.5) and the sign proportions.
- `docs/specs/landmarks-sighisoara.md`: `scara_acoperita` is three closed parts (`SA1` board walls with `foot`, `wall_h`, `half_width`, `thickness`; `SA2` gable with `eave`, `ridge`, `soffit`, `half_width`; `SA3` posts with `size`, `top`), `step` parameter, 288 triangles. `wall_tower` may combine `corbel` and `roof: pyramid` (Cositorarilor). Update the eight tower values.
- Walls spec / `town.yaml` schema: `walls.ways` per-way `height_m` and `thickness_m`; thin-ring centreline rule (mean width 2A/P at most 4 m).
- Scene contract: no change.

## 25. Painted openings (brief 52, accepted 2026-12-17)

- A landmark entry may have `openings` and `clocks` in the YAML. An opening is a flat polygon 0.05 m in front of the wall (primitive `wallpoly`: 2 triangles; a pointed or round head 3 to 5), in the colour `openings_color`.
- Fields: `face` (`[axis, coord, sign]`, or `[seg, u0, v0, u1, v1, cu, cv]` for an oblique wall), `along` with `n` (one opening in each bay) or `at`, `skip`, `w`, `h` (foot, top), `head`.
- A clock is a dial disc with 8 sides; an optional `rim` key adds a ring. A model with `clocks` does not draw its square dial panel.
- The windows shader runs on the `walls` layer only, so it draws nothing on a landmark.
- `arc` (optional, brief 54): the number of points on a round or lancet head. Defaults: 3 (round), 2 (lancet). A portal that must read as round at street zoom uses 7.
- Done in brief 54: Biserica din Deal (lancets per bay on both nave walls, choir, apse, tower; a round north portal), Biserica Mănăstirii (two rows of pointed gallery windows on the nave and the choir), round heads on the two Turnul cu Ceas portals. The gate buildings under the clock tower get no windows: the photos show a blind wall. The triangle budget of Biserica Mănăstirii in the tests is 400 (was 300).
- Done in brief 59 (Brașov): `arc: 7` on the Casa Sfatului portals, `arc: 5` on its lower windows and tower slit. Openings on Sf. Nicolae (west front), Poarta Ecaterinei, Poarta Șchei (plaques), Petru și Pavel (one dial and one window), Adormirea (west facade, not seen in a picture), Turnul Alb (town face), Turnul Negru (arrow slits; one coordinate for each row, because the shaft leans 0.0285 m per metre). Biserica Neagră dials: blue disc, ivory rim, red-brown square frame as an `openings` quad with `offset: 0.03`. Not done: Bastionul Țesătorilor, the parish house, nave and apse of Sf. Nicolae, hill side of Turnul Alb. Labels (measured, published, assumed) are in the YAML comments.
- Done: Casa Sfatului, Biserica Neagră (Brașov), Turnul cu Ceas (Sighișoara). The values and their labels (measured from which Commons photo, or assumed) are in the YAML comments; photo values are about ±10%, heights on the clock tower about ±1.5 m.
- Known limits: round portal heads have few arc points and read as pointed gables; the openings are darker than the shader windows of generated houses.
- Size limit: the raw limit of the 500 m Brașov test scene in `test_release.py` is 8 MiB since 2026-12-18 (owner: "be generous with that, go beyond the limit"; it was 3 MiB and the scene was 596 bytes under it). The download limits are the gzip budgets and the 3 MB first view.
