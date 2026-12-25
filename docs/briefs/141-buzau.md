# Brief 141: Buzău

Owner, 2026-12-24: "we should do Buzau too". **Branch:** `brief-141` from local `main`.
**Files:** `towns/buzau/`, one entry in `viewer/public/towns/index.json` (`"draft": true`), `pipeline/sources.lock.json` (new pins only), one report. `atlas.ts` and `places.ts` stay with the overseer.

## Known (`docs/data-sources.md`, 1 km windows)
1,871 OSM buildings, 90 % height-ready, 5 % of the EUBUCCO area missing in OSM, region RO22, UTM/EPSG as the other towns.

## Tasks
1. **Measure** windows of 1.5 and 2 km as in report 126. The scene must hold Piața Dacia with the Palatul Comunal, the Crâng side only if it fits, the bishopric (Episcopia Buzăului) if a 2 km window reaches it. Commit the measurement before the build.
2. **Build** as brief 126 did for Baia Mare (read it with its report, and `towns/braila/town.yaml`): roofs, fill, roof colour and ground photo from the MApN orthophoto (at most 16 requests, 150 MB), views, home camera, `thumb_camera`, `thumb.webp`.
3. **One landmark at least:** Palatul Comunal (the clock tower), as a `composed` model with the method of `docs/specs/landmarks-ten-places.md` (section 36, own test file). Only with photos from two sides: at most 20 Wikimedia Commons requests and 20 MB, for measuring only, never in git. A second one (the cathedral of the bishopric) only if it lies in the scene and has two sides.
4. The terrain under large buildings: brief 140 works on it at the same time. Do not solve it here; report a rise if you see one.

## Limits
No push, no upload, no change in the main checkout, no engine change. No Google imagery, no `geoportal.ancpi.ro`, no trail platform. Never put a name, an email address or the project name in a request. Stage only your own paths; no `git stash`. Do not edit the contract, the backlog or the activity log. One build at a time.

## Checks and deliverables
As in brief 126 ("Checks", "Deliver"), with `work/brief-141/`, and the report `docs/briefs/reports/141-buzau.md`.
