# Report 64 — Four new towns: Râșnov, Făgăraș, Alba Iulia, Hunedoara

Branch `worktree-agent-a8a7b50f0e6c128ff`. Not pushed. Scratch, logs, pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/towns-64/` (`pics/`, `tools/`, `build-<id>.log`, `e2e-<id>.log`, `pytest.log`). One reader (the agent). No pipeline, spec, backlog or log file was changed.

All four towns build as tiled schema-2 releases (3 x 3 tiles of 500 m, 1500 m square, aerial stage on). Order of work: Râșnov, Făgăraș, Alba Iulia, Hunedoara.

## 1. Centres and switches

| Town | Centre (lon, lat) and source | What the window holds | Region | `eubucco_transfer` | `eubucco_fill` | `forest` |
|---|---|---|---|---|---|---|
| Râșnov | 25.4661, 45.5903: OSM node Piața Unirii (n4387020142) | The old centre, the church Sf. Nicolae vechi (about 500 m south) and **the citadel** (about 125 m east, on its hill; 1500 m holds it with margin) | RO12 | off (untagged match 96.9 %) | off (fill 8.2 %) | **on** (the slope east of the street is wooded) |
| Făgăraș | 24.9709, 45.8450: midpoint of Cetatea Făgărașului (a148603752) and Piața Republicii (a2256540464), 150 m apart | Both, with the moat | RO12 | **on** (75.5 %) | **on** (11.9 %) | off |
| Alba Iulia | 23.5699, 46.0667: centre of the Alba Carolina citadel (OSM a483835060, Apulum / Palatul Princiar) | The whole citadel and the lower town to its edge | RO12 | off (93.3 %) | **on** (15.9 %) | off |
| Hunedoara | 22.8960, 45.7517: midpoint of Castelul Corvinilor (w1327914056) and Piața Regele Ferdinand (a1380450614), 1.2 km apart | Both. The castle lies 606 m west and 245 m south of the centre, the square 598 m east and 245 m north: both inside the 750 m half-side. The window is cut at about 750 m, so the castle has 140 m of ground on its west side | RO42 | off (99.5 %) | **on** (14.5 %) | off (see 5) |

Size is 1500 m for all four. Reason: each has 1400 to 2050 OSM outlines in the square (measured, rule of brief 23); the first view stays under 3 MB. I did not test 2500 m. Thresholds (transfer under 90 %, fill over 10 %) are the rule of brief 23; I measured with a copy of its `measure.py` (`tools/measure.py`).

Measured match rates (1.5 km square): Râșnov 1944 outlines, 1883 one-to-one (96.9 %); Făgăraș 2047 outlines, 1580 (77.2 %); Alba Iulia 1392 outlines (+113 parts), 1274 (91.5 %); Hunedoara 2055 outlines (+6 parts), 2029 (98.7 %). The readiness rows of `data-sources.md` fit: Hunedoara and Râșnov are "ready" (they are), Făgăraș "one step" (transfer on) and Alba Iulia "one step" (fill on).

## 2. Sources and bytes

| Item | Bytes | Pinned |
|---|---:|---|
| EUBUCCO RO12, RO42 | 0 new (both already on disk and pinned: RO42 136,567,845 bytes from brief 23) | `pipeline/sources.lock.json` |
| GEDTM30 window, Râșnov / Făgăraș / Alba Iulia / Hunedoara | 10,260 / 7,176 / 8,523 / 9,409 | `sources/gedtm30_<id>_window.tif`, in `sources.lock.json` |
| MApN orthophoto window (`aerial-fetch`, one 3200 x 3200 px piece each, one request at a time, client `town-pipeline/1.0`) | 14,416,516 / 15,715,433 / 17,334,119 / 16,962,069 | `sources/mapn-rgbs42s70/<id>/p0_0.png`, in `sources.lock.json` and `SOURCES.json` |

Total downloaded: about 64.4 MB (orthophoto) plus 35 KB (terrain). The OSM PBF was not fetched again. The orthophoto service states no licence of its own (known caveat of brief 36).

## 3. Numbers

| | Râșnov | Făgăraș | Alba Iulia | Hunedoara |
|---|---:|---:|---:|---:|
| Buildings | 1944 | 2464 | 1765 | 2389 |
| Height method: osm_height / osm_levels | 0 / 4 | 43 / 109 | 111 / 8 | 400 / 6 |
| eubucco_estimate / eubucco_area | 1879 / 0 | 1848 / 169 | 1535 / 0 | 1974 / 0 |
| default (share) | 61 (3.1 %) | 295 (12.0 %) | 111 (6.3 %) | 9 (0.4 %) |
| Roofs (skeleton / cut / flat / other) | 1666 / 246 / 15 / 17 | 1692 / 223 / 545 / 4 | 1305 / 95 / 305 / 60 | 1690 / 241 / 378 / 80 |
| Solver calls / errors / timeouts / crashes | 1921 / 1 / 0 / 0 | 1919 / 2 / 0 / 0 | 1436 / 2 / 0 / 0 | 1963 / 4 / 0 / 0 |
| Fallbacks 1/2/3, degenerate | 1/1/0, 20 | 2/0/0, 16 | 2/0/0, 24 | 4/0/0, 22 |
| T7 burial over 3 m / max | 8 / 12.5 m | 2 / 3.0 m | 1 / 3.0 m | 2 / 5.0 m |
| Plinth over 1 m / over 3 m / max | 169 / 21 / 5.0 m | 49 / 1 / 3.2 m | 92 / 1 / 3.1 m | 155 / 7 / 5.0 m |
| T1 terrain (GEDTM30 vs GLO-30) | 639.6 vs 640.5 | 426.9 vs 428.6 | 243.1 vs 244.0 | 239.5 vs 240.5 |
| Fit: shift east, north (m) | +1.00, -1.00 | +1.25, -0.75 | +1.50, -4.50 | +1.75, +0.25 |
| Fit: gain / sharpness (global fit) | 1.061 / 1.171 | 1.167 / 1.273 | 1.128 / 1.227 | 1.022 / 1.125 |
| Fit accepted by | gain | gain | gain | sharpness (gain under 1.05) |
| Shift field range, dx / dy (m) | -2.5..3.5 / -3.5..1.5 | -1.0..4.0 / -4.0..2.25 | -2.0..4.25 / -7.25..0.0 | -1.5..5.0 / -2.75..2.25 |
| Roof colour: trusted / neighbour / palette | 1175 / 405 / 364 | 1073 / 639 / 752 | 1012 / 369 / 384 | 992 / 563 / 834 |
| Trusted share of the sampled buildings | 60.4 % | 43.6 % | 57.3 % | 41.5 % |
| Crowns kept (candidates in tiles) | 3363 (+ forest layer 4600 trees) | 6071 | 4683 | 6348 |
| Yard green m² | 372,871 | 821,647 | 903,597 | 405,339 |
| Overview raw / gzip (bytes) | 1,828,788 / 521,398 | 1,443,260 / 469,301 | 1,092,456 / 365,010 | 1,304,532 / 428,218 |
| Tiles raw / gzip | 7,482,180 / 2,603,379 | 9,237,196 / 3,053,425 | 7,659,364 / 2,660,562 | 8,228,348 / 2,660,026 |
| buildings.json raw / gzip | 923,864 / 100,860 | 1,123,844 / 118,184 | 828,547 / 93,196 | 1,060,898 / 114,916 |
| First view, e2e (limit 3 MB) | 2.75 MB | 2.73 MB | 2.68 MB | 2.80 MB |
| Build time | 63 s | 68 s | 58 s | 90 s |

Notes. The "buildings" counts include the `eubucco_fill` footprints (Făgăraș 417, Alba Iulia 267, Hunedoara 329). The "first view" e2e number is the compressed first view of `e2e.mjs`; it is larger than the contract number of brief 23 (1 MB) because the aerial stage added trees. Gain and sharpness in the table come from a re-run of the fit in `tools/overlay.py` (same rings, same rule; a random subsample gives a gain a few hundredths different from the build, for Râșnov 1.049 against 1.061 and Hunedoara 1.062 against 1.022). The manifest holds the build numbers.

## 4. Photo fit (rules of brief 50)

All four fits are accepted and none lies on the border of the search. The sharpness is 1.13 to 1.27, above the 1.08 limit (null maximum 1.033, brief 50). I looked at five 300 m crops of each town with the outlines at the fitted shift (`pics/<id>-overlay-{centre,nw,ne,sw,se}.png`; I read the centre crop of every town, and no other crop in detail).

- Alba Iulia: the shift of 4.5 m north is real. The outlines meet the roof edges in the centre crop (citadel buildings). The field is wide (dy to -7.25 m): this is the drift that brief 56 handles, and the field is used. I did not check the 7 m corner.
- Hunedoara: the fit passes only by sharpness (gain 1.022). Outlines meet the roofs in the centre crop. The white domed building in the centre crop (a church in the photo, near the square) has **no outline**: it is missing in OSM or is not a building outline here. I did not check which.
- Râșnov: good in the centre; the east side of the street lies in shadow and the wooded slope has no roof pixels. Long narrow outlines in that shadow look like plots; I could not confirm them.
- Făgăraș: good; the old block around the market matches.
- Roof colour was not audited against the photo (no 40-roof sample). Palette share is high in Făgăraș (30.5 %) and Hunedoara (34.9 %): many small outbuildings under trees (assumed from brief 50, not measured here).

## 5. Pictures (read by me, one reader)

Folder `/Volumes/geana/NAS-devbox/3d-cities/work/towns-64/pics/`. Per town folder `<id>/`: `home.png`, `far.png`, `monument.png` (oblique), `street.png`, `overlay.png` (the height-source overlay of the viewer). Photo-fit overlays: `<id>-overlay-centre.png` (and nw, ne, sw, se).

Look at: `rasnov/home.png`, `rasnov/monument.png`, `fagaras/monument.png`, `alba-iulia/monument.png`, `alba-iulia/overlay.png`, `hunedoara/monument.png`, `hunedoara/street.png`, `hunedoara-overlay-centre.png`, `alba-iulia-overlay-centre.png`.

What I see, plainly:

- **Râșnov.** The best of the four. The citadel hill stands inside the window; the wall, the paths, the walls' interior buildings and the forest layer read well. The citadel buildings are grey blocks with plain roofs, the gate tower is a plain round shape. The street view `street.png` (c=0,0) stands at the edge of the wood and shows only a few houses: choose another spot for a street view. The overview file is the largest of the four (1.83 MB, 4600 forest trees).
- **Făgăraș.** Good enough to show. The fortress, its moat (blue, a real water polygon) and the bastions read as a fortress from the home view. The bastion walls are flat beige blocks; the corner towers are plain cylinders (grey) and have no roofs of their own. The moat is not grass: correct. 295 defaults (12 %) sit mostly in blocks near the edges; the old centre has estimated heights.
- **Alba Iulia.** The citadel is the weak point. The star-shaped Vauban bastions and curtain walls do not appear: only paths, lawn and the moat's shape remain. A viewer sees a big park with barracks, not a fortress. The inner buildings are right (surveyed heights in blue in the overlay: 111 buildings); the Orthodox cathedral tower shows as a tall stack with a striped body and no roof form. 111 defaults (red) are mostly small buildings in the citadel.
- **Hunedoara.** The castle stands as grey blocks of different heights with some cones; it reads as a castle only from close. The ground under it is flat grass: the castle rock is not drawn (GEDTM30 30 m grid, assumed). A very large flat grey slab stands next to the castle (south-west in `monument.png`): I did not identify it (a works hall?). About a third of the home view (the west) is empty meadow, because the window was set to hold both the castle and the square.

## 6. Landmark wish list (for a later brief)

| Town | Name | OSM id | Why |
|---|---|---|---|
| Hunedoara | Castelul Corvinilor | w1327914056 (and a2655828112) | The reason for the town. Today a set of grey blocks with no roofs, towers or bridge. |
| Hunedoara | Catedrala Sf. Împărați Constantin și Elena | w1324225406 (Q20430213) | The cathedral on the square: 13 m, ordinary roof. |
| Alba Iulia | Alba Carolina fortification (bastions, curtain walls, gates) | no building id; the OSM fortification lines of the citadel (not checked which keys) | The biggest gap: the shape of the citadel is missing. Needs the wall step (as for Brașov and Sighișoara) for a polygon. |
| Alba Iulia | Catedrala Reîntregirii Neamului | w24040912 (Q1257623) | Not found in `buildings.json` under its way id (I did not find why); the tower at its site has no roof form. |
| Alba Iulia | Catedrala Sfântul Mihail | w1450031018 (Q248589) | Same: not found in `buildings.json` under its id. |
| Alba Iulia | Sala Unirii | w24041250 (Q18547663) | 24.7 m, ordinary roof; the best-known hall. |
| Făgăraș | Cetatea Făgărașului | a148603752, w74301876 | Towers, roofs of the inner court, bridge. |
| Făgăraș | Catedrala Sf. Ioan Botezătorul | w403871217 | 14 m, no tower. |
| Râșnov | Cetatea Râșnov | a41319763 | Gate tower, chapel, the well house. |
| Râșnov | Biserica evanghelică Sf. Matias (fortified church) | w317261675 (Q18537955) | 13 m, no tower. |

## 7. Verdict per town

- **Râșnov: good enough to show.** Open points: no tower or roof detail in the citadel; choose a better street spot.
- **Făgăraș: good enough to show.** Open points: fortress towers have no roofs.
- **Alba Iulia: shows, but the citadel is not recognisable as a star fortress.** Needs the bastion wall step before it is a good showpiece. Defaults 6 %, fit good.
- **Hunedoara: shows as a town; the castle is weak.** Needs the castle landmark model; the west third of the window is meadow (window choice; a 1500 m window cannot hold both the castle and the east of the square with more margin, and I did not test a 2500 m window).

## 8. Checks

- **Two builds identical:** Făgăraș built twice (second into `towns-64/rebuild-fagaras`): every file identical (`diff -rq`); the manifest differs only in the `built` line.
- **Existing town unchanged:** Sibiu rebuilt into `towns-64/rebuild-sibiu` and compared with `/Users/pax/xdev/l/3d-town/viewer/public/towns/sibiu/`: every file identical; the manifest differs only in the `built` line (the main checkout also has a `thumb.webp` that the rebuild lacks, as expected).
- **`pnpm e2e`:** `ALL PASSED` for all four towns (logs in `towns-64/`); first view 2.68 to 2.80 MB. The landing test opens the first town of `index.json` (Brașov). My worktree had no release of it, so the first run of Râșnov timed out in that step; I linked `viewer/public/towns/brasov` to the main checkout (git ignores it) and ran it again: passed. The e2e `parts` check is skipped for Râșnov (no named group of three or more pieces), as designed.
- **`pnpm test`:** 56 passed.
- **Thumbnails:** `node scripts/thumbs.mjs` for the four towns: 32.6 to 39.0 KB each (limit 40 KB). Râșnov at 39,048 bytes is close to the limit.
- **Full `uv run pytest -q`:** see the final message (the run started after the last commit; the result is in `towns-64/pytest.log`).

## 9. Not checked

- No second reader; no ground truth; no audit of roof colours against the photo for these towns.
- I read only the centre crop of each photo-fit overlay in detail.
- I did not test a 2500 m window for Hunedoara or Alba Iulia.
- I did not identify the large grey slab in Hunedoara, the missing church outline in Hunedoara, or why two Alba Iulia cathedrals are not in `buildings.json` under their way ids.
- I did not check the OSM fortification keys for Alba Iulia.
- Roof-shape counts "other" are the sums of the remaining shapes in the build summaries; the Alba Iulia and Hunedoara OSM roof shapes (dome, pyramidal, hipped) were not looked at one by one.
- The Râșnov T7 burials (12.5 m at way/345890402 and 7 other buildings over 3 m, all on the hill) were not looked at.
- Tests on a phone size were not run. The e2e checks ran once for each town.

## 10. Proposed lines

Backlog:
- `[x]` Brief 64: Râșnov, Făgăraș, Alba Iulia, Hunedoara built with the aerial stage; four towns in the index.
- `[ ]` Alba Iulia: Alba Carolina bastions and curtain walls (wall step from OSM fortification lines).
- `[ ]` Hunedoara: Castelul Corvinilor landmark model; decide a 2500 m window or a shifted centre (the west of the window is meadow).
- `[ ]` Alba Iulia, Hunedoara: find why way/24040912, way/1450031018 (Alba Iulia) are missing in `buildings.json`; the white-domed building near the square in Hunedoara has no outline.
- `[ ]` Landmark models for the four towns (list in section 6).
- `[ ]` Hunedoara: the large grey slab west-south-west of the castle: identify.

Log line: 2026-12-18 Brief 64. Done: four bare towns with the aerial stage (1765 to 2464 buildings, first view 2.68 to 2.80 MB); all four fits accepted (Hunedoara by sharpness only). Hard: Alba Iulia has a 4.5 m north shift and a field to 7 m; the citadel star is absent. Decided: 1500 m windows; transfer on only in Făgăraș, fill on in three towns, forest on in Râșnov (rules of brief 23).

Text for `data-sources.md`: no readiness row was wrong.
