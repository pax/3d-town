# Report 98 — Mândra, Calbor, Șona (bare scenes)

Brief: `docs/briefs/98-fagaras-villages.md`. Date: 22 December 2026. Branch `brief-98-villages`. Scratch and pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-98/` (`pics/<id>/`, `build-<id>.log`, `rebuild-<id>.log`, `e2e-<id>.log`). Labels: **measured** = a command gave it; **assumed** = my judgement.

## 1. Windows (all 1500 m, 500 m tiles, 3 x 3)

| | Mândra | Calbor | Șona |
|---|---|---|---|
| Centre lon, lat | 25.0449, 45.8180 | 24.9007, 45.8684 | 25.0416, 45.8478 |
| How chosen | grid search of the 1500 m square with most OSM buildings | same | mean shift of EUBUCCO centroids (OSM has too few) |
| Cut (measured) | 826 of about 894 buildings within 1800 m: about 8 % | 0 (423 of 423) | none seen; 365 EUBUCCO rows in the square, village ends in it |
| Church | way 1233072495, 320 m E, 20 m N of centre (cemetery church at the east edge of the village) | way 123456645 "Sf. Nicolae", 40 m E, 45 m N | way 1165058199, 100 m E, 20 m N |

No window needed more than 1500 m. Șona: the village runs south-west to north-east, which wastes the corners of the square (assumed fine).

## 2. Sources (measured)

One `aerial-fetch` request each (one 3200 x 3200 px piece): Mândra 13,163,570 bytes, Calbor 12,243,162, Șona 13,129,393. GEDTM30 windows: 7,987 / 10,505 / 9,236 bytes (one request each). Copernicus tile N45 E025 was already pinned. Total 6 requests, about 38.6 MB, far under 60 requests and 1.5 GB. Pinned in `pipeline/sources.lock.json`.

## 3. EUBUCCO switches (rule of brief 23, `measure.py` copy, 1.5 km square)

| | Mândra | Calbor | Șona |
|---|---|---|---|
| OSM outlines | 826 | 423 | **22** |
| One-to-one match of untagged | 99.9 % | 100 % | 9.1 % |
| EUBUCCO-only area share | 7.9 % | 7.9 % | **92.4 %** |
| `eubucco_transfer` | off | off | on |
| `eubucco_fill` | off | off | **on** |

Șona decision: OSM maps 22 buildings, EUBUCCO has 365 rows. Without fill the village is empty, so fill is on. Cost: fill gives flat roofs (known limit, report 66).

## 4. Numbers

| | Mândra | Calbor | Șona |
|---|---:|---:|---:|
| Buildings | 826 | 423 | 336 |
| eubucco_estimate | 824 (99.8 %) | 423 (100 %) | 316 (94.0 %) |
| osm_levels / default / eubucco_area | 1 / 1 / 0 | 0 / 0 / 0 | 0 / 12 / 8 |
| Roofs | skeleton 708, skeleton_cut 116, flat 2 | skeleton 390, skeleton_cut 33 | **flat 314**, skeleton 22 |
| Solver calls / errors / timeouts / crashes | 824 / 0 / 0 / 0 | 423 / 0 / 0 / 0 (1 restart) | 22 / 0 / 0 / 0 |
| T7 over 3 m / max burial | 0 / 2.14 m | 0 / 2.16 m | 0 / 3.00 m |
| Plinth over 1 m / over 3 m / max | 17 / 0 / 1.89 | 32 / 0 / 1.73 | 65 / 2 / 3.66 |
| T1 GEDTM30 vs GLO-30 median | -1.4 m | -0.7 m | -3.0 m |
| Photo fit shift E, N; ratio | +1.25, -0.25; 1.155 | -2.50, +1.00; 1.140 | -3.00, +1.50; 1.245 |
| Roof colour trusted / neighbour / palette | 618 / 144 / 64 | 154 / 103 / 166 | 63 / 30 / 243 |
| Trees found / kept in tiles (+ forest layer) | 3077 / 1156 | 1815 / 654 (+2354) | 1742 / 703 |
| Yard green kept, m² | 355,367 | 282,171 | 209,739 |
| Overview gzip | 251,667 | 261,605 | 184,978 |
| Tiles gzip (sum) | 1,451,208 | 1,290,259 | 1,228,803 |
| buildings.json | 406,508 | 188,612 | 156,971 |
| Release on disk | 4.9 MB | 4.0 MB | 3.8 MB |
| First view (e2e, limit 3 MB) | **2.01 MB** | **1.82 MB** | **1.67 MB** |
| Build time | 57.0 s | 72.2 s | 72.0 s |
| Thumbnail | 16,780 B | 16,824 B | 14,400 B |

Șona fit has low trust in its colour: only 63 of 336 roofs are trusted, because the fill buildings are flat (assumed cause).

## 5. Pictures (read by me), `pics/<id>/`

`home.png`, `far.png`, `church.png`, `church2.png`, `street.png`, `overlay.png` (height source), `<id>-overlay-{centre,nw,ne,sw,se}.png` (outlines on the orthophoto; I read `centre` for Mândra and Calbor only), `ortho-church.png` (orthophoto crop at the church; read for Mândra and Șona, not Calbor), `thumb.webp`, `pics/thumbs.png` (the three thumbnails). `street.png` is near top-down (the viewer limits the tilt); I read all three.

**Mândra: good.** One long street along a stream, narrow plots, red and brown roofs, orchards. Outlines meet the roof edges in the photo-fit crop (no gap over 2 m seen). The big green area is the yard-green layer on meadows; the shape is blocky. Church: a red gabled roof with a rounded apse, in the cemetery at the east edge. The roof colour and position match the photo. The cemetery (many small graves) is not drawn. Roofs are hipped almost everywhere, as in Viscri (gap 1 of report 66). Rear barns are missing (EUBUCCO-only area 7.9 %, fill off).

**Calbor: good.** A scattered village with two crossing roads, houses with mixed roof colours, a dense wood to the south (forest layer, 2354 trees). Fit good in the centre crop. Some outbuildings have no outline (for example a grey-roofed hall at the centre-left of the crop). The church is a long brown gabled roof with a small apse: plausible. 166 of 423 roofs have a palette colour only.

**Șona: weak.** The layout is right (the long street, the church, the river on the east). The roofs are wrong. The orthophoto shows pitched red and brown roofs, the model shows **flat grey slabs** with window rows, which read as blocks of flats. The church is the one pitched orange roof (OSM outline). Some fill outlines are merged into large L-shapes and bands that join several houses (visible in `street.png`). Colour is wrong for the same reason. This is the known limit of `eubucco_fill` (flat roofs). The thumbnail centre is the dense village, not the church (the church lies 100 m east of the image centre).

## 6. The mounds ("Movilele de la Șona", Guruieți)

- In OSM: yes. Node 980218389 "Movilele de la Șona" (`tourism=attraction`) and 12 `natural=peak` nodes with `ele` 496 to 502 m (not named), at about 45.8553, 25.0660. Viewpoints at 980243258, 980243259, 980243260, 9732817407 lie next to them.
- Position (measured): **north-east** of the village, not south as the brief says: about 1.9 km east and 0.83 km north of the Șona centre.
- In the window: **no.** The square ends at 750 m. A window that holds both the village and the mounds needs at least 4 km.
- Terrain: the pinned GEDTM30 window does not reach them. I read the pinned Copernicus GLO-30 tile at the place: the mounds are on a slope of 430 to 540 m, and the 30 m grid shows no separate bumps (inconclusive: a DSM with trees, and the mounds are small, assumed). Not measured with GEDTM30.

## 7. Checks

- Two builds of each village: all files identical; only the `built` line of `manifest.json` differs (`diff -rq`, then `diff` without that line).
- `TOWN=<id> pnpm e2e` (port 5185): ALL PASSED for all three. The landing test needs a Brașov release: I linked `viewer/public/towns/brasov` to the main checkout (git ignores it).
- `pnpm test`: 182 passed.
- No full `pytest` (no pipeline change; per brief).

## 8. Rule gaps, ranked (assumed from the pictures)

1. **Fill roofs are flat** (Șona: 314 of 336). Pitched fill roofs, or a hip from the footprint, would make Șona read as a village. Also fill merges adjacent footprints into bands. Biggest gap of this brief.
2. **Gable to the street / hip where a gable belongs** (Mândra 708, Calbor 390 skeleton roofs). Same as gap 1 of report 66.
3. **Fill off leaves barns missing** (7.9 % of the EUBUCCO area in Mândra and Calbor). A pitched fill (gap 1) would make fill usable in villages.
4. **No cemetery ground, no mound under the church** (Mândra, Șona).
5. **Window patterns on flat fill blocks** look like flats.

## 9. What I assumed or did not do

- Assumed: place nodes and churches from the pinned OSM are right; `forest: true` for all three (a wood only shows in Calbor; Mândra and Șona have 0 forest trees, no harm).
- Assumed: in the thumbnails, `cz` equals minus the northing (as `c=x,z` in the viewer). It works for Mândra and Calbor. For Șona the picture centre is the village, not the church.
- The overlay script re-fits on a subsample; its shift differs from the stored one for Calbor (+0.5, +0.25 vs -2.5, +1.0) and Șona. I drew the outlines at the stored shift; they fit by eye in Calbor.
- Not done: the corner overlay crops (nw, ne, sw, se) not read; no roof-colour audit; no landmark models; no mound model; no test of a larger window for Mândra (cut 8 %, under the 15 % limit); Șona OSM mapping is thin (22 buildings): an OSM import is outside this brief.

## 10. Proposed lines (author adds them)

- Backlog: `[x]` Mândra, Calbor, Șona bare scenes (brief 98). `[ ]` `eubucco_fill` with pitched roofs (Șona is flat: 314 of 336). `[ ]` Șona: OSM building mapping (22 of about 365). `[ ]` "Movilele de la Șona": area scene or a larger window (mounds are 1.9 km E, 0.83 km N of the village).
- Verified limit: `eubucco_fill` villages look like blocks of flats (Șona).
- Log: three villages built; 826 / 423 / 336 buildings; first view 2.01 / 1.82 / 1.67 MB; 0 solver errors; 38.6 MB pinned; the mounds of Șona lie outside a 1.5 km window.
