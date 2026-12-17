# Report 47: aerial crowns, the checks that brief 46 left open

One reader, one pass. Judgements are by eye on the pinned orthophoto (0.5 m pixels, 40 m squares, 256 px per tile). One person judged each tile once. Many tiles are dark: "shadow" and "tree" are hard to tell apart there. "Unclear" is kept as its own class. Expect an error of 10 points on each share.

Rows: `docs/calibration/aerial-crown-audit.csv` (293 rows: town, x, y, r, question, verdict, filter status, index, texture, disc share in footprint, sheet). Sheets (read every one that is cited): `/Volumes/geana/NAS-devbox/3d-cities/work/crowns-47/` (`q1-oradea-00..03.png`, `q1-brasov-00..03.png`, `q2-{cluj,brasov,sibiu}-00..01.png`, `q3-brasov-00.png`, `q4-hall.png`, `q4-sibiu-threshold.png`). Scripts: `scripts/crowns47/` (dump, filters re-run, sheets, Q4), `viewer/scripts/frame47.mjs`.

Method: `scripts/crowns47/dump_inputs.py` runs the build up to the aerial step and saves its inputs. `lib.py` runs the filters of `aerial_green.extract` again. The counts match report 46 exactly (Oradea 714 kept, 79 roof, 3 zone; Brașov 9241, 671, 16; Cluj 3829, 104, 49; Sibiu 700, 15, 1). No change in `pipeline/pipeline/`.

## 1. Roof test: false removals

Verdicts on the removed crowns (Oradea all 79; Brașov random 80, seed 47, of 671):

| Verdict | Oradea | Brașov |
|---|---|---|
| tree | 20 (25 %) | 18 (22 %) |
| shadow (removal right) | 46 (58 %) | 37 (46 %) |
| roof (removal right) | 0 | 8 (10 %) |
| lawn or bush | 4 (5 %) | 9 (11 %) |
| unclear | 9 (11 %) | 8 (10 %) |

- Share of real trees lost: about a quarter of the removed crowns are trees. Oradea: 20 of 734 real crowns (2.7 %). Brașov: about 150 of 9400 (1.6 %; range 1.0 to 2.3 % from the sample size). If all lawn, bush and unclear count as trees, the upper bound is 4.5 % (Oradea) and 3 % (Brașov).
- The test mostly removes building shadows (courtyards and street canyons in Oradea) that the index sees as weak green. This is a wanted effect. The lost trees are dark crowns in shade, in courtyards and in the forest edge on Tâmpa.
- Oradea has no roof verdict at all: the 9.9 % are shadows, not flat grey roofs.

Proposal: keep 0.13 / 9.0. A looser pair removes more trees. The loss is 2 % of the crowns and the false crowns are gone.

## 2. Crowns at eaves

Kept crowns with more than 20 % of the disc inside a footprint (unbuffered): Cluj 137 of 3829 (3.6 %), Brașov 198 of 9241 (2.1 %), Sibiu 33 of 700 (4.7 %). Judged: 40, 40, all 33.

| Verdict | Cluj | Brașov | Sibiu |
|---|---|---|---|
| tree beside the building | 19 (48 %) | 16 (40 %) | 15 (45 %) |
| tree over the roof (overhang) | 5 (12 %) | 10 (25 %) | 1 (3 %) |
| false crown (roof or shadow) | 8 (20 %) | 3 (8 %) | 7 (21 %) |
| unclear | 8 (20 %) | 11 (28 %) | 10 (30 %) |

- Scaled: about 27 (Cluj), 15 (Brașov) and 7 (Sibiu) false crowns. Together under 0.7 % of all kept crowns. At most 3 in 10 of the crowns near an eave are false.
- The share of the disc inside the footprint does not separate them (no crown has more than 60 %, because the centre must be outside the footprint grown by 0.5 m). Disc share 20 to 40 %: 14 false of 103 judged; 40 to 60 %: 4 of 10.
- In Brașov and Sibiu many footprints sit under trees or around courtyards. A crown over the footprint is mostly a real tree.

Proposal: keep. A rule on the overlap would remove mostly real trees. Cost of a cut at 40 %: about 4 false crowns for each 6 real or unclear ones in this sample (n = 10; too small to tune).

## 3. Brașov pitch window (170, -370)

19 crowns lost in the 140 m window (all roof or zone rule): shadow 12, lawn (on the pale pitch) 2, unclear 4, tree 1 (`q3-brasov-00.png`, tile 6). So 15 of 19 are correct removals and 1 to 5 are trees. Report 46 said "three small ones may be real": by eye one is a tree and four are unclear.

Proposal: keep.

## 4. Sibiu hall patch

The patch is two yard-green components on the upper part of the dark hall roof, at (224.0, -190.5) 28 m2 and (234.4, -194.9) 48 m2 (`q4-hall.png`; the hall is not in OSM).
- Index mean 0.155 and 0.142 (10th to 90th percentile 0.10 to 0.21). Texture mean 12.2 and 14.1 (6.7 to 19.9).
- The current test is index below 0.13 and texture below 9: both values are above it. By eye the patch is the edge of the tree crowns above the roof ridge, with their shadow: leaf texture, so the test cannot cut it.
- A pair that removes both: index below 0.16 and texture below 14 (the lowest pair that I found on the grid). Cost in Sibiu: green 36 618 to 32 170 m2 (-12 %), crowns 700 to 615 (-85, -12 %). Index below 0.18 and texture below 14: -19 % green, -159 crowns. `q4-sibiu-threshold.png`: red = removed yard (yard edges next to buildings and park crowns), green rings = kept crowns, red rings = removed crowns. Both costs are above the 5 % limit of brief 46 for 77 m2 of benefit.

Proposal: keep. Accept the patch (77 m2). If an OSM footprint of the hall appears, the building mask removes it.

## 5. Frame time

Machine: Apple M1 Pro, 8 cores, 32 GB, headless Chromium with software GL (SwiftShader), 1280 x 800. Headless numbers are not phone numbers and not GPU numbers. Load: no `pipeline build` or `pytest` ran (checked with `ps`), but the system load average was 9 to 15 (other apps and sessions, not mine). Method: `viewer/scripts/frame47.mjs`. The viewer renders on demand, so the script turns the camera by 0.5 degree in each animation frame for 5 s after `tilesIdle` and settle; the delta between two animation frames is the frame time. Views: default `b=30&p=50&z=1&c=0,0`; street `b=30&p=25&z=6&c=-60,20` (old town, tilt 25, zoom 6). "No trees" = Brașov built with `aerial.trees: false` (`yard_green` on), served through a route.

Median / 95th percentile in ms (the display ticks at 16.7 ms, so values are multiples of it). Batch A (2 runs), batch B (3 runs):

| View | Release | A run 0 | A run 1 | B run 0 | B run 1 | B run 2 |
|---|---|---|---|---|---|---|
| default | current | 83 / 117 | 83 / 100 | 83 / 100 | 83 / 100 | 117 / 150 |
| default | no trees | 83 / 100 | 83 / 100 | 133 / 267 | 83 / 100 | 183 / 250 |
| street | current | 100 / 133 | 100 / 117 | 117 / 183 | 100 / 133 | 133 / 283 |
| street | no trees | 83 / 133 | 83 / 100 | 83 / 117 | 100 / 150 | 100 / 117 |

Draw calls: 104 and 34 (current), 102 and 33 (no trees). Result: no measurable difference. In the quiet runs both are 83 ms (default). In the street view the current release is 0 to 33 ms slower in 4 of 5 runs, which is one or two display ticks and within the noise of the load. The two builds differ by far less than the run-to-run noise. A GPU would not show the cost better: software GL is limited by pixels, the instance cost is vertices. The script's triangle count (`sceneTriangles`) does not count instances, so it is no measure of the instance load (about 19 000 x 14 triangles in view at most).

Proposal: keep. Not a phone measurement: a phone test is still open.

## 6. Timișoara e2e

`PROD=1 TOWN=timisoara`, a copy of `e2e.mjs` that prints the time since the previous check, one run (`e2e-timisoara.log`). Total 209 s, 106 checks, all pass. One step takes 120.2 s: section 4, the missing town `#t=nu-exista`. `openView` waits 120 s for `window.__town`, which a missing town never sets, then the fallback runs. All other checks take 0.0 to 4.5 s each (sum 89 s). Cluj, same script: total 201 s, 88 checks, the same 120.2 s step.

So no step is slow for Timișoara. The 120 s wait is in every town and is a fixed timeout, not a defect of this town. I did not reproduce the "several minutes longer": probably a slower machine on 2026-12-17 (other builds). Not verified.

Proposal: change section 4 of `e2e.mjs` to wait for `#message:not([hidden])` and not through `openView` (saves 2 minutes in every run). I did not change it (outside the brief's folders).

## Not checked

- Judgement by one person, once, at 256 px a tile; no second reader. Brașov Q1 is a sample of 80 of 671.
- Timișoara crowns (121 roof removals) not judged. Cluj and Sibiu roof removals not judged (Cluj 104, Sibiu 15).
- Q2 only counts overlap with OSM footprints, not with EUBUCCO-only buildings.
- No phone or GPU frame time; no street-level view with selection; two views only.
- Q4: only the Sibiu hall; the grid of thresholds is coarse.
- The e2e Timișoara slowness of 2026-12-17 itself.

## Proposals

1. Roof test: keep (loss of real trees 1.6 to 2.7 %).
2. Eaves: keep.
3. Pitch: keep.
4. Sibiu hall patch: keep (the cheapest pair costs 12 % of green and 12 % of crowns).
5. Frame time: keep; measure on a phone later.
6. e2e: replace the 120 s wait for the missing town.
