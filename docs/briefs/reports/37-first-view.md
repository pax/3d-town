# Report 37 — First view under 3 MB; windows off under the overlay

Branch `worktree-agent-a33fea23ac0609cdb`. Viewer only: no pipeline, release, contract or spec change.

## Done
- `viewer/scripts/first-view.mjs` (new): opens each town at its home camera at 1280 x 800 and 390 x 844, waits for the viewer to be quiet, prints the compressed bytes by file (`--json`, `--shots`, `--q ?fvb=<bytes>`). `PROD=1` uses the built viewer. `lib.mjs` got `trackTransfer` (gzip level 6 of every response body, as a web server sends it) and `FIRST_VIEW_BUDGET`.
- Fix, option b of the brief: `viewer/src/lod.ts` (`firstViewBudget`, budget argument of `planTiles`) and `viewer/src/main.ts`. Until the visitor touches the view, or 3 s after the first frame, only the tiles that the screen box shows (no margin) load, nearest first, while their estimated transfer fits 3 MB.
- e2e: sections 13 (first view <= 3 MB; `s=` link) and 14 (windows under the overlay). Unit tests: 5 new in `tests/lod.test.ts`.
- Windows: `fx.ts` exports the uniform `fxWindows`; the wall shader tests `uFxOn`; `setOverlay` sets it to 0 and back to 1. No shader recompile.

## Decided
- **Option b, not a.** Option a (overview only at home) gives 1.4 to 2.6 MB, but the overview has flat-top volumes, no forest trees and no tree shadows. The 1280 x 800 home view shows 4 to 6 tiles of the town, so a visitor would see boxes at the edges. Option b keeps the tiles at the screen centre in full detail.
- **Estimate from the manifest, not from the network.** `gzip_bytes` of overview and tiles x 1.08 (the pipeline value is about 6 % lower than gzip level 6), `buildings.json` bytes x 0.15 (measured 0.12), shell 190 KB (measured 171 KB). Same result in dev and prod. Cost: an estimate; measured results are 2.51 to 2.81 MB, so the margin is 0.2 to 0.5 MB.
- **The tile under the view centre and the tile of a linked building load before the first frame, outside the budget** (existing code). The linked tile is paid first from the budget; the centre tile is not special-cased. Brașov centre tile is 0.52 MB.
- **First view ends** at the first pointerdown, wheel, key or touch, at a hash change, or 3 s after the first frame. Then the held-back tiles load with the old rule (margin 120 m, nearest first, 3 at a time). 3 s is my choice: short enough that the missing detail goes away on its own, long enough for the 2 s shot. The idle timer is not part of `quiet()`.
- `buildings.json` (option c) not deferred: Brașov 0.26 MB would not buy another tile (0.4 to 0.5 MB), and tiles need it for the window floors.
- `?fvb=<bytes>` (debug): another budget; 0 = no tile beyond the centre tile; negative = old behaviour.
- e2e counts the shell as 190 KB on the dev server (it serves a bigger, unminified shell); with `PROD=1` it counts all responses. The check applies to schema 1 too (file + buildings.json). The `s=` link check skips schema 1 and fixtures without OSM reference (no tile).

## Measured
Gzip level 6 of each response body, Chromium 1280 x 800 and 390 x 844 (software GL), cache off, built viewer. "Total" counts every response until the viewer is quiet, the shell included. Totals are higher than report 31 by 0.17 MB (the shell was reported apart there); Brașov also grew 0.3 MB since.

### 1280x800  (MB, gzip level 6; first view = until quiet)

| Town | shell | manifest | overview/scene | buildings.json | tiles (n) | **total before** | tiles after (n) | **total after** | after, +6 s idle |
|---|---|---|---|---|---|---|---|---|---|
| brasov | 0.17 | 0.00 | 1.66 | 0.26 | 3.47 (9) | **5.56** | 0.52 (1) | **2.61** | 5.56 |
| sighisoara | 0.17 | 0.00 | 0.62 | 0.16 | 3.96 (9) | **4.91** | 1.62 (3) | **2.58** | 4.91 |
| cluj | 0.17 | 0.00 | 0.59 | 0.08 | 3.97 (9) | **4.82** | 1.66 (3) | **2.51** | 4.82 |
| iasi | 0.17 | 0.00 | 0.56 | 0.10 | 3.57 (9) | **4.41** | 1.98 (5) | **2.81** | 4.41 |
| timisoara | 0.17 | 0.00 | 0.46 | 0.05 | 3.62 (9) | **4.31** | 2.11 (5) | **2.80** | 4.31 |
| ploiesti | 0.17 | 0.00 | 0.58 | 0.13 | 3.23 (9) | **4.12** | 1.78 (5) | **2.67** | 4.12 |
| constanta | 0.17 | 0.00 | 0.27 | 0.03 | 2.32 (9) | **2.80** | 2.32 (9) | **2.80** | 2.80 |
| sibiu | 0.17 | 0.00 | 1.10 | 0.04 | 0.00 (0) | **1.32** | 0.00 (0) | **1.32** | 1.32 |
| oradea | 0.17 | 0.00 | 0.81 | 0.02 | 0.00 (0) | **1.00** | 0.00 (0) | **1.00** | 1.00 |

### 390x844  (MB, gzip level 6; first view = until quiet)

| Town | shell | manifest | overview/scene | buildings.json | tiles (n) | **total before** | tiles after (n) | **total after** | after, +6 s idle |
|---|---|---|---|---|---|---|---|---|---|
| brasov | 0.17 | 0.00 | 1.66 | 0.26 | 0.00 (0) | **2.09** | 0.00 (0) | **2.09** | 2.09 |
| sighisoara | 0.17 | 0.00 | 0.62 | 0.16 | 0.00 (0) | **0.95** | 0.00 (0) | **0.95** | 0.95 |
| cluj | 0.17 | 0.00 | 0.59 | 0.08 | 0.00 (0) | **0.85** | 0.00 (0) | **0.85** | 0.85 |
| iasi | 0.17 | 0.00 | 0.56 | 0.10 | 0.00 (0) | **0.83** | 0.00 (0) | **0.84** | 0.84 |
| timisoara | 0.17 | 0.00 | 0.46 | 0.05 | 0.00 (0) | **0.69** | 0.00 (0) | **0.69** | 0.69 |
| ploiesti | 0.17 | 0.00 | 0.58 | 0.13 | 0.00 (0) | **0.89** | 0.00 (0) | **0.89** | 0.89 |
| constanta | 0.17 | 0.00 | 0.27 | 0.03 | 0.00 (0) | **0.48** | 0.00 (0) | **0.48** | 0.48 |
| sibiu | 0.17 | 0.00 | 1.10 | 0.04 | 0.00 (0) | **1.32** | 0.00 (0) | **1.32** | 1.32 |
| oradea | 0.17 | 0.00 | 0.81 | 0.02 | 0.00 (0) | **1.00** | 0.00 (0) | **1.00** | 1.00 |

By file, one example from the e2e run (dev server, so no shell): Brașov `overview.glb 1656k, buildings.json 257k, tiles/2_2.glb 520k` = 2.43 MB + 0.19 allowance = 2.63 MB. Sighișoara `overview 619k, buildings 160k, tiles 1_1 747k, 1_0 421k, 0_1 453k`. All files of all runs: `/Volumes/geana/NAS-devbox/3d-cities/work/firstview-37/before.json`, `/Volumes/geana/NAS-devbox/3d-cities/work/firstview-37/after.json`.

Before: 6 towns over 3 MB at 1280 x 800 (4.12 to 5.56 MB); at 390 x 844 every town was inside (the home scale there is above the load scale, so no tile loads). After: every town 1.00 to 2.81 MB at both sizes. Constanța loads all 9 tiles in 2.80 MB (small tiles).

Tile loading after the first view: at the first touch, or 3 s after the first frame, the plan has no budget: tiles that meet the screen box plus 120 m, nearest to the view centre first, 3 at a time. At +6 s the totals equal the old totals (Brașov 5.56 MB, Cluj 4.82 MB). So the budget moves the transfer, it does not remove it for a visitor who waits. The measured first view is "until the first touch or 3 s".

## Pictures (all opened with Read)
`/Volumes/geana/NAS-devbox/3d-cities/work/firstview-37/before-shots/` and `/Volumes/geana/NAS-devbox/3d-cities/work/firstview-37/after-shots/`, names `<town>-1280-first|settled|2s|late.png`; overview only: `/Volumes/geana/NAS-devbox/3d-cities/work/firstview-37/ovonly-shots/`.
- Brașov before-settled / after-settled and after-2s: the square, the Black Church, the centre streets and roofs are the same. Lost for 3 s: the left forest slope (blurred green, no trees, no hill paths), the lower-left houses and the right edge. They are the overview. After-late equals before-settled.
- Cluj after-settled: almost the same; small differences at the right edge (volumes instead of roofs, the green at the bottom right).
- Sighișoara after-settled: the old town and the church hill are the same; the bottom third and the right edge are overview (flat boxes, no trees on the slope, tree shadows without trees).
- Overview only (`fvb=0`, Sighișoara): clearly coarser, boxes everywhere beyond the centre tile. This is why option a is not chosen.
- **Verdict: the home view loses detail at its edges for up to 3 s (Brașov most, 1 of about 4 visible tiles), not at its centre.** It is not identical to before. No whole-scene pop: the overview is always there, tiles swap in one by one as before.

## Link with `s=`
e2e 13: Brașov `s=` a building in tile 0_4: selected 1029, tile ready. Sighișoara 537 (tile 0_0), Cluj 1322 (tile 2_2), fixture-tiled 5 (tile 0_2): all PASS. The linked tile loads before the first frame (existing `ensure`) and is paid first from the budget. Existing check 11 (link to a far tile) and check 10 (link from afar) also pass.

## Test results (verbatim)
```
pnpm test:   Test Files  5 passed (5)   Tests  54 passed (54)
pnpm build:  ✓ built in 577ms  (js 659.81 kB, gzip 170.30 kB)
e2e (dev server, TOWN=...):
fixture: ALL PASSED (73 PASS, 0 FAIL)
fixture-tiled: ALL PASSED (83 PASS, 0 FAIL)
sibiu: ALL PASSED (86 PASS, 0 FAIL)
brasov: ALL PASSED (90 PASS, 0 FAIL)
sighisoara: ALL PASSED (91 PASS, 0 FAIL)
cluj: ALL PASSED (90 PASS, 0 FAIL)
```
e2e first-view lines: fixture 0.32 MB, fixture-tiled 0.36, sibiu 1.33, brasov 2.63, sighisoara 2.59, cluj 2.53 (all PASS, limit 3.00).

## Hard
- Timing in software GL: one e2e run takes 5 to 12 minutes.
- `first-view.mjs` cannot read the wire size from the page; it gzips each body itself (level 6). A real Apache may differ by a few percent; the margin covers it.

## Assumed (not measured)
- gzip level 6 matches the real server. Brotli would be smaller.
- A real GPU shows the same tile order; only load timing changes.
- The mobile case: tiles do not load at home on 390 x 844 (scale above 1.2 m per pixel); a phone in landscape or a tablet was not measured.

## Open
- Brașov: the overview is 1.66 MB of 2.6 MB. A smaller overview (forest cones, 5.6 MB raw) needs a pipeline change and would let one more tile in. Not done: viewer only.
- A visitor who waits gets the old 4 to 5.6 MB in the first 10 s. The budget limits the first view, not the total.
- The idle time (3 s) is a guess; no user test.
- Spec text to add to `docs/specs/scene-contract.md` (budget paragraph, line 78 area): "First view (schema 2): the viewer loads the overview, `buildings.json` and, before the first interaction or at most 3 s after the first frame, only the tiles that the screen shows, nearest first, while the estimated compressed transfer stays at or under 3 MB with the viewer shell. It estimates the transfer from `gzip_bytes` of the manifest. The tile under the view centre and the tile of a linked building always load. After the first interaction the normal detail rule applies. `gzip_bytes` is therefore required for the overview and every tile." Also: "Viewer: while the source-colour overlay is on, the window pattern is off."

## Files touched
`viewer/scripts/first-view.mjs` (new), `viewer/scripts/lib.mjs`, `viewer/scripts/e2e.mjs`, `viewer/src/lod.ts`, `viewer/src/main.ts`, `viewer/src/town.ts`, `viewer/src/fx.ts`, `viewer/src/types.ts`, `viewer/tests/lod.test.ts`, this report. Town releases copied into `viewer/public/towns/` (git ignored).
