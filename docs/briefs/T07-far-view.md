# Brief T07 — area scene: the far view (crisp land cover, canopy, relief, orthophoto trial)

Date: 2026-12-21. Author: session `3d-ro-1812-hiking` (Fable). Executor: Sonnet agent. Branch `trails`, worktree `/Users/pax/xdev/l/3d-town-trails`.

## Why

The owner's pictures of Poiana Brașov (2026-12-21) show the defect:

- Close view (`#t=poiana-brasov&b=179.3&p=20&z=0.585&c=57.9,-507.1`): the loaded tiles show trees. Their set is a square patch with a hard edge. Outside the patch the ground is a smooth green surface.
- Far view (the home view and wider): no tree at all. The piste bands and the edge of the forest are blurred, because the overview carries the land cover as vertex colours on a 40 m grid. The relief is hard to read.

The owner's reference pictures: a satellite image on 3D terrain (Relive), and a topographic map with hill shading and contour lines (Tracestrack Topo). The owner asks if open satellite images or OSM layers can help.

Decisions of the author (the owner did not decide these; the report must let the owner judge them from pictures):

- No raster tiles from an OSM tile server. Their usage policies forbid bulk use, and map labels lie flat on a slope. The scene makes the same ingredients from its own data: land cover from the OSM polygons, hill shading and contour lines from the terrain grid.
- The stylised look stays the default. The orthophoto is a trial layer behind a switch, off by default.

## Read first

- `docs/specs/trails.md` sections 2, 5, 9, 11. `docs/specs/scene-contract.md`: the tint texture of brief 48 (`add_tint` in `pipeline/pipeline/export.py`) and section v2.31.
- `viewer/src/town.ts` near line 170: the shader hook of the winter look (`uWinter`). Use the same hook; do not add a second one.
- `viewer/src/lod.ts`: the tile loading rule.
- `pipeline/pipeline/aerial.py`: the pinned orthophoto fetch (`aerial-fetch`), its licence note and its credit line.

## Environment (each rule cost time before)

- Each `uv` command: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache UV_NO_SYNC=1 PYTHONPATH=/Users/pax/xdev/l/3d-town-trails/pipeline`. Without them `uv` writes a 435 MB `.venv` on the internal disk, which has 5 GB free.
- Build with `--out /Volumes/geana/NAS-devbox/3d-cities/work/trails-T07/<name>`. Link a release into `viewer/public/towns/` with `ln -s`. Screenshots go to `work/trails-T07/shots/`.
- Do not run `pnpm build` into `viewer/dist` (it copies the linked releases). Type check with `pnpm exec tsc --noEmit`.
- Ports: 5173 belongs to another session, 5184 to the author (it serves this worktree; leave it running). Use 5183: `PORT=5183 pnpm e2e`.
- Stage only your own paths. No `git add -A`. No push, no deploy, no upload.
- Pytest: the CGAL crash test is opt-in; do not enable it.

## Part A — crisp land cover in the far view (pipeline + viewer)

1. Give the overview terrain a land cover texture through the existing tint mechanism. The texture covers the scene square. Start at 4 m per pixel (1,750 px for 7 km). Draw the same classes and the same palette as a tile draws: wooded ground, meadow, piste band, built ground, water, rock tone on steep ground if a tile has it. The overview vertex colour then carries only what the texture does not (set it so that texture × vertex colour gives the tile's colour).
2. Put the wooded share in the alpha channel (255 = wooded, 0 = not), antialiased. Part B needs it. If the tile terrain has no such signal, give the tile the same alpha texture or a vertex attribute; choose the smaller change and record it.
3. Measure: size of the texture (PNG, palette or RGBA), overview gzip before and after, the colour difference between the overview and a loaded tile at five points (wooded, meadow, piste, built, water). Target: under 2 % at each point, texture under 400 KB.
4. An existing town (`brasov`, `sibiu`) must build to identical bytes. Gate the change on `kind: area`.

## Part B — canopy and relief in the shader (viewer)

1. **Canopy grain.** In the terrain shader, where the wooded share is above zero, darken the ground between tree crowns with a cellular pattern in world x/z. Crown spacing: read the forest spacing of `forest.py` for an area and use the same value, so that the grain has the scale of the real cones. Shade each cell a little differently (two or three green tones, the palette of the tree cones). Fade the pattern out where one cell is smaller than about 1.5 pixels (use the screen-space derivative), so that it does not shimmer; at that distance keep the mean tone. The mean tone of the grain must equal the tone of a tile seen from above with its trees.
2. **Where a tile with trees is loaded:** the grain stays under the trees (it is the ground between them). Check that the patch edge is no longer visible from above at the owner's close link. If the edge still shows, fade the tree instances in over the last 150 m to the patch edge, or load the forest of more tiles; measure the frame time for the choice.
3. **Relief.** Add hill shading from the terrain normal: a fixed light from the north-west, strength as a constant near the top of the file. Start with a range of about ±18 % around the present tone, then judge it on the pictures. It must not change a town (`kind: town`).
4. **Contour lines.** Lines each 50 m, a stronger line each 250 m, drawn in the shader from the world height with a screen-space width of about 1 pixel, faded out when two lines are closer than 4 pixels. New entry in the layer menu of an area: "Curbe de nivel", off by default, link key through the existing `l=` list.
5. The winter look must still work with all of this (grain paler, contour lines darker on snow).

## Part C — orthophoto trial (separate, removable)

1. Pin the MApN orthophoto for Poiana Brașov with the existing command `python -m pipeline aerial-fetch ../towns/poiana-brasov/town.yaml`. It asks the service one request at a time with a pause. Expected: about 16 requests and 100 to 300 MB on the data disk. If the plan shows more than 40 requests or more than 600 MB, stop and report. If the scene is not covered or the service fails three times, stop this part and report; parts A and B stand alone.
2. Make one ground image for the whole scene at 2 m per pixel (and try 1 m), as WebP or JPEG, in a separate release file `ortho.webp` named in the manifest under `files`. Nothing else in the release may depend on it: a build with `aerial: {ground_photo: false}` (the default) is byte-identical to a build of today plus parts A and B.
3. Viewer: entry "Ortofoto" in the layer menu of an area, off by default, loaded on first use. When on: the terrain shows the photo, the canopy grain and the tree cones are hidden (the photo has its trees), the routes, pistes lines, lifts, buildings and labels stay. Hill shading stays at half strength (the photo has its own shadows).
4. Credit line and licence note exactly as `aerial.credit_entry` gives them. `scripts/deploy.sh`: do not change it; state in the report that the upload of `ortho.webp` needs the owner's yes, because AIGA has not confirmed the licence of the service (see `docs/data-sources.md`).
5. Measure: image size at 2 m and at 1 m, the shift of the image against the OSM roads at three places, frame time with the layer on.

## Pictures (the author judges the work on these)

Take each view before (the release `poiana-brasov` linked now) and after, on a 1600 × 1000 viewport and once on the real GPU through Chrome if you have the tools:

1. Home view. 2. The owner's close link above. 3. The same link with `z` doubled and again halved. 4. A low side view of Postăvaru from the north. 5. Winter look on views 1 and 2. 6. Contour lines on views 1 and 2. 7. Orthophoto on views 1, 2 and 4.

Look at each picture yourself before you report. Say what is still wrong in each one.

## Checks

- `uv run pytest -q` (all), `pnpm test`, `pnpm exec tsc --noEmit`, `PORT=5183 pnpm e2e` on `fixture`, `fixture-tiled`, `fixture-area`, `poiana-brasov`, `brasov`. Add e2e checks for the two new menu entries and unit tests for the new link ids.
- Frame time (the method of `viewer/scripts/trails-measure.mjs`) before and after, home view and close view, in motion.
- Brașov and Sibiu: byte-identical releases before and after.

## Documents

- `docs/specs/trails.md`: new section 13 "Far view" with the rules as built and the measured numbers. Deviations from this brief go there too.
- `docs/specs/scene-contract.md`: new section with the placeholder number `vA.2` (the author gives the final number at the merge): the overview land cover texture and its alpha meaning, the optional `files.ortho`.
- Report `docs/briefs/reports/T07-far-view.md`: what you measured, what you assumed, what you did not do. Activity log entry under "## Area scenes". Backlog: add open items under "Area scenes"; do not touch other lines.

## Stop and ask the author when

- A step needs a change of a town build (bytes differ), of `lod.ts` rules for towns, or a new dependency.
- The orthophoto fetch exceeds the limits above.
- Part B cannot reach a stable picture without shimmer in motion: report with pictures instead of piling constants.

Commit in small chunks: A, B and C separately.
