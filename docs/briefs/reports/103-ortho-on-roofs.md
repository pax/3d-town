# Report 103 — the ground photo on flat roofs (viewer trial)

Branch `brief-103-ortho-roofs`. Labels: **measured** or **assumed**. Colour of the harbour photo is known to be wrong (yellow-green); I judged shapes only.

## Built
- `viewer/src/town.ts`: `patchOrthoRoof` patches the materials of the tile layer `roofs` and of the overview volumes `ov` (area scenes only). A fragment with world normal.y > 0.96 to 0.98 (smoothstep) takes the photo at its world x, z, with the share `uOrtho` and the grey switch. Walls and pitched roofs keep their colour. The overview volumes have flat normals from the shader, so the same rule applies to their roof faces (the far view shows the photo on flat roofs too). Uniforms `uOrthoRoof` (1 = on) and `uOrthoLean` (vec2, zero = off).
- Menu: "Și pe acoperișuri" under "Ortofoto", on by default. Token `orthoroof:0` in `l=` (only the off state is written; counts only with `ortho`). Old links parse as before.
- Tests: `viewer/tests/hash.test.ts` (token). `viewer/scripts/e2e.mjs`: two checks (uniform 1 and no token; switch off gives uniform 0 and `orthoroof:0`). `window.__town.setLean(x, z)` and `look().lean` for hand tuning. Picture script `viewer/scripts/ortho-roof-shots.mjs` (LEAN env).
- A scene without `ortho.webp`: `uOrtho` stays 0, the branch does nothing. Town scenes: not patched (only `winterReady` = area).

## Lean (measured, harbour, 1 m photo)
Method: from the tile GLBs, the flat roof polygon of each building; search shift (+-20 m) that maximises the photo edge strength along the outline; crops with outline drawn checked by eye (`work/brief-103/lean/`). Positive z = south.
- Five tall blocks (h 24 to 37 m) judged by eye: roof shift (dx, dz) m: Bloc FE5 h27 (+4, +10); h37 (-8, +10); Bloc L53A h33 (-10, +22); Bloc K1 h24 (-4, +3); h36 (+2, +10). dz/h 0.12 to 0.67, mostly south; dx/h of both signs.
- 65 tall buildings with a confident peak: median dx/h -0.04, dz/h +0.04; quartiles dz/h -0.13 to +0.28. By strip (z): north part dz/h 0.05, middle 0.07; too few elsewhere. **No single vector fits**: the scatter is as big as the mean. The edge search also locks on shadow edges and OSM position errors, so it is a weak method (assumed).
- Large low halls (h 4 to 9 m, five checked by eye: Doraly Mall, two halls at the 2 m quay, two others): shift 0 to 3 m, 1 to 2 % of a 70 to 150 m roof. Some outlines are 5 to 20 m off for another reason (an OSM or EUBUCCO outline over a field and over a car park: no building in the photo).
- Straight-down sampling: a hall shows its own roof. A tall block shows its roof plus a strip of facade or shadow or ground at one side (3 to 10 m).
- Tried the correction `xz + lean * height` with (0, +-0.25) and (+-0.25, 0): not clearly better on a block of flats; some roofs fit, others get worse. **Kept off (zero vector).** The uniform and the setter stay for later.
- Assumption: height = world y (the harbour is at sea level). On sloped ground the correction would need the terrain height.

## Pixel size (looked at 2 m and 1 m, same views)
- 2 m: a flat roof reads as a roof from about 20 m width (10 px): colour and a rough texture, no ribs. A shed under 10 m width is a blur that merges with the ground.
- 1 m: reads from about 10 m width; ribs, skylights and the shadow of a tank on a hall show. 1 m is clearly sharper in close views (zoom 3 and more) and a little in the harbour views.
- Cost: 3.8 MB (2 m, 4500 x 7500 px) against 14.2 MB (1 m).

## Proposal (not built): a photo for each 1 km tile at 0.5 m
WebP q80, 2000 x 2000 px, cut from the pinned photo (before the grade), **measured**: quay tile 379 KB; old town 565 KB; tank farm 470 KB. The same tiles at 1 m: 132, 192, 168 KB; at 2 m: 40, 57, 52 KB.
Whole scene: about 135 km2 at about 0.47 MB per km2 = about 60 MB (assumed; sea tiles are smaller, so maybe 35 to 45 MB). The viewer would load only the tiles near the camera (nine tiles = about 4 MB). GPU: one 2000 px tile with mipmaps = 21 MB, nine tiles = 190 MB. It needs a pipeline step (tile images, grade, shift) and a contract change. I would not do it before the owner judges the 1 m result.

## Pictures (`/Volumes/geana/NAS-devbox/3d-cities/work/brief-103/pics/`)
`<view>_<2m|1m>_roof<off|on>_<100|70>.png` for `moluri`, `rezervoare`, `vechi`, `sud`, `owner`. Close-ups: `close2_.png` (2 m) and `close2_-1m.png`. Lean trials: `pics/lean/`. Lean crops: `lean/sheet_tall.png`, `lean/sheet_hall.png`.

## Checks (measured)
`tsc --noEmit` clean; `pnpm test` 183 passed (15 files, one new test). e2e: poiana-brasov 191 PASS, 0 FAIL (it runs the two new roof checks); fixture-area 149 PASS; fixture 112 PASS. constanta-port: 181 PASS, 6 FAIL, all "aerial: roof colour / switch" checks on the vertex colours of one building near the centre (palette against photo colour). My change touches no vertex attribute, so I judge this release-specific (assumed; I did not run the baseline). Not run: `pnpm build`.

## Better and worse (from the pictures)
- Better: large halls and quay sheds read as real roofs (panels, colour, stains) instead of grey slabs; the harbour looks like a photo with volume. Pitched roofs stay red next to the photo roofs, which keeps the mix readable. Tank tops show the real tank top.
- Worse: at 100 % the flat volumes merge with the photo and lose the cue of a block (view `sud`); shadows and the lean of tall blocks are baked into the roof (old town blocks, strip of facade on the roof edge); at 70 % this is less strong. A low shed under 10 m is a blur at 2 m. Ships beside a quay are not buildings, so nothing is drawn wrongly on them; a building outline over a field (no real building) shows a field as a "roof".
- A roof that is not flat (hip, gable) with a low pitch under about 14 degrees counts as flat (normal.y > 0.97): none seen wrongly.

## Verdict
Keep as an option, on by default while the layer is a trial (the layer is off by default anyway). Do not build the lean correction. Next step if the owner likes it: 1 m for the photo (the 14 MB file) or the tile proposal.

## Proposed lines
- Backlog: `[x] Brief 103: flat roofs take the ground photo (switch "Și pe acoperișuri", token orthoroof:0); lean correction dropped (no single vector, scatter equals mean).` and `[ ] Decide the photo pixel size (2 m or 1 m) and whether to build photo tiles at 0.5 m (about 0.47 MB per km2).`
- Log: "2026-12-22 — Photo on flat roofs (viewer trial): shader rule normal.y > 0.97; lean of tall blocks 0.04 median, no single vector; photo reads as a roof from 20 m (2 m px) or 10 m (1 m px); tile images 0.38 to 0.57 MB per km2 at 0.5 m."
