# Report 122: the next coast scene is ready before the visitor needs it

## Summary

- Part A works: a pill points to the neighbour. A click glides into it.
- Part B works: the neighbour shows its detail tiles in the open page. The change of scene waits for a rest of 2.5 s. `start()` is not rewritten.
- **The goal for the still is not met.** The still stays 1.0 to 1.3 s (median, desktop, warm). The goal was 0.5 s on localhost and 0.8 s at 20 Mbit/s.
- The map is not frozen during the pan any more, because the detail is there before the change.
- Commits on `brief-122`: `4c9afce` (part A), `fa8fb77` (part B), then the report and one e2e correction. No push, no upload.

## What the viewer does

- Pill: it shows when the view is within 1,000 m of a neighbour box and the view centre is not over that neighbour. The text is the scene name. The `aria-label` is "Mergi la <name>".
- Pill states: not loaded (no ring), loading (ring), ready. The overview still starts to load at 500 m, as before.
- Click: an open card closes, the neighbour loads, the camera glides to 400 m inside (no glide with `prefers-reduced-motion`). A move of the visitor during the load cancels the glide.
  If the other scene cannot show a view that wide, the glide also zooms in.
- Tiles: `TileLoader` is reused. A `skin` gives the neighbour tiles their own materials, clip, tile mask and tile photos. One plan covers all scenes: at most 12 tiles load and stay.
- With a loaded neighbour, the plan also runs during a pan (each 250 ms) and reaches up to 500 m ahead. A scene without a loaded neighbour keeps the old plan.
- Change of scene: after 2.5 s of rest, when the early files and the neighbour tiles are in.
- The change is immediate for a click on a neighbour building (the building is selected there), and for search, layers and the trail list when the view is more than 150 m over the neighbour.
- A drag that starts behind the still, before the new page listens, moves the map.
- Touch devices: tiles yes, neighbour photos no.
- A scene without joins: same requests and same data in the first view (`sibiu`, `mamaia`: 30 and 27 requests; the only difference is 276 bytes of `index.html`). The code and style grow by 3.0 KB gzip.

## Numbers

Production build, headless Chromium with the M1 Pro GPU, desktop 1300 x 850 (zoom 1.5) and 390 x 844 touch (zoom 2.5), Mamaia and the port, photo on.
A local server with the cache and gzip rules of `scripts/htaccess.template`. 20 Mbit/s with 40 ms latency (Chromium emulation). Three runs each, median (range).
The Mac was busy (load average 14 to 19). "Before" is `main`.

| | desktop localhost | desktop 20 Mbit/s | phone localhost | phone 20 Mbit/s |
|---|---|---|---|---|
| Edge to full detail, before | 5.1 s (4.7-5.5) | 8.3 s (8.3-8.4) | 4.4 s (4.4-4.7) | 5.5 s (5.4-5.5) |
| Edge to full detail, after | 2.8 s (2.7-3.4) | 4.6 s (4.3-4.6) | 2.8 s (2.7-2.9) | 2.8 s (2.7-2.8) |
| Still, first change, before | 1.52 s | 1.54 s | 1.23 s (1.22-1.57) | 1.54 s |
| Still, first change, after | 1.39 s (1.22-1.43) | 1.40 s (1.33-1.63) | 1.13 s (1.11-1.23) | 1.52 s |
| Still, warm, before (9 changes) | 1.25 s (1.17-1.34) | 1.35 s (1.28-1.45) | 0.71 s (0.65-1.04) | 0.82 s (0.79-1.09) |
| Still, warm, after (9 changes) | 1.04 s (1.00-1.45) | 1.30 s (1.21-1.45) | 0.86 s (0.70-1.18) | 0.91 s (0.83-1.35) |
| Longest frame in the pan, before | 17 ms | 17 ms | 17 ms | 17 ms |
| Longest frame in the pan, after | 50 ms (33-50) | 33 ms (33-50) | 17 ms | 17 ms |

"Edge to full detail": from the moment that the view centre passes the edge of the port box, in a pan of 2 s. It includes the rest of that pan.

| Memory after the change | desktop before / after | phone before / after |
|---|---|---|
| JavaScript heap | 92 / 105 MB | 65 / 70 MB |
| Textures on the graphics card (counted at the WebGL calls) | 493 / 557 MB | 307 / 307 MB |
| Geometries | 71 / 87 | 37 / 43 |

## Why the still is not shorter

The reload is quick (the new page starts 35 ms after the still). The new page shows its overview after about 0.25 s. Then it parses the tiles of the view and sends the photos to the graphics card. These are long tasks on the main thread (up to 270 ms).
A shorter still needs a change of scene without a reload. That is a rewrite of `start()`, which the brief excludes. The other choice is to take the still away before the tiles are in, which shows a coarse map.

## Found on the way

- The neighbour tiles hide the overview pieces that show the neighbour photo. The photo then went to the graphics card in the middle of a pan (one frame of 250 ms at 20 Mbit/s). The viewer now sends it when it loads, but not behind a still.
- `pnpm build` in a worktree with release links copies all releases into `viewer/dist` (1.7 GB on the internal disk). The measurements use a build with `copyPublicDir: false`.

## Checks

| Check | Result |
|---|---|
| `pnpm test` | 236 pass |
| `pnpm build` (strict `tsc`, then Vite) | pass; the last builds run `tsc` and Vite without the copy of `public/` |
| e2e `mamaia` (last run) | 289 pass, 3 fail: the three known ones. One earlier run also failed "render loop stops after the glide" (31 to 32 frames). |
| e2e `constanta-port` | 256 pass |
| e2e `petromidia` | 224 pass |
| e2e `sibiu`, `fixture`, `fixture-tiled` | 214, 142, 193 pass |

The check "a click on a building" of section 117 failed in two early runs: its click points missed, or the automatic change came first. The check now clicks on known buildings while no automatic change can happen.
`sibiu`, `fixture` and `fixture-tiled` ran before this last correction. The correction is in the joined part only, which they do not run.

New e2e checks (section 117, for each neighbour): pill away and near, its place, name and state, click and tap; tiles of the neighbour, the common budget, the later change, the click on a building, search, a drag behind the still.
New unit tests: the glide target, the direction and place of the pill, the common plan.

## Limits

- Not checked: a real phone, Safari, Firefox.
- The neighbour tiles have no edge lines in "Rețea" and "Lut", no source colours, no palette roofs, and they do not follow the switch "Drumuri" after they load.
- The neighbour has no labels, routes or information layers until the change.
- On a touch device the picture changes at the change of scene when the photo is on: the neighbour has no photo before it.
- A click on a neighbour building needs its `buildings.json` (about 1 MB). It is normally in the cache.
- Search, layers and the trail list change the scene only when the view is more than 150 m over the neighbour.

## Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-122/pics/`: `sheet-pill-1300-day.png`, `sheet-pill-1300-winter.png`, `sheet-pill-390-day.png`, `sheet-pill-390-winter.png` (each direction, loading and ready), `b-before.png` and `b-after.png` (the same view before and after the change).
Measurement data: `work/brief-122/measure/before.log` and `final.log`.

## Choices

- The overview still loads at 500 m, not at 1,000 m with the pill. Cost: between 500 m and 1,000 m the pill has no state.
- The tile budget is common, so the open scene can hold fewer tiles near an edge.

## Proposed lines

**Contract v2.57** (`towns/index.json`, `joins`): "A viewer draws the detail tiles of a joined scene at its offset, with the box of the open scene cut out. One budget of resident tiles covers all drawn scenes. A viewer draws the tile photos of a joined scene under the same conditions as its scene photo."
This replaces the sentence of v2.56 "It loads no tile photo of a joined scene."

**Backlog:**
- `[x]` Coast: a pill points to the neighbour scene; the neighbour shows its detail in place; the change waits for a rest (brief 122).
- `[ ]` Waits for owner: merge `brief-122` and upload the viewer.
- `[ ]` Coast: the still of a scene change takes 1.0 to 1.3 s. A change without a reload is necessary for less.

**Activity log:**
`### 2026-12-24 — The next coast scene is ready before the visitor needs it (brief 122)`
Done: pill with glide; neighbour tiles in place; change after 2.5 s of rest. Measured: edge to full detail 5.1 to 2.8 s (desktop localhost), 8.3 to 4.6 s at 20 Mbit/s; still 1.04 s warm (goal 0.5 s not met); longest frame 17 to 50 ms on desktop.
Hard: the still holds for the tile parse and the texture upload of the new page. Decided: keep the reload; no rewrite of `start()`. Cost: the still stays about 1 s.
