# Report 120: one ground photo along the coast

## Summary

- The photo now covers `constanta-port`, `mamaia` and `petromidia`, and a neighbour draws its photo. The pictures show no colour step at either edge.
- Commits on `brief-120`: `6e6ea25` (part B, viewer), `2e27bdc` (part A), `a37973c` and `75b5111` (merges of main with the roof fix and `jurnal`). No push, no upload, no download.
- The releases of Mamaia and Petromidia are final builds with the roof fix. They were built from `a37973c`; the later merge changes no pipeline file.
- The port release does not change (`landmarks-ct`; it has the same gain).

## Part A

- Keys added to `aerial` in `towns/mamaia/town.yaml` and `towns/petromidia/town.yaml`, plus `default_layers: [ortho:70, orthosat:35]`. The pinned windows cover both boxes.
- The source pixels are identical in the strips where two windows overlap (mean difference 0.0 levels, port/Mamaia and Mamaia/Petromidia).
- The white balance of `neutral` differs for each image. Gain (red, green, blue): port 1.215 1.182 1.249, Mamaia 1.169 1.129 1.185, Petromidia 1.371 1.331 1.425.
  The step would be about 4 % at port/Mamaia and 17 % at Mamaia/Petromidia (computed from the gains, not rendered).
- Fix: a new key `aerial.ground_gain` with the gain of the port in both files. Code: `aerial.py`, `build.py` (one argument), one test.

| Release | `ortho.webp` | Tile photos | Folder | Build | Peak memory |
|---|---|---|---|---|---|
| mamaia | 2.36 MB, 2500 x 7500 | 65 of 75, 26.9 MB | 104 MB | 9.7 min | 8.6 GB |
| petromidia | 1.07 MB, 3500 x 2500 | 35 of 35, 13.5 MB | 33 MB | 3.9 min | 5.6 GB |
| constanta-port (unchanged) | 3.32 MB, 4500 x 7500 | 103 | | | |

Mamaia has no photo on 21.7 % of the box (sea). The build fills it with the sea colour (contract v2.53).

## Part B

- A neighbour loads its `ortho.webp` when three conditions are true: the photo of the open scene is on the ground, the neighbour is loaded, and the view is within 500 m of its box.
  "Photo on the ground" includes "after the first view". No tile photo loads for a neighbour.
- The strength, the saturation and the looks are those of the open scene. A failed photo leaves the neighbour without a photo, with no message.
- Changes: `loadPhoto` in `loadNeighbour` (`town.ts`), `loadPhoto` and `photoOn` in `joined.ts`, two lines in `main.ts`. `switchHash` needs no change.

## First view

| Scene | Up to the first view | With the photo that follows |
|---|---|---|
| mamaia | 2.90 MB | 5.26 MB |
| petromidia | 0.87 MB | 1.94 MB |

The 3 MB budget holds without the photo. Mamaia with the photo is over 3 MB, as the port is (7.34 MB).

## Change times

Still to the same picture. Production build, headless Chromium with the M1 Pro GPU, 1440 x 900. "Off" is the same viewer with the photo switched off.

| Change | localhost, on | localhost, off | 20 Mbit/s 40 ms, on | 20 Mbit/s 40 ms, off |
|---|---|---|---|---|
| port and Mamaia, first change | 0.96 s | 0.46 s | 1.70 s | 1.02 s |
| port and Mamaia, later | 1.02 to 1.07 s | 0.43 to 0.46 s | 1.38 to 1.40 s | 0.70 to 0.71 s |
| Mamaia and Petromidia, first change | 0.59 s | 0.34 s | 0.95 s | 0.65 s |
| Mamaia and Petromidia, later | 0.59 to 0.68 s | 0.32 to 0.42 s | 0.90 to 0.99 s | 0.60 to 0.67 s |

The photo adds 0.3 to 0.7 s, because the still holds until both photos are in. The goal of brief 117 (1.5 s warm) holds.

## Memory

- JavaScript heap, photo off and on, with one neighbour: no difference (desktop 23 to 65 MB, phone viewport 19 to 46 MB). The heap does not count decoded images or textures.
- Textures: 2 to 5 more with the photo on.
- **The photo textures are large.** Computed from the pixel size (RGBA with mipmaps): port 180 MB, Mamaia 100 MB, Petromidia 47 MB. The decoded bitmap stays too (three quarters of each number).
  At the port/Mamaia edge a page holds about 280 MB of photo textures. A neighbour is never unloaded, so Mamaia with both neighbours can hold about 330 MB.
- A real phone is not measured. This is the main risk of the change.

## Checks

| Check (merged code, final releases) | Result |
|---|---|
| `pnpm test`, `pnpm build` | 227 pass, pass |
| e2e `fixture`, `sibiu`, `petromidia` | all pass (142, 214, 204) |
| e2e `constanta-port` | 236 pass. The first run had one fail ("render loop stops after the glide", 29 to 31 frames); the second run passed. |
| e2e `mamaia` | 249 pass, 3 fail: the three known ones |
| `pytest` (before the merge) | 905 pass, 31 skipped (22 min). Not run again after the merge. |
| Two builds of petromidia (before the merge) | 80 files: only `built` in `manifest.json` differs. Not repeated after the merge. |

New e2e checks (section 117, for each neighbour): off loads no photo; the switch loads and draws it, without tile photos; off again gives the same pixels; a failed photo gives the same pixels as off; off stays off and on stays on in both directions.

## Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-120/pics/`: `sheet-high.png` and `sheet-low.png` (both sides of both edges, before and after), `sheet-sea.png`, `crop-edges.png`, `crop-line.png` and `crop-line-before.png`.
"Before" is the new viewer with the releases that the main checkout links (`roofs-fix`) and without a neighbour photo.

## Limits

- At close zoom the neighbour is softer: 2 m pixels beside 0.5 m tile photos.
- A line of one pixel, broken in places, stays on the edge. It is there without the photo too.
- In the sea of Mamaia a boundary shows where the photo ends and the colour fill starts. It is inside one photo, not on a scene edge.
- Where one scene is wider, the background shows beside the narrower one (as in report 117).
- Not checked: a real phone, Safari, Firefox, the look "Lut" and winter with the neighbour photo, a GPU with a 4096 px texture limit.

## Releases

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-120/release/mamaia` and `.../release/petromidia`.

## Proposed lines

**Contract v2.56:** "`town.yaml` `aerial.ground_gain: [r, g, b]`, optional, only with `ground_grade: neutral`. A fixed white balance in place of the measured one. `files.ortho.grade.gain` holds it.
Joined scenes use one gain. A viewer draws `files.ortho` of a joined scene with the strength and saturation of the open scene, only while the photo of the open scene is shown. It loads no tile photo of a joined scene."

**Backlog:**
- `[x]` Ground photo on the coast: one photo along port, Mamaia, Petromidia (brief 120).
- `[ ]` Waits for owner: merge `brief-120` and upload the viewer, Mamaia and Petromidia.
- `[ ]` Waits for owner: the coast photo on phones (about 280 to 330 MB of textures, not measured on a device). Choices: keep it; no neighbour photo on phones; a smaller neighbour photo.

**Activity log:**
`### 2026-12-23 — One ground photo along the coast (brief 120)`
Done: photo for Mamaia and Petromidia; a neighbour draws its photo. Measured: identical source pixels in the overlaps; own white balance would give a 17 % step; change 0.6 to 1.07 s on localhost (0.32 to 0.46 s without the photo).
Decided: a fixed gain (the gain of the port), not a new port release. Cost: Petromidia is darker than its own balance.
