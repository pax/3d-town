# Report 55 — The north-south step of the aerial photo in Timișoara

Branch `worktree-agent-aa48f7a423a4662aa`. **No pipeline code changed.** One reader (the agent), one pass over each picture and each crop. Scratch and pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/step-55/`.

Scripts (committed, all `scripts/step55_*.py`, run in `pipeline/` with `uv run python ../scripts/...`): `strips` (shift in 50 m strips, both axes, nine towns), `line` (fine strips, wide range), `profile` (score against north shift), `map` (best shift in small cells), `two` (which of two shifts fits each cell), `bld` (the same vote for each footprint), `crops` (photo crops and photo statistics), `resid` (current field against the strip fits). They reuse `shift53_measure.py` (`load`, `fit_points`).

## Answer

**It is a step, not only a ramp, and it is not a straight line.** In Timișoara the north shift is about +1.5 m in the far south, rises to +3 to +4 m near the town centre, then jumps by about 8 m to −4 to −5 m and stays there to the north edge. I cannot place the line within 30 m. So the brief rule for task 5 applies: no code change. What I think causes it is an inference, not a measurement (section 3).

## 1. The step (task 1)

Strips: 50 m high, full width (1 500 m), search ±5.75 m (the search of brief 34). All 30 strips have 2 000 to 5 400 outline points and pass the trust rule. North shift of each strip (`strips_ns_50.json`, `strips_ns_50_all.json`):

| north of centre (m) | −725 .. −475 | −425 .. −175 | −125 .. 125 | 175 .. 225 | 275 .. 725 |
|---|---|---|---|---|---|
| north shift (m) | −0.5 .. +1.0 | +1.0 .. +1.75 | +2 .. +4.5 | +3.25 (at 125), −1.25 (175), −5.25 (225) | −5.5 .. −3.25 |

Largest step between the median of three strips and the median of the next three: **8.5 m at y = 150 m** (+3.25 → −5.25). The east shift of the same strips stays at −1.75 to −3.0 m on both sides (the east-west strips of Timișoara have a median step of 2.25 m at x = −450, in the sparse west; I do not call it a step).

Checks that it is a step and not a ramp:
- Profile of the gradient score against the north shift (`step55_profile.py`, ±12 m): strips y −500..−300 peak at +1.5 m; y 0..100 at +3; y 200..300 at −5; y 300..400 at −4; y 500..700 at −4. The strip y 100..200 has **two peaks** (+3 and −5, scores 74 and 67). A ramp would give one broad peak. Wide search also shows the +3 and −5 modes are 8 m apart, so it is not aliasing between parallel streets of a 4 m search window (both modes keep sharpness 1.2 to 1.6).
- The shift is a **ramp plus a step**: slow rise from the far south (+1.5) towards the step (+3.5), then the jump.

**Position of the line.** Two maps: `map_timisoara_100.png` (best shift in 100 m cells) and `two_timisoara.png` (which of A = (−2.25, +3.25) and B = (−2.25, −4.5) fits each 50 m cell), plus a vote for each footprint (`bld_timisoara.png`, 450 footprints with outlines of 30 m or more). Result:
- East of x = +250 m: the line is at y about 130 to 200 m (A wins below, B above), with a few mixed cells.
- Centre (x −100 .. +250): A wins up to y 250, B from y 300. The centre has few outlines (park and rail land), so the line is not constrained there.
- West (x −650 .. −250): A wins up to y about 250. Very few outlines.
- Far east (x 600 .. 750): A wins up to y about 250.

So the line lies somewhere between y = 120 m and y = 280 m, that is **northing 480 086 to 480 246 (EPSG:3844)**; local origin of the town is E 206 878.74, N 479 966.48. It wobbles by ±60 m and it is not a straight east-west line. Mixed cells and mixed strips occur over a band of about 100 to 150 m (strips y 130..250 alternate +3.3 / −3.0 / +1.3 / +2.3 / −4 / +3.3 / −4.75 in the 20 m test). I cannot place a line within 30 m from the outlines: the outline density is too low in the centre, and one footprint vote is too noisy (450 footprints, many with no clear winner).

## 2. What the field does now, and the damage

The field of brief 53 (300 m blocks, bilinear) holds in its northern row (y = 600) values +2.0, +0.9, −2.25, −4.25, −4.5, and in the row at y = 300 values +1.5 to +2.5 in the west. The strips say −4 to −5 for all of y > 300. Residual of the field against the strip fit at each building centroid (`step55_resid.py`; the strip value is the median of three strips; the strips are reliable only outside y 100..300):

| band (y, m) | buildings | median residual | over 2 m | over 3 m |
|---|---|---|---|---|
| −800 .. 100 | 702 | 0.55 m | 19 | 0 |
| 100 .. 300 (the step band; the reference is itself mixed here) | 217 | 4.9 m | 155 | 150 |
| 300 .. 800 (north of the step) | 310 | 3.8 m | 198 | 176 |
| all | 1 229 | | 372 | 326 |

Reading: south of the step the field is good. **North of the step 198 of 310 buildings are more than 2 m (176 more than 3 m) from the strip fit.** This is worse than "smeared over 300 m": the northern blocks are partly filled from southern neighbours. I did not find which rule does it (my guess: the 3 m outlier rule of `fit_field` refuses true northern block values that disagree with the southern neighbours, then the neighbour fill copies the southern value). I did not check this guess in the code trace.

## 3. The cause (task 2)

- **Pinned source records:** one PNG (`p0_0.png`, 3 600 × 3 600 px) from the display service. `README.md` says: date "2017-2020", not given per town. The service (`?f=json`, one 3 KB request; "singleFusedMapCache": one raster layer, no layer of sheets, flights or seam lines, `copyrightText` empty) has **no sheet grid or flight metadata**. I could not read the flight year or the frame layout. `docs/data-sources.md` says "Not a true orthophoto: towers lean".
- **Photo crops at full resolution** (`crop_timisoara_x*_y*.png`, six crops of 450 to 500 × 200 m along the band): I see no doubled or cut roofs, no change of season, no change in shadow direction. Photo statistics by 50 m strip (`step55_crops.py`): mean luminance falls from 117 (y −50) to 96 (y 300), red from 121 to 90; this is a gradual change, and the north has more trees, so it does not show a seam either. **A seam is not visible. A mosaic seam between two frames can be invisible when both are well matched.**
- **My inference (not measured):** the sign pattern fits relief displacement of leaning buildings in an orthophoto made from DTM, not DSM. South of the line, roofs sit north of their footprints (+3.5 m: the camera nadir is south); north of the line, roofs sit south of their footprints (−4.5 m: nadir north). The shift grows slowly towards the line (the ramp, +1.5 → +3.5) and flips sign at the line, where two frames meet. About 8 m of difference, with buildings of 10 to 15 m, needs a viewing angle of roughly 20 to 30° at the frame edge, which is plausible for a large frame at 1:5 000. Cluj-Napoca has the same pattern in the east shift: +0 (x −725) rising to +5.0 (x 475), then **−0.8 at x 525** (step 5.5 m, line at x about 500). I did not test the guess against building height (for example the shift of tall blocks against low houses on each side). If the guess is right, the outline shift is a lean shift and depends on building height, and no single field can be exact.

## 4. The other eight towns (task 3)

Same method (50 m strips, full width, both axes, ±5.75 m). "Step" = the largest difference between the median of three strips and the median of the next three, with its position in local metres. n = strips that pass the trust rule. Full output: `steps_all.txt`.

| Town | Step in north shift | Step in east shift |
|---|---|---|
| Cluj-Napoca | 4.0 m at y = 500 (−0.5 → −4.5; the strips there are noisy: −0.5, −5.2, −0.2, −5.2 alternate) | **5.5 m at x = 550 (+4.75 → −0.75), clean, with a ramp before it** |
| Ploiești | 3.75 m at y = −600 (+2.25 → −1.5), at the edge, two strips only; then a smooth ramp −2 → +0.8 over 1 300 m | 1.0 m |
| Brașov | 2.75 m at y = 550 (−0.25 → −3.0) | 1.25 m |
| Iași | 2.5 m at y = 450 (+1.25 → −1.25) | 2.25 m at x = 600 (+0.5 → +2.75) |
| Sighișoara | 1.25 m | 2.0 m at x = −600 (edge) |
| Constanța | 1.5 m (22 of 30 strips trusted) | 1.0 m |
| Sibiu | 1.0 m (10 strips only) | 0.25 m |
| Oradea | 0.5 m (10 strips only) | 1.5 m |

Over 2 m: **Cluj-Napoca (east 5.5 m, north 4.0 m noisy), Ploiești (north 3.75 m at the edge), Brașov (2.75 m), Iași (2.5 and 2.25 m); Sighișoara 2.0 m at the edge.** I did not look at their pictures or tested them for a seam position. Timișoara (8.5 m) is the largest by far; Cluj-Napoca is the second case and has a clean east step.

## 5. Why no code change

The brief allows a break line only if it can be placed within 30 m. It cannot (section 1). A fixed line at y = 200 would put up to 100 m of buildings on the wrong side: 8 m wrong instead of 4 m smeared, for part of the 217 buildings in the band.

## 6. What would be needed (proposals, not tested)

1. **No line: a field that does not blend across a large jump.** Blocks of 150 m (the backlog item of brief 53) and nearest-block values, instead of bilinear, between two neighbouring accepted blocks that differ by more than about 3 m. Remove the 3 m outlier refusal for a block whose own fit is sharp (sharpness 1.2 or more) and agrees with its own next neighbour on the other side. This needs a test on the strip table above (target: the 198 northern buildings below 2 m residual) and on Cluj-Napoca. Cost: 150 m blocks have fewer outline points (about 1 500 at best); Sibiu showed 8 m aliasing errors at 167 m, so the rule needs the sharpness gate.
2. **A seam from the data:** a vote for each footprint between the two modes, smoothed along x, gives a line with a width. I measured that 450 footprints are too noisy for ±30 m. A better vote needs the roof edge itself (gradient on the roof boundary only, not the outline points all round) or a bigger point set (rings of landscape objects, roads).
3. **The seam from the source:** frame or seam lines from AIGA (not in the service, not on disk). It would give a true line for every town. I did not search for it outside the service.
4. **Height-dependent shift:** if section 3 is right, a roof shift scaled by building height is the physical model. Test: the best shift of the tall footprints (height 20 m or more) against the low ones on both sides of the line.

## 7. Proposed backlog and log lines (the files are not edited here)

- Backlog: `[x]` Brief 55 diagnosis: Timișoara has a step of about 8 m (+3.5 → −4.5) in the north shift between y = 120 and 280 m (N 480 086 to 480 246), not straight, with a ramp +1.5 → +3.5 south of it. `[ ]` Aerial field: fix the 198 of 310 buildings north of the step (more than 2 m off): block 150 m, nearest value across a jump, sharpness gate (section 6.1). `[ ]` Cluj-Napoca has an east step of 5.5 m at x = 500 with a ramp before it; Ploiești, Brașov, Iași 2 to 4 m; same fix. `[ ]` Test the lean model: shift against building height.
- Verified limits: `fit_field` cannot give a valid result across a step of 8 m with 300 m blocks. A break line cannot be placed within 30 m from outline fits in Timișoara (outline density, ±60 m wobble).
- Log: 2026-12-17 Brief 55. Done: strips of 50 m in nine towns; Timișoara step located and measured; no code change. Hard: the line is not straight, the centre has few outlines, the photo shows no seam. Decided: no break line (cannot be placed within 30 m; a wrong line costs 8 m). Measured: step 8.5 m at y 150; north shift +3.25 south and −5.25 north; field residual over 2 m for 372 of 1 229 buildings (198 of 310 north of the step).

## 8. Not measured, not checked

- The cause. The lean-of-frame-edge explanation rests on the sign pattern, the Cluj-Napoca east step and the note "towers lean"; I did not test it against building height and I had no sheet grid, flight year or seam line.
- The exact line: ±60 m wobble, centre unconstrained.
- Whether `fit_field` refuses the northern blocks by the outlier rule or by the neighbour fill (guess in section 2; no code trace read).
- The other eight towns: strip numbers only, no pictures, no seam position. Strips near the scene edge (Ploiești y −600) have few points.
- The residual table uses the strip fits as reference; in the band y 100..300 the reference is itself mixed, so those 217 numbers are an upper bound.
- No build, no pytest, no e2e: no code changed. The two search windows (±5.75 m and ±8 m, ±12 m in the profile) are not the same as the pipeline search (±5 m); a true shift beyond 5 m is cut off in the pipeline: the −5.5 m strips are at the limit.
- One reader, one pass on the crops; the crops are 450 to 500 px wide, shown at about 1:1.

## 9. Pictures to look at (all under `/Volumes/geana/NAS-devbox/3d-cities/work/step-55/`)

- `map_timisoara_100.png`: best north shift (top) and east shift (bottom) in 100 m cells; the colour change from red to blue is the step.
- `two_timisoara.png`: which of the two shifts fits each 50 m cell, y 0..400; the line wobbles between y 130 and 280.
- `bld_timisoara.png`: the same for each footprint.
- `crop_timisoara_x250_700_y100_300.png`, `crop_timisoara_x250_700_y250_450.png` (and four more `crop_*`): photo on both sides of the line; no seam visible.
