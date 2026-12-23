# Brief 119: Miercurea Ciuc / Csíkszereda, bare scene

**For:** Sonnet. **Author:** session `3d-worker-2312` (Opus), 2026-12-23. **Branch and worktree:** `brief-119`.
**Folders:** `towns/miercurea-ciuc/`, one entry in `viewer/public/towns/index.json` (`"draft": true`), `pipeline/sources.lock.json` (new pins only), one report.

## Known

From a 1 km window: 670 OSM buildings, 100 % with a usable height, EUBUCCO area missing in OSM 7 %, region RO12.

## Read first

`docs/briefs/112-ten-places-measure.md` and `114-ten-places-build.md` with report `114-ten-places-a.md` (Sfântu Gheorghe is the nearest example, `towns/sfantu-gheorghe/town.yaml`).

## Tasks

1. Measure 1.5 km and 2 km windows as in report 112: centre, buildings, heights, EUBUCCO match and missing area, the switches. The Mikó castle, Piața Libertății, the town hall and the main churches must be inside. Say if the Șumuleu Ciuc church (Csíksomlyó) fits a useful window; do not stretch the scene for it. A 2 km scene needs `tile_m: 400`.
2. Build the bare scene. Name: `Miercurea Ciuc / Csíkszereda` (check that the menu and the title take the length, at 1280 px and at 390 px; if not, say so and propose). `eubucco_fill_roofs: pitched` if the fill is on.
3. Views, home camera and `thumb_camera` that show the castle and the square. Make `thumb.webp` with `scripts/thumbs.mjs`.
4. Roof colour from the MApN photo as in brief 114: at most 12 requests and 100 MB. Terrain windows from the usual pinned sources only.
5. List five landmarks for later models, with OSM ids.

## Limits

No Google imagery, no `geoportal.ancpi.ro`. Never put a name, an email address or the project name in a request. No engine change. Do not edit the contract, the backlog or the activity log. No push, no upload.

## Checks

First view at most 3 MB gzip, whole scene at most 12 MB. Two builds with the same bytes, except the `built` line. `TOWN=miercurea-ciuc pnpm e2e` with your own `PORT`. Pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-119/pics/`: home, far, castle, square, street, height sources, photo crop. Look at each one.

## Deliver

`docs/briefs/reports/119-miercurea-ciuc.md`: summary first, numbers, honest verdict, faults ranked, downloads, what you did not check, proposed backlog and log lines. Release in `work/brief-119/release/miercurea-ciuc`, built from a clean commit.
