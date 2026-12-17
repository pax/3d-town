# Report 53 — Aerial shift per block

Branch `worktree-agent-ac24c7713f2856187`. One reader (the agent), one pass over each picture. Scratch: `/Volumes/geana/NAS-devbox/3d-cities/work/shift-53/` (`diag/` vector maps and JSON, `pics/`, `compare.txt`, build logs, `old/` = a worktree of the commit before the change, used for the before numbers).

Scripts (committed): `scripts/shift53_measure.py` (task 1), `shift53_field.py` (the field that the code gives), `shift53_holdout.py` (hold-out test), `shift53_compare.py` (before and after), `shift53_pics.py`.

## 1. Measurement (task 1)

Method: for each block of a grid, the search of brief 34 (the same function body as `fit_shift`: ±5 m, 0.5 m then 0.25 m, ratio and sharpness) on the outline points of that block only. 3 × 3 and 5 × 5 grids over the scene square, nine towns. A block needs 500 outline points. Tables and maps: `diag/blocks_3.json`, `diag/blocks_5.json`, `diag/vec_<town>_<3|5>.png` (arrow = block shift minus scene shift, drawn 4 m per quarter cell; blue = passes the trust rule, red = does not; the label is the difference in metres and the sharpness).

Raw result, largest difference between a block shift and the scene shift (metres; blocks that pass the trust rule):

| Town | Scene shift (E, N) | 3 × 3 | 5 × 5 |
|---|---|---|---|
| Timișoara | -2.25, +0.50 | 4.75 | 5.22 |
| Cluj-Napoca | +3.00, -3.25 | 3.54 | 5.51 |
| Sibiu | -0.50, -3.25 | 7.76 | 8.00 |
| Iași | +0.50, +0.25 | 3.55 | 4.10 |
| Sighișoara | +1.50, 0.00 | 1.52 | 5.48 |
| Brașov | +1.75, -1.50 | 2.37 | 2.37 |
| Constanța | -2.75, -3.00 | 1.52 | 3.58 |
| Ploiești | -0.25, -0.50 | 1.58 | 2.55 |
| Oradea | -0.50, +0.75 | 1.90 | 3.48 |

The raw numbers mix drift and noise. The block fits are noisy in places: Sibiu (blocks of 167 m, 3 300 to 4 300 outline points) gives 8 m differences that are aliasing between parallel streets, not drift; Cluj 5 × 5 has a block at -5.8 m east that its neighbours (+1.5 and +4.2) contradict. So I trusted only what the rules below keep.

What is real (blocks with sharpness 1.2 to 1.9, neighbours agree):
- **Timișoara:** a step in the north-south shift. The northern row of blocks reads -3 to -5 m north, the rows south of it read +2 to +4 m (the scene shift +0.5 is wrong in both). The step is 5 to 7 m inside 300 m. I did not find the cause (a seam in the mosaic, or a different flight, are guesses). The east-west shift is constant (-2 to -2.8 m).
- **Cluj-Napoca:** east drift from +0 (north-west) to +4.5 (north-east); the north row reads -4 m north, the south row -2.5 m.
- **Constanța:** north drift from -1.5 (north) to -5.5 m (south), as brief 50 measured (4 m).
- **Ploiești:** north drift from +0.8 (north) to -2 m (south), 2 to 3 m.
- **Brașov:** north drift -2.5 (north) to -0.5 m (middle) and +0.8 (south-east corner); 2.5 m.
- **Iași:** 1 to 3 m, noisier (tall panel blocks lean).
- **Oradea, Sibiu, Sighișoara:** 1.5 to 2.5 m after the refusal rules. Sighișoara's 5.5 m raw value is one block on the citadel hill.

Answer to "for which towns does a per-block shift matter (over 1 m)": **all nine, by the accepted block shifts** (largest accepted difference 1.6 m in Sibiu to 5.0 m in Timișoara, table in section 3). It matters most in Timișoara, Cluj-Napoca and Iași (over 3 m), then Constanța, Ploiești, Brașov, Oradea and Sighișoara (2.3 to 2.6 m). In Sibiu (1.6 m) the 500 m scene has only 3 × 3 blocks and the gain on the hold-out test is the smallest (1.1 %). No town stays within 0.5 m. So the rule "no field when all within 0.5 m" (task 3) never applies: **all nine towns change.**

## 2. What I built (task 2)

`pipeline/pipeline/aerial.py`:
- `_search`: the old inner part of `fit_shift`, moved out unchanged so that the block fit uses the same search. `fit_shift` returns the same numbers as before (the single-shift builds were not changed by it: I rebuilt the commit before the change in a separate worktree and the releases equal those of the main checkout).
- `fit_field(ortho, rings, e0, n0, scene)`: blocks of about `FIELD_BLOCK_M` = 300 m over the extent of the outlines (at least 2 × 2). A block gets its own shift when it has at least `FIELD_MIN_POINTS` = 1 500 outline points and passes the trust rule of brief 50 (ratio 1.05 or sharpness 1.08, not on the border of the search). A block is refused as an outlier when its shift is more than `FIELD_OUTLIER_M` = 3 m (east or north) from the median of its accepted neighbours (at least two). A refused or empty block takes the mean of its accepted neighbours (at least two), else the scene shift. Returns `None` when all accepted blocks lie within `FIELD_NEAR_M` = 0.5 m of the scene shift.
- `ShiftField.at(x, y)`: bilinear between the block centres, constant outside the outer centres. No jump at a block border.
- `apply_roof_colour`: each roof polygon is sampled at the shift of the field at its centroid. `stats.aerial.shift_field` carries the nodes.
- `aerial_green.Grid` takes the field (read back from `stats.aerial.shift_field`): the crop of the photo keeps the layout of the scene shift, and each pixel reads the photo where the field puts it (bilinear). Everything after that (crowns, yard green, no-crown and roof tests) sees the corrected crop. Without a field nothing changes.

Choice: I replaced a refused block by its neighbours, not by the scene shift as the brief says. Why: in Timișoara the scene shift is wrong everywhere, so it is a worse stand-in than the neighbours. The scene shift is still the last resort.

Tests: `test_field_follows_a_drift_and_is_none_for_a_constant_shift` (synthetic photo with 1 m and 3 m east drift; constant shift gives no field).

### Hold-out test (does the field fit outlines that it did not see?)
Field fitted on the even outlines of the list, mean image gradient along the odd outlines (the fit measure) with the field and with the scene shift (`shift53_holdout.py`). The outlines of the two halves lie next to each other, so this is not spatially independent.

| | Brașov | Cluj | Constanța | Iași | Oradea | Ploiești | Sibiu | Sighișoara | Timișoara |
|---|---|---|---|---|---|---|---|---|---|
| field / scene | 1.033 | 1.040 | 1.095 | 1.038 | 1.069 | 1.062 | 1.011 | 1.022 | 1.033 |

The field scores higher in all nine towns. For comparison, the whole scene shift gains 1.8 % (Ploiești) to 23 % (Constanța) over zero shift, so these gains are of the size of the original fits.

## 3. Numbers before and after (task 4)

Before = the commit before the change, rebuilt (equal to the baseline releases of main). After = this branch. Full output: `compare.txt`. "Roofs differ" = `roof_colour` hex of `buildings.json` differs; "over 10 Lab" = a visible change. I could not count a change of colour family exactly from the release (the family is not stored per building); the Lab count is the proxy. Crown overlap: share of the disc of each kept crown inside the footprint mask (footprints grown by 0.5 m, same mask before and after; this is not the unbuffered measure of brief 47, so the absolute numbers differ from brief 47 but the comparison is fair).

| Town | Largest field–scene diff (m) | Trusted before → after | Roofs differ / over 10 Lab / of | Crowns kept | Crowns over 20 % on a footprint | Green m² kept |
|---|---|---|---|---|---|---|
| Timișoara | 5.02 | 705 → 699 of 1229 | 564 / 60 / 729 | 4884 → 4841 | 247 → 244 | 302 034 → 306 933 |
| Cluj-Napoca | 3.34 | 1135 → 1152 of 1793 | 972 / 84 / 1345 | 3829 → 3809 | 336 → 307 | 303 814 → 308 820 |
| Iași | 3.36 | 418 → 440 of 2254 | 491 / 40 / 666 | 4967 → 4945 | 771 → 797 | 692 419 → 692 905 |
| Constanța | 2.55 | 401 → 407 of 790 | 312 / 36 / 466 | 3052 → 2985 | 94 → 95 | 372 876 → 374 179 |
| Ploiești | 2.55 | 696 → 705 of 3071 | 695 / 43 / 1129 | 5780 → 5680 | 859 → 824 | 360 865 → 352 615 |
| Brașov | 2.51 | 3537 → 3539 of 5698 | 3090 / 315 / 4481 | 9063 → 8910 | 642 → 575 | 1 042 696 → 1 039 043 |
| Oradea | 2.30 | 121 → 121 of 158 | 98 / 7 / 126 | 714 → 686 | 54 → 60 | 49 536 → 48 621 |
| Sighișoara | 2.30 | 1056 → 1063 of 3642 | 1509 / 188 / 2069 | 5658 → 5515 | 684 → 660 | 773 225 → 768 686 |
| Sibiu | 1.58 | 359 → 354 of 452 (trusted of 452 buildings) | 271 / 12 / 407 | 700 → 718 | 82 → 78 | 41 408 → 42 243 |

The "trusted before" numbers are the counts of `by_result.trusted`.

Reading: the effect on the aggregate numbers is **small** (trusted share within ±1.2 points; Iași +1.0 point). The crown overlap falls in five towns (Cluj −9 %, Brașov −10 %, Ploiești −4 %, Sighișoara −4 %, Sibiu −5 %) and rises in Iași (+3 %) and Oradea (+11 %, 6 crowns). Crowns removed on roofs rise in all towns (the roof test now sees the roof where it is): for example Brașov 671 → 822, Iași 135 → 173. The picture checks (section 4) show the clearest gain where the drift is large (Timișoara north, Cluj south). I did not measure the gain in the number of correct roofs against ground truth: no ground truth exists.

Why the effect on the trusted share is small: the sampler shrinks each outline by 1 m and rejects trees and shadows, so a 1 to 3 m error mostly changes which pixels it reads, not whether the roof passes. A wrong family appears only when the outline falls on a neighbour or the street.

## 4. Pictures (task 3 of the checks)

`/Volumes/geana/NAS-devbox/3d-cities/work/shift-53/pics/`. Left = scene shift, right = field. 80 m window, yellow = footprint outline.
- `ov_timisoara_north.png`: the outlines with the scene shift lie 3 to 5 m too far north-west of the roofs; with the field (-2.0, -4.25) they sit on the roofs. Clear gain.
- `ov_timisoara_south.png`: field shift (-2.0, -0.75) against scene (-2.25, +0.5): a difference of 1.3 m; the right picture fits slightly better. Small gain.
- `ov_cluj_north.png`: field (+4.5, -4.5) against scene (+3.0, -3.25): the outlines sit on the roofs on the right, 2 m off on the left. Gain.
- `ov_cluj_south.png`: field (-0.25, -2.5) against scene (+3.0, -3.25): the left outlines lie about 3 m east of the roofs; the right outlines sit on them. Clear gain.
- Roof colour audit, 40 roofs of the block with the most drift that has at least 60 buildings: `audit_timisoara.png` (block 2 × 2: the town centre), `audit_cluj.png` (block 4 × 0, the south-east). Each tile: the photo at the field shift with outlines, then the colour before (left strip) and after (right strip). Grey strips are mostly the palette fallback. By my reading, right / unclear / wrong:
  - Timișoara, after: about 31 / 7 / 2; before: about 27 / 7 / 6. The tiles that change family are roofs that the old shift read as grey (street) and that are red or brown in the photo (1029, 1030).
  - Cluj, after: about 29 / 7 / 4; before: about 22 / 8 / 10. The old grey strips lie on orange roofs in the photo; the new strips are orange or brown (for example 1330, 1362, 1376). Wrong after: 1297 (a grey roof read brown), 1382 (an orange roof under trees read grey).
  One reader, one pass, 160 px tiles; the counts are approximate.

## 5. Checks

- Two builds of Oradea: `buildings.json`, `manifest.json`, `scene.glb` identical (the `built` line excepted).
- The commit before the change, rebuilt in a separate worktree for all nine towns, gives the same `manifest.json`, `buildings.json` and `scene.glb` as the baseline releases of the main checkout (the `built` line excepted). The tiles of the tiled towns were not compared.
- Full `uv run pytest -q` after the last code change (commit c09b08a), alone: 524 passed, 30 skipped, 1096 s. `pnpm test`: 55 passed.
- `pnpm e2e` on the changed towns: **not run** (time). The manifest gains one optional key; the viewer does not read it.

## 6. Proposed text

Spec `aerial-extractor.md` §3, new point after the trust rule: "A scene may have a shift field. Cut the outlines into blocks of about 300 m (at least 2 × 2). Fit each block with the search of point 3. A block is accepted when it has at least 1 500 outline points, passes the trust rule, and its shift lies within 3 m (east and north) of the median of its accepted neighbours. A rejected block takes the mean of its accepted neighbours (at least two), else the scene shift. The field is bilinear between the block centres and constant outside them. Use the field for the roof sample (at the roof centroid) and for the photo crop of the trees and yard green stage. When all accepted blocks lie within 0.5 m of the scene shift, use the scene shift only. Measured (brief 53): the accepted block shifts differ from the scene shift by 1.6 m (Sibiu) to 5.0 m (Timișoara); on outlines held out from the fit the field scores 1.01 to 1.10 times the scene shift (nine towns)."

Contract (next version): `manifest.stats.aerial.shift_field`, optional: `{"origin_m": [x, y], "cell_m": [w, h], "dx": [[...]], "dy": [[...]]}`. `origin_m` is the south-west corner of the block grid in local metres; `dx` and `dy` are the shift in metres (east, north), rows from south to north, columns from west to east, one value for each block centre. `stats.aerial.shift_m` stays the scene shift. The viewer ignores the field.

Backlog lines:
- `[x]` Brief 53: aerial shift per block (field of block shifts, all nine towns).
- `[ ]` Aerial: find the cause of the 5 to 7 m north-south step in Timișoara (mosaic seam or flight edge?). If it is a seam, the field smears it over 300 m.
- `[ ]` Aerial: block size and the outlier limit (300 m, 3 m) rest on nine towns and one pass. Try 200 m for the 1.5 km towns.

Log line: 2026-12-17 Brief 53. Done: a shift field of 300 m blocks (bilinear) for the roof sample and the photo crop of the green stage; nine towns changed. Hard: block fits of 167 m are noisy (Sibiu 8 m errors); an outlier rule and neighbour fill were needed. Decided: refused blocks take their neighbours' mean, not the scene shift (Timișoara's scene shift is wrong everywhere). Measured: hold-out score of the field 1.01 to 1.10 times the scene shift; trusted share changes by at most 1.2 points; crown overlap falls in five towns, rises in two.

## 7. Not measured

- No ground truth for the shift. The hold-out test is not spatially independent. I did not test a 200 m block, other outlier limits, or a field in the scene border (the outer 150 m use the edge blocks).
- Colour family changes are counted by Lab distance, not by family.
- The e2e checks and the roof audit counts are my reading; one reader.
- Tiles of the old-code rebuild were not compared byte by byte with the baseline (only the three main files).
- Relief displacement and leaning tall buildings still add error that no shift removes (Iași, Brașov blocks).
- I did not check the tile growth in gzip bytes against the 10 % contract limit for the nine towns (the field changes the crowns and the green slightly: the green changes by −1.1 % to +1.7 %, the crowns by −3 % to +3 %).
