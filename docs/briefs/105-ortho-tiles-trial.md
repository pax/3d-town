# Brief 105 — Trial: ground photo by tile at 0.5 m per pixel (Constanța port)

Owner (2026-12-22): "I'm also ok to testing both versions to assess the difference."
The two versions are the 2 m photo of the whole scene (`ortho.webp`, neutral grade) and a photo for each 1 km tile at 0.5 m. This is a local trial. Do not push or upload.

## Read first
- `docs/briefs/reports/103-ortho-on-roofs.md`, section "Proposal"; `docs/briefs/reports/100-*.md`.
- `pipeline/pipeline/aerial.py` (`ground_photo`, `grade_neutral`, `nodata_mask`), `build._ground_photo`, `export._write_ortho`.
- `viewer/src/town.ts` (`LOOK`, `patchOrthoRoof`, `loadOrtho`, the ground patch with `uOrthoMap`, tile load and disposal) and `applyOrtho` in `viewer/src/main.ts`.

## Base
Your own branch `brief-105-ortho-tiles` and worktree, from the commit that the overseer names (it holds `aerial.ground_grade` and brief 103).

## Pipeline
1. Optional key `aerial.ground_tiles_px_m` (number, for `kind: area` with `ground_photo: true`). Absent: every scene builds to the same bytes as before.
2. With the key, write one WebP (quality 80) for each scene tile, on the exact tile square, row 0 north, at 0.5 m (2000 x 2000 px).
3. Use the shift, the gain and the gamma of the whole-scene photo. Do not compute a grade for each tile: neighbours would differ in colour.
4. Use the no-data areas of the whole-scene mask. Write no file for a tile that is fully without photo.
5. Read the pinned window in pieces. State the peak memory.
6. List the files in the manifest under `files.ortho.tiles`, keyed by tile id: `{path, sha256, bytes}`, plus one `px_m`. Propose the contract text in the report. Do not edit the contract.
7. The photo is already pinned (`constanta-port-v2`). Fetch nothing. If something is missing, stop and report.

## Viewer
1. When the layer "Ortofoto" is on and a detail tile is loaded, load its photo. The ground of that tile then samples the tile photo. Until it is ready, or when it fails, they sample `ortho.webp`.
2. The far view keeps `ortho.webp`. With the layer off, load no tile photo.
3. Give each tile its own texture and box uniform. Keep one shader program for each material kind (same `customProgramCacheKey`).
4. Use mipmaps, anisotropy as for `ortho.webp`, and clamped edges. Dispose the texture when the tile unloads. A photo that arrives after its tile unloaded must be dropped.
5. The strength slider and "Alb-negru" act on the tile photo too. The photo on roofs is parked (owner, 2026-12-22). It stays behind `?orthoroof=1`; with that flag the roofs of a loaded tile sample the tile photo as well. Judge the trial without the flag.
6. Trial flag in the page address: `?orthotiles=0` uses only `ortho.webp`. The owner compares two browser tabs with the same link. No new menu row.

## Checks
- `poiana-brasov`: all release files except the `built` stamp keep their bytes against a build of the base commit.
- `constanta-port`: every file except the manifest and the new tile images is identical to the build of the base commit.
- New pipeline tests: tile box and north row, same colour in the tile and in the whole-scene photo (mean over 4 x 4 px, within WebP error), a tile without photo.
- `pnpm test`, `tsc --noEmit`, e2e on `fixture-area` and `poiana-brasov`. On `constanta-port` 6 FAIL in the aerial roof-colour section are known. Do not fix them here.
- Run the full pytest alone.

## Measure
- Bytes for each tile and in total; build time; requests and bytes loaded at the views `vechi`, `moluri`, `rezervoare`, `sud`, with the flag on and off.
- Estimated texture memory at each view (number of tile textures x size with mipmaps).
- Seams: look at a tile border over open ground and over a quay that crosses it.

- Fit of photo to outlines. The scene uses one shift, (-2.08, -2.17) m. The three measured places need (-3.25, -2.0), (0.25, -1.75) and (-3.25, -2.75), so the error reaches about 2.3 m: one pixel at 2 m, but 4 to 5 pixels at 0.5 m. Say if it is visible near the centre (-3148, -5557). Do not build a shift for each tile in this trial: propose it if the pictures need it.

## Pictures
The same camera with `orthotiles=0` and with tiles: the four views above, plus one close view of a quay, a tank farm and an old-town street at the closest useful zoom. One sheet for each view, left 2 m, right 0.5 m, with labels. Look at each picture yourself and say where the difference shows and where it does not.

## Output
- Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-105/constanta-port`. Pictures: `work/brief-105/pics/`. Nothing large on the internal disk.
- Report `docs/briefs/reports/105-ortho-tiles-trial.md`: at most 80 lines, measured apart from assumed, with a verdict and proposed backlog and log lines. Do not edit the backlog or the log.
- Commit in small chunks. Stage only your own paths.
- Environment for each `uv` command: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline`, `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`, `UV_NO_SYNC=1`, `PYTHONPATH=<your worktree>/pipeline`.
- Viewer port: 5185. Do not run `pnpm build` into `viewer/dist` of a worktree with linked releases.
- Stop and ask when a step would change a spec, the contract, an existing default or a dependency.
