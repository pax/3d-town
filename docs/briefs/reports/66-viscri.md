# Report 66 — Viscri, the first Saxon village (bare scene)

Brief: `docs/briefs/66-viscri.md`. Date: 18 December 2026. One reader (the agent). No pipeline, spec, backlog or log file was changed. Scratch, logs, pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/viscri-66/` (`pics/`, `build.log`, `e2e.log`, `pytest.log`, `gaps.py`, `church.py`, `count5a.py`).

Labels: **measured** = a command of this session gave it; **assumed** = my judgement; **not checked** = see section 9.

## 1. Window and switches

- `towns/viscri/town.yaml`: centre lon 25.0940, lat 46.0554. This is 420 m east and 60 m north of the fortified church (OSM n441159206, 25.088581 46.054861). Reason (measured): the mean of the 473 OSM building centroids in the 5 km crop is +415 m east and +58 m north of the church. The church lies 420 m west of the centre, inside the 1500 m square. The village runs north-east, so the square holds the whole street.
- Cut (measured): the 95th percentile of the building centroids is +964 m east and +495 m north of the church. About 5 % of the buildings lie east of the square or beyond its north-south span. They are cut. I did not count the exact number.
- 1500 m, 500 m tiles, 3 x 3. `forest: true` (a wood lies in the south and the south-west; 176,000 m² in the 1 km window, report 65).
- EUBUCCO switches by the rule of brief 23 (measure with a copy of `measure.py`, 1.5 km square): 449 outlines, 448 matched one to one (99.8 %); untagged 387 of 388 matched (99.7 %). `eubucco_transfer` off. EUBUCCO-only area is 2.4 % of the EUBUCCO area, which is under the 10 % limit, so `eubucco_fill` is off.
- Fill compared, both ways (build into `work/viscri-66/fillrel`, pictures `pics/fillhome.png`, `pics/fillstreet.png`): fill adds 47 footprints, all with **flat** roofs (`flat: 47` in the stats). In the home view they are small grey flat slabs, behind and between the houses (barns and sheds). The village looks no more complete, and the slabs are wrong against the pitched roofs around them. Choice: **fill off**. The cost: the barns that OSM does not map stay missing (2.4 % of the area).

## 2. Sources and bytes

| Item | Bytes | Pinned |
|---|---:|---|
| MApN orthophoto window (`aerial-fetch`, one 3200 x 3200 px piece, one request, client `town-pipeline/1.0`) | 12,910,526 | `sources/mapn-rgbs42s70/viscri/p0_0.png`, `sources.lock.json` |
| GEDTM30 window | 9,933 | `sources/gedtm30_viscri_window.tif`, `sources.lock.json` |
| Copernicus GLO-30 tile N46 E025 (the build uses it for the terrain check T1; the build downloaded and pinned it; report 65 had fetched it to `work/feas-65/`, not to `sources/`) | 42,014,596 | `sources.lock.json` |

Total downloaded and pinned: 54,935,055 bytes (about 55 MB). EUBUCCO RO12 and the OSM PBF were already pinned. The orthophoto service states no licence of its own (known caveat of brief 36).

## 3. Numbers (build 41.6 s, measured)

| | Viscri |
|---|---:|
| Buildings | 449 |
| Height method | eubucco_estimate 387 (86.2 %), osm_levels 61 (13.6 %), default 1 (0.2 %), osm_height 0 |
| Roofs | skeleton 381, skeleton_cut 52, half-hipped 14, gabled 2, flat 0 |
| Deep-plot step (brief 61, `deep_plot_edges`) | 433 calls, **0 outlines changed** (a counting wrapper in `count5a.py`, no pipeline edit) |
| Solver calls / errors / timeouts / crashes | 447 / 0 / 0 / 0; fallbacks 0/0/0; degenerate 4 |
| T7 burial over 3 m / max | 0 / 2.24 m |
| Plinth over 1 m / over 3 m / max | 55 / 0 / 2.00 m |
| T1 terrain GEDTM30 vs GLO-30 median | 540.8 m vs 542.1 m (-1.3 m) |
| Photo fit | shift east -0.25 m, north +1.50 m; gradient ratio 1.059 (accepted, trusted); field range dx about -2.25 to +2.0, dy 0.0 to +4.0 m |
| Roof colour | trusted 193 (43 %), neighbour 86, palette 170; trusted families: brown 149, red 39, grey 4, light 1 |
| Trees | 2077 found; 1199 candidates in tiles; 702 kept (+ forest layer 1013 trees) |
| Yard green | 234,513 m² kept in tiles (1,196,297 m² before the tile cut) |
| Overview raw / gzip | 639,000 / 218,374 bytes |
| Tiles raw / gzip | 3,210,864 / 1,319,195 bytes |
| buildings.json raw | 201,197 bytes |
| First view, e2e (limit 3 MB) | **1.81 MB** |
| Thumbnail | 19,468 bytes (limit 40 KB) |

Note on the fit: a re-run of the fit in `overlay.py` on a random subsample gave shift (-1.25, +3.0), gain 1.192, sharpness 1.278 (limit 1.08, null maximum 1.033). The build value (ratio 1.059) comes from the full point set. Both say the same: a real fit, not on the border of the search.

## 4. Photo fit (rules of brief 50)

I read `pics/viscri-overlay-centre.png` (300 m crop around the centre, outlines at the stored shift, magenta). The outlines meet the roof edges along the main street and in the plots to the north and south. Gaps (by eye): some rear barns and sheds have **no outline** (for example the dark long roofs behind the plots on the south-east side and a white shed at the top), and a few outlines are off by 2 to 4 m at the north end. I did not read the other four crops (`-nw`, `-ne`, `-sw`, `-se`).

## 5. Pictures (read by me)

Folder `/Volumes/geana/NAS-devbox/3d-cities/work/viscri-66/pics/`: `home.png`, `far.png`, `church.png`, `church2.png`, `streetA.png`, `streetB.png`, `street.png` and `street2.png` (near top-down), `overlay.png` (height-source overlay, not read), `viscri-overlay-centre.png`, `fillhome.png`, `fillstreet.png` (the fill build, `fillstreet` not read).

What I see, plainly:

- **Home view.** It reads as a Saxon street village: one long street, narrow plots at right angles to it, red and brown roofs, orchards and a wooded slope, the church ring at the lower left. The street, the plots and the colours are right. The terrain at 30 m shows the valley but not the small rises.
- **Church (`church.png`, `church2.png`).** Wrong in two ways. (a) The ring wall is drawn as a **brown roofed building** ring: OSM way 342740062 "Zid fortificat" is tagged `building=yes` + `historic=castle`, so the pipeline gives it a roof and eaves of 4.4 m (median EUBUCCO value 8.8 m ridge). It looks like a ring of barracks, not a wall with a wall walk. (b) The church (way 342740064, 257 m²) is a **plain grey block with a long gabled roof**. It has no west tower and no apse. The church stands on a mound; the mound is not drawn (30 m grid, assumed). The red-roofed blocks at the ring are the gatehouse buildings.
- **Street (`streetA.png`, `streetB.png`).** Good at street level: long houses side by side, windows on the long walls, plaster eaves. What is wrong: nearly all roofs are **hipped** (see gap 1), and long outbuildings in the back rows have rows of windows.

## 6. Rule gaps of report 65, counted for Viscri (measured with `gaps.py`; thresholds are my own)

| Gap | Buildings affected | Evidence |
|---|---:|---|
| **1. Hip where a gable belongs.** 433 of 449 outlines (96 %) get a skeleton (hipped) roof; only 14 have a `half-hipped` tag and 2 `gabled`. Candidates for a gable: skeleton roof, 30 to 400 m², rectangle fill at least 0.8, elongation at least 1.2, no `roof:shape` tag: **300**. Of these, **165** have the long axis at 60 degrees or more to a street within 40 m (gable to the street, the Saxon type). | 165 sure, up to 300 | `streetA.png`, `streetB.png`, `street.png` |
| **2. Windows on barns.** Untyped (`building=yes`) buildings of at least 60 m², more than 35 m from any street and 3.5 m eave or more get a window pattern: **66**. The count includes the church block itself (way 342740064: `building=yes`, wikidata, 56 m from the street). The tags `barn` (1) and `shed` (2) are handled. | 66 | `streetA.png` (rear rows) |
| **3. Ring wall ignored.** The ring wall is a **roofed building** (way 342740062, 779 m², 302 m round). The `barrier=wall` lines near the church (ways 973245408 422 m, 399416147 47 m, 973245409 12 m, 973245407 5 m, 973245406 3 m) are ignored by `walls.py`. In the whole window 100 `barrier=wall` ways (1501 m) are ignored; most are garden walls (assumed). | 1 building (wrong) + 5 lines | `church.png`, `church2.png` |
| **4. Flat fill roofs.** With `eubucco_fill` the build adds 47 flat footprints. Not used. | 0 in this build, 47 if the switch were on | `fillhome.png` |

Not in report 65, seen here: **missing barns** (OSM does not map the rear buildings of many plots; EUBUCCO area gap 2.4 %, 20 Microsoft-geometry rows of 300 in the 1 km window) and **no mound under the church**.

## 7. Verdict

Viscri builds with no code change, builds twice to identical bytes, and the home view reads as a Saxon village. **Good enough to show as a village; the church is the weak point.** The street, the plots and the orchards carry the picture. The fortified church, which is the reason for the place, shows as a ring of roofed buildings around a grey box. A visitor who knows the church sees that it is wrong.

Rule gaps, ranked by how much each would improve the picture (assumed from the pictures and counts):

1. **The church model** (church, tower, ring wall as a wall): fixes the one landmark; 1 outlines, but the whole picture hangs on it. Needs the wall rule (gap 3) as part of it.
2. **Gable to the street for free houses** (gap 1): changes the look of 165 to 300 houses, about a third to two thirds of the village. Biggest change of the street view. Small code: the street-edge test exists.
3. **Ring wall from `barrier=wall` near a landmark** (gap 3): needed for the church; small code (`town.yaml` key).
4. **No windows on far back buildings** (gap 2): 66 buildings; visible only at street level. Small code.
5. **Fill roofs** (gap 4): no effect here with fill off; keep fill off for villages until fill can give pitched roofs.

## 8. What a fortified-church model needs (OSM ids, measured from the crop)

- Church node: n441159206. Church block: way 342740064 (257 m², `building=yes`, wikidata Q16749640). Second part: way 342740069 (86 m², same wikidata; probably the tower or the sacristy: not checked which).
- Ring wall: way 342740062 "Zid fortificat" (`building=yes`, `historic=castle`, 779 m², 302 m round). It must stop being a building (override) and become a wall line.
- Wall lines (`barrier=wall`): 973245408 (422 m, probably the outer ring: not checked), 399416147, 973245409, 973245407, 973245406.
- Towers: no `man_made=tower` or `tower:type=defensive` object within 130 m of the church (measured). Report 65 listed the plan `File:Grundriss der Kirchenburg.jpg` on Wikimedia Commons (licence not checked) and LMI code BV-II-a-A-11843. Heights come from published measures or photos (assumed).
- Graveyard: way 342739978 (1679 m², `amenity=grave_yard`), 35 m from the church.

## 9. Checks

- **Two builds identical:** the second build (`work/viscri-66/rebuild`) matches the first in every file; only the `built` line of `manifest.json` differs (`diff -rq`, `diff`).
- **`TOWN=viscri pnpm e2e`:** ALL PASSED; first view 1.81 MB. The landing test needs a Brașov release: I linked `viewer/public/towns/brasov` to the main checkout (git ignores it).
- **`pnpm test`:** 56 passed.
- **Full `uv run pytest -q`:** 545 passed, 30 skipped in 1192 s, run alone after the last change (`work/viscri-66/pytest.log`).

## 10. Not checked

- No second reader; no ground truth; no roof-colour audit against the photo (no 40-roof sample).
- I read only the centre photo-fit crop, not the four corner crops, nor `overlay.png`, `fillstreet.png`.
- The gap counts use my thresholds (fill 0.8, elongation 1.2, 40 m to a street, 35 m for barns, 60 m²). They are estimates, not a classification, and road direction comes from highway lines within 15 m. I did not verify them one by one against the photo.
- "Deep-plot step 5a": I read it as `deep_plot_edges` (brief 61). It changed 0 outlines.
- I did not identify way 342740069, nor the 422 m wall line.
- The cut at the east edge: I did not count the buildings lost.
- I did not test a rectangular window or a 2500 m window.

## 11. Backlog and log lines (for the owner to add; I did not edit those files)

- Backlog: `[x]` Viscri bare scene (brief 66). New: `[ ]` roof rule: gable to the street for free houses (165 to 300 in Viscri); `[ ]` `town.yaml` key to read `barrier=wall` near a landmark; `[ ]` override: way 342740062 is a wall, not a building; `[ ]` no window pattern on untyped back buildings; `[ ]` fortified-church model family (spec first), Viscri as the first.
- Verified limit: `eubucco_fill` gives flat roofs; do not use it in villages (47 flat slabs in Viscri, 2.4 % gap).
- Log: Viscri built, 449 buildings, first view 1.81 MB, fit ratio 1.059, 0 solver errors, 55 MB pinned; church shows as a ring of roofed buildings around a grey block.
