# Report 157: three monument pages from photo scans

## Summary

- Castelul Cantacuzino, Cetatea Rupea and Biserica din Prejmer each have a page in "Proiecte speciale", with one version "Scanare foto", four presets, the credit and a picture.
- All three scans are true records of the places. No scan was stopped. No model is drawn.
- Start page: one small card and one pin of the country map for each. The "în apropiere" rows use them.
- No download. No push. No upload.
- **The `scan.glb` files are not in git. They exist only in the worktree `brief-157`.** Keep the worktree until the upload, or build them again (below).

## Files

| Page | Triangles of the source | Triangles on the page | `scan.glb` | Picture of the scan |
|---|---|---|---|---|
| `castelul-cantacuzino` | 2,750,036 | 573,847 | 6,899,292 bytes | two of 2048 px |
| `cetatea-rupea` | 1,549,999 | 147,113 | 2,597,844 bytes | one of 4096 px |
| `biserica-prejmer` | 4,444,718 | 311,088 | 2,330,936 bytes | two of 1024 px (as the source) |

Build (from the repository root): `GLTFPACK=<gltfpack 0.22 cli.js> python experiments/scans/monument.py <name> <work folder>`, with the pipeline Python. The work folder keeps the output of `prep.py`; an existing file there is used again. Two builds gave the same bytes.

Cards: 12 files in `viewer/public/atlas/` and `atlas/icons/`, 90 KB in all.

## Scale, turn and level

Each scan was turned, scaled and placed with a similarity fit to OpenStreetMap (extract of the pinned Romania file). The overlay pictures agree.

| Scan | Metres for one file unit | Evidence | Level |
|---|---|---|---|
| Cantacuzino | 3.203 | 4 points picked by hand (corners, courtyard fountain, main block): residuals 0.6 to 2.1 m | not changed |
| Rupea | 161.16 | OSM town wall against a traced wall: median 0.57 m, 80th percentile 1.37 m | **the source was tilted 8.8 degrees; corrected** |
| Prejmer | 0.937 | 5 points picked by hand (church, bastions): residuals 1.1 to 3.6 m; ring wall and church agree in the overlay | not changed |

- Rupea tilt: a plane fit against Copernicus GLO-30 gave 8.5 degrees east and -2.4 north (368 cells, RMS 0.93 m). After the correction: -0.66 and -0.19 degrees.
- Prejmer: the ground of the scan itself slopes 0.6 degrees. It was left as it is.
- Cantacuzino: the ground of the scan rises 8.8 degrees to the east. Copernicus agrees to within about 2 degrees (it includes the forest), so this is the real slope.
- **Not verified:** the heights. No published height was compared. For Rupea, a free vertical term in the fit against Copernicus asks for 7 to 9 % less height. A 30 m surface model flattens a sharp hill, so nothing was changed.

## Faults of each scan

**Castelul Cantacuzino** (Dok11)
- Temporary things are in the scan: the banner of the Da Vinci exhibition (2022) on the facade, a glass tent in the courtyard, café tables, terrace umbrellas, cars.
- The trees are rough: large flat facets, loose tops, one small floating piece above the forest.
- Seen from close, some hidden corners have flat grey facets.
- The cut removed the outer ring of coarse triangles. The edge of the park is ragged.
- Simplification to 12 % opened cracks in the roofs and the ground. 30 % has none that I saw. This is why the file is the largest.

**Cetatea Rupea** (FAE_Drones)
- The state is that of 2014 (title of the source). The page says so.
- Flat, pale light. Walls and rock are soft from close. The roofs are smooth, without tiles.
- The source was tilted (above).
- The road and most of the parking places are cut away.

**Biserica din Prejmer** (Institutul Național al Patrimoniului)
- **The ground of the courtyard has a ring-shaped hole** between the church and the wall. The sky shows through it in views from above.
- **The 1k picture looks poor from close.** The galleries inside the ring wall are a blur. From the preset distances it is acceptable. The 4k picture on the source page would help; it was not downloaded.
- Removed: the library trees and the plinth that the author added (15,078 triangles). A conifer and two bushes remain in the photo mesh.

## Viewer

- `atlas.ts`: three small cards before "Scanări foto".
- `places.ts`: three entries in `MONUMENT_AT`. **No group and no new rule:** a group would remove the card, because a part of a place has no card. The distance rule then places the links.
- Longest "în apropiere" row: 9 links before and after. The row of Brașov stays at 9.
- **The rule drops other links to make room.** Change this if a lost link matters:

| Page | New | Lost |
|---|---|---|
| Brașov, Brașov MTB, Trasee | Biserica din Prejmer | Castelul Bran |
| Prejmer, Sfântu Gheorghe | Biserica din Prejmer | Râșnov and its citadel |
| Sinaia, Bucegi | Castelul Cantacuzino | Râșnov and its citadel |
| Poiana Brașov | Castelul Cantacuzino | Bucegi |
| Ploiești | Castelul Cantacuzino | Bucegi |
| Viscri | Cetatea Rupea | Sighișoara is not in the row any more |
| Saschiz | Cetatea Rupea | Biertan and its church |
| Făgăraș and its parts | Cetatea Rupea | Saschiz or Piatra Craiului |
| Miercurea Ciuc | Cetatea Rupea | Saschiz |

- `atlas-icons.html` could not read a packed scan. It now reads meshopt, keeps the photo texture and draws no edge lines on a scan in colour.
- The clay cards of the scans are grainy (edge lines on dense triangles), as the card of "Scanări foto" is. Rupea is the hardest to read.

## Checks

| Check | Result |
|---|---|
| `tsc` | passes |
| Vitest | 291 of 291 |
| `pnpm build` | passes |
| e2e `fixture` | all passed |
| e2e `prejmer` | all passed (5 parts skip for this town) |
| `experiments/scene/check.mjs` | 459 of 459, no console error |
| Two builds of `scan.glb` | same bytes |

- For `check.mjs`, the built files of the other monuments are not in this worktree. I linked them for the run from the main checkout and the worktrees of briefs 144 and 130, then removed the links. The check therefore used those files, not necessarily the live ones.
- pytest was not run: no file of the pipeline changed.
- Not checked: a real phone, the frame rate, the live host.

## Upload (for the overseer)

Pages: `scene`, `castelul-cantacuzino`, `cetatea-rupea`, `biserica-prejmer`, and the viewer. Each new folder has `.htaccess` and `scan.glb`, and no `index.html`.

## Pictures (`/Volumes/geana/NAS-devbox/3d-cities/work/brief-157/pics/`)

`scan-<name>.jpg` (source from four sides and above), `presets-<name>.jpg`, `pages-390.jpg`, `start-cards.jpg`, `rows-390.jpg`, `rows-desktop.jpg`.

## Licences and requests

Three scans, CC BY 4.0, credit with link and "modified" on each page. OpenStreetMap, ODbL. Copernicus GLO-30 (level of Rupea), credit on that page. Network requests: none.

## Times (2026-12-27, approximate)

Look and fit 02:22 to 02:31; pages 02:31 to 02:36; viewer 02:36 to 02:42; checks and report 02:42 to 02:57.
