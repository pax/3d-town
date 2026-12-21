# Brief 96 — Landing page as a map: the places as miniatures on an outline of Romania

**For:** Sonnet. **Folders:** `viewer/src/landing.ts`, a new `viewer/src/landing-map.ts` if it helps, the landing rules in the viewer's stylesheet and `viewer/index.html` (the `#landing` part only), `viewer/public/` (one small outline file), a small script in `viewer/scripts/` or `scripts/` that makes the outline, viewer unit tests, the landing checks of `viewer/scripts/e2e.mjs`, one report. No pipeline change, no contract change.

Read first: `viewer/src/landing.ts` and its styles; `viewer/public/towns/index.json` (16 entries; `kind: area` and an optional `tag`); how the landing gets the facts of each town (it fetches each `manifest.json`); the landing checks in `viewer/scripts/e2e.mjs`; the backlog lines "Landing page as a map" and "Landing, left".

## Why

Owner, 2026-12-21: "for landing, could we place all as miniatures on a map?" The owner chose the fixed map with leader lines: an outline of Romania, a dot at each place, the thumbnails in clear space with a thin line to their dot. All places are visible at once. No map library, no tile server.

## Work

1. **Positions.** Each place needs lon and lat on the landing. The manifest of each town holds its origin (read where: the landing fetches the manifests already). Use that; do not add a field to `index.json` by hand. If the manifest does not hold it, stop and report.
2. **Outline of Romania.** One small static file (SVG path or a compact JSON of rings), from an open source that is already pinned on the data disk (the Romania OSM extract has the country boundary relation; the GISint layer `uat-ancpi` pinned in `/Volumes/geana/NAS-devbox/3d-cities/sources/layers/` holds UAT outlines). No download. Simplify it to at most about 15 KB. Write the small script that makes it, name the source and the licence in the file or beside it, and add the credit line to the landing if the source needs one. Projection: a simple one that looks right for Romania (for example equirectangular with the cosine of latitude 46°); the same function places the dots.
3. **Layout: dots, leader lines, thumbnails.**
   - A dot at each place, with its name beside it when there is room.
   - Each thumbnail (the existing `thumb.webp`, name, tag, facts line) sits in clear space: around the outline or over empty parts of it. A thin line joins it to its dot. No two thumbnails overlap; no thumbnail covers a dot; leader lines do not cross where a simple ordering avoids it.
   - The layout must come from an algorithm, not from 16 hand-placed boxes: a new entry in `index.json` must find its place with no code change. A simple method is enough (for example slots on a ring or on the four sides, assigned by angle from the centre of the country, then a pass that removes crossings). Eight places lie within about 60 km of Brașov, and Mamaia touches Constanța: test that case.
   - Hover or focus on a thumbnail highlights its dot and line, and the reverse. A click anywhere on the thumbnail or the dot opens the scene (the same link as today). Keyboard: every place is reachable by Tab, with a visible focus.
4. **Narrow screens.** Below a width where the map cannot hold the thumbnails (choose it from what you see, about 900 px), keep today's card list as it is. The map must not load its outline file there if that is simple.
5. **Keep.** The first paint must not wait for 16 manifests more than today. The credit line and the links stay. The page works without JavaScript errors when a manifest or a thumbnail is missing (the place then shows as a dot with its name).
6. **Tests.** Unit tests for the projection and for the layout (no overlap for the 16 real positions and for 30 synthetic ones; stable order between two runs). e2e: the landing at 1280 × 800 shows 16 thumbnails with no overlap (measure the boxes), each has a line and a dot, a click opens the town; at 390 × 844 the list shows as today. Update the existing landing checks where the structure changes; do not remove a check without a reason in the report.
7. **Look.** Screenshots at 1280 × 800, 1920 × 1080, 1024 × 768 and 390 × 844. Look at each. Say what reads well and what does not (crowding near Brașov, long lines, thumbnails too small). If the result at 1280 × 800 is worse than the card list, say so plainly and show both.

## Output

Report `docs/briefs/reports/96-landing-map.md` with the pictures' folder. Commit on branch `brief-96`.

## Rules

First run `git checkout -B brief-96 main` in your worktree. Do not edit the pipeline, specs, `town.yaml` files, `docs/backlog.md`, `docs/activity-log.md`, or other parts of the viewer than the landing. Other sessions work in `main.ts`, `style.css` and `e2e.mjs` (photo tool, trails): keep your edits in those two shared files to the landing rules and the landing checks, and say exactly which lines. `pnpm e2e` uses the fixed port 5198: if it cannot bind, wait and try again; do not stop a process you did not start. Dev server port 5196 for screenshots; symlink the releases of the main checkout into your worktree's `viewer/public/towns/` (do not commit the links; `index.json` is tracked: do not change it). The Mac disk is nearly full: write pictures and any large file to `/Volumes/geana/NAS-devbox/3d-cities/work/brief-96/`. No push, no upload, no network.
