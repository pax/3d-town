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
