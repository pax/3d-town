# Brief 126: Sinaia and Baia Mare, bare scenes

Owner, 2026-12-24: "we should also start Sinaia, and Baia Mare". **Base:** `main`. **Branch:** `brief-126`.
**Files:** `towns/sinaia/`, `towns/baia-mare/`, two entries in `viewer/public/towns/index.json` (`"draft": true`), `pipeline/sources.lock.json` (new pins only; brief 125 also adds pins, so touch no other line), one report.

## Known, from 1 km windows (`docs/data-sources.md`)
| | OSM buildings | Height-ready | EUBUCCO area missing in OSM | Region |
|---|---|---|---|---|
| Sinaia | 603 | 81 % | 3 % | RO31 |
| Baia Mare | 743 | 55 % | 58 % | RO11 |

- Sinaia lies in a steep valley, inside the area scene `bucegi` (19 km). Read how `herculane` (2.5 km, valley) handles relief, forest and size.
- Baia Mare has the largest gap in OSM of all our places: more than half of the building area comes only from EUBUCCO.

## Read first
Briefs 112, 114 and 119 with their reports; `towns/herculane/town.yaml`, `towns/braila/town.yaml`, `towns/miercurea-ciuc/town.yaml`.

## Tasks
1. **Measure** both as in report 112: windows of 1.5, 2 and (Sinaia) 2.5 km, centre, buildings, heights, EUBUCCO match and missing area, switches. Commit the measurement before the builds.
   - Sinaia must hold: Castelul Peleș and Pelișor, Mânăstirea Sinaia, the Casino and Parcul Dimitrie Ghica, the railway station, the lower cable car station if a useful window allows it.
   - Baia Mare must hold: Piața Libertății, Turnul Ștefan, Casa Iancu de Hunedoara, Catedrala Sfânta Treime, Bastionul Măcelarilor; the large new Orthodox cathedral only if it fits.
2. **Build** Sinaia first, then Baia Mare. `eubucco_fill_roofs: pitched` if the fill is on. In Baia Mare look at the fill outlines against the photo (report 114 C, section 4) and leave out the false ones.
3. **Sinaia and `bucegi`:** set `related` in `index.json`, so that the menu links the two. Check the jump in both directions.
4. Views, home camera and `thumb_camera` that show the best of each place (Peleș with the forest; the old square with Turnul Ștefan). `thumb.webp` with `scripts/thumbs.mjs`.
5. Roof colour from the MApN photo as in brief 114: at most 16 requests and 150 MB for each place. Terrain windows from the usual pinned sources only; one new Copernicus tile for Baia Mare is allowed.
6. List five landmarks for each place for later models, with OSM ids, and the free photos that exist for them (names only).

## Limits
No push, no upload, no change in the main checkout. No engine change. No Google imagery, no `geoportal.ancpi.ro`, no trail platform. Never put a name, an email address or the project name in a request. No image in git. Do not edit the contract, the backlog or the activity log.

## Checks
First view at most 3 MB gzip; whole scene at most 12 MB (Sinaia with forest: report it if it is more). Two builds with the same bytes, except the `built` line. The town tests of pytest. `pnpm e2e` for both, with your own `PORT`. Pictures of each place in `work/brief-126/pics/`: home, far, centre, main sight, street, height sources, photo crop. Look at each one.

## Deliver
`docs/briefs/reports/126-sinaia-baia-mare.md`: summary first, numbers, honest verdict for each place, faults ranked, downloads, what you did not check, proposed backlog and log lines. Releases in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-126/release/<id>`, built from a clean commit.
