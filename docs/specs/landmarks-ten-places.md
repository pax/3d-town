# Spec — Landmarks of the new places (brief 118)

Brief 118, 2026-12-23. The common rules of `landmarks.md` sections 1 and 7 apply (frames, guards, suppression, budgets).
Labels: **published** (a source states it), **measured** (on OSM, on a photo or on the pinned orthophoto), **OSM** (an OSM tag, not checked), **assumed** (the author's choice).

## 1. Evidence and method

- OSM: extracts of the pinned `romania-latest.osm.pbf`, projected with pyproj EPSG:4326 to EPSG:3844, origin = the centre of `town.yaml`.
- Orthophoto: the pinned MApN window of each town (`aerial` stage).
- Photos: Wikimedia Commons, thumbnails of 1280 px, for measuring only. No photo is in git. Section 9 lists them.
- Photo heights: pixel rows with a scale from a width that OSM gives, or from a published height. Error about ±10 % for a main height, more for small parts.

## 2. The model `composed`

One generator, `landmarks.composed`, builds a landmark from the YAML list `pieces`. A new landmark needs no new Python.
Each piece has `type`, `color` and `id`. `at: [[du, dv], ...]` repeats it. A height `h` of 0 starts at the foot.

| `type` | Parameters | Result |
|---|---|---|
| `box` | `u`, `v`, `h` [h0, h1] | closed block |
| `prism` | `ring`, `h` | vertical extrusion |
| `gable` | `u`, `v`, `h` [eave, ridge], `axis` | gable roof |
| `hip` | `u`, `v`, `h` [eave, ridge] | hip roof |
| `mansard` | `u`, `v`, `inset`, `h` | four slopes to a smaller flat top |
| `frustum` | `ring`, `top`, `h` | sloped faces from a ring to a second ring with the same vertex count (brief 124) |
| `spire` | `u`, `v` or `ring`, `h`, `apex` | one apex above a base |
| `turned` | `c`, `n`, `rings` [(r, h)] | stack of `n`-gon frustums (turret, onion dome) |
| `slab_u`, `slab_v` | `poly`, `v` or `u` | upright polygon with thickness (a gable front) |
| `archway` | `u`, `v`, `h`, `open`, `spring`, `axis` | block with a real round-headed passage |
| `marks` | `quad`, `nu`, `nv`, `size` | flat diamonds on a roof slope (tile pattern, dormers) |

Windows and clocks use the keys `openings` and `clocks` (brief 52). These and `marks` are flat polygons. All other pieces are closed solids.
Budget: at most 5,000 triangles for each landmark (`landmarks.md` 1.3) and 8,000 for the landmarks of this brief in one town.

## 3. Iași, Palatul Culturii (`palat_culturii`, relation/399268)

Frame: area 7,678.8 m², `a` +23.32°, centroid (384.69, −709.19). `v` points to the town front (bearing 337°), where the tower stands.

| Number | Value | Label |
|---|---|---|
| Body of the outline | u −68.2 … 68.4, v −35.0 … 30.7 (137 × 66 m) | measured, OSM |
| Two courtyards | about 27 × 34 m | measured, OSM inner rings |
| Tower footprint | 12 × 12 m at u −7.4 … 4.7, v 29 … 41 | measured, OSM `way/1126933586` |
| Tower height, with finial | 55 m | OSM `height` of the part, not checked |
| Cornice of the wings | 17 m | measured, photos (16.6 m and 19 m in two views) |
| Ridge of the wing roofs | 23.5 … 25 m | measured, photo, ±15 % |
| Corner and central pavilions | roof top 31 and 34 m, finials 35 … 37.5 m | measured, photo, ±15 % |
| Tower: cornice, roof top, clock centre | 35, 50, 28 m | measured, photo, with the scale from 55 m |
| Clock radius | 1.75 m | measured, photo; agrees with the 3.25 m that Romanian Wikipedia gives for a dial |
| Window rows, bay count, dormers | — | assumed from the photos, not counted |
| Colours | stone, dark slate | assumed from the photos |
| Floor | terrain at the centroid (8.6 m above the lowest outline point) | measured, GEDTM30 |

Suppressed: the relation and the tower part `way/1126933586`.

## 4. Târgu Mureș, Palatul Culturii (`palat_culturii_tm`, relation/5437041)

Frame: area 2,571.6 m², `a` −33.00°, centroid (−216.90, −157.25). `u` runs along the mosaic front (bearing 123°), `v` points to bearing 33°.
The release before this brief had 66 generated pieces from the OSM `building:part` ways. The model replaces all of them: they had no tile pattern, no facade bands and no windows.

| Number | Value | Label |
|---|---|---|
| Front side | v about −21 (u −24.4 … 34.8, 59 m) | measured, OSM |
| Wing eave and ridge | 21 and 28 m | OSM parts (`min_height` 21, `height` 28), not checked |
| Pavilion eave and roof top | 23.2 and 29.2 m | OSM parts (23.5 and 29), rounded |
| Finial | 31 m | assumed |
| Bands: dark stone, red, white, sandy | 0 … 6.5 … 11.8 … 17.8 … 21 m | measured, photo, ±15 % |
| Three corner pavilions | two at the front ends, one at the far end of the east side | measured, OSM and photos |
| Mosaic panel and parapet | u −1.5 … 11.5, 17.8 … 24.6 m | assumed from the photos |
| Tile pattern | red-brown with blue diamonds | measured in kind from the photos; size and count assumed |
| Windows | — | assumed from the photos, not counted |
| Rear hall and north-west annex | 17 … 19 m walls | assumed; the photos do not show the rear |
| Floor | terrain at the centroid (3.6 m above the lowest outline point) | measured, GEDTM30 |

Not modelled: the two small inner courtyards, the lettering, the mosaic pictures, the rounded bay windows.

## 5. Sibiu, Catedrala Evanghelică (`catedrala_evanghelica`, way/585720583)

Frame: area 1,983.6 m², `a` +6.26°, centroid (−131.86, 121.33). `u` points to the choir (bearing 84°), `v` to the north.
OSM maps this church with 21 `building:part` ways. The model takes its plan and most heights from them, and adds what they cannot say.

| Number | Value | Label |
|---|---|---|
| Plan of the parts (nave, aisles, chapels, transept, apse, narthex, porches) | u −37 … 38, v −19 … 18 | measured, OSM parts |
| Tower footprint | 11 × 11 m | measured, OSM part |
| Tower height | 73.34 m | published (Romanian Wikipedia: Dancu 1968) |
| Tower walls, spire from | 48 m | OSM part, not checked |
| Ridge of nave 29 m, of the transept 27 m, of the chapels 21 … 23.5 m | | OSM parts, not checked |
| Corner turrets: walls to 53 m, cone to 60 m | | measured, photo, ±15 % (OSM says 58.5) |
| Clock: centre 36 m, radius 2.1 m | | measured, photo, ±15 % |
| White walls, stone trim, tall pointed windows, gable fronts, dark red tiles, patterned spire | | from the photos; size and count assumed |
| Floor | terrain at the centroid (2.6 m) | measured, GEDTM30 |

Not modelled: the tracery, the portal carvings, the statue in front, the true tile pattern (the model has diamonds).

## 6. Sibiu, Turnul Sfatului (`turnul_sfatului`, way/40253784)

Frame: area 129.3 m², `a` −30.17°, centroid (28.62, 102.23). `u` runs along the gate house (bearing 120°), `v` points to bearing 30°.
The tower is the eastern part of the outline. The passage runs along `v`, between Piața Mare and Piața Mică.

| Number | Value | Label |
|---|---|---|
| Tower footprint | 9.9 × 8.4 m at u −2.2 … 7.7 | measured, OSM part |
| Gate house | u −7.7 … −2.2, walls 9.5 m, roof to 14 m | OSM part (14 m), walls assumed |
| Cornice of the white shaft | 35.6 m | OSM part, not checked |
| Total height | 45 m | OSM `height`, not checked |
| Onion dome: skirt, bulb to 41.9 m, neck, ball, spike | | measured in proportion from a photo, ±20 % |
| Clock: centre 29.4 m, radius 1.5 m, four faces | | measured, photo, ±15 % |
| Passage: 4.8 m wide, crown 5.8 m | | assumed from a photo |
| String courses, slit windows, belfry windows | | assumed from the photos |
| Stair turret with a patterned cone, to 21.7 m | | OSM part |

## 7. Iași, Turnul Goliei (`turnul_goliei`, way/48994676)

Frame: area 152.3 m², `a` −88.69°, centroid (547.18, 70.90). `u` points south to the street (Strada Cuza Vodă), `v` to the east.
The OSM tunnel way through the tower runs along `u`.

| Number | Value | Label |
|---|---|---|
| Footprint | 13.8 × 11.0 m | measured, OSM |
| Height to the top of the parapet | 30 m | published (Romanian Wikipedia) |
| Main cornice 25 m, arcade storey 26 … 28 m with 5 and 6 arches | | measured in proportion from photos, ±10 %; arch count of the long sides assumed |
| Passage: 4 m wide, crown 5 m | | measured, photo, ±15 % |
| Round brick stair turret on the west side, radius 1.7 m, to 22 m | | side measured from a photo; size ±20 % |
| Upper windows, small square windows, gate frame, two buttresses with small roofs | | assumed from the photos |

The thin rod on the roof is left out.

## 8. Onești, Catedrala Ortodoxă (way/1145644476): not modelled

The evidence is not sufficient, so the release keeps the 48 m block.

- Wikimedia Commons has no photo of the cathedral that this brief found. Searched: the search "Catedrala Onesti" and the categories "Onești" and "Buildings in Onești".
- The Romanian Wikipedia article "Onești" does not describe the church and shows no picture of it.
- The orthophoto shows a dark roof with deep shadows. It does not show the number or the height of the towers.
- OSM gives only the outline and `height=48`. No source for that number is known.

A photo from two sides of the church would be enough to model it.

## 9. Photos used (Wikimedia Commons, not committed)

| File | Author | Licence |
|---|---|---|
| Aerial view of the Palace of Culture in Iași, Romania DJI 0260.jpg | Alexhertug | CC BY-SA 4.0 |
| Palatul Culturii Aerial.jpg | Danmariciuc (ro.wikipedia) | public domain |
| The Palace of Culture in Iași, Romania (front view).jpg | Rosenborg BK Fan | CC0 |
| The Palace of Culture in Iași, Romania (back view).jpg | Rosenborg BK Fan | CC0 |
| Palatul Culturii din Târgu Mureș 01.jpg, 20.jpg | Radueduard | CC BY-SA 3.0 ro |
| Culture Palace of Targu Mures.jpeg | lacihobo | CC BY-SA 4.0 |
| Palatul Culturii (Targu Mures).jpg | Rsocol | CC BY-SA 3.0 |
| Tg.Mures Ansamblu urban (3).jpg | Andrei kokelburg | CC BY-SA 3.0 ro |
| Biserica Evanghelica Sibiu, vazuta din turnul Sfatului..JPG | Andreescu N. Stefan | CC BY-SA 3.0 ro |
| Nagyszeben, evangélikus székesegyház 2023 01.jpg | Attila Terbócs | CC BY-SA 4.0 |
| Hermannstadt (Sibiu)-Evangelical parish church-06ESD.jpg | Rikki Mitterer | CC BY-SA 4.0 |
| RO SB Council tower.jpg | Andrei Stroe | CC BY-SA 4.0 |
| TurnulSfatuluiDinSibiuVazutDinTurnulCatedraleiEvanghelice CB1.jpg | Catalin Bogdan | CC BY-SA 3.0 |
| Turnul Sfatului din Piata Mica, Sibiu.JPG | Fanstep | CC BY-SA 3.0 ro |
| Turn clopotniță Golia (2).jpg | Manole Alexandru | CC BY-SA 4.0 |
| Golia Tower Iaşi 1.JPG | Argenna | CC BY-SA 3.0 |
| RO IS Iasi Golia tower 1.jpeg | Andrei Stroe | CC BY 3.0 |
