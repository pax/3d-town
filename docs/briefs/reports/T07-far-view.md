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

# Part D and E (follow-up, 2026-12-21)

The owner saw the result and asked for four fixes (D) and sliders and a grey switch for the ground layers (E). Spec: `docs/specs/trails.md` section 13 ("Part D", "Part E"). Contract: `scene-contract.md` vA.2.

## Part D: four fixes
1. **Tree patch edge.** A 256 × 256 mask of the loaded tiles (distance to an unloaded neighbour, 180 m) feeds the cone vertex shader (the cone shrinks, staggered by a hash) and the ground shader (the crown pattern comes in). No fade between two loaded tiles; no fade at the scene edge. The overview crowns are now six-sided cones seen from above: dark, light tip, light north-west side, shadow to the south-east. Mean tone against the tile with trees (measured, six points, 160 m): 0.1 to 0.4 % (zoom 0.585), 0.2 to 0.8 % (zoom 0.15). Pictures: `shots/D1/edge-before-after.png` (before above, after below), `shots/D1-winter/edge-crop.png`.
2. **Contour lines.** 250 m lines about 2 px, strength 0.8; 50 m lines about 1 px, strength 0.45; the 50 m lines go first (gone at 4 px between lines, the 250 m lines at 3 px). Colour from the ground luminance (light tan on forest, dark brown on meadow and snow). Pictures: `shots/D1-contours/`, `shots/D1-winter-contours/`.
3. **Skirt.** One flat dark tone for every terrain wall (world normal y under 0.25), with no effect on it. Pictures: `shots/D1/skirt.png`, `shots/D1/skirtClose.png` (loaded tiles).
4. **Ground photo.** (a) Colour graded in the pipeline: gain (2.0, 1.7, 1.4), gamma (1.6, 1.2, 1.6); wooded mean (62, 80, 87) → (86, 120, 76), palette (86, 120, 76); open mean (83, 100, 98) → (130, 155, 92), palette (135, 157, 119). The viewer gain is gone. `ortho.webp` grows from 2.49 MB to 4.22 MB (more contrast to code). (b) Shift: the three fits (+2.0, −1.25) m with 31,966 outline points, (−3.25, +1.0) m with 2,343, (−2.0, −3.25) m with 870, all trusted. One global shift: the mean weighted by points, (+1.55, −1.15) m. **Residual** (fit minus applied, same data): resort (+0.45, −0.10) m; south-east (−4.80, +2.15) m; south-west (−3.55, −2.10) m. The resort is the place that matters (448 of 506 outlines); the far places stay 4 to 5 m off. A field was not used: 44 and 14 outlines are too few (assumed). The image is moved in whole 0.5 m source pixels.

## Part E: sliders and effects
Menu rows "Relief" (0 to 200 %), "Curbe de nivel" (0 to 100 %), "Ortofoto" (0 to 100 %), switch "Alb-negru". All are uniforms. Link grammar `l=ortho:60,contours,relief:150,orthobw` (viewer only; `trails.md` section 13). Keyboard: range inputs with step 5, `aria-label`, `aria-valuetext`; the global arrow-key pan now ignores a focused range input (the first e2e run showed that the arrow key moved the camera and not the slider). A town shows none of it.
Pictures: `shots/D1-ortho100/`, `D1-ortho60/`, `D1-ortho30/`, `D1-orthobw/` (home, close, closeIn, side, owner).

## Checks
- Files that differ between the release with the photo before (`C1`) and after (`D1`): `ortho.webp` and `manifest.json` only (57 files). All other files are byte-identical, so a default build (no photo) is identical to `A1`.
- Unit tests, tsc, e2e, pytest: see the final report and the activity log.

## Assumed, not measured
- Contour strengths, colours and the luminance threshold (chosen from pictures). Gamma limits 0.8 to 1.6. `EDGE_FADE_M` 180 m. The cone shadows near an edge do not fade (assumed invisible).
- Real GPU: still not done.

## What still looks wrong
- A thin dark seam where the tile terrain and the overview terrain differ in height (the wall shows). It was brown, it is now dark green.
- The photo: open ground stays bluer than the palette (B 92 against 119); the clearings look yellow-green. The shift is 4 to 5 m off far from the resort. The 4.2 MB file is large.
- The owner's link at zoom 0.585 loads no tile on 2317 × 1290 (1.59 m per pixel).

