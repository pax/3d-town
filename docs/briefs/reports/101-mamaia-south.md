# Report 101 — Mamaia extended: south and north

Branch `brief-101-mamaia`. Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-101/shots/` (`new/`, `old/`, `fv/`, `thumb.png`). Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-101/rel3/` (`rel4/` is a second build, identical except `built`). Nothing was pushed, deployed or uploaded. The preview host still holds the old 9 km square.

## Pipeline changes (approved by the author after the first report)

1. Sea on a rectangle: `sea.py` (`lower_under`, `shore_clamp`, `edge_skirt`), `build.py` (`sea_setup`), `scene.py` (`gy` from `axis_y`). Before, `pipeline build` stopped with an `IndexError` on any rectangle with a coastline. Tests in `tests/test_rect.py`: a 1,500 x 500 m rectangle with a coast builds its sea nodes and skirt; a 1,500 m square gives the same terrain bytes and skirt as the old code, which the test recomputes inline.
2. Orthophoto for a rectangle: `aerial.window_bbox` and `aerial.pieces` take `size_m` as a pair (columns and rows are counted separately). New key `aerial.source: <name>` (`aerial.source_id`): the folder and the pin names of the photo; default is the town id. Test in `tests/test_aerial.py`: the old Mamaia window and piece `p0_0` are unchanged; the rectangle gives 24 pieces. All 15 pinned windows of the other towns still match (`brasov` 4, `poiana-brasov` 16 pieces, the rest 1). `timisoara` differs from its index with the old code too (its pinned window is larger; the code reuses it).
3. `rasnov` (roofs, trees, yard green on) built with the old and the new pipeline: every file identical except `built`.

## Photo for Mamaia

Plan printed before the fetch: window x 787,450-792,550, y 305,750-320,850; 24 pieces of 3,400 x 3,775 px; limit 40 requests and 600 MB. Result: 24 requests, 285 MB, one at a time with the 3 s pause. Pinned in the new folder `sources/mapn-rgbs42s70/mamaia-v2/` (24 pins in `sources.lock.json`). The old folder `mamaia` (25 pieces, 205 MB) is untouched: the piece grid changed, so no old piece could be reused. Roof colours now cover the whole box: 3,534 of 16,292 trusted (22 %; the old square had 14 %), 3,210 from a neighbour, 9,548 palette; one shift for the box (-3.00, -2.75 m). Trees and yard green stay off: `aerial_green.apply` still reads the whole window at once, there is no tile pass. `aerial.ground_photo` is not made for a rectangle (`ground_photo` takes a scalar size).

## Box (EPSG:3844, measured from the pinned OSM extract)

- New: x 787,500 to 792,500, y 305,800 to 320,800; 5 x 15 km, 75 tiles of 1,000 m. Centre lon 28.630815, lat 44.260871 (790,000; 313,300). `size_m: [5000, 15000]`.
- Old: 9 km square, 81 tiles, centre (789,750; 312,000), 90 % water or empty. New box: 47 % sea.
- South: Parcul Tăbăcăriei (way, y 306,857 to 308,570), Lacul Tăbăcăriei (790,265 to 791,153), Satul de Vacanță (attraction polygon, y 308,045 to 308,587, with Luna Parc), Delfinariu and the microrezervație (y 306,891 to 307,253). South margin 1,050 m (Constanța north).
- North: Mamaia Nord, then the canal, then Năvodari; north margin 750 m past the bridge. The old square also held Mamaia-Sat, Palazu Mare and Constanța north: they are out now.

## The bridge

Candidates (`bridge=yes`, road): (1) Bulevardul Mamaia Nord, secondary, 229 m, way/21094920, x 789,086-789,267 y 319,911-320,052 (44.3212 N, 28.6243 E); (2) Strada Năvodari, secondary, 201 m, way/1441604340 (and 14 m way/1546698685), x 788,740-788,940 y 320,125-320,146; (3) the footbridge Pasarela Mamaia, 426 m, y 310,007 (inside the old box); (4) a track bridge 167 m at y 321,384 (outside the box). All of 1 to 3 are inside. I take (1) as "the bridge": it carries the coast road, which is the one the owner drives into Năvodari, over the Poarta Albă–Midia canal. (2) lies next to it and is drawn too. The viewer draws a bridge as a grey deck, 0.6 m thick, with ramps; no piers (`bridges.py`). In the pictures the deck reads well, with the cycle line on it. OSM gives it no own name: the view is called "Podul Mamaia Nord (Năvodari)".

## Numbers (before = the old config built again with the same pipeline)

| | before | after |
|---|---|---|
| buildings | 7,930 | 16,292 |
| trees (reference rule; the viewer scatters them) | 156 | 0 |
| tiles | 81 | 75 |
| release, raw | 50 MB | 77 MB |
| tiles gzip | 11.89 MB | 17.91 MB |
| overview.glb gzip | 1.13 MB | 2.04 MB |
| first view, gzip, without the page shell | 3.32 MB | 4.80 MB (overview 2.04, cover 1.78, buildings.json 0.79) |
| triangles / draw calls, home view | 240,416 / 223 | 325,125 / 215 |
| roofs from the photo ("trusted") | 1,126 | 3,534 |
| build time | 151 s | 273 s (two builds, identical except `built`) |

The old release on the preview host (older pipeline) has 2.14 MB in the first view and no cover file. Both builds are over the 3 MB budget: the far-view cover (`overview-cover.webp`, 1.78 MB) is new since contract v2.36. The cover of a 5 x 15 km box at 4 m per pixel is the largest part.

## First view: options (measured; the page shell is not counted)

No `town.yaml` key changes the cover or the overview: the cover pixel is the constant `COVER_MPP` (4 m) and the smallest overview footprint is `OVERVIEW_MIN_AREA_M2` (40 m2) in `tiled.py`. `terrain.cell_m` only changes the tiles and a 22 KB grid. So nothing was applied to `town.yaml`. Both are now keys (see the next section). I tested them with a scratch copy of the pipeline (`work/brief-101/pp1`; release `rel-opt`).

| Option | First view | Loses |
|---|---|---|
| now (4 m cover, 40 m2) | 4.80 MB | |
| cover 8 m only | 3.43 MB (cover 0.55 MB) | softer edges of green, water and forest in the far view |
| overview 150 m2 only | 3.87 MB (overview 1.25 MB, 6,220 volumes of 14,342) | sheds and small houses are missing in the far view |
| both (measured, `rel-opt`) | 2.64 MB measured in the files; 2.71 MB in the viewer | both; the triangle count falls from 325k to 238k |
| cover 16 m + 40 m2 (cover from a resize, not built) | about 3.0 MB | too soft |

Pictures: `shots/cmp-mamaia/` (now) and `shots/cmp-mamaia-opt/` (both): `home.png`, `mid.png`, `mid2.png`, `south.png`. At the home view and at 0.25 the two look the same; the far houses are a little sparser. 

## The two keys (author's yes, 2026-12-22)

- `town.yaml`, top level, `kind: area` only: `cover_mpp` (default 4) and `overview_min_area_m2` (default 40). Code: `tiled.build_overview(..., cover_mpp_m, min_area_m2)` and the call in `build.py`. Test: `tests/test_rect.py` (defaults; the two values take effect; explicit defaults give the same PNG).
- The manifest records the real pixel (`files.overview_cover.mpp`, `stats.overview_cover.mpp`: 8.0, size [625, 1875]). The viewer does not read `mpp`: it places the texture by `box` (the tile bounds). No viewer change needed.
- No-key scenes are unchanged: `poiana-brasov` (area) built with the old and the new code, and `rasnov` again: every file identical except `built`.
- `mamaia` now has `cover_mpp: 8`, `overview_min_area_m2: 150`. Final release `rel5` (`rel6` identical except `built`): 6,220 overview volumes (was 14,342); overview 1.25 MB gzip, cover 0.55 MB, buildings.json 0.79 MB: 2.64 MB in the files. In the viewer (without the shell) 3.12 MB settled, of which about 0.4 MB are idle loads (layers, info); the first frame needs about 2.7 MB. Home view: 237,548 triangles, 205 draw calls (before: 325,125 and 215).
- Pictures (`shots/final/`, `shots/seam-mamaia/` with 8 m and `shots/seam-mamaia-4m/` with 4 m): home and the 0.25 view look the same. At the seam between loaded tiles and the far view there is no step in colour. What shows: at zoom 0.6 to 0.7 the far part loses its houses under 150 m2: Năvodari (north-east) and the Constanța edge look clearly sparser. They return when the tile loads.

## e2e: the three failures

- "bearing changed by keys": the script expects `home_camera.bearing + 15`, but the viewer wraps to 0-360: 355 + 15 gives 10. One line: compare with `(manifest.home_camera.bearing + 15) % 360`.
- "phone: the tap selected a building" and "the tapped building was in the card area": the phone check takes the lowest building on screen from the whole `buildings.json`. In a 15 km scene it can be a building whose tile is not loaded (only an overview block), and the tap hits nothing (selected null, y -70). I did not confirm this inside the viewer. One line: keep only candidates near the chosen building, `.filter(([, b]) => Math.hypot(b.centroid[0] - cx, b.centroid[1] - cz) < 300)`, with `cx, cz` from `buildingCentre`. The third failure also fails on the old release; it follows from the second.
- The run stops at the landing step: the first card (Brașov) has no release in a worktree that links only `mamaia`.

## Views

- The four old views moved by (-250, +1,300) m (cx - 250, cz + 1300), so they show the same place. An old link `c=x,z` now shows a place 250 m to the east and 1,300 m to the north of the old one (shift 1,324 m). Old links with a `t=mamaia` and a bearing still open.
- New views: `satul-de-vacanta` (190, 5000), `parcul-tabacarie` (700, 5600, bearing 0), `podul-navodari` (-823, -6681).
- Home view changed: the old one (zoom 0.25) shows 6 km of a 15 km strip. New: bearing 355, tilt 55, zoom 0.085, target (-300, -500): the whole box, strip upright. Setting it was a decision of mine; the old home view is now the card thumbnail (`thumb_camera`, 7 KB).

## Pictures (all read)

- `new/home.png`: whole strip, sea right, lake left. Readable; the strip is thin at this zoom.
- `new/satul.png`, `new/join.png`: Satul de Vacanță reads as a small quarter with houses and the canal; the join with the old edge (y 307,500) has no seam.
- `new/parc-w.png`, `parc-s.png`, `parc-n.png`: Lake Tăbăcăriei is water, with its islands. The park is flat green with paths.
- `new/bridge-w.png`, `bridge-s.png`, `navodari.png`: the canal, both bridges, the stadium and the first blocks of Năvodari.
- `new/nord.png`, `gondola.png`: unchanged in content; the gondola line is a thin black line.

What is wrong: (1) The park has no trees. OSM holds no wood in the box and 27 `natural=tree` points, none in the park; the tree rule uses `natural=wood` and `landuse=forest` only. The aerial tree stage is off and the photo does not reach the park. (2) The fair has no rides and no Ferris wheel: OSM holds one `attraction=roller_coaster` point and the Luna Parc point, and the scene draws only buildings. (3) The ground shows a faint chequer pattern on land (the 20 m terrain grid under the palette; also in the old scene, not checked in detail). (4) Hotels are still low (old fault 2). (5) The cycle line is still loud.

## Checks

- Two builds of the final config (`rel3`, `rel4`): identical, except `built`.
- Full `uv run pytest -q`, run alone: 736 passed, 31 skipped (20 min). `pnpm test`: 182 passed.
- `TOWN=mamaia pnpm e2e` (port 5188, release `rel3`): 110 PASS, 3 FAIL (above), then the landing script error. The same as before the photo.
- `rasnov` before and after the pipeline change: identical bytes except `built`.

## Verdict

The pipeline now builds a rectangle with a sea and fetches a photo for a rectangle; the scene reads well in the south and at the bridge. The first view is 2.64 MB in the files (3.12 MB in the viewer with idle loads), with the two keys. The two new places need most: trees in the park (OSM has none; the tree stage needs the whole-window memory fix first) and fair rides.

## Proposed backlog and log lines

- Done: rectangle with a sea (tests in `test_rect.py`); rectangle photo window and `aerial.source` (test in `test_aerial.py`).
- Done: keys `cover_mpp` and `overview_min_area_m2`; document them in the contract/spec (not done here).
- Backlog: trees in parks (a `leisure=park` rule, or the tree stage by tile); fair rides of Satul de Vacanță.
- Backlog: e2e: bearing wrap, and the phone check for a far home view (the two one-line changes above).
- Log: Mamaia box 5 x 15 km, 16,292 buildings, 77 MB; photo `mamaia-v2` 24 requests 285 MB; roofs 3,534 trusted; first view 3.12 MB in the viewer with idle loads (2.64 MB in the files) with the two keys.
