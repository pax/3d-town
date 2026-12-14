# Report 23: five bare towns (Cluj-Napoca, Constanța, Iași, Timișoara, Ploiești)

Branch `worktree-agent-aac3cf873b6dc38f6`. Never pushed. No pipeline, viewer, spec, backlog or log file was changed. The branch was first fast-forwarded to `main` (it lacked Sighișoara and briefs 20 to 23).

All five towns build as tiled schema-2 releases (3 x 3 tiles of 500 m, 1500 m square, no context ring, no landmark models). Releases are in `viewer/public/towns/<id>/` (git ignores them). Screenshots: `/Volumes/geana/NAS-devbox/3d-cities/work/towns-23/shots/<id>/`. Build logs: `.../towns-23/build-<id>.log`. Helper scripts (outside the repo): `.../towns-23/tools/` (`measure.py`, `shot.mjs`, `sizes.py`, `lm.py`).

## Method

- Centre from the pinned PBF (osmium, `place=square` or named pedestrian areas; vertex mean or building centroid). Scene size: building counts in the 1.5 km square measured by `measure.py` (it reuses the pipeline's `read_osm`, `split_features`, `_make_items`, `load_eubucco`, `match_eubucco`, `transfer_heights`, `eubucco_only`; it changes nothing).
- Match rate = EUBUCCO one-to-one matches among OSM outlines with no `height` or `building:levels` tag (the rule of data-sources.md). Fill share = EUBUCCO area (centroid inside the square) with no OSM building, divided by all EUBUCCO area in the square.
- Switches: `eubucco_transfer` where the untagged match rate is under 90 %; `eubucco_fill` where the fill share is over 10 %; `forest: false` in all five (see Decided).

Measured per town (1.5 km square):

| Town | OSM outlines | tagged | untagged match | all-outline match | fill share | transfer | fill | extra transfer reach |
|---|---:|---:|---:|---:|---:|---|---|---:|
| Cluj-Napoca | 1794 | 165 | 95.4 % (1554/1629) | 95.3 % | 7.4 % | off | off | 47 |
| Constanța | 673 (+44 parts) | 373 | 88.7 % (266/300) | 90.0 % | 10.1 % | on | on | 9 |
| Iași | 1949 | 237 | 90.8 % (1555/1712) | 90.3 % | 10.3 % | off | on | 103 |
| Timișoara | 1025 (+194 parts) | 323 | 91.9 % (645/702) | 89.2 % | 7.6 % | off | off | 36 |
| Ploiești | 2558 | 48 | 82.6 % (2074/2510) | 82.8 % | 13.6 % | on | on | 127 |

Iași (90.8 %) and Constanța (fill 10.1 %) sit on the thresholds; the choice follows the number, not a margin.

## Numbers per town

| | Cluj-Napoca | Constanța | Iași | Timișoara | Ploiești |
|---|---|---|---|---|---|
| Centre (lon, lat) | 23.5898, 46.76979 Piața Unirii (121-vertex place=square) | 28.65853, 44.17414 Piața Ovidiu (pedestrian area, 21 vertices) | 27.58029, 47.16645 Piața Unirii (46 vertices) | 21.22918, 45.75797 Piața Unirii (pedestrian area, 176 vertices) | 26.01824, 44.9424 Primăria (centroid); Piața Victoriei is not mapped as an area |
| Scene | 1500 m, 3x3 tiles | same | same | same | same |
| Buildings | 1795 | 789 | 2255 | 1189 | 3071 |
| height_method | default 75, eubucco_estimate 1553, osm_height 1, osm_levels 166 | default 25, eubucco_area 9, eubucco_estimate 350, osm_height 2, osm_levels 403 | default 157, eubucco_estimate 1856, osm_height 8, osm_levels 234 | default 59, eubucco_estimate 625, osm_height 345, osm_levels 160 | default 309, eubucco_area 127, eubucco_estimate 2585, osm_height 2, osm_levels 48 |
| Roof shapes | skeleton 1366, cut 325, flat 83, tower 5 | skeleton 278, cut 254, flat 214, 5 OSM shapes | skeleton 1556, cut 251, flat 436, tower 9 | skeleton 526, cut 110, flat 307, hipped 121, gabled 93, onion 2, round 7 | skeleton 2450, cut 50, flat 566, tower 4 |
| Solver calls / errors / timeouts / crashes | 1710 / 2 / 0 / 0 | 558 / 1 / 0 / 0 | 1819 / 0 / 0 / 0 | 789 / 0 / 0 / 0 | 2506 / 1 / 0 / 0 |
| fallback1/2/3, degenerate | 2/0/0, 17 | 1/0/0, 7 | 0/0/0, 18 | 0/0/0, 37 | 1/0/0, 22 |
| Solver seconds | 10.3 | 4.1 | 6.5 | 5.3 | 6.1 |
| T7 (burial <= 3 m) | 99.9 %, 2 over, max 4.35 m | 99.0 %, 8 over, max 6.46 m | 99.9 %, 2 over, max 3.74 m | 99.7 %, 3 over, max 4.84 m | 99.9 %, 3 over, max 6.18 m |
| Plinth > 1 m / > 3 m / max | 500 / 19 / 5.00 m | 177 / 14 / 5.00 m | 468 / 15 / 5.00 m | 278 / 16 / 5.00 m | 145 / 7 / 5.00 m |
| T1 terrain (GEDTM30 vs GLO-30 median) | 348.2 vs 348.9 m (-0.8) | 1.1 vs 0.0 m (+1.1) | 64.3 vs 65.9 m (-1.6) | 90.6 vs 93.0 m (-2.4) | 159.5 vs 160.7 m (-1.2) |
| Overview raw / gzip -9 | 1,529,108 / 517,001 | 719,320 / 235,711 | 1,438,660 / 470,383 | 1,093,476 / 393,429 | 1,705,992 / 544,533 |
| Tiles raw / gzip | 10,438,248 / 3,604,173 | 5,401,496 / 1,947,457 | 9,522,496 / 3,019,237 | 8,117,404 / 3,157,492 | 9,151,512 / 2,986,666 |
| buildings.json raw / gzip | 657,697 / 77,537 | 287,764 / 29,792 | 826,848 / 92,518 | 399,925 / 45,119 | 1,148,545 / 126,392 |
| First view gzip (overview + tile 1_1 + buildings.json) | 1.12 MB | 0.61 MB | 0.94 MB | 0.87 MB | 1.03 MB |
| Whole scene gzip | 4.20 MB | 2.21 MB | 3.58 MB | 3.60 MB | 3.66 MB |
| Build time (log, wall incl. start) | 39.5 s (40.5) | 32.7 s (36.9) | 37.5 s (44.0) | 32.5 s (39.3) | 36.2 s (37.8) |
| e2e | ALL PASSED | ALL PASSED | ALL PASSED | 1 FAILED with default building; ALL PASSED with FID of another building | ALL PASSED |

All budgets hold (first view <= 3 MB, whole scene <= 12 MB). Every build ran under 45 s even with other agents on the machine. No roof worker timeout or crash in any town. The tiles size is the scene driver: Cluj has the largest scene (4.2 MB), so 1.5 km is not size-limited for these towns. A bigger or denser town would meet the 12 MB limit at about 10,000 buildings (Sighișoara ratio, assumed, not tested).

Other counts: EUBUCCO fill adds 83 footprints (Constanța), 299 (Iași), 509 (Ploiești). EUBUCCO area transfer reaches 20 outlines (Constanța) and 130 (Ploiești) before the height chain; 9 and 127 end as `eubucco_area` (the rest are covered by another method).

Pins: `pipeline/sources.lock.json` now holds RO11, RO21, RO22, RO31, RO42 (`measure.py` and the builds pinned them; they were on disk already) and the five GEDTM30 windows. Committed with Cluj. Downloads: only the five small GEDTM30 windows.

e2e failure, Timișoara: check "selection is the clicked building" (`viewer/scripts/e2e.mjs`). The default building is the OSM building nearest the origin (fid 1047, way/1485943215, gabled). The click landed on its neighbour fid 1046 (way/1485943214, 7 m away, hipped, nearly the same height). This is a picking occlusion between two adjoining houses after the test rotates the view by 15 degrees and tilts it. It is a test fragility, not a scene fault. With `FID=<a freestanding building>` every check passes. The pick test in `lib.mjs chooseBuilding` should avoid buildings with a neighbour within a few metres.

## Cluj-Napoca

Looked at: home, far, b270, overlay, river, stmichael. Other bearings saved, not examined.

Visible faults, ranked as a resident sees them:
1. St Michael's church (relation/12141980) is a 25 m flat-roofed block with the outline of the whole church. No tower and spire (the real tower is about 76 m: not measured here, from memory). It stands alone in Piața Unirii, so the omission is the first thing seen. The OSM height tag exists (`osm_height`), but roofs and the spire need a landmark model.
2. The Orthodox Metropolitan Cathedral (way/202370084) and the other churches are ordinary skeleton roofs of 16 to 21 m; no towers or domes.
3. Someș river and canals: drawn as blue ribbons, fine. The 46 `bridge=yes` ways are flat road ribbons on the ground; no decks. Not distracting at the home view.
4. Two long rows of default-height volumes beside the square (red in the overlay, near the market) look like stripes. Not identified in OSM. 75 default buildings in total.
5. Where outlines are courtyard blocks, the courtyard is a clean void. Good.

Ten missed landmarks (id, name, model height, issue): relation/12141980 Biserica Romano-Catolică Sfântul Mihail (25 m flat; tower and spire); way/202370084 Catedrala Mitropolitană (21.3 m; domes and towers); relation/15427149 Palatul Bánffy (28.6 m flat?); way/242034017 Biserica Reformată de pe Ulița Lupilor (20.2 m, no spire); way/207480864 Biserica Unitariană (16.1 m); way/247586362 Mănăstirea și Biserica Franciscană (18 m); way/202393354 Catedrala Greco-Catolică (16.9 m); way/315268292 Turnul Pompierilor (11.1 m, a tower shape; real tower is taller, not measured); relation/3765284 Primăria (27.9 m flat); relation/2721807 Universitatea Babeș-Bolyai (29.8 m flat). Full list: `.../towns-23/lm-cluj.txt`. Ids come from the osmium area id (`n` odd gives relation `(n-1)/2`, even gives way `n/2`) joined to `buildings.json`; Wikidata ids are in the file.

## Constanța

Looked at: far, home, b90, overlay, coast, port.

Visible faults:
1. **The sea is missing.** In the east and north-east of the scene (more than a third of the area) the Black Sea draws as bare olive ground at about 1 m. The coast, the port basins and the breakwaters read as land. Cause: OSM draws the sea only as `natural=coastline` lines (75 ways in the 1.5 km box, measured). `features.py split_features` (around lines 161 to 162) takes only `natural=water`, `waterway=riverbank` and `landuse=reservoir` polygons. No coastline-to-polygon step exists.
2. Piers, breakwaters and pontoons (`man_made=pier`, 5 ways) have no geometry of their own; roads and paths over the water show as beige strips floating on the land-coloured sea (see `coast.png`).
3. The Casino (way/24786437), Carol I Mosque (minaret) and Genoese Lighthouse: the Casino and the mosque are in the scene as ordinary volumes (I did not look at them closely; the mosque model is 8.6 m with a skeleton roof, no minaret); the lighthouse (way/233094996, 5 m2) is dropped by the 8 m2 minimum piece (`build.py MIN_PIECE_M2`).
4. The port and industrial area in the south-west is a set of flat boxes without cranes, silos or tanks. One large cylinder (silo or tank) draws correctly.
5. Rail land (27 `railway=rail` ways) is not drawn.
6. The `eubucco_fill` blocks (83 added) have flat roofs and rough outlines. They show most in the north-west.

Ten missed landmarks: way/24786437 Cazinoul; way/272825919 Moscheea Carol I (8.6 m); way/268853375 Geamia Hunchiar; way/162658059 Catedrala Ortodoxă Sfinții Apostoli Petru și Pavel; way/24786295 Muzeul de Istorie Națională și Arheologie (the tight listing is in `lm-constanta.txt`; two rows share a neighbour in my join, verify before a spec); way/272823081 Edificiul Roman cu Mozaic; way/272982208 Comandamentul Flotei Navale; way/272823079 Banca Națională; way/272841966 Sinagoga Mare; way/384059661 Biserica Armenească. Not built at all: way/233094996 Farul Genovez, way/383826080 Pescarii statue group (tiny).

## Iași

Looked at: far, home, b180, overlay.

Visible faults:
1. Large civic buildings come out too low and flat: Teatrul Național (way/210661473, 9.0 m, flat roof, 3842 m2), Primăria (way/210665367, 6.0 m flat, 1508 m2) and the library (relation/399264, 12 m flat). These are `osm_levels` conversions that give flat boxes next to 15 to 30 m neighbours.
2. The Metropolitan Cathedral (way/203149116) is a 30 m flat box with no towers; the Trei Ierarhi monastery (way/42251470) and churches are plain 10 to 16 m skeleton roofs.
3. Tram (58 ways) and rail (18 ways) tracks are not drawn.
4. Three round residential towers (`tower` shape) look right.
5. `eubucco_fill` (299 footprints) makes rows of flat-roofed boxes in the outer ring.
6. The Bahlui river is outside the 1.5 km square. Not tested.

Ten missed landmarks: way/203149116 Catedrala Mitropolitană; way/210661473 Teatrul Național "Vasile Alecsandri"; way/210665367 Primăria; way/203082521 Biserica Sf. Spiridon; way/42251470 Sfinții Trei Ierarhi; way/203030855 Biserica Armeană; way/165812504 Catedrala Catolică; relation/399264 Biblioteca Centrală Universitară; way/48994676 Turnul Goliei (9.4 m, `tower`); way/48237814 Biserica Banu. The Palace of Culture does not appear in the candidate list; I did not check whether it lies outside the square. List: `lm-iasi.txt`.

## Timișoara

Looked at: far, home, overlay, theatre.

This is the best-looking of the five: 345 buildings carry an OSM height and many carry roof tags (hipped 121, gabled 93, onion 2, round 7). The tight block structure of the old centre reads well.

Visible faults:
1. Landmarks as plain blocks: Domul (way/191194846, 9 m hipped; wrong height from an OSM level tag), the Serbian Orthodox Cathedral (way/193590680), the Baroque Palace, the Sinagoga din Cetate. No towers or spires.
2. Three landmark buildings (Teatrul Național way/194401985, Military Casino relation/1404334, Castelul Huniade relation/58417) have `building:part` ways that cover them: the parts carry the geometry, and the parent id leaves `buildings.json`. They are in the scene (seen in `theatre.png`) under part ids (for example way/1474078626 at 21 m). See the engine list.
3. The Bega river is at the south-east edge only (a blue strip); no river through the centre fits in the square. Tram (21 ways) and rail (10 ways) are not drawn.
4. Block courtyards are clean voids; the roundabout pond draws as blue. Good.
5. A big park (west) is bare grass with paths. Fine.

Ten missed landmarks: way/191194846 Domul Sfântul Gheorghe; way/193590680 Catedrala Ortodoxă Sârbă; way/194401985 Teatrul Național (parts only); relation/1404334 Military Casino (parts only); way/194845432 Primăria; way/193223062 Palatul Baroc; relation/1404208 Palatul Dicasterial; way/193602657 Sinagoga din Cetate; way/194655131 Biserica Mizercordienilor; relation/58417 Castelul Huniade (parts only). List: `lm-timisoara.txt`.

## Ploiești

Looked at: far, home, overlay.

Visible faults:
1. Palatul Culturii (relation/12044068, 26.9 m flat, 5102 m2) and Halele Centrale (way/40666664, 27 m flat) are huge flat boxes; the Palace has a clock tower and a roof structure in reality.
2. Height quality is the weakest: 48 osm_levels, 2 osm_height, 2585 `eubucco_estimate`, 309 default, 127 `eubucco_area`. The height overlay is nearly all one colour. Some blocks look too tall or too low next to neighbours.
3. `eubucco_fill` adds 509 flat-roofed rough boxes; transfer adds 130. They are visible as a different look in the outer ring.
4. Dense low-rise sprawl is clean. A central boulevard and the Piața Victoriei roundabout draw well. Station and rail yards are outside the square. Tram (2 ways) not drawn.
5. Churches (way/89249570 Catedrala Sfântul Ioan Botezătorul and others) are plain skeleton roofs.

Ten missed landmarks: relation/12044068 Palatul Culturii; way/40666664 Halele Centrale; way/89249570 Catedrala Sfântul Ioan Botezătorul; way/113512088 Muzeul de Artă Prahova; way/917573151 Muzeul Ceasului; way/100307470 Liceul I.L. Caragiale; way/95640885 Gimnaziul Sfinții Petru și Pavel; way/89249572 Biserica Sfinții Împărați Constantin și Elena; way/244995753 Sinagoga Beth Israel; way/100304316 Biserica Sfântul Gheorghe Vechi. List: `lm-ploiesti.txt`.

## Cross-town: what the pipeline handles

- All five build with only a `town.yaml` and an index entry. Solver: 0 timeouts, 0 crashes, 4 errors in 8,000 calls (all caught by fallback 1). Builds in 33 to 40 s. T7 holds (>= 99.0 %). Terrain T1 within 2.4 m.
- EUBUCCO regions RO11, RO21, RO22, RO31, RO42 all load. The match and transfer switches behave as the measured rates predict.
- Rivers as polygons (Someș) and tiled streaming (e2e) work. Flat towns (Constanța, Ploiești, Iași) show no plinth problem (max plinth 5.00 m is the cap).
- Dense old-town courtyard blocks, party walls and OSM roof tags (Timișoara) work.

## Cross-town: what it does not handle, ranked engine work

1. **Sea from `natural=coastline`** (`pipeline/pipeline/features.py`, `split_features`, water branch around lines 161 to 162). Needed for Constanța; also hurts any coastal town. Land lies on the left of the way; build the sea polygon from the clipped coastline plus the square edge. Piers and breakwaters then need a line style.
2. **Rail and tram tracks and rail land** are ignored: `features.py` has no `railway` key. Counts in the 1.5 km boxes: Iași 18 rail and 58 tram ways, Timișoara 10 and 21, Constanța 27 rail, Cluj 6 tram.
3. **Bridges**: 46 `bridge=yes` ways in Cluj, 16 in Iași, 12 in Timișoara. They paint as flat ribbons on the terrain. No deck, no clearance, no pier (`features.py` road branch, no `bridge` or `layer` key).
4. **Landmarks**: every town's ten missed buildings are churches, cathedrals, palaces and civic halls. Churches get skeleton roofs with no towers. Large civic buildings with `building:levels` give low flat boxes (Iași theatre 9 m, city hall 6 m). Next specs should start with the `wikidata`-tagged churches and the central square frontages (lists above).
5. **A parent building vanishes when its parts cover it** (`pipeline/pipeline/build.py`, `build_town`, the "parent remainder" step, around lines 170 to 180): the parent outline minus its parts is empty, so the parent id is missing from `buildings.json`. A landmark override keyed by the parent OSM id cannot find it. Timișoara: way/194401985, relation/1404334, relation/58417.
6. **Tiny features are dropped** by `MIN_PIECE_M2 = 8` (`build.py`): the Genoese Lighthouse (5 m2). Small monuments and statues cannot appear without a rule.
7. **`eubucco_fill` outlines are flat, rough boxes** (`build.py _eubucco_fill`). Acceptable in Constanța (83) but visible in Iași (299) and Ploiești (509).
8. **e2e pick check** (`viewer/scripts/lib.mjs chooseBuilding`, `e2e.mjs`): picks a building with a close neighbour in Timișoara and fails. Choose a building with no neighbour within 10 m.
9. Coordinate note for later specs: the `centroid` in `buildings.json` has the opposite sign for the y axis compared with Stereo 70 northing offsets (Timișoara theatre parts: y = +371 in the file; northing offset is -383). Use the file frame with the viewer `c=` parameter. I lost three shots to this (`coast.png`, `port.png` in Constanța are at wrong spots; the far and home views carry the finding).

## Decided

- Ploiești centre: Primăria Ploiești (building centroid), because Piața Victoriei has no OSM area. Timișoara and Constanța: the named pedestrian polygons (the matrix named Piața Unirii and Piața Ovidiu; no `place=square` exists for them).
- 1.5 km tiled for all: the building counts (673 to 2558) and sizes (<= 4.2 MB gzip) allow it. No town needed a smaller scene.
- `forest: false` everywhere. The 1.5 km boxes hold no `natural=wood` or `landuse=forest` ways except 5 small ways in the Timișoara crop (not looked at). Decision recorded; not a measured claim about woods.
- Switches by the thresholds in the brief; the numbers sit in the first table.
- Branch fast-forwarded to `main` before work, since it lacked Sighișoara and brief 23.

## Measured versus assumed

Measured: all counts, sizes, times, rates, T1, T7, solver values, e2e results, the 75 coastline ways, the missing railway and bridge handling (code grep), and which landmark ids are in `buildings.json`. Seen in pictures: all fault statements. Assumed or not checked: the real height of St Michael's tower (from memory), Palace of Culture details, why two rows are default-height in Cluj, the cause of the Constanța wavy terrain edge, the 12 MB limit at about 10,000 buildings, Iași and Timișoara bridge appearance (seen only in Cluj), the Palatul Culturii (Iași) absence. I looked at home, far and overlay for every town, and at one or two bearings only for Cluj and Iași. The other bearing shots exist but I did not read them.

## Agent time

Not clocked per town. Build start times in the logs: Cluj 01:08, Constanța 01:14, Iași 01:18, Timișoara 01:22, Ploiești 01:26. Cluj includes the centre search, measurement script and tooling (about 30 minutes). Each later town took about 4 to 8 minutes of builds, e2e (about 3 minutes each) and shots, plus reading time. The report and landmark analysis came last.

## What failed

- Timișoara e2e: 1 check failed with the default building (see above). Passes with another building.
- The first landmark join in `lm.py` gave wrong ids (area ids); fixed before the lists above. The Constanța lists were re-run after the fix.
- Three screenshots at wrong coordinates (y sign). Not re-taken for Constanța.
- Not done: reading all four bearings per town; checking Palatul Culturii (Iași) and the Timișoara wood ways.
