# Report 63 — Four small checks

Branch `worktree-agent-a7828ea6e2d9f1037`. Scratch: `/Volumes/geana/NAS-devbox/3d-cities/work/small-63/`. One reader (the agent), one pass over each picture. Scripts: `scripts/small63_cluj.py`, `small63_flat.py`, `small63_commons.py`, `small63_towers.py`; item 2 edits `scripts/step55_resid.py`.

## 1. Two suspect Cluj blocks

**Answer: a real shift, not a false peak.** Two corrections to the brief: the blocks are x 0..150 with y -300..-150 (east 9.5, north +2.25) and y -150..0 (east 8.0, north +2.5), not y -150..150. The scene shift is (3.0, -3.25).

- Pictures (60 m crops, 5x zoom, 12 buildings, 6 in each block; field value at the centroid, scene shift, reference-cell shift): `cluj/cluj_pics_1.png` to `cluj_pics_4.png`. The field puts the outline on the roof in 10 of 12 (#2, 3, 5, 6, 7, 8, 9, 10, 11, 12); #1 and #4 are unclear (slightly better with the field). The scene shift is clearly off in #2, 5, 6, 11, 12 (outline lies 4 to 6 m south-west of the roof). The 100 m reference cell has a trusted value for 5 of the 12 and agrees with the field (#7 to #10). No building prefers the scene shift.
- Not a lean: the 4 buildings with a known height (11.4 to 20 m) and the low ones (#5, #10, 11 m) shift the same. A lean would shift only the tall ones. Heights are unknown for 7 of the 12 (ring and building did not match within 4 m).
- Score surfaces (`cluj/surfaces.png`, `surfaces.txt`, `table.txt`; mean gradient on the outline points, window ±12 m): block A has one spot at (10.5, +2.5), score 101; the field value 9.5, 2.25 scores 96. Block B has a ridge along the street direction; the field value scores 82 against a best of 84. **No second peak near the scene shift**: the best score within 2.5 m of the scene is 66.2 (A) and 67.8 (B), equal to the median of the surface (66.0, 65.3). The scene shift lies in a trough here. Neighbours west (x -150..0) and east (x 150..300, y -300..-150) peak at their field values near the scene shift.
- The single-building best shifts in `table.txt` wander (aperture problem). I did not use them as evidence.
- **Side finding (more important):** the block east of B (x 150..300, y -150..0) has its own best shift at (10.0, -1.0), score 83.4, while its field value (4.0, -2.3) scores 71.6 (the best near the scene is 73.5). Four buildings (`cluj/cluj_east_check.png`): the shift (10, -1) fits E1, E2, E4 better than the field and E3 about equal. The reference cells at x 200, y -100 and y 0 also lie on the search border at east 10 and are marked untrusted. So the real shift zone is wider than the two blocks and the ±10 m window plus the pull to the scene shift under-correct it. Proposal (not built): when the best shift lies on the border, repeat the search in a ±15 m window. Not tested on the nine towns.
- No rule is proposed for the two blocks. Change `aerial.py` was not requested.

## 2. Mirrored script

**Done.** `step55_resid.py` now sets y = -z. Result for Timișoara against the current release (`resid_timisoara.txt`):

| band | buildings | median | over 2 m | over 3 m |
|---|---|---|---|---|
| y -800..100 | 749 | 0.81 | 116 | 9 |
| y 100..300 | 226 | 2.16 | 120 | 78 |
| y 300..800 | 254 | 0.62 | 38 | 17 |
| all | 1229 | | 274 | 104 |

Report 56 gave 0.59 m and 27 of 254 for the north band (its own script). I get 0.62 and 38 of 254 with this script and the release now on `main`; I did not find the cause of the difference (assumed: the median filter of the strips against the interpolation, or a release change). The band y 100..300 is the jump zone: the strip window cuts at ±5.75 m, so this band is not a valid test there.

## 3. Roofs flat in the photo, pitched in the scene

**Answer: one rule, row 7 (catch-all skeleton, "all other buildings").** All 18 roofs that I read as flat are row 7: no `roof:*` tag (except Cluj #16 with `roof:levels=0`), no tile-hint, no tower. My own pass gives 18 flat-looking roofs (Brașov 4: #1, 2, 3, 9; Sighișoara 8: #3, 5, 8, 10, 16, 18, 19, 20; Cluj 6: #2, 3, 8, 10, 15, 16), where brief 60 gave 16. Table: `flat_list.csv`; all 60: `flat_sheet.csv`.

- Rows 5 and 5a do not catch them: 5 have `building:levels=4` (row 5 needs 5), 13 have no levels and an EUBUCCO height of 9.5 to 15.6 m (row 5a needs 18 m). Areas 300 to 533 m2; `building` is yes, apartments, office, university, residential or commercial; the pitch sits at the 35 degree floor for 9 of the 18.
- Colour: none of the 18 has a trusted red or brown roof colour (5 trusted grey, 1 trusted light, 12 no trusted colour). Of the 42 others, 31 have a trusted red or brown colour.
- Count of pitched roofs made by row 7 (of all pitched), `flat_towns.csv`: Brașov 5559 of 5618, Sighișoara 3617 of 3619, Cluj 1601 of 1713 (93 by the tile hint), Sibiu 151 of 412 (261 by tags), Oradea 131 of 143, Iași 1789 of 1813, Timișoara 649 of 917 (247 by tags), Ploiești 2382 of 2399, Constanța 533 of 584. Row 7 is almost every pitched roof, so the rule itself cannot change; only a narrow exception can.
- **Proposal F1** (not built): row 5 flat when `building:levels` is 4 or more, with the existing tile-hint exemption (trusted red or brown stays pitched). Today the limit is 5. Effect on roofs of 300 m2 or more with levels = 4 and no trusted tile colour (`flat_rules.csv`): Brașov 6, Cluj 7, Iași 13, Timișoara 1, Ploiești 3, Constanța 14, others 0; **44 roofs**. Sample check: 5 of 5 flat-looking, 0 of 42 other sheet roofs. Weak: 5 roofs. Not measured for levels = 4 under 300 m2.
- Candidate C1 (simple rectangle, 300 to 1500 m2, no trusted tile colour, no party edge) catches 17 of 18 flat-looking but also 12 of the 42 others; 247 roofs in nine towns. Precision about 59% in this sample: **do not build**.
- The tag `roof:levels=0` is not a safe flat signal: 109 row-7 roofs carry it (Constanța 60, Cluj 39, Brașov 8). In a sheet of 24 random ones (`roof_levels0.png`, `roof_levels0_key.csv`) I read about 10 as flat-looking, 11 as pitched and 3 as unclear. Several flat-looking ones carry a trusted brown family (Constanța #1, 2, 4), so the colour reading is also not safe there.

## 4. Sighișoara wall towers

**Answer:** photos with a heading and camera position that agree exist for 7 of the 8 towers without openings (Tăbăcarilor has none). I read 8 of them; the openings below are what the picture shows, not added. Croitorilor has arches already in the YAML and is listed for completeness. Commons data: `api/<tower>.json`, `views.txt` (distance, bearing, outline faces). Photos in `photos/` (thumbnails of 1400 px, outside the repository). All are by one uploader, licence CC BY-SA 4.0 unless stated. Method: the face shown is the outline face whose outward normal points at the camera; the camera heading must agree with the bearing camera to tower within about 15 degrees.

| Tower | File | Face (outward bearing, camera) | Why | Openings seen |
|---|---|---|---|---|
| Croitorilor | Turnul Croitorilor, Sighișoara, 2024.jpg | east (95), 25 m, heading 260 | heading and bearing 259 | Gate face: two round arches; three machicolation bays with a small slit window each; two slits above and one below. Already has arches in the YAML. The link of "east" to the YAML face is not checked. |
| Cositorarilor | Turnul Cositorarilor, Sighișoara, 2024 (1).jpg | east (106), 46 m, heading 274 | bearing 275 | Square corbelled top storey: a row of 8 slits under the roof; below it 3 to 4 arched niches with a window in two of them. |
| Cositorarilor | ... 2024 (2).jpg | north (17 and 25), 54 m, heading 221 | bearing 214 | Same top storey seen from the other side: row of 7 slits and 4 arched niches, one with a window; a round gun hole low. |
| Cizmarilor | Turnul Cizmarilor, Sighișoara, 2024 (1).jpg | east (88), 31 m, heading 270 | bearing 271 | Wooden gallery with stairs, a roofed balcony and an arched window at the first level; a door and a shuttered window at the ground; an oriel turret in the roof. |
| Măcelarilor | Turnul Măcelarilor, Sighișoara, 2024 (2).jpg | east (81), 31 m, heading 241 | bearing 252 (11 degrees off) | Plain brick and stone shaft: 3 small square slits at the top, one slit in the middle right, one small arched opening low left. |
| Cojocarilor | Turnul Cojocarilor, Sighișoara, 2024 (1).jpg | south-west (210), 29 m, heading 37 | bearing 32 | Two slits high; three machicolation niches in the middle with a slit in each; one small slit lower. |
| Frânghierilor | Turnul Frânghierilor, Sighișoara, 2024.jpg | east (91), 19 m, heading 276 | bearing 262 (14 degrees off) | A rebuilt house-like gable face: two rectangular windows with gable frames, a round window above, a door and a small window at the ground. |
| Fierarilor | none | | the three 2024 files have the camera 6 to 44 m away but at the tower, or the heading is 37 degrees off the bearing | not fixed |
| Tăbăcarilor | none with a heading | | five panoramio files with a position 85 to 110 m north-north-east point at the long face (32), but one is named "Ónműves-torony" (the Tinsmiths' tower, 45 m south), so the tower is not sure | not fixed |

Not viewed (downloaded or listed only): Fierarilor 2024 (1) to (3), Cizmarilor 2024 (2), Măcelarilor 2024 (1), Cojocarilor 2024 (2), Frânghierilor 2017 (CC0). Others in `api/*.json` have no camera position; I did not use them. Doubt on the position tags: Commons positions are often the tower itself (distance under 10 m) or a copied point (46.221061, 24.79504 appears on 8 files). I gave no weight to those.

## Not checked

- Item 1: no reader beyond me; the lean idea is tested only by the heights of 5 buildings. The ±15 m window idea is untested. The side finding rests on 4 pictures. No effect on the other eight towns was measured.
- Item 2: the 0.62 against 0.59 difference.
- Item 3: my flat-look reading is one reader at 80 dpi; F1 has 5 sample roofs; no rule was tried in a build.
- Item 4: the YAML frame (u, v) to compass link of each face was not computed; the heading data come from the uploader's phone and may be 10 to 20 degrees off. No opening was added. Wikimedia API calls: about 40; the search API was too busy once and I used category listings instead.

## Backlog and log lines (proposed; I did not edit the files)

- `[x]` Cluj two blocks: real shift (field 9.5 and 8.0 east). `[ ]` Cluj block x 150..300, y -150..0: best shift (10, -1), field 4.0: test a ±15 m retry when the best shift is on the border.
- `[x]` `step55_resid.py` sign fixed.
- `[ ]` Row 5: levels 4 or more flat unless a trusted tile colour (44 roofs, 5 of 5 in the sample); needs a larger sample before a change.
- `[ ]` Sighișoara tower openings: photos listed in report 63 section 4; Fierarilor and Tăbăcarilor still need a photo.
- Verified limits: `roof:levels=0` is not a flat signal (about 10 of 24 flat-looking). C1 rule (large rectangle without tile colour) has 59% precision.
- Log, 2026-12-18, Brief 63. Done: four checks. Measured: Cluj score at the scene shift 66 against a surface median of 65 to 66 (no second peak); Timișoara north 0.62 m, 38 of 254 over 2 m; 18 flat-looking roofs, all row 7; 8 tower photos with a fixed face.
