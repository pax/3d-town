# Report 48: yard green as a terrain tint

Code: `pipeline/pipeline/aerial_green.py` (`render_tint`, `fit_layers`), `export.py` (`add_tint`, `tint` argument of `_glb`, `_glb_v2`, `write_release`), `tiled.py`, `scene.py`, `build.py` (hand the tint to the writer), `viewer/src/town.ts` (`tintMaterial`). Test: `test_yard_green_is_a_terrain_tint_texture_with_texcoords`. Picture script: `viewer/scripts/tint48-pics.mjs`. Scratch: `/Volumes/geana/NAS-devbox/3d-cities/work/tint-48/` (`pics/`, `base/` = switch-off builds, `s/` = measure scripts).

## Step 1: measurement

- Terrain grid: `CELL_M = 10 m` for a tile (51 x 51 nodes per 500 m tile) and for a schema 1 scene. The overview has 20 m cells.
- A vertex colour on a 10 m grid blurs a 6 m yard: a yard is smaller than one cell, so its colour spreads over four cells and gets a weak tone. Design (a) on the existing grid is not acceptable.
- Finer grid (Cluj tile 1_1, terrain layer only, gzip level 6; bilinear heights, so this is an order of magnitude, not an exact value): 10 m: 63 KB (the real tile terrain is 70 KB); 5 m: 249 KB; 2.5 m: 1010 KB; 2 m: 1562 KB. A tile grows 3.5 times at 5 m. A tile is about 1.4 MB, so the budget (10 % = 140 KB) does not allow even 5 m. A finer grid only where yards lie needs T-junction repair; I did not build it.
- Design (b), measured on the same tile: texture coordinates cost 8.5 KB gzip per tile (2.5 bytes per vertex; interleaved u, v floats compress badly; rounding them to 1/4096 saved only 50 bytes, so I did not keep it). The empty palette PNG costs 128 bytes. A PNG with yards costs 9 KB (Sibiu scene) to 47 KB (Cluj, 9 tiles), 141 KB (Brașov, 25 tiles). Before: about 5 gzip bytes per m2 of green.

## Step 2: design chosen: (b), texture on the terrain

- The terrain layer of a tile (or the scene) gets `TEXCOORD_0` and a `baseColorTexture`: a 2-colour palette PNG, 1 m per pixel (500 x 500 for a tile), row 0 is the north edge. Pixel = 1 where the kept yard polygons cover the pixel centre.
- The texel is a multiplier: `lin(green) / lin(terrain base colour)`, coded in sRGB (214, 252, 214). The viewer multiplies the vertex colour by the texture, so the yard keeps the ground noise and slope tint of the vertex colour. This works because the green is darker than the terrain in every channel. Cost: on a slope above 12 degrees the yard is a green-tinted rock colour, not the pure green. Not checked in a picture on a steep yard.
- Viewer: the terrain mesh of a tile with a texture gets its own copy of the shared terrain material with `map` set (the loader provides the texture); `disposeTree` frees it with the tile. 16 lines. No shader code, no layer toggle.
- Budget: patches are ranked with the crowns by area per gzip byte as before. Patch cost = share of the PNG by outline length, plus once the 8.5 KB of coordinates. After the choice the real cost (terrain with and without texture, gzipped) is measured, and the lowest-ranked patches go until the budget holds.
- Roads, squares, water and footprints keep their colours: the yard polygon is the same unmapped-ground polygon as before; only its draped mesh is gone. OSM green stays in the `green` layer. Overview: no tint (not free: the PNG is per tile and the overview terrain has 20 m cells; it keeps its colours as before).
- The switch is still `aerial.yard_green`.

## Numbers per town (gzip level 6, all GLB files of the release)

Switch-off = same build with `yard_green: false` (trees on). Main = release of main (brief 46, yard as draped mesh).

| Town | switch-off | main (mesh) | tint | growth main | growth tint | worst file (tint) | green m2 kept main | tint | candidates |
|---|---|---|---|---|---|---|---|---|---|
| Sibiu (scene) | 1 076 712 | 1 156 829 | 1 105 476 | +7.4 % | +2.7 % | +2.7 % | 24 313 | 37 252 | 37 252 |
| Oradea (scene) | 785 776 | 842 701 | 817 436 | +7.2 % | +4.0 % | +4.0 % | 19 883 | 45 456 | 45 456 |
| Cluj | 3 938 507 | 4 193 966 | 4 067 894 | +6.5 % | +3.3 % | +5.4 % | 89 309 | 280 365 | 280 365 |
| Timișoara | 3 602 008 | 3 830 625 | 3 735 699 | +6.3 % | +3.7 % | +6.0 % | 76 508 | 278 035 | 278 035 |
| Brașov | 9 189 058 | 9 805 469 | 9 545 282 | +6.7 % | +3.9 % | +6.2 % | 237 043 | 957 480 | 981 340 |

Growth is against the switch-off build and includes the crowns. All towns stay under 10 % and under the 8 % target. Every candidate is kept except in Brașov (97.6 % kept): there, tiles with many crowns hit the budget. Green kept: 1.5 to 3.7 times more than before.

PNG bytes: Sibiu 9 415, Oradea 10 652, Cluj 47 513, Timișoara 53 088, Brașov 140 999 (manifest `stats.aerial.trees_green.tint_png_bytes`).

## Byte checks

- Switch off, new code against old-code builds with `yard_green: false`: Sibiu (3 files), Oradea (3), Cluj (12): all identical, manifest identical except `built`. Sighișoara against the main release: identical. Timișoara and Brașov: not repeated (same code path).
- Two builds with the switch on: Sibiu and Cluj: every file identical, manifest identical except `built`. Not run for Brașov, Timișoara, Oradea.

## Tests

- Full `uv run pytest -q`, alone, after the last code change (7d9cc9b): 520 passed, 30 skipped, 16 min 42 s.
- `pnpm test`: 55 passed. `pnpm build`: ok. e2e and first view: see the end of this file.

## Pictures

Folder `/Volumes/geana/NAS-devbox/3d-cities/work/tint-48/pics/`; before = main release, after = this build; same camera (bearing 30, tilt 55). Files `<name>-before.png` and `<name>-after.png`: `brasov-yards` (zoom 6, x -150, north -310), `brasov-yards-far` (zoom 4), `brasov-hill` (zoom 5, bearing 60, x 450, north -110), `cluj-yards`, `cluj-seam`, `sibiu-hall`. I read the pictures I list:

- Brașov yards: before, the yards between buildings are bare ground; after, soft green patches in the yards and a few at the road edges. Better: more yard green. Edges are soft (about 1 m), no stair-steps visible at this zoom.
- Brașov hill (the meadow beside the old wall): before, one clean green rectangle (the only patch the budget kept). After, the whole meadow shows mottled green with bare gaps, as in the aerial mask. The old clean rectangle is now part of the mottled area. This looks noisier than before; it is the mask, not a bug. A smoother mask would be a change of the extractor (brief 47 area), not done.
- Sibiu hall area: green fills the park; the hall footprint (flat tan) stays tan; no green leak on the roads that I can see.
- Cluj yards: green strip along the building row at the right, as before but more complete. A thin olive strip next to the road at the lower middle appears in both pictures.
- Cluj seam picture: the camera at the corner of four tiles shows no seam, but no yard crosses the border there, so this is not a test of the seam. Seam logic: both tiles sample the same global mask; at the border the two edge texels lie 1 m apart, so a yard that ends exactly at the border can show a step of up to 1 m. Not seen, not measured.
- Not looked at: steep yards, Timișoara, Oradea, the overview.

## Proposed contract text (v2.16)

```
## v2.16: yard green as a terrain tint (from brief 48)

- `aerial.yard_green` no longer writes draped meshes to `green`. The kept yard patches are a texture of the terrain layer (tile GLB, or `scene.glb` of schema 1).
- Terrain primitive: `TEXCOORD_0` (float32 VEC2) and a material with `baseColorTexture`: a palette PNG, `image/png`, clamp-to-edge, linear filter with mipmaps. One pixel is 1 m. A tile texture covers the tile box (row 0 is the north edge); the `scene.glb` texture covers the patches plus a white border of 2 m. The texel is white outside the patches and (214, 252, 214) (sRGB) inside.
- The viewer multiplies the vertex colour by the texture. The palette colour of the yard is `green` (132, 160, 112) at the terrain base colour; the ground noise and slope tint stay.
- The `green` layer holds OSM green only. A release without the texture is valid. The overview has no texture.
- `stats.aerial.trees_green.tint_png_bytes`: total size of the PNGs. `green_m2_kept` counts the area of the kept patches.
- Budget: unchanged (a tile grows by at most 10 % gzip against a build without the module). A patch costs its share of the PNG plus once the texture coordinates (about 8.5 KB gzip per 500 m tile).
```

## Choices and why

- Texture, not finer grid: the finer grid costs 3.5 to 16 times the terrain layer (measured above); the texture costs 2.7 to 4.0 % of the release for all yard green found.
- Texel as a multiplier, not a colour: no shader patch, a standard glTF material, and the ground noise stays. Cost: depends on green being darker than the terrain in every channel (true for the palette; a palette change can break it; `_ratio_rgb` clips at 1).
- 1 m per pixel, binary mask: the 6 m yard is 6 pixels wide. 0.5 m not tried.
- Texture coordinates as plain float32: the compact forms I tried gave no gain (see step 1).

## Not done or not verified

- Frame time and GPU memory: not measured. Each tile has a 500 x 500 texture (about 1 MB on the GPU with mipmaps, 25 tiles at most resident: not checked against `MAX_RESIDENT`).
- The seam at a tile border with a yard crossing it; steep yards; the 0.5 m pixel; Timișoara and Oradea pictures.
- Switch-off byte check for Timișoara and Brașov; two-build check for Brașov, Timișoara, Oradea.
- The yard polygon edge is rasterised at pixel centres: a patch under 1 m wide can vanish (patches under 1 m2 were already dropped).
- Alternative that saves the 8.5 KB per tile (2.2 % of Brașov): compute the coordinates in the shader from the position. Not built; it needs a shader patch in the viewer.

Backlog lines: `[x] Yard green as terrain tint (brief 48)`; `[ ] Yard mask looks mottled on meadows (Brașov wall meadow): smooth the mask (brief 47 area)`; `[ ] Frame time and texture memory of the tint (25 tiles)`.
Log line: 2026-12-17, brief 48: yard green as a 1 m terrain texture; all candidate green kept (Brașov 97.6 %); growth +2.7 to +4.0 % gzip against switch-off (was +6.3 to +7.4 %); green kept 1.5 to 3.7 times more; switch-off identical.

## Viewer checks (PROD build)

- `pnpm e2e` (TOWN=brasov, cluj, sibiu): ALL PASSED on each.
- First view (1280 x 800, settled): Brașov 2.71 MB, Cluj 2.66, Sibiu 1.41. Phone (390 x 844): Brașov 2.15, Cluj 0.87, Sibiu 1.41. All at most 3 MB (brief 46: 2.74, 2.72, 1.45).
