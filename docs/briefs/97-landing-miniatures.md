# Brief 97 — Landing map: each place as a cut-out model on the map, at its position

**For:** Sonnet. **Folders:** `viewer/src/landing.ts`, `viewer/src/landing-map.ts`, `viewer/src/landing.css`, `viewer/index.html` (the `#landing` part only), `viewer/scripts/thumbs.mjs` (or a new `viewer/scripts/minis.mjs`), `viewer/tests/landing-map.test.ts`, the landing block of `viewer/scripts/e2e.mjs`, `scripts/deploy.sh` only if the new file would not upload, one report. A flag of a few lines in `viewer/src/main.ts` is allowed if the cut-out render needs it (see 1). No pipeline change, no contract change.

Read first: brief 96 and its report (`docs/briefs/reports/96-landing-map.md`); the code it added (it is in `main`); `viewer/scripts/thumbs.mjs`.

## Why

Brief 96 built square cards round the outline, with leader lines. The owner meant something else (2026-12-21): "I wanted each area to be placed over the map in it's relative location, of course a bit bigger, and not square." The owner confirmed the reading: each place is a small cut-out of its 3D scene, seen at an angle, with a transparent background, standing on the map of Romania at its real position. This brief replaces the card ring. Keep from brief 96: the outline file, the projection, positions from `manifest.origin`, the 900 px rule (the card list stays below it), the credit line.

## Work

1. **Cut-out pictures.** One `mini.webp` for each release, beside `thumb.webp` (build output, git ignores it): the scene from an oblique view (about the home bearing, tilt about 50°, the whole scene square in frame), with alpha: only the model shows (the ground slab with buildings, trees, terrain; for area scenes the terrain block), no sky, no fog colour, no page controls. The result reads as a small diorama, a tilted slab, not a rectangle.
   - Get real transparency, not a colour key. If the renderer needs `alpha: true` and no scene background, add a URL flag (for example `&mini=1`) in `main.ts`, off by default, of a few lines; state the exact lines. Check that a normal view is unchanged (byte-compare a screenshot before and after, or state why that is not possible).
   - The context ring (buildings outside the scene square) should not show if a switch for it exists; otherwise crop to the alpha bounds.
   - Trim to the alpha bounds. Size: about 360 px on the long side (for a 2× screen), WebP with alpha, at most 60 KB each. Report the sizes.
   - Make them for all 16 releases in `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (write `mini.webp` into those folders: they are build output; touch nothing else there). Look at each of the 16.
2. **Placement on the map.** The outline of Romania fills the stage (as large as the width and the first screen allow). Each cut-out sits with its base centre on its true position.
   - Sizes: a base size that reads at 1280 × 800 (try about 110 to 150 px wide); places in a crowd may be smaller than isolated ones, down to a stated minimum. An area scene may be a little larger than a town.
   - Crowding: eight places lie within about 60 km of Brașov, and Mamaia touches Constanța. Move overlapping cut-outs apart by the smallest displacement that separates them (a deterministic relaxation; no random numbers; the relative order north-south and east-west is kept where possible). Cut-outs may leave the outline (over the sea or a neighbour country) when needed. When a cut-out is moved more than a few pixels, draw a small dot at the true place and a short thin line to the cut-out.
   - If no separation fits at 1024 px, allow a small overlap there and bring the hovered one forward; say what you chose.
   - The name sits under each cut-out; the tag (`litoral`, `zonă montană`) and the facts line show on hover and focus (a small label), not always.
   - Draw order: south in front of north, so that overlaps look natural.
3. **Behaviour.** A click on a cut-out opens the scene (the same link). Hover and focus lift or outline the cut-out. Tab reaches every place, in a sensible order, with a visible focus. A place with no `mini.webp` shows its dot and name (and still opens). A place with no position stays as a card under the map, as in brief 96. No script error when the outline or a manifest is missing.
4. **Remove** the card-ring layout code and its tests that no longer apply. Keep the file small.
5. **Tests.** Unit: the separation (no overlap beyond the allowed amount for the 16 real places and for 30 synthetic ones, at two widths; stable between runs; an isolated place does not move). e2e landing block: 16 cut-outs at 1280 × 800, each image loaded with alpha (natural size > 0), no pair overlaps more than the stated amount, a click opens the town, Tab reaches all, the phone layout is the card list and requests no outline and no `mini.webp`. Update the brief 96 checks that no longer apply; list each removed check with the reason.
6. **Look.** Screenshots at 1280 × 800, 1920 × 1080, 1024 × 768, 390 × 844, and one with a hover in the Brașov crowd. Look at each. Report plainly: does the Brașov crowd read; are the cut-outs recognisable at that size; which places look wrong as cut-outs (flat villages, the 9 km Mamaia strip, the 7 km mountain block).

## Output

Report `docs/briefs/reports/97-landing-miniatures.md`. Pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-97/`. Commit on branch `brief-97`.

## Rules

First run `git checkout -B brief-97 main` in your worktree. Do not edit the pipeline, specs, `town.yaml` files, `docs/backlog.md`, `docs/activity-log.md`, `viewer/public/towns/index.json`, or other parts of the viewer than those named. Other sessions work in `main.ts`, `style.css` and `e2e.mjs`: keep your edits there minimal and say exactly which lines. `pnpm e2e` uses the fixed port 5198: if it cannot bind, wait and try again; do not stop a process you did not start. Use dev server port 5196 for your renders; symlink the releases of the main checkout into your worktree's `viewer/public/towns/` (do not commit the links). The Mac disk is nearly full: write pictures and scratch files to the geana folder above. No push, no upload, no network.
