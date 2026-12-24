# Brief 131: one Brașov scene that holds its parts

Owner, 2026-12-24: "why don't we have just one Brasov, Suceava and Constanta scenes, that would integrate the rest bits". Constanța and Suceava are done. The start page shows one Brașov card, but `brasov` (2.5 km, 500 m tiles, terrain cell 10 m) and `brasov-trasee` (13 km area, 1000 m tiles, cell 20 m) are still two scenes.

## Measured before this brief
- `brasov-trasee` holds 5,701 of the 5,704 buildings of `brasov` by OSM id, but none of its 14 landmark models, no town walls, no meshes (Panoramic, sign, Cetățuia), no ortho, no photos.
- `constanta-port` (9 x 15 km area with 8 landmark models and ortho) is the working example. Read how it takes the landmarks of `constanta`.

## Goal
A new scene `brasov-mare` ("Brașov"): the area of `brasov-trasee` with its routes and places, plus everything `brasov` shows in the centre: landmark models, meshes, walls, roof rules, aerial colours and photo of the centre, layers, information cards. It opens on the centre with the view of the Brașov card (`CAMERA` in `viewer/src/atlas.ts`).

## Steps
1. Config and overrides: reuse the files of `brasov`, do not copy large ones into git twice (a relative path, or the mechanism of `constanta-port`). Coordinates: the origins differ (25.589/45.642 and 25.585/45.605). Check that each override converts.
2. Terrain: the meshes of `brasov` were cut for a 10 m cell. Compare 20 m and 10 m for the whole scene, or finer tiles in the centre only if the pipeline can do that today. Measure the size. Do not write a new terrain engine.
3. Build to `/Volumes/geana/NAS-devbox/3d-cities/work/brief-131/release/brasov-mare`. Use pinned inputs only. If the orthophoto of the 13 km square is not pinned, use the pinned window of the centre and leave the rest without a photo. No download.
4. Compare with `brasov`: the 5,701 shared buildings (height, roof shape, colour), all 14 landmarks present, nothing floats or sinks (pictures of each landmark, both scenes, same view).
5. Budget, both scenes, with the slow-network method of the e2e first-view check: transfer and time to the first complete view, frame rate, memory. Desktop and 390 px. Limit: at most 1.3 times `brasov`. If it is over, say what costs the most and what would fix it.
6. e2e with `TOWN=brasov-mare`, pytest of what you touched.

## Rules
- `brasov` and `brasov-trasee` must build to the same bytes as before. Do not change `index.json`, `places.ts` or the live releases: the overseer decides after the comparison.
- No Trailforks data and no own tracks in this scene (public data only).
- Stop and report when a step needs a change of the scene contract, a new dependency, or a download.
- Own worktree, small commits, no push, no upload, no windows on the Mac. At most 2 heavy processes, with `nice`: a film render runs on this Mac.
- Report: `docs/briefs/reports/131-one-brasov-scene.md`, at most 60 lines: numbers, what is assumed, pictures, and your recommendation (one scene or not).
