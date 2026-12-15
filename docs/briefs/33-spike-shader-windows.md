# Brief 33 — Spike: procedural windows and floor bands in the viewer shader

**For:** Sonnet. **Folder:** `viewer/`. **A spike: the result is pictures and numbers for the owner's decision. Do not push.**

## Goal

Show whether buildings look better with windows drawn by the shader, with no texture file and no pipeline change. Reference: London South Bank (<https://brajeshwar.com/misc/london-southbank/>) reads well with flat surfaces, shadows and repeated windows.

## Build

1. A switch `fx=win` in the URL (off by default; the default picture must not change by one pixel) and a button is not needed.
2. On the `walls` layer only (not landmarks, not context, not city walls): window rows from the fragment's height above the building floor and a floor height of 3.0 m; window columns from a horizontal coordinate along the wall (derive it in the shader from world position and the face normal, so that no new vertex attribute is needed; say what you used). A darker ground-floor band (shop level) on buildings taller than about 7 m. No windows within about 0.6 m of a wall edge top or bottom. The window is a darker, slightly blue rectangle; keep the contrast low: this is a miniature, not a photo.
3. The floor of a building is not in the shader today: find the cheapest way to get "height above the floor" (the wall mesh has a plinth below z = 0 in building space, but tiles are in scene space; options: a per-vertex attribute written by the pipeline, or the existing data). If it needs a pipeline attribute, do NOT change the pipeline: approximate from the terrain height under the fragment or from the lowest vertex of the face, show the result, and state what a clean version would need.
4. Fade the pattern out with distance or screen scale (no flicker, no moiré at far zoom); state the thresholds.
5. Variation: window spacing and tone vary a little per building (hash of `_feature_id`), so that a street is not one grid.
6. Optional, only if the above is done and cheap: a fine tile-row pattern on pitched roofs at near zoom.

## Measure and show

- Shots with `fx=win` off and on, same camera, at three zooms (street, district, town) for the Brașov centre, a Brașov block area, and Cluj. Also one phone-size shot (390 × 844). Look at every shot with the Read tool. Say plainly where it looks wrong (slopes, plinths, party walls, tiny sheds, tall blocks).
- Frame time with the switch off and on (the repo has `viewer/scripts/perf.mjs`; note that the test machine uses a software renderer, so the numbers are relative only).
- The unit tests, the build, and e2e on brasov and fixture pass with the switch off.

## Constraints

- Another agent is changing `viewer/src/` (card text, selection) in another worktree. Keep your change in few files, behind the switch; list every file you touched.
- Do not run pipeline builds: copy the releases you need from `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (brasov, cluj) into your worktree's `viewer/public/towns/` (git ignores them). Work files and shots under `/Volumes/geana/NAS-devbox/3d-cities/work/spike-33/`.
- Use a port other than 5173; stop your processes. Commit on your branch; do not edit `docs/backlog.md`, `docs/activity-log.md`, `docs/specs/`.

## Report

`docs/briefs/reports/33-spike-shader-windows.md`: **Done / Hard / Decided / Measured / Assumed / Open**, shot paths, and your honest recommendation: ship, change, or drop.
