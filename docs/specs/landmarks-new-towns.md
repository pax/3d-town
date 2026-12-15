# Spec — Landmarks of the five new towns (brief 30)

Brief 30, 2026-12-15. Author: Opus. Reader: a Sonnet agent that builds what is written, and the owner.

This file has two parts. Part 1 is an evidence survey of 55 candidates: the 50 of report 23, the Genoese Lighthouse, two candidates outside their scenes, and Bastionul Graft and Cetățuia in Brașov. Part 2 gives full specs only for the candidates that the evidence supports: four landmarks. It uses the common rules of `landmarks.md` §1 and §7 and the format of `landmarks-sighisoara.md`. One new primitive (`ngon`) is defined in §5.3.

Labels in all tables: **published** (a source states it), **measured** (I measured it on OSM or on a photo; the method and the error are given), **OSM** (an OSM tag, not checked), **assumed** (my choice).

# Part 1 — Evidence survey

## 1. Evidence and method

### 1.1 Data

- OSM: extracts of the pinned `romania-latest.osm.pbf` (sha256 `09719ad0…`, 2026-12-10), 3 × 3 km boxes around each town centre, made with `osmium extract`. Copies: `/Volumes/geana/NAS-devbox/3d-cities/work/specs-30/<town>-3km.osm.pbf`. Projection pyproj EPSG:4326 → EPSG:3844. Origins: the centres of `towns/<id>/town.yaml`.
- Releases: `viewer/public/towns/<id>/buildings.json` of the main checkout (read only). The survey gives the release height and method for each candidate.
- Scene size: all five towns have `size_m: 1500`, so a landmark is inside when |east| and |north| of its centroid are ≤ 750 m.
- Published dimensions: Romanian, English, German and Hungarian Wikipedia (wikitext, fetched 2026-12-15, CC BY-SA 4.0), Wikidata (height P2048), official pages where the wikis cite none.
- Wikidata P2048 (height) exists for only one candidate: Q1261597, Timișoara Orthodox Cathedral, 96 m.
- Photos: Wikimedia Commons only. No Google source and no street-level imagery service.

### 1.2 Photo method

As `landmarks.md` §5 and §7.1. I take the scale from a length in the photo plane that OSM or a source gives (a front width, a dome diameter, a cross). I read heights from the ground row up. When a part stands behind the front plane, I correct the scale with the distance ratio. When the camera looks up, verticals converge, and the upper parts look too short. I say so where it happens.

Validation: on the Timișoara Dom, photo DO1 gives 35.3 m to the cross. Two Wikipedias publish 35.5 m. So the method holds within about 1 m on a near-frontal photo.

Photo values are rough: about ±10 %, unless a row says otherwise.

### 1.3 Heritage scans

- The heritage institute (INP, account `cimec` on Sketchfab) has **no scan** of any candidate in the five towns. It has only county objects (for example Haller Castle in Coplean, Cluj County; a church in Ceplenița, Iași County).
- Other Sketchfab models exist (Iași Metropolitan Cathedral, Timișoara Orthodox Cathedral, Constanța Casino, Constanța cathedral, a façade of Sfântul Mihail). None has a free licence. I did not use them.
- Brașov: INP scans of Bastionul Graft and Cetățuia exist, CC BY 4.0 (§2, rows 54 and 55). I did not download them.

### 1.4 Rating

- **adequate**: a height from a source (or a scan), and photos from two sides that I viewed.
- **partial**: a published height or 20 or more Commons files, but not both conditions of "adequate"; or sources that disagree by more than 10 %.
- **poor**: no published height and fewer than 20 Commons files.

The rating is about the evidence, not about the value of the building.

## 2. Survey table

Columns: OSM = vertices, parts, tags that matter, release height (method). Commons = files in the main category; "viewed" names the photos I measured (§9). Scan: "none" means none found (§1.3).

| # | Town | Candidate | OSM outline and release | Published dimensions (source) | Commons | Scan | Rating | What is missing, where it could come from |
|---|---|---|---|---|---|---|---|---|
| 1 | Cluj | Biserica Sf. Mihail | relation/12141980, 129 v., buttresses mapped, no parts, `height=25`; release 25.0 m (osm_height) | tower 76 m, 80 m with the 4 m cross; nave 50 × 24 m; choir 20 × 10 m (hu, en, de, ro) | 8 + 3 subcats; viewed MI1, MI2, plan MI3 | none (a fan model without licence) | **adequate** | specified in §6 |
| 2 | Cluj | Catedrala Mitropolitană | way/202370084, 49 v., no parts; release 21.3 m (EUBUCCO) | 64 m to the top of the big dome (ro, en, hu); dome 38 m (en) or 40 m (hu); dome diameter 15 m (ro, en) or 12 m (hu); 44 × 30 m | 33; viewed OC1, OC2, OC5 | none | **adequate** | specified in §7 |
| 3 | Cluj | Palatul Bánffy | relation/15427149, 20 v., 1 hole; release 28.6 m (EUBUCCO) | plan 66 × 48 m, yard 26 × 26 m (en, hu); no height | 35 | none | partial | a cornice and roof height: a frontal photo with the 66 m front as the scale |
| 4 | Cluj | Biserica Reformată (Ulița Lupilor) | way/242034017, 11 v.; release 20.2 m (EUBUCCO) | nave 34 × 15 m; vault 19 m (ro, hu); no tower or ridge height | 49 | none | partial | the ridge height: a side photo, scale from the 34 m nave |
| 5 | Cluj | Biserica Unitariană | way/207480864, 11 v.; release 16.1 m (EUBUCCO) | tower 48.5 m; 43 × 21 m; 15 m (ro infobox) | 18 | none | partial | a second source for 48.5 m; photos not viewed |
| 6 | Cluj | Biserica Franciscană | way/247586362, 9 v.; release 18.0 m (EUBUCCO) | tower 52.25 m (hu), 52 m (ro); choir 12.70 m high, nave inside 13.10 m (hu) | 62 | none | partial | photos not viewed; a good candidate for the next spec round |
| 7 | Cluj | Catedrala Greco-Catolică (Minoriți) | way/202393354, 65 v.; release 16.9 m (EUBUCCO) | 28 m (ro, en); tower 26 m (hu); cornice 10.10 m (ro) | 52 | none | partial | sources disagree (28 against 26 m); measure a frontal photo |
| 8 | Cluj | Turnul Pompierilor | way/315268292, 7 v.; release 11.1 m (EUBUCCO, tower) | none | 14 | none | poor | a height: the town museum or the tower's own information panel |
| 9 | Cluj | Primăria | relation/3765284, 2 holes; release 27.9 m (EUBUCCO) | none | 9 | none | poor | a height and photos |
| 10 | Cluj | Universitatea Babeș-Bolyai | relation/2721807, 1 hole; release 29.8 m (EUBUCCO) | none | 97 | none | partial | a height: the university's building history page |
| 11 | Constanța | Cazinoul | way/24786437, 23 v., `building:levels=1`; release 3.0 m (osm_levels) | none found (ro, en, de) | 193 | none (non-free fan models) | partial | **no height at all**; the town's restoration project documents (2020–2025) or a frontal photo with the 55 m sea front as scale |
| 12 | Constanța | Moscheea Carol I | way/272825919, 4 v.; release 13.1 m (EUBUCCO) | minaret 47 m (en, de); dome 25 m high, 8 m wide (en); hall 14 m square (ro) | 77; viewed MO1 … MO6 | none | partial | **conflict**: photo MO6 puts the crescent only 11.6 m above the dome top; 47 against 25 m needs 22 m; a measured section (the Muftiate or INP) |
| 13 | Constanța | Geamia Hunchiar | way/268853375, 4 v.; release 9.3 m (EUBUCCO) | minaret 24 m (en) | 33 | none | partial | a second source; photos not viewed |
| 14 | Constanța | Catedrala Sf. Petru și Pavel | way/162658059, 30 v.; release 14.9 m (EUBUCCO) | tower 35 m (ro, en) | 33; viewed PP1, PP2 | none | partial | **conflict**: photo PP1 (scale from the 34.1 m OSM length) gives 26.5 … 27.4 m; a measured drawing |
| 15 | Constanța | Muzeul de Istorie | way/24786295, 4 v.; release 15.5 m (EUBUCCO) | none | 0 (3 subcats) | none | poor | report 23 warns of a shared neighbour in its join; check the outline first |
| 16 | Constanța | Edificiul Roman cu Mozaic | way/272823081, 9 v.; release 15.5 m (EUBUCCO) | hall 100 × 20 m (ro); no height | 84 | none | partial | a low protective building on a terrace; 15.5 m is likely too high; a height from the museum |
| 17 | Constanța | Comandamentul Flotei | way/272982208, 20 v.; release 8.0 m (default) | none | none found | none | poor | a height and photos |
| 18 | Constanța | Banca Națională | way/272823079, 7 v.; release 15.2 m (EUBUCCO) | none | 2 | none | poor | a height and photos |
| 19 | Constanța | Sinagoga Mare | way/272841966, 6 v., `building:levels=2.5`; release 10.5 m (osm_levels) | none | 12 | none | poor | a ruin; a height and its present state |
| 20 | Constanța | Biserica Armenească | way/384059661, 8 v., `building:levels=2`, `roof:shape=hipped`; release 9.0 m | none | none found | none | poor | a height and photos |
| 21 | Constanța | Farul Genovez | way/233094996, 5.9 m²; release 15.0 m (default, tower) | about 8 m; square to 3.50 m, then octagonal (ro); 8 … 21 m (en, which says the sources differ) | 18 | none | partial | the published 8 m is in conflict with the default 15 m of the release; a 4-part model is easy once one height is confirmed |
| 22 | Iași | Catedrala Mitropolitană | way/203149116, 12 v., `height=30`; group of 5 with 4 round tower parts `height=52.9` | none found (ro, en, structurae, turism-iasi, the Doxologia PDF) | 74; viewed IA1, IA2 | none (a non-free model) | partial | the tower and dome heights: the archdiocese, or a photo measurement with the 56.6 m front as the scale |
| 23 | Iași | Teatrul Național | way/210661473, 27 v., `building:levels=3`; release 9.0 m (osm_levels) | none | 66 | none | partial | a height; 9 m is far too low |
| 24 | Iași | Primăria (Palatul Roznovanu) | way/210665367, `building:levels=2`, `roof:levels=1`; release 6.0 m | none | 28 | none | partial | a height |
| 25 | Iași | Biserica Sf. Spiridon | way/203082521, 12 v.; release 15.5 m (EUBUCCO) | none | 45 | none | partial | the bell tower height |
| 26 | Iași | Mănăstirea Trei Ierarhi | way/42251470, 6 v.; release 12.5 m (EUBUCCO) | none found | 118 | none | partial | the tower heights; many photos exist, so a photo spec is possible with the 33 m length as the scale |
| 27 | Iași | Biserica Armeană | way/203030855, 9 v.; release 14.6 m (EUBUCCO) | none | 147 | none | partial | a height |
| 28 | Iași | Catedrala Sf. Maria Regină | way/165812504, 18 v. (round); release 17.1 m (EUBUCCO, cone) | outer diameter 38 m; dome 24 m wide; cornice 12.8 m; base of the cross 26 m; top 36 m; cross 10 m (ro) | 20; viewed IQ1 … IQ4 | none | **adequate** | specified in §8 |
| 29 | Iași | Biblioteca Centrală Universitară | relation/399264, 2 holes, `building:levels=4`; release 12.0 m | none | 18 | none | poor | a height |
| 30 | Iași | Turnul Goliei | way/48994676, 7 v.; release 9.4 m (EUBUCCO, tower) | none found | 23 | none | partial | the tower height (about 30 m in popular texts, no citable source found) |
| 31 | Iași | Biserica Banu | way/48237814, 15 v.; release 15.6 m (EUBUCCO) | none | 19 | none | poor | a height |
| 32 | Timișoara | Domul (St George) | way/191194846, group of 9 parts: towers `height=40` pyramidal, nave 26 gabled, transept 22, apse 26, sacristies 12 | towers 35.5 m (en, de); 55 × 22 m; inside 16.9 m (de) | 126; viewed DO1, DO2 | none | **adequate** | specified in §9 |
| 33 | Timișoara | Catedrala Sârbă | way/193590680, group of 4 parts: towers `height=36` pyramidal | none found | 53 | none | partial | a published tower height; the OSM 36 m is not checked |
| 34 | Timișoara | Teatrul Național (Opera) | way/194401985, group of 13 parts, top 34 m (OSM) | stage 23 × 13 m (en); no height | 58 | none | partial | a published height for the OSM parts |
| 35 | Timișoara | Cazinoul Militar | relation/1404334, group of 4 parts, 6 … 20 m (OSM) | none | 19 | none | poor | a height |
| 36 | Timișoara | Primăria | way/194845432, `building:levels=5`, hipped; release 18.0 m | none | 10 | none | poor | a height |
| 37 | Timișoara | Palatul Baroc | way/193223062, `height=20`, `roof:height=6`, hipped; release 20.0 m | none | 38 | none | partial | the OSM height is plausible; a plain hipped block needs no landmark model |
| 38 | Timișoara | Palatul Dicasterial | relation/1404208, group of 8 parts, top 27 m (OSM) | grounds 23,500 m² (en, de) | 11 | none | poor | a height |
| 39 | Timișoara | Sinagoga din Cetate | way/193602657, group of 8 parts: two onion parts `height=30` | none | 35 | none | partial | a published height for the onion towers |
| 40 | Timișoara | Biserica Mizericordienilor | way/194655131, `roof:shape=gabled`; release 15.6 m (default) | none | 11 | none | poor | a height |
| 41 | Timișoara | Castelul Huniade | relation/58417, group of 10 parts, top 25 m (OSM) | none | 41 | none | partial | a published height |
| 42 | Ploiești | Palatul Culturii | relation/12044068, group of 2 (one part without height); release 26.9 m (EUBUCCO) | none found | 15 | none | poor | **no height**; the county museum or the architect's archive (Socolescu) |
| 43 | Ploiești | Halele Centrale | way/40666664, group of 2; release 27.0 m (EUBUCCO) | hall 50 m square at the ground (ro); no height | 28 | none | partial | the dome height |
| 44 | Ploiești | Catedrala Sf. Ioan Botezătorul | way/89249570, 20 v.; release 17.9 m (EUBUCCO) | bell tower 55 m; the two other towers 28 m (ro infobox) | none in the category; 8 found by search; viewed PL1, PL2, PL3 | none | partial | **conflict and one side only**: PL3 (frontal, 15.1 px/m from the 21.9 m OSM front) gives 48 m and 26.3 m; PL2 (tilted camera) gives 43 m; all photos show the front; a side photo and a second source |
| 45 | Ploiești | Muzeul de Artă | way/113512088, 25 v.; release 20.6 m (EUBUCCO) | none | 5 | none | poor | a height and photos |
| 46 | Ploiești | Muzeul Ceasului | way/917573151, 12 v.; release 15.8 m (EUBUCCO) | none | 15 | none | poor | a height |
| 47 | Ploiești | Liceul I.L. Caragiale | way/100307470, 29 v.; release 23.2 m (EUBUCCO) | none | 5 | none | poor | a height and photos |
| 48 | Ploiești | Gimnaziul Sf. Petru și Pavel | way/95640885, `building:levels=2`; release 9.0 m | none | 9 | none | poor | a height |
| 49 | Ploiești | Biserica Sf. Constantin și Elena | way/89249572, 35 v.; release 18.7 m (EUBUCCO) | none | 6 | none | poor | a height and photos |
| 50 | Ploiești | Sinagoga Beth Israel | way/244995753, 21 v.; release 15.7 m (EUBUCCO) | none | 3 | none | poor | a height and photos |
| 51 | Ploiești | Biserica Sf. Gheorghe Vechi | way/100304316, 18 v.; release 14.7 m (EUBUCCO) | none | 3 | none | poor | a height and photos |
| 52 | Iași | Palatul Culturii (outside the scene) | relation/399268, 162.6 × 76.0 m; tower part way/1126933586 `height=55`, hipped | tower 55 m (en) | 167 | none | partial | **outside the scene** (§3); photos not viewed; 55 m in OSM and en may be one source |
| 53 | Timișoara | Catedrala Mitropolitană Ortodoxă (outside the scene) | way/194450516, `height=6` (wrong); parts: central tower 75 m (cone from 50 m), spire top 80 m | 90.5 m to the tower top, 83.7 m height (ro); 96 m (Wikidata P2048); 63 × 32 m | 82 | none (a non-free model) | partial | **outside the scene** (§3); three published heights disagree (80 OSM, 90.5, 96) |
| 54 | Brașov | Bastionul Graft | way/270789372 (Q222415) | walls 4 m thick; no height | category not counted | **INP scan**: Sketchfab `48403030f2ca4efa8c09480f4c5c160f` (924,524 faces, CC BY 4.0); Commons STL "Bastionul Graft - Brașov - 48403030f2ca4efa8c09480f4c5c160f.stl" (46 MB) | partial | a height: measure the Commons STL in a build brief, scaled to the OSM outline (report 19: a scan has no scale of its own) |
| 55 | Brașov | Cetățuia | way/29603043, `barrier=city_wall`, not a building; drawn as a wall (7.0 × 2.0 m, assumed) | none | not counted | **INP scan**: Sketchfab `68c5f515ae1c4707a2018e4f8ccf028b` (8.6 M faces); Commons STL (429 MB) | partial | heights of walls and towers: decimate the Commons STL and fit it to OSM; the hill top also needs the terrain check of `terrain.md` |

**Counts: 4 adequate, 30 partial, 21 poor (55 rows).** By town: Cluj 2 / 6 / 2; Constanța 0 / 6 / 5; Iași 1 / 8 / 2 (with row 52); Timișoara 1 / 6 / 4 (with row 53); Ploiești 0 / 2 / 8; Brașov 0 / 2 / 0.

Notes:
- Report 23 says the Genoese Lighthouse is dropped by the 8 m² minimum piece. The present Constanța release has it as a `tower` at 15.0 m (default). The published height is about 8 m.
- The four adequate candidates are in four different towns' first or second place. Constanța and Ploiești have no adequate candidate. Their first choices (the Casino, the Palace of Culture) have **no published height**.

## 3. Scene checks and proposed shifts

All 50 candidates of report 23 and the four specified landmarks lie inside their scenes. Two well-known buildings lie outside. I propose a change for each; I changed no file.

| Building | Bounding box (east, north from the centre) | Outside by | Proposal | Effect (measured on the OSM extract, building centroids) |
|---|---|---|---|---|
| Iași Palatul Culturii (relation/399268) | E 456 … 616, N −1,058 … −944 | 308 m beyond the south edge (−750) | **A (preferred):** `size_m: 2000`, centre 100 m south: lon 27.58025, lat 47.16555. South edge −1,100 m (42 m margin). | 1,971 → 3,211 buildings; no named building lost; 16 tiles of 500 m instead of 9 |
| | | | **B:** keep `size_m: 1500`, centre 150 m east and 330 m south: lon 27.58212, lat 47.16344. South edge −1,080 m (22 m margin). | 1,971 → 1,700 buildings; 6 named buildings at the north edge lost (Casa de cultură a studenților, Palatul Copiilor, Biserica Buna Vestire, Biserica Sf. Parascheva, Spitalul CFR, Casa Buicliu) |
| Timișoara Catedrala Mitropolitană Ortodoxă (way/194450516) | E −442 … −403, N −820 … −758 | 70 m beyond the south edge | Centre 100 m south: lon 21.22924, lat 45.75707. South edge −850 m (30 m margin). | 1,028 → 1,030 buildings; no named building lost |

Decision: I recommend the Timișoara shift now (it costs nothing). For Iași I recommend A, because B loses six named buildings. Both are owner decisions: a centre change moves every tile and every shared camera link of that town.

Neither building has a spec in this file. Timișoara's cathedral has three conflicting heights (row 53). Iași's palace needs a photo study (row 52). A shift is useful first, so that the generated block shows the building at all.

# Part 2 — Specs

## 4. The chosen four

| Town | Landmark (YAML key) | Why this one | Top (m) | Source of the top | Uncertainty |
|---|---|---|---|---|---|
| Cluj-Napoca | Biserica Sf. Mihail (`sf_mihail`) | the first choice of the brief | 80.0 | published: 76 m + 4 m cross (hu, en, de, ro) | ±3 m (four wikis agree, but they may copy one source; the breakdown is measured ±3 m) |
| Cluj-Napoca | Catedrala Mitropolitană (`catedrala_ortodoxa_cluj`) | the second landmark of Cluj, the other end of the centre | 64.0 | published: 64 m (ro, en, hu) | ±3 m (sub-dimensions disagree; proportions measured) |
| Iași | Catedrala Sf. Maria Regină (`sf_maria_regina`) | the only adequate candidate of Iași (the Metropolitan Cathedral has no published height; the Palace is outside) | 36.0 | published: 36 m (ro, seven dimensions) | ±3 m (photos give 30.5 m at the front plane, a lower bound; 36 … 39 m with a distance correction) |
| Timișoara | Domul Sf. Gheorghe (`domul_timisoara`) | the first choice of the brief that lies in the scene | 35.5 | published: 35.5 m (en, de) | ±1 m (photo DO1: 35.3 m) |

Not specified, by the order of preference: the Constanța Casino (no height), the Iași Metropolitan Cathedral (no height), the Ploiești Palace of Culture (no height), Ploiești Sf. Ioan (conflict 55 / 48 m, one side), Graft and Cetățuia (scans not measured). Twelve was the ceiling; four is what the evidence carries.

## 5. Common rules for the new towns

### 5.1 Frames and guards

Frame rule of `landmarks.md` §1.1. The frame part is the outline itself. Origins: the centres of `towns/<id>/town.yaml`.

| Landmark (YAML key) | Outline | Measured area | `a` (u from east, CCW) | `u` points to | `v` points to | Centroid (east, north) from origin | Rectangle sides, ratio | `axis_fold` |
|---|---|---|---|---|---|---|---|---|
| Sf. Mihail (`sf_mihail`) | relation/12141980 | 1,911.7 m² | +12.98° | bearing 77.0° (ENE, the choir) | bearing 347.0° (NNW, the tower side) | (−21.38, +18.05) m | 72.29 × 44.89 m, 1.61 | no |
| Catedrala Ortodoxă Cluj (`catedrala_ortodoxa_cluj`) | way/202370084 | 1,028.6 m² | −68.08° | bearing 158.1° (SSE, the entrance front) | bearing 68.1° (ENE) | (+503.24, +226.27) m | 49.30 × 32.08 m, 1.54 | no |
| Sf. Maria Regină (`sf_maria_regina`) | way/165812504 | 1,044.9 m² | +25.51° | bearing 64.5° | bearing 334.5° | (+218.71, −667.92) m | 36.84 × 36.18 m, 1.018 | **90**, `angle_tol_deg: 10` |
| Domul Timișoara (`domul_timisoara`) | way/191194846 (group parent, 9 parts) | 1,510.0 m² | −7.80° | bearing 97.8° (E, the apse) | bearing 7.8° (N) | (+96.50, +13.16) m | 62.39 × 34.17 m, 1.83 | no |

Guard: as `landmarks.md` §1.1 (area 2 %, angle 1°). Sf. Maria Regină is almost round. Its minimum rectangle can turn by any angle after a small OSM edit. The model has 24-fold symmetry, and 90° is a multiple of 15°, so the fold and a 10° tolerance (as the Sighișoara citadel towers) keep the model correct.

Sf. Mihail is a relation (a multipolygon with one outer ring, no hole). The generator must find it by `relation/12141980`; the release has it as fid 1780. If the generator only reads ways, the Sonnet agent stops and reports.

### 5.2 Terrain and suppressed objects

| Landmark | `z_base` | Relief under the outline | Terrain at the centroid − `z_base` | `floor_m` |
|---|---|---|---|---|
| Sf. Mihail | 344.5 m | 1.8 m | 0.1 m | 0 |
| Catedrala Ortodoxă Cluj | 343.3 m | 5.1 m | 3.4 m | **3.4** |
| Sf. Maria Regină | 58.4 m | 3.3 m | 2.6 m | **2.6** |
| Domul Timișoara | 94.7 m | 2.4 m | 0.7 m | 0 |

Measured: GEDTM30 windows of the pinned sources, bilinear, samples every 2 m on the outline. Rule of `landmarks-sighisoara.md` §2.2: a `floor_m` only where the relief exceeds 3 m; the reference point is the centroid. Heights in §6 … §9 are above the floor. The Cluj cathedral stands on a raised platform with steps (photo OC5), so a 3.4 m floor fits the building.

Suppressed objects (measured: closed ways with `building` or `building:part` whose representative point lies inside the outline buffered 1 m):
- Sf. Mihail, Catedrala Ortodoxă Cluj, Sf. Maria Regină: none. Suppress only the outline.
- Domul Timișoara: the 9 parts way/1485597108 … way/1485597115 and way/1487296435. Contract v2.7: the outline is the group parent, so the model replaces the whole group. List the 9 parts in `suppress` as well, for a clear file.

### 5.3 Primitives

The primitives of `landmarks.md` §1.3 and §7.4: `prism`, `box`, `frustum` (repeated vertices allowed), `hip_roof`, `gable_roof`, `cone` (also a half-pyramid on an arc closed by a chord), `octagon`, `slab`, `panel`, `loft`, `place`, and the composites `arch`, `_finial` and the onion "stack" (a chain of `frustum`s, as CT10 in Sighișoara).

**New primitive `ngon(cu, cv, r, n, start_deg=0)`** (general form):
- A regular polygon with `n` vertices, circumradius `r`, centre `(cu, cv)`. Vertex `k` is at angle `start_deg + k·360°/n`, counted counter-clockwise from `+u`.
- `octagon(cu, cv, r)` equals `ngon(cu, cv, r, 8, 22.5)`. Keep `octagon` as it is.
- Why: an octagon looks faceted on a dome of 15 m or a drum of 31 m. Large round parts use n = 16 or 24.
- **Stack** in general form: `stack(cu, cv, n, rings, start_deg=0)` with `rings` = [(r0, h0), (r1, h1), …]. Build one `frustum` between `ngon(r_i)` at `h_i` and `ngon(r_i+1)` at `h_i+1`. If the last radius is 0, use `cone` for the last step. This is the CT10 stack with `n` free.
- About 8 lines of code.

**Radial placement** (no new primitive): build a part in the local frame `(d, s, h)`, where `d` runs outward. Then call the existing `place(mesh, pu, pv, cos θ, sin θ)`. For a `slab` that must face along `d`, build it in `(s, h)` extruded along `d`, and swap the first two axes (as `_swap` of `arch` does) before `place`.

### 5.4 Footprint check (measured)

Script `verify30.py` (in `/Volumes/geana/NAS-devbox/3d-cities/work/specs-30/scripts/`) tests every part footprint of §6 … §9 with shapely against its outline in the frame. All 32 footprints pass: the largest distance outside is 0.02 m (tolerance 0.02 m). Output: `verify30_out.txt` in the same folder.

## 6. Biserica Sfântul Mihail (Cluj-Napoca)

### 6.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Outline | 129 vertices with all buttresses mapped; nave `u −29.2 … 15.0`; tower bump on the north side `u −2.45 … 11.39`, `v 13 … 26.7`; choir `u 15 … 33` with a 3-sided apse to `u` 37.3 | measured | OSM |
| Layout | gothic hall church, 14th–15th century; nave 50 × 24 m; choir 20 × 10 m, closed by 3 sides of an octagon; neo-gothic tower on the north side, 1837–1862, with a passage under it | published | `https://hu.wikipedia.org/wiki/Szent_Mihály-templom_(Kolozsvár)`, `https://en.wikipedia.org/wiki/St._Michael's_Church,_Cluj-Napoca`, de and ro pages (CC BY-SA 4.0); plan drawing MI3 |
| Top | tower 76 m, 80 m with the 4 m cross | published (four wikis; maybe one source) | as above |
| OSM height | `height=25` | OSM | it is the nave, not the tower |
| Tower box | `u −1.0 … 10.0`, `v 13.2 … 24.2` (11.0 m square) | measured (OSM; photo MI2 gives 10.7 m wide) | OSM, MI2 |
| Tower heights | belfry openings 46.5 … 51.5 m; clock centre 54.7 m; top of the clock storey 61.0 m; spire base 61.3 m | measured (photo MI2: scale 7.5 px/m from the published 4 m cross, heights read down from 80 m; ±3 m) | MI2 |
| Nave | eave 20.0 m (assumed); ridge 36.0 m ±4 | ridge measured (MI2), eave assumed | MI2 |
| Choir | eave 18.0 m, ridge 27.0 m; a small ridge turret over the choir | assumed (MI2 shows a lower choir roof and the turret; I did not measure them) | MI2 |
| Colours | grey-ochre stone; dark tiled roofs; dark spire | measured (photos MI1, MI2) | photos |

Conflict: OSM says 25 m, which is the nave eave zone at most. The four wikis say 80 m for the tower. I keep the published 80 m.

### 6.2 Decomposition (frame of §5.1; `u` ENE to the choir, `v` NNW; `floor_m` 0; tower centre (4.5, 18.7))

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| SM1 | Walls and buttresses | `prism` of the whole outline, `h 0 … 14.0` | stone `#B7AA92` |
| SM2 | Nave upper walls | `box u −29.2 … 15.0`, `v −14.5 … 12.6`, `h 14.0 … 20.0` | stone `#B7AA92` |
| SM3 | Nave roof | `gable_roof` on the SM2 rectangle, ridge along `u`, eave 20.0, ridge 36.0 | tiles `#5E5650` |
| SM4 | Choir upper walls | `box u 15.0 … 33.0`, `v −9.9 … 1.7`, `h 14.0 … 18.0` | stone `#B7AA92` |
| SM5 | Choir roof | `gable_roof` on the SM4 rectangle, ridge along `u`, eave 18.0, ridge 27.0 | tiles `#5E5650` |
| SM6 | Apse | `prism` of (33.0, −9.9), (34.4, −9.3), (36.0, −6.6), (37.0, −5.3), (37.3, −2.3), (36.8, −0.7), (34.7, 1.2), (33.0, 1.7), `h 0 … 18.0`; `cone` on the same polygon at 18.0, apex (33.0, −4.1) at 27.0 | stone; roof `#5E5650` |
| SM7 | Tower shaft | `box u −1.0 … 10.0`, `v 13.2 … 24.2`, `h 0 … 46.0` | stone `#B7AA92` |
| SM8 | Belfry storey | the SM7 rectangle, `h 46.0 … 52.0`; on each of the 4 faces a `panel` 3.0 m wide, `h 46.5 … 51.5`, centred at `v` 18.7 (faces `u` −1.0 and 10.0) or `u` 4.5 (faces `v` 13.2 and 24.2) | wall `#B7AA92`; openings `#3A3632` |
| SM9 | Clock storey | the SM7 rectangle, `h 52.0 … 61.0`; on each face a `panel` dial 2.8 × 2.8 m, centre `h` 54.7, centred as SM8 | wall `#B7AA92`; dial `#2F3A4A` |
| SM10 | Wimpergs (4 gables) | on each face a `slab` triangle, base 7.0 m wide at 61.0, apex 65.0, centred on the face, 0.3 m thick, its outer side flush with the face. Faces `v` 13.2 and 24.2: build in (`u`, `h`). Faces `u` −1.0 and 10.0: build in (`v`, `h`) and swap | stone `#B7AA92` |
| SM11 | Corner pinnacles (4) | centres (−0.2, 14.0), (9.2, 14.0), (9.2, 23.4), (−0.2, 23.4): `box` 1.2 m square, `h 61.0 … 63.5`; `cone` on that square, apex 67.0 | stone `#B7AA92`; cone `#4C4F52` |
| SM12 | Spire | `cone` on `octagon` r 4.6 centred (4.5, 18.7) at 61.0, apex 76.0 | dark `#4C4F52` |
| SM13 | Choir ridge turret | `prism` `octagon` r 1.0 centred (19.0, −4.1), `h 25.0 … 29.0`; `cone` `octagon` r 1.0 at 29.0, apex 33.0 | dark `#4C4F52` |
| SM14 | Finial | as `_finial`: ball `octagon` r 0.5, `h 76.0 … 77.0`; post `box` 0.25 m, `h 77.0 … 80.0`; bar 2.0 m along `v` at 79.0 | gold `#C9A645` |

Highest point: 80.0 m. Eave: 20.0 m. About 830 triangles (SM1 about 510, from the 129-vertex outline).

Checks (measured, `verify30.py`): every footprint lies inside the outline (choir: 0.09 m² outside at a buttress corner, distance 0.00 m). The tower stands clear of the nave: SM2 ends at `v` 12.6, SM7 starts at 13.2.

Assumed: the 14 m buttress tops, the nave eave, the choir eave and ridge, the clock size, the wimperg and pinnacle sizes, the spire base radius, the turret, the colours.

### 6.3 What a visitor must recognise

- **From Piața Unirii (all sides):** a huge, steep, dark roof over a long stone church; on its north side a square tower, far higher than anything in the centre, with clocks, four small pinnacles and a slender octagonal spire.
- **From 500 m:** the spire is the highest point of the centre: 80 m, twice the height of the roofs around the square.

### 6.4 Omit

The passage under the tower, the portals, windows and tracery, the buttress set-offs, the chapels between the buttresses, the statue of Matthias Corvinus in front of the church (not a building).

## 7. Catedrala Mitropolitană (Cluj-Napoca)

### 7.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Outline | 49 vertices. Entrance block `u 18.95 … 24.62`, `v −10.28 … 10.23` (20.5 m wide); nave `u 7.15 … 18.95`, `v ±7.9`; transept arms with rounded ends to `v ±16.0` at `u −9.3 … 0.9`; altar apse to `u −24.67` with two small round rooms at `v ±7` | measured | OSM |
| Plan | Byzantine-revival cross plan, 1923–1933; 44 × 30 m | published | `https://ro.wikipedia.org/wiki/Catedrala_Mitropolitană_din_Cluj-Napoca`, `https://en.wikipedia.org/wiki/Dormition_of_the_Theotokos_Cathedral,_Cluj-Napoca`, hu page (CC BY-SA 4.0) |
| Top | 64 m to the top of the big dome | published (ro, en, hu; maybe one source) | as above |
| Dome | 38 m "the dome itself" (en) or 40 m (hu); diameter 15 m (ro, en) or 12 m (hu) | published, in conflict | as above |
| Dome widths | dome 14.4 m wide; arcade drum 15.6 m wide | measured (photo OC5, scale at the dome plane 14.53 px/m from 64 m to the cross top; ±1 m). Agrees with 15 m, not with 12 m | OC5 |
| Dome heights | lower drum to 37.0 m; arcade drum 37.0 … 44.2 m; dome 44.2 … 52.6 m; lantern 52.6 … 57.1 m; lantern cap to 60.2 m; cross 60.2 … 64.0 m | measured (OC5 and OC1; the arcade base is 37.2 m in OC5 and 36.1 m in OC1; ±1.5 m) | OC1, OC5 |
| Front towers | body cornice 16.0 m; drum 16.0 … 22.2 m; dome 22.2 … 25.4 m; cross top 27.0 m | measured (OC1: front-plane scale 12.6 px/m from the 20.5 m OSM front, distance ratio from the dome scale; ±3 m) | OC1 |
| Roofs | cross roofs and half-domes, dark | measured (photos); ridge height assumed | OC1, OC5 |
| Colours | cream stone; dark slate domes and roofs; gilt crosses | measured (photos) | OC1, OC2, OC5 |

Conflicts:
- Dome 38 or 40 m: my model has the dome springing at 44.2 m and the drum base at about 24 m. The published "dome" values match neither cleanly. I keep the photo values, because they fit the 64 m top and the 15 m diameter.
- The entrance front faces `+u` (SSE in this frame). I read this from the outline: the square 20.5 m block with two tower squares is at `+u`; the apse is at `−u`. Photo OC5 shows the two front towers on that block.

### 7.2 Decomposition (frame of §5.1; `u` SSE to the entrance, `v` ENE; `floor_m` 3.4; dome centre (−4.2, 0.0))

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| OC1 | Walls | `prism` of the whole outline, `h 0 … 15.5` | stone `#E2D9C3` |
| OC2 | Long arm roof | `gable_roof` on `u −12.2 … 24.62`, `v −7.85 … 7.8`, ridge along `u`, eave 15.5, ridge 22.0; its end at `u` 24.62 is the front gable | slate `#3E4446` |
| OC3 | Transept roof | `gable_roof` on `u −12.2 … 0.2`, `v −10.85 … 10.85`, ridge along `v`, eave 15.5, ridge 22.0 | slate `#3E4446` |
| OC4 | Transept half-domes (2) | `cone` (half-pyramid) on the arc (−9.32, −11.58), (−9.32, −13.78), (−6.28, −16.05), (−2.34, −16.08), (0.90, −13.63), (0.21, −10.89) closed by its chord, at 15.5, apex (−4.2, −11.2) at 22.0; mirror: arc (0.88, 11.62), (0.89, 13.58), (−1.89, 15.64), (−2.34, 15.99), (−4.57, 16.00), (−6.30, 16.00), (−9.33, 13.71), (−9.32, 11.50), apex (−4.2, 11.2) at 22.0 | slate `#3E4446` |
| OC5 | Crossing base | `box u −12.2 … 3.8`, `v −8.0 … 8.0`, `h 15.5 … 24.0` | stone `#E2D9C3` |
| OC6 | Lower drum | `prism` `ngon(−4.2, 0, 7.8, 16)`, `h 24.0 … 37.0` | stone `#E2D9C3` |
| OC7 | Arcade drum | the same polygon, `h 37.0 … 44.2` | shaded stone `#BDB4A2` |
| OC8 | Dome | `stack(−4.2, 0, 16, [(7.8, 44.2), (7.6, 46.5), (6.6, 49.5), (4.4, 51.8), (1.6, 52.6)])` | slate `#3E4446` |
| OC9 | Lantern | `prism` `octagon` r 1.4 centred (−4.2, 0), `h 52.6 … 57.1`; cap: stack of `octagon`s [(1.6, 57.1), (1.4, 58.3), (0.4, 60.2)] | stone; cap slate |
| OC10 | Finial | as `_finial`: ball r 0.3, `h 60.2 … 60.8`; post `box` 0.15 m, `h 60.8 … 64.0`; bar 1.6 m along `v` at 63.0 | gold `#C9A645` |
| OC11 | Front towers (2) | squares `u 18.95 … 24.62`, `v −10.28 … −4.61` and `v 4.55 … 10.23`, `box h 0 … 16.0`; centres (21.785, −7.445) and (21.785, 7.39) | stone `#E2D9C3` |
| OC12 | Tower drums and domes (2) | `prism` `ngon(c, 2.3, 12)`, `h 16.0 … 22.2`; `stack(c, 12, [(2.6, 22.2), (2.4, 23.0), (1.3, 24.6), (0.3, 25.4)])`; finial: ball r 0.2, `h 25.4 … 25.8`, post 0.12 m to 27.0, bar 1.0 m at 26.5 | drum stone; dome slate; finial gold |
| OC13 | Apse roof | `cone` (half-pyramid) on (−16.37, −8.71), (−19.38, −8.72), (−20.42, −7.63), (−20.30, −6.36), (−19.44, −5.34), (−21.44, −5.34), (−24.67, −2.71), (−24.67, 2.61), (−21.45, 5.24), (−19.44, 5.25), (−20.33, 6.41), (−20.21, 7.96), (−19.40, 8.62), (−16.38, 8.61) closed by its chord, at 15.5, apex (−16.37, 0.0) at 20.0 | slate `#3E4446` |

Highest point: 64.0 m above the floor (67.4 m above `z_base`). Eave: 15.5 m. About 1,000 triangles (OC11 and OC12 about 370).

Checks (measured, `verify30.py`): every footprint lies inside the outline (largest distance 0.01 m). The dome drum (r 7.8) lies inside the crossing base (half-width 8.0).

Assumed: the 15.5 m wall top, the roof ridges at 22.0 m, the crossing base, the apse roof, the 16-sided drum, the colours.

### 7.3 What a visitor must recognise

- **From Piața Avram Iancu (the front):** a cream stone church with two small domed towers at the front corners, and behind them one big dark dome on a tall drum with a ring of arches, a lantern and a gilt cross.
- **From 500 m and from the hills:** the big dark dome on its arcade drum: the second high point of the centre, at the opposite end from Sf. Mihail.

### 7.4 Omit

The arched tympana above the transept ends, the small domes of the two rear rooms, windows, the portal arcade, the steps, the statue of Avram Iancu in front (not a building).

## 8. Catedrala Sfânta Maria Regină (Iași)

### 8.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Outline | 18 vertices, almost round: 36.84 × 36.18 m | measured | OSM |
| Plan | round, 24 pointed gables (ogives) around the roof, a high cross over the central dome; consecrated 2005 | published | `https://ro.wikipedia.org/wiki/Catedrala_„Sfânta_Fecioară_Maria,_Regină”_din_Iași` (CC BY-SA 4.0) |
| Dimensions | outer diameter 38 m; central dome 24 m wide; cornice 12.8 m; inside 16 m under the dome; base of the cross 26 m; top of the cross 36 m; cross 10 m | published (one source, internally consistent: 26 + 10 = 36) | ro Wikipedia |
| Drum and canopy | drum 31.5 m wide (r 15.5); a flared canopy over the ground floor, 36.5 m wide (r 17.6 in the model; the OSM outline), its edge at 7.2 … 7.9 m | measured (photo IQ4: 14.8 px/m from the 36.5 m OSM width at the canopy; ±0.5 m) | IQ4, IQ2 |
| Upper heights | cornice band 12.9 m (agrees with 12.8); parapet top 14.2 m; gables 14.2 … 17.6 m, about 3.1 m wide; dome ring at the crown 20.4 m; crown of white petals 20.4 … 22.8 m; needle and cross to 36.0 m, cross bar at 34.9 m, about 1.8 m long | measured (IQ2, IQ4 for the gables; IQ3 for the cross; the centre scale is set so that the top is the published 36 m; ±1.5 m) | IQ2, IQ3, IQ4 |
| Check of the top | at the front-plane scale the photos give 30.4 … 30.5 m. The spire stands 18 m behind the front plane, so this is a lower bound. A camera 60 … 90 m away gives 36 … 39 m | measured | IQ2, IQ4 |
| Colours | white concrete frame; pink-red brick panels; dark grey roofs between the gables; white gable frames with dark stained glass; silver-white spire | measured (photos) | IQ1 … IQ4 |

### 8.2 Decomposition (frame of §5.1; centre (0, 0); `floor_m` 2.6; angles θ counter-clockwise from `+u`)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| MR1 | Drum | `prism` `ngon(0, 0, 15.5, 24)`, `h 0 … 14.2` | white `#E7E2D8` |
| MR2 | Brick panels (12) | for θ = 7.5° + 30°·k (k = 0 … 11): `place(box(15.35, 15.47, −1.9, 1.9, 8.8, 12.2), 0, 0, cos θ, sin θ)` | brick `#B87A68` |
| MR3 | Canopy | `stack(0, 0, 24, [(15.4, 6.2), (17.6, 7.4)])`; `prism` `ngon(0, 0, 17.6, 24)`, `h 7.4 … 7.9` | white `#E7E2D8` |
| MR4 | Roof | `stack(0, 0, 24, [(15.2, 14.2), (9.0, 17.6), (3.0, 20.4)])` | dark `#4E5357` |
| MR5 | Gables (24) | for θ = 7.5° + 15°·k (k = 0 … 23), in the local frame (`d` outward, `s` across): `gable_roof` on `d 9.0 … 13.0`, `s −1.6 … 1.6`, ridge along `d`, eave 14.2, ridge 17.6; and a white face: `slab` of the triangle (−1.65, 14.1), (1.65, 14.1), (0, 17.75) in (`s`, `h`), extruded `d 13.0 … 13.25`, swapped to (`d`, `s`, `h`). `place()` both with (0, 0, cos θ, sin θ) | roof `#4E5357`; face `#EEEBE4` |
| MR6 | Crown | `stack(0, 0, 12, [(2.6, 20.4), (1.0, 22.8)])` | white `#EEEBE4` |
| MR7 | Needle | `cone` on `ngon(0, 0, 1.0, 12)` at 22.8, apex 32.5 | silver `#D9DCDD` |
| MR8 | Cross | post `box` 0.3 m square centred (0, 0), `h 30.5 … 36.0`; bar 1.8 m along `v`, 0.3 m thick, centre `h` 34.9 | silver `#D9DCDD` |

Highest point: 36.0 m above the floor (38.6 m above `z_base`). Eave: 12.8 m (the cornice). About 1,030 triangles (MR5 about 380).

Checks (measured, `verify30.py`): MR1 and MR3 lie inside the outline (the canopy r 17.6 touches it within 0.00 m). Each gable sits on the roof: at `d` 13.0 the roof MR4 is at 15.3 m, so 2.3 m of each gable face shows above the slope; the inner end (`d` 9.0) is at the roof surface (17.6 m) and hides.

Assumed: the phase of the 24 gables and the 12 panels (90° is a multiple of 15° and 30°, so `axis_fold` does not change the model), the roof profile, the brick panel size, the colours. Measured from photos: the gable count (24, also published), their heights and width.

### 8.3 What a visitor must recognise

- **From Bulevardul Ștefan cel Mare (the front):** a low white round church like a crown: a ring of 24 sharp gables on a dark roof, a wide flat canopy over the doors, and one silver needle with a cross in the centre.
- **From 300 m:** the needle and the white crown among blocks of flats; nothing else in Iași has this shape.

### 8.4 Omit

Windows and the pointed window frames, the doors, the lower brick panels under the canopy, the box-shaped room on the roof (photo IQ3), the railing at the crown, the petal shapes (a frustum instead).

## 9. Domul Sfântul Gheorghe (Timișoara)

### 9.1 Facts

| Item | Value | Label | Source |
|---|---|---|---|
| Outline and parts | group of 9 parts (contract v2.7): towers way/1485597112 (N) and way/1485597113 (S), `height=40`, pyramidal, `roof:height=10`; nave way/1485597111, 26 m gabled, roof 10 m; transept way/1485597108, 22 m hipped, roof 6 m; sacristies way/1485597109, 12 m hipped, roof 3.5 m; apse way/1485597110, 26 m pyramidal, roof 10 m; centre bay way/1485597114 (29 m, round) and way/1485597115 (26.5 m); porch way/1487296435, 10 m pyramidal, roof 4 m | OSM | OSM |
| Plan | baroque, 1736–1774; double-cross plan, 55 × 22 m; inside 16.9 m | published | `https://de.wikipedia.org/wiki/Temeswarer_Dom`, `https://en.wikipedia.org/wiki/St._George's_Cathedral,_Timișoara` (CC BY-SA 4.0) |
| Top | towers 35.5 m | published (en, de) | as above |
| Front heights | lower cornice 13.9 m; triangular pediment top 17.1 m; second cornice 17.5 m; tower belfry cornice 26.0 m; clock centre 28.0 m; cap base 29.2 m; cap top 32.1 m; ball 32.9 m; cross top 35.3 m; curved central gable top 27.5 m | measured (photo DO1, near-frontal west front, 17.3 px/m from the 26.6 m OSM front width; ±1 m) | DO1 |
| Tower squares | S: `u −28.7 … −19.75`, `v −13.1 … −5.05`; N: `u −28.55 … −19.5`, `v 5.35 … 13.35` | measured | OSM parts |
| Body heights | nave eave 16.0, ridge 26.0; transept eave 16.0, ridge 22.0; sacristies eave 8.5, ridge 12.0; apse eave 16.0, top 26.0; porch eave 6.0, top 10.0 | OSM (height minus `roof:height`); not checked, except that they fit DO2 | OSM, DO2 |
| Colours | ochre-yellow plaster, white trim; dark tiled roofs; dark grey-green tower caps | measured (photos DO1, DO2) | photos |

Conflict: OSM gives the towers 40 m; the published 35.5 m and the photo (35.3 m) agree. I keep 35.5 m. The release now shows the group at 40 m.

### 9.2 Decomposition (frame of §5.1; `u` E to the apse, `v` N; the front is at `−u`; `floor_m` 0)

| # | Part | Primitive and dimensions | Colour (assumed) |
|---|---|---|---|
| DO1 | Nave | `box u −26.8 … 21.6`, `v −10.25 … 10.3`, `h 0 … 16.0`; `gable_roof` on the same rectangle, ridge along `u`, eave 16.0, ridge 26.0 | plaster `#D9C08A`; roof `#5B4A42` |
| DO2 | Transept | `box u −1.55 … 10.48`, `v −17.0 … 17.16`, `h 0 … 16.0`; `hip_roof`, eave 16.0, ridge 22.0 | plaster; roof `#5B4A42` |
| DO3 | Sacristies (2) | `box u 13.16 … 21.64`, `v −16.15 … −10.25` and `box u 12.53 … 21.64`, `v 10.3 … 15.8`, `h 0 … 8.5`; `hip_roof` each, eave 8.5, ridge 12.0 | plaster; roof `#5B4A42` |
| DO4 | Apse | `prism` of the polygon of way/1485597110 (27 vertices, in the frame), `h 0 … 16.0`; `cone` on the same polygon at 16.0, apex (21.64, −0.31) at 26.0 | plaster; roof `#5B4A42` |
| DO5 | Towers (2) | `box` S and N squares (§9.1), `h 0 … 26.0` | plaster `#D9C08A` |
| DO6 | Clock attics (2) | each square inset 0.5 m, `h 26.0 … 29.2`; a `panel` dial 1.8 × 1.8 m, centre `h` 28.0, on the west face (`u` −28.2 for S, −28.05 for N; sign −1), centred at `v` −9.075 (S) and 9.35 (N) | plaster; dial `#2F3A4A` |
| DO7 | Caps (2) | centres S (−24.225, −9.075), N (−24.025, 9.35): stack of `octagon`s [(3.6, 29.2), (3.3, 30.4), (1.7, 31.6), (0.45, 32.1)]; neck `prism` `octagon` r 0.25, `h 32.1 … 32.5` | dark `#4A4E50` |
| DO8 | Finials (2) | as `_finial`: ball r 0.4, `h 32.5 … 33.3`; post `box` 0.15 m, `h 33.3 … 35.5`; bar 1.2 m along `v` at 34.7 | gold `#C9A645` |
| DO9 | Centre bay | `box u −27.9 … −24.8`, `v −5.0 … 5.3`, `h 0 … 13.9` | plaster `#D9C08A` |
| DO10 | Pediment | `slab` of the triangle (−5.0, 13.9), (5.3, 13.9), (0.15, 17.1) in (`v`, `h`), extruded `u −27.9 … −27.6`, swapped | white `#EDE6D6` |
| DO11 | Curved gable | `slab` of (−5.0, 17.1), (5.3, 17.1), (5.3, 20.5), (3.2, 22.5), (1.5, 26.0), (0.15, 27.5), (−1.2, 26.0), (−2.9, 22.5), (−5.0, 20.5) in (`v`, `h`), extruded `u −26.8 … −26.5`, swapped. It covers the west end of the DO1 roof (ridge 26.0) | plaster `#D9C08A` |
| DO12 | Porch | `box u −32.0 … −27.9`, `v −3.5 … 3.9`, `h 0 … 6.0`; `cone` on that rectangle at 6.0, apex at its centre at 10.0 | plaster; roof `#5B4A42` |

Highest point: 35.5 m. Eave: 16.0 m. About 660 triangles.

Checks (measured, `verify30.py`): every footprint lies inside the outline (largest distance 0.02 m). DO11 (top 27.5 m) stands 1.5 m above the nave ridge (26.0 m), as on photo DO1. The cap octagon r 3.6 fits the inset attic (half-widths 3.97 and 3.52 m; apothem 3.33 m).

Assumed: the clock size and its single face per tower, the attic inset, the octagonal cap (the real caps are baroque bell shapes on a square), the body heights from OSM, the colours.

### 9.3 What a visitor must recognise

- **From Piața Unirii (the west front):** a yellow baroque front with two square towers, dark bell-shaped caps with gold crosses, a curved gable between them.
- **From 300 m:** the two caps over the square; with the Serbian Cathedral (still a block) on the other side of the square.

### 9.4 Omit

The statues on the front, pilasters and windows, the vases on the gable, the second clock faces, the lantern details of the caps, the roof of the crossing.

## 10. Budget

Rules of `landmarks.md` §7.5: 102 bytes per triangle; at most 1,500 triangles for each new landmark; at most 10,000 for the landmarks layer of one town.

| Landmark | Town | Triangles (estimate) | Raw bytes (estimate) |
|---|---|---|---|
| Sf. Mihail | Cluj | 830 | 85 kB |
| Catedrala Ortodoxă | Cluj | 1,000 | 102 kB |
| Sf. Maria Regină | Iași | 1,030 | 105 kB |
| Domul | Timișoara | 660 | 67 kB |
| **All four** | | **about 3,520** | **about 0.36 MB** |

Per town: Cluj about 1,830; Iași about 1,030; Timișoara about 660. All are far below the 10,000 limit.

## 11. YAML

New files `towns/cluj/overrides/landmarks.yaml`, `towns/iasi/overrides/landmarks.yaml`, `towns/timisoara/overrides/landmarks.yaml`, with the layout of `towns/sighisoara/overrides/landmarks.yaml` (`schema: 1`, `foot_m: 0.5`, `guard`). The keys mirror the tables (part ids SM.., OC.., MR.., DO..). The `expect` lines:

```yaml
sf_mihail:                # towns/cluj
  outline: relation/12141980
  frame_part: relation/12141980
  suppress: [relation/12141980]
  expect: {area_m2: 1911.7, angle_deg: 12.98, centroid: [-21.38, 18.05]}
  height_m: 80.0
  eave_m: 20.0
catedrala_ortodoxa_cluj:  # towns/cluj
  outline: way/202370084
  frame_part: way/202370084
  suppress: [way/202370084]
  expect: {area_m2: 1028.6, angle_deg: -68.08, centroid: [503.24, 226.27]}
  floor_m: 3.4
  height_m: 64.0
  eave_m: 15.5
sf_maria_regina:          # towns/iasi
  outline: way/165812504
  frame_part: way/165812504
  suppress: [way/165812504]
  expect: {area_m2: 1044.9, angle_deg: 25.51, angle_tol_deg: 10, axis_fold: 90, centroid: [218.71, -667.92]}
  floor_m: 2.6
  height_m: 36.0
  eave_m: 12.8
domul_timisoara:          # towns/timisoara
  outline: way/191194846  # group parent (contract v2.7)
  frame_part: way/191194846
  suppress: [way/191194846, way/1485597108, way/1485597109, way/1485597110, way/1485597111,
             way/1485597112, way/1485597113, way/1485597114, way/1485597115, way/1487296435]
  expect: {area_m2: 1510.0, angle_deg: -7.80, centroid: [96.50, 13.16]}
  height_m: 35.5
  eave_m: 16.0
```

The `town.yaml` comments "no landmark models (brief 23)" then become wrong; the build brief updates them.

## 12. Sources

Photos (Wikimedia Commons; licences as on the file pages, checked 2026-12-15):

| Id | File | Licence | Author | Used for |
|---|---|---|---|---|
| MI1 | `File:Biserica Romano-Catolică Sfântul Mihail.jpg` | CC BY 4.0 | Deathyishere | Sf. Mihail, layout |
| MI2 | `File:Biserica romano-catolică "Sf. Mihail" - vedere din spate.jpg` | CC BY-SA 4.0 | Mariaberta14 | Sf. Mihail, tower heights |
| MI3 | `File:Szent Mihály-templom alaprajza.jpg` | public domain | Esterházy János | Sf. Mihail, plan |
| OC1 | `File:Dormition of the Theotokos Cathedral, Cluj-Napoca.jpg` | CC BY 4.0 | AkakiBalanchivadze | Cluj cathedral, front |
| OC2 | `File:Catedrala Ortodoxă din Cluj-Napoca (2023) - img 01.jpg` | CC BY 4.0 | Chainwit. | Cluj cathedral, front and side |
| OC5 | `File:Kolozsvár 1940, Bocskai tér, Ortodox katedrális. Fortepan 76946.jpg` | CC BY-SA 3.0 | Fortepan / Klenner Aladár | Cluj cathedral, dome heights, side |
| IQ1 | `File:Catedrala Sfânta Maria Regină din Iaşi.jpg` | CC BY 3.0 | Cezar Suceveanu | Iași, front |
| IQ2 | `File:Catedrala Sfânta Maria Regină din Iaşi5.jpg` | CC BY 3.0 | Cezar Suceveanu | Iași, heights |
| IQ3 | `File:110825 Iasi (21).jpg` | CC BY-SA 3.0 ro | MartyParis | Iași, second side, cross |
| IQ4 | `File:Catedrala catolica din iasi.jpg` | public domain | Oanta marius (ro.wikipedia) | Iași, scale |
| DO1 | `File:Domul Romano-Catolic din Timișoara (2023) - IMG 03.jpg` | CC BY-SA 4.0 | Chainwit. | Dom, front heights |
| DO2 | `File:Domul romano-catolic „Sf. Gheorghe”.jpg` | CC BY-SA 4.0 | Gratziela Ciortuz | Dom, second side |
| MO1 … MO6 | Carol I Mosque (6 files, list in `photos/LICENCES.json`) | CC BY-SA 2.0 … 4.0, CC BY 3.0 | various | conflict check, row 12 |
| PP1, PP2 | `File:Catedral de San Pedro y San Pablo, Constanza, Rumania, 2016-05-27, DD 04-06 HDR.jpg`; `File:CON-2015-CatPetruPavel02.jpg` | CC BY-SA 4.0 | Diego Delso; Gitanes232 | conflict check, row 14 |
| PL1 … PL3 | `File:Cathedrale St. John Ploiesti Rumänien.jpg`; `File:Ploiesti-Catedrala-1.JPG`; `File:Catedrala Sfantul Ioan- Ploiesti - panoramio.jpg` | CC BY-SA 4.0; CC BY-SA 3.0; CC BY-SA 3.0 | Spock1801; Albacore70; alfredsebastian | conflict check, row 44 |
| IA1, IA2 | `File:Catedral metropolitana de Iași.jpg`; `File:Catedrala Mitropolitana Iasi 01.JPG` | CC BY 4.0; CC BY-SA 3.0 ro | Josep Renalias; Losy | row 22 |

Text sources: the Romanian, English, German and Hungarian Wikipedia pages named in the Facts tables (CC BY-SA 4.0); Wikidata (CC0). Work files (survey scripts, extracts, photo thumbnails, wikitext cache): `/Volumes/geana/NAS-devbox/3d-cities/work/specs-30/`.

## 13. What I did not check

- Scans: I did not download the Graft and Cetățuia STL files. No value here comes from a scan.
- Photos of the partial candidates with a published height (Franciscan church 52.25 m, Unitarian church 48.5 m, Hunchiar 24 m, Iași Palace of Culture 55 m): not viewed. These are the best candidates for a next round.
- Sf. Mihail: the choir eave and ridge, the buttress tops and the turret are assumed. Only one rear photo (MI2) gave tower heights.
- Catedrala Ortodoxă Cluj: the photos hide the ground behind trees (OC1, OC2). The dome scale rests on the published 64 m. The front-tower heights (±3 m) rest on a distance ratio.
- Sf. Maria Regină: the published 36 m comes from one page; the photos give only a lower bound (30.5 m).
- Domul: the body heights are OSM values, not published or measured; only the front and towers are measured.
- Whether the landmark generator accepts a relation as `outline` (Sf. Mihail) and a group parent with 9 parts (Dom, contract v2.7). The build brief must test both.
- Live OSM: all numbers are from the pinned extract of 2026-12-10. The guard catches later edits.
- The Iași scene shift: I counted building centroids only, not the terrain window, the river polygons or the tile boundaries of a 2 km scene.

## Amendments

None yet.
