# Brief 120: one ground photo along the coast

**Goal:** no hard line between `constanta-port`, `mamaia` and `petromidia` when the ground photo is on. Local only: no push, no upload.
**Base:** `main` after brief 117 (joined scenes, contract v2.55). Read report 117, `viewer/src/joined.ts`, `loadNeighbour` in `viewer/src/town.ts`, and report 100 parts P1 to P4 (photo of the port).

## Facts
- The port has `ortho.webp` (2 m pixels, 3.3 MB) and 0.5 m tile photos. Its `default_layers` are `[bike, ortho:70, orthosat:35, relief:0]`.
- The MApN pieces of Mamaia (`mapn-rgbs42s70/mamaia-v2`, 272 MB) and Petromidia (`petromidia`, 152 MB) are on the disk. **Download nothing.** If a piece is missing, stop and report.
- The viewer draws a neighbour without a photo. A photo in the release is thus not sufficient.

## Part A: pipeline settings
1. Add the photo keys of the port to `aerial` in `towns/mamaia/town.yaml` and `towns/petromidia/town.yaml` (`ground_photo`, `ground_px_m: 2`, `ground_grade: neutral`, `ground_tiles_px_m: 0.5`, `ground_shift: field`). Check first that each window covers the box.
2. `neutral` computes its white balance for each image. Compare the colours of the photos in the strips where two scenes meet or overlap. If the step is visible, use the smallest fix that gives the three scenes the same balance (preferred: a fixed gain in `town.yaml`). Do not change the port release unless that is the only way; report it.
3. Give Mamaia and Petromidia the same photo defaults as the port (`ortho:70`, `orthosat:35`), and keep their other defaults.
4. Watch the memory: the tree stage stays off. Build one town at a time if the free memory is low.

## Part B: viewer
1. When the photo is on and the neighbour manifest has `files.ortho`, load the neighbour's `ortho.webp` after the first view and only near the edge, and draw it with the same strength and saturation. No tile photos for a neighbour.
2. The switch, the strength, the saturation and the looks apply to the neighbour too. With the photo off, load nothing.
3. The change of the open scene keeps the photo state of the visitor. The visitor's "off" stays off in both directions.
4. A failed photo leaves the neighbour as it is today.

## Checks
- `pnpm test`, `pnpm build`, e2e for `mamaia`, `constanta-port`, `petromidia`, `sibiu`, `fixture`. Three failures of `mamaia` are known (keys bearing, two phone taps). Add e2e checks for part B. Run independent checks side by side, at most three browsers at a time.
- First-view bytes at most 3 MB for Mamaia and Petromidia. Report the photo bytes, the change times (as in report 117), and the memory on desktop and phone.
- Build the two releases from a clean commit, into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-120/release/`. Do not change links in the main checkout.
- Pictures before and after, high and low, on both sides of both edges. Look at them.
- No image goes into git. Use port 5271 or higher and your own scratch folder `work/brief-120/`.

## Report
`docs/briefs/reports/120-coast-photo.md`: results, times, limits, proposed contract text (v2.56 if it is necessary), backlog and log lines. Do not edit the backlog or the log. Commit in small steps on `brief-120`.
Stop and ask when a step changes an invariant or needs a download.
