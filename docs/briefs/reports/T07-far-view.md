# Report T07 — Area scene: the far view

Brief: `docs/briefs/T07-far-view.md`. Date: 21 December 2026. Branch `trails`. Agent: Sonnet 5.5. Labels: **measured**, **assumed**, **not done**.

Commits: A `7492273`, B `d5c8d7f`, C `6b8d143`, then one commit for the documents. Spec: `trails.md` §13; contract `scene-contract.md` vA.2.

Releases (in `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T07/`): `A1` (parts A and B, default yaml), `C1` (the same plus `ortho.webp`), `Z1` (a rebuild of the default yaml with the final code: all 56 files equal to `A1`). `viewer/public/towns/poiana-brasov` now points to `C1`; `poiana-t07` points to `C1` too. The "before" release is `/Volumes/geana/NAS-devbox/3d-cities/work/trails-final/poiana-brasov` (untouched).

Pictures: `.../trails-T07/shots/` with `before/` and `B3/` (after A and B), `B3-contours/`, `B4-winter/`, `B4-winter-contours/`, `C2-ortho/`. Each folder has `home`, `close` (the owner's link with zoom 1.17), `closeIn` (zoom 2.34), `closeOut` (zoom 0.585), `side` (low view from the north). 1,600 × 1,000, software GL. Crops: `shots/edge-before-after.png`, `home-crop-before-after.png`, `contours-crop.png`.

## Part A
- Texture 1,750 × 1,750 RGBA PNG at 4 m: **263,932 B** (target 400 KB). Overview gzip **841,663 → 1,164,219 B**. This is over the 1.0 MB target of the spec. The UV of 49 pieces and the texture make the +322,556 B.
- Colour difference overview to tile (mean of 9 × 9 pixels, tilt 60°): built 0.2 %, wooded ground 0.4 %, meadow 0.5 %, piste 0.4 %, water 0.3 %.
- Brașov and Sibiu: all files equal to the T02 release, except the manifest (fields from other branches).
- Choice: white vertex colour and full colour in the texture. Reason: the texture is flat in covered areas, so it is small.

## Part B
- Mean tone of the overview grain against a loaded tile with its trees, six wooded points, 160 m patch: first constants 2.5 to 3.1 %; after one change of the overview gap tone **0.3 to 0.9 %**. Winter 1.6 to 2.2 %.
- The patch edge of the owner's link is no longer a tone step (`shots/edge-before-after.png`). No tree fade was needed.
- Frame time, software GL, camera turning 4 s, median of 3 runs: home view 333 ms before, 417 ms after (+25 %, the 3 × 3 cell search in software); contours on: about the same (383 to 450). Close view: the loaded tile count changed between runs (draw calls 84 to 126), so the numbers (1.1 to 2.2 s) say nothing. Do not use them.
- Tests: `pnpm test` 130 passed; tsc clean; e2e all pass on `fixture`, `fixture-tiled`, `fixture-area`, `brasov`, and on the Poiana release (`poiana-t07` = the same files as `poiana-brasov` now; 172 checks). `pytest -q` (all): 686 passed, 31 skipped before the 3 new tests; the 3 new tests pass.

## Part C
- Plan and fetch: 16 requests, 201.6 Mpx, **273,724,831 B** (limit 600 MB), 1.36 B/px, no failure. Pinned in `sources/mapn-rgbs42s70/poiana-brasov/`.
- `ortho.webp` 2 m, quality 80: **2,489,738 B**. 1 m: 8,174,688 B (not used: 7,000 px square, about 260 MB of GPU memory). 2 m at 70: 1,785,782 B; at 90: 4,177,748 B.
- Shift of the image against the OSM building outlines (fit of brief 34, not roads; three k-means groups): resort 448 outlines (+2.0, −1.25) m; south-east 44 outlines (−3.25, +1.0) m; south-west 14 outlines (−2.0, −3.25) m. All "trusted" by the fit rule. The image is not shifted in the release.
- Frame time with the layer on (software GL, home view): 417 and 550 ms (two runs); in the close view the cones are not drawn (151k against 866k triangles): 400 to 580 ms.
- Not changed: `scripts/deploy.sh`. **The upload of `ortho.webp` needs the owner's yes**: AIGA has not confirmed the licence of the service (`docs/data-sources.md`). The credit entry says that the pixels are kept.

## Assumed, not measured
- Photo gain 1.25 and half hill shading: chosen from pictures.
- Crown tones of the grain (from the cone palette), light brown contour colour.
- Real GPU: **not done** (no Chrome run). Frame times are software GL.

## What still looks wrong
- Home: the grain is faint at 5.5 m for one pixel (by design); the forest is a flat dark green with the relief shading.
- Close view: crown blobs of the overview are lighter and rounder than the cones; the change at the tile edge is a change of texture, not of tone.
- Overview skirt (the scene edge seen from the side) is dark green with faint lighter lines at tile borders; it was brown.
- Winter: the overview is 2 % brighter than the tile.
- Ortho: dark and bluish (shaded photo plus the sky light), a 2 to 4 m shift against OSM lines, the photo shows summer shadows with the winter switch ignored, and the photo has no relation to the OSM tree count (cones hidden).
- Contours: strong lines read well; on very steep far slopes they fade (by design).
- The owner's close link (zoom 0.585) loads tiles only on a viewport taller than about 1,700 px; my pictures use zoom 1.17.

## Not done
- Real GPU pictures and frame times. 1 m photo in the viewer. Shift correction of the photo. Winter look on the photo.
