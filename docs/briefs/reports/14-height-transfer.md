# Report 14: height transfer by area, EUBUCCO-only footprints, Oradea

Branch `worktree-agent-a269833a1d65da909`. Nothing is pushed. Work files: `/Volumes/geana/NAS-devbox/3d-cities/work/transfer-14/`.

## Done

- **`eubucco_area`** (new `height_method`, between `eubucco_estimate` and `default`): `transfer_heights()` in `pipeline/pipeline/heights.py`. Switch `eubucco_transfer: true` in `town.yaml`. Default off.
- **EUBUCCO-only footprints**: `eubucco_only()` in `heights.py` and `_eubucco_fill()` in `build.py`. Switch `eubucco_fill: true`. Default off.
- **Viewer**: `viewer/src/labels.ts` (label "Estimată pe suprafață", colour `#9aa52f`, card rows for `ids`, `covered`, `spread_m`, `footprint`), `viewer/tests/labels.test.ts`, `viewer/public/towns/index.json` (Oradea). No other viewer file.
- **Oradea**: `towns/oradea/town.yaml` (both switches on). Built three ways. Added to the town list.
- **Tests**: six new tests in `pipeline/tests/test_heights.py` (split building, courtyard and neighbour, cover threshold, merged block, chain order, fill rows) and one in `viewer/tests/labels.test.ts`.
- `pipeline/pipeline/fetch.py`: `ensure()` now also looks in `sources/eubucco/` for a pinned file. Without it the build started a 222 MB download of RO11 that was already pinned there (I stopped it and removed my `.part` file). `pipeline/sources.lock.json` gained the entries for RO11, the Copernicus tile N47 E021 and the Oradea GEDTM30 window.

## Rules (exact)

Transfer (`transfer_heights`, constants in `heights.py`). It applies to an outline of the OSM outline list (outlines and orphan parts, not attached parts) that has no override, no OSM height, no OSM levels and no one-to-one match:

1. Take every EUBUCCO row with a height whose polygon intersects the outline.
2. Cut each row to the outline. Keep the piece when it is at least `TRANSFER_MIN_PIECE_M2 = 1.0` m2 **and** the whole row area is at most `TRANSFER_MAX_ROW_RATIO = 2.0` times the outline area.
3. The union of the kept pieces must cover at least `TRANSFER_MIN_COVER = 0.5` of the outline (the union, so overlapping rows count once).
4. Height = mean of the row heights, weighted by the piece areas. Clipped to 3-150 m like all heights.
5. Provenance: `height_source = {dataset: "EUBUCCO v0.2", ids: [...sorted], covered: 0.0-1.0, spread_m: [min, max of the contributing heights], rule: "..."}`.

Only the overlap inside the outline counts. A courtyard polygon or a neighbour gives nothing (test `test_transfer_takes_nothing_across_a_courtyard_or_from_a_neighbour`).

Fill (`eubucco_only` and `_eubucco_fill`):

1. A EUBUCCO row with a height, a polygon area of at least `FILL_MIN_AREA_M2 = 15` m2, and an overlap with the union of all OSM outlines and parts of at most `FILL_MAX_OVERLAP = 0.10` of the row area.
2. The outline is simplified with `FILL_SIMPLIFY_M = 0.5` m, repaired and clipped to the scene like OSM outlines. The representative point must lie inside the scene plus buffer.
3. `osm: null`, `kind` by the same rule as OSM buildings (`building` in the detailed square, `context` in the ring), `height_method: eubucco_estimate`, `height_source = {dataset, id, interval_m, source, footprint: "EUBUCCO, no OSM building"}`, new field `source = {dataset: "EUBUCCO v0.2", id}`.
4. **Roof: always flat** (`roof:shape=flat` in the synthetic tags). These are machine outlines with a jagged edge. A skeleton roof on them would invent a roof from noise. A flat roof with the EUBUCCO total height is the honest minimum. Cost: a church or a tower in this class looks like a box.
5. Fids: filled buildings sort after all OSM objects, by EUBUCCO id. With the switch off nothing changes.

## Validation (task 4)

Script: `work/transfer-14/validate.py <town>`; results `val-sibiu.json`, `val-brasov.json`. Same pipeline inputs as the builds (pinned OSM and EUBUCCO).

**Result in short.** Where a one-to-one match exists, the transfer returns the same height. This is expected and proves little: the matched row covers 65 % or more of the outline and dominates the weighted mean. Three tests are less circular. The numbers below are absolute differences in metres.

| Test | Brașov | Sibiu |
|---|---|---|
| Outlines / EUBUCCO rows in the crop | 5705 / 8825 | 877 / 1891 |
| One-to-one matches | 5665 | 829 |
| (a) Transfer with all rows vs one-to-one height, same buildings | n 5665, median 0.00, p90 0.00, max 0.42 | n 829, median 0.00, p90 0.00, max 0.23 |
| of which outlines that touch more than one row | n 123, median 0.01, p90 0.03 | n 58, median 0.01, p90 0.03 |
| (b) Outline shifted 3 m (4 directions), 1:1 match fails in 93 % / 82 % of cases | n 19697, median 0.00, p90 0.27, max 2.68 | n 3189, median 0.06, p90 0.44, max 2.11 |
| (c) Outline shifted 6 m, 1:1 match fails in 99 % / 99 % | n 10165, median 0.18, p90 0.89, max 5.26 | n 2326, median 0.32, p90 1.14, max 3.88 |
| The default rule (type median of the one-to-one heights, else 8 m) vs one-to-one, same buildings | n 5665, median 1.70, p90 4.50 | n 829, median 2.20, p90 5.86 |
| (d) Against OSM `height` tags (independent) | n 4: transfer 0.0 m, 1:1 0.0 m, default 3.8 m median | n 54: transfer = 1:1 = median 0.20, p90 8.31; default median 2.23, p90 23.67 |

Test (b) and (c) shift a matched outline by 3 or 6 m. This simulates the misaligned outline. They are the closest test to the Oradea failure that the data allows. They are still partly circular: the shifted outline mostly overlaps the same row. Leave-one-out (drop the matched row) is not usable: no other row covers half of the outline (0 of 829 and 0 of 5665).

**Class results (shift 6 m, median / p90 of the transfer, the default rule on the same cases in brackets).**

- Brașov: area below 60 m2 0.59 / 1.53 (2.4 / 3.2 at 3 m shift; the 6 m table is in `val-brasov.json`); height below 6 m 0.66 / 1.75 (3.1 / 3.4). No class where the transfer is worse than the default rule. Sibiu has too few small outlines (12 below 60 m2) to say more.
- Large buildings and tall buildings are where the transfer gains most (area 600 m2 or more: 0.03 / 0.53 against 6.9 / 9.3 for the default; height 20 m or more: 0.00 / 0.00 against 12.1 / 19.6).

**A restriction that the data forced.** My first version took any overlapping row. In Oradea it then gave 214 outlines a height with a **median of 34 m**, against 17 m for the matched buildings. In 169 of the 214 cases the row was a merged block (median 1622 m2, 5.4 times the outline). The EUBUCCO model gives taller heights to larger footprints (one-to-one matches in Brașov: median 6.9 m for rows below 100 m2, 17.3 m above 1500 m2; Sibiu 9.0 to 20.8 m). A block height on a small house is too high. I added `TRANSFER_MAX_ROW_RATIO = 2.0`. Sweep of the ratio in Oradea (unmatched outlines that get a height, median of their heights): 1.5: 37 (16.3 m); **2.0: 51 (15.9 m)**; 3.0: 74 (18.5 m); 5.0: 101 (23.4 m); no limit: 214 (34.3 m). The matched median is 16.9 m. The limit also cut the worst shift-test errors from 12.9 m to 5.3 m (Brașov, 6 m). I did not tune the ratio further. 2.0 was the first value I tried that brought the heights in line with the matched ones.

Cost of the limit: the main Oradea problem (a merged block against several OSM buildings) is not solved by it. See Open.

## Oradea

Centre: OSM way 509433918 (`place=square`, "Piața Unirii", 61 vertices). The mean of its vertices is lon 21.928941, lat 47.054732 (the way is not an area centroid). Terrain: GEDTM30 window pinned for Oradea (`gedtm30_oradea_window.tif`) plus the Copernicus GLO-30 tile N47 E021 (43 MB), which the pipeline needs for its T1 check. Both are new downloads; I did not expect the 43 MB tile. T1: GEDTM30 median 127.1 m, GLO-30 128.8 m (difference -1.7 m).

The scene has 487 OSM outlines (146 detailed, 341 context). EUBUCCO RO11 has 870 rows in the crop. 103 outlines match one-to-one (21 %). The matching problem is real here: 79 % fail.

| Build | Buildings | `default` | `eubucco_area` | `eubucco_estimate` | `osm_height` | `osm_levels` | GLB bytes (gzip) |
|---|---|---|---|---|---|---|---|
| Without both switches | 487 | 382 | 0 | 102 | 1 | 2 | 2,186,300 |
| `eubucco_transfer` only | 487 | 331 | 51 | 102 | 1 | 2 | 2,182,132 |
| Both (committed `town.yaml`) | 539 (158 building, 381 context) | 331 | 51 | 154 (102 + 52 filled) | 1 | 2 | 2,257,124 (724,569); `buildings.json` 169,181 (18,610) |

- The transfer lifts 51 of 382 default heights (13 %). The fill adds 52 buildings: 12 in the detailed square, 40 in the ring. EUBUCCO has 627 rows with no OSM overlap in the crop, but 575 of them lie outside the scene (the crop is 100 m wider). Inside the scene OSM is nearly complete, so the fill matters little here. A town with missing OSM outlines (the 17 towns of the survey) is the real test.
- Roofs (both switches): skeleton 112, skeleton_cut 21, flat 405 (353 context or OSM flat, 52 filled), tower 1. Fit: full 51, lowered 62, cut 21.
- Roof solver: 134 calls, 0 errors, 0 timeouts, 0 crashes, 0 restarts, fallbacks 0/0/0, degenerate 4, R4 violations none, 1.2 s.
- **T7 fails: 93.0 % of the detailed buildings are within 3 m of burial, the limit is 98 %** (92.5 % without the switches). 11 of 158 detailed buildings are over 3 m, up to 5.29 m; most are OSM relations (large blocks) on sloping ground by the river. I did not investigate or tune this. Plinth over 1 m: 137 of 539, max 2.00 m.
- The `default` buildings all get one height: 19.0 m in the detailed square, 11.4 m for the other types in the ring (type median of the known heights). Many of the 331 are a plain grey-red block of equal height in the western and south-western districts.
- Heights by method (median, p10-p90): `eubucco_area` 20.7 m (11.8-32.4) detailed and 11.9 m (8.3-26.7) context; matched estimate 16.4 m detailed, 12.6 m context.

**What the river and the bridges look like.** I saw them in the previews and in the viewer. Crișul Repede is a flat blue surface 0.05 m above the terrain, with a smooth bank, in the north. The terrain (30 m grid) has no river bed, so the water has no depth and no embankment wall. The bridges are road surfaces laid flat on the terrain across the water: a grey strip. They have no deck, no piers and no height above the water. Seen from the south-west at tilt 50 the strip reads as a crossing, but it is level with the water. Nothing is wrong with the geometry, and nothing is modelled. The footbridge near the north-east edge is a thin line. The river's own embankments and the buildings on the far bank look right.

**What I saw in the pictures.** In `shots/viewer/overlay.png` the colours show: orange (estimate) holds the large complexes east and north of the square, olive (area) forms clusters of larger blocks, red (default) fills the western and southern districts. The EUBUCCO-only church-sized footprint in the middle of the square (`7fb15ef6ad394658-0`, 28 m, flat roof, jagged stair-step edge) is the clearest fill result: it is the only large volume in the square and it is a box. The card shows source, EUBUCCO id, "Contur: EUBUCCO, fără clădire în OSM", and the model spread. For the card of a filled building the line "Până la streașină ≈ 28 m" repeats the height for a flat roof (an existing viewer rule, `eave_m` differs from `height_m` by a rounding step); I did not touch it.

## Byte identity for Brașov and Sibiu (default settings)

Baseline: code of `HEAD` (e20db22), copied to `work/transfer-14/basecode`, built into `work/transfer-14/base/`. After: the worktree at commit `200a019` (all changes of this brief), built again into `work/transfer-14/final/` from the same pinned inputs. All seven files are byte-identical. SHA-256:

```
8cf31dc7f73e6511a80098950d40dba619862c10d42375f10cca1902f0149d01  sibiu/buildings.json
eb8983842c5859f9bb55c0a8708f9544b2745983c318879a3d1901c9686cf23e  sibiu/scene.glb
b96d5398eab4e7fa7463884d2d137ef7ef804b2be48eb36b8edc78406dcc21dc  brasov/buildings.json
646a674324f4cd8257e0c42a9e8d1968c7d15f805e97d0a3a9ddbf5f88c2d573  brasov/tiles/2_2.glb
8e7645d08dc8cd3700f58621f853bfe8e5d1bdf6631f6d0a8a38545583e0aae9  brasov/tiles/0_0.glb
42874bb3b1416c224b086383d4781f061840d7e014b92d1b89b46081a1edbe94  brasov/tiles/4_3.glb
036fe22fc79846e75b78d57f4f97c5182d383ee2b18e1fde09c170a744c2dac2  brasov/overview.glb
```

Files: `work/transfer-14/base/hashes-base.txt` and `work/transfer-14/final/hashes-final.txt`. I also compared an earlier build at commit `9ddd580` (`new/`): the same hashes.

## Proposed contract text (`docs/specs/scene-contract.md`)

Add to `town.yaml`:

```yaml
eubucco_transfer: false   # optional. true: area-weighted EUBUCCO height for outlines without a one-to-one match
eubucco_fill: false       # optional. true: EUBUCCO footprints that overlap no OSM building enter the scene
```

Add to the `buildings.json` record list:

- `osm` is `null` for a building that comes from EUBUCCO only. Then `source` is `{"dataset": "EUBUCCO v0.2", "id": "<EUBUCCO id>"}`. The field `source` is absent for all other buildings. The viewer must not build an OSM link or a `s=way/...` URL from a null `osm`; it uses the `fid`.
- A EUBUCCO-only building has `roof_shape: "flat"` and `height_source.footprint: "EUBUCCO, no OSM building"`.

Add a row to the `height_method` table, after `eubucco_estimate`:

| Value | Meaning | Label in the viewer |
|---|---|---|
| `eubucco_area` | Mean of the heights of the EUBUCCO v0.2 polygons that overlap the outline, weighted by the overlap area. EUBUCCO covers at least 50 % of the outline. A polygon more than 2 times larger than the outline gives nothing. | Estimată pe suprafață |

`height_source` for `eubucco_area`: `{"dataset": "EUBUCCO v0.2", "ids": ["..."], "covered": 0.91, "spread_m": [9.6, 12.1], "rule": "..."}`. `covered` is the share of the outline (0-1). `spread_m` is the lowest and highest height of the contributing polygons. It is not an error bound.

Update the order list of `height_method`: `override`, `landmark_model`, `osm_height`, `osm_levels`, `eubucco_estimate`, `eubucco_area`, `default`. Add a line to *Changes*: v1.3 (2026-12-11): `eubucco_area`, `osm: null`, `source`, the two `town.yaml` switches. The schema number stays 1.

## Hard

- The one-to-one test cannot validate the transfer: every matched outline has a row that dominates it. I built the shift test as a substitute and say so above.
- The first version produced tall heights in Oradea (median 34 m). I found this only because I compared the transferred heights with the matched ones. The ratio limit fixes the symptom.
- The first build tried to download RO11 (the file was pinned in a subfolder). I stopped it and fixed `fetch.ensure`.
- The machine was loaded (load average 47) while I worked. A first full test run ran for about 90 minutes before I stopped it; the wide Brașov test alone took 54 minutes under that load. Run again later, the same test took 86 s and the full suite 211 s.

## Decided

- **Switches default off**, in `town.yaml`. The brief demands unchanged bytes for Brașov and Sibiu. The transfer would change some of their `default` buildings (26 in Brașov, 13 in Sibiu).
- **Row-size limit 2.0** (above).
- **`height_method` for filled buildings is `eubucco_estimate`**, not a new value: the height is the EUBUCCO height of its own polygon, as for a match. The new `source` field and `osm: null` tell the footprint source.
- **Flat roof for filled buildings** (above).
- **Fill threshold 10 % overlap, 15 m2 minimum.** In Oradea the overlap shares of the EUBUCCO rows are bimodal: 647 rows below 0.1 %, 188 above 60 %, 35 in between. The exact threshold barely matters.
- **Transfer applies to outlines only, not to attached parts.** Parts inherit from their parent, as before.
- The Oradea `town.yaml` has both switches on. Without them the scene is the plain build in `work/transfer-14/oradea-plain`.
- The centre is the vertex mean of the square way (like the Sibiu entry), not an area centroid.

## Measured

Everything with a number above, from `work/transfer-14/` (scripts `validate.py`, `fill_diag.py`, `default_diag.py`, `row_diag.py`, `area_height.py`, `heights_by_method.py`; builds in `oradea-plain`, `oradea-transfer`, `oradea-both`; previews and shots in `shots/`).

## Assumed

- That a EUBUCCO height on a polygon of the size of the outline is as good as the one-to-one height. Not verified against any independent source in Oradea. In Sibiu the 54 OSM height tags show the same error for the match and the transfer (median 0.2 m, p90 8.3 m).
- That 2.0 is a good ratio limit. It is one value that makes the Oradea numbers consistent. It is not tuned against ground truth.
- That the 11 buildings over 3 m burial in Oradea come from the sloping ground and the 30 m terrain. Not investigated.

## Open

1. **Oradea is only partly solved.** 331 of 539 buildings (61 %) still carry a default height. 169 outlines sit under a merged EUBUCCO block that the ratio limit rejects. A better answer for them needs either a height by footprint-size class (the data shows 7 m below 100 m2 and 17 m above 1500 m2 in Brașov) in the `default` rule, or a local reviewed source. I did not build this: it changes the default rule of every town.
2. T7 fails in Oradea (93.0 %, limit 98 %), with and without the new rules.
3. The Oradea transfer heights are unverified. A spot check against a reviewed source (OSM tags added by a person, the local cadastre if it has floors) is needed before the scene is shown as a result.
4. The type median in `default` now includes `eubucco_area` heights (the pool of "known" heights). In Oradea it moved from 17.2 m to 19.0 m. This feedback is small with the ratio limit, but exists.
5. The viewer must handle `osm: null` in its URL state (`s=` writes an OSM reference). I did not touch those files. `labels.ts` already skips the OSM row when `osm` is empty.
6. The bridges and the river have no relief (above).
7. Fill in a town where OSM misses many outlines (one of the 17 towns) is untested beyond Oradea's 52 buildings.
8. The 43 MB Copernicus tile N47 E021 and the Oradea GEDTM30 window are now pinned in `sources/` and in `pipeline/sources.lock.json`.

## Test results

`pipeline`, all tests, at commit `200a019`: `179 passed in 211.23s (0:03:31)`. Viewer (`pnpm test`): `Test Files 4 passed (4)`, `Tests 27 passed (27)`. `tsc --noEmit` printed nothing. Log: `work/transfer-14/pytest-full.log`.
