# Report 114, group A: Sibiu, Târgu Mureș, Sfântu Gheorghe

Brief: `docs/briefs/114-ten-places-build.md`. Date: 2026-12-23. Branch `brief-114-a`. **Measured** means that a command gave the number. **Assumed** means that it is my judgement.

Releases, pictures and logs: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-114/<id>/` (`release/`, `pics/`, `build.log`, `e2e.log`). Picture and number scripts: `.../brief-114/tools/`.

## 1. Numbers (measured)

All windows are 1500 m with 3 x 3 tiles. The centres are the centres of the brief. No centre moved.

| | sibiu | targu-mures | sfantu-gheorghe |
|---|---:|---:|---:|
| Buildings | 2923 | 4250 | 2429 |
| Fill buildings | 296 (10.1 %) | 521 (12.3 %) | 482 (19.8 %) |
| osm_height / osm_levels | 287 / 565 | 525 / 1161 | 0 / 168 |
| eubucco_estimate / eubucco_area | 1981 / 0 | 2533 / 0 | 1245 / 935 |
| Default heights | 90 (3.1 %) | 31 (0.7 %) | 81 (3.3 %) |
| Roofs flat / pitched | 394 / 2529 | 676 / 3574 | 520 / 1909 |
| Solver calls / errors (all with fallback 1) | 2173 / 6 | 3354 / 5 | 1906 / 0 |
| Roof colour: photo / neighbour / palette | 2046 / 437 / 440 | 769 / 1207 / 2274 | 1608 / 452 / 369 |
| Aerial shift E, N (m); fit ratio | -0.5, -1.25; 1.032 | 1.0, -1.0; 1.054 | 2.0, 2.5; 1.08 |
| Aerial trees kept; yard green (m²) | 3696; 320,027 | 4596; 650,700 | 4957; 683,969 |
| T1 GEDTM30 - GLO-30 median | -0.9 m | -0.8 m | -1.7 m |
| Town walls drawn | 19 lines, 1459 m | 11 lines, 702 m | 2 lines, 123 m |
| First view (limit 3 MB) | 2.54 MB | 2.37 MB | 2.90 MB |
| Whole scene, gzip (limit 12 MB) | 4.93 MB | 6.31 MB | 3.49 MB |
| Release on disk | 17 MB | 22 MB | 12 MB |

## 2. Sources and layers (measured)

| Place | Orthophoto | Terrain window | Requests |
|---|---:|---:|---:|
| sibiu (new pin `sibiu-1500`, the old pin stays) | 18,566,682 B | 8,118 B (`gedtm30_sibiu_window_7f2c73bd.tif`) | 2 |
| targu-mures | 19,214,803 B | 8,830 B | 2 |
| sfantu-gheorghe | 17,567,863 B | 9,113 B | 2 |

The GLO-30 tiles were pinned before. `layers-pin` copies local GISint files.

- `overture-places`: GISint has no file for Târgu Mureș or Sfântu Gheorghe. The layer is not in their lists.
- `overture-places`, Sibiu: the only file is for the old 500 m window. It covers 28 % of the new square. **A new GISint file is necessary.**

## 3. Choices that the brief did not give

1. **Terraces and tents.** The fill put 39 small blocks on Piața Mare in Sibiu. The orthophoto shows an empty square with covers at its edge. `eubucco_fill_skip.ids` now drops 47 footprints in Sibiu and 3 in Sfântu Gheorghe. I looked at the positions on the orthophoto. I assumed that the 39 on Piața Mare are one group (I looked at the square as one picture, not at each footprint).
2. **Walls.** The key `walls` was not in the brief. Without it the scene has no town wall. Height and thickness are assumed: 7.0 x 2.0 m (Sibiu, Târgu Mureș, as in Sighișoara) and 5.0 x 1.5 m (the church ring in Sfântu Gheorghe).
3. `forest` stays off: no closed OSM way with `natural=wood` or `landuse=forest` lies in the three squares. I did not count relations.
4. Sibiu keeps `old_core_radius_m: 300`. The large flat grey blocks of the lower town are also flat on the orthophoto (one block checked).

## 4. Verdicts (assumed, from the pictures)

### Sibiu: good. The best of the three.
The two squares, the narrow plots, the long courtyards, the red roofs, the Cibin and the walls read well.
Faults, ranked: (1) the Evangelical cathedral and Turnul Sfatului are plain prisms, without the glazed tile roof; (2) Bastionul Haller reads as a ring of houses with windows; (3) the Orthodox cathedral has no arches and its apses have flat grey caps; (4) 394 flat roofs, some are fill sheds; (5) Overture places cover only the old centre.

### Târgu Mureș: good form, weak roof colour.
The central avenue with its gardens, the two cathedrals, the citadel with its walls, the canal and 19 bridge decks read well.
Faults, ranked: (1) only 18 % of the roofs take their colour from the photo (Sibiu 70 %); the orthophoto crop is dark with a yellow-green cast (the cause is assumed); a test of `aerial.grade` is a possible next step; (2) the Culture Palace has no coloured tile roof and is difficult to recognise; (3) the citadel church and the walls are plain, and two wall towers look like houses with windows; (4) crowns are large and hide parts of the small buildings.

### Sfântu Gheorghe: fair to good.
The square, the park with its paths and pond, the Debren stream, the houses with gardens and the church ring wall read well.
Faults, ranked: (1) no landmark reads: the churches have no tower and the Orthodox cathedral has no dome, because one EUBUCCO height covers each outline; (2) the castle church has no white bell tower, which the orthophoto shows; (3) 935 heights come from the area transfer and 1245 from the match, so the heights are estimates; no floor or height tag is mapped on the named buildings; (4) small fill blocks stand on the squares and in yards (3 removed, more can exist); (5) the first view has 0.1 MB left of its budget.

## 5. Missed landmarks, input for later models

| Place | Five, most missed first |
|---|---|
| Sibiu | `way/585720583` Catedrala Evanghelică; `way/40253784` Turnul Sfatului; `relation/6565010` Palatul Brukenthal; `way/40251919` Catedrala Ortodoxă; `way/442093480` Bastionul Haller |
| Târgu Mureș | `relation/5437041` Palatul Culturii; `way/31530870` Catedrala Înălțarea Domnului; `way/31530825` Primăria; `way/87791960` Biserica din cetate; `way/31530630` Sinagoga Mare |
| Sfântu Gheorghe | `way/143059483` Vártemplom; `way/143232918` Muzeul Național Secuiesc; `way/142893878` Teatrul Tamási Áron; `way/142898169` Catedrala Ortodoxă; `way/34698839` Biserica Sfântul Iosif |

## 6. Pictures (I read each one)

In `<id>/pics/`: `home.png`, `far.png`, `top.png`, `landmark1.png`, `landmark2.png`, `street.png`, `overlay.png` (height source), `crop.png` with `ortho-crop.png`. Also `landmark3.png` (Târgu Mureș, Sfântu Gheorghe), `church2.png` (Sfântu Gheorghe, Orthodox cathedral), `river.png` (Târgu Mureș), `lower.png` (Sibiu), `walls.png` (Sibiu, Târgu Mureș), `walls2.png` (Sibiu), `ortho-squares.png` (the skipped footprints). `ortho-crop.png` is a general orthophoto crop, not always the same frame as `crop.png`. I did not look at the roof outlines on the photo (no overlay). The thumbnail is `release/thumb.webp`.

## 7. Checks (measured)

- Two builds identical (only the `built` line of `manifest.json` differs): Sfântu Gheorghe and Sibiu (Sibiu before the wall and camera keys). Târgu Mureș: identical without `built` and `thumb_camera`.
- `TOWN=<id> pnpm e2e` (port 5187): ALL PASSED for the three places. The landing test needs a Brașov release; a link to the main checkout gives it.
- `pnpm test`: 201 passed.
- `pytest tests/test_links_credits.py` (the only test file that names Sibiu): 6 passed. It reads the Sibiu release of the main checkout, not the new one.
- Full `pytest`: not run (brief).

## 8. Proposed backlog lines

- [ ] GISint: `overture-places` for the 1.5 km Sibiu square, and for Târgu Mureș and Sfântu Gheorghe.
- [ ] Târgu Mureș roof colour: 54 % palette. Test `aerial.grade` on the pinned photo.
- [ ] EUBUCCO fill puts terraces and tents on squares. Add a rule (drop fill outlines inside `place=square` or pedestrian areas) instead of id lists; check groups B and C.
- [ ] Models: the landmarks of report 114 A, section 5.
- [ ] Waits for owner: confirm the assumed wall heights (Sibiu, Târgu Mureș, Sfântu Gheorghe) or give a source.
