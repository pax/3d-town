# Report 117: neighbour scenes that load as one place

## Summary

- Both parts work for `constanta-port` + `mamaia` + `petromidia`. No pipeline change, no new dependency, no rewrite of `start()`.
- The change of the open scene takes 0.45 to 1.15 s on localhost, and 0.9 to 1.1 s warm on 20 Mbit/s. A cold change on 20 Mbit/s takes 3.1 s.
- The point error is at most 0.06 m. The picture shift between the still and the new scene is 0 px. No history entry. No blank frame.
- The first view keeps its bytes. A scene without `joins` reads no neighbour.
- Verdict: **publish**, after the owner sees the ground-photo boundary between the port and Mamaia (below).

## What the viewer does

- `towns/index.json`: `"joins"` on `mamaia` names `constanta-port` and `petromidia`. The link counts in both directions.
- After the first view, the viewer reads the manifest of each joined scene. It loads the overview files only when the view comes within 500 m of its box.
  The brief said to load the manifest near the edge. The viewer cannot know where the box of the neighbour is without the manifest (16 to 36 KB gzip).
- The neighbour has its own materials: no ground photo, no tile mask. Winter, contours and hill shading follow the open scene. "Lut" gives it the pale tones.
- The box of the open scene wins: clip planes cut the neighbour inside it. The clip starts about two pixels inside the box.
  Reason: `discard` runs per pixel, not per MSAA sample, so a clip exactly on the edge left a hairline. A polygon offset (depth only) lets the open scene win the overlap strip.
- The change: target more than 150 m outside the open box, inside the neighbour, camera at rest for 0.45 s. It draws the canvas as a JPEG, keeps it in `sessionStorage`,
  replaces the hash and reloads. A script in `index.html` shows the still before the first paint. The still fades when tiles, layers, photo and neighbour are in (10 s limit).
- No change while a card, a selection, a route, the placement tool or a window or menu is open.
- No change when the other scene cannot show the same ground width (a far view). The view stays in the open scene.
- A switch that the open scene does not have (the ground photo in Mamaia) takes the `default_layers` value of the other scene. Other switches go along.

## Times

Still to the same picture. Production build, headless Chromium with the M1 Pro GPU, 1440 x 900.

| Change | localhost cold | localhost warm | 20 Mbit/s, 40 ms, cold | 20 Mbit/s, 40 ms, warm | phone viewport, localhost cold / warm |
|---|---|---|---|---|---|
| mamaia to constanta-port | 0.89 to 1.02 s | 0.76 to 0.83 s | 3.08 s | 1.11 s | 1.15 / 0.86 s |
| constanta-port to mamaia | 0.53 s | 0.52 to 0.54 s | 0.92 s | 0.91 s | 0.45 / 0.45 s |

- The goal (at most 1.5 s warm) is met.
- A cold change to the port transfers 5.0 MB: `ortho.webp` 3.3 MB, `buildings.json` 1.1 MB, layers and info 0.6 MB. The still holds until the photo is in.
- "Back, cold" is not a cold load: the visitor came from that scene, so its files are in the cache (0 bytes transferred).

## First view, memory

| Scene (desktop) | First-view bytes, raw / gzip (same as `main`) | Heap without / with neighbour | Geometries | Textures | Neighbour transfer, gzip |
|---|---|---|---|---|---|
| mamaia (two neighbours) | 12.39 / 2.70 MB | 29 / 44 MB | 205 / 289 | 4 / 6 | 3.19 MB |
| constanta-port | 18.94 / 7.01 MB | 37 / 45 MB | 306 / 320 | 4 / 5 | 1.92 MB |
| petromidia | 2.23 / 0.67 MB | 10 / 19 MB | 100 / 140 | 3 / 4 | 1.92 MB |
| sibiu (no joins) | 8.60 / 2.34 MB | 29 / 29 MB | 100 / 100 | 12 / 12 | 0 |

- The cover textures of the neighbours take 3 to 11 MB of GPU memory each (decoded, with mipmaps; computed from the pixel size).
- Phone (390 x 844): heap 29 to 45 MB (mamaia), 36 to 37 MB (port, neighbour not near at home), 10 to 19 MB (petromidia).
- **Proposal: keep the neighbour on phones.** The numbers are small. A real phone is not measured.

## Checks

| Check | Result |
|---|---|
| `pnpm test` | 227 pass (15 new in `tests/joined.test.ts`) |
| `pnpm build` | pass |
| e2e `fixture`, `sibiu` | all pass |
| e2e `constanta-port`, `petromidia` | all pass (227 and 190) |
| e2e `mamaia` | 3 fail, the same 3 fail on `main` (9392945): "bearing changed by keys" (wrap at 360), two phone-tap checks |
| Pictures | looked at: both edges, both sides, high and low; before, during, after; phone; winter; "Lut" |

Two e2e changes outside the new block: the "geometry freed" check waits for the neighbours of a joined scene. The new block is section 117.

## Limits and open points

- **The port draws its ground photo by default; Mamaia has no photo.** From the port the boundary is very visible, and the change from Mamaia to the port changes the ground at the end of the fade.
  Choices: give Mamaia and Petromidia a photo (pipeline work), draw the neighbour's photo in the viewer (+3.3 MB), or take `ortho` out of the port's default layers.
- After a change, the old scene shows its overview only: detail of its tiles is gone from the part that stays in view.
- The boxes have different widths. Where one scene is wider, the background shows beside the narrower one, as before.
- "Rețea" and "Lut" draw no edge lines on the neighbour. The source-colour overlays do not colour the neighbour.
- The neighbour has no labels, routes, layers or picking.
- The still holds the canvas only. Labels, photo markers and the credit line come back when the new page draws them. Some toolbar buttons appear after about 0.2 s.
- Port to Mamaia and back turns the port photo on again, also if the visitor turned it off in the port.
- Until the neighbour has loaded, the camera stops at the edge of the open scene.
- A failed neighbour load writes no viewer error; the browser logs the failed request.

## Not checked

- A real phone, Safari, Firefox. Paint holding over a reload is measured in headless Chromium only; another browser can show a short blank.
- Cache headers of the static host: the warm times assume a cache with revalidation (the Vite preview server).
- `scripts/first-view.mjs`, `perf.mjs`; the frame rate with a neighbour.

## Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-117/pics/`: `sheet-edges.png` (and `a-` to `h-`), `change-1-before.png`, `change-2-during.png`, `change-3-after.png`,
`phone-change-sheet.png`, `winter-change-sheet.png`, `j-phone-mamaia.png`, `k-winter-clay.png`, `frames-*.png`.

## Proposed lines

**Contract v2.55** (`towns/index.json`): "An entry can carry `joins`: a list of town ids. The link counts in both directions. Both scenes must be schema 2 releases in EPSG:3844
with `origin.east`, `origin.north` and `origin.elevation`. The viewer draws the overview of a joined scene beside the open one; the box of the open scene wins an overlap.
A draft entry is not joined."

**Backlog:**
- `[x]` Neighbour scenes load as one place: port, Mamaia, Petromidia (brief 117).
- `[ ]` Waits for owner: ground photo on the coast. The port shows it by default, Mamaia and Petromidia have none, so the joined view has a hard boundary.
- `[ ]` e2e mamaia: "bearing changed by keys" fails when the home bearing plus 15 degrees passes 360; two phone-tap checks fail.

**Activity log:**
`### 2026-12-23 — Neighbour scenes load as one place (brief 117)`
Done: overview of a joined scene in place; change of the open scene behind a still picture. Measured: 0.5 to 1.1 s warm, 3.1 s cold on 20 Mbit/s, 0.06 m point error, first-view bytes unchanged.
Hard: a clip on the exact edge left an MSAA hairline; a 0.3 m sink and a slope polygon offset each showed the skirt as a line. Decided: reload with a still, not a change without a reload (the goal is met).
