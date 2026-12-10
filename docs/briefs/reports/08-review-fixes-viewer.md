# Report 08 — Viewer fixes from the Opus review

Branch: `worktree-agent-a82649d6517c659c7`. Code in `viewer/`. Nothing is pushed.

## Done

1. **F3, links by OSM reference.** The viewer writes `s=way/123` and reads an OSM reference or a number (`hash.ts`, `features.ts`: `buildOsmIndex`, `resolveSelection`). A reference that is not in the release gives no selection and the notice "Clădirea din link nu există în această ediție." (also for an unknown fid). One OSM way can occur twice in a release (brasov: fid 100 context and 101 building, `way` shared). The detailed one wins. The hash uses the reference only when it leads back to the same fid, else the fid. Unit tests (hash, features) and e2e section 5.
2. **F2, interval.** Kept in the card, renamed "Dispersia modelului", with the line "Variația între rulările modelului. Nu este eroarea înălțimii." Reason: the interval is useful as model spread, and the line removes the false reading. I did not add the published typical error (MAE 3 m): it exists only for countries with ground truth, not for Romania.
3. **F26, source labels.** `datasetLabel` maps `dataset` to Romanian. A value that looks like a path or key shows "Sursă internă". The EUBUCCO id shows only for EUBUCCO. Pipeline-only keys (`tag`, `rule`, `building`) stay hidden (they are English).
4. **F23, F24, credit line.** Built from `manifest.sources`: "© OpenStreetMap · EUBUCCO · GEDTM30 · Copernicus DEM · Detalii". It wraps instead of cutting. "Detalii" opens the panel. The OSM link is the `url` of the OSM source only if that URL is on openstreetmap.org. Else the link is `https://www.openstreetmap.org/copyright`.
5. **F22, F25, panel.** Release sentence "Conține date X și Y, disponibile sub ODbL 1.0" with the licence link (from `manifest.licence`, `licence_url`). Each source shows its licence (a link when `licence_url` exists) and "Modificări: …" from `changes`. Release strings and file names moved into a folded "Ediții exacte ale datelor".
6. **F4, FrontSide** for `walls`, `roofs`, `context`, `landmarks`. No holes found (see Measured).
7. **Card on the phone.** On max-width 600 px, a pick or a link selection moves the view so the building sits in the middle of the free area above the card (only when it would be hidden). The card and toast sit above the credit line, which can wrap (`--credit-h`).
8. **Missing town.** HTML answer or 404 on `manifest.json` gives "Orașul nu este disponibil încă." Other load errors give a Romanian text with no URL (details go to the console).
9. **New fields.** "Panta acoperișului ≈ 45°"; "Soclu ≈ 1,5 m" only above 0.5 m. Both optional.

Also: fixture regenerated through `make-fixture.mjs` with the new fields (`licence`, `licence_url`, per-source `licence_url` and `changes`, `roof_pitch_deg`, `floor_m`) and Romanian source names. `scene.glb` is unchanged. Shots script gained `panel`, `phone-panel`, `phone-reveal`, `link-unknown`. E2E gained sections 5 to 9. Panel z-index raised above the town button.

## Hard

- A worktree has no `node_modules`: I linked the main checkout's (read only, not committed).
- The first phone test passed without proof: the building was never behind the card. The check now requires the building to start inside the card area, and it found that `pickAt` did not pass `reveal`. Fixed.
- On a 390 px screen the credit line wrapped to two lines and covered the last card row. Fixed with the measured line height.

## Decided

- OSM link falls back to the copyright page (the brief said to use the source `url`): the real `url` is a Geofabrik download of the whole Romania extract, and F24 asks for the copyright page.
- No release licence sentence when the manifest has none. I do not invent a licence the release does not declare.
- Short names: drop version and tile tokens (`GLO-30`, `v0.2`) from `source.name`. No names in code except OSM.
- Toast for the missing building lasts 4.5 s.
- Release names moved into a folded block, because they hold file names (`.tif`).

## Measured

- FrontSide A/B: 14 shots (7 views, 2 towns) plus 24 zoomed shots (z 3, tilt 35, 3 centres, 4 bearings, 2 towns), FrontSide against DoubleSide, same code. Differences above 40/765 per pixel: thin lines only (shadow edges). Areas at least 5 px wide: 0 in every shot except one of 4 px (brasov, centre 110,-100, bearing 0). I looked at several images: no missing wall or roof. Reported pipeline winding defects: none.
- Phone test, brasov: building at y=642 behind the card (top 593) moved to y=296.

## Test results

See the end of this file for the verbatim output.

## Assumed

- Real GPU behaviour of FrontSide shadows (SwiftShader only).
- The new fields on real towns: the parallel rebuild had not landed. Brasov and sibiu were tested with the old files (the new-field checks are skipped there and run on the fixture).
- Touch behaviour on real devices (synthetic taps only).

## Open

- Real releases still carry the Geofabrik URL for OSM, "Sursa datelor" links to it.
- The duplicated OSM way in brasov (fid 100 and 101) looks like a pipeline defect (a building cut at the square edge is listed twice). Not mine to fix.
- `credit` strings of Copernicus and GEDTM30 stay in English (verbatim legal notices).
- Rerun the e2e on the rebuilt releases when they land.

### Test output (verbatim extracts)

- `pnpm build`: `dist/assets/index-BuAbdRJI.js 644.50 kB │ gzip: 164.46 kB` and `✓ built in 111ms`.
- `pnpm test`: `Test Files  4 passed (4)`, `Tests  26 passed (26)`.
- `pnpm e2e` (fixture): 67 PASS, `ALL PASSED`.
- `TOWN=sibiu pnpm e2e`: `ALL PASSED`.
- `TOWN=brasov pnpm e2e`: 3 runs after the last change: one run with `FAIL view glides on after the flick c -60,0 -> -60,0` (`1 FAILED`), the other two `ALL PASSED`. Earlier runs on the same code also passed. The glide check from brief 06 depends on the timing of synthetic mouse events in SwiftShader. I think it is flaky under load (another agent was building on the same Mac), not caused by this change (inertia code is untouched). I did not prove it.
