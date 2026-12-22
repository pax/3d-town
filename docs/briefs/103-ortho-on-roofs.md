# Brief 103 — trial: the ground photo also on flat roofs (viewer only)

**For:** Sonnet. Author: session `3d-ro-1812-hiking`, 2026-12-22. Owner, 2026-12-22, looking at the harbour with the layer "Ortofoto" on: "I wonder if we couldn't use the top of the building, for flat buildings, orthophoto data too? let's try".

Today the layer "Ortofoto" (spec `docs/specs/trails.md` section 13, parts C to E) mixes the photo `ortho.webp` into the ground of an area scene, in the shader hook of `viewer/src/town.ts` (search `uOrtho`). Roofs keep their flat palette or sampled colour, so a hall is a grey slab on a detailed photo.

Read first: `CLAUDE.md`; `docs/specs/trails.md` sections 13 and 16; `viewer/src/town.ts` around the `uOrtho` code; how the roofs of a tile are drawn (layers and materials of a tile, in `town.ts` and in `docs/specs/scene-contract.md`); the Rules section of `docs/briefs/98-fagaras-villages.md` (it applies, except that this brief changes `viewer/src/` and `viewer/scripts/`, and changes nothing in `pipeline/`).

## Task

1. In the shader, when the layer "Ortofoto" is on, a roof fragment that is flat (world normal close to up; start with `normal.y > 0.97`) takes the photo colour, sampled at the fragment's world x and z, with the same share as the ground (`uOrtho`) and the same grey switch. Walls and pitched roofs keep their colour. The overview volumes of the far view get the same rule if they have a roof face; say what you did there.
2. A switch under "Ortofoto" in the layer menu: "Și pe acoperișuri" (on by default while this is a trial), link token `orthoroof:0` to switch it off (follow the `l=` grammar of section 13 part E; old links must parse). Unit test for the token; e2e check that the switch changes a uniform. A scene without `ortho.webp` shows none of it.
3. The photo is not a true orthophoto: a roof at height h lies beside its footprint (the building leans in the image). Measure it on the harbour: for five tall flat-roofed buildings and five large low halls, say how far the roof in the photo is from the OSM outline (metres and direction), and what the roof shows when it samples straight down (its own roof, or the ground or wall beside it). Try the simple correction: sample at `xz + lean * height`, with one lean vector for the scene as a uniform that you tune by hand; say if one vector fits the whole scene or if it changes across the photo (flight strips). Keep the correction only if it clearly helps; it must be off (zero vector) by default.
4. Pixel size. Two harbour builds exist: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-100/rect-ortho-layer` (2 m per pixel) and the 1 m trial under `/Volumes/geana/NAS-devbox/3d-cities/work/brief-100/ortho-1m` (look at what is there; a sibling agent is still working in `work/brief-100`: read only, change nothing there, and copy what you need to `work/brief-103/`). Compare roofs at 2 m and 1 m. State from what roof size the photo reads as a roof and not as a blur.
5. Proposal only, do not build: a photo by tile (for example 0.5 m per pixel, one image for each 1 km tile, loaded with the tile). Measure the size of three such tile images cut from the pinned photo (`sources/mapn-rgbs42s70/constanta-port-v2/`, read only): a quay tile, an old-town tile, a tank-farm tile, as WebP quality 80. Say what it would cost for the whole scene.
6. Pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-103/pics/`: the views `moluri`, `rezervoare`, `vechi`, `sud` and the owner's view `b=326.7&p=21.7&z=1.499&c=-2250.2,-2864.9`, each with roofs off and on, at 100 % and 70 %, at 2 m and (where you have it) 1 m. Read every PNG. Say plainly where it is better and where it is worse (tall blocks of the old town, tanks, pitched roofs next to flat ones, shadows, ships under a "roof").

## Checks

`pnpm exec tsc --noEmit`, `pnpm test`, e2e on `constanta-port`, `poiana-brasov`, `fixture-area`, `fixture`. No `pnpm build` into `viewer/dist`. A town scene and an area scene without a photo must look and behave as before.

## Coordination

Another agent (brief 102, session `3dro-1812-2`) changes the same files (`viewer/src/town.ts`, `main.ts`, `viewer/scripts/e2e.mjs`) to bring the layer to town scenes. Keep your change small and in one place, so that the two merge easily. Do not refactor.

## Output

Report `docs/briefs/reports/103-ortho-on-roofs.md`: what you built, the lean measure, the pixel-size verdict, the tile proposal with sizes, picture paths, a plain verdict (keep on by default, keep as an option, or drop), proposed backlog and log lines. Do not edit specs, backlog or activity log.
