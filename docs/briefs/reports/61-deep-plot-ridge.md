# Report 61: why deep narrow plots get a stub or a cross ridge

Branch `worktree-agent-a571856bc035905b4`. This file is written in steps. Part 1 (explanation) was committed before any change of `roofs.py`.

## 1. Explanation

Method. `scripts/ridge61_dump.py` runs the build up to `roofs.build` (nothing is released), keeps the outline, the party edges and the roof triangles of each building (before: the code of main at 79510a5). `scripts/ridge61_census.py` gives each pitched generated roof (12,247 in nine towns; the same set as brief 60) a fit kind, a party class and an outline class. `scripts/ridge61_causes.py` counts the causes. `scripts/ridge61_sheet.py` draws the 30 audited terrace plots. Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/ridge-61/before_terrace_01..06.png` (left: photo, party edges red, photo ridge magenta; right: the generated roof, colour is height, white lines are the horizontal interior edges).

### What the code does with a plot between party walls

1. `party_edges` marks each outline edge of 1 m or more whose probe point 0.5 m outside lies inside another outline.
2. `_one` extends the outline by 20 m outward on each party edge (`extend_polygon`) and solves the straight skeleton of the extended outline. Only the edges of the real outline give roof planes. A party edge gives no plane. The party wall is a gable by construction.
3. `_fit` measures `d_max` (the largest distance from the eave line to a roof point inside the real outline). It lowers the pitch, or cuts the top at `d_cut` and puts a flat top there, when the rise does not fit the height budget (spec 5.5). `skeleton_cut` is the name of that result.

### The cause (measured on synthetic plots and on the audited roofs)

A plot 6 m wide and 25 m deep, with a neighbour on both long sides (`scratchpad` test with `roofs.build`, heights 9, 12 and 16 m): the result is always `skeleton_cut`, pitch 35 degrees, four pieces. The two long party edges are extended by 20 m, so the long sides give no eave. Only the street end and the yard end are eaves, 25 m apart. The skeleton ridge lies at half depth (12.5 m from each end) and runs across the plot. The rise there is 12.5 m times tan 35 degrees, more than the budget (6 m at most). So the roof is a ramp at each end and a flat top of the full plot width in the middle. The "ridge" that brief 60 measured is the two flat-top edges, 6 m long and across the plot, or a stub.

The same plot with one neighbour on a long side gives one single slope that rises to the party wall (`skeleton`, 45 degrees at 12 m, 37 degrees at 9 m).

The real roof (all 11 clear cases of brief 60) has its ridge along the plot depth: eaves on the two long sides, gables at the street end and the yard end. The extension rule cannot give this. It treats a party edge as a gable edge for every direction of the plot.

### The 11 clear terrace roofs (panels of terrace_01..03) traced

| panel | town fid | outline (m, vertices, fill) | party edges (m) | result | cause |
|---|---|---|---|---|---|
| 2 | sighisoara 984 | 30 x 6.6, 8, 0.85 | 18, 29 (long side) | cut, 4 stub edges of 5.4 m | long-side party, notched |
| 5 | cluj 761 | 65 x 17, 11 | 25, 14, 23 | cut | agrees with photo by chance (flat top along the strip) |
| 6 | brasov 5665 | 49 x 14.5, 5, 0.94 | 49, 3.7, 46 (both long sides) | cut, flat top, ridge across | long-side party, plain |
| 7 | brasov 484 | 26 x 8.6, 5, 0.94 | 19, 7, 8, 24 | cut | long-side party, plain |
| 9 | brasov 196 | 70 x 11, 7, 0.75 | 10, 11, 8, 50 | cut, 3 stubs of 2 m | long-side party, irregular |
| 13 | sighisoara 105 | 23 x 14, 4, 1.0 | 23, 14 | cut, ridge across | long-side party, plain |
| 16 | cluj 133 | 21 x 10, 4 | 10, 21, 10 | cut, agrees | the two short parties are real gables |
| 17 | brasov 2334 | 30 x 10, 10 | 29, 6, 12 | cut, agrees | |
| 24 | brasov 2229 | 42 x 7.8, 9, 0.8 | 6, 22 | skeleton, stub 1 m | long-side party, irregular |
| 25 | cluj 275 | 54 x 7.2, 11 | 6, 8, 7, 38 | skeleton, stub 3 m | long-side party, irregular |
| 26 | cluj 1692 | 45 x 9.4, 9, 0.73 | 11, 11, 18 | cut, stubs | long-side party, irregular |

Eight of the 11 (2, 6, 7, 9, 13, 24, 26 and the stub of 25) have a party edge on the long side. In all of them the result is `skeleton_cut` or a skeleton with a stub. The other three agree with the photo.

### Cause census (all nine towns)

Population: pitched roofs with an elongation of 1.3 or more (8,566 of 12,247) whose horizontal interior edges add up to less than 6 m (stub) or whose mean direction is 60 degrees or more away from the long axis (cross). "Long side" = party edges parallel (within 30 degrees) to the long axis with a total length of at least half the long side. "Plain" = fill of the minimum rotated rectangle 0.9 or more, or at most 6 vertices... see `ridge61_census.py` (`rect`, `rectish`; "irregular" is the rest).

| cause | Brașov | Sighișoara | Cluj | Sibiu | Oradea | Iași | Timișoara | Ploiești | Constanța | all |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 party on a long side, plain outline | 299 | 264 | 75 | 8 | 9 | 33 | 46 | 54 | 31 | 819 |
| A2 party on a long side, irregular outline | 414 | 228 | 145 | 25 | 20 | 25 | 55 | 25 | 45 | 982 |
| B party piece on the long side, under half of it | 160 | 57 | 34 | 6 | 3 | 9 | 6 | 13 | 7 | 295 |
| C party only at the ends | 91 | 127 | 10 | 1 | 5 | 5 | 4 | 14 | 6 | 263 |
| D free-standing, flat top (height cap) | 6 | 4 | 5 | 0 | 1 | 5 | 0 | 0 | 1 | 22 |
| E free-standing, hip with a short ridge | 362 | 365 | 70 | 0 | 0 | 262 | 25 | 319 | 23 | 1426 |
| F free-standing, irregular outline | 157 | 175 | 18 | 4 | 3 | 45 | 10 | 50 | 6 | 468 |
| pitched roofs | 3825 | 2414 | 1107 | 134 | 95 | 1504 | 738 | 1979 | 451 | 12247 |

Reading. A1 and A2 (1,801 roofs, 15% of the pitched roofs) have the extension cause above. E and F (1,894) are free-standing: nothing in the party rule touches them (E is a hip roof of a wide house, a design choice; F is an L or notched outline). C (263) has the party walls at the ends only: the ridge is along the plot there, so the stub or cross ridge comes from the outline. B (295) has a short party piece on the long side: the extension of a short piece still turns the ridge.

### Why the audited roofs that stay wrong need the photo

Panels 2, 9, 13, 24, 26 (and 25) keep the old roof: their outline is notched or L-shaped (fill under 0.85), or the party edges lie on one long side only, or the plot is shorter than 20 m. For these the right answer is not in the outline. Brief 60 saw both ridge directions on one-sided plots (see section 2). They belong to the photo rule R1 of brief 60.

## 2. What was tried and what changed

Two variants were measured on Brașov, Sighișoara and Cluj against the photo ridge (confident roofs only: at least 80 roof pixels and tensor coherence 0.4 or more).

Ridge definition. `ridge61_dump.py` counts a horizontal interior edge as a ridge when its midpoint is off the outline (brief 60 dropped a ridge that runs from gable to gable) and its slope is at most 5% (brief 60: 2 cm; a ridge of a skewed outline slopes by a few centimetres). Both "before" and "after" use this definition. So the baseline numbers differ from report 60: 16,138 pitched roofs in nine towns (12,247 there), and 21.6% (Brașov), 27.3% (Sighișoara) and 30.6% (Cluj) of the confident roofs are 60 degrees or more off (report 60: 26.4, 29.9 and 27.1%).

| variant | rule | roofs changed (3 towns) | changed and confident | 60 deg or more off: before, after | worse (under 30 deg to 60 deg or more) |
|---|---|---|---|---|---|
| any side | elongation 1.5 or more, fill 0.85 or more, a party edge on any long side | 1449 | 430 | 126, 87 | 39 |
| both sides (chosen) | elongation 2.0 or more, long side 20 m or more, fill 0.85 or more, party edges on both long sides | 53 | 25 | 18, 1 | 1 |

"Any side" turns the ridge of shallow houses (long side 12 to 18 m, one neighbour) that really have the ridge across (gable on the party wall): the photo ridge was across in the 39 roofs that got worse. The first try of "both sides" had a minimum long side of 15 m: 8 of its 47 changed confident roofs got worse (sheets `worse_01.png`, `worse_02.png`), so the minimum length of 20 m was set from these 8 and from the height cap: a cut roof needs half depth times tan 35 degrees above 6 m, that is 17 m or more. The threshold was set on the three large towns. The six other towns were not used to set it.

### Chosen rule (in `roofs.py`, `deep_plot_edges`)

For a roof of class "row" with party edges: if the outline has no hole, fill of the minimum rotated rectangle at least 0.85, long side at least 20 m, long side at least 2.0 times the short side, and party edges of 3 m or more parallel (within 20 degrees) to the long axis lie on both long sides: do not extend those edges. The party edges at the ends stay and still give gables. Nothing else changes: the solver, the fit and the fallbacks are the same. The long party wall now carries the eave. The roof does not lean over the neighbour (it ends at the outline at eave height). The wall flags for the facades are unchanged.

### Numbers, all nine towns (final rule; script `ridge61_compare.py`)

| town | pitched roofs | roofs changed | confident roofs | 60 deg or more off, before | after | changed and confident (before, after) |
|---|---|---|---|---|---|---|
| Brașov | 5299 | 23 (0.4%) | 2593 | 559 (21.6%) | 550 (21.2%) | 12 (9, 0) |
| Sighișoara | 3343 | 11 (0.3%) | 1063 | 290 (27.3%) | 286 (26.9%) | 5 (4, 0) |
| Cluj | 1628 | 19 (1.2%) | 690 | 211 (30.6%) | 207 (30.0%) | 8 (5, 1) |
| Sibiu | 329 | 1 | 155 | 33 (21.3%) | 33 | 0 |
| Oradea | 136 | 3 (2.2%) | 72 | 28 (38.9%) | 28 | 1 (1, 1) |
| Iași | 1699 | 1 | 533 | 180 (33.8%) | 180 | 0 |
| Timișoara | 894 | 3 | 432 | 89 (20.6%) | 89 | 0 |
| Ploiești | 2251 | 6 | 848 | 272 (32.1%) | 271 | 2 (2, 1) |
| Constanța | 559 | 2 | 213 | 73 (34.3%) | 72 | 2 (1, 0) |
| all | 16138 | 69 (0.4%) | 6599 | 1735 (26.3%) | 1716 (26.0%) | 30 (22, 3) |

Of the 30 changed confident roofs: 20 go from 60 degrees or more off to under 30; 1 goes the other way; 2 stay off; 3 stay between 30 and 60; 4 stay under 30. The overall effect is small (0.3 point) because the rule touches 0.4% of the roofs. The main finding stands: most disagreement is not the deep-plot defect.

The 30 audited terrace plots (`final_terrace_01..06.png`, photo | before | after): 4 changed. Panels 6 (Brașov 5665) and 7 (Brașov 484) and 11 (Sighișoara 1923) go from 90, 83 and 83 degrees off to 3, 8 and 6. Panel 15 stays right (5 to 2). The other 26 are unchanged. Of the 8 roofs of the 11 clear plots that had a stub or a cross ridge (2, 6, 7, 9, 13, 24, 26 and 25), two are fixed (6, 7). Panel 11 was an unclear plot. The other six need the photo (see above).

### Builds and checks

- Sighișoara built twice from the same sources: all files identical, except the `built` line of `manifest.json`.
- Brașov, Sighișoara, Cluj: `buildings.json` differs for exactly the changed roofs (21, 11, 19 buildings; fields `roof_shape`, `eave_m`, `roof_pitch_deg`) and the tiles that hold them. The manifest differs in `built`, `files` (bytes and hashes) and `stats`. Sibiu: `buildings.json` identical, `scene.glb` differs (one roof of the dump changed geometry, not shape). Two more roofs in Brașov and Cluj changed geometry without a change of shape, eave or pitch. `thumb.webp` exists only in the baseline (a later step, not part of `pipeline build`).
- Pictures, same camera (`/Volumes/geana/NAS-devbox/3d-cities/work/ridge-61/pics/before|after/<town>.png`, tilt 55, zoom 10): the changed roofs lose the ramp and flat-top look and get one ridge along the plot. I found nothing worse. Changes are local and small: 1 to 3 roofs per view.

## 3. Spec text for `docs/specs/roofs.md`

Add to §5.2, after step 5 (extend):

> 5a. **Deep plot (brief 61).** If the outline has no hole, its fill (area over the area of the minimum rotated rectangle) is at least 0.85, its long side is at least 20 m and at least 2.0 times its short side, and party edges of at least 3 m that run parallel to the long axis (within 20 degrees) lie on both long sides, then do not extend these long-side party edges. Party edges at the ends are extended as before. Reason: the extension of both long sides leaves only the street end and the yard end as eaves; the skeleton ridge then runs across the plot, and the height budget cuts it into two ramps and a flat top (measured: 11 clear terrace plots of brief 60, all with the real ridge along the plot depth). The long party wall carries the eave; the roof does not lean over the neighbour. Plots with a party edge on one long side only, shorter plots, and notched outlines keep the extension: the photo shows a ridge across the plot there as often as along it.

Update the measured text in §5.5 only when a town is rebuilt for release (the fit shares move by under 1%).

## 4. Backlog and log lines (for the overseer to add; the brief forbids me to edit them)

- Backlog, done: `[x] Brief 61: deep plot between two long party walls: no extension on the long party edges (69 roofs in nine towns).`
- Backlog, open: `[ ] Plots with a party wall on one long side only, and notched deep plots (A2, B in the cause table, about 1,300 roofs): ridge direction needs the photo rule R1 of brief 60; the outline does not decide.`
- Backlog, open: `[ ] Brief 60 counted ridges with a 2 cm slope limit and dropped gable-to-gable ridges: 24% of the pitched roofs were outside its population. Use the ridge definition of ridge61_dump.py for later photo audits.`
- Log (Done / Hard / Decided): Done: cause found and a narrow rule built. Hard: the wide rule (any long party edge) fixed 78 roofs and broke 39 on the three large towns, because shallow houses with one neighbour have the ridge across. Decided: both long sides, elongation 2.0 or more, 20 m or more; the other six towns act as the check (22 to 3 off the photo on 30 confident roofs, one worse). Cost of the wide rule: more roofs changed (1449 of 10270 pitched roofs in three towns) with a net gain of 39 on 430 roofs and 39 new errors.

## 5. What I did not check

- The photo ridge is the structure tensor of brief 60 (one flight, 0.5 m, one trust rule). The second flight was not used. No second reader.
- Only 30 confident roofs change. The 8 "worse" roofs of the first try were seen on sheets; the one remaining worse roof of the final rule was not looked at.
- The minimum length of 20 m was set on three towns; the six other towns have only 6 changed confident roofs, too few to confirm it.
- Hip against gable at the street end and the yard end of a deep plot: the new roof has hip ends where the end edge is free, and gables where it is a party edge. The photo does not decide this at 0.5 m (report 60, question 5).
- Cases with one long party wall or a notched outline are not changed: about 1,300 roofs in the cause census (A2, B) and the one-sided part of A1.
- `pnpm e2e` and the first-view size: see section 6.
- I did not run the viewer on Oradea, Iași, Timișoara, Ploiești and Constanța; their roofs were compared in the dump only, not rebuilt as releases.

## 6. Test results

- Full `uv run pytest -q`, run alone after the last change to `roofs.py`: 545 passed, 30 skipped (1150 s). Five new tests are in `pipeline/tests/test_roofs.py` (ridge along the plot with eaves on the party walls; four plots that the rule leaves alone).
- `pnpm e2e` with `TOWN=brasov` and `TOWN=sighisoara`: ALL PASSED.
- First view (`PROD=1 node scripts/first-view.mjs`, gzip bytes, 1280x800): Brașov 2.75 MB, Sighișoara 2.83 MB, identical to the baseline releases (2.75 and 2.83 MB). Limit 3 MB: ok. (The dev server counts the unbundled viewer shell and shows 4.1 and 4.2 MB: not a valid measure.)
- Pictures of the "after" state use the dev server on `public/`; the "before" state uses `dist/` with the baseline releases of the main checkout. Script `viewer/scripts/pics61.mjs`.
