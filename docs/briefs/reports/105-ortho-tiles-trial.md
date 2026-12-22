# Report 105: ground photo by tile at 0.5 m (Constanța port, trial)

## Verdict
The 0.5 m tiles are clearly sharper as soon as a detail tile is loaded: cars, rails, cranes, ship decks, containers, tank surrounds, street furniture. At 2 m these are smears. There is no difference at far views (no tile loads) and none in the walls, roofs and ships, which are flat blocks in both versions. Cost: +40.8 MB of release, up to 256 MB of texture memory. I would keep it for this scene. Test a real phone before publication.

## Built
- Pipeline: key `aerial.ground_tiles_px_m` (area with tiles only; else an error). `aerial.ground_tiles` cuts each tile from the pinned pieces with the crop origin, tone curve and no-data mask of the whole photo. `towns/constanta-port/town.yaml` sets 0.5.
- One addition to the mask rule: a source pixel that the service left empty, within 2 m (one whole-photo pixel) of a no-data area, is filled too. Without it the coarse mask edge can leave a pale fringe (assumed, not seen).
- Viewer: each loaded tile gets its own material copies, texture and box; same shader program key. `?orthotiles=0` turns it off. No menu row.
- Fault found and fixed: dotted light lines at tile borders over the sea (the shader put edge pixels outside the tile box). A tile box now has a margin.

## Release (measured)
- `work/brief-105/constanta-port`: 149 MB on disk (base 110 MB). 103 tile images of 135 tiles; 32 tiles have no photo.
- Tile bytes: total 40,790,830; smallest 7,798; median 289,778; largest 1,162,914. Each size is in `manifest.files.ortho.tiles.files`.
- Build: 623 s wall with two other builds at the same time. Not comparable with the 345 s of report 100.
- Memory: tile stage alone, 18 tiles: peak RSS 1.2 GB, 22 s. Whole build: max RSS 12.5 GB. I assume the existing whole-window read sets this peak (the tiles are cut after it is freed); the base build peak was not measured.
- Same bytes: `constanta-port` against `rect-merge`: all 145 common files equal except `manifest.json` (`built`, `ortho.tiles` only). `thumb.webp` comes from another script.
- `poiana-brasov`: against a build of a758979, all files equal; manifest equal except `built`. (The release in the main checkout differs in one source label: an older huts pin.)
- Colour, tile (mean of 4 x 4 px) against whole photo, 103 tiles: mean absolute difference 2.7 levels, worst tile 7.1, mean bias -0.25. For the worst tiles a shift of 1 px (2 m) raises the difference about four times, so the places agree.

## Viewer loads (measured, 1400 x 900, layer on; bytes = file sizes of all scene files)
| view | tiles / photos | requests off → on | MB off → on | tile photo MB | texture MB (computed) |
|---|---|---|---|---|---|
| vechi | 9 / 9 | 19 → 28 | 31.2 → 34.5 | 3.3 | 192 |
| moluri | 0 / 0 | 10 → 10 | 22.1 → 22.1 | 0 | 0 |
| rezervoare | 6 / 6 | 16 → 22 | 28.7 → 31.6 | 2.9 | 128 |
| sud | 0 / 0 | 10 → 10 | 22.1 → 22.1 | 0 | 0 |
| moluri, 2000 x 1250 | 12 / 12 | 22 → 34 | 31.5 → 36.5 | 5.0 | 256 |
| sud, 2000 x 1250 | 12 / 12 | 22 → 34 | 27.9 → 32.9 | 4.9 | 256 |

- Texture: 2000 x 2000 x 4 bytes x 4/3 = 21.3 MB a tile. At most 12 tiles stay (`MAX_RESIDENT`).
- A tile loads when zoom x window height is at least 1000. At 900 px height, `moluri` (zoom 0.9) and `sud` (1.0) show only the 2 m photo.

## Pictures (`/Volumes/geana/NAS-devbox/3d-cities/work/brief-105/pics/`, all looked at)
Sheets `sheet_<view>.png`, left 2 m, right tiles.
- `vechi`: a small gain (boats, cars, tree crowns). `rezervoare`: clear gain (ship decks, cranes, yard stock).
- `moluri`, `sud`: identical at 900 px. `moluri_tall`, `sud_tall`, `sudz`: gain, small in the scaled sheet, clear at full size.
- `quayclose`, `silorow`, `tankfarm`, `oldtown`, `seamopen`, `seamquay`: the largest gain.
- `fit`: a road and houses at the south fit place; sharper.
- Seams: `seam_corner_raw.png` (four tiles, open ground, rails and a quay) and `sheet_seamopen.png`: no visible step. `seamquay` has only water at its border.

## Fit of photo to outlines
- From the build log, the applied shift (-2.08, -2.17) misses the three fitted places by: north 1.2 m, middle 1.3 m, south 2.4 m (south = scene x -3148, z +5557; the brief gives it with y north).
- `fit_outlines.png` (walls over the 0.5 m photo): at the south block the roofs lie about 2 m east of the outlines (read by eye). This is visible at close zoom as photo roof beside a block. It is small against the gain.
- Proposal, not built: use the existing smooth shift field (`aerial.fit_field`) for the tiles and the whole photo. A constant shift for each tile would make steps at the borders.

## Checks
- Full pytest, three files groups at the same time: `test_tiled.py` 47 passed (1,178 s); the other 26 files 485 passed, 31 skipped, and 220 passed. No failure. New tests are in `test_aerial.py`: tile box and north row, shift, a tile without photo, colour of tile against whole photo (three grade modes).
- `tsc --noEmit` clean; `pnpm test` 184 passed.
- e2e on the final viewer code: `fixture-area` 148 PASS, 0 FAIL; `poiana-brasov` 191 PASS, 0 FAIL; `constanta-port` 181 PASS, 6 FAIL (the six known aerial roof-colour checks).

## Contract text (proposal; the contract is not edited)
> `files.ortho.tiles` (optional, area scene): `{ "px_m": number, "files": { "<tile id>": { "path": "ortho-tiles/<tile id>.webp", "sha256", "bytes" } } }`. Each image covers the bounds of its tile, row 0 = north, with the shift, the grade and the no-data fill of `ortho.webp`. A tile without photo has no entry. The viewer samples `ortho.webp` until the tile image is ready, and when it is missing.

I put the entries under `files`, so that `px_m` does not share a key space with tile ids.

## Not done
- No new e2e check or Vitest test for the tile photos. A scratch script checked: layer off loads none; off drops them; on restores; a move follows the loaded tiles; a failed photo leaves `ortho.webp`; a late photo is dropped; `?orthoroof=1` gives no shader error.
- Not tested on a phone or on a real GPU (headless SwiftShader).

## Proposed lines (backlog and log not edited)
- Backlog: `[ ] Waits for owner: compare the port with and without ?orthotiles=0 (brief 105); if yes, approve the contract text for files.ortho.tiles.`
- Backlog: `[ ] Ground photo: smooth shift field for the port (error up to 2.4 m, visible at 0.5 m).`
- Log: "2026-12-22 — Ground photo by tile, 0.5 m (trial): 103 images, 40.8 MB, 21.3 MB texture each, 12 at most; sharper at close zoom, no change at far views."
