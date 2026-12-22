# Report 101 — Mamaia extended: south and north

Branch `brief-101-mamaia`. Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-101/shots/` (`new/`, `old/`, `fv/`, `thumb.png`). Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-101/rel1/` (a second build, `rel2/`, is identical except `built`). The preview host still holds the old 9 km square. Nothing was pushed, deployed or uploaded.

## Blocker: a rectangle with a sea does not build (pipeline change needed)

`pipeline build` stops with `IndexError` in `sea.lower_under`: the code builds its grid from `terrain.axis` twice, and a rectangular terrain has a second axis `terrain.axis_y`. Four places must change (patch: `docs/briefs/reports/101-rect-sea.patch`, 14 lines, `git apply --check` passes on this branch): `sea.py` (`lower_under`, `shore_clamp`: meshgrid with `axis_y`; `edge_skirt`: `half` may be a pair), `build.py` (`sea_setup` returns `(hx, hy)`), `scene.py` line 196 (`gy` from `axis_y`). I did not edit `pipeline/`. I built the release with a copy of the pipeline in `work/brief-101/pp/` that holds this patch. Square scenes are not affected (the patch keeps `half` for them). The brief's rule says the real build needs the owner's yes to this change.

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
| first view, gzip, without the page shell | 3.32 MB | 4.72 MB (overview 2.19, cover 1.78, buildings.json 0.69) |
| triangles / draw calls, home view | 240,416 / 223 | 325,125 / 215 |
| roofs from the photo ("trusted") | 1,126 | 701 |
| build time | 151 s | 251 s (two builds) |

The old release on the preview host (older pipeline) has 2.14 MB in the first view and no cover file. Both builds are over the 3 MB budget: the far-view cover (`overview-cover.webp`, 1.78 MB) is new since contract v2.36. The cover of a 5 x 15 km box at 4 m per pixel is the largest part.

## Orthophoto

Not fetched. `aerial.fetch_town` computes a square window from `size_m` and cannot take a pair. A square window for this box is 15,100 m: 30,200 px, 8 x 8 = 64 requests, above the limit of 60. The pinned window (x 785,200-794,300, y 307,450-316,550) covers 61 % of the new box and all of x. South of y 307,450 (the park) and north of y 316,550 (the bridge, Năvodari) the roofs use palette colours. A fix: let `window_bbox` and `pieces` take a pair (about 3 x 8 = 24 requests, about 200 MB). The 5 shift cells are one value (-3.25, -3.0 m).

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

- Two builds: identical, except `built` in `manifest.json`.
- `pnpm test`: 182 passed.
- `TOWN=mamaia pnpm e2e` (port 5188): 110 PASS, 3 FAIL, then a script error at the landing step (the first card, Brașov, has no release in this worktree: a setup limit, not the scene). FAIL 1 "bearing changed by keys bearing=10": the new home bearing is 355, so a key turn of 10 degrees gives 5, not 10 or 0 (test assumes a home bearing of 0 or 270). FAIL 2 "phone: the tap selected a building": the new home view is far out and no building lies under the centre. FAIL 3 "phone: the tapped building was in the card area": also fails on the old release. The same run on the old release: 111 PASS, 3 FAIL (town switch, first view 3.51 MB, phone card). Not fixed (viewer source and scripts are out of scope).

## Verdict

The extension works and reads well in the south and at the bridge. It needs three decisions before upload: apply the sea patch to `pipeline/`; accept a first view of 4.7 MB (or a coarser cover for area scenes); fetch the photo for the rectangle (needs the pair fix) or accept palette roofs at both ends. The two new places need most: trees in the park (aerial tree pass or OSM `natural=tree` plus a park rule) and fair rides.

## Proposed backlog and log lines

- Backlog: rectangle with a sea: apply `101-rect-sea.patch` (`sea.py`, `build.py`, `scene.py`); add a unit test with a rectangular scene and a coastline.
- Backlog: `aerial.window_bbox` and `pieces` for `size_m` pairs; then fetch 24 pieces for `mamaia`.
- Backlog: trees in parks (a `leisure=park` rule); fair rides of Satul de Vacanță.
- Backlog: e2e home-bearing assumption (keys check) and the tap check for far home views.
- Log: Mamaia box 5 x 15 km, 16,292 buildings, 77 MB; first view 4.72 MB; photo covers 61 %.
