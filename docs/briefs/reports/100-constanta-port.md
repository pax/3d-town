# Report 100: Constanța, the full harbour (scene `constanta-port`)

**Result (second build, after the rectangle code of brief 101): the rectangle replaces the square.** Sections 1 to 9 below describe the first build, a 13 km square; they stay as the comparison. Where the two disagree, this section wins.

Square release (first build): `/Volumes/geana/NAS-devbox/3d-cities/work/brief-100/release-aerial/`. Branch `brief-100-constanta-port` (merged with `brief-101-mamaia`, no conflict). Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-100/rect-final/` (107 MB). Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-100/pics-rect/` (square pictures: `pics/`).

## P. Follow-up 2: ground photo, grade, NoData, layer `port-constanta`

Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-100/rect-ortho-final/` (110 MB; two builds identical except `built`). Pictures: `pics-ortho/` (`<view>-2m-{off,100,60}.png`; `moluri-1m-*`, `vechi-1m-*`), `pics-ortho/grade/` (none against neutral).

**P1. Code (point 1).** `aerial.ground_photo` takes the `size_m` pair. The WebP limit is 16,383 px a side; the function raises above it. `ortho.webp` is 4500 x 7500 px at 2 m (3.52 MB) and 9000 x 15000 px at 1 m (12.8 MB, fits). `files.ortho.size` is a `[w, h]` pair for a rectangle and an int for a square. A square scene gives the same bytes: `poiana-brasov` built before and after, `ortho.webp` identical (checked again after the grade change), manifest differs in `built` only. New key `aerial.ground_grade: palette | none | neutral`, default `palette` (today). `none` and `neutral` undo the roof gain (`aerial.grade.gain`) first, so they start from the pixels as fetched. New manifest field `files.ortho.nodata_share`. Contract text is not edited by me: `files.ortho.size` may be a pair; `grade.mode` and `nodata_share` are optional.

**P2. Colour fault.** Palette grade on the port: gain (1.5, 1.8, 1.0), gamma 0.8. The wooded sample is 0.1 % of the box, so the pull went to forest green. The sea was about (88, 120, 80), concrete was yellow. The grade `none` (as fetched, 2.83 MB) has the roof-gain cast: green-blue sea, cream concrete. Neutral, first try (p95 of all pixels, gain 1.30, 1.29, 1.57), turned sea and ground blue. Final `neutral`: one white balance from pale grey pixels (spread of channels at most 20, brightest 10 % of luminance, 571,811 pixels, mean (190.8, 196.1, 185.6)) to 232, gain (1.216, 1.183, 1.25), gamma 0.9. Mean before (61.4, 76.2, 75.8), after (81.3, 97.9, 103.5). Chosen: `neutral`. Sea is dark blue-grey, quays and concrete neutral grey-cream, roofs and grass natural. The roof-colour `grade: {gain: [0.929, 0.826, 0.87]}` of `constanta` is a roof-sample gain for the flight cast; it stays for roof colours. `neutral` is measured on the ground pixels and is separate (net gain of the ground photo from fetched pixels is 1.22, 1.18, 1.25).

**P3. NoData.** The service paints (253, 253, 253) outside its coverage. 31.4 % of the box (`nodata_share` 0.3139) has no photo (offshore, south-east of the box). The old grade turned it pale yellow. Now `ground_photo` marks large flat-grey regions (at least 2,000 px, spread at most 3) as NoData, leaves them out of the grade statistics and fills them with the sea palette colour (120, 160, 182). The viewer ignores alpha; the fill matches the sea of the scene, so the area shows as flat sea colour (light blue-grey, seen in the lower right of `lowsea`). A seam to the darker photo sea remains.

**P4. Pictures (read).** The photo is a clear gain for the port. Containers, ships, cranes, stockpiles, tanks, quay edges, the marina and the old town show. Faults: ships and cranes are painted flat on the ground, and the 3D hull blocks stand beside them; shadows are baked in the photo; tall roofs show only as grey blocks with the photo beside them; the flight seam in the sea is a tonal step; the NoData fill is a flat light area against dark sea. 1 m looks only slightly sharper than 2 m for 3.6 times the size: keep 2 m. Layer is off by default.

**P5. Layer `port-constanta`.** Pinned with `layers-pin` (`pipeline/sources.lock.json`). The file has 966 features: 380 MultiLineString (rail_yard 344, conveyor 19, pier 13, breakwater 4) that `layers.py` skips without an error. In the box 438 reach `layers.json`: storage_tank 240, seamark 100, crane 22, breakwater 22, silo 14, pier 13, lighthouse 8, terminal 7, shipyard 7, port_area 5. The viewer draws them as blue dots (picture `pics-layer/layer-moluri.png`). Missing registry entries: no colour, label or icon per kind in the viewer; not added. The lines (rail yards, conveyors) need a line reader in `layers.py`.

**P6. Checks.** `pnpm test` 182 passed. e2e on `constanta-port`: first view 3.89 MB pass; same 6 aerial FAIL. Cause: the test takes the building nearest the centre with a photo colour (19511, tile 2_7) and reads vertex colours at the home view. With `overview_min_area_m2: 300` that building is not in the overview and its tile is not loaded at home, so the list is empty. Zoomed with tile 2_7 ready it gives `#c6aa7a` and `#694235`. This is a test assumption, not a scene or viewer bug. Pytest: touched files and `tests/test_aerial.py`, `tests/test_rect.py` pass; full `uv run pytest -q`: 740 passed, 31 skipped (1,193 s).

## R1. Box

- `size_m: [9000, 15000]`, `tile_m: 1000`, centre EPSG:3844 (794000, 298500) = lon 28.67242, lat 44.12626: x 789,500 to 798,500, y 291,000 to 306,000. The code accepted the box as measured. It holds the south stubs at y 291.3k to 293k and the Agigea lock.
- The south stubs are the Eforie Nord breakwater (map label "Dig Eforie Nord"), not part of the port proper; the view `dig-sud` shows them.
- Home camera: bearing 270, tilt 45, zoom 0.16, target (-1300, -1300). The old views moved by z -1,000 (the centre moved 1,000 m south). New view `dig-sud`. Seven views.

## R2. Square against rectangle

| | square 13 km | rectangle 9 x 15 km |
|---|---|---|
| buildings | 34,134 | 21,259 |
| tiles | 169 | 135 |
| sea share of the box | 62 % (104.87 km2) | 68 % (92.33 km2) |
| release size | 166 MB | 107 MB |
| build time (aerial) | 541 s and 578 s | 339 s and 345 s |
| photo fetch | 49 pieces, 50 requests, 529 MB | 40 pieces, 41 requests, 381 MB (new folder `constanta-port-v2`) |
| roofs with a trusted photo colour | 14,107 | 9,184 |
| aerial shift (east, north) | -3.50, -2.00 m | -3.25, -2.50 m |
| overview.glb, raw | 16.0 MB | 4.4 MB |
| first view, e2e (town files, gzip) | 4.93 MB | 3.89 MB |
| triangles / draw calls at home | 686k / 438 | 287k / 324 |

- Height methods (rectangle): EUBUCCO estimate 17,169; OSM levels 2,520; EUBUCCO by area 558; OSM height 39; default 973. Largest tile 5.6 MB raw (`0_1.glb`).
- Photo plan, printed before the fetch: 40 pieces (5 columns x 8 rows), 550 Mpx, about 424 MB estimated; limit 60 requests, 1.5 GB. The pipeline stops a run at 300 MB, so the fetch ran twice (28 + 12 pieces). The pieces of the square cannot be reused: the grid differs (13.1 km square: 7 x 7 pieces; 9.1 x 15.1 km: 5 x 8), and a pin names a piece by row, column and bbox. No new code.
- Two builds identical: `diff -rq` shows only `manifest.json`, and the line diff shows only `built`.
- Trees and yard green stay off (as before).

## R3. First view: the keys `cover_mpp` and `overview_min_area_m2`

Files of the first view (gzip; `overview.glb` + cover + terrain + manifest + routes + places), measured on three builds of the rectangle:

| keys | overview.glb | cover | files total | settled (viewer, minus shell) | triangles / calls at home |
|---|---|---|---|---|---|
| default (4, 40) | 2.90 MB | 3.74 MB | 6.70 MB | 8.03 MB | 427k / 347 |
| 8, 150 (as Mamaia) | 1.79 MB | 1.17 MB | 3.02 MB | 4.24 MB | 335k / 344 |
| 8, 300 (chosen) | 1.30 MB | 1.17 MB | 2.52 MB | 3.71 MB | 291k / 341 |

- Chosen: `cover_mpp: 8`, `overview_min_area_m2: 300`. At 150 the files are 3.02 MB (just over the budget); the pictures at 150 and 300 look the same at the home and low views. The port halls are above 300 m2; the small houses of the town are not the subject at the home view.
- The e2e figure for the chosen build is 3.89 MB (it counts `buildings.json` 1,111 kB and `overview.glb` 1,364 kB as first-view files with the viewer of this branch). The strict 3 MB budget still fails; the e2e passes only because the scene is over 12 km (limit 8 MB). `buildings.json` (1.1 MB) is the next item to cut.

## R4. Checks

- `pnpm test`: 182 passed.
- `PORT=5187 TOWN=constanta-port pnpm e2e` with a linked `brasov` release: 180 PASS, 6 FAIL, no script error; the run reaches the end. All 6 failures are the aerial section ("roofs start with the photo colour", "roof switch off gives the palette colour", "roof switch on again", "the colour-source overlay", "a link with x=roof", "a reload keeps the switches"). The square build passed this section. Likely cause (not verified): the test takes the building nearest to the centre with a photo colour and reads its vertex colours at the home view; with `overview_min_area_m2: 300` a small building is missing from the overview. It is a test assumption, not a wrong picture. Mamaia has the same keys; its known e2e fault "a reload keeps the switches" is the same line.
- `pytest`: not run (no pipeline code change).

## R5. Pictures (`pics-rect/`, all read)

Home, phonehome, lowsea, vechi, moluri, rezervoare, sud, digul, canal, digsud. Same places as in the square pictures; the old harbour, the Casino, the Molurile, the tanks, the canal with the lock and the end of the Digul de Larg are the same to the eye.

- Changed: the south of the home view now shows the Eforie Nord shore and the south stubs; the west side shows Agigea town instead of 3 km of city; the scene edge still shows as a flat band at the top and at the sides of the canal view (north edge).
- `dig-sud` (Eforie Nord): a small harbour with an L breakwater, built blocks and parks; reads well. It is a different place from the port.
- Overview buildings under 300 m2 are gone at the far view (home): the town west of the harbour reads as texture with fewer houses; tank groups at the home view are thinner (fewer small tanks).
- Still wrong: cranes (none), the Digul de Larg and the piers as flat strips, ships as blocks, the saw-tooth waterline along quays, the cycle routes and the "Terpit 42 m" label, the phone crop of the home view, the grey band above the north edge in the home view and in the thumbnail (10 KB).

## R6. Verdict and ranking now

The rectangle is the scene to keep: 40 % fewer buildings, 36 % smaller release, a faster build, a smaller photo and a smaller first view, and it holds all of the port and the south stubs. The ranking of section 7 changes: item 2 (rectangle support) is done. Item 1 now is `buildings.json` (1.1 MB) and the 3.89 MB first view; then cranes, mole bodies, waterline, silos, ships, a harbour profile.

---
Branch `brief-100-constanta-port`. Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-100/release-aerial/` (166 MB, linked as `viewer/public/towns/constanta-port`). Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-100/pics/`.

## 1. Measure (pinned OSM extract, EPSG:3844, x east, y north)

- Port land (`industrial=port`, `landuse=industrial`): x 790,645 to 797,438, y 293,728 to 303,778. Constanța Sud - Agigea: y 293,728 to 296,424.
- Main breakwater "Digul de Larg": x 792,683 to 797,438, y 295,702 to 303,313; 37 breakwater ways in all, from y 291,339 (south) to y 308,971 (Mamaia, not part of the port).
- Piers: 27 ways; the Molurile 2, 3, 4, 5 at x 791,500 to 793,620, y 300,042 to 301,967. 26 `man_made=crane` nodes (7 on the Sud quay at x 792,700, y 295,500 to 296,330). 42 silos, 729 storage tanks in the crop. Agigea lock gates: 4 ways at x 789,781 to 790,115, y 295,400 to 295,474. 8 shipyard ways (y 302,500 to 302,840).
- Old town: Piața Ovidiu (792,648 / 303,768), the Casino (792,889 / 303,707), the Tomis marina breakwaters at y 304,100 to 304,530.
- Best box (a rectangle): x 789,500 to 798,500, y 291,000 to 306,000, 17,849 building centroids (9 x 15 tiles of 1 km).

## 2. Shape decision

- `kind: area`, `tile_m: 1000`, `terrain: glo30, cell_m: 20`. Reason: GEDTM30 has NoData over the sea (same as Mamaia). A town scene of 13 km has 676 tiles of 500 m and fails the first view by a wide margin; not built.
- The rectangle (9,000 x 15,000) does NOT build. The first build stopped at `sea.py` `lower_under`: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 751 but size of corresponding boolean axis is 451`. Cause: `lower_under` and `shore_clamp` use `np.meshgrid(terrain.axis, terrain.axis)` (need `terrain.axis_y` for y), and `build.sea_setup` returns `terrain.half`, which raises for a rectangle. The aerial stage also takes a square (`window_bbox`: `cfg["size_m"] / 2`) and `ground_photo` takes one number.
- Built instead: a square of 13,000 m (13 x 13 = 169 tiles), centre EPSG:3844 (794000, 299500) = lon 28.67299, lat 44.13524: x 787,500 to 800,500, y 293,000 to 306,000. It holds the whole port from the Agigea lock to the Tomis marina and the main breakwater. It drops the south breakwater stubs at y 291,300 to 293,000 (3 small ways at x 791,6xx to 792,0xx). A 15 km square (225 tiles) would hold them; not built.
- Cost of the square against the rectangle: the west strip x 787,500 to 789,500 holds about 6,000 more buildings than needed; 62 % of the box is sea. Buildings: 34,134 (the rectangle would have about 18,000 + fill).
- What an area scene loses against `constanta` (town scene 1.5 km, 500 m tiles): aerial trees and yard green (off here: the tree stage holds the whole photo; 26,200 px), landmark views (none in either), tile size 1 km (up to 5.6 MB raw) instead of 500 m, a forest layer that is empty here (1,064 trees by rule, not stored), the viewer treats it as a mountain scene (bike lines 11.5 km, three "peaks" such as Terpit 42 m, car-park places).

## 3. Sources and the aerial fetch

- Terrain: GLO-30, Copernicus tiles already pinned; no download. EUBUCCO RO22: no new fetch.
- Plan printed before the fetch: square 13,000 m + 50 m margin = window 13,100 m, 49 pieces of at most 4,096 px, 686 Mpx, estimated 430 MB (from Mamaia). Measured: 49 pieces, 529,496,113 bytes. Requests: 25 + 25 = 50 (the pipeline stops at 300 MB a run: the first run stopped after 24 pieces with "over the byte limit"; the second run skipped the 24 pieces on disk). Inside the brief limit (60 requests, 1.5 GB). Pinned in `pipeline/sources.lock.json` (49 entries).
- Aerial stage: `roof_colour: true` and the `grade.gain` of `constanta` (same flight; assumed, not measured for this box). Shift east -3.50, north -2.00 m. Roofs: 14,107 trusted, 9,365 from a neighbour, 10,662 palette (of 34,134). Memory: the build did not die (machine has 32 GB). Trees and yard green: off, not tried.

## 4. Numbers (release-aerial)

- Build: 460.6 s cold (no aerial), 291.5 s and 273.8 s warm (no aerial), 541.1 s and 577.9 s (aerial). 0 solver crashes, 8 solver errors, 3,560 roofs on the last fallback.
- Buildings 34,134. Height methods: EUBUCCO estimate 28,937; OSM levels 3,305; EUBUCCO by area 792; OSM height 50; default 1,050. EUBUCCO fill added 8,351 footprints. Roofs: flat 14,334 (aerial run), skeleton 14,256, skeleton_cut 5,078, cone 188 (tanks), others under 30.
- Sea: 104.87 km2 (62 % of the box), 262,959 terrain nodes lowered, 3,509 shore nodes clamped, 36 pier pieces. Bridges: 85 decks.
- Overview: `overview.glb` 16,024,052 bytes, 4,243,337 gzip; `overview-cover.webp` 4,655,450 bytes. Largest tile `2_1.glb` 5,632,132 bytes, 1,263,220 gzip. All tiles: 132,976,492 bytes (38,329,411 gzip). 169 tiles, 29,543 building volumes in the overview.
- First view (e2e): 4.93 MB gzip (cover 4,657 kB of it). The strict 3 MB budget fails. The e2e applies the 8 MB budget of wide area scenes (size over 12,000 m): it passes only because the scene is 13 km. Without the cover the first view is 0.3 MB.
- Home view (first build): 686,493 triangles, 438 draw calls (phone: 433,883 / 321). Other views 21k to 110k triangles, 24 to 57 calls.
- Two builds, no aerial: identical except `manifest.json` `built` (checked line by line). Two builds, aerial: `diff -rq` shows only `manifest.json` differs (not read line by line).
- `pnpm test`: 182 passed. `PORT=5187 TOWN=constanta-port pnpm e2e` (aerial release): 114 PASS, 0 FAIL. The run on the first release had 112 PASS and 2 FAIL ("phone: the tap selected a building", "the tapped building was in the card area"); the failure did not return on the second run: not investigated (the phone tap goes to the screen centre; at the first release it may have hit the sea). Both runs end with a script error: `e2e.mjs:616` waits for the first landing card (`brasov`), which does not exist in this worktree (`viewer/public/towns/brasov` is not built here). This is the environment, not the scene. No full `pytest`.

## 5. Pictures (read one by one)

Files in `pics/`: `home.png`, `phonehome.png`, `lowsea.png` (harbour from the sea, tilt 20), `vechi.png`, `moluri.png`, `rezervoare.png`, `sud.png`, `digul.png`, `canal.png`; `release-aerial/thumb.webp`.

- Home (bearing 270, zoom 0.14): the whole port is in the frame, from the Agigea canal on the left to the old town on the right. Reads well. Faults: the scene edge shows as a hard line on the north and west side (grey background beyond); the thumbnail shows it too; the cycle routes (purple, yellow) and place labels ("Terpit 42 m", "Movila Fortului 45 m") are mountain-scene furniture.
- Phone: the port is cut at the right edge; the phone needs a smaller zoom or a shifted target. Not tuned.
- `lowsea.png` (tilt 20): the best picture. Basins, moluri, the L-shaped Digul de Larg and the town read at once.
- Old harbour and Casino (`vechi.png`): the old town, the Casino block, the pier with the red building and the Tomis breakwater read well. The ship on the quay is an OSM building extruded (a block).
- Moluri (`moluri.png`): quays with pier teeth, warehouses, a row of tanks (round, with roofs), two ship-shaped blocks along quays. Flat apron with faint seams at tile borders.
- Constanța Sud (`sud.png`): a wide flat apron with warehouses and rail; a barge-like block on a quay. No cranes. Pier teeth at the south quay are present.
- Digul de Larg (`digul.png`): the breakwater is a thin flat green-beige strip at sea level (not a tall mole, no armour blocks); the far end is a rounded stub. It is land-coloured, not grey.
- Canal and lock (`canal.png`): reads well: the canal, the two lock chambers, the Administration building, the railway bridge over the canal. The lock gates are not drawn.
- Waterline: mostly clean; a fine saw-tooth along straight quays at the home scale (visible in `home.png` at the Molurile); a few small fragments (floating dots near the Tomis basin at y 304,000) at mid zoom.
- Under water or missing: none of the 27 pier ways is under water; the south breakwater stubs are outside the scene. Cranes: not drawn (the code has no `man_made=crane`). Ships: none, except OSM ship hull polygons that read as plain blocks.

## 6. Verdict

The scene shows what the owner asked for: the whole port reads as a port, with the basins, the moluri, the Digul de Larg, the Agigea canal and the old town. It is not ready for the public host: the first view is 4.9 MB (budget 3 MB), the build uses a 13 km square, and the scene carries mountain furniture. It is a good first release for the owner to judge from the pictures.

## 7. What the harbour needs, ranked

1. First view: the cover texture is 4.66 MB. A smaller or tiled cover (or a 1 km-cell cover only on the land) brings the view under 3 MB. This decides the publication.
2. Rectangle support in the sea code (`sea.py`, `build.sea_setup`) and in the aerial window: removes 40 % of the empty square and about 6,000 buildings of the west strip, and the hard scene edge.
3. Cranes (26 nodes in OSM; 7 on the Sud quay): a parametric portal crane model from the node and its tags. Today nothing is drawn.
4. Breakwater and mole bodies: a grey, raised mole with a slope instead of a flat strip at sea level (`PIER_HEIGHT_M` exists; the Digul de Larg is mapped as a `man_made=breakwater` way, and its prism looks flat from afar).
5. Waterline: cut the terrain mesh along the coast (backlog item "Sea: the waterline is jagged in harbours").
6. Silos and tanks: tanks read well as cylinders; the 42 silos are plain boxes. Low priority.
7. Ships: none; a few ship models at the quays would give life. Lowest priority.
8. A scene profile for a harbour: no cycle routes, no peak and car-park labels, a home camera for the phone.

## 8. What replacing `constanta` by this scene would cost

- The old town loses its 500 m tiles, its aerial trees and yard green, and its `landmarks` path; the first view grows from about 1 MB to 4.9 MB (3 MB budget failed). The overview and the tiles are 166 MB instead of a few MB: a larger upload and a longer first paint on a phone. Build 9 minutes instead of under 2. The recommendation: keep both; link the old town view `vechi` of this scene from `constanta`.

## 9. Proposed lines

- Backlog: "- [ ] Constanța Portul (`constanta-port`, brief 100): built, on the branch; first view 4.9 MB fails the 3 MB budget. Waits for owner: publish as an extra scene, or replace `constanta`?"
- Backlog: "- [ ] Sea code and aerial window for a rectangle (`sea.py` `lower_under`, `shore_clamp` use `terrain.axis` for both axes; `sea_setup` uses `terrain.half`; `aerial.window_bbox` and `ground_photo` take one `size_m`)."
- Backlog: "- [ ] Cranes: `man_made=crane` is not read (26 nodes at the port of Constanța)."
- Log: "2026-12-22, brief 100: the 9 x 15 km rectangle of the port stops in `sea.py` (IndexError 751 against 451). Square of 13 km built: 34,134 buildings, 169 tiles, 4.93 MB first view, 49 aerial pieces (530 MB, 50 requests), roof colour 14,107 trusted. Two builds identical."
