# Report 32 — Four landmarks in Cluj, Iași and Timișoara; Timișoara shift

Branch `worktree-agent-ac049fb1e9be4525d`. Spec: `docs/specs/landmarks-new-towns.md` (not edited). Work files: `/Volumes/geana/NAS-devbox/3d-cities/work/landmarks-32/` (env file, build logs, hash lists, probe scripts, shots).

## Done

1. Baseline: nine towns built, hashes of all files except `manifest.json` saved (`hash-base-<town>.txt`).
2. Generator checks on the real towns (script `probe.py`: real OSM crop, real `_make_items` and group steps, probe model):
   - Relation outline (Sfântul Mihail, `relation/12141980`): **works without a change**. The item is a Polygon (1,911.7 m², no hole); the hook finds it, the guard passes, one record is replaced (fid 1780 in the release).
   - Group parent (Dom, `way/191194846`, 9 parts): **works without a change**. The parent has no record of its own (fully covered by its parts); the 9 part records are suppressed through `b.parent == outline` and through the `suppress` list; the landmark gets the lowest fid (1034). Also true with a `suppress` list that names only the parent.
   - No generator fix was needed. I added regression tests on the real outlines instead (`tests/test_landmarks_new_towns.py`).
3. `ngon(cu, cv, r, n, start_deg=0)` and `_ngon_stack(parts, name, c, n, rings, color, start_deg)` (a last radius of 0 makes a `cone`). `octagon` and `_stack` are untouched. A test proves `octagon(c, r)` equals `ngon(c, r, 8, 22.5)` bit for bit, and the n = 8 stack equals the octagon stack.
4. Four models (`sf_mihail`, `catedrala_ortodoxa_cluj`, `sf_maria_regina`, `domul_timisoara` in `pipeline/pipeline/landmarks.py`) and three YAML files `towns/{cluj,iasi,timisoara}/overrides/landmarks.yaml`. Spec comments and uncertainties are kept in the YAML. The "no landmark models (brief 23)" comments in the three `town.yaml` files are removed.
5. Timișoara centre moved to lon 21.22924, lat 45.75707.
6. Nine towns rebuilt, shots taken and opened.

Commits: `438180d` (code, tests, YAML), `3a9b4b9` (Timișoara shift), plus this report.

## Measured

### `ngon` byte proof
Brașov (27 files) and Sighișoara (11 files): `shasum` of every file except `manifest.json`, built before the `ngon` code and after it: identical (checked twice: after the `ngon` commit state and in the final nine-town rebuild).

### Six towns that must not change
Final rebuild of all nine from the final code, hash lists compared with the baseline (`diff` of the `shasum` lists): Brașov (27 files), Sibiu (2), Oradea (2), Sighișoara (11), Constanța (11), Ploiești (11): **identical**. Changed: Cluj, Iași, Timișoara (as intended).

### Models

| Model | Top above floor | Floor | Triangles (spec estimate) | `expect` | Parts closed, outward |
|---|---|---|---|---|---|
| Sf. Mihail (`sf_mihail`) | 80.00 m | 0 | 926 (830) | area 1,911.7 m², angle 12.98, pass | yes |
| Catedrala Mitropolitană (`catedrala_ortodoxa_cluj`) | 64.00 m | 3.4 m | 1,218 (1,000) | area 1,028.6, angle −68.09 (spec −68.08), pass | yes |
| Sf. Maria Regină (`sf_maria_regina`) | 36.00 m | 2.6 m | 1,078 (1,030) | area 1,044.9, angle 25.51, fold 90, pass | yes |
| Domul (`domul_timisoara`) | 35.50 m | 0 | 700 (660) | area 1,510.0, angle −7.80, pass | yes |

Total 3,922 triangles against the estimate of about 3,520 (+11 %). Each model is below the 1,500 limit; each town layer is far below 10,000 (Cluj 2,144; Iași 1,078; Timișoara 700). The excess comes from my reading of the stacks: every `frustum` of a stack carries two caps, and the spec's own estimate may have counted fewer. I did not remove caps: each part must stay a closed solid (a test checks it). Release cards: "Model ilustrativ", heights ≈ 80, ≈ 64, ≈ 36 and ≈ 36 m (the Dom's 35.5 rounds to 36), eave 20, 16, 13, 16 m; plinth 3.4 and 2.6 m shown for the two with a floor.

Build log lines: Sf. Mihail fid 1780, 1 piece suppressed; Cluj cathedral fid 249, 1; Iași fid 127, 1; Dom fid 1034, 9.

### Timișoara shift
- Records in `buildings.json`: **1,189 before, 1,230 after** (+41). 54 OSM objects lost, 90 gained (the Dom's 9 parts leave, one landmark comes).
- Named buildings lost (besides the 9 Dom parts): Sala de sport și înot (way/98120802), Casa Antinori (way/152204390), Gazprom (way/1184213875).
- Named buildings gained: Catedrala Mitropolitană Ortodoxă (way/194450516, plus 29 named parts), Centrul Eparhial, Emerald, Casa cu iederă, Biserica de lemn din Hodoș, Filarmonica Banatul (21 parts), and the Dom as one landmark.
- The spec predicted 1,028 → 1,030 by centroid count (a different count, no parts). Mine counts every record, so the numbers do not compare.
- Bega: it was in the scene before, in the south-east corner, and still is. Water area inside the 1,500 m square (sum of pieces): about 10,800 m² before, 15,900 m² after. The river does not cross the scene: its pieces span x 412 … 750 m, y −750 … −398 m (a 33 m² sliver also at the south-west corner). The pond at the north-east (x 259 … 303 m) is the fountain pond.
- The Orthodox Cathedral is now a generated building block in the scene (no model).
- Dom centroid in the YAML `expect` changed to the new origin: (96.56, 113.33). The guard does not test the centroid; the model does not depend on the origin.

### Whole-release gzip size (sum of `gzip -9` of every file, `gz.sh`)
| Town | Before | After | Change |
|---|---|---|---|
| Cluj | 4,337,810 B | 4,389,195 B | +51,385 (+1.2 %) |
| Iași | 3,949,666 B | 3,984,096 B | +34,430 (+0.9 %) |
| Timișoara | 3,823,701 B | 3,951,338 B | +127,637 (+3.3 %; includes the shifted scene) |

### Tests (verbatim)
- Pipeline, full suite, one final clean run with nothing else running (`pytest-final.log`): `477 passed, 30 skipped in 274.87s (0:04:34)`.
- Earlier run of the full suite while the e2e browser tests used the CPU: `1 failed, 476 passed, 30 skipped in 445.63s`. The one failure was `tests/test_tiled.py::test_two_builds_of_the_same_pinned_inputs_give_the_same_bytes[ploiesti]`. It passes alone (`2 passed`) and in the clean run. I assume that CPU load made a roof-solver worker time out (a fallback changes bytes); I did not prove it. A flaky determinism test under load is an open point.
- New tests: `tests/test_landmarks_new_towns.py`, 39 tests (ngon, relation, group parent, four models: closed, top, budget, footprint inside outline +0.15 m, foot below terrain, floor, guard).
- Viewer unit tests: `Test Files 5 passed (5)`, `Tests 49 passed (49)`.
- `pnpm build`: strict `tsc` clean, `✓ built in 650ms`.
- e2e (`TOWN=<t> pnpm e2e`, exit 0 each, count of PASS lines): cluj 81, iasi 95, timisoara 95, fixture 67, fixture-tiled 74. No FAIL line.

## Deviations from the spec

None changes a value of the spec's models. Things I decided:

1. Every part that starts at `h 0` goes down to the wall foot (`z_base - foot_m - floor`), as in the Sighișoara models, not to the floor level. Without this, parts on a slope hang in the air (Cluj cathedral: 3.4 m floor, 3.3 m relief). The top heights do not change.
2. The Dom apse ring (DO4) comes from the live OSM polygon of way/1485597110 in the frame, rounded to 0.01 m: 26 distinct vertices (the spec says 27, counting the closing point). The spec's apex (21.64, −0.31) lies inside it.
3. The finial bar is a box of the post thickness (`_finial` of the Brașov code), as the spec says "as `_finial`". The Dom tower caps use `octagon` stacks, as the spec says.
4. Wimperg (SM10): the face slab goes inward from the face (outer side flush), 0.3 m thick.
5. Dom `expect.centroid`: see above (the shift).
6. Reliefs under the outlines measured by the pipeline differ from spec 5.2: Sf. Mihail 1.38 m (spec 1.8), Cluj cathedral 3.29 m (5.1), Iași 2.01 m (3.3), Dom 2.70 m (2.4). The spec measured by sampling on the outline; the pipeline uses its own `building_base`. I kept the spec's `floor_m` values (0, 3.4, 2.6, 0). Note: Iași's relief is below 3 m, the threshold of the spec's own rule; the floor 2.6 m is the centroid rule of the spec.
7. Outline vertex counts in the pipeline are lower than in the spec (127 and 43 against 129 and 49): the pipeline simplifies footprints with 0.1 m. Area and angle agree with the spec to the digit.

## What looks wrong in the shots (I opened every file listed)

Shots: `/Volumes/geana/NAS-devbox/3d-cities/work/landmarks-32/shots/`. I compared with the Commons photos only from memory of the buildings and from the spec's descriptions: I fetched no photo (no network tool in this run). The comparison is therefore weak.

- `mihail-b30.png`, `mihail-b120.png`, `mihail-b210.png`, `mihail-b300.png`: a long stone church with a steep dark nave roof, a lower choir with a half-cone apse, a square tower on the north side with belfry openings, clock dials, four pinnacles and a dark octagonal spire with a gold cross. Reads right. The wimpergs (7 m gables) are too small to see at this zoom. The buttress stubs at the nave look like uniform teeth; expected from the outline. The ridge turret over the choir is visible and thin.
- `catedrala-b30.png`, `catedrala-b120.png`, `catedrala-b210.png`, `catedrala-b300.png`: cream cross-plan church, two small domed towers at the front corners, one big dark dome on a cylinder drum, lantern and gold cross, half-domes on the transept ends and the apse. Reads as the Cluj cathedral. What looks heavy: the drum is a plain cylinder (the spec omits the arcade), and the big dome is wide against the body; it follows the spec numbers (r 7.8 m). The roof of the long arm meets the front towers: the gable roof (v ±7.85) is wider than the gap between the towers (±4.6), so its front corners end inside the towers. Not visible from outside.
- `iasi-b30.png`, `iasi-b120.png`, `iasi-b210.png`, `iasi-b300.png`: a round white drum with 12 brick panels, a wide flat canopy ring, a dark conical roof with a ring of 24 white gable spikes and a silver needle with a cross. It reads as a crown, as the spec intends. All four bearings look the same, as 24-fold symmetry demands (so the "right way round" check is vacuous here). The pointed window frames and the lower brick panels are omitted by spec. The gables look like small spikes on the dark cone, and the flat white canopy ring is more prominent than in the photos I remember. I did not check this against a photo.
- `dom-b30.png`, `dom-b120.png`, `dom-b210.png`, `dom-b300.png`, `dom-front.png`: the front (west, towards Piața Unirii) with two square towers with dials, dark octagonal caps with gold crosses, the white pediment, the porch roof and the curved central gable; the nave with its dark roof, the transept and the round apse behind. `dom-front.png` shows one oddity that follows the spec: the nave roof's west gable triangle is in roof colour (dark), 20 m wide, and the plaster curved gable (10 m wide) stands in front of it. Dark roof triangles flank the plaster gable. The real front has a plaster gable over the whole width. I kept the spec. The caps are octagonal (the real ones are bell-shaped, assumed by the spec).
- `home-cluj.png`, `home-iasi.png`, `home-timisoara.png`: the home views. Sf. Mihail stands out in the Cluj home view. Iași's home view shows no landmark (the cathedral is 670 m south of the centre, out of the first screen). In the Timișoara home view the Dom is a small dark church with two towers at the north of Piața Unirii; the Bega is not in the first screen (it lies in the south-east corner).
- `card-cluj-relation-12141980.png`, `card-cluj-way-202370084.png`, `card-iasi-way-165812504.png`, `card-timisoara-way-191194846.png`: the selected view with the card. I opened all four and read the card text through the page: each card shows "Model ilustrativ" and the height; the highlight covers the whole model.

## Assumed
- The spec's photo-derived values are not re-checked (no photos fetched).
- The Dom's heights and all roof ridges are as in the spec (OSM or assumed there).
- The flaky determinism failure is due to CPU load (not proved).

## Open
- Triangle counts are 11 % over the spec estimate (3,922 against about 3,520), inside every limit. The owner may accept this or ask for open stacks.
- Iași scene shift not done (not in the brief). The Palace of Culture stays outside.
- `test_two_builds_of_the_same_pinned_inputs_give_the_same_bytes[ploiesti]` failed once under CPU load (see Tests).
- Every build rewrites `pipeline/sources.lock.json` in the worktree (reordered keys, more entries). I did not commit it; I restored it with `git checkout`.
- The nine releases are built in `viewer/public/towns/` of the worktree (git ignores them).
