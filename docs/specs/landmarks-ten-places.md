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
