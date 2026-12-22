# Report 99 — Făgăraș: Combinat and Platforma Chimică (bare scene)

Brief: `docs/briefs/99-fagaras-combinat.md`. Branch `brief-99-combinat`. Not pushed. Scratch, logs, pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-99/` (`pics/`, `tools/`, `build.log`, `rebuild.log`, `build2.log`, `e2e.log`). One reader (the agent). No spec, backlog, log, pipeline or viewer-source file was changed. Release: `viewer/public/towns/fagaras-combinat/` (18 MB, in the worktree, ignored by git).

## 1. Measure (OSM extract of the pins, 4 x 5 km box around 45.8029 N, 24.9883 E; relations ignored; `tools/m2.py`)

- OSM buildings in the box: 1650 (33 ha). 1609 are `building=yes`; 20 apartments, 13 house, 4 school, 3 industrial, 1 warehouse. Only 2 have a height tag. No building has `ruins`, `abandoned` or `disused`.
- Platform: the OSM polygon `landuse=industrial`, name "Nitramonia" (w356295132, from CORINE 2006) is 361 ha: x -2611..-142 m, y -1377..+1614 m from the reference point (2.5 km x 3.0 km). The reference point lies at its east edge. A second industrial polygon (w1414691297, 19 ha) and the sewage plant (13 ha) lie at the north-west.
- Inside the platform polygon OSM has 106 buildings (9.4 ha). EUBUCCO has 823 rows (18.3 ha): OSM holds about half of the built area. EUBUCCO classes: 282 rows under 50 m2, 266 of 50-200, 256 of 200-1000, 19 of 1000-3500 m2 (largest 3494 m2, estimated height 11.8 m). All EUBUCCO heights are model estimates.
- `man_made` in the box: 1 chimney node (n12999598582, no height), 7 water-tower nodes (+2 named "Turn de apă" in the town), 1 communication tower. No tank, no cooling tower. 46 `power=tower` nodes.
- Woods: `landuse=forest` 84 ha in two polygons (w86321637 on the platform, 50 ha; w86323239, 34 ha). Farmland 1174 ha. Roads in the box: service 15 km, `highway=construction` 14 km, track 11 km, residential 12 km; rail 7 km.
- The housing estates are mapped: Combinat (place node, 1.5 km west, 1.7 km north of the reference point), Colonia Combinat (0.8 km west, 1.7 km north), streets Oxigenului, Amoniacului, Fochistului, Dulgherului. Villages Râușor (east) and Ileni (south) hold 800 of the 1650 buildings and fall outside the scene.
- How poorly mapped: the platform has 106 outlines for about 820 EUBUCCO footprints. The photo shows more halls than both (section 5). Chimney: one node, no model. No ruins tag anywhere.
- Match rate in the chosen square (`tools/measure.py`, brief 23 rule): 280 OSM outlines; 127 matched one to one (45.4 %); 84 more take a height from the area transfer; EUBUCCO-only area is 57.0 % of the EUBUCCO area (1470 rows). Both switches are far over their limits. In the 4 x 5 km box (half 2500 m): 1679 outlines, 90.6 % matched, EUBUCCO-only 32.3 % (the villages are better mapped).

## 2. Scene

- `towns/fagaras-combinat/town.yaml`: centre 24.97157 E, 45.80875 N (1300 m west and 650 m north of the reference point). 3500 m, 7 x 7 tiles of 500 m (49 tiles, the limit of the brief). `forest: true`. `eubucco_transfer: true`, `eubucco_fill: true`. Aerial stage on (roof colour, trees, yard green). `thumb_camera` over the middle.
- Why 3500 m: the platform (2.5 x 3.0 km) plus the estates at its north edge need 3.0 x 4.2 km; the square code accepts 3.5 km. I chose a centre that holds the whole platform east-west and the estates north-south.
- Cut: the platform south of y -1100 m (about 280 m of empty ground), the suburb Ion Creangă (north, 2.6 km from the reference point) and the village Râușor (east). Assumed from the building grid; not counted exactly.

## 3. Sources and bytes

- Orthophoto (`aerial-fetch`): 4 requests (4 pieces of 3600 x 3600 px), 63,910,327 bytes, pinned in `sources/mapn-rgbs42s70/fagaras-combinat/` and `pipeline/sources.lock.json`. Total 4 requests, about 64 MB; the limit (60 requests, 1.5 GB) is not near.
- Terrain: GEDTM30 window, read and pinned by the build (size in `sources.lock.json`). T1: GEDTM30 449.6 m, GLO-30 453.3 m (difference -3.7 m). The GLO-30 tile was already on disk.

## 4. Numbers (build 221-249 s)

| | |
|---|---:|
| Buildings | 1491 (1210 from EUBUCCO fill) |
| Height method | eubucco_estimate 1338, eubucco_area 84, default 69 (4.6 %), osm_height / osm_levels 0 |
| Roofs | flat 1235 (83 %), skeleton 129, skeleton_cut 127 |
| Solver calls / errors / timeouts / crashes | 256 / 0 / 0 / 0; fallbacks 0; degenerate 0 |
| T7 burial over 3 m / max | 0 / 3.00 m |
| Plinth over 1 m / over 3 m / max | 49 / 1 / 3.89 m |
| Photo fit | shift +1.75 east, +1.50 north; gradient ratio 1.093, accepted, trusted. Re-run in `overlay2.py`: shift (+1.75, +2.0), gain 1.247, sharpness 1.349 (limit 1.08). The shift field is flat at +1.75 in most cells: OSM outlines are too few to fit a field |
| Roof colour | trusted 377 (25 %), neighbour 96, palette 1018 (68 %) |
| Trees | 14,850 found; 9,777 candidates; 1,202 removed under roofs; 4,208 forest trees. Tree stage was not killed; `trees` and `yard_green` stay on |
| Yard green | veg share 85.6 % of the ground |
| Bridges | 5 decks (4 road, 1 rail) |
| Overview raw / gzip | 2,891,476 / 1,035,573 bytes |
| Tiles raw / gzip | 14,854,100 / 5,874,033 bytes |
| buildings.json raw | 703,348 bytes |
| First view, e2e (limit 3 MB) | 2.58 MB |
| Thumbnail | 14,900 bytes (limit 40 KB) |

## 5. Pictures (read by me)

Folder `/Volumes/geana/NAS-devbox/3d-cities/work/brief-99/pics/`: `home.png`, `far.png`, `top.png` (not read), `estates.png`, `estates2.png` (not read), `platform.png`, `hall.png` (not read), `chimney.png`, `overlay.png` (height-source overlay), `fagaras-combinat-overlay-{platform,estates,chimney,west,centre}.png` (photo, OSM outlines at the stored shift, 400 m crops; `west` and `centre` not read), `fagaras-combinat-photo-<name>.png` (the same crops without outlines), `thumb.png`.

- **Home view (zoom 1, one tile).** Scattered halls and sheds, many trees, two ponds, a wood in the south-east. No sign of a works: it reads as a sparse industrial yard. `far.png` is the better first view: the river, the rail yard, the estates at the top, two woods, the platform as widely spaced halls. The thumbnail shows only the north half.
- **Estates** (`estates.png`, `fagaras-combinat-overlay-estates.png`). Good. The five-storey blocks, the schools and the streets match the photo. The big flat space (a former yard, bare ground in the photo) is drawn as grass. Ground colour is one green-grey; the photo ground is bare sand, tracks and ruins.
- **Platform centre** (`platform.png`, `...-overlay-platform.png`). Weak. The photo shows many halls hidden under trees. OSM has 5 outlines in the 400 m crop and EUBUCCO fill adds some. The scene shows a few halls on grass with tree balls. The ruins read as ordinary buildings.
- **Process area** (`...-photo-chimney.png`, `chimney.png`). In the photo, east of the main road: a fan cooling tower with six fans, a round tank (30 m), three round tanks, pipe racks and a dense process plant (the dark rusty block, no roof form), long halls with grey roofs, an electricity building. In the scene: the halls appear as plain boxes (the outlines match: the overlay shows 7 good matches), the cooling tower is a flat slab, tanks, the process plant and the pipe racks are missing. The chimney node draws nothing.
- **Overgrown ground.** The scene draws the ground green only where the aerial green layer says so; dense woods read as tree balls on green-grey ground. In the photo whole halls are under the crowns. The ruins are not visible as ruins.
- **Roof colour.** 68 % of the roofs take the palette (halls under trees give no usable pixels). Grey halls are drawn grey; plausible.
- Weak points: flat roofs on 83 % of the buildings (fill gives flat roofs, report 65); all fill heights are estimates (9 to 12 m for halls).

## 6. Verdict

Builds, identical bytes on a second build, e2e passes except one test (section 8). **Estates and the layout of the platform: good enough to show. The platform as a place: not yet worth a visit.** It reads as a sparse set of boxes on a green field. What the visitor comes for (the cooling tower, the tanks, the process plant, ruined halls under trees) is absent or plain. The scene is honest about what is known: 1210 of 1491 buildings are EUBUCCO guesses.

## 7. What would make it worth a visit (ranked by effect, then cost; nothing built)

1. **A set of hand-set landmarks for the process area** (cooling tower with its six fans, the round tanks, the dark process block, the chimney, the water towers). Effect: highest, the picture of the works. Cost: medium (an `overrides/landmarks.yaml` entry each; 15 to 25 objects, measured on the orthophoto; the chimney height needs a source, the OSM node has none).
2. **Tank, chimney and tower rules from `man_made` tags** (round tank, chimney, water tower as cylinders). Effect: medium (7 water towers, 1 chimney in the box); cost: low to medium (a new rule in the pipeline). Needs tags on the tanks first: OSM has none.
3. **A ruin look** (broken roof, darker walls, ivy colour) for buildings tagged `ruins` or marked by the aerial stage as roofless. Effect: high for the mood; cost: medium to high (needs a ruin signal: OSM has none here; the roof colour stage could flag dark rusty roofs).
4. **Better ground under the platform** (bare sand, concrete yards, tracks from the aerial stage). Effect: medium (the big yard in the estates reads as grass today); cost: medium.
5. **Heights for the halls from the shadows or from the 2.5 D source** (EUBUCCO gives 9 to 12 m for all). Effect: medium; cost: high.
6. **Information layer of industrial heritage** (Nitramonia history, the plants, the estates as a company town). Effect: high for a visitor; cost: low to medium, but the text needs a source that the owner approves.
7. **Hip or gable roofs for fill buildings** (flat today). Effect: low here (the halls are flat or low-pitched); cost: medium.

## 8. Checks

- **Two builds identical:** build 1 (kept in `work/brief-99/build1`), a rebuild into `work/brief-99/rebuild`, and build 3 (after the `thumb_camera` line): `diff -rq` shows only `manifest.json` different; the difference is the `built` line (and the `thumb_camera` block in build 3).
- **`pnpm e2e` (TOWN=fagaras-combinat, port 5186):** all checks pass except one: `aerial: roof switch off gives the palette colour`. Cause (measured from the e2e output): the test building has the photo colour #797b7e and the palette colour #76787b. The test tolerance is 3 per channel, so `!has(c1, photo colour)` fails when the two colours are 3 apart. It is a test-tolerance case, not a scene fault. The scene stays valid. The first view is 2.58 MB, no console errors. I linked `viewer/public/towns/brasov` to the main checkout for the landing test and removed the link after the run.
- **`pnpm test`:** 182 passed.
- No full `pytest` run (as the brief says).

## 9. Not checked

- No second reader; no ground truth. I read the platform, process area and estates crops; I did not read `west`, `centre`, `top`, `estates2`, `hall`.
- The count of OSM relations (multipolygon buildings) is not in the section 1 numbers (7 relations in the crop). The platform polygon is a CORINE import of 2006, not a survey.
- I did not test a size over 3500 m or a rectangular scene (rectangles are for area scenes only).
- The e2e test tolerance case is not fixed (viewer scripts are out of scope).

## 10. Proposed backlog and log lines

Backlog: `- [ ] Făgăraș Combinat (brief 99): landmarks for the process area (cooling tower, tanks, process block, chimney, water towers) from the orthophoto; then a ruin look and ground texture for the platform. Ranked list: report 99 section 7.`
Backlog: `- [ ] e2e: the check "roof switch off gives the palette colour" fails when the photo colour is within 3 per channel of the palette (seen on fagaras-combinat, #797b7e against #76787b). Pick a building with a larger difference.`
Log: `### 2026-12-22 — Făgăraș Combinat (brief 99). Done: scene fagaras-combinat, 3500 m, 49 tiles, 1491 buildings (1210 EUBUCCO fill, 83 % flat), first view 2.58 MB, two builds identical. Hard: OSM holds about half of the built area of the platform (106 outlines against 823 EUBUCCO rows in the polygon); match 45 %, EUBUCCO-only 57 %. Decided: transfer and fill on (limits 90 % and 10 %); 3500 m centred 1300 m west and 650 m north of the reference point.`
