# Report 62: building heights from shadows, an independent check

Brief `docs/briefs/62-shadow-height-check.md`. Measurement only. No height in any release changed. `pipeline/pipeline/` and the specs are untouched. Nothing pushed.
Scripts: `scripts/shadow62_{common,glb,azfit,elfit,tip,measure,analyse,sheet}.py`. Sheet: `docs/calibration/shadow-heights.csv` (445 buildings). Pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/shadow-62/`.

## Result in one paragraph

The method does not work well enough here. The sun elevation is known to only about 3 to 11 degrees, which alone is 10 to 40 % of the height. A footprint offset of 1.5 m adds 1.5 to 4 m of height error. Only 5.7 % of the Brașov buildings (327 of 5,705) have a clean shadow on open ground. The shadow heights sit 2.6 to 5.9 m above the scene "cast" heights in every height group, floor-count buildings included, so the offset is a method bias and not a property of EUBUCCO. The 30 largest disagreements in Brașov are, by eye, measurement faults. Answer to question 5: neither (a) nor (b); see the end.

## What I did (method)

1. **Scene surface.** I read the release GLBs (own reader, numpy only: `shadow62_glb.py`) and rasterised roofs, walls, landmarks and terrain at 1 m. So the roof shape of the scene (hip, gable, landmark models) enters the prediction. Check of the sign: footprints drawn at `y = −z` fit the photo (one overlay, Brașov).
2. **Sun azimuth.** Edge correlation between the model shadow of the scene and the photo on open ground (`shadow62_azfit.py`), then a check with the shadow line of one tall reference (`shadow62_tip.py`).
3. **Sun elevation.** From the shadow tip of a tall reference (Cluj, Brașov), or from windows around OSM-tagged towers (Sibiu).
4. **Shadow length.** For each outline edge that faces away from the sun (wall normal within 60 degrees of the shadow direction, edge at least 4 m), one ray every 1 m from the wall foot along the shadow direction. On each ray the shadow edge is the largest dark-to-light step of the 0.7 px smoothed luminance (contrast at least 18 of 255). A ray stops at the first building (more than 2 m above terrain in the scene), the first green pixel (excess green above 14), or 45 m. A ray is rejected when the free distance is under 5 m or the terrain slope along 20 m is over 4 % (30 m terrain model, smoothed). A wall is kept when 4 or more rays agree within a MAD of 1.2 m. Photo position = footprint plus the shift field of the release.
5. **Scene prediction.** The same ray is run through the scene surface for the same elevation. "Scene cast height" = predicted shadow length × tan(elevation). It is the height of the roof point that casts the far edge (the eave when the ridge is set back, the ridge when it is not). It is not the total height, so I compare with this value and also list `eave_m` and `height_m`.

## 1. Sun per town

| Town | Azimuth (sun, compass) | Elevation | How | References | Verdict |
|---|---|---|---|---|---|
| Brașov | 97 ± 6 deg | 45 ± 5 deg | model-edge correlation 95 to 98 (tone score 105); tip of Casa Sfatului (49 m model; the published 58 m would give 49 deg) at 50 ± 8 m, and Biserica Neagră (62 m in the model; 65 m published) at 55 to 70 m (dark roofs behind, uncertain) | 2, both with uncertain heights or tips | usable with large error |
| Cluj | 116 ± 5 deg | 52 ± 3 deg | line of the Sf. Mihail spire shadow; tip at 62 ± 4 m from the apex, apex 79.1 m in the model (published 76 to 80 m) | 1 | usable, one reference |
| Sibiu | 134 ± 4 deg | 70 ± 8 deg | azimuth: model-edge correlation. Elevation: median of the window fits of 5 tagged towers (46, 70, 70, 72, 72; sd 11; the sixth and seventh gave no signal) | 5 (OSM `height` tags; one published 73.3 m) | weak: the elevation is almost a guess in the range 60 to 78 |
| Sighișoara | no result | no result | the clock tower shadow falls into a street in shade and on trees; the azimuth scan has two peaks (152 and 112) | 1 | not usable |

Measured, not assumed: all scans, profiles and pictures. Assumed: the reference heights (class B are OSM tags, class A are published values, one of which (Casa Sfatului) has a 9 m conflict in `docs/specs/landmarks.md`); the apex is not displaced by relief (an apex of 50 to 80 m leans by perhaps 3 to 6 m in this photo; this gives about 3 degrees of elevation error and is inside the stated uncertainty). The flight date is not known, so the sun cannot be computed.

The three fitted towns have three different elevations (45, 52, 70). I did not expect it, so the flights are different, and an elevation cannot move from one town to the next.

## 2 and 3. Error budget and validation

Terms (per building, one wall set):
- Pixel and edge blur 0.6 m (assumed: 0.5 m pixel and the smoothing).
- Footprint position along the shadow direction 1.5 m (assumed; the shift field is a roof shift, and the wall foot differs from it by the lean, which I cannot measure here). A positive bias on the shadow length is the same as a bias on the height of `b × tan(elevation)`: 1.5 m gives 1.5 m at 45 deg, 3.4 m at 66 deg.
- Elevation: the length times sec² times the uncertainty. 20 % of the height at 45 ± 5, 8 % at 52 ± 3, 36 % at 70 ± 8 on a 10 m building.
- Slope: filtered to under 4 %; not corrected (up to 0.04 × the shadow length, under 0.5 m).

Median expected error per building from this budget: Brașov 2.1 m, Cluj 2.3 m, Sibiu 7.1 m.

Validation. The brief asks for a leave-half-out test on the references. I have 5 usable references in Sibiu and 1 or 2 in the other towns, so the test is weak:
- Sibiu leave-one-out on the 5 window fits: error of the predicted height 23.5, 8.8, 2.2, 1.7 and 4.9 m (median 4.9, rms 11.5 m). Split-half sd of the elevation: 6.5 deg.
- Wall-to-wall spread of the same building (random error of one wall; buildings with two or more usable walls): median range 3.1 m in Brașov (26 buildings), 3.8 m in Cluj (2), 1.3 m in Sibiu (2). So one wall has a random error of about 2.5 to 3 m (1 sd, assumed from the range). The budget (2.1 m) is too small: use 3 m as the measured random error, plus the systematic terms.
- Split-half stability of the group median (EUBUCCO group, random halves): sd 0.4 m (Brașov), 1.3 m (Cluj), 6.7 m (Sibiu, 8 buildings).
The validated error per building is therefore about 3 m random plus a bias of unknown size (1.5 to 4 m), in Brașov and Cluj. In Sibiu the method is not useful.

## 4. Comparison by height method

Shadow height minus scene cast height, metres, median (MAD), n. Elevation as in table 1; columns "el −" and "el +" move the elevation by its uncertainty and show only the medians.

| Town | Group | n | Median (MAD) | el − | el + | Median shadow height | Median scene cast height | Median scene total |
|---|---|---|---|---|---|---|---|---|
| Brașov | EUBUCCO estimate | 302 | +2.64 (2.49) | +1.16 | +4.43 | 7.9 | 5.2 | 10.4 |
| Brașov | OSM floor count | 22 | +4.15 (2.29) | +2.09 | +6.17 | 11.4 | 6.2 | 9.0 |
| Brașov | default | 3 | +4.94 (2.57) | +3.31 | +6.78 | 9.4 | 4.0 | 8.7 |
| Cluj | EUBUCCO estimate | 71 | +4.24 (2.88) | +3.38 | +5.41 | 9.7 | 5.1 | 10.8 |
| Cluj | OSM floor count | 18 | +5.32 (4.29) | +4.13 | +6.65 | 9.8 | 5.8 | 9.0 |
| Cluj | default | 2 | +0.48 (1.6) | -0.15 | +1.07 | 5.4 | 4.9 | 11.7 |
| Sibiu | EUBUCCO estimate | 8 | +9.04 (7.17) | +2.43 | +20.8 | 19.2 | 9.1 | 9.6 |
| Sibiu | OSM floor count | 17 | +5.91 (2.64) | +1.96 | +13.4 | 11.9 | 5.3 | 9.0 |
| Sibiu | default | 2 | +9.95 (5.71) | +6.11 | +18.2 | 19.9 | 10.0 | 10.4 |

The OSM-tagged group (`osm_height`) has no usable building: 4 measured in Sibiu, and none had a valid scene value. Landmarks: none usable.

What the table says:
- All medians are positive in all groups. The shadow is longer than the scene predicts. Since the floor-count group has the same sign and is larger than the EUBUCCO group, the offset is not about EUBUCCO. A footprint offset, merged shadows of neighbours and shade on dark ground all lengthen the measured shadow; any of them gives such an offset.
- The measure selects buildings with a long free distance, not a typical sample: scene cast height 5 to 6 m, eave about 4 to 6 m. So the result holds for low buildings only; there is no result for tall buildings.
- Brașov and Cluj: the EUBUCCO group sits 1.5 m (Brașov) and 1.1 m (Cluj) below the floor-count group. The difference is within the elevation error and the group sizes (22 and 18 for floor counts).
- Sibiu: n too small, elevation too uncertain. Treat as no result.

### The 30 largest disagreements (Brașov)

Sheet: `/Volumes/geana/NAS-devbox/3d-cities/work/shadow-62/top30-brasov.png` (one reader, one pass, by me). The cyan line is the wall-to-shadow-edge line of each wall used. Judgement: in all 30 the measured edge is probably wrong. Long lines (shadow 17 to 35 m for a 6 to 14 m building) run on over a street in deep shade or over the shadows of neighbours. Short lines (3.7 to 5.6 m, where the scene says 14 to 25 m) end at the first dark object in front of the wall. In none of the 30 can I see a clear shadow edge that I would trust. I cannot call any of them a real height error. So there is no list of buildings worth a visit in Brașov from this method.

## 5. Plain answers

- **EUBUCCO too high, too low or neither?** Neither can be shown. At the fitted elevation the shadow heights are 2.6 m (Brașov) and 4.2 m (Cluj) above the scene cast heights, which would say the scene is not too high. But the bias is as large in the floor-count group, and 1.5 to 4 m of it can come from the footprint offset alone. At the lowest elevation inside the uncertainty (el −) the Brașov EUBUCCO median falls to +1.2 m. So: "not too high" is consistent with the data; "too low" is not shown. This agrees with report 21 (no correction justified; EUBUCCO within 1.3 m of the floor-count rule at the median). The method does not contradict report 21 and adds no strong evidence.
- **Is the default (3 m per level, 8 m unknown) too low?** No result. n = 3 (Brașov), 2 (Cluj), 2 (Sibiu); medians +4.9, +0.5, +9.9 m, spread larger than the signal.
- **(a) replace the owner's walk?** No. 3 m random error per building, a bias of 1.5 to 4 m, 5.7 % coverage in Brașov, no tall buildings.
- **(b) shorten the walk to the buildings where shadow and scene disagree?** No. The 30 largest disagreements are faults of the measure, so the list would send the owner to the wrong buildings.
- **(c) neither.** The floor-count walk stays the only independent test. A shadow check could work only with a known flight date (a computed sun), a wall-foot position from a surveyed layer, and open ground at least as long as the shadow. I checked none of the three.

## What I did not check

- The flight date and a computed sun. An elevation check from a solar formula would remove the largest error term, if the date can be found.
- The lean of roofs (relief displacement) in this photo. I used the roof shift field for the wall foot. A true wall-foot offset may be several metres.
- Sighișoara, Oradea, Constanța, Iași, Timișoara, Ploiești: no result or not run (no reference, brief asked for at least three towns: Brașov, Sibiu, Cluj are done, with Sibiu weak).
- Tagged-height buildings as references on open ground: only 4 in Sibiu had a measure and none had a usable scene value. I did not widen the free-distance rule to get more.
- Shadow on pitched roofs: the model decides which roof point casts the far edge; I did not check that rule against the photo for single buildings.
- Trees: the green mask removes rays through crowns (excess green above 14). Bare crowns and conifers in shade may pass.
- The 30 m terrain model: slope only, no cast on steps or walls.
- Slope correction of the height (`h = S (tan e + slope)`): not applied.
- One reader for the pictures.

## Backlog and log lines (for the overseer to add; I did not edit them)

- Backlog, Verified limits: `[-] Heights from shadows (brief 62): the elevation fits to 3 to 11 degrees, the footprint offset gives 1.5 to 4 m, only 5.7 % of Brașov buildings have a clean shadow, and the 30 largest disagreements are measure faults. Do not repeat without a flight date and a surveyed wall foot.`
- Log, 2026-12-18 "Shadow height check": Done: scene surface from the release GLBs; sun fits Brașov 97/45, Cluj 116/52, Sibiu 134/70; 445 buildings in `docs/calibration/shadow-heights.csv`. Hard: elevation reference; merged shadows. Decided: no height change, floor-count walk stays.
