# Brief 125: Bârlad, bare scene

Owner, 2026-12-24: "I also want to add Barlad". **Base:** `main`. **Branch:** `brief-125`.
**Files:** `towns/barlad/`, one entry in `viewer/public/towns/index.json` (`"draft": true`), `pipeline/sources.lock.json` (new pins only), one report.

## Known
From a 1 km window (`docs/data-sources.md`): 568 OSM buildings, more than 15 % of the area missing in OSM, region RO21. The table says "blocked" for that reason. Rădăuți and Brăila had the same fault and are built with `eubucco_fill`.

## Read first
Briefs 112, 114 and 119 with their reports; `towns/radauti/town.yaml`, `towns/braila/town.yaml` and `towns/miercurea-ciuc/town.yaml`.

## Tasks
1. Measure 1.5 km and 2 km windows as in report 112: centre, buildings, heights, EUBUCCO match and missing area, the switches. The old centre, the main churches (Biserica Domnească and others), the Public Garden, the theatre and the museum must be inside where a useful window allows it. A 2 km scene needs `tile_m: 400`.
2. Build the bare scene, name `Bârlad`. `eubucco_fill_roofs: pitched` if the fill is on. Look at the fill outlines on open ground against the photo (report 114 C, section 4) and leave out the false ones.
3. Views, home camera and `thumb_camera` that show the centre. Make `thumb.webp` with `scripts/thumbs.mjs`.
4. Roof colour from the MApN photo as in brief 114: at most 12 requests and 100 MB. Terrain windows from the usual pinned sources only.
5. List five landmarks for later models, with OSM ids.

## Checks
First view at most 3 MB gzip, whole scene at most 12 MB. Two builds with the same bytes, except the `built` line. The town tests of pytest. `TOWN=barlad pnpm e2e` with your own `PORT`. Pictures in `work/brief-125/pics/`: home, far, centre, square, street, height sources, photo crop. Look at each one.

## Deliver
`docs/briefs/reports/125-barlad.md`: summary first, numbers, honest verdict, faults ranked, downloads, what you did not check, proposed backlog and log lines. Release in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-125/release/barlad`, built from a clean commit.

## Limits

No push, no upload, no change in the main checkout. No Google imagery, no `geoportal.ancpi.ro`, no trail platform. Never put a name, an email address or the project name in a request; use a generic client name. No photo in git: pictures in `tmp/` and downloaded photos serve for measurement only. Do not edit the backlog, the activity log or the contract: propose the lines in the report. Stage only your own paths. Several agents run at the same time: at most one town build and one browser at a time.
