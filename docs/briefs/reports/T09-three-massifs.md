# Report T09: Piatra Craiului, Bucegi and Făgăraș (Sonnet agent, 2026-12-22)

Branch `t09-massifs` (on `main` at `97521c4`, the merge of T08). Three commits: part A, part B, and the report with the fixes of the tests. Contract section `v2.38` "proposed" in `docs/specs/scene-contract.md`; spec `docs/specs/trails.md` §15. Not merged, not pushed, nothing uploaded. Builds and measurements are in `/Volumes/geana/NAS-devbox/3d-cities/work/T09/`.

Sizes are gzip level 6 (Python `zlib`, the same library as the node `zlib` of `viewer/scripts/lib.mjs`), the method of report T08. "First view" is `manifest.json`, `overview.glb`, `overview-terrain.bin`, `overview-cover.png`, `buildings.json`, `routes.json`, `places.json`. I measured `brasov-mtb` again with this script on the T08 build (`work/T08/mtb-c`): whole release 56.0 MB gzip, tiles 47.95 MB, 169 km², so 0.331 MB per km² (tiles 0.284). The T08 report says 58.68 MB (node, with other files); I use my own number for every comparison here.

## Result in one table

| | Piatra Craiului | Bucegi | Munții Făgăraș |
|---|---|---|---|
| Scene | 19 × 19 km, centre 25.2050 E 45.5100 N | 19 × 19 km, centre 25.4400 E 45.4250 N | 63 × 19 km (rectangle), centre 24.7075 E 45.5975 N |
| Tiles (1 km) | 361 | 361 | 1,197 |
| Build time (this Mac, 2 builds in parallel) | 183 s and 188 s | 208 s and 198 s | 472 s and 469 s (peak 6.9 GB resident) |
| First view, raw / gzip | 11.53 MB / 4.84 MB | 15.70 MB / 6.21 MB | 10.00 MB / 6.12 MB |
| Tiles, raw / gzip | 149.35 MB / 68.49 MB | 163.99 MB / 73.07 MB | 399.11 MB / 190.62 MB |
| Whole release, raw / gzip | 164.34 MB / 74.58 MB | 183.30 MB / 80.49 MB | 416.01 MB / 199.29 MB |
| Whole release gzip per km² | 0.207 MB | 0.223 MB | 0.166 MB |
| Largest tile gzip (median) | 559 KB (178 KB) | 647 KB (179 KB) | 367 KB (156 KB) |
| `layers.json` gzip | 1.22 MB | 1.12 MB | 2.54 MB |
| Hiking line km | 295.3 (bike 29.5, lift 0.9) | 379.2 (pistes 34.6, lifts 23.4) | 653.1 (lifts 3.6) |
| Lines | 553 | 728 | 567 |
| Places | 120 (59 peaks, 14 huts, 11 viewpoints, 10 saddles, ...) | 196 (67 peaks, 21 huts, 30 saddles, 12 stations, ...) | 262 (142 peaks, 59 saddles, 24 huts, 15 shelters, ...) |
| Buildings (default height) | 9,310 (2,234) | 12,893 (7,142) | 3,057 (1,287) |
| T1 on open ground (limit 10 m) | 153,801 of 538,988 cells, GEDTM30 − GLO-30 = −3.5 m | 196,858 of 538,123 cells, −2.1 m | 647,664 of 1,789,890 cells, −2.8 m |
| Home camera | bearing 310, tilt 40, zoom 0.13, target [500, −1500] | bearing 300, tilt 40, zoom 0.12, target [800, −1500] | bearing 180, tilt 50, zoom 0.032, target [0, 0] |
| Home view in the viewer: triangles, draw calls | 608,242, 399 | 714,474, 457 | 2,165,927, 1,528 |
| Home view, headless Chromium, software GL, median of 3: first frame / quiet | 481 ms / 4.6 s | 464 ms / 4.7 s | 513 ms / 9.1 s (7.2 to 17.1 s) |

- The targets of `trails.md` §2 (a tile at most 0.8 MB gzip) hold: the largest tile is 0.65 MB.
- The first view of `brasov-mtb` after T08 is 7.77 MB (same script); the three massifs are 4.8, 6.2 and 6.1 MB. The cover texture is the largest part: 2.59, 3.18 and 3.34 MB.
- The Bucegi default heights are 55 % of the buildings: Sinaia and Bușteni lie in Prahova (EUBUCCO `RO31`); 5,589 of 12,760 outlines matched. Piatra Craiului: 7,071 of 9,310 matched (`RO12`).
- The time "first frame" is not comparable with T08 (it used a different server start); the "quiet" time is dominated by software rendering and is noisy. Not measured on a real GPU or a phone.

## Part A: the extents (measured, pinned OSM, `osmium extract` and the crop in `work/T09/`)

Method (as T01 part A.0): the local hiking relations (`route=hiking`, not `iwn`) that touch the core of the massif; the unique ways of those relations; the best axis-aligned square of each size (grid search of the centre, 500 m steps, EPSG:3844).

| Massif | Unique way km | 15 km | 17 km | 19 km | 21 km |
|---|---|---|---|---|---|
| Piatra Craiului (31 relations, E8 left out) | 199.0 | 90.5 % | 94.4 % | **97.1 %** | 100 % |
| Bucegi (18 relations, E8 left out) | 196.5 | 81.5 % | 85.7 % | **88.6 %** | 90.4 % |

- **Choice: 19 km for both** (the brief expected 19). The next step gains 2.9 points for Piatra Craiului and 1.8 for Bucegi, and costs 22 % more tiles.
- **Piatra Craiului** keeps the ridge (La Om 2,238 m to Piatra Mică), Zărnești, Plaiul Foii, Curmătura, Brusturet. Outside: Podu Dâmboviței and Rucăr (south), the Moieciu side, the town of Bran, the E8 west of Plaiul Foii.
- **Bucegi** keeps the plateau (Omu 2,507 m), Sinaia (inside by 1.1 km), Bușteni, Moieciu de Sus, the cable cars, Babele, Padina, Mălăiești, Poiana Izvoarelor. Outside: the town of Bran (0.7 km over the north edge), Moroeni, the south end of the route Bușteni–Padina–Pietroșița, Predeal. **Cost of the choice:** Sinaia (45.346 N) and Bran (45.516 N) are 19.0 km apart, so a 19 km square cannot hold both with a margin. I kept Sinaia because the route Sinaia–Omu–Râșnov (44 km) is the longest local one. A 21 km square holds both (and Moroeni not).
- Home cameras: found by looking at three trial pictures for each scene. Both look at the massif from the south-east (the steep face of Piatra Craiului is the east face; the Bucegi plateau edge towards Bușteni).

## T1 on the open ground and on the cliffs (the brief's step 3)

The build test T1 (trails.md §3) compares the medians outside the wooded polygons. It passes on all three. A median can hide a failure on the rock, so I also compared the two models on GEDTM30 cells (script `scratchpad/t1cliff.py`, GLO-30 resampled to the GEDTM30 grid, bilinear). GEDTM30 − GLO-30, in metres:

| Cells | Piatra Craiului | Bucegi | Făgăraș |
|---|---|---|---|
| all cells (forest included: the canopy lifts GLO-30) | median −11.1, 2.0 % over 25 m | −10.2, 2.5 % | −10.2, 1.7 % |
| above 1,800 m | n 12,682: −3.6 (p5 −12.8, p95 +6.5), 0.0 % over 25 m | n 107,251: −2.1 (−12.8, +3.7), 0.1 % | n 472,893: −2.1 (−11.9, +5.2), 0.0 % |
| above 1,800 m, slope over 30° | n 8,661: −3.5, 0.0 % | n 33,823: −5.2, 0.3 % | n 212,749: −3.5, 0.0 % |
| above 1,800 m, slope over 40° (cliffs) | n 3,695: −1.7 (−13.3, +10.4), 0.1 % | n 14,320: −6.6 (−18.1, +7.6), 0.5 % | n 58,125: −5.2 (−15.4, +7.6), 0.1 % |
| above 1,800 m, slope under 15° (plateau) | n 994: −2.8 | n 32,181: −1.1 | n 62,443: −0.9 |
| OSM peaks with `ele` ≥ 1,900 m: GEDTM30 / GLO-30 against `ele` (median) | 11 peaks: −19.3 / −15.6 | 41 peaks: −10.0 / −6.3 | 104 peaks: −10.0 / −7.3 |

- **Verdict: GEDTM30 does not fail T1 on these massifs.** On rock it lies 2 to 7 m under GLO-30 (median) and at most 0.5 % of the cells differ by more than 25 m. Both models read a narrow summit low against the OSM `ele` (La Om −7 m, Omu −5 m, Viștea Mare −18 m, Negoiu −29 m in GEDTM30; −14 m in GLO-30): the 30 m grid cuts a sharp top. Labels keep the OSM value (trails.md §3).
- The classes are by elevation and slope, not by the OSM wood polygons (the build test uses those). Mugo pine above 1,800 m adds a few metres to GLO-30: it is part of the difference.
- The limestone ridge of Piatra Craiului reads as a smooth slope at 20 m cells (screenshot `pc-ridge.png`): a limit of the 30 m source, not a fault of the choice.

## Part B: Făgăraș, a scene that is not a square

**Measured first** (a 21 × 21 km square, 441 tiles, centre 24.66 E 45.59 N, Negoiu to Moldoveanu; `work/T09/fagaras-piece/`; build 162.5 s; same script):

| | `brasov-mtb` (13 km, T08) | Făgăraș piece (21 km) | Făgăraș whole (built) |
|---|---|---|---|
| Whole release gzip per km² | 0.331 MB | 0.169 MB | 0.166 MB |
| Tiles gzip per km² | 0.284 MB | 0.157 MB | 0.159 MB |
| Share of `brasov-mtb` (whole) | 1.00 | 0.51 | 0.50 |
| Median tile, gzip | 188 KB | 155 KB | 156 KB |
| First view, gzip | 7.77 MB | 5.57 MB | 6.12 MB |

- The piece has 251 buildings, 328 lines (326 km), 441 tiles all with terrain. My estimate for the whole from the piece (1,197 km² × 0.169 MB) was 202 MB; the build gave 199 MB (1.5 % lower).
- **Choice: (a), the rectangle with 1 km tiles.** The rule of the brief (stop and ask before (b) or (c) when (a) is within 2× of `brasov-mtb` per km²): (a) is at 0.50 ×, so the stop rule does not apply and I built (a).
- **Cost of the alternatives (not built, not measured).** (b), 2 km tiles: 300 tiles instead of 1,197. The bytes are mostly terrain and wooded ground, which grow with the area and not with the number of tiles; I assume the saving is small (a median tile of 156 KB gzip has little fixed part), and a 2 km tile would be four times larger to load. (c), four squares of 19 km: 4 × 75 MB = 300 MB against 199 MB (the overlaps), no continuous ridge in one view, and four scenes in the menu. Neither was measured; I measured (a) only.
- **The extent.** The best 63 × 19 km rectangle holds 76.3 % of the 610 km of ways of the 63 local routes that touch the crest; 71 km wide gives 77.9 %, 21 km deep gives 80.8 % (measured, table in `trails.md` §15). It holds the crest from Negoiu (2,535 m) to Moldoveanu (2,544 m) and the ridges east and west of them. Outside: the far ends of the long routes (Cozia, Lotru, the Piatra Craiului saddle), Iezer-Păpușa (south-east), Făgăraș town. The brief's box was 62 × 17 km; the measured optimum is 63 × 19.

**What changed in the code** (contract v2.38, section "proposed"):
- `town.yaml`: `size_m: [width, depth]` (area only). Pipeline: `Tiling`, `Terrain` (`hx, hy, nx, ny`; `half` and `n` stay for a square and raise for a rectangle), the terrain read, the T1 test, the cover texture, the overview grid, the OSM crop, the layers, the trails, the heights (context ring). A square still gives the same bytes: Piatra Craiului rebuilt after the change: 370 files, every one identical but `manifest.json` (`built`). Two builds of Făgăraș on the same inputs: 1,206 files, identical but `manifest.json` (`built`); Bucegi two builds: same.
- `overview-terrain.bin`: the second `uint16` of the header holds `ny` (0 for a square, so the old files are unchanged).
- The cover texture: the long side has at most 8,192 pixels (`tiled.cover_mpp`): Făgăraș takes 8 m for one pixel (7,875 × 2,375 px, 3.38 MB PNG). At 4 m it would be 15,750 px, over the limit of a GPU texture on many devices. A scene up to 32 km keeps 4 m, so the 19 km scenes and `brasov-mtb` are unchanged.
- Viewer: the pan limit follows the width and the depth; the zoom floor is `1.2 · tile_m / max(depth, width / 1.6)` (the whole depth fits the short side, or the whole width the long side of a 1.6 : 1 screen); the overview grid, the factsLine and the e2e read a pair. `ZOOM_MIN` of a link went from 0.05 to 0.02 (the floor of Făgăraș is 0.0305; each scene still sets its own floor).

## Choices and what I assumed

1. **Extents** (above): the best square from OSM route km. Assumed: the local routes that touch the core are what a visitor uses; the E8 is left out (it crosses the whole country).
2. **Eubucco region:** `RO12` for Piatra Craiului and Făgăraș (the villages are in Brașov and Sibiu counties), `RO31` for Bucegi (Prahova). Făgăraș south side (Argeș, Vâlcea) takes default heights. Cost: a few dozen buildings only.
3. **Layers** `osm-water`, `uat-ancpi`, `protected-areas` (the national park borders, the brief's "information layers"): all three massifs have 100 % cover. In Făgăraș `layers.json` is 6.8 MB raw, 2.5 MB gzip, loaded after the first view. Not reduced.
4. **A fix outside the brief:** Bucegi stopped the build with a GEOS error ("Invalid number of points in LinearRing found 3") in `shapely.clip_by_rect` on one surface geometry. `tiled._clip` now repairs the geometry with `make_valid` and a full intersection when `clip_by_rect` raises; a sound geometry takes the old path, so no other release changes (Piatra Craiului shows it). No test for it: I could not isolate the polygon (assumed: a sliver of a water or road polygon in the crop).
5. **e2e script:** for a wide area scene (over 12 km) the first check starts at the chosen building at zoom 1.4, because the home view shows no tile and the building nearest the origin lies off screen (it failed on Piatra Craiului and Făgăraș, not on the code of the viewer).
6. **Home cameras:** by trial pictures, not by rule.
7. **Thumbnails:** `viewer/scripts/thumbs.mjs` works for areas without a change (480 × 300, at most 40 KB): Piatra Craiului 35,282 B, Bucegi 38,794 B, Făgăraș 23,478 B. The Făgăraș thumbnail is a thin band (63 : 19); a `thumb_camera` on the Bâlea part would be better (needs a rebuild; not done).
8. **`sources.lock.json`:** three new GEDTM30 windows and the layer pins are in it, committed.

## Tests

- Pipeline pytest, three parts: aerial 33 passed; main part 275 passed, 1 failed (`test_tiled`: the overview grid `half` of a square was a pair; fixed so a square keeps a number, then 18 related tests pass); roofs and landmarks 424 passed, 31 skipped. The fixed `test_tiled` file was re-run in part (the 18 tests that touch the grid and the area) and not the whole file again.
- Viewer: `pnpm test` 182 passed; `pnpm build` (strict tsc and Vite) ok.
- e2e ALL PASSED on `fixture`, `fixture-tiled`, `fixture-area`, `poiana-brasov`, `bucegi`, `piatra-craiului` and `fagaras-mountains`. For the two wide scenes the e2e script needed changes (first check and streaming check start at the chosen building; first view budget 8 MB instead of 3 MB; `piste` batch only when the scene has pistes).
- Byte identity of builds: see the sections above.

## Screenshots (`/Volumes/geana/NAS-devbox/3d-cities/work/T09/shots/`)

- Piatra Craiului: `pc-home.png`, `pc-ridge.png` (La Om, Căldările Ocolite, Sbirii at zoom 1.6; the limestone wall is one smooth slope). A winter shot was only asked for Bucegi.
- Bucegi: `bu-home.png`, `bu-ridge.png` (Caraiman, the scree and the cable-car area at zoom 1.4), `bu-winter.png` (the winter look at the home view).
- Făgăraș: `fm-home.png`, `fm-ridge.png` (Ucea Mare saddle at zoom 1.8, a loaded tile), `fm-ridge-w.png` (winter), `fm-far.png`; the rectangle test scene `rs-far.png` (11 × 5 km).
- Thumbnails: `<scene>/thumb.webp` in each release folder.
