# Report 21: height evidence

Brief `docs/briefs/21-height-evidence.md`. Evidence only. No change to pipeline, specs, towns, backlog or log. Nothing pushed.
Scripts: `scripts/he21_{common,osm,globfp,table,compare,floors,rule,sheet}.py`, `scripts/fit_calibration.py`.
Evidence JSON: `docs/evidence/{height-three-way,floor-count-check,height-bias-rule}.json`.
Calibration: `docs/calibration/brasov-floor-counts.csv`, `docs/calibration/README.md`.
Plots (work folder, not in git): `/Volumes/geana/NAS-devbox/3d-cities/work/evidence-21/plots/` (`three-way-<town>.png`, `height-vs-area-<town>.png`, `floors-<town>.png`, `rule.png`).
Run the scripts with the venv Python and `-I` (no `uv run`, see Hard). Order: `he21_osm`, `he21_globfp`, `he21_table`, `he21_compare`, `he21_floors`, `he21_rule`, `he21_sheet`.

## Done

1. **3D-GloBFP downloaded and cropped.** URL `https://zenodo.org/records/11391077/files/Portugal_Romania_San_Marino.rar`. Size 1,470,544,135 bytes (equals the Zenodo record). sha256 `439f05571cadae8d6b4dd7bbac465a2eca236e86e9cc9af8c80009df946b1115`. md5 equals the Zenodo checksum. Licence CC BY 4.0. Credit: Che et al. 2024, ESSD 16, 5357 (doi 10.5194/essd-16-5357-2024). Folder and README: `/Volumes/geana/NAS-devbox/3d-cities/sources/3d-globfp/`. Romania has 12,319,625 polygons with two fields, `FID` and `Height`. Four 10 km windows cropped (Brașov 20,649 polygons, Sibiu 30,212, Oradea 39,507, Sighișoara 9,973).
2. **Three-way comparison** for the four towns (Sighișoara has no Urban Atlas raster, so two-way only).
3. **OSM floor counts** against EUBUCCO, four 10 km windows, with a tag-quality check and a circularity check (important, see below).
4. **Conclusion and rule test.** No rule meets the "two sources agree" bar. One weak candidate is listed. Nothing is applied.
5. **Calibration sheet** (40 buildings), README (Simplified Technical English), `fit_calibration.py` with a passing `--selftest` on a synthetic filled sheet. Three viewer links tested against `http://localhost:5173/` in headless Chromium: `s=way/272883913` selects fid 4873, `way/272859781` selects 1452, `way/271442383` selects 621. Each shows the building panel, no console error.

## What 3D-GloBFP measures, and is it independent of EUBUCCO

Source: the paper (ESSD 16, 5357) and the Zenodo record. The shapefile itself has no metadata.

- Height per building polygon, target year 2020 (inputs mostly 2020, gaps from 2019 and 2021).
- The paper does not say whether height is ridge, eave or mean. Its reference heights come from mixed sources (Microsoft, Baidu, EMU, the ONEGEO map that includes OSM). The datum is probably mixed.
- Method: XGBoost on 114 per-building features. Inputs: Sentinel-1 (VV, VH), Sentinel-2 (bands 2, 3, 4, 8), SRTM and ALOS DSM, PALSAR, WorldPop, VIIRS night lights, plus five footprint shape metrics. The paper does not mention ICESat-2 or Landsat as inputs.
- Accuracy: R2 for Europe 0.66, lowest of all regions. RMSE by region 1.92 to 14.60 m (the Europe figure is not in the text I could read). The paper states "an overestimation of low-rise buildings in Europe". It does not mention Romania or EUBUCCO.
- Footprints in the Romania file are not our OSM outlines. Inside the 10 km windows the median ratio between the GloBFP polygon and the OSM outline that it covers is 1.2 to 1.8, and 25 % of the outlines sit in a polygon at least 2 to 4 times larger (merged neighbours). Source of the footprints: not stated for Europe.
- **Independence.** The inputs differ (GloBFP: satellite imagery and DSM. EUBUCCO: footprint and context model, trained on government height data; I could not read the EUBUCCO model page, 404, so its feature list is not verified here). So the two are mostly independent in inputs. Not fully: both may use OSM-derived reference heights. In the floor sample the errors of the two correlate at rho 0.17 to 0.40 (both follow true height, so some correlation is expected). I treat GloBFP as a weakly independent opinion.

## Three-way comparison

Match rules. OSM outline to EUBUCCO: the pipeline rule (IoU >= 0.65, unique both ways, closed ways). OSM outline to GloBFP: IoU >= 0.5, unique both ways (GloBFP footprints differ more, so 0.65 leaves 1,093 of 26,608 in Brașov). OSM outline to Urban Atlas: brief 19 rule (median of pixels with >= 50 % cover, >= 3 pixels, outline >= 120 m2; raster 10 m, uint16, "not yet validated"). Difference = second minus first, metres. Sample: EUBUCCO height_source `estimated` rows of the 10 km window (n is the number of pairs). The pairs have different n, so the rows are not on the same buildings. The "same buildings" rows are in the JSON (`three_way_same_buildings`).

| Town | Pair (first to second) | n | Median diff | Median abs | p90 abs | Rank corr | rho first vs area | rho second vs area |
|---|---|---|---|---|---|---|---|---|
| Brașov | EUBUCCO to GloBFP | 2,993 | +1.96 | 3.53 | 17.5 | 0.67 | 0.53 | 0.48 |
| | EUBUCCO to Urban Atlas | 3,781 | -4.80 | 5.40 | 10.9 | 0.36 | 0.08 | 0.08 |
| | GloBFP to Urban Atlas | 1,658 | -8.39 | 8.55 | 26.4 | 0.41 | 0.09 | -0.01 |
| Sibiu | EUBUCCO to GloBFP | 9,962 | +2.23 | 2.98 | 9.5 | 0.52 | 0.80 | 0.44 |
| | EUBUCCO to Urban Atlas | 2,932 | -1.40 | 3.00 | 7.4 | 0.49 | 0.32 | 0.23 |
| | GloBFP to Urban Atlas | 1,543 | -5.74 | 6.25 | 19.4 | 0.49 | 0.22 | 0.30 |
| Oradea | EUBUCCO to GloBFP | 7,152 | -0.49 | 2.71 | 8.6 | 0.61 | 0.95 | 0.57 |
| | EUBUCCO to Urban Atlas | 3,014 | -8.80 | 9.10 | 17.8 | 0.20 | 0.85 | 0.09 |
| | GloBFP to Urban Atlas | 1,774 | -8.46 | 8.57 | 21.6 | 0.30 | 0.23 | 0.29 |
| Sighișoara | EUBUCCO to GloBFP | 2,110 | -1.68 | 2.29 | 4.7 | 0.61 | 0.77 | 0.53 |

"Our `height_m`" in the scene (release buildings, by method) is in the JSON under `scene`. For the scene it is the same picture with small n (Brașov 352 pairs with GloBFP, Sibiu 88, Oradea 68, Sighișoara 689; the old centre has small buildings and merged GloBFP polygons). By method (Brașov, `eubucco_estimate`): GloBFP minus ours +1.78 (n=300); Urban Atlas minus ours -8.7 (n=505). `osm_levels` buildings: Urban Atlas minus ours -5.0 (Brașov, n=75), +4.0 (Sibiu, n=161): the sign flips by town.

Sensitivity of EUBUCCO to GloBFP to the match rule (Brașov, median diff): IoU 0.65 +2.67 (n=1,020); IoU 0.5 +1.96; containing polygon with area ratio 0.67 to 1.5 +0.41 (n=7,026). The sign holds, the size moves by 2 m.

What the comparisons show. 
- EUBUCCO and GloBFP agree on level to about 2 m median in all four towns. Their spread is large (p90 abs 5 to 17 m).
- Urban Atlas reads low in every town, but by a different amount in each (-1.4, -4.8, -8.8 m against EUBUCCO). Against the OSM floor sample it reads -3.0 (Brașov), +4.0 (Sibiu), +1.0 (Oradea) m. A reference that moves by 7 m between towns is not usable as a calibration. It is also missing for buildings under about 120 m2 and for Sighișoara.
- **EUBUCCO follows footprint area much more than the other sources.** Rank correlation of height with area, EUBUCCO / GloBFP: Brașov 0.53 / 0.48, Sibiu 0.80 / 0.44, Oradea 0.95 / 0.57. In Oradea EUBUCCO is almost a function of area. This agrees with brief 19.
- What they cannot show: true height. No source here is ground truth. GloBFP matches only buildings with a footprint close to ours (an isolated-building bias).

By footprint class (GloBFP minus EUBUCCO, median, Brașov): <200 m2 -1; 200 to 400 +0.8; >=400 +4.1 to +4.5. Sibiu: +1.8 to +5.3. Oradea: about 0, then -5.3 at >=800 m2. By EUBUCCO height (Brașov): <9 m about -0.6; 12 to 16 m +4.4; >=16 m +4.1. Sibiu >=16 m +7.4. Oradea >=16 m -3.2.

## OSM floor counts against EUBUCCO

Sample: closed OSM ways in the 10 km window with `building:levels` 1..40 and a one-to-one EUBUCCO match, EUBUCCO `height_source` = `estimated`. n: Brașov 1,946 (of 26,608 building ways, 7 %), Sibiu 1,616, Oradea 1,211, Sighișoara 27. Rows with EUBUCCO height_source `osm` (96, 86, 102, 0) are apart: they copy an OSM `height` tag. `roof:levels` is used on 14 % (Brașov), 45 % (Sibiu), 1 % (Oradea) of the sample but not in the formula. Model: EUBUCCO height minus (levels x L + A). Positive = EUBUCCO higher than the floors.

Median difference (m), median absolute in brackets:

| Town (n) | L=2.8 A=0 | L=3.0 A=0 | L=3.0 A=1.5 | L=3.0 A=3.0 | L=3.2 A=3.0 |
|---|---|---|---|---|---|
| Brașov (1,946) | +2.9 (3.0) | +2.1 (2.3) | +0.6 (1.4) | -0.9 (1.4) | -1.8 (2.1) |
| Sibiu (1,616) | +4.9 (4.9) | +4.3 (4.4) | +2.8 (3.0) | +1.3 (2.0) | +0.9 (2.1) |
| Oradea (1,211) | +2.5 (3.1) | +1.7 (2.5) | +0.2 (1.7) | -1.3 (2.0) | -2.1 (2.7) |
| Sighișoara (27) | +3.3 | +2.9 | +1.4 | -0.1 | -0.5 |

Allowance A is the roof rise above the eave: 0 is a flat roof, 3 is the pipeline's top value. 3.0 m per level with A between 1.5 and 3 fits Brașov and Oradea best; Sibiu needs the full 3 m (45 % of its sample has `roof:levels`, so its roofs are high). The pipeline value (L=3, A=3 for pitched) is therefore within 1.3 m of EUBUCCO at the median in all three towns. All 9 combinations are in `floor-count-check.json`.

By level count (EUBUCCO median minus (3 x levels + 3), the pitched-roof case): Brașov 1 level +1.4 (n=186), 2 +0.9, 3 -0.2, 4 -0.9, 5 -1.5, 9 -3.7, 10 -4.3, 11 -7.0. Sibiu 1 level +2.3 (n=311), 2 +3.6, 3 +1.3, 4 -0.4, 5 +0.2, 10 -3.3, 11 -5.2. Oradea 1 level +1.7, 2 +1.3, 4 -1.1 (n=845), 7 -6.2, 8 -8.3, 9 -10.3, 10 -12.8, 11 -13.4. The pattern is the same in all three towns: high for 1 to 2 levels, near zero for 3 to 5, low for 8 to 11 (EUBUCCO height 19 to 30 m, no value above 30 m). This is regression to the mean.

By footprint (L=3, A=0): the error grows with area in Sibiu (+2.8 below 100 m2, +6.0 above 800 m2) and in Oradea (+0.9 for 100 to 200 m2, +9.45 above 800 m2). Brașov is flat (+1.7 to +3.0).

### The floor test is partly circular (found during the work)

EUBUCCO has its own `floors` field. For the floor sample, `floors_source` is `osm` in 96 % (Brașov), 98 % (Sibiu), 96 % (Oradea) of the rows, and `floors` equals the OSM `building:levels` in 99 % of those. The EUBUCCO `height` of such a building is tightly tied to that count: for 4 levels the p10 to p90 range is only 12.7 to 15.5 m (Brașov), and rank correlation of EUBUCCO height with levels is 0.91 (Brașov). So, for floor-tagged buildings, EUBUCCO heights are very probably conditioned on the OSM floor count (inference from the data; I could not read the model page to confirm). The comparison above therefore checks how EUBUCCO converts floors into metres. It does not validate EUBUCCO on the 93 % of buildings without a floor tag. It is not an independent test.

### Tag quality (judgement)

The PBF is stripped: user, uid and changeset are 0. "How many mappers" cannot be measured. Signals available: version, timestamp, value distribution.

- Brașov: usable. 382 distinct edit days, the busiest day holds 3.9 %, 3 % are version 1, the mode ("4") holds 26 %. Apartments median 5 levels, houses 1. Levels rise with area (rho 0.41). Looks like organic mapping. Selection bias: it is mostly blocks and "apartments" (60 %).
- Sibiu: usable with care. 22 % of the tags come from one edit day (a batch), the mode ("2") holds 30 %. Many tags have `roof:levels`, a sign of careful mappers.
- Oradea: weak. 70 % of the tags are "4" and 57 % come from one edit day (80 edit days in all). It looks like a mass edit or a default. Treat as unverified.
- Sighișoara: 27 tags. Unusable.
- Round values and defaults: no value is rounded in a suspicious way (level counts are integers by nature). `height` tags exist on under 1 % of the sample. Where both exist (Brașov, n=12) levels x 3 minus the tag is -0.3 m (consistent), in Sibiu (n=11) it is -10 m (not consistent). Too few to judge.
- The tags cover blocks. They say nothing on the low-rise old town houses, where the question is hardest.

### Floor sample against the other two sources

GloBFP minus (3 x levels), median, on the same buildings: Brașov +5.1 m (n=631), Sibiu +8.9 (572), Oradea +4.9 (311). EUBUCCO on the same buildings: +2.1, +4.5, +4.3 (L=3, A=0). Urban Atlas minus (3 x levels): -3.0 (n=940), +4.0 (651), +1.0 (675). GloBFP is far too high for 1 to 3 levels (median 12 to 15 m for one level in Sibiu). The paper says the same about Europe. GloBFP is not a good low-rise reference.

## Plain conclusion

1. **EUBUCCO is not shown to be too high overall.** GloBFP reads about 2 m higher than EUBUCCO in Brașov and Sibiu and about the same in Oradea and Sighișoara. The floor counts (partly circular, see above) put EUBUCCO within about 1.3 m of "3 m per level plus 3 m roof" at the median in all three towns. Only the unvalidated Urban Atlas raster says "too high", and its offset changes by 7 m between towns. The brief 19 worry rested on that raster alone. It is not confirmed.
2. **EUBUCCO is compressed.** It is higher than the floors for 1 to 2 levels (by 1 to 4 m) and lower for 8 to 11 levels (by 3 to 13 m). GloBFP agrees on the tall side in Brașov and Sibiu (EUBUCCO >= 14 m is 4 to 8 m below GloBFP), but not in Oradea. The floor evidence is circular for tagged buildings. So this is a likely pattern, not a proven one.
3. **Area dependence is real and sits in EUBUCCO.** Height vs footprint rank correlation: 0.53 (Brașov), 0.80 (Sibiu), 0.95 (Oradea), against 0.44 to 0.57 for GloBFP. In Oradea three sources agree on the direction for footprints >= 800 m2: EUBUCCO is above GloBFP by 5.3 m (n=685), above the floor counts by 8 m (n=94, weak tags) and above Urban Atlas by 14.9 m (raster biased low). In Brașov and Sibiu the large buildings are lower than GloBFP, not higher.
4. **Per town.** Brașov: level fine for 3 to 6 levels; probably low for tall blocks; unknown for untagged old-town houses. Sibiu: EUBUCCO 1 to 5 m above the floor counts in the low and mid range (A=0 to 1.5). Oradea: probably too high for large footprints, probably low for 8+ levels in the (weak) tags. Sighișoara: GloBFP reads 1.7 m below EUBUCCO (n=2,110), floors 27 rows. No other check exists.

### Rule test (not applied)

Rule tested: `h_new = a + b x h_EUBUCCO` (Theil-Sen), target levels x 3 + 1.5 m, fitted on two towns, tested on the third (`height-bias-rule.json`). Leave-one-town-out median absolute error, raw to corrected: Brașov 1.40 to 1.32 m, Sibiu 3.00 to 2.08 m, Oradea 1.70 to 1.90 m (worse). The fitted slope is 0.95, 1.08, 1.12, and per town 1.15, 0.96, 0.0. GloBFP slope on EUBUCCO is 1.53, 1.25, 0.82, 0.83 (Brașov, Sibiu, Oradea, Sighișoara). The two sources do not agree on one slope. **No general rule is proposed.**

One weak candidate, Oradea only: EUBUCCO height minus 5 m for outlines >= 800 m2 (929 buildings in the window, median EUBUCCO 22.7 m). Measured error of the candidate: against the 94 floor-tagged buildings, median residual +3.0 m and median absolute 5.4 m (from +7.95 and 8.45 m now); against GloBFP (n=691) median +0.2 and median absolute 6.3 m (from 5.2 and 8.1 m). The remaining spread is large. The floor tags are weak and partly circular. Do not apply it without field counts in Oradea.

## Calibration sheet

Path `docs/calibration/brasov-floor-counts.csv` (40 rows). Columns as in the brief, plus `district` after `osm_id`. The owner fills `floors_full`, `attic_yes_no`, `ground_floor_tall_yes_no`, `note`.

How the 40 were chosen (`scripts/he21_sheet.py`, seed 21, repeatable):
- Pool (1,419 buildings): release buildings of kind `building`, method `eubucco_estimate`, a closed OSM way, no `building:levels` tag, a residential or commercial type, footprint 80 to 1,500 m2, an edge within 10 m of a named street (visible from the pavement), at least 45 m from every landmark. No tagged building, so the sheet is an independent test of the untagged majority.
- Quota: old town 16, Șchei 8, new centre 16. Districts are approximate rules in scene coordinates (old town: within 450 m of Piața Sfatului; Șchei: within 450 m of a point 300 m west and 400 m south of it, x < -120; new centre: 550 to 1,400 m from it, east of x = -100). The "new centre" is the north-east ring (Bd. 15 Noiembrie, Str. Cuza, Str. Iuliu Maniu, Str. Sitei), not one named district.
- Balance: in each district, take the candidate that fills the least-used footprint class (80 to 150, 150 to 300, 300 to 600, 600+ m2) and EUBUCCO height class (<8, 8 to 11, 11 to 14, 14+ m); prefer a house number; at most 3 per street; at least 50 m between picks. Result: footprint classes 13/10/10/7, height classes 9/10/10/11. 36 of 40 have a house number; the others show the nearest named street.
- Links: `http://localhost:5173/#t=brasov&s=way/<id>` (contract section "State in the URL") and `https://www.openstreetmap.org/way/<id>`. The viewer panel shows the height rounded to 0.5 m; the sheet has the exact value.
- `scripts/fit_calibration.py <sheet>`: converts floors to a height (3 m per floor, +1.5 m tall ground floor, roof 1.5 m or 3 m with attic; options change these), reports the error by height class, footprint class and district, and fits `offset` and `linear` candidates with leave-one-out error and a bootstrap interval of the slope. It advises a rule only with >= 20 filled rows and a gain of >= 0.5 m. Self-test: `python3 scripts/fit_calibration.py --selftest` (synthetic floors = 0.8 x height; recovers slope 0.75, CI 0.55 to 0.90; a half-filled sheet gives "No fit").

## Hard

- Zenodo answered 403 to the API content URL and to `?download=1`. The plain `records/.../files/<name>` URL with a generic user agent worked (about 2 minutes).
- `7z` (p7zip 17.05) cannot unpack the RAR5 members ("Unsupported Method"). `bsdtar` can.
- No shapefile library in the venv. I read the `.shp`, `.shx` and `.dbf` by hand (bounding-box scan of 12.3 M records, 77 s).
- GloBFP polygons merge neighbours, so a one-to-one match covers only 12 % (Brașov) to 45 % (Sibiu) of the outlines, mostly isolated buildings.
- `uv run` re-installs the shared editable project (brief 19 saw it). I ran no `uv` command: I used the venv Python with `-I` and the worktree `pipeline` on `sys.path` (each script does this). The venv was not changed.
- The scene's old centre is where all sources are weakest (small buildings, merged polygons, 10 m raster). The brief asked for scene comparisons: the scene n is small and I put the larger window n in the main table.
- EUBUCCO docs pages for the model and the prediction evaluation returned 404. The feature list of the height model is not verified here.

## Decided

- 10 km window = a square of +-5 km around the town centre of `town.yaml`. GloBFP crop +-5.2 km.
- GloBFP match rule IoU >= 0.5, unique both ways (0.65 left too few). Reported 0.65 and a "containing polygon" rule as sensitivity.
- Main table on the window, EUBUCCO `estimated` rows only, because `osm` rows copy a tag and would hide the model's behaviour. The scene (release) numbers are in the JSON.
- Floor model L in {2.8, 3.0, 3.2}, A in {0, 1.5, 3.0}; the rule target uses 3.0 and 1.5 (the middle, because the roof shape is unknown for most rows).
- Sheet: untagged buildings only, EUBUCCO `estimate` only, so the result tests the main height source. Extra column `district`. Landmarks excluded.
- Release files copied to `work/evidence-21/rel/` first: Brașov buildings sha256 `08cf8238...8592a`, Sibiu `3533eed9...0663`, Oradea `fbf6f5e9...a092a`, Sighișoara `c5dd1865...1c08`. These are the current releases of 2026-12-15, not those of brief 19 (Brașov differs).
- OSM window: osmium extract of the pinned PBF (`romania-latest`, timestamp 2026-12-09T21:20:55Z), closed ways only for matching.

## Measured

Every number in the tables above: counts, medians, rank correlations, leave-one-town-out errors, the floor-source check (96 to 98 % of floor-tagged buildings have `floors_source` = `osm`), the three link tests, the md5 and sha256.

## Assumed

- GloBFP height datum is unknown (ridge, mean or mixed). I compared values as they come.
- EUBUCCO height is conditioned on the OSM floor count (inferred from `floors_source`, the narrow spread and the h/floors ratio, not from documentation).
- 3 m per level and a 1.5 to 3 m roof allowance convert floors to height. The real value varies by building, and the ground floor in the old town is often taller.
- The scene coordinates of the release (x east, z south, origin Piața Sfatului) define the districts. The district rules are my approximation, not official borders.
- `building:levels` counts floors above ground including the ground floor and, for some mappers, the attic. Not checked.

## Open

- The field sheet is the only independent test for untagged buildings. Results decide whether Brașov needs a rule.
- Whether EUBUCCO really uses OSM floors as a model input. If it does, the EUBUCCO value of a floor-tagged building is a floor conversion. The pipeline could then use `building:levels` directly for those buildings (it already does, `osm_levels` has priority over EUBUCCO), and the EUBUCCO `floors` field could be a free second source for untagged buildings (not tested).
- Oradea: the large-footprint offset needs a field check. Oradea tags look like a mass edit.
- Sighișoara has no check except GloBFP (reads 1.7 m below EUBUCCO) and 27 floor tags. A small sheet would be needed.
- Urban Atlas BBH 2021 has no use as a calibration source unless its offset by town is explained.
- The mapper count of the floor tags cannot be measured with the stripped PBF. A history extract would show it.
