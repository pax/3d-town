# Brief 37 — First view under 3 MB; windows off under the source overlay

**For:** Sonnet. **Folder:** `viewer/` only. **Do not push.**

## Problem

The contract sets a first-view budget of 3 MB of compressed transfer. Brief 31 measured the real first view in Chromium (1280 × 800, home camera, gzip): Brașov 4.85 MB, Sighișoara 4.44, Cluj 4.44, Iași 3.97, Timișoara 3.85, Ploiești 3.82; Constanța 2.40, Sibiu 1.09 and Oradea 0.80 are inside. The home view of a 1.5 km town loads all nine tiles; Brașov loads 9 of 25. Since then the Brașov overview grew by 0.3 MB (forest cones). Read `docs/briefs/reports/31-deploy-script.md` (the measurement method) and `docs/specs/scene-contract.md` (overview, tiles, detail levels, budgets).

## Tasks (one commit each)

1. **Measure first:** a script (`viewer/scripts/first-view.mjs`) that serves the built viewer with gzip, opens a town at its home camera at 1280 × 800 and at 390 × 844, waits until loading settles, and prints the compressed bytes by file and in total. Record the nine towns before any change.
2. **Fix, in the viewer only**, in this order; stop when every town is at or under 3.0 MB at both sizes:
   a. at the home camera show the overview, and load tiles only when the user zooms in or the view settles closer (the overview already has roofs volumes, roads and landmarks);
   b. or load at home only the tiles that the screen centre needs, nearest first, with a byte budget for the first view, and the rest after the first interaction or after an idle time;
   c. `buildings.json` is in the first view: check its share; if it is large, load it after the first frame (picking then waits for it).
   Choose by pictures: the home view must not look worse to a visitor. Take the home shot of Brașov, Cluj and Sighișoara before and after, and one shot 2 s after load; look at them with the Read tool. If the overview alone looks too coarse at home, say so and use option b.
3. **Check in e2e:** a check that fails when the first view of the town under test is over 3.0 MB compressed (skip for schema 1 towns if not applicable; say so).
4. **Windows under the overlay:** windows are on by default (`viewer/src/fx.ts`). When the height-source overlay is on, the window pattern must be off (it tints the source colours); back on when the overlay goes off. Small change; one e2e check or unit test.

## Acceptance

- The table of nine towns, before and after, at both screen sizes, by file.
- No visible pop of the whole scene at load; tiles still load on zoom; selection by link (`s=`) still works when its tile is not loaded yet (it must load that tile).
- Unit tests, `pnpm build`, e2e ALL PASSED on brasov, sighisoara, cluj, sibiu, fixture, fixture-tiled.

## Constraints

- Viewer only. No pipeline change, no release change, no contract change (if the fix needs one, stop and report it).
- Releases are git-ignored build output: copy the nine towns from `/Users/pax/xdev/l/3d-town/viewer/public/towns/` into your worktree (read only there). Another agent is rebuilding Brașov and Timișoara with new roof colours; that does not change the viewer.
- Port other than 5173; stop your processes. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/firstview-37/`.
- Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`.

## Report

`docs/briefs/reports/37-first-view.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, the tables, shot paths and which you opened, test results verbatim, and the spec text to add.
