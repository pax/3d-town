# Report T08: smaller area scenes (Sonnet agent, 2026-12-21)

Branch `t08-lean` (two commits on `0167b4f`): part A `8561c66`, part B `babe12a`. Contract sections `v2.36` (part A) and `v2.37` (part B), both "proposed" in `docs/specs/scene-contract.md`. Not merged, not pushed, nothing uploaded.

## Result in one table

Transfer is gzip level 6 (node `zlib`, the method of `viewer/scripts/lib.mjs`). "First view" is what the home view fetches: `manifest.json`, the overview files, `buildings.json`, `routes.json`, `places.json`. "Before" is a build of `0167b4f` (HEAD of this branch, with the T07 land cover texture), not the older `mtb/base`: that build has no cover texture (the brief's 3.3 MB for `ovt_*` and 7 MB for the first view are from it).

| | `brasov-mtb` before | after A | after A + B | `poiana-brasov` before | after A | after A + B |
|---|---|---|---|---|---|---|
| First view, raw | 29,862,618 | 24,109,660 | 24,109,358 | 2,833,444 | 1,150,603 | 1,150,559 |
| First view, gzip | 10,351,333 | 7,976,704 | 7,976,266 | 1,254,079 | 555,259 | 555,115 |
| Tiles, raw | 148,191,832 | 148,191,832 | 134,606,944 | 25,680,100 | 25,680,100 | 20,210,724 |
| Tiles, gzip | 60,907,258 | 60,907,258 | 50,429,742 | 14,160,515 | 14,160,515 | 9,930,532 |
| Whole release, raw | 180,074,540 | 174,321,582 | 160,736,392 | 28,903,649 | 27,220,808 | 21,751,388 |
| Whole release, gzip | 71,534,173 | 69,159,544 | 58,681,590 | 15,559,369 | 14,860,549 | 10,630,422 |

- Whole release gzip, `brasov-mtb`: 71.53 MB to 58.68 MB (-12.85 MB, -18 %). First view: 10.35 MB to 7.98 MB (-23 %).
- Whole release gzip, `poiana-brasov`: 15.56 MB to 10.63 MB (-32 %). First view: 1.25 MB to 0.56 MB (-56 %).
- The manifest `gzip_bytes` come from Python `gzip` and are about 5 % smaller than these node numbers. The tile sum in the manifest of `brasov-mtb`: 58.41 MB before, 47.96 MB after.
- The first view of `brasov-mtb` is still 8 MB. Of that: `overview-cover.png` 3.23 MB, `overview.glb` 3.39 MB (the building volumes `ov_` are 2.36 MB of it), `buildings.json` 1.05 MB, `overview-terrain.bin` 0.17 MB. See "Open points".

## Part A: overview terrain as a height grid

**Measured first** (`brasov-mtb`, `ovt_*` nodes of the `0167b4f` build): raw 9,486,984 B: positions 2,182,128, normals 2,182,128, uv 1,454,752, vertex colour 727,376 (white), indices 2,940,600; 181,844 vertices (the grid has 326 x 326 nodes, plus the skirt of every tile on all four sides). gzip of each attribute alone: 2.42 MB. Plus the texture 3.25 MB PNG, which was inside `overview.glb`. `poiana-brasov`: 2,750,664 B raw, 0.73 MB gzip.

**Built.** `overview-terrain.bin`: 28-byte header, then `(n+1)^2` `uint16`; the height is `offset + value * 0.1 m`. `brasov-mtb`: 212,580 B raw, 174,740 B gzip (`poiana-brasov`: 61,980 B, 54,835 B). The viewer (`viewer/src/overview-terrain.ts`) builds one mesh `ovt_<tile>` for each tile of the manifest: positions, normals of the whole grid, uv, vertex colour white, and the skirt on all four sides (the old pieces had it on all four sides, not only on the outer edge: it closes the gap beside a loaded tile; I kept it). The texture is a file of its own (`overview-cover.png`, the same bytes as before): nothing in `overview.glb` uses it any more, and the glTF loader reads only textures that a mesh uses. `overview.glb` of `brasov-mtb`: 20.76 MB to 11.54 MB raw, 9.17 MB to 3.39 MB gzip. A town overview is not changed (the `ovt_` nodes stay).

**Same picture.** Both scenes, home view and two closer views, summer and winter, the "before" data and the "after" data in the same new viewer (it reads both forms): 14 pairs. Mean absolute difference per pixel 0.06 to 0.15 (of 255); 0.003 % to 0.24 % of the pixels differ by more than 8 levels. The pixels that differ lie on ridge lines and on tree edges (a 0.05 m height step, and normals that differ by 0.2 degrees on average because the viewer sums the face normals by area and trimesh by angle). The triangles are the same ones as the pipeline made (checked on three tiles: same vertices within 0.005 m, same triangle set). The picture of the land cover and the skirt did not move. Screenshots: `/Volumes/geana/NAS-devbox/3d-cities/work/T08/shots/` (`<scene>-<view>-beforeF1.png` and `-afterF1.png`; scenes `poiana` and `mtb`; views `home`, `close1`, `close2`, and the same with `-w` for winter), and collages `pair-mtb-home.png`, `pair-poiana-close1.png`.

**Viewer cost.** `parseOverviewGrid`, `gridNormals` and the 169 pieces of `brasov-mtb`: 15 to 30 ms in total (node, 245,050 triangles); `poiana-brasov` 4 to 5 ms.

**Compression of the grid, measured, not used.** Plain `uint16`: 170,742 B gzip. Row delta with zigzag: 136,574. Plane predictor with zigzag and byte planes: 96,058. The saving is 75 KB of 58 MB; I kept the plain form.

**Assumed.** The height step 0.1 m (the brief said 0.1 m or finer). The area weighting of the normals. A client without `createImageBitmap` takes `TextureLoader` with `flipY` false (not tried).

## Part B: forest trees made in the viewer

**Measured first** (`brasov-mtb`, 169 tiles): 554,847 trees in `forest_trees`, 13.32 MB raw (9.0 % of the tile bytes), 10.35 MB gzip when the instance data is compressed alone (17.7 % of the tile gzip). The densest tile has 5,108 trees. In `poiana-brasov`: 224,029 trees, 5.38 MB raw (20.9 %), 4.19 MB gzip (30.2 %). The brief's "about 30 %" is true for `poiana-brasov`, not for the whole `brasov-mtb`, where many tiles lie in town or above the tree line.

**Rule.** In `scene-contract.md` v2.37. The tile has no tree. `manifest.forest` = `{mode: "viewer", spacing_m: 14, seed, cap_per_tile: 6000}`. A square lattice in scene coordinates (not tied to the tiling or to the shape of the wood); position, rank, radius and height of a candidate come from a 32-bit hash of the lattice node (the same function in `forest.py` and `forest-scatter.ts`, golden values checked by both test suites). A candidate stands when it lies in a triangle of the tile layer `forest`, no piste band within 2 m (`pistes`), no road or trail within 1 m (`roads`), no building within 2 m (`roofs`, `walls`, `landmarks`), no water (`water`), and the tile keeps the `cap_per_tile` lowest ranks. The height is that of the `forest` triangle at the point, less 0.35 m. Density (one tree for 14 m x 14 m), size ranges (radius 2.6 to 3.8 m, height 7 to 12 m), the cap and the cut along the bands are the rules that held. These are different trees from before (v2.31 to v2.35), as the brief allowed.

**Result.** `brasov-mtb`: tiles 60.91 MB to 50.43 MB gzip (-10.48 MB, -17 %), 148.19 MB to 134.61 MB raw. `poiana-brasov`: 14.16 MB to 9.93 MB. The viewer makes 548,749 trees for `brasov-mtb` (1.1 % fewer than the 554,847 stored) and 221,695 for `poiana-brasov` (reference rule on exact polygons: 224,065). The agreement is tile by tile within 0 to 4 % (the viewer drops a little more near edges: a mask cell of 1 m and a window one cell wider than the margin).

**Cost in the viewer** (JS time of `addViewerForest`, measured in node on the real tile files and in headless Chromium):
- `brasov-mtb`, all 169 tiles: median 6.1 ms, 95th percentile 19.5 ms; the densest tile (5,119 trees) 5.7 ms; a town tile with 44,000 triangles in the five layers 10 to 25 ms (35 ms once while other jobs ran). Target: under 30 ms for the densest tile: met.
- `poiana-brasov` in Chromium (the first version of the code, before the scan line fill): 21 ms for a tile with 3,800 trees. After the change (scan line fill of the triangles instead of a test for each cell): 5 ms median, 18 ms for the first tile with a cold JIT; in the browser, 4 tiles with 17,363 trees took 29.9 ms in all, 11.3 ms at most.
- So I did not need the fallback of item 3 (quantised positions). If it is needed on a phone: 4 bytes for each tree (`int16` x and z from the tile centre) is 2.2 MB raw for 554,847 trees, plus the height (+2 bytes) or a height lookup; **estimated, not built**.

**Determinism.** Two builds of `poiana-brasov` and two of `brasov-mtb` on the same inputs: every file identical except the `built` time in `manifest.json`.

## Load time and build time (headless Chromium with software GL, this Mac, three runs, median)

| | before | after |
|---|---|---|
| `brasov-mtb` home view, first frame | 2,060 ms | 2,113 ms |
| `brasov-mtb` home view, quiet | 6,602 ms | 6,385 ms |
| `brasov-mtb` view at the densest tile, quiet | 4,060 ms | 4,125 ms |
| `poiana-brasov` home view, first frame | 1,667 ms | 1,650 ms |
| `poiana-brasov` home view, quiet | 4,315 ms | 4,224 ms |
| `poiana-brasov` view with 4 dense tiles, first frame | 1,775 ms | 1,591 ms |
| `poiana-brasov` view with 4 dense tiles, quiet | 5,485 ms | 6,770 ms (5,136 to 6,819) |
| `brasov-mtb` build | 198.3 s | 193.3 s |
| `poiana-brasov` build | 43.1 s | 30 to 46 s (other jobs on the Mac) |

The time is dominated by software rendering, and it is noisy (the spread of the "quiet" time of the four-tile view is 1.7 s). I see no change that I can tell from the noise. Over a real network the saved bytes count: 2.4 MB less for the first view of `brasov-mtb`, 1 MB less for each loaded dense tile.

## Tests

- `uv run pytest -q` in four parallel runs: 110 + 100 + 92 + 424 = 726 passed, 31 skipped, 0 failed (the file `test_tiled.py` has 7 new or changed tests: grid, cover file, hash values, lattice, reference scatter, area release without trees).
- `pnpm test`: 173 passed (17 new: `overview-terrain.test.ts`, `forest-scatter.test.ts`). `pnpm build`: ok.
- `TOWN=fixture-area pnpm e2e`, `TOWN=poiana-brasov pnpm e2e`, `TOWN=fixture-tiled pnpm e2e`: ALL PASSED (poiana once failed one toast check while two e2e runs shared the Mac; it passed alone).
- `fixture-area` was rebuilt with `python -m pipeline --fixture`: `manifest.json`, `overview.glb`, `tiles/0_0.glb` changed; `overview-terrain.bin` and `overview-cover.png` are new. `fixture`, `fixture-py` and `fixture-tiled` are byte-identical to `main`.

## Things I changed that the brief did not name

- `viewer/src/main.ts` `screenOf` (a test helper that gives the click point of a building) aims 0.37 m east and 0.23 m south of the centroid. Reason: the centroid of a gabled roof lies on the ridge, an edge of two triangles; after part A the camera target moved by 0.01 m (heights in 0.1 m steps) and the e2e click of `fixture-area` fell between the two triangles. It was luck before, not a rule.
- `scripts/htaccess.template`: `.bin` type and compression, and the one-year cache for `overview-terrain.bin` and `overview-cover.png` (without it the grid would not be compressed on the host).
- `viewer/src/lod.ts`: the first-view budget counts the two new files.
- `trails.md` section 4: one sentence about the grid and the trees. No rule changed.
- `forest.py` keeps `scatter`, `cap_per_tile` and `sizes` (towns still use them).

## Open points

1. **The cover texture is now the biggest file of the first view** (3.23 MB of 7.98 MB for `brasov-mtb`; it was already in the 9.2 MB before). Lossless WebP with `exact=True` (the RGB under alpha 0 must stay: `lossless` alone destroys it, measured) is 2.02 MB; the viewer reads WebP in the same way. A coarser texture for a large scene (8 m for each pixel) would save more but changes the picture. Not done: it is a separate decision.
2. **The overview building volumes `ov_` are 2.36 MB gzip** in `brasov-mtb`, 24 % of the first view. Not touched.
3. The contract numbers v2.36 and v2.37 are mine; the author gives the final numbers at the merge. The T08 line in `docs/backlog.md` of the main checkout (not committed there) is `[~]`; my line replaces it.
4. `brasov-mtb` is on the branch `mtb`, not in this branch. I built it from `git show mtb:towns/brasov-mtb/town.yaml` and the pin of `sources.lock.json` from that branch, kept uncommitted and removed at the end. The private MTB trails (`pipeline mtb`) are a step after the build and are not tested here.
5. A tree at a tile border does not see a building of the neighbour tile (a building belongs to one tile by its whole outline): a tree may stand within 2 m of such a wall. Rare; not measured.
6. Not tried: a real GPU, a phone. The 30 ms target is a headless number.
