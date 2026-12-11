# Report 19: independent height checks

Branch `worktree-agent-aa9868b00f8fb6e16`, base `3eccf5b`. Measurement only. No change to pipeline, specs, towns, backlog or log.
Scripts: `scripts/check_landmark_scans.py` (`measure`, `sample`), `scripts/check_urban_atlas.py`, `scripts/ua_overlay.py`, `scripts/scan_views.py`, `scripts/scan_heightmap.py`.
Evidence: `docs/evidence/landmark-scan-check.json`, `docs/evidence/urban-atlas-check.json`.
Plots (work folder, not in git): `/Volumes/geana/NAS-devbox/3d-cities/work/checks-19/plots/`.

## Done

- Task A: all ten scans loaded (geometry only, 3 M area-weighted points each), fitted to the OSM outline, measured.
- Task B: raster compared with the release heights of the three towns.
- Release files used (copied to `work/checks-19/rel/`): Brașov manifest `e054c3a5...63a4` (built 2026-12-11T20:26:57Z), buildings `cd033dd9...ab2d`; Sibiu manifest `50085d27...dfd75`, buildings `3533eed9...0663`; Oradea manifest `7f857e74...d0ab`, buildings `fbf6f5e9...a092a`. Full hashes are in the Task B JSON.

## Task A: landmark scans

### How the fit works, and how good it is

Y is up. Plan = (x, -z), a proper rotation (never mirrored; the Black Church tower lands at v<0 as in `landmarks.yaml`). Two fits bracket the scale: a chamfer fit of wall points in a low slice (the OSM outline traces roofs or walls, so this tends to give a larger scale) and an IoU fit of the filled plan silhouette (includes eaves, neighbours and apron, so it gives a smaller scale). Height `h` = scale x (y - ground). Ground = 5th percentile of up-facing faces 0.5 to 4 m outside the outline (comparable to `z_base`), except Turnul Negru (foot of the shaft, y 0.0, tower stands on rock) and Turnul Alb (foot of the front wall, y -6.2).

| Scan | Scale used | Range | Fit quality |
|---|---|---|---|
| Casa Sfatului | 1.013 | 0.979 - 1.046 | good; 73 % of wall points within 1 m of outline |
| Biserica Neagră | 10.2 | 10.0 - 10.35 | good on walls; scale anchored by 65 m top |
| Sf. Nicolae | 0.888 | 0.876 - 0.90 | good (69 % within 1 m) |
| Poarta Ecaterinei | 0.94 | 0.90 - 0.98 | good (80 % within 1 m) |
| Adormirea | 0.985 | 0.935 - 1.035 | fair (71 %) |
| Petru și Pavel | 0.715 | 0.635 - 0.795 | wide bracket; indicative |
| Turnul Negru | 0.92 | 0.88 - 0.96 | shaft fits (88 %); scale from shaft width, not area |
| Poarta Șchei | 1.04 | 0.95 - 1.10 | weak (27 %); scale from main block length |
| Turnul Alb | 1.0 | 0.85 - 1.10 | area fits fail; OSM shape is 8.9 m deep, scan about 12 units. Placed by hand on the flat side (16.05 m) and the 19.2 m published width |
| Bastionul | 1.082 | 1.05 - 1.15 | silhouette IoU 0.92 on the roof ring; wall fit failed |

Scale checks against published values: Black Church top 64.45 m vs 65 m (-0.9 %); Casa Sfatului tower cornice 38.85 vs 39.5. Scale is a fit, not a measurement, for Alb, Șchei, Petru și Pavel, Negru and the bastion. Treat their values as indicative.

### Landmark table (scan value, spec value, difference, scale uncertainty; metres)

The eave value is the mean upper envelope 0.3 to 0.8 m inside each wall line. On a steep roof this reads about 0.5 to 1.5 m above the true eave. Count only eave differences larger than that.

| Landmark | Item | Scan | Spec | Diff | +/- scale |
|---|---|---|---|---|---|
| Casa Sfatului | top | 48.65 | 58.0 | -9.35 | 1.6 |
| | tower cornice T1 | 38.85 | 39.5 | -0.65 | 1.3 |
| | main eave | 11.26 | 9.0 | +2.26 | 0.4 |
| | main ridge | 20.64 | 21.0 | -0.36 | 0.7 |
| | wing ridge | 15.29 | 14.1 | +1.19 | 0.5 |
| Biserica Neagră | top | 64.45 | 65.0 | -0.55 | 1.3 |
| | nave eave | 23.48 | 21.0 | +2.48 | 0.5 |
| | nave ridge | 40.04 | 42.0 | -1.96 | 0.8 |
| | choir ridge | 35.75 | 38.0 | -2.25 | 0.7 |
| Turnul Alb | top | 20.19 | 17.0 | +3.19 | 3.0 |
| | front wall top | 15.90 | 16.0 | -0.10 | 2.4 |
| Turnul Negru | apex | 16.61 | 13.9 | +2.71 | 0.7 |
| | shaft top | 14.30 | 12.6 | +1.70 | 0.6 |
| Poarta Ecaterinei | top | 27.49 | 25.0 | +2.49 | 1.2 |
| | main eave | 11.35 | 10.7 | +0.65 | 0.5 |
| | turret top | 19.14 | 18.4 | +0.74 | 0.8 |
| | main apex | 27.43 | 22.2 | +5.23 | 1.2 (box may include the spike; not reliable) |
| Bastionul | top (tower) | 27.45 | 23.0 | +4.45 | 1.7 |
| Sf. Nicolae | top | 47.86 | 46.5 | +1.36 | 0.7 |
| | nave eave | 11.40 | 8.0 | +3.40 | 0.2 |
| | nave ridge | 18.35 | 15.5 | +2.85 | 0.3 |
| | west tower top | 35.33 | 31.2 | +4.13 | 0.5 |
| | apse tower apex | 32.43 | 22.0 | +10.43 | box likely holds the nearby tall tower; not reliable |
| Poarta Șchei | top | 12.85 | 12.0 | +0.85 | 1.1 |
| | eave | 12.59 | 9.4 | +3.19 | 1.1 |
| Petru și Pavel | top | 36.22 | 39.8 | -3.58 | 4.1 |
| | nave eave / ridge | 12.59 / 22.86 | 13.0 / 24.0 | -0.41 / -1.14 | 1.4 / 2.6 |
| | choir ridge | 18.95 | 19.8 | -0.85 | 2.1 |
| Adormirea | top | 35.49 | 33.6 | +1.89 | 1.8 |
| | nave eave / ridge | 10.89 / 14.92 | 6.8 / 13.9 | +4.09 / +1.02 | 0.6 / 0.8 |
| | tower body / dome | 18.35 / 24.65 | 17.1 / 26.9 | +1.25 / -2.25 | 0.9 / 1.3 |

Reading:
- Casa Sfatului top: the scan reaches only 48.65 m, spec 58 m. The 58 m is a published value; the scan top may be cut (lantern spire missing or thin, so few points). The tower cornice agrees. Do not lower the 58 m on this evidence.
- Spec ridges are 0.4 to 2.3 m above the scan in the two big churches; scan ridge is higher in Sf. Nicolae (+2.9). Eaves read higher in five scans. Part of this is the 0.3 to 0.8 m inside-edge bias above.
- Part 3 values (Petru și Pavel, Adormirea) came from the same scans in brief 17. This is not an independent check. Agreement within the bracket is the only claim.
- Tower plan positions: Black Church tower at the spec position (the top_at anchor was used to choose among 180 degree solutions, so this is not independent). Others: see bastion.

### Bastion towers (frame u, v of the bastion outline; fit 0.92 IoU, s 1.082)

| Tower | Scan apex (u, v) | Plan region (u, v) | Height above local ground | Spec position |
|---|---|---|---|---|
| Tall, W/SW arc | (-20.9, -2.7) | u -23.8 to -16.3, v -8.3 to 2.7 | 19.8 | S tower corner (-16.22, -10.78) |
| E | (16.6, -9.7) | u 14.0 to 19.0, v -10.8 to -7.0 | 17.9 | u 13.56 to 18.66, v -17.43 to -12.43 |
| N | (15.6, 19.8), corner area u 14 to 19, v 15.5 to 19 | corner at (16.8, 17.6) | 15.4 | u 11.76 to 19, v 11.66 to 18.84 |

The tall tower sits about 8 m west and 5 m north of the spec S tower. The E tower sits about 5 m north of the spec E tower. N agrees within about 1 to 2 m. Uncertainty of position: about 1.5 m (fit) plus 4 m median wall-to-outline distance on the arc (the bastion fit is the weakest of the ten; the arc and straight sides match, the south side does not match the OSM edge). Ring wall top along the outline: 17 to 19 m above the lowest ground, 10 to 12 m above local ground on the N and E sides (13 m spec eave), 22.4 m above the lowest ground on the S side where the ground falls away. See `docs/evidence/landmark-scan-check.json` key `bastion.ring_top_along_outline`.

Plots: `plots/scan-bastion-towers.png`, `plots/scan-sheet-bastionul_tesatorilor.png`.

### Wall stubs near the bastion and Turnul Alb

Not measured. The clouds contain the neighbouring wall pieces, but I did not separate them from terrain and neighbours with a method I trust. Open item.

### Proposed YAML (indicative; do not apply without review)

Apply only the items with a difference above the scale uncertainty and a clean measurement:

```yaml
# Biserica Neagră: keep top 65. Candidates after a visual check of the roof sections:
#   nave eave  21 -> 22.5 (scan 23.5 includes the slope bias)
#   nave ridge 42 -> 40.0 ; choir ridge 38 -> 35.8
# Turnul Negru: apex 13.9 -> 16.0 ; shaft top 12.6 -> 14.0 (ground = foot of the shaft)
# Poarta Ecaterinei: top 25.0 -> 26.5 ; main eave unchanged (10.7)
# Sf. Nicolae: nave ridge 15.5 -> 17.8 ; west tower top 31.2 -> 34.0 ; clock tower top 46.5 -> 47.5
# Bastion: tall tower centre (-20.9, -2.7) in the bastion frame; E tower centre (16.6, -9.7); N tower unchanged
# Casa Sfatului, Turnul Alb, Șchei, Petru și Pavel, Adormirea: no change
```

These are about half of the raw difference where the eave bias applies. The bracket on Negru, Alb, Șchei and the bastion is wide. A reviewer should look at the screenshots before any change.

## Task B: Urban Atlas Building Block Height 2021

### What a pixel means (documentation in the zip)

The metadata says the layer is a normalised DSM (DSM minus a filtered DTM), "clipped based on UA 2021 building blocks". The DSM comes from satellite stereo and the metadata says "Not yet validated". Values are uint16, integer metres, minimum 3, nodata 65535, EPSG:3035, 10 m pixels. The zip gives no accuracy figure for 2021. The 2012 product states 3 m vertical accuracy. The metadata does not say how a pixel mixes roof, courtyard and street, and it does not say that the heights are roof ridge or mean surface.

### Method

- Footprints: OSM buildings plus orphan building:part ways, from the release (same IDs as `buildings.json`).
- Pixel rule: at least 50 % of the pixel inside the footprint, valid value, at least 3 such pixels. This keeps buildings above about 200 m^2.
- Statistic: median of the valid pixels (robust to mixed edge pixels). Check on Sibiu osm_height (n=50): median -2.15 (MAD 3.5), p75 -0.5, max +0.5, mean -2.16. Median is primary. p75 is less biased and is in the JSON.
- Registration check: best shift of footprints against valid pixels is 0 m (Brașov, Oradea) and 10 m south (Sibiu). Alignment is fine.
- Coverage: Brașov 607 of 5710 buildings, Sibiu 339 of 1077, Oradea 245 of 539. Brașov is sparse because the old town has small buildings and the raster is 3 % valid there. These results do not describe the small buildings.

### Tables (raster median minus our `height_m`, metres)

Brașov

| Method | n | Median diff | Median abs diff | p90 abs diff |
|---|---|---|---|---|
| eubucco_estimate | 523 | -8.8 | 8.8 | 12.3 |
| osm_levels | 79 | -5.0 | 5.0 | 14.2 |
| default | 3 | -2.7 | n/a | n/a |
| osm_height | 2 | -2.1 | n/a | n/a |
| all | 607 | -8.2 | 8.2 | 12.3 |

Sibiu

| Method | n | Median diff | Median abs diff | p90 abs diff |
|---|---|---|---|---|
| eubucco_estimate | 82 | -5.55 | 5.6 | 8.85 |
| osm_height | 50 | -2.15 | 3.5 | 11.15 |
| osm_levels | 202 | +4.0 | 4.0 | 7.0 |
| default | 5 | -2.4 | n/a | n/a |
| all | 339 | +2.0 | 4.0 | 7.84 |

Oradea

| Method | n | Median diff | Median abs diff | p90 abs diff |
|---|---|---|---|---|
| default | 157 | -11.0 | 11.0 | 15.2 |
| eubucco_area | 26 | -15.9 | 15.9 | 27.05 |
| eubucco_estimate | 61 | -16.4 | 16.4 | 28.9 |
| osm_levels | 1 | -1.0 | n/a | n/a |
| all | 245 | -13.0 | 13.0 | 21.4 |

Size classes (200-400, 400-800, 800+ m^2), eubucco_estimate: Brașov -7.8 / -9.7 / -9.35; Sibiu -4.9 / -6.3 / -6.5; Oradea -10.4 / -11.55 / -23.2. Full tables are in `by_size` and `by_method_size` in the JSON.

### Plain answers

- EUBUCCO bias: EUBUCCO is higher than the raster by 5.5 m (Sibiu), 8.8 m (Brașov), 16.4 m (Oradea). The raster is itself compressed and low (median 5 to 6 m in Brașov and Oradea). In Sibiu, where mapped heights exist, the raster reads 2.2 m below them. So the raster explains part of the gap: a bias of the raster, not only of EUBUCCO. Remaining evidence says EUBUCCO is high in Sibiu by roughly 3 to 4 m (inference, from the difference between the 5.5 and 2.2 values). In Oradea the raster median is the same as in Brașov while EUBUCCO is 9 m higher: EUBUCCO is probably high there. This is an inference, not proof. Rank correlation of EUBUCCO with the raster is low (0.18 Brașov, 0.44 Sibiu, 0.14 Oradea); with footprint area it is 0.65, 0.76, 0.91. EUBUCCO acts mostly as a function of area.
- Default height: it is not worse than the raster in the sense that the raster does not beat it. In Oradea the raster has no skill against EUBUCCO (rho 0.14), and the default (8, 11.4 or 19 m) is 11 m above the raster there, the same direction as EUBUCCO. The raster cannot say the default is wrong. Only 157 of the 331 Oradea default buildings have enough pixels.
- Ridge versus eave: the raster cannot settle it. Pitched buildings, median raster minus ridge / eave / mid: Brașov -8.7 / -2.2 / -5.5 (n=507); Sibiu mapped -3.5 / +3.0 / -0.4 (n=30); Oradea -14.6 / -3.7 / -9.2 (n=27). In Sibiu, the only roughly calibrated set, the raster is close to mid-roof. A per-town offset is larger than the ridge-eave gap.
- Independence: the documentation does not say what inputs the raster shares with EUBUCCO. Both rest on satellite data, so shared inputs are possible. Treat agreement as weak evidence and disagreement as informative about at least one source.

### Oradea default rule

Rule proposed: height = -25.76 + 7.385 x ln(footprint area m^2), clipped to 6 to 30 m, for the 331 default buildings. For the median area 297 m^2 it gives 16.3 m (p10 to p90: 8.3 to 23.3 m), against the current 8, 11.4 or 19 m. Measured error is agreement with one-to-one EUBUCCO matches, leave-one-out, n=153: median abs error 2.23 m, p90 5.96 m. A constant (median) rule gives 6.15 / 17.9. Raster rules give no gain (n=87: constant 5.7, raster-linear 5.9 to 6.75, log-area plus raster 2.14 to 2.17). Limits: the error is against EUBUCCO, which is itself an area function and probably high in Oradea (see above). The rule copies EUBUCCO bias. If EUBUCCO is 10 m high in Oradea, the rule is too. Do not read the 2.2 m as a height error.

Same fit in other towns (leave-one-out MAD 0.98 Brașov, 1.34 Sibiu), so the area dependence is general.

### What the comparisons can and cannot show

They show relative levels between two estimates and the direction of disagreement. They do not show true heights. Neither source is ground truth. The raster is a stereo DSM, not validated, 10 m, and only buildings above about 200 m^2 qualify.

## Hard

- No scale or orientation in the scans. Area fits fail for Alb, Șchei, Negru, Petru și Pavel and the bastion because of rock, neighbours, trees, eaves and OSM shape differences.
- Mirrored fits of near-symmetric outlines; proper rotations only.
- `uv run` reinstalled the editable `pipeline` into the shared venv; the `.pth` now points at another worktree (`agent-a5b59ab640b198b41`). I never ran `uv add`, `uv remove` or `uv lock`. After that I used the venv python directly with `-I` and put my worktree `pipeline` on `sys.path`. The owner may need to run `uv sync` in the main checkout.
- Sibiu footprints include orphan building:part ways (230 refs).

## Decided

- Scale = middle of the bracket, or an anchor from a published dimension where one exists (reason: the area fits are biased in opposite directions).
- Median as the raster statistic (reason: pixels mix roof, courtyard, street).
- 3-pixel minimum with 50 % coverage (reason: edge pixels mix surfaces).
- Eave read 0.3 to 0.8 m inside the wall line. Alternative (at the wall line) picks up the ground and parapet.
- No change to YAML; the fragment is a proposal.

## Measured

Everything in the tables, the fit errors, the registration shift, and the leave-one-out errors.

## Assumed

- Scan unit scale from the fits (not from the metadata).
- Ground = 5th percentile of terrain near the outline is comparable to `z_base`.
- The spec dimensions used as anchors are correct.
- Boxes for towers come from the spec; two boxes (Sf. Nicolae apse, Ecaterinei apex) probably hold other structures.

## Open

- Wall stubs (height, thickness) near the bastion and Turnul Alb not measured.
- Bastion S side does not fit the OSM edge; the OSM bastion outline may be wrong there.
- Casa Sfatului scan top (48.65 m) vs 58 m: check whether the lantern is in the scan.
- Overlays not viewed after the last run for Schei, Ecaterinei and Negru-final beyond the sheets listed in the plots folder.
- A third height source (GLO-30 minus GEDTM30) was judged too coarse and not used.
