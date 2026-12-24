# Brief 127: Castelul Bran, a monument page

Owner, 2026-12-24: Bran Castle. **Base:** `main`. **Branch:** `monument-castelul-bran`. Local only.
**Files:** `experiments/castelul-bran/`, one entry in `experiments/scene/site/scenes.js` and `index.json`, one thumbnail (a render), one report. Do not change the entries of other monuments.
Read: `.claude/commands/monument.md`, `docs/specs/mesh-landmarks.md`, report `monument-cetatea-fagaras.md`, and how Cetatea Râșnov and the Corvin castle use a scan (`experiments/cetatea-rasnov/`, `experiments/corvin/`, activity log 2026-12-23).

## Evidence
- `/Volumes/geana/NAS-devbox/3d-cities/sources/sketchfab-scans/bran_castle_-_romania.glb` (200,000 triangles, 4k texture), by VibrantNebula, uid `b90f2e25cfbd47ae9487e7db5a985abb`, **CC BY-SA 4.0**, made from the video "Bran Castle, Romania (aerial view 4K)" by Alex -124. Its units are not metres.
- OSM: outline, position, paths, river, buildings and trees around the castle (scale and north come from here). The height scale needs a second check: one published height or free photos from Wikimedia Commons (a few requests; note author and licence).

## Tasks
1. Bring the scan to metres, upright and north; report the fit residual against the OSM outline.
2. Build a clean model as for the other monuments (flat colours, our roof and wall look, roofs, towers, chimneys, wall walks, the rock under the walls, the entrance stair, the inner courtyard as far as the scan shows it). The scan is the measure; do not ship the raw scan or its texture in the clean version.
3. If the scan itself looks good on the page, offer it as a second version "Scanare", simplified, in the way that the page already does for Râșnov and Cetățuia. Report the bytes.
4. Surroundings: the rock and the wooded hill with real relief (pinned terrain sources), the road, the park and the market houses at the foot from OSM. The castle must not stand on a flat plate.
5. Six to eight views with short Romanian captions; among them the classic view from the park, the entrance stair, the courtyard, from above.
6. **Licence:** a model derived from the scan is CC BY-SA 4.0. State it in the credit of the page, in a `LICENSE.md` in `experiments/castelul-bran/`, and in the report. Keep the derived files separate from the files with other licences.
7. Write the lighter mesh for a later town or area scene only if it is cheap; do not put it in a scene now.

## Limits
No push, no upload, no change in the main checkout, `viewer/src/` or `pipeline/pipeline/`. No Google imagery, no trail platform. No name, email address or project name in a request. The only image in git is the page thumbnail. Do not edit the backlog, the log or the contract.

## Checks
`node experiments/scene/build.mjs castelul-bran/model`; `check.mjs` with `TOWN3D_TOWNS_DIR` set to the towns of the main checkout, all passed; two builds with the same bytes; no floating parts. The edges of the model over the scan render and over two photos. Every view at 1300 and 390 px. Look at each picture, compare it with the scan, and correct what is wrong before you report. The page GLB stays under 1.5 MB.

## Deliver
Report `docs/briefs/reports/monument-castelul-bran.md`: evidence, dimensions with their quality, triangles and bytes, checks, limits, proposed backlog and log lines. Pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/monument-castelul-bran/`.
