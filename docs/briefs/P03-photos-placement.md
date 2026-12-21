# Brief P03 — Historical photos: placement tool

**For:** Sonnet, after brief P02 is merged. **Folders:** new `viewer/src/photo-place.ts` and its test, a hook in `main.ts`, `style.css`, `viewer/scripts/e2e.mjs`, `docs/photos-workflow.md` (new, at most one page), one report.

Read first: contract v2.34 (`photo-cameras.csv`), report P02, `viewer/src/camera.ts` (`groundAt`), `pipeline/pipeline/photos.py`.

## Why

No photo has a camera position today, and few have the coordinates of the building. The owner wants both in the end. A person who knows the town can give one in seconds on the 3D scene. The result must go back to the catalogue workbook, which stays the source of truth.

## Work

1. **Mode** behind `?place=photos` in the page address. Without it, no code of the tool loads (dynamic import) and nothing shows.
2. **Panel:** the list of photos with a filter (all, without camera point, without subject), the code, title and date of each. The number placed out of the total.
3. **Placing:** choose a photo, click the ground where the photographer stood, click the building or the ground that the photo shows. The first click gives the camera, the second the subject; the bearing is the direction between them. Each of the two can be set, replaced, skipped or cleared alone, because often only one is known. A click on a building stores its OSM reference and the clicked point; a box "clădirea nu mai există" stores the point only. The tool shows the cone and the line. The click must hit the terrain or the building under the cursor, not a flat plane: `TabletopCamera.groundAt` ignores relief.
4. **Convert** scene to WGS84. The manifest has `origin` in EPSG:3844 and no inverse projection in the viewer. Measure the error of a local linear conversion against `pyproj` over the 2.5 km box, with the grid convergence of the projection included. Accept it under 1 m; else stop and ask. The bearing is from true north, by the same conversion.
5. **Keep** the work in `localStorage` for each town. A reload loses nothing.
6. **Export** a CSV with the exact headers of the contract, UTF-8 with BOM, separator `;`, decimal point, every photo with a camera or a subject from the tool. `photos.py` must read this file as it is, and also a comma-separated one: extend it with a test if it does not. The same CSV can be loaded again into the tool.
7. **`docs/photos-workflow.md`:** the loop in steps for a person: place, export, save as `overrides/photo-cameras.csv`, run `photos`, look; then send the CSV to the catalogue team; their next JSON comes in through `photos-pin`.
8. **Test the whole loop** on a copy of the Brașov release with three clicked photos: the cones after `photos` stand where the tool showed them (state the difference in metres). These three are test values: do not commit them.

## Rules

Work in your own git worktree on branch `photos-p03`, made from `main`. Do not edit `docs/backlog.md`, `docs/activity-log.md`, other specs, or anything in `/Users/pax/devbox/pixeldust` (another team; read only). `pnpm e2e` uses the fixed port 5198: if it cannot bind, wait and try again; never stop a process that you did not start. No push, no upload, no downloads. Do not copy a release into the main checkout. Stage only the paths that you changed. Stop and ask when a step needs a change of the contract.
