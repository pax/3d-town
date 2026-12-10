# Independent review of the Brașov build — 10 December 2026

Reviewer: Opus (read-only on code). Scope: `pipeline/pipeline/`, `pipeline/tests/`, `viewer/src/`, the release in `viewer/public/towns/brasov/`, specs, briefs 01–06 and reports 01, 04a, 04b.
Code state: `main` at `05b178f`. The pipeline code has not changed since `67e8601`.

## How I checked

- I read the specs, the contract, the reports and every pipeline module and test file. I read `town.ts`, `labels.ts`, `features.ts`, `types.ts`, `hash.ts` and the credit and camera parts of `main.ts` and `camera.ts`.
- I ran `pytest -k "not brasov"`: 88 passed, 2 deselected. I did not run the two Brașov build tests, because they rewrite `sources/SOURCES.json` while the Sibiu agent uses it.
- I wrote read-only scripts in `/Volumes/geana/NAS-devbox/3d-cities/work/review/` (`stats.py`, `probe.py`, `probe2.py`, `glb.py`, `crash.py`). They read the release, the pinned sources and the OSM crop. They write nothing into the repository or into `sources/`. `probe.py` replays `build_town` up to the building list and the terrain.
- I looked at `shots-v2/bearing-30.png`, `selected.png`, `phone-selected.png`, `overlay.png` and `preview-v2/zoom-210.png`.
- Labels: **ran** = I executed code or a script; **read** = I read the code; **inferred** = a conclusion from code and data that I did not execute end to end.

## Count

| Severity | Count |
|---|---|
| High | 1 |
| Medium | 5 |
| Low | 20 |

## What is correct (verified)

These items of question 1 hold. I list them so that nobody checks them again.

- **Axes and the sign of z** (ran). Turnul Alb walls centre at scene (x −197.6, z −95.3); the spec gives (E −197, N +96). Casa Sfatului model centre z −41.6 for N +41.3. Biserica Neagră z +111.7 for N −110.5. `centroid` in `buildings.json` follows `[x, −north]`. Camera bearing 0 looks towards −z, that is north (`camera.ts:93`).
- **Terrain orientation** (ran). The mesh height at six points matches the raw GEDTM30 cell at the same lon/lat within 1.5 m (for example (−250, +250): 633.4 m vs 634.7 m; (+250, +250): 584.0 m vs 584.0 m). No north–south or east–west flip.
- **Projection consistency** (ran). The direct 4326→3035 transform and the path 4326→3844→3035 differ by 1.3 cm. `rasterio` and `pyproj` give the same 4326→3844 result.
- **Base elevation** (read). `z_base` is the minimum of the outline samples (vertices, every 2 m, gable corners), as in `terrain.md` §5.6. Walls start 0.3 m lower; landmarks 0.5 m lower. `origin.elevation = terrain_h(0, 0)` = 587.52 m.
- **EUBUCCO match rule** (read, ran). The code applies the audit rule (IoU ≥ 0.65 in EPSG:3035, unique in both directions). Every `eubucco_estimate` record has an `id`, an `iou` (minimum 0.69) and an `interval_m`, and every height lies inside its interval.
- **Height priority** (read). override → osm_height → osm_levels → eubucco_estimate → default, then the landmark model replaces its building. This is the contract order.
- **Roof fit** (ran). For all 300 detailed buildings, roof height ≤ 0.5 · `height_m` except tag rules; `eave_m ≤ height_m` everywhere. 190 roofs sit exactly at the budget `min(0.5h, h − 2.5)`.
- **sRGB to linear** (ran). `COLOR_0` is UNSIGNED_BYTE, normalised, VEC4, and holds linear values (stored wall colour (208, 188, 147) is the linear form of a varied plaster). The viewer builds overlay colours with `THREE.Color('#hex')` on three 0.187, which converts sRGB to linear.
- **Manifest** (ran). `sha256` and `bytes` match both files. `stats.by_height_method` and `by_roof_shape` equal the counts in `buildings.json` (eubucco_estimate 556, osm_levels 28, default 10, osm_height 2, landmark_model 2; flat 296, skeleton 269, skeleton_cut 25, landmark 2, gabled 2, and 1 each of pyramidal, skeleton_single, hipped, skillion).
- **Landmarks** (ran). Casa Sfatului fid 563: 708 triangles, top 58.00 m above its base. Biserica Neagră fid 569: 1,090 triangles, top 65.00 m. These match report 04b.
- **Coverage** (ran). Every detailed building has walls and roofs; every context building has a mesh; every `_FEATURE_ID` is a key of `buildings.json`.
- **Licence lines in the manifest** (read). OSM, EUBUCCO, GEDTM30 and the Copernicus notice for modified data are present, with release identifiers.
- **Worker crash** (ran). The touching-holes polygon of spec §4.2 kills the CGAL worker 3 times out of 3; the pool restarts each time.

## Findings

### 1. Correctness against the spec and the contract

**F1 — High — `pipeline/pipeline/heights.py:104–109`, `pipeline/pipeline/roofs.py:407–426`: a floor-count building does not keep its floor-count walls.**
- What: the contract says `osm_levels` = levels × 3 m plus the roof allowance (3 m). `heights.py` sets `height_m = 3·levels + 3` and `eave_hint = 3·levels`. Roofs v2 ignores `eave_hint` (report 04a, Decided 9). `_fit` then gives the roof up to `0.5 · h`. So a 2-level house gets `eave_m` 4.5 m instead of 6.0 m, and a 3-level house gets 6.0 m instead of 9.0 m. The record still says `"rule": "3 m per level, roof from 3 m allowance"`.
- Verified (ran, `stats.py`): all 16 detailed `osm_levels` buildings have `eave_m = 0.5 · height_m` (for example fid 23: levels 2, height 9.0, eave 4.5; fid 24: levels 3, height 12.0, eave 6.0). The card then shows "Etaje 2" and "Până la streașină ≈ 4,5 m" side by side (inferred from `labels.ts:54–55`).
- Fix: in `_fit`, when `eave_hint` is set, use `eave = eave_hint` and `r_max = h − eave_hint` (lower or cut the pitch inside that budget). Add the rule to `roofs.md` §5.5 first.

**F2 — Medium — `viewer/src/labels.ts:53`, contract `height_source.interval_m`: the EUBUCCO interval is not an error range, but the card presents it as one.**
- What: EUBUCCO documents the bounds of predicted values as a bootstrapped 95 % confidence interval of the mean of 10 model runs ("The model runs 10 times with different seeds or data subsamples"; `https://docs.eubucco.com/latest/data-format/uncertainty/`). It measures model spread, not the distance to the true height. The published height error for 10–20 m buildings is MAE 3.02 m, RMSE 3.77 m, measured in countries with ground truth (`https://docs.eubucco.com/latest/advanced/eval-metrics/`); Romania has no ground truth there. The card shows "Interval 9–13 m" with no qualifier. A visitor reads it as "the true height lies here".
- Verified: read the code; fetched both EUBUCCO pages (quotes came through the fetch tool's extraction).
- Fix: rename the row to "Interval model (nu eroarea)" or drop it, and show the published typical error for the height class. Note the meaning in the contract.

**F3 — Medium — `pipeline/pipeline/build.py:152`, `viewer/src/hash.ts`: a shared link selects a building by `fid`, and `fid` shifts with every OSM change.**
- What: `fid` is the rank of the OSM id among all buildings of the 800 m crop. The contract only promises stability "for the same pinned inputs", and the code meets that (deterministic, tested). But a link shared before a rebuild with a new OSM pin silently selects another building. The pilot review step "reopen the same view from a shared link" depends on this.
- Verified: read; `buildings.json` has fids 1–603 with 564–568 missing (pieces removed by the landmarks).
- Fix: add `&osm=way/123` to the hash and let the viewer resolve the selection by OSM id when `s` and `osm` disagree. Alternative: derive `fid` from the OSM id (for example the way id, relations offset by 2^40), which a FLOAT `_FEATURE_ID` cannot hold exactly; so the hash change is cheaper.

**F4 — Low — `viewer/src/town.ts:97`: walls and roofs use `DoubleSide`.** `roofs.md` §5.6 says the viewer must keep back-face culling on (`FrontSide`), because neighbours build two walls on one line. I see no visible defect in the screenshots: the overlapping part lies inside the buildings. Cost: double fragment work and an open door for z-fighting. Fix: `FrontSide` for `walls`, `roofs`, `context`, `landmarks` (read).

**F5 — Low — `pipeline/pipeline/heights.py:104`: context buildings with a floor count get the pitched-roof allowance but are drawn flat.** `is_flat()` classifies with `kind="building"`. 11 context buildings with 2 or 3 levels are flat boxes of 9 or 12 m instead of 6 or 9 m (ran, `stats.py`). Fix: pass the kind, or add the allowance only for detailed buildings.

**F6 — Low — `pipeline/pipeline/roofs.py:81`: a `roof:shape` tag without `roof:angle` ignores the pitch-by-type table.** The tag branch sets `theta = angle` (None), so `_one` falls back to 50°, also for churches (55°) and outbuildings under 40 m² (30°). Spec §5.1 row 4 says "else by type below". In Brașov it touches 6 tagged buildings at most (read).

**F7 — Low — `pipeline/pipeline/roofs.py:668–669`: the tower rule writes `roof_shape: skeleton_single`.** The contract defines `skeleton_single` as fallback 1. Turnul-type towers are not fallbacks, so the stats and the card mislead. Fix: a separate value (`pyramidal` or `tower`) (read).

**F8 — Low — `pipeline/pipeline/roofs.py:664–667`: without party walls, fallback 1 repeats the same plain skeleton call** and does not count `fallback1`. Harmless, but the retry adds nothing except for the unexplained solver instability of spec §6 (read).

**F9 — Low — `pipeline/pipeline/scene.py:173–174`: the party-wall set excludes landmark outlines.** Spec §5.2 step 4 includes them. No effect in Brașov: no building has a party-wall edge on a landmark outline (ran, `probe.py`). It will matter in a town where a landmark stands in a row. Fix: pass the landmark outlines to `roofs.build` for the party-wall tree only.

**F10 — Low — `pipeline/pipeline/export.py:45`: `centroid` is the area centroid.** For an L-shaped or courtyard footprint it can lie outside the building. The viewer centres the selection on it (`town.ts` `centroidOf`). Fix: `representative_point()` (read).

**F11 — Low — `pipeline/pipeline/heights.py:50`: EUBUCCO rows without a height are dropped before the uniqueness test.** An OSM outline that overlaps two EUBUCCO polygons (one without height) then counts as unique. The audit script keeps all rows in its denominators. The effect is probably zero in Brașov (all matched rows are `estimated` with heights); I did not count it (suspicion).

### 2. Report claims against the code and the release

**F12 — Medium — report 04a "Buildings buried more than 3 m: 45", backlog line 15 "44 buildings": the count mixes the context ring with the detailed square.**
- The summary in `build.py:206–211` uses every generated building. My replay of the current code gives 46 outlines over 3 m (before the landmark merge): **36 in the context ring and 10 in the detailed square** (ran, `probe2.py`). Interior grid points do not change the count: the outline-only metric gives the same 46 and 10. 25 of the 46 lie west of x = −200 m (the Warthe slope, mostly outside the square).
- Fix: report detailed and context separately; the problem in the square is 10 buildings, not 44.

**F13 — Low — report 04b "scene.glb 2,611,556 bytes, buildings.json 186,292 bytes".** The shipped release has 2,645,260 and 187,172 bytes (ran; the manifest agrees). The release was rebuilt after the 04a merge. Both stay under 3 MB.

**F14 — Low — report 01 "`osm_levels` = levels × 3 m plus the roof rise (30° pitch, max 5.5 m)".** That was v1. v2 adds a fixed 3 m (`ROOF_ALLOWANCE`) and then ignores the eave (F1).

**F15 — Low — report 01 "EUBUCCO matches: 588 of 595".** My read-only replay of the current code gives 585 of 595 (ran). I did not find the cause; v2 changed `build.py`. Treat the number as "about 98 %".

**F16 — Low — report 04a "lowered 162", backlog "161 of 300".** The release shows 159 `skeleton` roofs plus 6 tagged or tower roofs exactly at the budget, and 25 cut roofs (ran). That is consistent with 161 lowered skeleton-and-tag roofs; I cannot split "lowered" from "tag at budget" from `buildings.json` alone, because the pitch is not stored.

### 3. Tests

**F17 — Medium — no test checks the eave of an `osm_levels` building.** `test_chain_priority_and_provenance` (`test_heights.py`) asserts `eave_hint == 12.0`, which the pipeline then discards (F1). All roof tests use a bare `height_m`. Fix: a test that builds a 2-level house and asserts `eave_m == 6.0`.

**F18 — Low — `test_roofs.py:262`: `test_worker_survives_a_solver_crash_on_touching_holes` accepts any status**, including "ok". It proves that the pool still works afterwards, not that a crash happened. I ran the polygon: it does crash (3 of 3), so the claim holds. Fix: assert `status == "crash"` and `pool.restarts == 1`, with a skip on other platforms.

**F19 — Low — `test_terrain.py:95`: no test detects a north–south flip of the DEM.** The synthetic raster is asymmetric, but the test asserts only the shape and the range. I verified the orientation by hand (see above). Fix: assert that the grid row with the largest index is the northern edge of the raster.

**F20 — Low — `test_release.py:232`: the GLO-30 Brașov test writes `town.yaml` into a temporary folder**, so `overrides/landmarks.yaml` is not found and the GLO-30 build runs without landmarks. Fix: copy the `overrides` folder too.

**F21 — Low — "fids are stable" tests compare two builds of identical inputs.** That matches the contract wording. Nothing tests what happens to links across OSM updates (F3).

Behaviour with no test: the viewer's credit line content, the overlay colours of every method, and the `interval_m` label (F2).

### 4. Licences and attribution

**F22 — Medium — `pipeline/pipeline/export.py:56–66`: the release does not say under which licence it is offered.** `buildings.json` (OSM ids, footprint centroids, EUBUCCO-matched heights) and the GLB footprints form a Derivative Database of two ODbL sources (OSM; EUBUCCO is ODbL v1.0, `https://docs.eubucco.com/latest/license/`). ODbL §4.4 requires a publicly used Derivative Database to be offered under ODbL, and §4.3 requires a notice that names the licence. This does not matter for a closed demo; it matters as soon as the URL is public. Fix: add `"licence": "ODbL 1.0", "licence_url": "https://opendatacommons.org/licenses/odbl/1-0/"` for the release to the manifest, and the sentence "Conține date OpenStreetMap și EUBUCCO, disponibile sub ODbL 1.0" with a link in the credits panel.

**F23 — Low — `viewer/src/main.ts:265`, `viewer/src/style.css:48`: the credit line is cut.** It joins every credit on one `nowrap` line with an ellipsis. Seen in the screenshots: on 1280 px it ends at "produced using Copernicus W…"; on the phone it ends at "EUBUCCO v0.2 (Milojevic-Dupon…". The OSM credit stays visible, and the full texts are in the info panel, which satisfies CC BY 4.0 ("reasonable to the medium") in my reading. Fix: a short line ("© OpenStreetMap · EUBUCCO · GEDTM30 · Copernicus DEM · Detalii") that opens the panel.

**F24 — Low — the OSM credit has no link to `https://www.openstreetmap.org/copyright`.** The credit line has `pointer-events: none`, and the panel links to the Geofabrik download. The OSMF attribution guideline asks for the copyright page link in interactive maps. Fix: link "© OpenStreetMap" to the copyright page.

**F25 — Low — GEDTM30 (CC BY 4.0) credit has no licence link and no change note.** CC BY 4.0 asks for a link to the licence and an indication that the data was modified (resampled to 10 m, cubic spline). Fix: add "modificat (reeșantionat la 10 m)" and `https://creativecommons.org/licenses/by/4.0/`. The Copernicus notice for modified data is present verbatim.

**F26 — Low — `viewer/src/labels.ts:50`: the card shows internal strings as "Sursă".** Visitors see `docs/specs/landmarks.md` (seen in `selected.png`) and English values such as "local type median". Brief 06 fixes roof labels, not these. Fix: map `dataset` values to Romanian labels.

## Suspicions (not verified)

- The cubic-spline grid puts the origin at 587.52 m, 1.5 m above the 586.0 m DEM cell, in a hollow. Bilinear gives 586.99 m. The square may sit up to 1.5 m too high relative to the surrounding cells. T2 passes. I did not measure the effect on draping.
- The `default` type median (12.9 m for `building=yes`, n = 458) is the median of mostly EUBUCCO estimates from the whole 800 m crop. The label "Implicită" hides that it is an estimate of estimates. This is acceptable for 10 buildings.
- EUBUCCO may use OSM `building:levels` as a model input. If it does, the comparison in question 6 below is partly circular.

## Question 5 — buried uphill walls: a rule

Measured first (ran, `probe2.py`, current code, GEDTM30): 46 outlines are buried more than 3 m; **10 of them are in the detailed square**, 36 are grey context volumes. Outline relief in the square: median 0.91 m, 90th percentile 2.22 m, maximum 5.91 m.

**Proposed rule (change `terrain.md` §5.6 and `roofs.md` §5.5–5.6): floor level at the median of the outline, with a capped plinth.**

1. `z_low` = minimum of the outline samples (unchanged). `z_med` = median of the same samples.
2. `z_floor = min(z_med, z_low + PLINTH_MAX)`, with **`PLINTH_MAX = 2.0 m`** (assumed: one basement storey on the downhill side).
3. Measure `height_m`, `eave_m` and the roof from `z_floor`, not from `z_low`.
4. Walls still start at `z_low − 0.3 m`, so nothing floats. Colour the band from the wall bottom to `z_floor` as a plinth (wall colour × 0.8).
5. Apply it to detailed and context buildings. Landmarks keep their spec bases.
6. Checks: rewrite T3 as "every outline sample lies above the wall bottom". Add **T7: outline burial (highest outline sample − `z_floor`) ≤ 3 m for at least 98 % of the detailed buildings; print the others.**

Measured effect on the current data (ran): buried more than 3 m: all buildings 46 → 14, detailed 10 → **1**; largest burial 10.95 → 8.95 m. Cost: 114 buildings get a visible plinth higher than 1 m on the downhill side, and they look up to 2 m taller there. A cap of 3.0 m gives 12 instead of 14 and the same detailed count, so 2.0 m is enough. The remaining 13 are steep context buildings on the Warthe; accept them or add a stepped base later.

## Question 6 — what the EUBUCCO height means

**What the documentation says.**

- v0.2 schema (`https://docs.eubucco.com/latest/data-format/schema/`): `height` = "Distance in meters from ground floor to top of building." The page does not say whether "top" is the eave or the ridge.
- v0.1 paper (Milojevic-Dupont et al., *Scientific Data* 10, 2023, `https://doi.org/10.1038/s41597-023-02040-2`; full text `https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10027854/fullTextXML`):
  - "For buildings heights, it was not possible to fully harmonize values with one definition, so we used mixed definitions"
  - "When possible, for example in the case of LoD2 models with semantic information on roof elements, we favored the definition using the lowest point of the roof structure, as it has the most relevant interpretation"
  - Data dictionary: "Distance in meter between the elevation of the ground floor and of a point representing the top of the building (lowest or highest roof point, highest building point,…)"
  - For heights from floor counts (2.5 m per floor): "should be interpreted as ground-to-eaves height."
- Caveat: these quotes came through a fetch tool that extracts text; check them against the PDF before you cite them outside the project.

So the ground truth that trained the v0.2 models mixes eave heights and maximum heights, with a stated preference for the eave where LoD2 data allowed it. Every Brașov value is an ML estimate (`height_source: "estimated"` for all 556), and the published accuracy comes from other countries.

**What the local data says (ran, `probe.py`).** 29 OSM buildings in the crop have `building:levels` and a EUBUCCO match. The EUBUCCO value is a median of **3 m × levels + 6.6 m** (6.2 m per level). Two-storey houses get 12–17 m. If that were the eave height, the median two-storey house would have a 13 m wall, which is about four storeys. So in Brașov the value behaves like a total height (or an overestimate), not like an eave height.

**What the pipeline should do.**

1. Keep EUBUCCO as the total height. Do not switch to an eave interpretation: the local floor counts contradict it.
2. Keep the lowered pitch. A roof between 35° and 50° is plausible, and 50° is itself an assumption (`roofs.md` §8). The 161 lowered roofs are not a defect on present evidence.
3. Store the pitch that the fit used (`roof_pitch_deg` in `buildings.json`), so that the ten-house local check can compare it.
4. Fix F1, so that floor-count buildings stop using the 0.5 · h budget.
5. Only if the ten-house check shows ridges above the EUBUCCO value: let the ridge rise to `min(interval_upper, h + 3 m)` before the pitch is lowered, and record that budget in `height_source`.

## Not checked

- The viewer end to end in a browser; I relied on the screenshots.
- `preview.py`, `fixture.py` and the viewer tests.
- The two Brașov build tests (see "How I checked").
- The Sibiu release and brief 05.
