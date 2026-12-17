# Report 56 — Shift field that follows a jump

Branch `worktree-agent-a95994ac6d0dae127`. Scratch and pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/field-56/` (`pics/`, `score-main.txt`, `score-branch.txt`, `compare.txt`, `pytest_full.log`). One reader (the agent), one pass over each picture.

## 1. A defect in brief 55 (read this first)

`centroid` in `buildings.json` is `[x, z]` of the scene frame: **z is minus the north**. The script `scripts/step55_resid.py` of brief 55 used it as `(x, y)`. Its bands "y > 300" were buildings with true y < -300. The conclusion of brief 55 holds in a changed form: with the sign corrected, the field of main has a median residual of 2.61 m against the strip fit north of y = 300 (146 of 254 buildings over 2 m). I did not fix `step55_resid.py`. My scripts use the right sign (`field56_design.py`, `field56_audit.py`).

## 2. Reference (task 1)

`scripts/field56_ref.py`, numbers in `docs/briefs/reports/56-reference.json`. Best shift in each 100 m cell, search ±10 m, trust rule of brief 50 (ratio 1.05 or sharpness 1.08, best shift not on the border), at least **600** outline points in the cell. First run used 300 points; cells with 300 to 500 points differed from their neighbours by a median of 2.15 m, so I raised the limit to 600 (median 1.4 m at 500 to 800 points).

Noise of the reference (difference between two neighbouring trusted cells, 4-neighbours, pairs under 3 m only): median 0.56 m (Brașov) to 1.52 m (Sibiu); 90th percentile 1.3 to 2.6 m. So a median of about 1 m and a share over 2 m of 10 to 30 % is the floor of this measure. I read "by more than noise" as: 0.05 in the share over 2 m (twice the binomial error for 400 buildings) and 0.3 m in the median.

Weakness: the reference and the field use the same photo and the same outlines. The reference is not independent truth. Timișoara north has few cells: 80 buildings (y > 300) lie in trusted cells. I add a second measure for Timișoara: residual of the north shift against the 50 m strip fits of brief 55 (254 buildings with y > 300; the strips search ±5.75 m, so they cut at -5.75).

## 3. Design (task 2)

Code: `pipeline/pipeline/aerial.py`, `fit_field`, constants `FIELD_*`. Test: `test_field_follows_a_jump_of_8_m_beyond_the_old_window`.

1. Blocks of 150 m (was 300 m), at least 400 outline points (was 1 500).
2. Search window ±10 m (was ±5 m) **with a pull to the scene shift**: the best cell maximises `gradient × (1 − 0.02 × distance from the scene shift in m)`. Ratio and sharpness stay raw.
3. A block is refused as an outlier (over 3 m from the median of its neighbours) **only when no accepted neighbour agrees with it within 2 m**. A real jump has blocks on its own side that agree. A false peak has none.
4. A refused block takes the mean of the neighbours that lie within 3 m of its nearest accepted neighbour (its own side), else the scene shift.
5. The field stays bilinear between block centres. The manifest format does not change (`cell_m` is 150 now).

What I tried and dropped (all numbers in section 4 and `score-branch.txt`):
- **Nearest value across a jump** (no blending when the four block values differ by over 3 m). It scored the same within noise (Timișoara: ref median 1.12 against 1.22, strips 38 against 27 buildings over 2 m; Iași 1.06 against 1.21). It needs a second interpolation class. I dropped it. The jump is 150 m wide in the field; the block values on both sides are right.
- **Wide window without the pull.** The window ±10 m alone brings back the aliasing of brief 53: Sibiu median 2.0 to 3.0 m (field against reference), Sighișoara holdout 0.995 (below the scene shift). The pull of 0.02 fixes Sibiu (1.40 m). Pull 0.01 fails on Sibiu (2.35 m). Pull 0.03 fails on Timișoara (median 1.78, strips 60 of 254 over 2 m). **The result is sensitive to this one constant (0.02 works; 0.01 and 0.03 each fail one town).** A better prior (the fit of the coarse 300 m field) may be less sensitive; I did not try it.
- **Sharpness gate (keep a block with sharpness 1.2 or more).** Useless in a ±10 m window: sharpness is 1.3 to 2.1 for false peaks too.
- **Two-stage window** (±5 m first, ±10 m only when the best shift lies on the border). Sibiu still aliased inside ±5 m (median 3.0 m).
- **Support from two or three neighbours** instead of one: worse in Cluj, Timișoara (strips 48 of 254 over 2 m), Iași, Sighișoara.
- Blocks of 100 m: circular (same grid as the reference). Blocks of 200 m: Timișoara strips 194 of 310 over 2 m (flipped sign, not comparable); not repeated with the right sign.

## 4. Scores (task 3)

Before = code of `main` (cb81d5f). After = this branch. "Ref" = buildings in trusted reference cells; distance (east, north) between the field at the centroid and the reference of its cell. Holdout = brief 53: field fitted on the even outlines, gradient score of the odd outlines, ratio to the scene shift. Trusted = `by_result.trusted` of a full build. Crowns = kept crowns with over 20 % of the disc on a footprint (same mask before and after; `shift53_compare.py`).

| Town | Ref buildings | Ref median (m) | Ref share over 2 m | Holdout | Trusted roofs (of) | Crowns over 20 % |
|---|---|---|---|---|---|---|
| Timișoara | 653 | 2.08 → **1.22** | 0.511 → **0.361** | 1.0335 → 1.0773 | 699 → 713 (1229) | 244 → 225 (of 4841 → 4889) |
| Cluj-Napoca | 1226 | 1.98 → 1.71 | 0.497 → 0.436 | 1.0400 → 1.0439 | 1152 → 1162 (1793) | 307 → 294 |
| Iași | 1505 | 1.57 → 1.21 | 0.413 → 0.311 | 1.0376 → 1.0492 | 440 → 434 (2254) | 797 → 725 |
| Constanța | 507 | 0.54 → 0.53 | 0.014 → 0.014 | 1.0946 → 1.0984 | 407 → 402 (790) | 95 → 94 |
| Ploiești | 2631 | 0.79 → 0.66 | 0.139 → 0.106 | 1.0621 → 1.0570 | 705 → 711 (3071) | 824 → 781 |
| Brașov | 4583 | 0.49 → 0.36 | 0.132 → 0.118 | 1.0325 → 1.0373 | 3539 → 3538 (5698) | 575 → **622** (of 9066 → 9044) |
| Oradea | 120 | 0.51 → 0.36 | 0.025 → 0.000 | 1.0688 → 1.0734 | 121 → 121 (158) | 60 → 58 |
| Sighișoara | 2862 | 2.01 → 1.82 | 0.502 → 0.487 | 1.0218 → 1.0295 | 1063 → 1047 (3642) | 660 → 681 |
| Sibiu | 400 | 1.55 → 1.40 | 0.403 → 0.417 | 1.0111 → 1.0267 | 354 → 359 (452) | 78 → 76 |

Timișoara north (y > 300): ref median **1.99 → 0.61 m** (80 buildings). Strip fit: median 2.61 → 0.59 m; over 2 m: 146 → 27 of 254.

**Acceptance rule: met.** Timișoara north is under 1.5 m. No town has a higher median. The share over 2 m is higher only in Sibiu (0.403 → 0.417, 5 buildings of 400, under the noise limit of 0.05). Not good news: Ploiești holdout falls 1.0621 → 1.0570 (0.5 %); Brașov crowns over 20 % on a footprint rise by 47 (8 %); Sighișoara by 21 (3 %). Crowns are not part of the acceptance rule. I did not look into why.

Sibiu and Oradea (task 4): the Sibiu field shows dy −5.25 to +0.5 (scene −3.25); the +0.5 is one corner block (north-east? the south-east block, value 0.5 with neighbours −2.0): not copied by the support rule, but kept (one neighbour agrees). The Sibiu overlay `pics/sibiu_centre.png` shows no 8 m error. Oradea: all 25 blocks own-fitted, field within the old range. Overlay `pics/oradea.png`.

**Known defect: Cluj-Napoca.** Two blocks that touch (x 0 to 150, y −150 to 150, east shift 8.0 and 9.5 m, north 2.5 and 2.2 m) agree with each other and pass the support rule. Their neighbours have 3 to 4 m east. I think this is a false peak, not a jump. Requiring two agreeing neighbours removes it but scores worse everywhere (section 3). The field of Cluj-Napoca now has a maximum difference to the scene shift of 8.5 m (was 3.3). The picture `pics/cluj_east.png` does not cover this block (x 350 to 750); I did not look at the block itself.

## 5. Checks

- `uv run pytest -q`, full, alone, after the last code change: **536 passed, 30 skipped** (20 min; `pytest_full.log`). `pnpm test` (after `pnpm install --offline`): 55 passed.
- Two builds of Timișoara: identical (manifest differs only in `built`; all other files identical, `diff -rq`).
- Before builds: the code of `main` run from a `git archive` copy; I checked that its Timișoara `shift_field` equals the baseline release.
- Pictures (all in `pics/`, left today, right new):
  - `timisoara_nw.png` (x −750..−250, y 300..750): new clearly better; today the outlines lie 3 to 5 m south of the roofs of the blocks of flats.
  - `timisoara_step.png` (x 150..700, y 50..450): new better north of y = 250 (outlines meet the roofs), equal in the south.
  - `timisoara_centre_north.png` (x −250..250, y 250..650): new better.
  - `cluj_east.png`, `sibiu_centre.png`, `oradea.png`: no visible difference at this scale; no new error.
- Roof colour audit, Timișoara y > 300, 40 random buildings with an own outline (`pics/audit_1.png`, `audit_2.png`; one reader, one pass; each panel pair: today above, new below; swatch = roof colour of the release). Today: 31 right, 9 unclear, 0 wrong. New: 32 right, 8 unclear, 0 wrong. The panels are 70 dpi, 40 m wide: I cannot see a colour change between the two builds except in 1 to 2 cases (#16 changed from tan to orange, which fits the roof better). The outlines are better placed in the new panels in about 12 of 40 (#1, #2, #9, #13 and others). Treat the audit as "no harm found", not as proof of gain.

## 6. Proposed spec text (replaces the "Shift field" paragraph of `docs/specs/aerial-extractor.md` §8)

**Shift field (brief 53, 2026-12-17; brief 56, 2026-12-18).** The build fits a shift for each block of about 150 m with the search of the scene fit, widened to ±10 m. The search leans towards the scene shift: the best cell maximises the gradient times (1 − 0.02 per metre of distance from the scene shift). A block's own shift counts when it has at least 400 outline points and passes the trust rule. A block that lies over 3 m from the median of its neighbours is refused, unless an accepted neighbour lies within 2 m of it (a jump has blocks on its own side; a false peak has none). A refused block takes the mean of the neighbours within 3 m of its nearest accepted neighbour; the scene shift is the last resort. Between block centres the field is bilinear. The roof sample uses the field at the roof centroid. The tree and green stage warps its photo crop with the field. A constant shift gives no field. Timișoara has a north-south jump of 8 to 11 m along a wobbly line near y = 120 to 300 m (assumed cause: lean of roofs away from the nadir of two photo frames). With 150 m blocks the field follows it within 150 m. Verified limit: without the pull to the scene shift, a ±10 m search gives false peaks 4 to 8 m away in streets of parallel buildings (Sibiu).

## 7. Manifest, backlog, log

Manifest: no new field. `shift_field.cell_m` is 150 (Sibiu, Oradea 160). The `shift_field` arrays are about 4 times larger (10 × 10 nodes for a 1.5 km town).

Backlog lines:
- `[x]` Brief 56: shift field follows a jump (150 m blocks, ±10 m window with pull 0.02, support rule, own-side fill).
- `[ ]` Cluj-Napoca: two touching blocks at x 0..150, y −150..150 hold east shifts 8.0 and 9.5 m (false peak, assumed). Look at them; try a prior from the coarse field instead of the scene shift.
- `[ ]` Brașov: crowns over 20 % on a footprint 575 → 622 after brief 56. Find why.
- `[ ]` `scripts/step55_resid.py`: `centroid` y has the wrong sign (section 1).
- Verified limits: nearest value across a jump gives no gain over bilinear at 150 m. Pull 0.01 and 0.03 each fail one town (Sibiu, Timișoara). Support from two neighbours is worse in four towns.

Log: 2026-12-18 Brief 56. Done: reference per 100 m cell (nine towns); field with 150 m blocks, ±10 m window, pull to the scene shift, support rule, own-side fill. Hard: the wide window aliases in Sibiu without the pull; the first scoring used the wrong sign of `centroid` and I redid it. Decided: bilinear, not nearest, across a jump (same score, less code). Measured: Timișoara north median 1.99 → 0.61 m (ref), strips 146 → 27 of 254 over 2 m; Sibiu 1.55 → 1.40 m; no town worse by more than noise.

## 8. Not measured, not checked

- The reference is not truth: same photo, same outlines, 1 to 1.5 m of noise. Roofs are not checked against a ground truth.
- Timișoara north: 80 buildings in trusted reference cells; the strip measure covers 254 but its window cuts at −5.75 m.
- The sensitivity of the pull constant on other towns than the nine. Not tested with a prior from the coarse field.
- Why Brașov crowns and Ploiești holdout got slightly worse.
- The Cluj-Napoca two-block false peak (no picture of it).
- The `pnpm e2e` and the viewer in a browser: not run (no viewer code changed).
- The roof colour audit has one reader and low resolution.
- Time: the full pytest took 20 min because the machine was busy with another build.
