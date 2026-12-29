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

## 8. Onești, Catedrala Ortodoxă (way/1145644476): not modelled in brief 118, see section 11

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

## 10. Brief 123: Onești, Băile Herculane, Craiova, Rădăuți

Brief 123, 2026-12-24. Eight models with `composed`; no new Python. This replaces section 8: the owner gave four photos of the Onești cathedral.

- Outlines, frames, tags: OSM crops of the pinned extract. Orthophoto: the pinned MApN windows. It shows positions in the plan, not heights.
- Photo heights are pixel ratios against a length of the outline. No camera model. Error about ±10 % for Onești, ±20 % for the other buildings.
- `height_m` is the highest point of the model above the floor (finial or cross).
- Floor of each model: terrain at the outline centroid (GEDTM30), with four exceptions. GEDTM30 has bumps and slopes there, and a centroid floor puts a blank wall of up to 9 m under the model.
  Measured, height above the lowest outline point (perimeter median, centroid) and the chosen `floor_m`: Onești 2.4 and 3.2 → 1.5 (the entrance side is at 0); Băile Imperiale 4.5 and 4.8 → 2.0 (river front 0 … 2.7, hill side 7.8); theatre 2.6 and 9.1 → 2.6; Pogorârea 2.3 and 3.9 → 2.3.
- Window and arch counts are assumed from the photos, not counted. Each colour is taken from the photos by eye.
- Every model: frame and outline measured on OSM. `suppress` holds its own outline, so that nothing stands twice.

## 11. Onești, Catedrala Ortodoxă (`catedrala_ortodoxa`, way/1145644476)

Frame: area 1,361.5 m², `u` bearing 124° (altar), `v` bearing 34°. Evidence: four photos of the owner (`tmp/images/onesti/catedrala/`, not in git), three sides. One photo shows copper roofs; the newer ones show dark roofs. The model has the dark roofs.

| Number | Value | Label |
|---|---|---|
| Height with the cross | 48 m | OSM `height`, not checked; agrees with a photo ratio against the 30 m between the outer faces of two towers |
| Main drum, dome | walls to 40 m, dome to 45 m, radius 5.2 m | measured, photos, ±10 % |
| Four corner towers | 8.6 m square to 23 m, dome to 34 m, cross to 36.6 m | plan from the OSM protrusions; heights from photos, ±10 % |
| Western nave | walls 13.6 m, ribbed barrel roof to 20 m | measured, photos |
| Great arches of the side arms, half-dome apses | arch to 23 m, apse dome to 18 m | measured, photos |
| Entrance gable, mosaic window, portico with three arches, red stair | gable to 22 m | measured in proportion, photos; the mosaic is coloured panels |
| East end | not on a photo | assumed from the outline: a round apse with a half dome |

## 12. Băile Herculane, Băile Imperiale Austriece (`bai_imperiale`, way/271718930)

Frame: area 2,321.7 m², a 174 × 13.4 m rectangle, `u` bearing 13°, `v` bearing 283°. The river front is at `-v`.

| Number | Value | Label |
|---|---|---|
| Symmetric plan: end, link, pavilion, link, centre, link, pavilion, link, end | centres at 0, ±43, ±78 m | measured, photo across the river and orthophoto, ±5 m |
| Links | brick wing 5 m at the front, clerestory 8.4 m with round windows, roof to 11 m | measured, photos, ±20 % |
| Central pavilion | walls 12.5 m, curved dome to 19.6 m, finial 22.5 m; portico with three arches, 8 m | measured, photo from the bridge, ±20 % |
| Middle and end pavilions | walls 12 and 10.5 m, mansard roofs to 17.6 and 17 m | measured, photo, ±20 % |
| Rear side | same windows as the front | assumed; one photo shows it in part |

Pavilionul 4 (relation/3626417) is not modelled. Wikimedia Commons has one photo of its front that this brief found, and no second side.

## 13. Craiova, Palatul Constantin Mihail (`palatul_mihail`, way/292832237)

Frame: area 1,003.3 m², `u` bearing 174°, `v` bearing 84°. The front is at `-v` (west, Calea Unirii): OSM maps the main entrance there.

| Number | Value | Label |
|---|---|---|
| Cornice, mansard top | 14 m, 19 m | measured, photos, ±20 % |
| Four corner pavilions | 8 m square, roof to 22 m, finial 24 m | front two measured on photos; rear two assumed by symmetry |
| Front pavilion | tall mansard to 26 m, finials 28 m | measured, photo, ±20 % |
| Carriage porch with balcony | to 7 m | plan from `way/1408831351`, which the model suppresses |
| Rear (east) side | not on a photo | assumed |

## 14. Craiova, Biserica Madona Dudu (`madona_dudu`, way/843620632)

Frame: area 628.1 m², `u` bearing 81° (altar), `v` bearing 351°. The photos show the west front and one side.

| Number | Value | Label |
|---|---|---|
| Walls, barrel roof | 14 m, 19.4 m | measured, photos, ±20 % |
| Front gable with mosaic, red portal, stair | gable to 24 m, cross 26 m | measured, photos, ±20 % |
| Main drum and dome | radius 5.2 m, dome to 31 m, cross 33 m | measured, photo, ±20 % |
| Two front turrets | dome to 23 m | measured, photos |
| Two small eastern drums, apse | dome to 22 m; apse to 16 m | positions assumed; the photos show them in part |

## 15. Craiova, Teatrul Național Marin Sorescu (`teatrul_sorescu`, way/151414404)

Frame: area 5,866.7 m², `u` bearing 94° (east). Two photos show the south and west sides; the orthophoto shows the roof.

| Number | Value | Label |
|---|---|---|
| Flat cantilevered roof slab | the OSM outline, 9.6 … 11.6 m | measured, photos, ±20 % |
| Fly tower and stage house | 25 × 25 m to 29 m; 17 × 26 m to 18.5 m, with ribs | plan from the orthophoto ±3 m; heights from photos ±20 % |
| Glass foyer west and south-west, fins on the south | | from the photos; counts assumed |
| North and east sides | plain wall | assumed; not on a photo |

## 16. Rădăuți, Mânăstirea Bogdana (`manastirea_bogdana`, way/328014654)

Frame: area 587.3 m², `u` bearing 67° (altar).

| Number | Value | Label |
|---|---|---|
| Walls, ridge, crosses | 8.6 m, 18 m, 20.6 m | measured, photos, ±15 % |
| One steep roof with conical ends, 1.1 m overhang | | photos; plan from OSM |
| Buttresses, small round windows, plinth | 12 buttresses | from the photos; count and places assumed |

The roof has no flare at the eaves.

## 17. Rădăuți, Biserica Pogorârea Sfântului Duh (`pogorarea`, way/328023037)

Frame: area 927.6 m², `u` bearing 59° (altar). A drone photo and three street photos.

| Number | Value | Label |
|---|---|---|
| Two front towers with open belfries | 7 m wide, walls 13 m, dome to 22 m, cross 24.4 m | plan from OSM; heights from photos, ±20 % |
| Central gable, portal, two small turrets on it | gable to 19 m | measured in proportion, photos |
| Main drum, green main dome | dome to 33 m, cross 36.6 m | measured, drone photo, ±20 % |
| Four turrets around the drum, apse | dome to 24 m | positions from the drone photo |

## 18. Rădăuți, Templul evreiesc (`templul_evreiesc`, way/328034869)

Frame: area 592.9 m², a 30 × 20 m rectangle, `u` bearing 83° (east). The front is at `-u`.

| Number | Value | Label |
|---|---|---|
| Two front towers, silver domes | walls 18 m, dome to 23 m, finial 24.6 m | measured, photo with the 19.7 m front width, ±15 % |
| Front gable, three-arch portal, arcade of windows | gable to 17.6 m | measured in proportion, photo |
| Body walls, ridge | 13.4 m, 17 m | measured, photos, ±15 % |
| East side | three windows | assumed; not on a photo |

## 19. Photos of brief 123 (Wikimedia Commons, not committed)

| File | Author | Licence |
|---|---|---|
| Herkulesfürdő, Szapáry fürdő 2022 01.jpg | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| Ansambul Băilor Neptun, vedere de pe Podul de fier forjat.jpg | Aiciastat | CC BY-SA 4.0 |
| Băile Neptun (1).JPG | Strainu | CC BY-SA 3.0 ro |
| Herkulesfürdő, Szapáry fürdő 2022 10.jpg | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| Băile Neptun - vedere.jpg | Aiciastat | CC BY-SA 4.0 |
| RO CS Pavilionul 4 din Baile Herculane (2).JPG | Țetcu Mircea Rareș | CC BY-SA 4.0 |
| Palatul Constantin Mihail, (azi Muzeul de Artă) vedere centrală.JPG | Transcedentalia | CC BY-SA 3.0 ro |
| Palatul Constantin Mihail, (azi Muzeul de Artă) vedere lateral dreapta.JPG | Transcedentalia | CC BY-SA 3.0 ro |
| Palatul Constantin Mihail, (azi Muzeul de Artă) vedere lateral stânga.JPG | Transcedentalia | CC BY-SA 3.0 ro |
| Craiova - Art Museum (28159360564).jpg | Ștefan Jurcă from Munich, Germany | CC BY 2.0 |
| Craiova - Biserica Madona Dudu.jpg | User:Mvelam | CC BY-SA 3.0 |
| Biserica Madona Dudu.jpg | Dan Tiganila | CC BY-SA 3.0 ro |
| Biserica Madona Dudu DJ-II-m-A-21015 (1).jpg | Leontin l | CC BY-SA 3.0 ro |
| Craiova - Teatrul National.jpg | Mvelam | CC BY-SA 3.0 |
| Craiova 2017 (4).jpg | Leontin l | CC BY-SA 4.0 |
| Craiova, Centru - panoramio.jpg | kossxtreeme | CC BY-SA 3.0 |
| Mănăstirea Bogdana.jpg | Cezar Suceveanu | CC BY 3.0 |
| RO SV Mănăstirea Bogdana.JPG | Nicu Farcaș | CC BY-SA 4.0 |
| Manastirea Bogdana31.jpg | Cezar Suceveanu | CC BY 3.0 |
| Mănăstirea Bogdana din Rădăuți, fotografie de Ionel Curcan (15).jpg | Curcan ionel | CC BY-SA 4.0 |
| Biserica Pogorârea Sfântului Duh din Rădăuți (1).jpg | Curcan ionel | CC BY-SA 4.0 |
| Catedrala din Radauti3.jpg | Cezar Suceveanu | CC BY 3.0 |
| Biserica "Pogorârea Sfântului Duh" din Rădăuți.jpg | Curcan ionel | CC BY-SA 4.0 |
| Catedrala din Rădăuţi1.jpg | Cezar Suceveanu | CC BY 3.0 |
| The Jewish Temple from Rădăuți (1).jpg | Ciobotaruionuțandrei2002 | CC BY-SA 4.0 |
| Templul evreiesc din Radauti4.jpg | Cezar Suceveanu | CC BY 3.0 |
| Rădăuți Great Synagogue.jpg | O.Denysenko | CC BY-SA 4.0 |
| Templul evreiesc din Rădăuţi2.jpg | Cezar Suceveanu | CC BY 3.0 |

## 20. Brief 124: Galați, Brăila, Sfântu Gheorghe, Miercurea Ciuc (2026-12-24)

Method: as section 1. The section also uses the labels of section 1. All seven models are `composed` parameter sets with `floor_m: centroid`.
The pipeline got one new piece type, `frustum` (section 2), for the roof of the theatre.
No number here was measured on site. Heights from photos have about ±15 % error for a main height and ±25 % for a small part or for a photo from below.

### 20.1 Palatul Navigației, Galați (`way/42505464`)

Frame: area 1,371.5 m², `a` +41.50°, centroid (624.36, −433.87). `u` to bearing 48°, `−v` to the Danube.

| Number | Value | Label |
|---|---|---|
| Plan: body 66 × 19 m, two end pavilions that go 5 m further to the town side | | measured, OSM |
| Wing eave 17 m, ridge 23.5 m | | measured, one photo from the river |
| West pavilion roof top 27.5 m, east 23.5 m | | measured, photo |
| Tower at the east end: walls 24 m, roof to 32 m, finial 39 m | | measured, photo; the position is measured on the orthophoto and two aerial photos |
| Light stone walls, light grey metal roof | | from the photos and the orthophoto |
| Window rows and bays, dormers, chimneys, entrance canopy, town-side facade | | assumed |

### 20.2 Biserica Precista, Galați (`way/685047508`)

Frame: area 239.1 m², `a` +0.75°, centroid (−27.16, −697.00). `u` points east to the apse.

| Number | Value | Label |
|---|---|---|
| Plan with the two side apses, 26 × 13 m | | measured, OSM |
| Walls 10.2 m, nave ridge 15 m | | measured in proportion from photos, ±20 % |
| Central octagonal tower: roof from 22.4 to 28.2 m, cross 30 m | | measured in proportion from photos, ±20 % |
| West tower: walls 14.5 m, roof to 21 m; wooden gallery at 9 to 11 m on the west face | | measured in proportion from photos |
| Stone and brick walls, dark shingle roofs, two rows of blind arches | | from the photos; count assumed |

### 20.3 Biserica Greacă, Brăila (`way/586672572`)

Frame: area 1,136.8 m², `a` +7.00°, centroid (116.99, −140.68). `u` to bearing 83°; the front is at `−u`.

| Number | Value | Label |
|---|---|---|
| Plan: body, wider front bay, one arm on each long side | | measured, OSM |
| Cornice 13 to 14 m | | measured, photo of the front |
| Clock tower 30.6 m | | measured in proportion from the front photo, ±20 % |
| Dome: radius 5.4 m, top of the cross 29 m | | measured in proportion from a photo and the orthophoto, ±20 % |
| Stepped gables on the arms, pinnacles, small cupolas, portico, rows of round-headed windows | | from the photos; size and count assumed |
| Cream walls, light grey metal roofs | | from the photos and the orthophoto |

### 20.4 Teatrul Maria Filotti, Brăila (`way/586666594`)

Frame: area 3,647.2 m², `a` +64.45°, centroid (−84.39, 47.62). The main front is the line from (−26, −32.5) to (18.9, −8.3); it faces east.

| Number | Value | Label |
|---|---|---|
| Plan: the OSM outline as one prism, plus the north-east annex | | measured, OSM |
| Cornice 15 m, attic gable to 21.4 m | | measured, front photo, ±15 % |
| Domed roof on the south corner of the front | | from a photo; size assumed |
| Main roof 15 to 17.4 m, annex 12.6 m with a light roof | | assumed; the orthophoto shows the two roof colours |
| Window rows, pediments, canopy | | from the photos; count assumed |
| Rear and annex facades | | assumed: no photo shows them |

### 20.5 Vártemplom, Sfântu Gheorghe (`way/143059483` and `way/144133252`)

Frame: area 362.0 m², `a` +4.31°, centroid (−55.60, 635.91). `u` points east.
The model takes the church and the bell tower (`way/144133252`, 28 m to the south). The tower is the part that people recognise.

| Number | Value | Label |
|---|---|---|
| Church and tower plans | | measured, OSM |
| Church walls 8 m, red roof to 15.2 m | | measured in proportion from photos, ±20 % |
| Tower shaft 22 m, spire 36 m | | measured in proportion from photos, ±20 % |
| Buttresses, silver onion dome with lantern, clock faces | | from the photos; size and count assumed |

The ring wall comes from `walls` in `town.yaml`, not from this model.

### 20.6 Muzeul Național Secuiesc, Sfântu Gheorghe (`way/143232918`)

Frame: area 1,507.1 m², `a` −35.94°, centroid (−105.30, −623.50). `u` to bearing 126°, the court side.

| Number | Value | Label |
|---|---|---|
| Outer rectangle | | measured, OSM |
| Wings around the court, open to `+u` | | measured, orthophoto and one photo |
| Eaves 7.8 to 9 m, ridges 14 to 15.5 m | | measured in proportion from photos, ±20 % |
| Tower with a wooden gallery and a green pyramid, to 29 m; porch with a green pyramid, to 11.5 m | | measured in proportion from one photo, ±25 % |
| White walls, stone plinth, red-brown steep roofs, gable fronts | | from the photos |
| Cross wing, windows, chimneys, the rear side | | assumed |

### 20.7 Castelul Mikó, Miercurea Ciuc (`relation/4438693`)

Frame: area 2,827.4 m², `a` −67.90°, centroid (−63.56, −378.89). `u` to bearing 158°.

| Number | Value | Label |
|---|---|---|
| Four corner towers, four wings, the courtyard | | measured, OSM and orthophoto |
| Wing eave 9.6 m, ridge 15 m | | ridge from the OSM `height=15` tag; eave measured from a photo |
| Tower walls 13.2 m, roof apex 22 m | | measured in proportion from photos, ±15 % |
| Cream walls, bright red tiles | | photo after the restoration and orthophoto |
| Windows, gate, chimneys, courtyard gallery | | from the photos; count assumed |

### 20.8 Not modelled

| Building | Reason |
|---|---|
| Brăila, Biserica Sfinții Arhangheli (`way/494572983`) | The free photos show only the entrance front. |
| Miercurea Ciuc, Biserica Mileniului (`way/224539481`) | The free photos show only the inside. |
| Miercurea Ciuc, Sfântul Augustin (`way/217349329`) | No free photo was found. The Commons search was busy for two of the tries, so a later search can find one. |

### 20.9 Photos used (Wikimedia Commons, not committed)

| File | Author | Licence |
|---|---|---|
| Teatro Maria Filotti, Braila, Rumanía, 2016-05-28, DD 118-120 HDR.jpg | Diego Delso | CC BY-SA 4.0 |
| Maria Filotti Theatre, Braila.jpg | Gabriel from Bucharest, Romania | CC BY 2.0 |
| Teatrul "Maria Filotti".jpg | Krysthy | CC BY-SA 3.0 ro |
| Biserica Greaca din Braila.jpg | EISZ | CC BY-SA 4.0 |
| The Greek Church - Right side view.JPG | Mr.Felix | Public domain |
| Biserica Buna Vestire - Brăila.jpg | Malenki | CC BY-SA 3.0 ro |
| BisericaGreceasca1.jpg | Andymxm | CC BY-SA 4.0 |
| RO HR Miercurea Ciuc Miko castle.jpg | Andrei Stroe | CC BY-SA 3.0 |
| Mikó vár Csíkszereda.jpg | Hektor894 | CC BY-SA 3.0 |
| Miercurea Ciuc Cetatea (2).JPG | Andrei kokelburg | CC BY-SA 3.0 ro |
| Muzeul National Secuiesc din Sfantul Gheorghe.jpg | Andreea.anghel | CC BY-SA 4.0 |
| Sfantu Gheorghe Muzeul (1).jpg | Andrei kokelburg | CC BY-SA 3.0 ro |
| Sfantu Gheorghe Muzeul (4).jpg | Andrei kokelburg | CC BY-SA 3.0 ro |
| Székely Nemzeti Múzeum - Szekler National Museum - panoramio.jpg | Imreh Ábel | CC BY-SA 3.0 |
| PalatulNavigatieiGalati.jpg | George Nica | CC BY-SA 4.0 |
| Palatul Navigației Galați.jpg | all-free-photos.com | CC0 |
| DunareaSiPalatulNavigatiei.jpg | George Nica | CC BY-SA 4.0 |
| Biserica "Precista", mun. Galati (1).JPG | Mihai Lutasu | CC BY-SA 4.0 |
| Biserica Fortificata "Sfanta Precista" Galati, Romania, iarna 2.JPG | Daniela Horovitz | CC BY-SA 3.0 ro |
| Precista Church, Galati, Romania, Biserica Precista, Galatz 2.JPG | Daniela Horovitz | CC BY-SA 3.0 ro |
| Biserica fortificată Precista 1.JPG | Monicaburghelea | CC BY-SA 3.0 ro |
| Biserica fortificată Precista 2.JPG | Monicaburghelea | CC BY-SA 3.0 ro |
| Biserica Fortificata Precista Galati.jpg | Iulian.crintea at Romanian Wikipedia | Public domain |
| Sepsiszentgyorgyi reformatus vartemplom.jpg | Márkó Laci | CC BY-SA 3.0 |
| RO CV Sf Gheorghe reformed church.jpg | Nicu Farcaș at Romanian Wikipedia | Public domain |
| Sfantu Gheorghe Cetatea (2).jpg | Andrei kokelburg | CC BY-SA 3.0 ro |
| Sf. Gheorghe - Cetatea și biserica reformată.jpg | NeaAlecu | CC BY-SA 4.0 |

Sections 22 to 31 (brief 132) had the numbers 20 to 29 on their branch: the comments in `towns/sinaia`, `towns/alba-iulia` and `towns/constanta-port` still use those.

## 22. Brief 132: Castelul Peleș (`castelul_peles`, way/1454368027), Sinaia

Brief 132, 2026-12-24. All models of this brief use `composed`; no new Python. Each entry has `outline` = the building outline of the OSM group, so that all its parts go away with it.

Frame: area 2,467.2 m², `u` bearing 96° (east), `v` bearing 6° (north), centroid (−142.93, 568.81). 2,488 triangles.
OSM maps the palace with two building outlines: `way/1454368027` (north, 21 parts) and `way/1454368026` (the south range with the clock tower, 23 parts). `suppress` holds both and each part of the south one. A first version took the north outline only: the south range then stood a second time, in front of the model.

| Number | Value | Label |
|---|---|---|
| Plan of the wings, the hall block, the south range, the terrace arm | u −52 … 58, v −38 … 36 | measured, OSM parts |
| Wing eaves and ridges | 14 … 17 and 17.5 … 24.5 m | OSM parts, not checked; ridges measured from photos, ±15 % |
| Clock tower: 11 × 11 m at u −10.1, v −31.6; clock 30 m, eave 33 m, spire 54 m, finial 56 m | | plan from OSM parts; heights from photos, ±15 %. OSM gives 39 m for the top of the roof |
| White stair turret with a green dome, 38.5 m, at u −4.9, v −24.4 | | place from OSM; height from a photo |
| Octagonal half-timbered tower, 40 m, at u 23.6, v −30.4 | | place from OSM; height from photos, ±15 % (OSM: dome to 24 m) |
| Glass roof of the Hall of Honour | | from the orthophoto |
| Half-timbering, arched windows, dormers, chimneys, colours | | from the photos; size and count assumed |
| Floor | terrain at the centroid (4.4 m above the lowest outline point; relief 14 m) | measured, GEDTM30 |

Not modelled: the carved balconies, the paintings, the statues, the terraces of the garden.

## 23. Castelul Pelișor (`castelul_pelisor`, way/242580048)

Frame: area 1,010.8 m², `u` bearing 125°, `v` bearing 35°. 1,386 triangles. One OSM part, no height tag.

| Number | Value | Label |
|---|---|---|
| The front with the porch is at `-v` (south-west) | | assumed from the approach path (`way/242628805`); no photo states it |
| Tower 8.6 m square, loggia at 17 … 19.4 m, tiled roof to 27.2 m, finial 30 m | | measured, photo, ±20 % |
| Ridges of the roofs | 14 … 20 m | measured, photos, ±20 % |
| Porte-cochère of dark wood, in front of the outline | | from the photos; size assumed |
| Metal roofs, orange tiles with green bands, half-timbering | | from the photos |
| Floor | terrain at the centroid (4.0 m above the lowest outline point) | measured, GEDTM30 |

## 24. Cazinoul Sinaia (way/243027350): not modelled

This brief found two photos, both of the front (south) side. No photo shows another side. The orthophoto shows the roofs only. The release keeps the generated block. A photo of the back or of one end would be enough.

## 25. Biserica nouă, Sinaia Monastery (`biserica_sinaia`, way/136985962)

Frame: area 601.7 m², `u` bearing 90° (altar), `v` north. 1,510 triangles. Plan and heights from the 33 OSM parts.

| Number | Value | Label |
|---|---|---|
| Walls to 9 m, roof to 12.2 m, porch and stairs at the west end | | OSM parts, not checked |
| Main tower: cross at 23 m; two west towers: 19.8 m | | OSM parts (domes to 20 and 17 m) plus the photos, ±15 % |
| Stripes of brick and stone, tall windows, green-grey roofs, dark domes, gilded crosses | | from the photos; count assumed |
| Floor | terrain at the centroid (1.3 m) | measured, GEDTM30 |

## 26. Catedrala Sfântul Mihail, Alba Iulia (`sf_mihail_alba`, way/1450031018)

Frame: area 2,161 m², `u` bearing 101° (altar), `v` bearing 11°. 942 triangles.

| Number | Value | Label |
|---|---|---|
| Plan of nave, aisles, transept, apse, porches and chapels | | OSM outline and orthophoto |
| South-west tower: cross at 57 m, cornice 50 m, four clocks at 36 m; the north-west tower stops at the roof | | from the photos; heights ±10 % |
| Nave ridge 23 m, aisle walls 8.2 m | | measured from photos, ±15 % |
| Window count, buttresses, colours | | from the photos; count assumed |

## 27. Catedrala Reîntregirii, Alba Iulia (`catedrala_reintregirii`, way/24040912)

Frame: area 680.2 m², `u` bearing 106° (altar), `v` bearing 16°. 1,257 triangles.

| Number | Value | Label |
|---|---|---|
| Plan, the two front towers, the main drum | | OSM parts and orthophoto |
| Cross of the main dome at 37 m, front towers 31.4 m | | OSM parts and photos, ±10 % |
| Open west porch with three arches, round barrel gables, tile and grey roofs | | from the photos |

## 28. Clopotnița Catedralei Reîntregirii (`clopotnita_reintregirii`, way/24040825)

Frame: area 202.8 m², `u` bearing 15°, `v` bearing 285°. 686 triangles. A gate passage, two side pavilions, two shafts, the belfry and the cupola; cross at 46 m.
The evidence from the sides is weak: the OSM parts give the plan and the stages, and one close photo gives the belfry. The other three faces repeat it (assumed).

## 29. The galleries around the cathedral (`arhiepiscopia_galerii`, way/24040864)

Frame: area 3,192 m², `u` bearing 104°, `v` bearing 14°. 1,604 triangles.

| Number | Value | Label |
|---|---|---|
| Plan: four gallery wings, two west pavilions, the eastern buildings | | OSM outline and orthophoto |
| Walls 7.2 to 10 m, ridges 10.6 to 15 m | | measured from photos, ±20 % |
| Arcades on the long faces | | photos of the court side of two wings; the other faces repeat them (assumed) |

## 30. Batthyaneum (`batthyaneum`, relation/2873197)

Frame: area 2,539.1 m², `u` bearing 103°, `v` bearing 13°. 609 triangles. The release had one flat block of 28 m (an estimate).

| Number | Value | Label |
|---|---|---|
| Former church at the west end with a pediment front, cross at 26 m | | photos; the end with the church is assumed |
| Three wings around a court: eaves 10 to 10.5 m, ridges 13.5 to 14.5 m | | plan from the outline; heights from photos, ±20 % |
| Chimney, dormers, window count | | chimney from a photo, its place assumed |

The citadel gate is not modelled: the photos of Poarta a IV-a show one outer face and the passage only.

## 31. Gara Constanța (`gara_constanta`, way/46765868)

Frame: area 4,290.1 m², `u` bearing 156° (to the south-south-east), `v` bearing 66° (to the square). The platforms are at `-v`. 1,318 triangles.
The station is in OSM: an outline (`building=train_station`, name "Constanța") with ten parts. The release named the parts "Constanța" and dropped the outline, so no building had the name "Gara Constanța". The parts stood as plain blocks.

| Number | Value | Label |
|---|---|---|
| Plan: end tower, long wing, hall, round-fronted block, curved east wing | u −80 … 79, v −18 … 21 | OSM outline, parts and orthophoto |
| End tower: 14.2 m to the red roof edge at 15 m, side parts 10.6 m | | photo of the platform face plus OSM levels, ±15 % |
| Hall: flat front at 10.4 m, glass vault to 19 m with raised tips and a clock | | one photo from the square, ±25 % |
| Curved wing: 8 m and 12 m; round-fronted block: 8 to 12 m | | OSM levels and the same photo; roof shape of the upper storey assumed |
| Platform roof along the long wing (posts) | | from the photo of the platform face |
| Roofs on the island platforms: 118 × 9 m (platform 2 and 3) and 45 × 9 m (platform 4 and 5), 4.4 m high | u −57 … 61 and −20 … 26 | plan from two EUBUCCO footprints on the platforms; one photo shows a canopy with a red edge; height and posts assumed |
| Floor | terrain at the centroid | measured, GEDTM30 |

The release showed the two EUBUCCO footprints as closed blocks, 10 and 12 m high. `towns/constanta-port/town.yaml` drops them (`eubucco_fill_skip`); it is assumed from their place and shape that they are roofs.
The platform roofs are part of the landmark, so a pick on a roof selects the station.

## Photos of brief 132 (Wikimedia Commons; Cazinoul: ro.wikipedia). Evidence only, not in git

| Building | Photo (author, licence) |
|---|---|
| Peleș | 20140628 Peleş Castle 01.jpg (Mark Ahsmann, CC BY-SA 4.0) |
| Peleș | Ansamblul Castelului Peleș, oraș Sinaia.jpg (Prymasal, CC BY-SA 4.0) |
| Peleș | Castello di Peleș.jpg (Anto.cast, CC BY 4.0) |
| Peleș | An out view of Peleș Castle Romania Castle.jpg (Zaid.irshaid, CC BY-SA 4.0) |
| Peleș | Castelul Peles vedere laterala.jpg (J.Alex.George, CC BY-SA 3.0 ro) |
| Pelișor | Castelul Pelișor, oraș Sinaia.jpg (Prymasal, CC BY-SA 4.0) |
| Pelișor | Pelișor Castle 001.jpg (Vislupus, CC BY-SA 4.0) |
| Pelișor | Castelul Pelisor-vedere din curte.JPG (Bodor Istvan, CC BY-SA 3.0 ro) |
| Pelișor | Pelișor, Sinaia 104.jpg (Superchilum, CC BY-SA 4.0) |
| Pelișor | Castelul Pelisor - panoramio (2).jpg (Mister No, CC BY 3.0) |
| Pelișor | Castelul Pelisor - panoramio (4).jpg (Mister No, CC BY 3.0) |
| Biserica nouă | Flickr - fusion-of-horizons - Sinaia Monastery (1).jpg (fusion-of-horizons, CC BY 2.0) |
| Biserica nouă | Manastirea Sinaia, jud. Prahova.jpg (Doru10stefan, CC BY-SA 3.0 ro) |
| Biserica nouă | Flickr - fusion-of-horizons - Sinaia Monastery (24).jpg (fusion-of-horizons, CC BY 2.0) |
| Biserica nouă | Flickr - fusion-of-horizons - Sinaia Monastery (29).jpg (fusion-of-horizons, CC BY 2.0) |
| Biserica nouă | Mânăstirea Sinaia (14).jpg (fusion-of-horizons, CC BY 2.0) |
| Biserica nouă | Manastirea Sinaia - panoramio (1).jpg (Mister No, CC BY 3.0) |
| Biserica nouă | Manastirea Sinaia - panoramio (2).jpg (Mister No, CC BY 3.0) |
| Biserica nouă | Flickr - fusion-of-horizons - Sinaia Monastery (12).jpg (fusion-of-horizons, CC BY 2.0) |
| Biserica nouă | Flickr - fusion-of-horizons - Sinaia Monastery (36).jpg (fusion-of-horizons, CC BY 2.0) |
| Biserica nouă | Flickr - fusion-of-horizons - Sinaia Monastery (17).jpg (fusion-of-horizons, CC BY 2.0) |
| Biserica nouă | Flickr - fusion-of-horizons - Sinaia Monastery (27).jpg (fusion-of-horizons, CC BY 2.0) |
| Biserica nouă | Flickr - fusion-of-horizons - Sinaia Monastery (37).jpg (fusion-of-horizons, CC BY 2.0) |
| Biserica nouă | Flickr - fusion-of-horizons - Sinaia Monastery (42).jpg (fusion-of-horizons, CC BY 2.0) |
| Cazinoul | Casino Sinaia - Petre Antonescu.JPG (Dan Mihai Pitea, CC-BY-SA-3.0) |
| Cazinoul | Cazino parc.jpg (Rotaru Florin, CC-BY-SA-3.0-RO) |
| Sf. Mihail | Alba Iulia Catedrala romano catolica (1).jpg (Andrei kokelburg, CC BY-SA 3.0 ro) |
| Sf. Mihail | Alba-Iulia, Catedrala Catolica.jpg (Ciprian Lazar, CC BY-SA 4.0) |
| Sf. Mihail | Alba Iulia 2011 - Orthodox and Roman Catholic Cathedrals.jpg (Codrinb, CC BY-SA 3.0 ro) |
| Reîntregirii, bell tower, galleries | Alba Iulia (Gyulafehérvár, Karlsburg) - Orthodox Cathedral.jpg (Pudelek, CC BY-SA 4.0) |
| Reîntregirii, bell tower, galleries | Alba Iulia - Catedrala Ortodoxa - Manastirea.jpg (Cristian Bortes, CC BY 2.0) |
| Reîntregirii, bell tower, galleries | Alba Iulia - Catedrala Ortodoxă (11).jpg (Albuțiu Gabriel Gábor, CC BY-SA 3.0 ro) |
| Reîntregirii, bell tower, galleries | Alba Iulia - Catedrala Ortodoxă - clopot si turlă.jpg (Cristian Bortes from Cluj-Napoca, Romania, CC BY 2.0) |
| Batthyaneum | Biblioteca Batthyaneum Alba Iulia.JPG (Tiberiu Neag, CC BY-SA 3.0 ro) |
| Batthyaneum | Batthyaneaum.jpg (Oguszt, CC BY-SA 3.0) |
| Poarta a IV-a | Alba Iulia Poarta a IV-a a Cetatii.jpg (Andrei kokelburg, CC BY-SA 3.0 ro) |
| Poarta a IV-a | Alba Carolina Fortress 2011 - Fourth Gate.jpg (Codrinb, CC BY-SA 3.0 ro) |
| Poarta a IV-a | Alba Iulia - Interior Poarta IV CETATE Februarie 2014.JPG (Daniel JURCA, CC BY-SA 4.0) |
| Gara Constanța | Gara Constanţa.jpg (Dogaru Florin, CC0) |
| Gara Constanța | Constanta railway station.jpg (TrainSimFan, CC BY-SA 4.0) |
| Gara Constanța | Constanta station.jpg (Nils Öberg, CC BY-SA 3.0) |

## 21. Brief 133: Oradea, Timișoara, Baia Mare, Ploiești (2026-12-24)

Method: as section 1, with the labels of section 1. All models are `composed` parameter sets. No number was measured on site. Heights from photos have about ±15 % error for a main height and ±25 % for a small part.
The terrain model (GEDTM30) has false rises under large buildings (up to 11 m of relief). So several models have a fixed `floor_m`
at about the terrain height on the front side, measured on 24 points of the outline: Primăria 3.5, Vulturul Negru 2.5, Oradea theatre 2.0,
Biserica cu Lună 0.8, Halele 3.0, Palatul Culturii 6.0, Timișoara theatre 7.0. The cathedral and Turnul Ștefan use `centroid`.

### 21.1 Oradea, Primăria (`relation/6481078` and `way/1207602388`)

Frame: area 3,432.9 m², `a` +70.75°, centroid (−96.37, 133.37). `u` to bearing 19°; the main front faces `−v` (ESE).

| Number | Value | Label |
|---|---|---|
| Plan: five wings around an open court, one diagonal wing to the tower | | measured, OSM and orthophoto |
| Wing cornice 17 m, ridge 23 m | | measured, photo of the front, ±15 % |
| Central pavilion: walls 19.5 m, mansard to 28 m, curved attic gable, two side turrets | | from the photos; heights ±15 % |
| Tower: square 6.7 m, clock stage at 30 to 35 m, octagon to 44 m, cupola, 50 m total | | plan and 50 m from OSM; stages measured in proportion from photos |
| Pale yellow walls, red tile roofs, grey tower cupola | | from the photos and the orthophoto |
| Window count and spacing, rear and court facades | | assumed |

### 21.2 Oradea, Palatul Vulturul Negru (`relation/19826329`)

Frame: area 5,881.3 m², `a` −17.83°, centroid (92.26, −10.60). `u` to bearing 108°; the front on Piața Unirii faces `−u`.

| Number | Value | Label |
|---|---|---|
| Plan: two front blocks with a recess between them, wings, glass passage roof with a dome, south-east house | | measured, OSM and orthophoto |
| Eave 18.5 m, roofs to 25.5 m | | measured, photos of the front, ±15 % |
| Round tower on the south front block, green helmet, 37.8 m | | height from EUBUCCO; it agrees with the photos within ±15 % |
| Curved gables with a green edge, round corner bays, balconies | | from the photos; size assumed |
| Cream walls, red roofs, grey glass roof | | from the photos and the orthophoto |
| Street and court facades, window count | | assumed |

### 21.3 Oradea, Teatrul de Stat (`relation/7211172`)

Frame: area 1,513.8 m², `a` +54.81°, centroid (174.34, 281.33). `u` to bearing 35°; the portico faces `−u`.
The building is in the context ring, outside the 500 m square. The orthophoto does not cover it.

| Number | Value | Label |
|---|---|---|
| Plan: the OSM rectangle; the two inner rings of the relation are not courts and are filled | | measured, OSM; the second part is assumed |
| Cornice 14 m, pediment 20.4 m, six columns | | measured, front photos, ±15 % |
| Roofs: hipped over the auditorium with a low dome to 27 m, a higher stage house | | assumed from one oblique photo |
| Cream walls, white columns, grey metal roofs | | from the photos |
| Side and rear windows | | assumed |

### 21.4 Oradea, Biserica cu Lună (`way/651522972`)

Frame: area 663.1 m², `a` −21.82°, centroid (2.15, −120.91). `u` to bearing 112° (the altar); the tower is at `−u`.

| Number | Value | Label |
|---|---|---|
| Plan: nave with a rounded apse | | measured, OSM |
| Walls 13 m, ridge 21.5 m, front gable 22.5 m | | measured in proportion from photos, ±15 % |
| Tower: masonry to 33 m, dark baroque helm, cross at 48 m | | measured in proportion from a ground photo and a view from above, ±20 % |
| Gilded sphere of the moon clock on the front | | from the photos; size assumed |
| Cream walls, dark grey roof | | from the photos and the orthophoto |
| Window count on the sides | | assumed |

### 21.5 Timișoara, Catedrala Mitropolitană (`way/194450516` with its 29 parts)

Frame: area 1,330.2 m², `a` +67.65°, centroid (−423.02, −689.24). `u` to bearing 22° (the entrance); the apse is at `−u`.
The release before this brief showed the OSM parts as plain volumes. The model replaces the whole group.

| Number | Value | Label |
|---|---|---|
| Plan, and the place of each tower and turret | | measured, OSM parts |
| Body walls 18 m, apse tower 31 m, front towers 33 to 41 m, turrets 38 m | | OSM part heights as a base, adjusted to the photos, ±15 % |
| Main tower: drum 35 to 49 m, tiled cone to 73 m, lantern 80 m, cross 83.5 m | | OSM gives 50, 75 and 80 m; the cross is assumed from the photos |
| Brick with light bands, green and ochre glazed tiles, lozenge pattern, arched porch | | from the photos and the orthophoto; band count and pattern size assumed |
| Window count, side facades | | assumed |

### 21.6 Timișoara, Teatrul Național and Opera (`way/194401985` with its parts)

Frame: area 3,884.1 m², `a` +72.20°, centroid (−261.67, −283.32). `u` to bearing 18°; the front on Piața Victoriei faces `−u`.

| Number | Value | Label |
|---|---|---|
| Plan and the order of the blocks behind the front | | measured, OSM parts |
| Front block 30 m, attic 32.6 m; niche 11.2 m wide, crown 23.6 m; loggia with four columns and three arches | | measured in proportion from two photos of the front, ±15 % |
| Wings: walls 20 m, roofs to 23.6 m; hall 27 m, stage house 34 m | | OSM part heights, not checked |
| Light stone front, white wings, light metal roofs | | from the photos and the orthophoto |
| Side and rear windows | | assumed; the two photos show the front only |

The rear and the long sides have no photo in this brief. The orthophoto and the OSM parts give their mass and roofs.
The floor is fixed at 7.0 m above the lowest outline point: the terrain model has a false hill under the building (8.9 m of relief).

### 21.7 Baia Mare, Turnul Sfântului Ștefan (`way/443628297`)

Frame: area 94.2 m², `a` +19.84°, centroid (289.53, 458.81). `u` to bearing 70°.

| Number | Value | Label |
|---|---|---|
| Plan: square, about 9.8 m at the foot | | measured, OSM; the taper to 8.1 m is measured on photos |
| Height 40 m (model: rod to 41.5 m) | | published (`towns/baia-mare/overrides/heights.json`) |
| Clock at 26 m, arcaded belt 28.8 to 31 m, slate spire with four corner turrets | | measured in proportion from photos, ±15 % |
| Rubble stone, light corner stones, three string courses, rose window on one side | | from the photos; size and count assumed |

Not modelled: Catedrala Sfânta Treime (`way/443642540`). The brief found no free photo of it within the request limit.

### 21.8 Ploiești, Halele Centrale (`way/40666664` and `way/952600267`)

Frame: area 7,794.6 m², `a` +57.28°, centroid (265.67, 147.10). `u` to bearing 33°; the front with the arch is at `−u`.

| Number | Value | Label |
|---|---|---|
| Plan: body, corner block with the clock tower, long hall behind the dome | | measured, OSM and orthophoto |
| Octagonal dome: radius 20.8 m, centre `u` −12.3, `v` 0.9; four small pyramid roofs | | measured, orthophoto |
| Walls 9 m, corner block 18 m, dome top 30 m, tower 36 m | | from two photos (one from a drone) and the OSM 5 levels, ±20 % |
| Ribbed light grey dome, brick walls with cream bands, chequer brick on the tower | | from the photos |
| Window count and the long sides | | assumed |

### 21.9 Ploiești, Palatul Culturii (`relation/12044068`)

Frame: area 4,621.6 m², `a` −29.93°, centroid (285.52, −29.57). `u` to bearing 120°; the colonnade is at `+u`.

| Number | Value | Label |
|---|---|---|
| Plan: two long wings, a west wing, a central wing, two courts | | measured, OSM and orthophoto |
| Wing eave 15 m, pavilion eave 16.5 m and roof 23.5 m, central ridge 25 m, top 27 m | | measured in proportion from one photo of the front, ±20 %; top from EUBUCCO |
| Ten columns on a podium with steps, skylights on the central roof | | from the photo and the orthophoto; count of columns assumed |
| Stone walls, light metal roofs | | from the photos and the orthophoto |
| Sides and rear | | assumed: the two photos show the front only |

### 21.10 Photos of brief 133 (Wikimedia Commons, for measurement only, not committed)

80 requests (the limit), 14.9 MB. Generic client name.

| File | Author | Licence |
|---|---|---|
| Primaria Oradea - tricolor.jpg | Mihairomeob | CC BY-SA 4.0 |
| Primăria Oradea 2.jpg | Edelheid Amschel | CC BY-SA 4.0 |
| Oradea - primaria peste Crisul Repede.jpg | Stanciu Radu Eduard from bucharest, romania | CC BY-SA 2.0 |
| Nagyvárad - Oradea City Hall.jpg | MarculescuEugenIancuD60Alaska from Anchorage, Alaska, USA | CC BY-SA 2.0 |
| Black Eagle palace, Oradea.jpg | Planck | CC BY-SA 4.0 |
| Black Eagle Palace, Oradea, Romania, 2020.jpg | Paralelogram | CC BY-SA 4.0 |
| RO BH Oradea Black Eagle palace.jpg | Andrei Stroe | CC BY-SA 3.0 ro |
| Biserica cu lună, Centru Oradea.jpg | MariBo99 | CC BY-SA 4.0 |
| Biserica cu Lună Oradea (2023) - img 01.jpg | Chainwit. | CC BY 4.0 |
| Biserica cu luna Oradea 2021 04.jpg | Leontin l | CC BY-SA 4.0 |
| Teatrul de Stat Oradea (2023) - img 02.jpg | Chainwit. | CC BY 4.0 |
| Teatrul de Stat.jpg | Mihairomeob | CC BY-SA 4.0 |
| Theater Oradea.jpg | Wikizoli | CC BY-SA 3.0 ro |
| 20180912 084710Teatrul de Stat Oradea.jpg | Amalia Simona | CC BY-SA 4.0 |
| Catedrala Mitropolitana primavara.jpg | Gratziela Ciortuz | CC BY-SA 4.0 |
| Catedrala Mitropolitană Rusalii, 2025.jpg | Irimia florin | CC BY-SA 4.0 |
| Catedrala Mitropolitana din Timisoara, Romania.jpg | Silviunastase | CC BY-SA 4.0 |
| Catedrala-2010-IMG 9002.jpg | Ana Maria Catalina | CC BY-SA 3.0 |
| Catedrala mitropolitană „Sf. Trei Ierarhi”.jpg | Gratziela Ciortuz | CC BY-SA 4.0 |
| Catedrala mitropolitană „Sf. Trei Ierarhi” 20180817 210636 HDR.jpg | Korinna | CC BY-SA 3.0 ro |
| 2023 - Victory Square, Timișoara - img 01.jpg | Chainwit. | CC BY 4.0 |
| 2023 - Victory Square, Timișoara - img 05.jpg | Chainwit. | CC BY 4.0 |
| Opera din Timișoara (Teatrul Național „Mihai Eminescu”).JPG | Dan Mihai Pitea | CC BY-SA 3.0 ro |
| Teatrul National Timisoara.jpg | Gratziela Ciortuz | CC BY-SA 4.0 |
| Turnul Ștefan din Baia Mare 01.jpg | Nenea hartia | CC BY-SA 4.0 |
| Turnul Ștefan.jpg | POPOVICI Dan Cristian | CC BY-SA 3.0 ro |
| Turnul Ștefan din Baia Mare 05.jpg | Nenea hartia | CC BY-SA 4.0 |
| Halele Centrale Ploiesti.JPG | Stefan.marinica | CC BY-SA 3.0 ro |
| Halele Centrale, Ploiești (1).JPG | Razvan Socol | CC BY-SA 3.0 ro |
| Palatul Culturii Ploiesti, vedere dinspre parc.jpg | Georgiad | CC BY-SA 3.0 ro |
| Palatul Culturii Ploiesti, vedere dinspre primarie.jpg | Georgiad | CC BY-SA 3.0 ro |

## 33. Brief 137: Cluj-Napoca and Iași (2026-12-25)

Eleven `composed` models; no new Python. Evidence: OSM crops of the pinned extract, the pinned MApN orthophoto (positions in the plan only), and Wikimedia Commons photos (section 33.14). Photo heights are pixel ratios against a length of the outline or against a storey; there is no camera model. Error about ±20 %. No height is surveyed. Window and bay counts, and each colour, are taken from the photos by eye. A side that no photo shows repeats the style of a side that a photo shows.

Floor (`floor_m`, above the lowest outline sample): the terrain at the front side, not at the centroid. GEDTM30 has false rises under large buildings (centroid 6.0 m for the university, 6.6 m for the Iași theatre). The ground can cover part of the lower storey on other sides.

`height_m` is the highest point of the model above the floor. `suppress` holds the outline (the cathedral also its four tower parts).

| Section | Model (`key`, OSM) | Frame `a`, front | Height, floor (m) | Triangles | What the photos show | Assumed |
|---|---|---|---|---|---|---|
| 33.1 | Teatrul Național și Opera, Cluj (`teatrul_cluj`, way/202370085) | -68.29°, +u | 29, 1.1 | 1,028 | front, one long side, the two towers | rear, stage tower, roof plan (orthophoto) |
| 33.2 | Palatul Bánffy (`palatul_banffy`, relation/15427149) | 22.15°, -u | 19.5, 0.7 | 720 | front from a tower, courtyard, one corner | outer side and rear walls |
| 33.3 | Palatul de Justiție (`palatul_justitiei_cluj`, relation/3660933) | 16.92°, -u | 28.5, 1.0 | 1,512 | west front, north-west corner, north side | south and east sides, inner courts |
| 33.4 | Universitatea Babeș-Bolyai (`universitatea_ubb`, relation/2721807) | 18.24°, -v | 26.5, 1.1 | 1,116 | main front, one corner, a long facade | the other sides, roofs (orthophoto) |
| 33.5 | Palatul Statusului, north, Iuliu Maniu 1 (`status_maniu_nord`, relation/15427152) | 22.15°, corner -u -v | 27, 1.0 | 1,060 | corner, dome, two street sides | rear |
| 33.6 | Palatul Statusului, south (`status_maniu_sud`, way/202367434) | 22.13°, corner -u +v | 27, 1.7 | 1,214 | corner, dome, two street sides | rear |
| 33.7 | Biserica Franciscană (`biserica_franciscana`, way/247586362) | 17.96°, -u | 42, 0.7 | 633 | west front, tower, one long side | altar end, the other long side |
| 33.8 | Catedrala Mitropolitană (`catedrala_mitropolitana_iasi`, way/203149116) | 31.57°, both ends | 53, 1.0 | 2,302 | both ends, one long side, four towers | the other long side |
| 33.9 | Trei Ierarhi (`trei_ierarhi`, way/42251470) | 26.72°, altar +u | 30, 1.3 | 1,526 | three sides, two towers | exact tower positions |
| 33.10 | Teatrul Național, Iași (`teatrul_iasi`, way/210661473) | 44.79°, -u | 23, 0.8 | 1,150 | front, one front corner, a view from above the square | rear, sides behind the front block, stage tower |
| 33.11 | Palatul Braunstein (`palatul_braunstein`, way/210851179) | -20.15°, corner -u | 30.5, 1.0 | 1,980 | domed corner, two street sides | east end |

33.5 and 33.6: the brief names relation/15427153 for the mirrored pair. That relation is Iuliu Maniu 3, the neighbour of the north twin. The two buildings with the mirrored domes are relation/15427152 and way/202367434 (seen on the photos and on the outlines).

The cathedral height 53 m agrees with OSM `height=52.9` on its four tower parts (not checked).

### 33.12 Not modelled

- Gara Iași (way/42729820): each of the four photos that the brief found shows the street front only. No photo shows the platform side.
- Universitatea „Al. I. Cuza”, Corp A (relation/396994): it is outside the 2,000 m scene.
- Palatul Statusului, Iuliu Maniu 3 (relation/15427153): not one of the mirrored pair.

### 33.13 Not in the models

Statues and reliefs (the theatre towers have simple grey figures), lettering, mosaic pictures, balustrade detail, the carved stone of Trei Ierarhi.

### 33.14 Photos of brief 137 (Wikimedia Commons; evidence only, not in git)

80 requests and 16.2 MB of the budget of 80 requests and 40 MB.

| File | Author | Licence |
|---|---|---|
| Palatul Banffy, azi Muzeul de Artă 20180321 121552 01.jpg | Leontin l | CC BY-SA 4.0 |
| Palatul Banffy, azi Muzeul de Artă 20180321 121552 03.jpg | Leontin l | CC BY-SA 4.0 |
| Palatul BanffyCJ (2).JPG | Țetcu Mircea Rareș | CC BY-SA 3.0 ro |
| Palatul Bánffy Cluj-Napoca.jpg | Wikizoli | CC BY-SA 4.0 |
| RO IS Iasi , Braunstein Palace.jpg | Argenna | CC BY 3.0 |
| Union Square and Braunstein Palace in Iaşi 1.JPG | Argenna | CC BY-SA 3.0 |
| Palatul Braunstein3.jpg | Cezar Suceveanu | CC BY 3.0 |
| 2019 Manastirea Franciscana 01.jpg | Leontin l | CC BY-SA 4.0 |
| Cluj-Napoca Franciscan Church (2).jpg | MOs810 | CC BY-SA 4.0 |
| Franciscan church, Cluj.jpg | Yerpo | CC BY-SA 4.0 |
| ManastireaFranciscanilor (2).JPG | Țetcu Mircea Rareș | CC BY-SA 3.0 ro |
| Gara Iași.jpg | Original uploader was Razvanus at ro.wikipedia | Public domain |
| Gara Iasi6.jpg | Cezar Suceveanu | CC BY 3.0 |
| Gara Iasi.jpg | Cezar Suceveanu | CC BY 3.0 |
| Gara Iasi2.jpg | Cezar Suceveanu | CC BY 3.0 |
| Biserica Trei Ierarhi din Iasi.JPG | Jackcelmare | CC BY-SA 3.0 |
| Biserica Trei Ierarhi.jpg | Bogdan29roman | CC BY-SA 3.0 ro |
| Iglesia Trei Ierarhi (acabada).jpg | Bogdan29roman | CC BY-SA 3.0 ro |
| Cluj - Tribunal (22064922989).jpg | Ștefan Jurcă from Munich, Germany | CC BY 2.0 |
| Tribunalul și Curtea de Apel, municipiul Cluj-Napoca, judeţul Cluj 02.JPG | Munteanu Anca | CC BY-SA 4.0 |
| Tribunalul și Curtea de Apel.jpg | Norbert Csaba | CC BY-SA 3.0 ro |
| Catedrala Mitropolitana Iasi 01.JPG | Losy | CC BY-SA 3.0 ro |
| Catedrala „Sf. Gheorghe” și „Întâmpinarea Domnului” (1).jpg | Manole Alexandru | CC BY-SA 4.0 |
| Mitropolia Iasi 1.jpg | M cristinaa | CC BY-SA 3.0 ro |
| Catedral metropolitana de Iași.jpg | Josep Renalias Lohen11 | CC BY 4.0 |
| Iasi teatrul national 5.jpg | Sinziana | CC BY-SA 3.0 ro |
| National Theatre V Alecsandri - front (24571753857).jpg | Andrei Postolache | CC BY 2.0 |
| National Theatre in Iaşi.jpg | Argenna | CC BY-SA 3.0 |
| Skycam vedere panoramică spre Teatrul Național "V. Alecsandri", aprilie 2014 - panoramio.jpg | cantemir.iasi | CC BY 3.0 |
| Centru, Iași, Romania - panoramio - marius.petriu (2).jpg | marius.petriu | CC BY 3.0 |
| Teatrul National Iasi - vedere din fata.jpg | Ionut Ignat | CC BY-SA 4.0 |
| Iasi teatrul national 3.jpg | Sinziana | CC BY-SA 3.0 ro |
| Piata Unirii Cluj-Napoca - Cladirile gemene de pe Str. Iuliu Maniu (2006).jpg | Roamata at Romanian Wikipedia | Public domain |
| Cluj - Twin Buildings (21928855434).jpg | Ștefan Jurcă from Munich, Germany | CC BY 2.0 |
| Looking down Strada Iuliu Maniu from Piața Unirii, Cluj-Napoca, 2017.jpg | DimiTalen | CC0 |
| Opera nationala romana cluj - teatrul national lucian blaga - 2019iunie.jpg | ZARAKA Z | CC BY-SA 4.0 |
| Cluj - National Theater (22211863032).jpg | Ștefan Jurcă from Munich, Germany | CC BY 2.0 |
| Cluj Napoca Teatrul National (3).jpg | Andrei kokelburg | CC BY-SA 3.0 ro |
| Avram Iancu Square, Cluj - Palace of Justice & National Theatre.jpg | Cluj Napoca | CC BY 2.0 |
| Cluj - Babeș-Bolyai University (22655159246).jpg | Ștefan Jurcă from Munich, Germany | CC BY 2.0 |
| Kolozsvár, Babeș-Bolyai Tudományegyetem.jpg | Christo | CC BY-SA 4.0 |
| BBTE főépület.jpg | Maróthy Ádám | CC BY 4.0 |

## 34. Brief 138: Sibiu and Târgu Mureș (2026-12-25)

All models use `composed`; no new Python. Heights are pixel ratios on one or two photos against an OSM length or height, ±15 % for a main height and ±25 % for a small part. Nothing was measured on site. Floor: a fixed number at the front-side ground (GEDTM30).

| Model | Outline | Frame: `u` bearing, area m² | Height m | Floor m | Triangles |
|---|---|---|---:|---:|---:|
| `catedrala_ortodoxa_sibiu` | `way/40251919` | 139°, 986.7 | 45.0 | 0.5 | 2,493 |
| `biserica_catolica_sibiu` | `way/40253668` | 55°, 1,131.4 | 36.4 | 0.8 | 667 |
| `turn_catolic_sibiu` | `way/1426472700` | 145°, 47.8 | 49.1 | 0.3 | 536 |
| `palatul_brukenthal` | `relation/6565010` (frame: part `way/1590966145`) | 47°, 1,818.8 | 26.1 | 2.0 | 812 |
| `turnul_pielarilor` | `way/46705734` | 106°, 116.1 | 19.7 | 0.2 | 226 |
| `turnul_archebuzierilor` | `way/1590718175` (a part) | 55°, 39.7 | 21.95 | 0.6 | 262 |
| `turnul_dulgherilor` | `way/1590715779` (a part) | 141°, 32.7 | 26.5 | 0.4 | 262 |
| `bastionul_portii` | `way/87791975` | 108°, 126.3 | 19.0 | 0.5 | 282 |

| Model | Measured (OSM, photos) | Assumed |
|---|---|---|
| Orthodox cathedral | Plan and drum radii from the OSM parts. Cross 45 m (OSM). Brick stripes, two towers with belfry and onion dome, round gable with the great window, portal arches, domes: 4 photos (front, towers, apse). | Stripe count and spacing. Window count. The long sides between towers and side arms. |
| Catholic church | Plan from OSM. Eave 18 m, ridge 28 m from two photos (OSM says 27 m walls: not used). Pilasters and two window rows: photo of the square side. | The north-west side repeats the square side. Window count. |
| Its tower | Square 7 m, 49.1 m (OSM). Black onion dome, lantern, second onion, clock: photo from the square. | The faces that no photo shows repeat the others. |
| Brukenthal | Plan and courtyard from OSM. White front with 9 window axes, stone portal, mansard with dormers, courtyard wings: 3 photos. | Heights of the roofs. Side and rear fronts. Chimney places. |
| Pielarilor | Octagon on the OSM outline, 19.7 m (OSM). Corbel band with slits, low tile roof: 3 photos of the street side. | The faces to the garden repeat the street faces. Brick patches are not true to place. |
| Archebuzierilor, Dulgherilor | Plan and total height from the OSM parts. Octagon, machicolation band, red roof with a flare: 2 photos each. | Slit places. The wall walk beside Dulgherilor is not modelled. |
| Gate bastion | Square 11.6 × 10.8 m (OSM). Corbel band, hip roof, gallery and stair on the court face: 2 photos. The passage runs along `u` (OSM footway). | 19 m with the ridge (OSM says 18). The outer face. |

`turnul_archebuzierilor` also suppresses `relation/2865515`: the outline of the three-tower group made one stray record at that tower. `turnul_dulgherilor` has no such record.

### 34.1 Not modelled

| Building | Reason |
|---|---|
| Sibiu, Turnul Olarilor (`way/1590717645`) | Only distant views. The OSM parts stay. |
| Târgu Mureș, Palatul Prefecturii (`relation/1128670`) | 3 photos, all from the square side. The release already draws 79 OSM parts with the 67 m spire. |
| Târgu Mureș, Biserica din Cetate (`way/87791960`) | 2 photos, both of the same long side. The release already draws the OSM parts with tower and pinnacles. |
| Târgu Mureș, Catedrala Înălțarea Domnului (`way/31530870`) | 1 photo. The release draws the OSM parts. |
| Târgu Mureș, Sinagoga Mare (`way/31530630`) | All photos show the front, also one far view from the natural sciences museum. A photo of a long side or of the back would be enough. |
| Galați, Episcopal Cathedral (`way/850587438`) | Outside the town window (`towns/galati/town.yaml`). |
| Galați, Palatul Poștei (`way/1149448658`) | 2 photos, both of the street front. |
| Brăila, Biserica Sfinții Arhangheli (`way/494572983`) | 2 outdoor photos, both of the same front. A photo of a long side or of the apse would be enough. |

### 34.2 Photos (Wikimedia Commons, for measurement only, not committed)

80 requests (the limit), 13.6 MB of 40 MB. Generic client name.

| File | Author | Licence |
|---|---|---|
| 2019 Catedrala Mitropolitană „Sf. Treime” 05.jpg | Leontin l | CC BY-SA 4.0 |
| 2020 Catedrala Mitropolitană SB (1).jpg | Leontin l | CC BY-SA 4.0 |
| Vedere din spate catedrala.jpg | Daria Virbanescu | CC BY-SA 4.0 |
| Orthodox Cathedral in Sibiu 03.jpg | Superchilum | CC BY 4.0 |
| Piata Mare din Sibiu la amurg.JPG | Mihai Stancu | CC BY-SA 3.0 ro |
| ROM Sibiu, Piața Mare 0024.jpg | -wuppertaler | CC BY 4.0 |
| Muzeul Brukenthal Sibiu.jpg | Mara23 | CC BY-SA 3.0 |
| Palatul Brukenthal, azi Muzeul Brukenthal, panorama.jpg | Sanziana Gheorghe | CC BY-SA 3.0 ro |
| Piata Sfatului - Sibiu - panoramio.jpg | Photopro Pro | CC BY-SA 3.0 |
| Hermannstadt, Ledererturm, 5.jpeg | Renardo la vulpo | CC BY-SA 3.0 |
| Sibiu Turnul Pielarilor.jpg | Andrei kokelburg | CC BY-SA 3.0 ro |
| Sibiu Turnul Pielarilor (3).jpg | Andrei kokelburg | CC BY-SA 3.0 ro |
| Sibiu - Turnul Archebuzierilor (2023) 02.jpg | Chainwit. | CC BY 4.0 |
| Sibiu Turnul Archebuzierilor 5.jpg | Martin Greslou | CC0 |
| Incinta III Turnuri de apărare, Turnul Dulgherilor, Turnul Olarilor, Turnul Archebuzierilor, Turn de Poartă, curtine, municipiul Sibiu.jpg | Prymasal | CC BY-SA 4.0 |
| ROM Sibiu, Turnul Dulgherilor 0002.jpg | -wuppertaler | CC BY 4.0 |
| Sibiu - Turnul Dulgherilor.jpg | Neighbor's goat | CC BY-SA 4.0 |
| RO MS fort gateway bastion.jpg | Andrei Stroe | CC BY-SA 3.0 ro |
| Tg.Mures Cetatea (4).jpg | Andrei kokelburg | CC BY-SA 3.0 ro |

### 34.3 Second part: Galați and Brăila (2026-12-25)

Same method. Brief 124 already modelled Palatul Navigației, Biserica Precista, the Greek church and Teatrul Maria Filotti (section 20).

| Model | Outline | Frame: `u` bearing, area m² | Height m | Floor m | Triangles |
|---|---|---|---:|---:|---:|
| `prefectura_galati` | `way/30641877` | 175°, 1,479.9 | 22.0 | 1.5 | 1,116 |
| `biserica_catolica_galati` | `way/850576827` | 69°, 558.0 | 22.4 | 1.3 | 577 |
| `biserica_sf_nicolae_galati` | `way/850595998` | 79°, 372.2 | 23.6 | centroid | 812 |
| `biserica_sf_nicolae_braila` | `way/586667471` | 85°, 636.3 | 33.6 | 0.8 | 1,165 |
| `castelul_de_apa` | `relation/14909763` | 110°, 372.8 | 30.6 | centroid | 1,378 |

| Model | Measured (OSM, photos) | Assumed |
|---|---|---|
| Prefecture | U plan from OSM. White front with three portals, three balconies and pointed windows, clock gable, merlons, two end pavilions with tall grey roofs: front photo and corner photo. | The rear wings (plain, hip roofs). The south side repeats the north side. Roof heights. |
| Catholic church | Plan from OSM, both towers from their OSM parts. Front with three arches and pediment, rusticated storey, apse, red spires: 4 photos (front, side, towers). | The two rounded bays of the OSM outline are low rounds with domes: no photo shows them well. Window count on the sides. |
| St Nicholas, Galați | Plan from OSM. White walls with yellow frames, three-stage tower with dome, brick drum with dome over the crossing, side gables: 3 photos (front and both corners). | The apse (no photo). The south side repeats the north side. |
| St Nicholas, Brăila | Plan from OSM. Stone front with three pointed portals, clock tower, silver drum and dome: 4 photos (3 front, 1 corner). | The south side repeats the north side. The apse and its roof. |
| Water tower | Plan from the OSM outline. Ribs with consoles, 12-sided tank with paired windows, dome, two stair turrets with glazed cabins: 2 photos, two angles. | All heights (no published value used). Rib count. The bridges to the turrets. |

The Catholic church suppresses also its two tower parts (`way/850576828`, `way/850576829`). It has 577 triangles, under the 600 of the brief.

#### Photos of the second part (Wikimedia Commons, for measurement only, not committed)

65 of 80 requests, 13.2 MB of 40 MB.

| File | Author | Licence |
|---|---|---|
| Administrative Palace of Galati.jpg | Andymxm | CC BY-SA 4.0 |
| Palatul Administrativ, azi Prefectura Județului Galați.jpg | Baditastefan | CC BY-SA 3.0 ro |
| Galaţi (4263980012).jpg | Sludge G | CC BY-SA 2.0 |
| Prefectura22.jpg | Andymxm | CC BY-SA 4.0 |
| Catholicgl.jpg | Andymxm | CC BY-SA 4.0 |
| GL-II-m-B-03029 Biserica romano catolica.JPG | Mixolidic | CC BY-SA 3.0 ro |
| Iglesia católica, Galati, Rumanía, 2016-05-29, DD 01.jpg | Diego Delso | CC BY-SA 4.0 |
| Iglesia católica, Galati, Rumanía, 2016-05-29, DD 02.jpg | Diego Delso | CC BY-SA 4.0 |
| Biserica Sfântul Nicolae din Galați 1, 2, 3, Romania.JPG | Daniela Horovitz | CC BY-SA 3.0 ro |
| Biserica "Sf. Nicolae" (1860-1865) - Braila (1), (2), (3).jpg | Krysthy | CC BY-SA 3.0 ro |
| Saint Nicholas Church , Braila, Romania.jpg | Gabriel | CC BY 2.0 |
| Castelul de apa Braila.jpg | Silviunastase | CC BY-SA 4.0 |
| The old Water Tower in the Public Garden.JPG | Mr.Felix | Public domain |

## 35. Brief 139: Yogyakarta (2026-12-25)

Method: as section 1. All models are `composed` parameter sets. A joglo is a `mansard` skirt with a steeper `hip` on it. A tajug is a stack of `mansard` skirts with a `spire`. So `composed` needs no new piece type.
No orthophoto was known when these models were made (one was found on 2026-12-29: `docs/data-sources.md`, BIG). Plans come from OSM only. Heights are pixel ratios of the photos against an assumed or OSM width: about ±20 %.
All floors are `centroid`. Frames are in EPSG:32749 about the town centre.

One engine change: an entry with `area_outline: true` stands on an OSM area that is no building (the Tugu island, the Taman Sari complex, the Vredeburg rampart). `apply_landmarks` then takes the outline from all OSM areas. Such an outline is no neighbour in the party-wall test: the roofs inside the rampart stay as they are.

| Entry | OSM outline | Plan | Heights | Assumed |
|---|---|---|---|---|
| `tugu_pal_putih` | way/557935922 | island of 14 m; the pieces are turned to the streets | 15 m total (published), stages in proportion from three photos | turn angle of the square, the railing |
| `bangsal_pagelaran` | way/337341514 | the U-shaped outline, front to the north | eave 6.2, roof 11.6, gable 12 m, from two photos | the two rear wings, the post grid |
| `taman_sari` | way/549662633 (suppresses way/610107730, the tower range) | pools from OSM; walls, tower range and two gate pavilions | walls 5.4, tower 14.6 m, from three views towards the tower | wall positions (±2 m), the north and south walls seen from outside, the pool basins |
| `benteng_vredeburg` | way/1266553557 (suppresses way/1266553553) | rampart and four bastions on the OSM ring; gate house west | rampart 5.5, gate house 12 m, from five photos | bastion tops flat; the other sides of the rampart look like the front |
| `balairung_ugm` | relation/2617237 | the OSM ring of four wings and the hall | eave 13, ridge 18, hall 19.5 m, from one front and two courtyard photos | the loggia is on the northern protrusion; the south front; window and column counts |
| `masjid_gedhe` | way/611384911 (suppresses the serambi way/1086011409) | tajug of three tiers, serambi, gate porch with the clock | finial 21 m, serambi ridge 9.2 m, from three photos | rear and side walls |
| `stasiun_yogyakarta` | way/292847500 | art deco front at the east end of the 66 m body, barrel roof | front gable 15 m (OSM `height` 15), from three front photos | the side walls and the roof lantern |

Not modelled, because Wikimedia Commons gave no photos from two sides within the 80 requests (78 used): Bangsal Kencana (one exterior view), Bangsal Siti Hinggil (front only), Gedung Agung (front only), the Gapura Agung gate of Taman Sari (no photo).
The platform hall way/683479758 of the station stays a generated building.

Photos (Wikimedia Commons, for measurement only, not committed; 16 MB, generic client name):

| File | Author | Licence |
|---|---|---|
| Jogja - Tugu Monument (2025) - img 01.jpg | Chainwit. | CC BY 4.0 |
| Jogja - Tugu Monument (2025) - img 03.jpg | Chainwit. | CC BY 4.0 |
| Tugu Jogja.jpg | Zen Artwork | CC BY-SA 4.0 |
| Bangsal Pagelaran of the Kraton of Yogyakarta.jpg | xiquinhosilva | CC BY 2.0 |
| Kraton Yogyakarta Pagelaran.jpg | Gunawan Kartapranata | CC BY-SA 3.0 |
| Kraton of Yogyakarta 02.jpg | Christophe95 | CC BY-SA 4.0 |
| Kraton of Yogyakarta 2017-08-01 (1).jpg | Panina Manina | CC BY-SA 4.0 |
| Central area (Umbul Pasiraman) of Taman Sari Jogja (2025) - img 01.jpg | Chainwit. | CC BY 4.0 |
| Central area (Umbul Pasiraman) of Taman Sari Jogja (2025) - img 02.jpg | Chainwit. | CC BY 4.0 |
| Central area (Umbul Pasiraman) of Taman Sari Jogja (2025) - img 05.jpg | Chainwit. | CC BY 4.0 |
| Bagian Dalam Benteng Vredeburg.jpg | Fhikri Latifi | CC0 |
| Sudut Sisi Luar Benteng Vredeburg.jpg | Fhikri Latifi | CC0 |
| Gerbang Vredeburg.jpg | Fhikri Latifi | CC0 |
| Museum Benteng Vredeburg.jpg | PenaTulip | CC0 |
| Fort Vredeburg, Yogyakarta, Indonesia.JPG | Pras | CC BY-SA 3.0 |
| Gedung Pusat Universitas Gadjah Mada (2).jpg | Risanprasetyo/Febri Ady Prasetyo | CC BY-SA 4.0 |
| Gadjah Mada University Central Building.jpg | Perpustakaan Digital Budaya Indonesia File conversion Fandy Aprianto Rohman and Erlyndita Setyawardani | Public domain |
| Gedung Pusat (Rektorat) UGM.jpg | Lusia Komala Widiastuti | CC0 |
| Jogja - Mesjid Gedhe Kauman Karaton Ngayogyakarta Hadiningrat (2025) - img 13.jpg | Chainwit. | CC BY 4.0 |
| Jogja - Mesjid Gedhe Kauman Karaton Ngayogyakarta Hadiningrat (2025) - img 33.jpg | Chainwit. | CC BY 4.0 |
| Jogja - Mesjid Gedhe Kauman Karaton Ngayogyakarta Hadiningrat (2025) - img 25.jpg | Chainwit. | CC BY 4.0 |
| Stasiun Tugu 2020.jpg | Alqhaderi Aliffianiko | CC BY-SA 4.0 |
| Stasiun Tugu 2024.jpg | RaFaDa20631 | CC BY-SA 4.0 |
| Stasiun Tugu 2017.jpg | Alqhaderi Aliffianiko | CC BY-SA 4.0 |

### 35.1 Brief 147: three more models of Yogyakarta (2026-12-25)

`bangsal_kencana`, `bangsal_siti_hinggil` and the front of Gedung Agung are `composed` models. Wikimedia Commons has photos of one side only.
From the photos: the roof forms (a low skirt with a steep top; the green gable of Siti Hinggil; the columned front of Gedung Agung).
Assumed: every height, the post grids, the rear sides, and the choice of the OSM outline of Bangsal Kencana, which has no name in OSM.

### 35.2 Brief 159, part A: the Titik Nol corner, Pasar Prawirotaman, Gramedia Sudirman (2026-12-29)

All five are `composed` models. Plans are the OSM outlines (**OSM**). There is no orthophoto and no published height. Every height is a pixel ratio of a photo against an OSM width, a storey or a door (**photo**, about ±2 m; Pasar and Gramedia ±3 m).
The OSM tags `height` 25 and 30 at Titik Nol are not used. Google Open Buildings 2.5D (a cross-check only, biased low) gives BNI 11.6 m, Kantor Pos 9.9 m and Javasche Bank 10.9 m for the walls.
Owner pictures and screenshots are for measurement only. They are not in git. A screenshot of another person's model is weaker evidence than a photo; no geometry is copied.

| Entry | OSM outline | Plan | Heights (above the floor) | Evidence | Assumed |
|---|---|---|---|---|---|
| `bni_titik_nol` | relation/6264058 | four wings about the courtyard, corner pavilion with a cut corner, entrance tower, pilasters | wall 12.5, roof 16, tower 20 m | owner photo and one Commons photo, north and east faces | west and south faces, roofs behind the fronts, courtyard |
| `javasche_bank` | way/283720504 | two towers with domes, pediment bay, steep roof with three finials, rear block | wall 11.2, towers 15.9, domes 19.2, finials 19.6 m | one Commons front photo; four views of a CC BY model by aviena lovi (rear and sides) | rear windows, rear roof |
| `kantor_pos` | way/283720477 | north front with two pavilions, three arched windows, canopy; west verandas; wings | wall 10.5, roof 15.5, finials 16.6 m | two Commons photos (north, north-west) and one view of the square | east and south faces, the roof plan of the wings |
| `pasar_prawirotaman` | way/279488024 | west front: two corner towers, open galleries, gable; set-back hall | wall 14.5, towers 18.4, roof tops 21.2 and 22 m | owner pictures: one aerial and one street photo of the front | rear, side windows, the hall plan behind the front |
| `gramedia_sudirman` | way/120853117 | two tile skirts, ribbed panel, dormers, flat rear part | eave 10, top roof 19.2 m | six screenshots of a model by gattagrowy (no photo) | every height, the wall colour, the east-west orientation from the corner monument |

The Javasche Bank domes are copper brown, as in the two recent sunlit photos. The brief and the model by aviena lovi show grey.

Commons photos (`work/brief-159/photos/`, not committed):

| File | Author | Licence |
|---|---|---|
| Bank Indonesia Building, Yogyakarta.jpg | Ofsh | CC BY-SA 3.0 |
| Bank Indonesia di Daerah Istimewa Yogyakarta.jpg | Aldi Fauzan | CC BY-SA 4.0 |
| Gedung Bank Indonesia Jogja.jpg | Ayudamayanti | CC BY-SA 4.0 |
| Kantor Pos Besar Yogyakarta.jpg | Aqilla Rahmi | CC BY 4.0 |
| The Post Office building of Yogyakarta (2021).jpg | Sam Hidayat | CC BY-SA 4.0 |
| Yogyakarta 0 kilometer point area (2021).jpg | Sam Hidayat | CC BY-SA 4.0 |

### 35.3 Brief 159 part B: the campus, the gates of Taman Sari, the bastions and gates of the Kraton (2026-12-29)

All entries are `composed` parameter sets at the end of the landmarks file. The labels are published, photo, google-earth and assumed. The outlines in `landmark_outlines_159b.json` come from the OSM crop of the whole city. Pictures of the owner and Google Earth views are for measurement only and are not in git.

| Entry | OSM outline | Plan | Heights | Assumed |
|---|---|---|---|---|
| `grha_sabha_pramana` | way/119054315 (`axis_fold` 45: the roof axes are at 45 degrees to the long side of the outline) | podium on the outline; joglo of 73 x 64.5 m, porch on the south axis, two side pavilions (google-earth, OSM) | podium 4, eave 12.5, break 22, ridge 35, total 35.8 m. Photo: a camera fit on the owner's aerial photo gives eave 11 to 13 and ridge 33 to 36 m above the square (focal length 842 to 900 px, error 4 px). About +-15 %. A second camera fit, on the ground photo `gsp0` (widths of the porch eave and the main eave from the plan), gives a ridge of 34 m; 29 to 42 m over the tried focal lengths (900 to 1,120 px) and horizons. Open Buildings 2.5D has at most 23 m there and is not followed; for the minaret (69.5), the mosque (24.9), Pasar Prawirotaman (23.0) and Gramedia (19.0) its highest pixel agrees with the models | the rear and side walls, the column grid, the stairs, the pavilion heights |
| `masjid_kampus_ugm` | way/265567214 (suppresses the walks way/265567219 and way/265567220) | two tiers of tile roof; drum and cone at the centre of the OSM roof way/1084197567; portal to the east (photo, OSM) | eave 6, drum 14, cone 24.5, finial 26 m (photo, camera fit, +-15 %) | the rear and side walls, the height of the portal, the walks |
| `menara_masjid_kampus` | way/571860581 | octagonal foot, shaft with three ring balconies and a small top ring, gold tip | 70 m (photo). A camera fit on the owner's aerial photo, with five ground points from OSM and Google Earth, gives 66 to 77 m for a focal length of 264 to 640 px, and balconies at 16, 26 and 40 m. OSM says 60 m, Open Buildings 2.5D measures 57 m. Published claims of 70 to 99 m are not confirmed | the shaft radii, the arches of the foot |
| `gapura_agung` | way/610111222, the west side of the octagonal court; a footway with `tunnel` passes it | carved gable with stepped arches and wings, door open (photo) | 12 m (photo; the scale comes from the door and the stone jars, about +-20 %) | the west face (a plain mirror of the east face), the body between the faces |
| `taman_sari` (change) | unchanged | the east gate has its carved gable to the pool, and its roof runs back from the pool (photo) | gable 10.2 m (photo, +-20 %) | the west gate stays as it was |
| `pojok_beteng_lor`, `_kulon`, `_lor_wetan`, `_wetan` | way/273193684, 928792511, 1152817623, 1266063992 | white platform on the OSM ring with a parapet (google-earth, OSM) | platform 3.5 m, as the wall of part C (OSM maps the wall with height=3.5), parapet 4.3 m (assumed) | the whole elevation. No ground photo exists here. No turret |
| `plengkung_gading`, `plengkung_wijilan` | way/121643301, 529349093 | white block with one arched passage on the road (OSM) | block 3.5 m as the wall, parapet 4.3 m, passage 3.6 m wide and 3.1 m high (assumed) | the whole elevation and the arch. No photo exists here; the ramps of Gading are left out |

Commons photos (Wikimedia, fetched by the overseer of brief 159, for measurement only): `Gedung Grha Sabha Pramana (GSP).jpg` and `Gedung Grha Sabha Pramana di Universitas Gadjah Mada.jpg` (Risanprasetyo/Febri Ady Prasetyo, CC BY-SA 4.0); `After ied fitri praying @ UGM mosque Yogya` (JS Barry, CC BY 3.0); `Masjid Kampus UGM - panoramio.jpg` (Kurniawan Dwi, CC BY 3.0); `Masjid Kampus Universitas Gadjah Mada.jpg` (Siaparara, CC BY 4.0); `Masjid Kampus Universitas Gadjah Mada 2026 oleh Denas.jpg` (Rahmatdenas, CC BY 4.0); `Mosque of Gadjah Mada University - panoramio.jpg` (el legowo, CC BY-SA 3.0); `Eastern face of west gate, Taman Sari` (Crisco 1492, CC BY-SA 3.0); `Gedhong Gapura Hageng - Taman Sari Yogya (2025) - img 01.jpg` (Chainwit., CC BY 4.0); three Tropenmuseum photos of the same gate (Kassian Cephas and unknown, public domain and CC BY-SA 3.0).

### 35.4 Plan check against the BIG orthoimage (2026-12-29)

The plan of each of the 25 models was drawn over the image, with the local shift of the ground photo.

- **No change:** Vredeburg, Balairung, Grha Sabha Pramana, BNI, De Javasche Bank, Kantor Pos, Gedung Agung, the station, Masjid Gedhe, Pagelaran, Siti Hinggil, Gramedia, Tugu.
- **`plengkung_gading`, `plengkung_wijilan`:** rebuilt. The outer face has a gable of round lobes, the inner face of Gading a plain pediment with knobs (photos). The inner face of Wijilan is assumed equal to that of Gading. Gading has two ramps on the inner side and two partition walls (image). Terrace 4 m, parapet 5 to 5.4 m; the gable tops are photo ratios with a face of about 9 m (+-15 %).
- **`pojok_beteng_*`:** deck 3.7 m, parapet 5 m (published: about 5 m), and domed sentry boxes at the outer corners. The image shows the boxes of Lor and Kulon and one of Wetan. The other box of Wetan and both boxes of Lor Wetan are assumed. The form of the box is from a photo at Plengkung Gading.
- **`pojok_beteng_lor_wetan`** is not in the image: it was destroyed in 1812, and the reconstruction is newer than the image (press: 2020). The model stays.
- **`bangsal_kencana`:** the high roof stands over the west part, its ridge north to south; a low roof of its own covers the front (image). Heights as before (assumed).
- **`taman_sari`:** the two gate pavilions are about 7.5 m deep, not 3.6 m (image).
- **`masjid_kampus_ugm`, `menara_masjid_kampus`:** the model lies 3 to 6 m west of the image. The dome stands at the correct place on the roof. The paths of the ground photo meet the portal, so the models stay on the OSM position.
- **`gapura_agung`:** the model lies about 2 m west of the image, within the error of the shift. No change.
- **`pasar_prawirotaman`:** the image shows the market before it was rebuilt. No check is possible.

Commons photos (for measurement only): `Plengkung Gading.jpg` (CC BY-SA 4.0); `Plengkung Gading in Yogyakarta 1.jpg`, `2.jpg` (Christophe95, CC BY-SA 4.0); `Konservasi Plengkung Nirbaya Gading Kraton.jpg` (Candramawa99, CC BY 4.0); `Plengkung Wijilan 2024.jpg` (RaFaDa20631, CC BY-SA 4.0); `Wijilan 2.jpg` (Slleong, CC0).

## 36. Brief 141: Buzău (2026-12-25)

Method: as section 1. Both models are `composed` parameter sets. Heights are pixel ratios on photos against an OSM length, ±10 % for a main height and ±25 % for a small part. Nothing was measured on site. All floors are `centroid`.

| Model | Outline | Frame: `u` bearing, area m² | Height m | Triangles |
|---|---|---|---:|---:|
| `palatul_comunal` | `relation/2311501` | 63°, 2,168.3 | 41.0 | 2,238 |
| `adormirea_episcopie` | `way/181341820` | 79°, 469.0 | 27.0 | 1,449 |

### 36.1 Palatul Comunal

| Number | Value | Label |
|---|---|---|
| Plan: four ranges round a court, central pavilion on the front, north-west pavilion, round tower on the south-west corner | | measured, OSM; the walls of the court are from the inner ring |
| Scale of the front: central pavilion 17.8 m = 372 px of the front photo | 20.9 px/m | measured |
| Wing cornice 15 m, wing roofs to 17.6 m | | measured, front photo |
| Central pavilion: eave 18.8 m, pyramid roof to 30.7 m, dormer gable to 24.4 m, two spirelets to 26.2 m | | measured, front photo |
| Tower: octagon, balcony at 26 m, clock at 29 m, roof at 30.5 m, lantern at 36 m, top 41 m | | measured, front photo; the radius is from the photo and is smaller than the OSM circle |
| Arcade and loggia: 3 bays on each front wing, 8 bays on the west side | | counted roughly on two photos |
| Colours of 2026: white walls, pale yellow ground floor, grey roofs, dark red cornice | | from the photo of 2026 |
| Rear (north) facade and all facades of the court | | assumed: as the east side |
| Cresting, ornament, inscription, statues | | not modelled |

### 36.2 Biserica Adormirea Maicii Domnului (Episcopie)

The brief names "the cathedral of the bishopric". Two churches stand there. The new cathedral (`way/364133495`, with OSM parts) has photos from one side only, so it keeps its generated form. This model is the old church of the bishopric.

| Number | Value | Label |
|---|---|---|
| Plan: nave with side apses and an east apse | | measured, OSM |
| Brick walls 10.4 m in two registers of blind arches, wide eave, low hipped roof to 13.6 m | | in proportion from two photos; the scale is assumed from the 14 m width |
| Two towers over the west end (top of dome 24.6 m, cross 27 m), one larger tower over the nave | | positions and heights assumed from two photos, ±20 % |
| Number of blind arches, window positions, north side | | assumed |

### 36.3 Photos used (Wikimedia Commons, not committed)

| File | Licence |
|---|---|
| `Communal Palace Buzău front view.jpg`, `Communal Palace Buzău side view.jpg` | CC BY-SA 4.0 |
| `RO BZ Communal Palace tower corner.jpg`, `RO BZ Palat Comunal frontal straight cloudy.jpg` | CC BY 3.0 |
| `RO BZ Communal Palace 2026 3.jpg`, `RO BZ Communal Palace from Balcescu street 2015 07.jpg` | CC BY-SA 4.0 |
| `Primaria Buzau- perspectiva.jpg` | CC BY-SA 3.0 ro |
| `Bishopric complex Buzau Cathedral.jpg`, `Buzau Ansamblu episcopie.jpg`, `Ansamblu Episcopie Buzau- interior.jpg` | CC BY-SA 4.0 |
| `Catedrala episcopală Buzău.jpg` | CC BY-SA 3.0 ro |

## 37. Brief 145: Arad and Piatra-Neamț (2026-12-25)

Method: as section 1. All models are `composed` parameter sets. Heights are pixel ratios on photos against an OSM length, ±10 % for a main height and ±25 % for a small part. Nothing was measured on site, and no published height was used. All floors are `centroid`.

| Model | Outline | Frame: `u` bearing, area m² | Height m | Triangles |
|---|---|---|---:|---:|
| `palatul_administrativ` | `way/34129922` | 28°, 3,155.6 | 52.5 | 1,829 |
| `palatul_cultural` | `way/34216847` | 96°, 3,599.3 | 37.6 | 2,543 |
| `turnul_stefan` | `way/364305105` | 71°, 49.7 | 28.6 | 737 |
| `biserica_sf_ioan` | `way/363587789` | 93°, 280.6 | 22.6 | 946 |

### 37.1 Palatul Administrativ, Arad (town hall)

| Number | Value | Label |
|---|---|---|
| Plan: a U with a front range, two side wings, four corner pavilions, a rear central block | | OSM outline and the pinned orthophoto |
| Scale of the front: 70.5 m (OSM) = 1,145 px | 16.2 px/m | photo |
| Ground-floor cornice 6.5 m, wing cornice 14.8 m, red roofs to 18.2 m | | photo |
| Corner pavilions: walls 16.2 m, grey mansard to 20.2 m, finial 23 m | | photo |
| Central block: eave 21 m, pediment apex 25 m; front projection with three arches on two levels | | photo |
| Tower: square, about 6.6 m wide, balcony at 33 m, clock at 39 m, top stage to 45 m, roof to 48 m, finial 52.5 m | | photo, with about 5 % added for the set-back from the facade; ±10 % |
| Number and size of the windows of the front | | counted on the photos |
| Rear facades and court facades | | assumed: as the sides |
| Ornament, statues, flags | | not modelled |

### 37.2 Palatul Cultural, Arad

| Number | Value | Label |
|---|---|---|
| Plan: portico to north-west, tall central block, hall behind it, ranges round two courts | | OSM outline and the pinned orthophoto; the court walls are read from the photo from above, ±3 m |
| Portico: six columns, about 18 m wide, columns to 12.8 m, entablature 15.5 m, pediment apex 20.3 m | | photo (front), scale from the OSM front line |
| Central block: walls 25.6 m, four corner piers 28.9 m, pyramid roof to 32.6 m, lantern to 37.6 m | | photo, ±10 % |
| Side wings 12.9 m, two turrets 20.8 m | | photo, ±15 % |
| Hall and library ranges: eaves 11 to 14 m | | assumed from the photos of the front |
| Windows of the library ranges | | assumed rhythm |
| Relief, statues, inscription | | not modelled |

### 37.3 Turnul lui Ștefan, Piatra-Neamț

| Number | Value | Label |
|---|---|---|
| Plan: octagon about 8 m across | | OSM outline (a circle of 49.7 m²); the eight sides are from the photos |
| Scale: 8 m = 325 px | 40 px/m | photo |
| Ledge 9 m, balcony 18 m, clock stage to 21.5 m, cone to 27 m, cross 28.6 m | | photo, with about 10 % added for the view from below; ±15 % |
| Stair on the south face to a door at 4.8 m | | photo; the face is inferred from the place of the church in one photo |
| Windows, clocks | | photo; their faces are assumed |

### 37.4 Biserica Domnească Sfântul Ioan, Piatra-Neamț

| Number | Value | Label |
|---|---|---|
| Plan 25.4 by 11.7 m with a round east end | | OSM outline |
| Walls 12.4 m, steep hipped roof to 20.8 m, two crosses to 22.6 m | | photo (one side view, scale from the OSM length), ±15 % |
| Two rows of white blind niches, two brick bands, two chimneys, buttresses | | photo; their count follows the wall length, not the real count |
| Windows: two on each long side, one small one, the west door | | photo of one side; the other side is assumed |
| Glazed ceramic discs, stone tracery | | not modelled |

### 37.5 Photos used (Wikimedia Commons, not committed)

| File | Licence |
|---|---|
| `Arad, Romania - Administrative Palace (2023).jpg`, `Palatul Administrativ din Arad (2023).jpg` | CC BY-SA 4.0 |
| `Arad - Palatul Cenad & Palatul Administrativ (2023) - img 02.jpg` | CC BY 4.0 |
| `Arad Rathaus 3689.jpg` | CC BY-SA 3.0 de |
| `Arad town hall square.JPG` | CC BY-SA 2.5 |
| `Arad 2023 - Palatul Cultural din Arad - 01.jpg`, `- 04.jpg`, `Palace of Culture in Arad (1).jpg` | CC BY 4.0 |
| `Turn clopotniţă , Piatra Neamţ 1499.jpg`, `Turn clopotniță (4).JPG` | CC BY-SA 3.0 ro |
| `Curtea Domneasca - Turnul lui Stefan.JPG`, `Piatra Neamt- Biserica lui Stefan cel Mare.jpg` | CC BY-SA 4.0 |
| `Biserica Domneasca 1.JPG`, `Biserica Domneasca 3.JPG`, `Biserica Domneasca 7.JPG` | CC BY-SA 3.0 ro |
| `BisericaDinPiatraNeamtmartie2010.JPG` | CC BY-SA 3.0 |

## 38. Brief 149: Curtea de Argeș and Bistrița (2026-12-25)

Method: as section 1. All models are `composed` parameter sets. Plans are the OSM outlines. No published measure was used: each height is a pixel ratio on a photo against an OSM length, ±10 % for a main height and ±25 % for a small part. Nothing was measured on site. All floors are `centroid`.

| Model | Outline | Frame: angle from east, area m² | Height m | Triangles |
|---|---|---|---:|---:|
| `manastirea_arges` | `way/167051371` | 2.8°, 419.5 | 29.8 | 4,904 |
| `biserica_domneasca_arges` | `way/238305251` | −5.8°, 398.3 | 27.0 | 1,972 |
| `biserica_evanghelica_bistrita` | `way/344407710`, frame from `way/1206468186` | 12.9°, 1,709.5 | 75.0 | 2,754 |
| `turnul_dogarilor` | `way/1232018441` | 42.5°, 35.0 | 15.5 | 232 |

### 38.1 Mănăstirea Curtea de Argeș (Adormirea Maicii Domnului)

| Number | Value | Label |
|---|---|---|
| Plan: wide pronaos, narrower naos with two side apses and an east apse, stair and porch at the west | | measured, OSM |
| Four towers: two on square bases on the axis, two small twisted ones on the west corners | | photos of the west and of one side |
| Wall cornice 13 m; scale 42.7 px/m at the front from the 15.9 m width | | measured, front photo |
| Naos tower: base 7.4 m, drum radius 3.0 m, top of cross 29.8 m; pronaos tower: 27.6 m | | measured, two photos, ±10 % |
| Twisted towers: drum radius 2.0 m, top 23.6 m; ribs turn 90° and rise towards the other tower | | radius and height from the front photo; the turn angle is assumed |
| Number of ribs (7), blind arches, panels, rosettes | | assumed; the stone carving is not modelled |
| North side and east end | | assumed: as the photographed side |
| Colours: beige stone, lead-grey domes | | from the photos |

### 38.2 Biserica Domnească Sfântul Nicolae

| Number | Value | Label |
|---|---|---|
| Plan: square body with a central apse | | measured, OSM |
| Corner bays 8.8 m, cross arms 11.6 m with round gables, central apse 11.4 m | | measured, two photos, ±10 % |
| Drum radius 3.45 m, eave 20.6 m, dome to 25.5 m, cross to 27 m | | measured, east photo, ±15 % (perspective correction assumed) |
| Stripes of brick and stone: one pair each 1.15 m | | from the photos; the spacing is assumed |
| Windows, west door, buttresses | | positions read by eye from two photos |

### 38.3 Biserica Evanghelică, Bistrița

| Number | Value | Label |
|---|---|---|
| Plan: hall nave, west bay, rounded east end, tower at the north-west corner; 12 × 12 m tower | | OSM outline and `building:part` ways |
| Top of the tower 75 m | | OSM `height`, equal to the figure in the brief; no published source was read. The photo proportions agree within about ±10 % |
| Nave ridge 35 m | | OSM `height` of the part, not checked |
| East end 29.5 m (OSM part: 29 m), eave 20 m | | eave measured on photos, ±15 % |
| Tower: frieze 27 m, balcony 37 m, clock stage to 50 m, corner turrets to 62.6 m | | measured, three photos, ±10 to 15 % |
| Stepped west gable, seven buttress bays, lancet windows | | from two photos of 1940 and 2007; the count and the positions are assumed |
| South side, east end | | assumed |
| Colours: sandstone tower, white walls, red tiles, grey spire | | photos of before the fire of 2008 and OSM `roof:colour`; the state after the restoration was not seen in a photo |

The parts `way/1206468186`, `way/1206468187` and `way/1206468188` and the outline are suppressed.

### 38.4 Turnul Dogarilor

| Number | Value | Label |
|---|---|---|
| Plan 5.9 × 5.9 m | | OSM |
| Eave 11.2 m, hipped roof to 14.6 m, vanes to 15.5 m | | measured, three photos, ±15 % |
| Four niches, loopholes, three small windows; gate on the north-east face | | from the photos; the back of the gate face is assumed |
| Town wall beside it (`way/1232018442`, 19 m): 7 m high, 1.4 m thick | | assumed; the wooden gallery is not modelled |

The Șirul Sugălete arcades came with brief 150 (section 39.3).

### 38.9 Photos used (Wikimedia Commons, not committed)

| File | Licence |
|---|---|
| `Biserica Episcopală Adormirea Maicii Domnului, Curtea de Arges, Frontal.jpg`, `…, Lateral.jpg` | CC BY-SA 3.0 ro |
| `Biserica Domneasca, Curtea de Arges.jpg` | CC BY-SA 3.0 ro |
| `Biserica „Sf. Nicolae” - Domnesc (2).jpg` (interior, not used) | CC BY-SA 4.0 |
| `Curtea de Arges.E.jpg` | CC BY 2.5 |
| `Biserica Evanghelica - Bistrita (1).jpg`, `… (2).jpg` | CC BY 2.0 |
| `BN-II-m-A-01450 - Bistrita.jpg` (scaffold only, not used) | CC BY 2.0 |
| `Beszterce evangélikus temploma 2007-ben.jpg`, `Beszterce 1940, Evangélikus templom. Fortepan 76942.jpg` | CC BY-SA 3.0 |
| `RO BN Bistrita Coopers Tower.jpg`, `Turnul Dogarilor 1.jpg`, `Turnul Dogarilor 2.jpg` | CC BY-SA 4.0 |

## 39. Brief 150: faults of the new towns (2026-12-25 and 26)

Method: as section 1. `composed` parameter sets. No published height was used. Nothing was measured on site.

| Model | Outline | Frame: `u` bearing, area m² | Height m | Triangles |
|---|---|---|---:|---:|
| `biserica_rosie` | `way/34209913` | 116°, 461.4 | 53.6 | 1,698 |
| `catedrala_treimii` | `way/44299189` | 42°, 1,738.5 | 51.2 | 4,167 |
| `sirul_sugalete_1` to `_5` | `way/518244255`, `way/976005137` to `…140` | 139° to 142°, — | 4.55 | 126 to 186 each |

### 39.1 Biserica Roșie, Arad (Lutheran)

| Number | Value | Label |
|---|---|---|
| Plan: tower at the west front, nave, two transept arms with half-octagon ends, a polygonal apse, two stair turrets | | OSM outline and photos |
| Tower 7.1 m square, belfry to 35 m, clock gables to 41.6 m, spire to 52 m, cross 53.6 m | | one photo from the street with an estimated camera tilt, ±10 to 15 % |
| Nave eave 14 m, ridge 22 m, transept roof apex 21.6 m, turrets 28.4 m, apse eave 12 m | | the same photo, ±15 % |
| South turret and south side | | assumed: as the north side |
| Brick tracery, ornament | | not modelled |

### 39.2 Catedrala Sfânta Treime, Arad

| Number | Value | Label |
|---|---|---|
| Plan: porch front with two domed towers, nave, two transept apses, a rear apse, a central dome | | OSM outline, the pinned orthophoto and photos |
| Front 27 m wide (OSM) = 793 px | 29 px/m | photo |
| Front towers: dome base 28 m, dome to 33 m, cross about 36 m | | photo, ±10 % |
| Central drum and dome to 46 m, cross 51.2 m, diameter 18 m | | side photo and orthophoto, ±15 % |
| Transept and rear apses: walls 16 m, half domes to 22 to 23 m | | photo, ±20 % |
| Both transept apses; the south one passes the OSM outline by about 2 m | | assumed: the church is symmetric |
| Small dome behind the front, window counts, mosaics (flat colour) | | assumed or simplified |

### 39.3 Șirul Sugălete, Bistrița (light arcade)

Each entry has `suppress: []` and `area_outline: true`. It adds a ground floor in front of the house and replaces nothing. The house keeps its walls and roof.

| Number | Value | Label |
|---|---|---|
| Which outlines: the five of the front line between the Piața Centrală houses 13 and 24 (LMI `BN-II-a-A-01459`) | | LMI addresses and approximate points; the OSM outlines carry no house numbers. The south-west end is uncertain by one house |
| Plate 4.3 m high, 0.3 m before the wall; cornice to 4.55 m; piers 0.8 m wide | | photo (two front views), ±20 % |
| One round arch for each 4.4 m of front, painted as a dark opening with a stone surround | | photo; the real arches differ in width and some are pointed |
| The passage behind the arches | | not modelled: the arches are painted |

### 39.4 Curtea de Argeș: two reviewed heights (no model)

`towns/curtea-de-arges/overrides/heights.json`: Palatul Episcopal 10.5 m eave, 14.5 m ridge; Seminarul Teologic 7 m and 10.5 m; both with a hipped roof. Each note names its evidence. Both values are estimates (±2.5 m).

### 39.5 Photos used (Wikimedia Commons, not committed)

| File | Licence |
|---|---|
| `Arad 2023 - Rote Kirche (Biserica Roșie din Arad) - 01.jpg`, `- 03.jpg` | CC BY 4.0 |
| `Biserica Evanghelica Luterana -Arad.JPG` | CC BY-SA 3.0 ro |
| `Red church 1, western Romania.jpg`, `Red church 2 , western Romania.jpg` | CC BY-SA 4.0 |
| `Holy Trinity Cathedral - Arad.jpg`, `… - 3.jpg`, `Orthodox Cathedral in Arad (29559604473).jpg` | CC BY-SA 2.0 |
| `Arad 2023 - Catedrala Sfânta Treime din Arad 01.jpg`, `04.jpg` | CC BY 4.0 |
| `Arad Orthodoxe Kathedrale 4017.jpg` | CC BY-SA 3.0 de |
| `RO Bistrita Ansamblul urban „Șirul Sugălete” (1), (3), (6), (7), (10).jpg` | CC BY-SA 4.0 |
| `Ansamblul urban Sugălete Bistrița.JPG` | CC BY-SA 3.0 ro |
| `Palat Episcopal AG-II-m-A-13628.03.jpg` and three more of its set, `Palat Episcopal.jpg`, `Curte spre palat.jpg`, five park views of the monastery | CC BY-SA 4.0 |

## 40. Brief 155: Baia Mare and Miercurea Ciuc (2026-12-27)

Method: as section 1. All models are `composed` parameter sets. Plans are the OSM outlines of the pinned extract (Geofabrik 2026-12-10).
No published measure was used. Each height is a pixel ratio on a photo against an OSM length: about ±10 % for a main height and ±25 % for a small part.
Nothing was measured on site. All floors are `centroid`.

| Model | Outline | Frame: angle from east, area m² | Height m | Triangles |
|---|---|---|---:|---:|
| `biserica_sfanta_treime_bm` | `way/467723691` | −71.96°, 1,041.7 | 39.2 | 1,678 |
| `palatul_justitiei_mc` | `relation/17087218` | −85.44°, 2,629.9 | 24.2 | 3,420 |
| `primaria_mc` | `relation/16017083` | −73.68°, 3,606.1 | 24.5 | 3,702 |

### 40.1 Baia Mare, Biserica Sfânta Treime (the former Jesuit church)

| Number | Value | Label |
|---|---|---|
| Plan: front 28 m, nave 27 m long, narrower chancel 15 m, a low annex | | measured, OSM |
| Front to the north-north-west with two towers | | OSM outline, the orthophoto and the photos |
| Cornices of the front 14 m and 18.5 m, tower walls to 27.4 m | | measured, two photos, ±10 % |
| Top of the crosses 39.2 m | | measured, two photos, ±10 % |
| Tower width 8.2 m; dome radius 3.3 m | | measured, front photo |
| Central gable to 26.6 m, nave eave 13.5 m, ridge 21.8 m | | eave from one side photo; the ridge is assumed |
| East side: two rows of windows, plain yellow wall | | one photo |
| West side and the south end, the chancel windows | | assumed: as the east side |
| Grey nave roof | | orthophoto |
| Statues, portal, pilasters | | from the photos; simplified |

### 40.2 Miercurea Ciuc, Palatul Justiției (Igazságügyi Palota)

| Number | Value | Label |
|---|---|---|
| Plan with three courtyards | | measured, OSM |
| Main front to the east: centre, two risalits with curved gables, two wings, two corner pavilions with a chamfer and a turret | | photos of the front, one corner and 1907 |
| Eave 15 m; ground floor cornice 6.2 m; mansard top 20.4 m; turret finials 24.2 m | | measured on the front photo, ±10 % (OSM `height` is 20) |
| Section widths: centre 14 m, risalits 6 m, wings 9 m, pavilions 6.5 m and the chamfer | | read from the front photo, ±15 % |
| The front edge of the outline is cut back to one line at the centre | | choice: the OSM edge is 1 to 1.5 m before the wall of the photos |
| North, west and south fronts: three rows of plain windows | | assumed; one photo shows a part of one short side |
| Roofs behind the front, chimneys, courtyards | | assumed from the orthophoto; simplified |
| The sign with the name, the stucco | | not modelled |

### 40.3 Miercurea Ciuc, Primăria (town hall, Városháza)

| Number | Value | Label |
|---|---|---|
| Plan with two courtyards | | measured, OSM |
| Main front to the west: centre with pediment and dome, two wings with grey stone strips, two corner pavilions | | four photos |
| Wing eave 11 m, attic 15.8 m, pediment 19.6 m, finials 24.5 m | | measured on the winter front photo with the 17 m centre, ±10 % |
| Pavilions: eight-sided drum, dome to 18 m, temple front on the chamfer | | two photos; radius 6.3 m assumed |
| East, north and south fronts: two rows of plain windows | | assumed |
| The clock in the pediment (in the photos a medallion) | | simplified |

The four `building:part` ways (`way/1184789748`, `way/1254327731`, `way/1254327732`, `way/1254327734`) and the outline are suppressed.

The town has `terrain.flatten: true`, with `flatten_also` for both outlines (`terrain.md` section 13). Measured: the ground rose 1.8 m and
1.4 m under the two buildings; after the change 0.1 m and 0.3 m. The level floor over the lowest outline point fell from 4.2 m to 2.1 m
(Palace of Justice) and from 5.0 m to 2.6 m (town hall). The rest is the slope of the terrain model.

### 40.4 Candidates that were not modelled

| Candidate | Reason |
|---|---|
| Baia Mare, Bastionul Măcelarilor (`way/1079975750`) | All five photos show the same side, from the courtyard. |
| Baia Mare, Catedrala Ortodoxă Sfânta Treime (`way/443642540`) | No photo found (one category search and one text search). |
| Baia Mare, Casa Iancu de Hunedoara | No OSM outline with that name. |
| Miercurea Ciuc, Biserica Mileniului (`way/224539481`) | The free photos show only the inside. |
| Miercurea Ciuc, Sfântul Augustin (`way/217349329`) | No photo found. |

### 40.9 Photos used (Wikimedia Commons, not committed)

| File | Licence |
|---|---|
| `Biserica romano-catolică "Sfânta Treime".jpg` | CC BY-SA 3.0 ro |
| `Nagybánya, Szentháromság-templom 03.jpg` (inscription only) | CC BY-SA 3.0 |
| `Nagybánya, jezsuita templom 2025 01.jpg`, `… 05.jpg`, `… 14.jpg` | CC BY-SA 4.0 |
| Five pictures of Bastionul Măcelarilor (not used for a model) | CC BY-SA 3.0, 3.0 ro, 4.0 |
| Four pictures of the Makovecz church (inside; not used) | public domain, CC BY-SA 3.0 |
| `Csíkszereda 1907, Igazságügyi Palota. Fortepan 86584.jpg` | public domain |
| `Igazságűgyi palota 2014.JPG`, `Miercurea Ciuc Tribunalul.JPG` | CC BY-SA 3.0, 3.0 ro |
| `Justice Palace Csíkszereda.JPG`, `Törvényszék.JPG` | CC BY 3.0 |
| `Csíkszereda Mayor office.jpg`, `Városháza.JPG` | CC BY 3.0 |
| `Miercurea Ciuc Primaria.JPG` | CC BY-SA 3.0 ro |
| `Primăria Miercurea Ciuc, Mai 1996.jpg` | CC BY-SA 2.0 |

## 41. Brief 156: Suceava and Târgu Mureș (2026-12-27)

Method: as section 1. All models are `composed` parameter sets. Plans are the OSM outlines. No published measure was used. In Suceava each height is a pixel ratio on a photo, ±10 % for a main height and ±25 % for a small part. In Târgu Mureș the main heights are the OSM `building:part` heights, checked by eye against the photos. Nothing was measured on site. All floors are `centroid`.

| Model | Outline | Frame: angle from east, area m² | Height m | Triangles |
|---|---|---|---:|---:|
| `biserica_sf_gheorghe_suceava` | `way/31591973` | −2.1°, 594.5 | 34.0 | 4,067 |
| `palatul_administrativ_suceava` | `way/544832442` | 64.4°, 2,050.0 | 36.8 | 3,648 |
| `catedrala_inaltarea_tm` | `way/31530870` | 15.2°, 1,192.4 | 46.0 | 4,955 |
| `prefectura_tm` | `relation/1128670` | −31.8°, 2,343.2 | 67.0 | 3,501 |

### 41.1 Biserica Sfântul Gheorghe, Mănăstirea Sf. Ioan cel Nou, Suceava

| Number | Value | Label |
|---|---|---|
| Plan: long nave, two side apses, round east apse, porch on the north side near the west end. The church axis is turned 5° against the frame | | measured, OSM; the sides of the porch are read from the photos |
| Scale of the south side: buttress to buttress 10.6 m (OSM) = 395 px | 37 px/m | photo |
| Wall 12.6 m, roof ridges 19.4 m and 18.6 m, flared hipped roofs | | photo, ±10 % |
| Tower over the naos: two stepped bases, octagonal drum to 24 m, flared cone, cross to 34 m | | photo, ±10 % |
| Porch: walls 5.3 m, roof to 9.6 m | | photo, ±15 % |
| Glazed tiles: zigzag band and a row of lozenges, in yellow, blue, green and white | | photo; the pattern is simplified, its count is assumed |
| Blind arches in two rows under the eaves; tall blind arches on the apses; stepped buttresses | | photo; the counts follow the wall length |
| East end | | assumed: no photo shows it from the front |
| Wall paintings | | not modelled (one row is coloured) |

### 41.2 Palatul Administrativ, Suceava

| Number | Value | Label |
|---|---|---|
| Plan: four wings round a court; the front faces east-south-east | | OSM outline (no holes); the court and the wing width (12 m) are read from the pinned orthophoto, ±2 m |
| Eave 16 m, roof ridge 21 m | | photo, ±10 % |
| Tower on the front: 5.6 m square, balcony 23 m, clocks 26 m, spire to 36.8 m | | photo, two views, about 8 % added for the view from below; ±10 % |
| Gable pavilion at the north end of the front, apex 24 m; corner turret with an oriel at the south end, 24.8 m | | photo, ±15 % |
| Front: window bays, the large window of the pavilion, portal and balcony | | counted on the photos |
| South and north sides | windows in bays of 3.6 to 3.8 m | photo (south and north seen obliquely); the count is assumed |
| Back and court fronts | | assumed: as the sides |
| Colours: white walls, cream ground floor, orange tiles (the state of 2026) | | photo |

### 41.3 Catedrala Înălțarea Domnului, Târgu Mureș

| Number | Value | Label |
|---|---|---|
| Plan: a cross whose arms lie at 45° to the street grid; four towers between the arms; the entrance arm points south-west | | OSM outline and `building:part` ways |
| Barrel roofs on 13.7 m arms, from 20 m to 27 m, with an arched front | | OSM part heights; photo |
| Towers: 6.7 m square to 23 m, octagonal belfry to 27 m, dome to 32 m, cross 34.2 m | | photo; OSM gives 28.5 m for the dome |
| Central drum to 33 m, dome to 38.5 m, lantern to 43.6 m, cross 46 m | | OSM part heights (drum, dome, lantern); cross and lantern from the photo |
| Apses with half domes on three arms; porch with three arches on the entrance arm | | photo of two sides; the porch is assumed (no photo shows it clearly) |
| Windows | | photo; their places on the hidden faces repeat the seen faces |

### 41.4 Palatul Prefecturii (the former town hall), Târgu Mureș

| Number | Value | Label |
|---|---|---|
| Plan: front block to the east-south-east, back wings round a court, two side pavilions, a tower at the north-east corner, a corner pavilion at the south-east | | OSM outline and `building:part` ways |
| Back eaves 13.5 m, front eave 17 m, ridge 22.6 m, central pavilion to 28.4 m and finial 33 m | | OSM part heights; finial from the photo |
| Tower: 8.1 m square, gallery 37 to 40 m, two tiled pyramid roofs to 60 m, spire to 67 m | | OSM part heights; the form from two photos |
| Glazed tiles: green below, orange above, white and yellow lozenges | | photo; simplified |
| Front: three great windows, curved gable, porch with balcony, three gabled dormers on each wing, brick ground floor | | photos of the front |
| Side fronts with the pavilion of 1907 (scrolled gable, two small turrets, bay) | | one photo of one side; the other side repeats it (assumed) |
| Back front and court | | assumed |

`Palatul Culturii` stays as before. OSM gives no Hungarian name (`name:hu`) for the cathedral or the Prefecture, so both names are Romanian only.

### 41.5 Not chosen

Biserica Mirăuți (photos exist; the church of the monastery is named first), Catedrala Sucevei, Biserica Reformată din Cetate and Biserica Sfântul Ioan Botezătorul (not examined in this brief: the request limit for Târgu Mureș was reached; brief 138 found one side only of the Reformed church).

### 41.9 Photos used (Wikimedia Commons, not committed)

| File | Licence |
|---|---|
| `Biserica „Sf. Gheorghe” Suczawa SM.jpg`, `RO SV Mănăstirea Sfântul Ioan cel Nou.JPG` | CC BY-SA 4.0 |
| `Mănăstirea Sfântul Ioan cel Nou.jpg`, `…Nou1.jpg`, `…Nou24.jpg`, `…Nou36.jpg` | CC BY 3.0 |
| `Palatul Administrativ din Suceava.jpg` | CC BY 3.0 |
| `Palatul Administrativ din Suceava (1).jpg`, `… (5).jpg`, `The Administrative Palace of Suceava, Bukovina, Romania (2026).jpg` | CC0 |
| `Palatul Administrativ din Suceava18.jpg` | CC BY-SA 4.0 |
| `Mennybemenetel székesegyház Marosvásárhely.jpg` | CC BY 4.0 |
| `Tg.Mures Str. Revolutiei.jpg`, `Tg.Mures Fosta Primarie (1).jpg`, `Tg.Mures Prefectura (1).JPG`, `Palatul Administrativ din Târgu Mureș 01.jpg` | CC BY-SA 3.0 ro |
| `Catedrala ortodoxaTM1.jpg` (interior, not used) | public domain |
| `Center of Targu Mures (1).jpg` (shows another building, not used) | CC BY-SA 4.0 |
