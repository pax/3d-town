# Report 60 — Ridge direction from the photo: where is the generated ridge wrong?

Branch `worktree-agent-a0655eeb3772a03fa`. No roof of any release changed. One reader, one pass for every judgement by eye.

## What was built

- `pipeline/pipeline/aerial_ridge.py`: two estimates of the main ridge direction in a roof outline (report only).
  - **tensor**: structure tensor of the luminance (Gaussian 1 px) inside the shifted outline, shrunk by 1 m and eroded by 2 px; green pixels left out. The ridge runs along the dominant edge direction. Coherence = (l1 - l2) / (l1 + l2).
  - **split**: the line through the roof centre at angle theta (5 degree steps) splits the roof in two halves. The best theta has the largest difference of the mean luminance of the halves, in units of the luminance spread. This is the sunlit/shaded split.
  - `end_zone_diagonal` for question 5.
- `scripts/ridge60_dump.py` runs the real build up to `roofs.build`, takes its `RoofResult`s and stops (no release is written). The generated ridge is every horizontal interior edge of the roof pieces (ridges, and the flat tops of cut roofs). Main ridge = length-weighted direction (doubled-angle mean). `ridge60_measure.py`, `ridge60_sheets.py`, `ridge60_hip.py`, `ridge60_stats.py` do the rest. Test: `pipeline/tests/test_aerial_ridge.py` (3 pass; it also fixes the sign convention).
- Shift: the shift field of the build (`ShiftField`), one shift for each roof at its centroid. Sign check: on all overlays the ridge lines run along the visible roofs, so north and south are not mirrored.
- Data: nine towns, 12,247 pitched roofs of detailed buildings (generated, not landmark, not context, not flat, with at least one horizontal ridge edge). All in `/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60/` (`<town>_meas.csv`, `stats.txt`).

**Confident** = at least 80 roof pixels and tensor coherence >= 0.4 (the trust rule of the spec). **High** = confident, and the split estimate lies within 20 degrees of the tensor estimate.

## Q1. How many roofs get an estimate

| town | pitched roofs | >= 80 px | confident | high |
|---|---|---|---|---|
| Brașov | 3825 | 91.8% | 1903 (49.8%) | 1299 (34.0%) |
| Sighișoara | 2414 | 69.0% | 763 (31.6%) | 448 (18.6%) |
| Cluj | 1107 | 95.8% | 462 (41.7%) | 255 (23.0%) |
| Sibiu | 134 | 99.3% | 67 (50.0%) | 36 (26.9%) |
| Oradea | 95 | 98.9% | 54 (56.8%) | 33 (34.7%) |
| Iași | 1504 | 90.2% | 465 (30.9%) | 238 (15.8%) |
| Timișoara | 738 | 96.2% | 352 (47.7%) | 208 (28.2%) |
| Ploiești | 1979 | 98.3% | 765 (38.7%) | 410 (20.7%) |
| Constanța | 451 | 96.2% | 178 (39.5%) | 94 (20.8%) |

- No roof under 60 m² gets an estimate (the 1 m shrink leaves under 80 pixels). Sighișoara loses 31% for this reason (small houses).
- Which method works: both find a ridge on a clean gable (synthetic test; the sheets). The tensor needs coherence; on a hip or a cross roof it is not clear. The split agrees with the tensor within 20 degrees for 60% of the confident roofs (3021 of 5009) (Brașov 68%, Sighișoara 59%). I did not find a case where the split was right and the tensor wrong, and the reverse; the audit does not separate the two. Use the tensor with the split as a filter ("high").

## Q2. Angle between the photo ridge and the generated main ridge (confident roofs)

| town | n | 0-15 | 15-30 | 30-45 | 45-60 | 60-75 | 75-90 | >= 60 deg |
|---|---|---|---|---|---|---|---|---|
| Brașov | 1903 | 862 | 213 | 182 | 143 | 119 | 384 | 503 (26.4%) |
| Sighișoara | 763 | 351 | 82 | 54 | 48 | 50 | 178 | 228 (29.9%) |
| Cluj | 462 | 214 | 52 | 29 | 42 | 28 | 97 | 125 (27.1%) |
| Sibiu | 67 | 32 | 9 | 5 | 2 | 6 | 13 | 19 (28.4%) |
| Oradea | 54 | 20 | 3 | 2 | 3 | 6 | 20 | 26 (48.1%) |
| Iași | 465 | 213 | 35 | 29 | 32 | 33 | 123 | 156 (33.5%) |
| Timișoara | 352 | 167 | 47 | 24 | 22 | 22 | 70 | 92 (26.1%) |
| Ploiești | 765 | 353 | 69 | 46 | 50 | 58 | 189 | 247 (32.3%) |
| Constanța | 178 | 81 | 14 | 10 | 10 | 19 | 44 | 63 (35.4%) |
| all | 5009 | | | | | | | 1459 (29.1%) |

The histogram has two peaks: 0-15 (about 45%) and 75-90 (about 20%). With the "high" filter, 14% to 23% of the roofs are off by 60 degrees or more in the large towns (Brașov 22.6%, Sighișoara 22.8%, Cluj 19.2%, Timișoara 14.4%). This is a count of disagreements, not of errors: question 3 says who is right.

## Q3. Audit by eye (60 disagreeing roofs, 30 agreeing controls)

Sheets: `work/ridge-60/audit/sheet_01..09.png` (panel numbers = `audit_key.csv`). Left of each pair: raw photo; right: outline (yellow), generated ridge (cyan), tensor (magenta), split (green dashed). Seed 60, 20 per town in the disagreeing set, 10 per town in the control set, mixed in random order. The reader did not see the category when judging. Verdicts: `docs/calibration/ridge-audit.csv`, `ridge-verdicts.txt`.

| set | n | both right | generated right | photo right | both wrong | unclear |
|---|---|---|---|---|---|---|
| disagree (>= 60 deg), all | 60 | - | 7 | 17 | 6 | 30 |
| Brașov | 20 | - | 1 | 8 | 0 | 11 |
| Sighișoara | 20 | - | 3 | 7 | 2 | 8 |
| Cluj | 20 | - | 3 | 2 | 4 | 11 |
| agree (<= 15 deg) | 30 | 21 | 2 | 2 | 0 | 5 |

- Half of the disagreements are unclear to the eye at 0.5 m (dark roofs, shadow, small roofs, courtyard blocks). Among the 30 that I could judge, the photo is right in 17 (57%), the generated roof in 7 (23%), both wrong in 6 (20%).
- The control has 4 of 30 panels where I judged one side wrong although the angles agree. This is the noise of my reading (13%).
- **The finding: the photo wins where the generated ridge is short.** All disagreeing roofs by generated ridge length: below 6 m, 35 roofs: photo right 14, generated right 0, both wrong 1, unclear 20. At 6 m or more, 25 roofs: generated right 7, photo right 3, both wrong 5, unclear 10. A ridge of 0.5 to 5 m is a stub (a hip roof with a short ridge, a cut roof, a notch in the outline). Its direction is not defined. The generated "main ridge" is not wrong here, it is arbitrary. Where the real roof is a plain gable on an elongated outline, the photo shows the ridge along the long axis (examples #29, #31, #35, #47, #55, #56, #69).
- Where the generated ridge is long and the photo disagrees, the photo is wrong or the roof is an L, U or courtyard roof with several ridges (#6, #74, #90, #36, #37, #38, #70, #84: of 15 judged: generated right 7, both wrong 5, photo right 3).

## Q4. What kind of roofs disagree (confident roofs, all nine towns, share with >= 60 deg)

| class | n | >= 60 deg | in high set |
|---|---|---|---|
| free-standing | 2927 | 25.8% | 17.2% |
| one party edge | 1024 | 29.7% | 27.2% |
| terrace (2 parallel party edges) | 728 | 38.5% | 36.8% |
| corner or courtyard (party edges not parallel) | 330 | 36.7% | 31.6% |
| rectangle-like outline (fill >= 0.9) | 2507 | 24.9% | 18.4% |
| L, U or irregular | 2502 | 33.4% | 28.0% |
| elongation < 1.3 / 1.3 to 2 / >= 2 | 1572 / 1949 / 1488 | 29.6 / 30.4 / 26.9% | 25.1 / 25.0 / 17.2% |
| area 60-150 / 150-400 / >= 400 m² | 2152 / 2311 / 546 | 27.8 / 29.6 / 32.4% | 23.7 / 22.2 / 19.2% |
| generated ridge < 30% / 30-60% / >= 60% of the long side | 1643 / 1644 / 1722 | 33.8 / 25.5 / 28.1% | 31.2 / 17.5 / 19.0% |
| shape `skeleton` / `skeleton_cut` | 3873 / 1012 | 28.0 / 34.0% | 21.0 / 30.2% |

Disagreement grows with the number of party walls and with the irregularity of the outline. Elongation and area explain little.

**Terraced rows, tested directly.** Roofs with two parallel party edges (728 confident):
- Generated ridge across the party walls (along the street): 58.1%. Along the party walls (along the plot depth): 38.6%.
- Photo ridge across: 44.9%. Along: 47.7%.
- Deep narrow plots (long axis along the party wall, elongation >= 1.3; 456 roofs): the generated ridge goes across the party wall in 233 (51%), the photo ridge in 163 (36%).
- By eye (30 random deep plots of Brașov, Sighișoara, Cluj; `terrace_01..03.png`): 11 roofs are clear, and in all 11 the real ridge runs **along the plot depth** (parallel to the party walls), none across. 19 are unclear. The photo estimate is along the plot in all 11; the generated roof is across, or a stub, in 8 of the 11.
- So the expectation of the overseer (the real ridge runs along the street across several footprints) is **not found** in this sample. The opposite holds in the clear cases. Caveats: 11 clear roofs only, three towns, one reader; the 19 unclear ones may hold the street-ridge case (dark, small, courtyard roofs).

## Q5. Hip or gable at 0.5 m

20 largest simple rectangles per town (no party edge, fill >= 0.95, <= 6 vertices, elongation >= 1.2, <= 600 m²; Brașov, Sighișoara, Cluj). Sheets `work/ridge-60/hip_<town>.png`.
- By eye a hipped end is visible on 15 of 60 roofs (diagonal edges, four faces of different tone), always on roofs 14 m wide or more with good sun. Gable: 2 roofs, found by the missing diagonals only. 16 of the 60 look flat in the photo, although the generated roof is pitched (Brașov 4, Sighișoara 6, Cluj 6: grey, uniform). 27 are unclear.
- The end-zone measure (share of edge energy at 25 to 65 degrees to the ridge in the outer quarters): hip median 0.42 (n=15), flat-looking 0.23 (n=16), gable 0.08 (n=2). Threshold 0.35 finds 9 of 15 hips and passes 2 of 16 flat roofs. It is not a reliable automatic test.
- Answer: **the spec assumption holds for automatic use** (do not decide hip or gable from 0.5 m). It is too strict for the eye on large roofs. No change of hip against gable is proposed.
- Side finding, outside this brief: about a quarter of the large "simple rectangles" that the generator makes pitched look flat in the photo. A review of the flat rule on large roofs is worth a task.

## Q6. Proposal (not built)

**Rule R1.** For a pitched roof with a confident tensor estimate (coherence >= 0.4, >= 80 px) and a split estimate within 20 degrees of it ("high"), when the angle to the generated main ridge is >= 60 degrees **and the generated ridge is shorter than 6 m**: use the photo direction as the ridge axis.

| town | roofs turned by R1 | share of pitched roofs |
|---|---|---|
| Brașov | 198 | 5.2% |
| Sighișoara | 74 | 3.1% |
| Cluj | 18 | 1.6% |
| Sibiu / Oradea | 5 / 3 | 3.7% / 3.2% |
| Iași / Timișoara | 22 / 5 | 1.5% / 0.7% |
| Ploiești / Constanța | 46 / 4 | 2.3% / 0.9% |

- Expected error rate from the audit: 16 audited roofs fall under R1: photo right 9, both wrong 1, unclear 6. Of the 10 that I could judge, 9 are right (90%). If all 6 unclear roofs are wrong, the rate is 7 of 16 (44%). This range is too wide. One more reader on the unclear ones is needed before the rule is built.
- Narrower variants: R2 (R1 and rectangle-like, fill >= 0.9, and no party edge) turns 0.0% to 1.9% of the roofs (Brașov 1.3%, Ploiești 1.9%); 3 audited panels, all unclear. R3 (party edges allowed) turns 0.0% to 2.4%; 8 audited panels: photo right 3, unclear 5.
- Do not touch roofs with a generated ridge of 6 m or more: the generated side is right or both are wrong in 12 of 15 judged roofs.
- Do not apply a rule to terraced rows, corner roofs, L, U and courtyard roofs until a second audit exists: the photo has several ridges there. (For terraced deep plots the audit points to the plot depth, but 11 clear roofs are too few.)
- **What `roofs.py` needs.** For a rectangle-like outline (fill >= 0.9, at most 6 vertices after cleaning), a ridge axis as input is simple: `_gable_pieces(poly, axis)` exists (directional gable, `roofs.md` section 5.8). For such roofs the roof becomes a gable with the photo axis, snapped to the nearest outline edge direction if within 10 degrees. A hip end is lost: either keep the hip and rotate nothing, or accept a gable. For a general skeleton roof there is no input: the straight skeleton has no direction parameter. Restrict to rectangle-like outlines, as in R2 and R3. R1 without the shape limit would need a skeleton with weights, which is a different solver task.
- Cost for R2: at most 1.9% of the pitched roofs in any town; the gain is small. The honest summary: the generated ridge is **not** systematically wrong at 60 degrees. Disagreement is mostly "no defined direction" (short ridge) on elongated simple roofs.

## What was not checked

- The second flight (1.5 m). The trust rule of the spec asks for the same direction in both flights. Only the 0.5 m photo was used.
- No second reader. The reader judged blur-limited panels at 0.5 m; 50% of the disagreements stay unclear. The error range of R1 (10% to 44%) comes from this.
- OSM `roof:shape` and `roof:orientation` tags were not compared with the estimates.
- Heights: tall buildings (> 25 m) sampled an inner 70% of the outline; leaning of tall roofs is not corrected.
- The generated ridge counts flat tops of cut roofs as ridge edges (`skeleton_cut`: 1012 roofs). A better definition could remove a part of the stubs.
- Tree cover and shadows over roofs were only masked by an excess-green test; no shadow mask.
- Landmark models, context buildings and flat roofs are outside the set. Roofs under about 60 m² get no estimate.
- The audit set has only disagreeing roofs and controls with agreeing angles. It does not give the share of correct roofs among all roofs.
- Hip against gable: three towns only; the labels are by eye.
- The releases of main were not read; the dump re-runs the build in my worktree on the pinned sources (same code as main at commit bc986b2). I did not compare the dump with the released `buildings.json`.

## Sheets for the overseer

1. `/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60/audit/sheet_01.png` to `sheet_09.png` (key: `audit/audit_key.csv`). Look at the panels #10, #29, #31, #35, #47, #55, #56, #69 (photo right, generated stub), and #36, #37, #70, #74, #84 (generated right).
2. `/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60/audit/terrace_01.png` to `terrace_03.png` (red: party edges). Panels #2, #6, #7, #9, #16, #17, #24, #25, #26.
3. `/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60/hip_brasov.png`, `hip_sighisoara.png`, `hip_cluj.png`.
4. Numbers: `/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60/stats.txt`; in git: `docs/calibration/ridge-audit.csv`.
