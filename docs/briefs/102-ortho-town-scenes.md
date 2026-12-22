# Brief 102 — The orthophoto ground layer in town scenes (trial)

**For:** Sonnet. **Folders:** `pipeline/pipeline/build.py` (the ground-photo condition only), `pipeline/pipeline/export.py` if the file write needs it, pipeline tests for it, `viewer/src/main.ts`, `viewer/src/town.ts`, `viewer/index.html` (one menu row), `viewer/src/hash.ts` only if needed, viewer tests, `viewer/scripts/e2e.mjs` (new checks), `docs/specs/scene-contract.md` (one new version section), the `aerial:` line of the trial `town.yaml` files, one report.

Read first: scene contract v2.35 (the ground photo of area scenes, brief T07 part C); `build.py` near `ground_photo` (about line 622); `aerial.ground_photo` in `aerial.py` (read only: session 3d-ro-1812-hiking is changing that function for rectangles; do not edit it); in the viewer, the `ortho` state (`main.ts` about lines 351 and 946, `hash.ts`), `patchWinter`, `WINTER_KINDS` and `setOrthoLook` in `town.ts`.

## Why

Owner, 2026-12-22: "could we add to all renders a ortophoto layer, just clip it where the building s footprints are? I wonder if it would enhance the view of places like Constanta harbour ... scenes that are yet lacking some details?" The layer exists for `kind: area` scenes (the switch "Ortofoto", strength slider, black-and-white). A town scene does not have it. This brief makes it work in a town scene and judges it from pictures. It is a trial: off by default, no upload.

## What blocks it today (read from `main` by session 3d-mtb; check each)

1. `build.py` writes `ortho.webp` only when `kind == "area"` and `aerial.ground_photo`.
2. `main.ts` sets `ortho: !!trails && …`, and the switch row sits in the trail-layers menu, which a town does not have.
3. The photo mix is applied to the materials of `WINTER_KINDS`. Check which ground materials of a TOWN scene take it (terrain, green, roads, water, rails) and which do not (plazas, yards, paved areas, parking, sea, any other flat ground kind). Where a flat ground kind does not take it, the photo shows only in the gaps.
4. `setOrthoLook` hides tree materials at a mix of 0.7 or more.

## Work

1. **Pipeline.** Allow `aerial: {ground_photo: true, ground_px_m: N}` for a town scene (schema 1 and schema 2). Default stays off; a build without the switch must stay byte-identical (check Sibiu before and after). The photo covers the scene square (not the context ring). Choose `ground_px_m` so that the texture is at most 4096 px on a side: 0.5 m for a scene up to 2 km, 1 m up to 4 km. State the file sizes.
2. **Viewer.** The switch "Ortofoto" with its strength slider and the black-and-white option appears in a menu that a town scene has (the display menu is the natural place), only when the release has the file. The link state (`ortho`, `orthobw`, strength) works as in area scenes. The first view does not load `ortho.webp` before the visitor turns the layer on.
3. **Reach.** Every flat ground kind of a town takes the photo mix, so that the photo is continuous under roads, yards, plazas, water edges and rails. Roofs, walls, landmarks and ramparts do not take it: the buildings cover the photo, which is the footprint clip the owner asked for. Decide and state: at full strength, are the drawn roads and rails hidden (the photo has its own) or kept as a faint line? Try both on the harbour-like platform and choose from the pictures.
4. **Trees.** In a town the 3D trees double the photographed crowns. Keep the existing rule (hidden at 0.7 or more) unless the pictures say otherwise; say what you saw.
5. **Trial builds**, local only, in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-102/`: `fagaras-combinat` (3.5 km, a bare industrial platform: the case the owner means), `sibiu` (500 m, dense old town: the hard case for roof spill) and `constanta` (1.5 km, quays and the sea). Do not write into `viewer/public/towns/` of the main checkout.
6. **Pictures**, for each trial scene: the home view and one close oblique view, each at strength 0, 50 % and 100 %, and 100 % black-and-white. Look at each. Report plainly: where the photo adds (platform, rail yards, quays, yards), where it harms (roof and wall spill beside tall buildings, doubled trees, shadows, the 2 to 4 m offset against OSM, seams at tile edges, a visible resolution limit when close), and which strength reads best. Give a recommendation per kind of scene: on as an option everywhere, only in sparse scenes, or not worth it.
7. **Tests.** Pipeline: the switch writes the file and the manifest entry for a town; without it nothing changes. Viewer unit and e2e: the row shows only with the file; the switch loads the file once; the link restores the state; a town without the file is unchanged. Run `pnpm test`, `pnpm build`, e2e on `fixture`, `fixture-tiled` and `sibiu` (the release in the main checkout, without the file).
8. **Contract.** Add a version section (the next free number after v2.38; mark it proposed) that extends the ground photo to town scenes. Do not change earlier sections.

## Output

Report `docs/briefs/reports/102-ortho-town-scenes.md`. Commit on branch `brief-102`.

## Rules

First run `git checkout -B brief-102 main` in your worktree. Do not edit `aerial.py`, `docs/backlog.md`, `docs/activity-log.md`, `viewer/public/towns/index.json`, or `town.yaml` files other than the `aerial:` line of the three trial scenes (and say if you leave `ground_photo` committed there: it must be OFF on the branch at the end, so that no release carries the image without the owner's yes). The orthophoto is pinned on the data disk (`sources/mapn-rgbs42s70/`); if a trial scene has no pinned window that covers it, do not fetch: report it and use another scene. No network, no push, no upload.
Pipeline environment: set `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline`, `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`, `UV_NO_SYNC=1` and `PYTHONPATH` to the `pipeline/` folder of your own worktree before each `uv run`. Build with `uv run python -m pipeline build <town.yaml> --out <folder>`. The Mac disk is nearly full: write builds, pictures and scratch files to the geana folder above. `pnpm e2e` uses the fixed port 5198: if it cannot bind, wait and try again. Use dev server port 5195 for your pictures; symlink releases into your worktree's `viewer/public/towns/` and do not commit the links. Stop only processes you started, by process id.
