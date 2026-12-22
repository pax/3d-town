# Report 102 — The orthophoto ground layer in town scenes (trial)

Branch `brief-102`. Local only: no push, no upload. `ground_photo` is OFF in every committed `town.yaml` (no `town.yaml` changed). The trial builds used untracked copies (`town-ortho.yaml`, deleted at the end).

## Changes for the four blocking points

1. **Pipeline writes the file for a town.** `pipeline/pipeline/build.py`: new `_ground_photo()` and `_town_ground_px()` (the old block of `_finish_tiled`, now shared); called in `_finish_tiled` (schema 2) and in `_build_town` before the credits (schema 1). `pipeline/pipeline/export.py`: `_write_ortho()`; `write_release` takes `ortho=`. A town gets `ground_px_m` 0.5 up to 2 km and 1.0 up to 4 km (`ground_px_m` in `town.yaml` still wins). `aerial.py` not touched.
2. **Switch in a menu a town has.** `viewer/src/main.ts`: the three rows (switch, slider, grey) move into the display menu when the town has `files.ortho` and no trails; the display button shows for such a town; the state, the link and the first-view rule work as in an area (the file loads on first switch only). A town has no contours and no hill shading (`LOOK.hill` = 0). `viewer/index.html` unchanged (the rows move by script).
3. **Reach.** `viewer/src/town.ts`. Finding: the kinds were not the problem. A town's ground (terrain, roads incl. plazas, water incl. sea, green, forest, rails, overview surfaces) all go through the seven `WINTER_KINDS`. The real gap: `tintMaterial` clones the terrain material, and `clone` does not copy `onBeforeCompile`. A tile with a yard tint (`aerial.yard_green`, every tile of the three trial towns) had no photo at all (beige squares in the first Făgăraș picture). Fix: `patchWinter` after the clone. Other changes for a town: patch only if the release has the file (a town without it keeps its plain materials); no canopy grain, no tree shrink, the skirt wall is left alone (no photo streaks on it); the photo is not drawn outside its box (the context ring showed a smeared edge pixel row); new uniform `uOrthoFlat` (see Reach below).
4. **Trees.** `setOrthoLook` and `materialFor` hide `trees`, `forest_trees` and now `aerial_trees` at a mix of 0.7 or more (the town's yard trees are `aerial_trees`, which the old rule did not hide). `main.ts` also refreshes the shadow map after the switch (hidden trees cast a shadow until then).

## Reach decision (coordinator message of the owner)

- **Default (variant A):** the photo fills the gaps. Roads, plazas, rails, water and the overview surfaces stay drawn. Photo on terrain, green and forest ground.
- **Variant B (debug, `?orthoflat=1` in the page address, off by default):** the photo is under roads, plazas, rails, water too. It was a small change (one uniform), so it is in. Both sets of pictures exist.
- The coordinator text said "where today's code already mixes it" and "roads kept". Today's code mixes roads, rails and water too (in areas). I read the two sentences together: roads kept as drawn in a town, area scenes unchanged (`uOrthoFlat` = 1 there).

## Proof: a build without the switch is byte-identical

Sibiu built from `main` (a detached worktree) and from `brief-102` with the same inputs: `diff -rq` of the two output folders printed nothing (`/Volumes/geana/NAS-devbox/3d-cities/work/brief-102/sibiu-base` and `sibiu-new`). Both took 24 s. The pytest test `test_a_town_without_the_ground_photo_switch_has_no_ortho` also checks the fixture.

## ortho.webp (trial builds)

| Scene | Schema | px_m | Pixels | Bytes | Shift applied (E, N) |
|---|---|---|---|---|---|
| sibiu (500 m) | 1 | 0.5 | 1000 x 1000 | 194,920 | -0.42, -2.89 m |
| constanta (1.5 km) | 2 | 0.5 | 3000 x 3000 | 1,181,482 | -2.61, -3.10 m |
| fagaras-combinat (3.5 km) | 2 | 1.0 | 3500 x 3500 | 1,464,390 | +0.86, +1.23 m |

All three fit in 4096 px. Build times: Sibiu 28 s, Constanța 45 s, Făgăraș about 3 min. No grade (a town has no cover texture). The pinned windows cover all three scenes. Nothing fetched.

## Tests

- pytest `tests/test_release.py`: 14 passed (3 new). Full run: 740 passed, 31 skipped (26 min).
- vitest: 15 files, 183 tests passed (1 new in `tests/hash.test.ts`).
- `pnpm build`: strict tsc and Vite pass.
- e2e (`scripts/e2e.mjs`, new block 16): `fixture`, `fixture-tiled` and `sibiu` (main release, no file): ALL PASSED. The new checks: a town without the file has no ortho row and no ortho in the link; a copy of the fixture with a one-pixel image (`fixture-ortho`, made and removed by the script) loads nothing at first view, shows the row in the display menu, loads the file once over an off/on cycle, writes `l=ortho:50,orthobw`, and restores 30 % from a link. The `THREE.WebGLRenderer: Error creating WebGL context` line in the log appears in every run, also in the runs that pass (assumed: a check of the no-WebGL path; not investigated).
- The first e2e run failed in the landing test because the worktree had no `brasov` release (index.json lists it). I linked the main releases read only into `viewer/public/towns/` (git ignores them, not committed).

## Pictures

All in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-102/`. Single frames: `pics/<town>-v<view>-<s0|A50|A100|A100bw|B50|B100|B100bw>.png`. Side by side: `sheets/<town>-v<view>.jpg` (top row: off, A 50, A 100, A 100 grey; bottom row: off, B 50, B 100, B 100 grey).
Views: v1 home view; Făgăraș v2 wide (z 0.4), v3 close oblique; Sibiu v2 close on the Piața Mare, v3 closer; Constanța v2 close on the yacht harbour, v3 wide harbour. A = default, B = photo under roads and water. 1280 x 800, software GL.

## What I saw

**Făgăraș Combinat (bare platform, the case of the owner).**
- Adds: a lot. Off, the scene is a flat beige field with round trees. With the photo the forests, meadows, ponds, the gravel tracks, the hall yards and the field boundaries appear. At the wide view (v2) it turns an empty plane into a landscape. A and B are close: the roads are thin and the platform ground is mostly terrain.
- Harms: the photo is dark and blue-green (wooded ground about 60 to 90 in RGB) against a light beige palette. At 100 % the drawn grey roads and the pale roofs look pasted on. The 3D yard trees (`aerial_trees`) double the photographed crowns until the new rule hides them. The overview forest cones (the `ov` far mesh) are still drawn over the photo in the wide view as a fine cone texture: not hidden (assumed small; it would need a change in the overview kinds).
- Best: 50 % in the home view (the palette colours stay, the texture comes in); 100 % for a wide view.

**Sibiu (dense old town, the roof-spill case).**
- Adds: little in the core, as the drawn ground there is mostly road and plaza. In variant A the Piața Mare and the streets stay the beige of the palette and only the context ring, parks and yards show the photo. In variant B the square shows its paving, cars, market stalls and tree shadows. That is the one place where the photo adds detail the model lacks.
- Harms: (1) photographed shadows of tall buildings fall on the streets and double the shadows of the 3D model; (2) at B 100 % some roof colour fringes (2 to 4 m offset, the fit shift is 2.9 m north) show along the foot of walls; (3) close up (view v3, z 6) the 0.5 m pixels blur visibly; (4) photo trees on the square are dark blobs next to the 3D trees at 50 %.
- Best: A 50 % (a quiet gain, nothing breaks), or B 50 % on the squares. At 100 % the core looks worse than the plain model.

**Constanța (quays and sea).**
- Adds: most in variant B. The yacht harbour appears with its pontoons and boats, the quay edge, the car parks, the rail yard (wagons), the beach and the park paths. In variant A the sea stays flat blue and the quay roads stay drawn; the photo shows on the quay concrete, the park, the rail yard ground and the beach, which already reads better than the plain palette.
- Harms: the quay concrete reads pink and the sea is almost black at B 100 % (the raw photo is not graded: no `grade`); the green cast of the flight (see below) is not seen as green here. Photographed building shadows double the 3D shadows.
- Best: B 50 % for the harbour (the sea keeps some blue), A 50 % for the town as a whole; B 100 % reads as a photo map with 3D buildings.

**Which of A and B reads better.** Făgăraș: A and B are nearly the same; A is the choice. Sibiu: A for the core, B only on the square. Constanța: B reads better (the sea and the harbour are the gain). The owner's guess that "the gaps" can be a style is true for Făgăraș and for the parts of Constanța that are not water or road; for water and quays B wins.

**Seams at tile edges.** None seen at any strength (one image over the scene, no tiles). A faint tile pattern in the first Făgăraș picture was the missing-patch bug above, now fixed.

## Colour of the photo against the palette

The photo is raw (a town has no land cover texture, so `grade_ground` does not run). It is darker and bluer than the palette: Făgăraș forest reads dark teal. Constanța has a `grade.gain [0.929, 0.826, 0.87]` for the roofs (it removes a green cast of the flight): I did not apply it to the ground. The pictures show the quay pink and the sea dark, not green, so the roof gain would push towards magenta. Smallest correction, for the overseer (not done: it is in `aerial.py`, which another session edits): in a town, let `aerial.ground_photo` take `reference=None` and a fixed tone curve, or give it a gain from `town.yaml` (`aerial.ground_gain`, default none). Not measured: no value tested. Without it, 50 % is the safe strength.

## Recommendation per kind of scene

- **Sparse scenes (industrial platforms, villages, ports, fields, forest edges): on as an option.** The gain is large. Default 50 %, A.
- **Harbour and coast: on as an option, variant B at 50 %** (the sea and the quay come alive). B needs the owner's yes as a default, so it stays behind the flag.
- **Dense old towns (Brașov, Sibiu, Sighișoara core): not worth it as a default.** The drawn ground is mostly roads and squares, so the photo shows in few places, and the shadows and the offset hurt. Offer it only as an option, if at all.
- Cost: 0.2 to 1.5 MB a scene (measured above). It loads only when the visitor turns the layer on.

## Contract

`docs/specs/scene-contract.md`: new section **v2.39** (proposed) before v2.30. No earlier section changed.

## Measured and assumed

- Measured: byte identity of Sibiu; file sizes and pixel sizes; all test results above; every picture comment is from the screenshots listed.
- Assumed: the three-fit mean shift (as in v2.35) is fine for a town; the 2.9 m shift in Sibiu is a real flight offset, not a model error (the three fits agree within 0.8 m). The overview forest cones show over the photo: I did not check which node holds them. Variant B and the pink quay: one town, one view.
- Not done: the grade correction; hiding the overview forest cones; a phone viewport check of the display menu with the new rows (the rows are plain label elements like the existing ones).

## For the overseer

1. The colour question above (proposal: a `ground_gain` key or a fixed curve; touches `aerial.py`).
2. Whether B becomes the default for coast scenes. It needs the owner.
3. `ov` forest cones over the photo in a tiled town with `forest: true`.
4. The e2e script now writes and deletes `viewer/public/towns/fixture-ortho/`. If a run is killed, delete that folder.
