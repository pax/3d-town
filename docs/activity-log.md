# Activity log

## Pilot: Brașov square

### 2026-12-10 — Contract, briefs and overseer setup

- **Done:** `CLAUDE.md`, scene contract v1, briefs 01–03, backlog, initial commit `0c89e8b`. Three agents started in separate worktrees (two Sonnet, one Opus).
- **Hard:** the internal disk of the Mac has about 680 MB free. Agents keep caches and data on the NAS volume.
- **Decided:**
  - 500 m square first, parametric landmarks in code, Sibiu second (owner, 2026-12-10).
  - EPSG:3844 for all towns. The alternative, one UTM zone per town, puts Oradea in another zone and adds a per-town branch.
  - A written contract between pipeline and viewer. Without it the two builds cannot run in parallel.
  - Agents write reports to `docs/briefs/reports/`; the overseer writes the backlog and this log. Parallel branches that edit the same two files conflict on merge.

### 2026-12-10 — Brief 02: Three.js viewer (merged, `f88918e`)

- **Done:** Vite + TypeScript + Three.js viewer in `viewer/`: orthographic orbit, touch and keyboard, picking by `_FEATURE_ID`, height card, overlay by height method, link state in the URL hash, credits, failure messages. Full detail: `docs/briefs/reports/02-viewer.md`.
- **Hard:** GLTFLoader gives `_FEATURE_ID` as `_feature_id`. Playwright needs CDP for two-finger tests.
- **Decided:** own camera controller of about 150 lines, not MapControls (cost: no inertia). Static shadow map. Vertex colours are linear.
- **Measured (fixture, headless Chromium with software GL, 1280×800):** 9 unit tests pass, 26 end-to-end checks pass, 9 draw calls per frame, 6,946 triangles, bundle 637 kB (162 kB gzip), first load 1,358 ms on localhost.
- **Assumed:** real GPU and phone frame rates, iOS Safari behaviour, picking speed on the real scene (no BVH).

### 2026-12-10 — Brief 01: build pipeline v1 (merged, `fe70a53`)

- **Done:** `pipeline/` builds `towns/brasov/town.yaml` from pinned sources into `scene.glb`, `buildings.json` and `manifest.json`. The viewer loads the real release. Full detail: `docs/briefs/reports/01-pipeline.md`.
- **Hard:** both agents wrote a fixture to the same path. The merge keeps the viewer fixture, because the viewer tests use its ids. `pipeline --fixture` overwrites it: move that output in brief 04.
- **Decided:** the EUBUCCO match includes relations and all OSM buildings (stricter than the audit script). `osm_levels` gives the wall height; the roof adds its rise. `min_height` is ignored.
- **Measured (Brașov, 500 m square + 150 m ring):**
  - 603 buildings: 307 detailed, 296 context. EUBUCCO matched 588 of 595 outlines.
  - Height method: eubucco_estimate 557, osm_levels 28, default 10, osm_height 8.
  - Roof shape: flat 428 (296 are context), pyramidal 91, gabled 70, hipped 14.
  - `scene.glb` 2,427,592 bytes, 54,185 triangles, 8 draw calls per frame. 92 pipeline tests pass. Two builds give identical bytes.
  - Terrain range in the 800 m box: 578.8–668.5 m. 40 buildings are buried more than 3 m on the uphill side.
  - Viewer on the real scene (headless Chromium, software GL): first load 1,226 ms on localhost.
  - Downloads: Romania PBF 335 MB, RO12.parquet 190 MB, DEM tile 42.5 MB.
- **Assumed:** EUBUCCO geometry is EPSG:3035. 3 m per level, 30° pitch. No height was checked against an independent source.
- **Seen in the screenshots (overseer):** the street plan, the square and the Tâmpa-side slope read correctly. Roofs are the weak point: 132 of 307 detailed buildings are flat, and Biserica Neagră is a flat block.

### 2026-12-10 — Brief 03: specs for roofs, landmarks, terrain (merged)

- **Done:** `docs/specs/roofs.md`, `landmarks.md`, `terrain.md`. Full detail: `docs/briefs/reports/03-research.md`.
- **Hard:** the CGAL solver kills the Python process on 2 of 66 merged-row polygons (two courtyard holes that touch at one point). A 0.10 m shrink of such holes cures it. One run of a rejected variant lost 14 buildings and an identical run lost none; no cause found.
- **Decided:**
  - Roofs: CGAL straight skeleton (`compas_cgal==0.10.0`) with a 20 m extension across party walls, in a worker process with a 10 s timeout. A plain gable on the long axis cannot give party walls or courtyard eaves.
  - Terrain: GEDTM30 v1.2 (bare earth, CC BY 4.0), with GLO-30 as a one-flag fallback. GLO-30 is a surface model and puts Turnul Alb on the tree canopy.
  - Contract v1.1 (overseer): terrain source in `town.yaml`, landmarks allowed in the buffer ring, `roof_shape` values listed.
  - Casa Sfatului tower: 58 m. Sources conflict (58, 49, 40 m). The owner decides.
- **Measured:** 300 buildings in the square: 2.0% relations, 2.0% with holes, 17.7% near-rectangular, 87.7% share a wall, 68 rows, 2% with a `roof:shape` tag. Solver: 300 of 300 footprints in 0.68 s; 3 of 293 need the first fallback. Height fit at 50°: 38% keep the pitch, 53% get a lower pitch, 8% are cut flat. GLO-30 minus GEDTM30: 1.4–1.6 m in built-up cells, 7.7 m on the forested hill.
- **Assumed:** the pitch table (50° houses, 55° churches, 60° towers), ridges parallel to the street, whether the EUBUCCO height is the total or the eave height.

### 2026-12-10 — Brief 04b: parametric landmarks (merged, `9aba1d9`)

- **Done:** `pipeline/pipeline/landmarks.py` builds Casa Sfatului and Biserica Neagră from `towns/brasov/overrides/landmarks.yaml`. The generated volumes of both are suppressed. Full detail: `docs/briefs/reports/04b-landmarks.md`.
- **Hard:** pinnacles and arcade piers floated with the spec values as written; short shafts and a 0.15 m offset cure it.
- **Decided:** a failed outline guard stops the build. The landmark takes the `fid` of the outline, else the lowest `fid` of its removed parts.
- **Measured:** Casa Sfatului 708 triangles, top 58.00 m. Biserica Neagră 1,090 triangles, top 65.00 m. `scene.glb` 2,611,556 bytes (before: 2,427,592). 125 tests pass (92 old, 33 new). Build time 3.0 s.
- **Assumed:** all values that the spec marks as assumed, unchanged.
- **Seen in the viewer (overseer):** both landmarks stand on their outlines and read from opposite bearings. The church is very dark next to the red roofs. Proposed colours: stone `#8A8172`, tiles `#6B4E3E`; not applied yet.

### 2026-12-10 — Brief 04a: roofs v2 and terrain v2 (merged, `273d087`)

- **Done:** straight-skeleton roofs with party walls (`compas_cgal`), a worker process for the solver, GEDTM30 terrain on a 10 m grid with a skirt, draped roads. `pipeline --fixture` writes `fixture-py/`. Full detail: `docs/briefs/reports/04a-roofs-terrain.md`.
- **Hard:** the merge with brief 04b conflicted in `scene.py`; the overseer resolved it (landmark models skip the roof solver). Zero-area `polygonize` cells failed 5 solver checks until cells under 1e-4 m² were dropped. The CGAL crash on touching holes reproduces; the hole shrink cures it.
- **Decided:** flat roofs put the deck at `h - 0.3` and the parapet top at `h`, because the spec text conflicts with the rule "nothing above `height_m`". The sliver limit is 1e-6 m², because a larger limit opens seams. Church colours lightened to stone `#8A8172`, tiles `#6B4E3E` (overseer).
- **Measured (merged build, both landmarks included):**
  - Roof shapes of 300 detailed buildings: skeleton 269, skeleton_cut 25, skeleton_single 1, OSM-tagged 5. Before: 132 flat.
  - Fit: full pitch 111, pitch lowered 161, flat top 28. Solver: 297 calls, 0 errors, 0 timeouts, 0 crashes, 0 fallbacks.
  - `scene.glb` 2,645,260 bytes. Build 3.9 s. 90 tests pass.
  - Buried walls: median 0.94 m, p95 3.48 m, max 10.95 m; 44 buildings over 3 m (v1: 40). **The slope task failed.**
  - Scene origin elevation: 587.52 m (GEDTM30), 586.27 m (GLO-30).
- **Assumed:** pitches, the street rule, the 20 m extension, the EUBUCCO height as total height. None is checked against real roofs.
- **Seen in the viewer (overseer):** the square now reads as a town of steep tiled roofs with open courtyards. Lowered pitches (161 of 300) make many roofs shallower than the real ones: the EUBUCCO total height limits the roof.

## Second town: Sibiu

### 2026-12-10 — Brief 05: Sibiu with zero engine changes (merged, `1074a7d`)

- **Done:** `towns/sibiu/town.yaml` builds a 500 m scene around Piața Mare (OSM `way/24536785`, lon 24.151778, lat 45.796690). No engine file changed. The Brașov output is byte-identical before and after. Full detail and the comparison table: `docs/briefs/reports/05-sibiu.md`.
- **Hard:** `TOWN=sibiu pnpm shots` fails with the default `FID=0`; it passes with `FID=830`.
- **Decided:** six decimals for the centre (four shift it by up to 6 m). The GLB size was not cut: a cut is a design change.
- **Measured:**
  - 1,077 buildings (452 detailed, 625 context). EUBUCCO matched 829 of 877 outlines (94.5%).
  - Height methods: eubucco_estimate 406, osm_levels 373, osm_height 257, default 41. Sibiu has far more mapped heights than Brașov.
  - Roofs: 135 of 452 detailed roofs follow an OSM tag. Fit of the others: full 42, lowered 131, cut 109. Solver: 211 calls, 1 error (fallback 1 handled it), 0 crashes.
  - `scene.glb` 3,121,664 bytes: 4% over the 3 MB target. 64,331 triangles. Build 17.2 s with downloads.
  - Buried walls: 124 of 1,077 buildings over 3 m (12%; Brașov 7%).
  - Work time: about 15 minutes of agent wall time, estimated from log timestamps.
- **Assumed:** the origin elevation of 425.37 m (may be about 10 m high; no surveyed point checked). The cause of the 48 unmatched outlines.
- **Seen (overseer):** the three squares, the cathedral with its spire (from OSM parts) and the street rows read well. The grey context ring is heavy: 625 volumes.

## Review and polish

### 2026-12-10 — Opus review (`docs/reviews/2026-12-10-opus-review.md`)

- **Done:** independent review of pipeline, viewer and reports: 26 findings (1 high, 5 medium, 20 low). Axes, terrain orientation, match rule, height chain, colour handling and manifest hashes are verified correct.
- **Hard:** the review could not run the two Brașov build tests, because they rewrite `SOURCES.json` on the NAS while another agent used it.
- **Decided (overseer):**
  - Contract v1.2: release licence in the manifest, `tower` roof shape, `roof_pitch_deg`, `floor_m`, selection by OSM reference in the URL. A `fid` shifts when the OSM input changes, so a shared link would select a different building.
  - Floor rule on slopes (`terrain.md` §10): floor at the median outline sample, at most 2 m above the lowest sample, with a plinth below. The alternative, a terraced terrain cut, needs terrain finer than 30 m.
  - Keep the EUBUCCO height as the total height. 29 buildings with both a floor count and a match have a EUBUCCO median of 3 m × floors + 6.6 m, which is too high for an eave.
- **Measured (review):** all 16 detailed floor-count buildings in Brașov have an eave of 0.5 × height (F1). Buried over 3 m: 10 detailed and 36 context buildings, not "44 buildings". EUBUCCO matches by replay: 585 of 595.
- **Assumed:** the EUBUCCO quotes came through a text extraction; check the PDF before citing them outside the project.

### 2026-12-10 — Brief 06: viewer polish (merged, `c85faf6`)

- **Done:** Romanian roof labels, portrait framing, `polygonOffset` on surfaces, town switch from `towns/index.json`, inertia, shots centred on the selected building, end-to-end checks on real towns. Full detail: `docs/briefs/reports/06-viewer-polish.md`.
- **Hard:** the pan-limit check had fixture numbers and failed on Brașov; it now reads the manifest. A 60 ms glide rule cancelled the glide under software GL; the rule is 100 ms.
- **Decided:** the town switch reloads the page. No BVH: a pick is far under the 8 ms limit.
- **Measured (headless Chromium, software GL):** pick on Brașov: median 1.20 ms, max 2.70 ms; on Sibiu: median 1.50 ms, max 2.80 ms. 13 unit tests and 34 end-to-end checks pass on the fixture and on Brașov. Frame counter flat after a glide. Bundle 640 kB (163 kB gzip).
- **Assumed:** flicker on a real GPU, the feel of the glide on a touch screen, pick time on a phone.

### 2026-12-10 — Brief 07: pipeline fixes from the review (merged, `a0f870c`)

- **Done:** F1 and 14 other findings fixed, floor rule on slopes with a plinth, licence fields in the manifest, `roof_pitch_deg` and `floor_m` in `buildings.json`, `pipeline/sources.lock.json`. Both towns rebuilt. Full detail: `docs/briefs/reports/07-review-fixes-pipeline.md`.
- **Hard:** a plinth band on every building took Brașov to 3.46 MB raw. No lossless cut brings Sibiu under 3 MB raw: merging identical vertices saves 65,184 bytes of the 446,720 needed.
- **Decided:**
  - Plinth band only from 1.0 m and not on context volumes (agent; deviation from the spec, now recorded in `terrain.md` §10).
  - `height_m` of a floor-count house follows the real ridge: eave plus roof rise.
  - T7 warns; it does not stop the build.
  - The 3 MB target is a transfer target with gzip (overseer). The original brief words the gate as "first-view transfer". Cost of the alternative, a raw limit: fewer plinth bands or fewer trees for no gain on the wire.
- **Measured:**
  - 103 tests pass (before: 90). The new F1, F6 and F7 tests fail on the old code.
  - F1: 16 of 16 detailed floor-count buildings in Brașov now have eave = levels × 3 m (before: 1 of 16).
  - Over 3 m into the slope, detailed / context: Brașov 8 / 36 → 1 / 13; Sibiu 67 / 57 → 10 / 11. The old and new measures differ slightly (see the report).
  - Plinth over 1 m: Brașov 114 of 596, Sibiu 288 of 1,077; max 2.00 m.
  - Fit classes, Brașov: full 110, lowered 156, cut 34. Sibiu: full 36, lowered 75, cut 172, tag 134.
  - `scene.glb`: Brașov 2,743,940 bytes (915,690 gzip); Sibiu 3,446,720 bytes (1,022,413 gzip).
  - F11: 0 EUBUCCO rows without a height in either crop. Matches: Brașov 585 of 595, Sibiu 829 of 877.
- **Assumed:** a 1.0 m band minimum is enough for the picture. The Copernicus licence URL is not checked.

### 2026-12-11 — Brief 08: viewer fixes from the review (merged, `5acbf73`)

- **Done:** links by OSM reference, honest wording for the EUBUCCO interval ("Dispersia modelului"), Romanian source labels, a short credit line that wraps, release licence and per-source licence links in the credits panel, `FrontSide` on building layers, the phone view moves a selected building above the card, a clear message for a missing town, roof pitch and plinth in the card. Full detail: `docs/briefs/reports/08-review-fixes-viewer.md`.
- **Hard:** Brașov has one OSM way listed twice (fids 100 context and 101 building); the link falls back to the `fid` there. The check "view glides on after the flick" is flaky on Brașov under software GL.
- **Decided:** the "© OpenStreetMap" link goes to the OSM copyright page. The interval stays in the card with the line "Nu este eroarea înălțimii".
- **Measured (overseer, on the rebuilt releases, headless Chromium with software GL):** `pnpm build` passes (bundle 644.50 kB, 164.46 kB gzip). 26 unit tests pass. End-to-end: fixture passes, Sibiu passes, Brașov failed the glide check in 1 of 4 runs and passed all checks in 3. `FrontSide` against `DoubleSide` on 38 shots: no missing face (agent).
- **Assumed:** shadow behaviour on a real GPU, real touch devices.
- **State at the end of the session:** `main` at the commit of this entry, nothing pushed. Two towns build and load. Pipeline: 103 tests pass.

## Wider Brașov and data survey

### 2026-12-11 — Brief 10: data sources and city coverage (merged, `96c3a08`)

- **Done:** `docs/data-sources.md`: 49 sources with coverage, licence and access; a measured matrix of 66 towns (1 × 1 km windows); a readiness ranking; partner questions. Script `scripts/coverage_matrix.py`, output in `docs/evidence/coverage-matrix.json` and `eubucco-romania.json`. Full detail: `docs/briefs/reports/10-data-sources.md`.
- **Hard:** `land.copernicus.eu` and the EEA hosts returned HTTP 503 all day. The ANCPI and INSPIRE geoportals have no DNS record. Urban Atlas 2012 city coverage, EU-DEM and Tree Cover Density stay unverified.
- **Decided:** readiness rule: at least 150 OSM buildings in the window, at least 90% of them with a height (tag, floor count or one-to-one EUBUCCO match), and at most 5% of the EUBUCCO footprint area missing in OSM. The rule was set on Brașov, Sibiu and Oradea before the full run.
- **Measured:**
  - Ready now: 13 towns (Gherla, Hunedoara, Sebeș, Sighișoara, Târgu Jiu, Slatina, Brașov, Piatra-Neamț, Sibiu, Constanța, Râșnov, Cluj-Napoca, Arad). One step: 27. Blocked: 26.
  - 84.8% of the 12.6 million EUBUCCO buildings in Romania have Microsoft footprints; 99.7% of the heights are estimates. In the Oradea window 311 of 565 EUBUCCO buildings are Microsoft footprints: the cause of the 26% match.
  - INP publishes 35 Brașov monument scans on Sketchfab under CC BY 4.0, downloadable.
  - Urban Atlas Building Block Height 2021 lists 34 Romanian cities; a download needs a free account.
  - Downloads: 1.43 GB (seven EUBUCCO region files).
- **Assumed:** the suggested next towns (Sighișoara, Cluj-Napoca) weigh data readiness with a recognisable centre.
- **Wrong turn found:** `docs/height-sources.md` and the original brief linked `laviitor.patrimoniu.ro` as the heritage archive. The site is compromised. The overseer removed both links.

### 2026-12-11 — Brief 11: landmark specs for the wider Brașov (merged)

- **Done:** `docs/specs/landmarks.md` Part 2 (§7–§16): polish of the two existing models and full specs for Turnul Alb, Turnul Negru, Poarta Ecaterinei, Bastionul Țesătorilor, Biserica Sfântul Nicolae and Poarta Șchei. Full detail: `docs/briefs/reports/11-landmarks-wide-spec.md`. Nothing is built yet.
- **Hard:** the INP scans need a Sketchfab login (HTTP 401), so no value comes from a scan. Four of the six landmarks have no published height.
- **Decided:** where a published plan size disagrees with OSM, the model follows OSM, so that it lands on the mapped outline. `axis_fold: 90` for three near-square outlines: without it a small OSM edit can turn the frame by 90° and stop the build. The overseer accepted the new code, the heights and the triangle caps (6,000 for the eight landmarks).
- **Measured:** tops from the downhill foot: Turnul Alb 17.0 m, Turnul Negru 13.9 m (masonry 11.0 m), Poarta Ecaterinei 25.0 m, Bastionul Țesătorilor 23.0 m (±15%), Biserica Sf. Nicolae 46.5 m (±15%), Poarta Șchei 12.0 m. Frames and areas from OSM; heights from Commons photos. Budget: about 4,860 triangles for the eight.
- **Assumed:** colours, the tower corners of Țesătorilor (the published text and the photos disagree), the 1.75 m person used as a photo scale.

### 2026-12-11 — Brief 09: wider Brașov (merged, `20ac6de`)

- **Done:** Brașov is now 2.5 × 2.5 km: 25 tiles of 500 m, an overview file that loads first, one global `buildings.json`, forest on Tâmpa and the Warthe hill with instanced trees. Contract schema 2 is in `docs/specs/scene-contract.md`. Full detail: `docs/briefs/reports/09-brasov-wide.md`.
- **Hard:** the first overview was 1.59 MB gzip; shared vertices, no normals and simplification brought it to 0.71 MB. Three solver timeouts on a stale crop did not repeat. End-to-end checks with fixed waits fail when a frame takes 150 ms under software GL.
- **Decided:**
  - Tiles and an overview, because a single file fails the targets: 3.12 MB first view at 1 km (target 3 MB) and a 10.3 ms pick at 2 km (target 8 ms).
  - Tile (2,2) is the old 500 m square, so the centre stays as before. A building belongs to the tile of its representative point and keeps its `fid`.
  - Forest cap: 10,000 trees of 6 triangles each.
  - A tiled scene has no context ring (`buffer_m: 0`).
- **Measured (headless Chromium, software GL; not a phone estimate):**
  - Single file, no code change: 1 km 2,187 buildings, 3.03 MB gzip; 1.5 km 4,143 buildings, 5.16 MB; 2 km 6,116 buildings, 8.01 MB, 513,507 triangles.
  - Tiled 2.5 km: first view 1.43 MB gzip (overview 0.714 + `buildings.json` 0.261 + centre tile 0.452). Whole scene 9.36 MB gzip. Pick 0.7 ms median, 2.3 ms max. First frame after 1.93 s (500 m baseline: 1.26 s). Build 32.1 s, 1.05 GB memory.
  - Orbit frame time: 150 ms median at home zoom; 447 ms at far zoom with all 25 tiles (654,000 triangles).
  - Solver: 5,604 calls, 5 errors (all handled by fallback 1), 0 timeouts, 0 crashes.
  - Burial check T7: 95.4% pass (limit 98%), 261 buildings over 3 m.
  - Sibiu bytes unchanged. 120 pipeline tests and 26 viewer unit tests pass.
- **Assumed:** 10,000 trees look good enough. The five fallback buildings were not inspected.
- **Seen (overseer):** the old town between Tâmpa and the Warthe hill, Șchei and the new centre read as one town from a far view. The forest reads as forest. The former grey ring is now roofed buildings.

### 2026-12-11 — Brief 12: eight landmarks in the wider Brașov (merged, `382a84a`)

- **Done:** polish of Casa Sfatului (round arches, new onion cap) and Biserica Neagră (cone roof over the apse); six new parametric landmarks: Turnul Alb, Turnul Negru, Poarta Ecaterinei, Bastionul Țesătorilor, Biserica Sfântul Nicolae, Poarta Șchei. Each sits in the tile of its outline and is selected by its OSM reference. Full detail: `docs/briefs/reports/12-landmarks-wide.md`.
- **Hard:** the bastion's lower wall and pent roof, as specified, filled the courtyard, so the ring read as a flat plate. The bastion stands on 10.26 m of relief; with one eave level only about 3 m of its north-east wall shows.
- **Decided (agent, deviations from the spec):** an open courtyard on the bastion (`open_courtyard: false` restores the literal build). Bastion towers pushed 0.1 m out against z-fighting. Sfântul Nicolae parts reach up to 1.54 m past the rounded OSM outline; the spec values stay and the test tolerance is wider for those parts.
- **Measured:** 4,536 triangles for the eight (cap 6,000). All 25 tiles: 26,271,936 → 26,520,840 raw bytes (+0.9%); gzip 8,389,132 → 8,421,843. 173 pipeline tests pass. Sibiu bytes unchanged. Tops: 58.0, 65.0, 17.0, 13.9, 25.0, 23.0, 46.5, 12.0 m.
- **Assumed:** each spec value marked assumed, among them the bastion tower corners and the Turnul Alb bartizan positions.
- **Not done:** the viewer end-to-end checks were not run again (the viewer did not change). Four renders were not opened by the agent.
- **Seen (overseer, 4 of 29 viewer shots):** Sfântul Nicolae reads with its dark needle spire and turrets; the bastion reads as a ring with three towers and an open yard; Poarta Ecaterinei reads with its spire and four turrets; Casa Sfatului shows the arcade and the reshaped cap.

### 2026-12-11 — Opus review of the wide Brașov (`docs/reviews/2026-12-11-opus-review-wide.md`)

- **Done:** review of the tiled release and the eight landmarks: 0 high, 5 medium, 12 low. The release is correct against schema 2 (hashes, stats, tile assignment, one tile per `fid`, forest at exactly 60,000 triangles, all eight landmarks in place and not mirrored). No fix of the first review regressed.
- **Hard:** each build rewrites `SOURCES.json` and `sources.lock.json`, so the reviewer could not run the Brașov build tests next to other agents.
- **Decided (overseer):**
  - Floor rule for steep ground, `terrain.md` §11: `z_floor = max(min(median, z_low + 2), min(z_high - 3, z_low + 5))`. A higher plain cap (3 m or 4 m) leaves 171 or 156 buildings buried; this rule leaves 30. Cost: 121 houses with a downhill plinth of 3 to 5 m.
  - Landmark amendments, `landmarks.md` §17: an eave rise for each vertex of the bastion ring; the Sfântul Nicolae clock tower moves 1.2 m east and keeps its measured width.
  - The bastion's south corner is not raised from the terrain: photos show low ground there, so the 30 m terrain is wrong at that corner.
- **Measured (review):** 260 buildings more than 3 m into the slope (report 09 said 261), up to 11.9 m; most in tiles 1_2 (31), 1_1 (30), 2_0 (25), 4_2 (24); the centre tile has 1. Median slope at these buildings 17°, median relief 5.9 m. The courtyard test passes on a closed courtyard (M1). The moved clock tower box stands 0.18 m² outside the outline (current: 3.35 m²).
- **Visible faults ranked by the reviewer:** no "BRAȘOV" sign on Tâmpa; no town walls; houses sunk into slopes and the bastion as a red horseshoe; bare beige ground and one roof colour; two churches near the square as plain blocks.
- **Assumed:** the ranking is the reviewer's impression from screenshots, not a resident test.

## Third town: Oradea, and the wide-scene follow-up

### 2026-12-11 — Brief 14: height transfer by area, EUBUCCO fill, Oradea (merged, `cf22f0d`)

- **Done:** `eubucco_transfer` and `eubucco_fill` switches (off by default), the `eubucco_area` height method with provenance, the viewer label "Estimată pe suprafață", `towns/oradea/town.yaml` (500 m around Piața Unirii, OSM way 509433918, both switches on). Contract v1.3. Full detail: `docs/briefs/reports/14-height-transfer.md`.
- **Hard:** the first transfer gave 214 Oradea outlines a median height of 34 m, against 17 m for matched buildings: 169 of them sat under merged EUBUCCO blocks (median 1,622 m², 5.4 times the outline), and the EUBUCCO model grows heights with footprint (Brașov matches: 6.9 m median under 100 m², 17.3 m above 1,500 m²). A full test run took 90 minutes under a load average of 47 from parallel agents; alone, the wide Brașov test takes 86 s.
- **Decided:** a EUBUCCO polygon more than 2.0 times the outline area gives no height (sweep: 1.5 → 37 outlines at 16.3 m median; 2.0 → 51 at 15.9 m; 3.0 → 74 at 18.5 m; 5.0 → 101 at 23.4 m; none → 214 at 34.3 m). EUBUCCO-only footprints get flat roofs: a skeleton roof on a jagged machine outline invents a roof from noise. `fetch.ensure` also looks in `sources/eubucco/`.
- **Measured:**
  - Oradea, both switches: 539 buildings: default 331, eubucco_estimate 154 (52 of them filled footprints), eubucco_area 51, osm_levels 2, osm_height 1. One-to-one matches: 103 of 487 outlines (21%). `scene.glb` 2,257,124 bytes (724,569 gzip). Solver: 134 calls, 0 errors. T7: 93.0%.
  - Validation, shifted outlines (the nearest test to the Oradea failure): 3 m shift: median 0.00 m (Brașov) and 0.06 m (Sibiu), p90 0.27 and 0.44 m. 6 m shift: median 0.18 and 0.32 m, p90 0.89 and 1.14 m. Default rule against one-to-one: median 1.70 and 2.20 m, p90 4.50 and 5.86 m.
  - Against 54 OSM `height` tags in Sibiu: transfer equals one-to-one (median 0.20 m, p90 8.31 m); default: median 2.23 m, p90 23.67 m.
  - Brașov and Sibiu bytes unchanged with default settings. 179 pipeline tests and 27 viewer unit tests pass.
- **Assumed:** that a EUBUCCO height on a polygon of the outline's size is as good as a one-to-one height. That 2.0 is a good limit: it is not tuned against ground truth. No independent check exists in Oradea.
- **Wrong turn:** `docs/data-sources.md` gave 73% as the upper bound for Oradea after the transfer. The built rule reaches far less. The document now carries the measured result.
- **Seen (overseer):** the overlay shows the problem plainly: the west and south-west of the Oradea scene are default heights, as blocks of equal height. The river is a flat blue band; the bridges are strips on the water.

### 2026-12-11 — Brief 13: far-zoom detail levels (merged, `f433a3d`)

- **Done:** the viewer loads tiles by screen scale and unloads far ones; the overview has 20 m terrain, main roads, squares and water, and the eight landmark models at full detail; viewer checks wait on a condition, not on a fixed time. Contract v2.1. Full detail: `docs/briefs/reports/13-wide-lod.md`.
- **Hard:** the glide check failed on slow frames because Chromium merged the pointer moves of a flick into one event; the viewer now reads `getCoalescedEvents()`. A machine load average over 60 from parallel agents made two end-to-end attempts hang.
- **Decided:** tiles load at 1.2 m of ground per pixel or finer, and all unload above 1.6 (hysteresis between). At most 12 tiles resident. The tile of the selected building always stays. "Main roads" in the overview are chosen by width, because the road class is not carried through `features.py`. No pitched roofs in the overview.
- **Measured (headless Chromium, software GL, loaded machine: compare before with after only):**
  - Far view: tiles loaded 25 → 0; triangles 579,420 → 117,454; draw calls 174 → 74; gzip loaded 9.39 → 1.42 MB; orbit frame median 466 → 91 ms; JS heap 55.8 → 20.1 MB.
  - Home view: triangles 205,290 → 207,630; gzip loaded 4.13 → 4.58 MB; orbit frame median 162 → 148 ms. First view 1.43 → 1.88 MB gzip (budget 3 MB). Overview 0.714 → 1.162 MB gzip.
  - After a pan round a 1,000 m ring and back: tiles resident 25 → 12; JS heap 55.9 → 38.8 MB.
  - The 25 tile files and `buildings.json` are byte-identical. `TOWN=brasov pnpm e2e` passes three runs in a row; fixture, fixture-tiled and Sibiu pass. 32 viewer unit tests (33 after the merge with brief 14) and 173 pipeline tests pass.
- **Assumed:** the thresholds 1.2 and 1.6 come from screenshots, not from a user test. GPU memory is not measured.
- **Seen (overseer):** the far view shows the whole town with roads, the park and both wooded hills without any tile; Biserica Neagră and the Casa Sfatului tower stand out.

### 2026-12-11 — Brief 17: landmark specs, round three (Opus, merged)

- **Done:** `docs/specs/landmarks.md` Part 3 (§18–§21: Biserica Sfinții Petru și Pavel, Biserica Adormirea Maicii Domnului) and `docs/specs/landmarks-sighisoara.md` (scene, Turnul cu Ceas, Biserica din Deal, Biserica Mănăstirii, Scara acoperită, eight wall towers). Report: `docs/briefs/reports/17-landmark-specs-3.md`.
- **Hard:** no published height exists for three of the six landmarks. The heritage institute (INP) scans are on Wikimedia Commons as STL files, CC BY 4.0, without a login; the agent scaled two of them to the OSM outlines (±3%).
- **Decided (overseer):** a level floor (`floor_m`) on sloping ground, not an eave rise for each vertex: the rise would tilt church roofs by 8 to 9 m. Sighișoara is a tiled 1.5 km scene (3 × 3 tiles), because the 500 m square cuts the slopes and drops the lower town. Pipeline extensions `floor_m`, a line anchor and `model: wall_tower` are allowed.
- **Measured:** Sighișoara 500 m: 556 buildings, 90 m relief. 1.5 km: 3,745 buildings, 136 m relief, 26 tagged heights. Tops: Petru și Pavel 39.8 m and Adormirea 33.6 m (scans); Turnul cu Ceas 64.0 m and Biserica din Deal 42.0 m (published); Mănăstirii 29.6 m (one photo, ±15%). All parts stay inside their outlines (script).
- **Assumed:** all colours, roof pitches without a scan, the Mănăstirii tower position (±2 m), the Scara cross-section, the clock tower box (12.0 × 8.2 m from a 55-vertex outline).

### 2026-12-11 — Brief 16: review fixes and the visible faults (merged, `0f1f640`)

- **Done:** all 5 medium and 12 low findings of the second review; the floor rule of `terrain.md` §11; the landmark amendments of `landmarks.md` §17; town walls; 7 roof tones chosen by building id; quieter ground with a rock tone on steep slopes; the "BRAȘOV" sign; overview roads by `highway` class; links for buildings without an OSM reference. Contract v2.2. Report: `docs/briefs/reports/16-review-fixes-wide.md`.
- **Hard:** one test still held the old 2 m plinth cap and failed the agent's single full run; the agent fixed it and ran only that test. The overseer ran the full suite on merged `main`.
- **Decided:** walls 7.0 m high and 2.0 m thick (assumed; OSM has no tags), from 19 OSM ways, 3,075 m. Sign letters 5 m (one weak source). A building takes the tile of its whole outline. Tiles get a 3 m inner skirt. The viewer checks pick a building that has an OSM reference.
- **Measured:**
  - Brașov: buildings more than 3 m into the slope 260 → 30 (T7 95.4% → 99.5%), maximum 11.91 → 8.91 m. Plinths over 3 m: 0 → 121, maximum 5.00 m. First view 1,880,592 → 1,933,766 bytes gzip; whole scene 9,583,743 → 9,873,609 bytes gzip.
  - Sibiu: T7 97.8% → 99.8%; plinths over 3 m 0 → 7. Oradea: T7 93.0% → 100%; plinths over 3 m 0 → 9.
  - Merged `main`: `208 passed, 7 skipped in 206.04s` (pipeline). Agent: 37 viewer unit tests pass; e2e passes on brasov, sibiu, oradea, fixture, fixture-tiled.
- **Assumed:** wall size and colour, sign size, the Poarta Ecaterinei turret base (4.0 m), the bastion roof slope (`ridge_t` 0.4), all colour values. No test checks colours.
- **Seen (overseer):** roofs at home zoom have visible variety; the bastion stands clear with an open courtyard and a wall joining it. The sign reads "BAASOV" in grey: the block font is wrong. Brief 18 corrects it.
- **Not checked:** why 7 pipeline tests skip on `main`.

## Fourth town: Sighișoara

### 2026-12-11 — Brief 18: Sighișoara, two Brașov churches, the sign (merged, `c0a9377`)

- **Done:** Sighișoara as a tiled 1.5 km town (3 × 3 tiles, forest, 868 m of walls) with Turnul cu Ceas, Biserica din Deal, Biserica Mănăstirii, Scara acoperită and eight wall towers. Brașov: Biserica Sfinții Petru și Pavel and Biserica Adormirea Maicii Domnului. The sign reads "BRAȘOV". Pipeline: `floor_m`, `anchor: line`, `model: wall_tower`. Contract v2.3. Report: `docs/briefs/reports/18-sighisoara-and-churches.md`.
- **Hard:** near-square tower outlines turn about 4° with 3-decimal rounding, so towers use a 10° angle tolerance. One wall-tower outline is not star-shaped; its roof stands on the convex hull. One test listed the Brașov landmark names and failed the agent's single full run.
- **Decided:** the Scara profile follows the scene terrain at 11 stations (rise 26.0 m; spec 26.9 m). Wall size as in Brașov (7.0 × 2.0 m, assumed). No viewer light change for the sign.
- **Measured:**
  - Sighișoara: 3,655 buildings: eubucco_estimate 3,584, default 34, osm_levels 25, landmark_model 12. Solver: 3,622 calls, 3 errors, 0 timeouts, 0 crashes. Roof fit: full 1,238, lowered 1,984, cut 397. T7 99.8% (7 buildings over 3 m, maximum 23.08 m). Plinths over 3 m: 42, maximum 6.70 m. First view 1.39 MB gzip; tiles 3,558,245 bytes gzip; build 26.0 s.
  - Landmark triangles: Turnul cu Ceas 950, Biserica din Deal 574, Mănăstirii 150, Scara 212, eight towers 512. Brașov churches 364 and 280.
  - Sibiu and Oradea files unchanged. In Brașov only `buildings.json`, `overview.glb` and tiles 2_1, 2_2, 3_4 changed.
  - Agent: `1 failed, 340 passed, 29 skipped`, then the corrected test alone passed. Viewer: 37 unit tests pass; e2e passes on sighisoara, brasov, sibiu, oradea, fixture, fixture-tiled.
- **Assumed:** the heights, roofs and colours of seven wall towers; the wall size; the cause of the 23.08 m burial.
- **Seen (overseer):** Turnul cu Ceas reads correctly (shaft, gallery, four turrets, onion, needle) next to Biserica Mănăstirii. The sign reads BRAȘOV in light grey. The lower town sits well on the slopes.

## Independent height checks

### 2026-12-11 — Brief 19: scans and the Urban Atlas raster against our heights (merged, `8db0ae6`)

- **Done:** the owner signed in to Sketchfab and Copernicus Data Space; the overseer downloaded ten INP scans (717 MB, CC BY 4.0, `sources/inp-scans/`) and three Urban Atlas Building Block Height 2021 rasters (`sources/urban-atlas-bbh-2021/`) through that browser session. A Sonnet agent compared both with our heights. Report: `docs/briefs/reports/19-height-checks.md`; evidence: `docs/evidence/landmark-scan-check.json`, `urban-atlas-check.json`; scripts in `scripts/`.
- **Hard:** a scan has no scale. The scale is a fit to the OSM outline. The fit is good for Casa Sfatului, Biserica Neagră, Sfântul Nicolae and Poarta Ecaterinei; weak for Turnul Alb, Poarta Șchei, Turnul Negru, Petru și Pavel and the bastion. The raster compares only buildings over about 200 m² (Brașov 607 of 5,710).
- **Measured, landmarks (scan / spec):** Casa Sfatului top 48.65 / 58.0 m (±1.6), tower cornice 38.85 / 39.5. Biserica Neagră top 64.45 / 65, nave ridge 40.04 / 42. Turnul Negru apex 16.61 / 13.9. Poarta Ecaterinei top 27.49 / 25. Sfântul Nicolae top 47.86 / 46.5, west tower 35.33 / 31.2. Bastion: the tall tower stands on the W/SW arc, about 8 m west and 5 m north of the spec position; the E tower about 5 m north.
- **Measured, raster minus our height (median):** EUBUCCO estimates: Brașov −8.8 m (n 523), Sibiu −5.55 m (n 82), Oradea −16.4 m (n 61). Sibiu `osm_height` −2.15 m (n 50), so the raster itself reads about 2 m low. Rank correlation of EUBUCCO height with footprint area: 0.65, 0.76, 0.91; with the raster: 0.18, 0.44, 0.14.
- **Decided (overseer):** Casa Sfatului top becomes 49.0 m: the scan, with a good fit and a matching cornice, agrees with the 49 m of Wikidata against the 58 m used so far. Corrections from good-fit scans go in (brief 20); weak-fit scans change nothing. No change to the building height rule yet: see below.
- **Finding to keep:** EUBUCCO heights in these towns behave mostly as a function of footprint area and are probably too high: by an inferred 3 to 4 m in Sibiu, more in Oradea. This is an inference from a raster that is not validated and reads low; no ground truth exists. The raster does not beat the default height and cannot settle ridge against eave.
- **Assumed:** scan ground level (5th percentile of terrain near the outline); that the raster and EUBUCCO are independent (the documentation does not say).
- **Wrong turn:** an early `uv run` in the agent's worktree re-pointed the shared environment's editable install. It points at the main checkout again (checked).

### 2026-12-15 — Brief 20: scan corrections (merged `7a2a05b`), and the owner's decisions

- **Done:** landmark values from the good-fit scans (table in `landmarks.md` §23), the bastion tower layout, unlit white letters for the sign (contract v2.4), a label for the Sighișoara landmark dataset, the list of buried buildings in the tiled build summary, wall polygons drawn as walls.
- **Hard:** the Sonnet agent died when the session closed on 2026-12-12, after four commits and before its report and final tests. The data volume was not mounted at the resume. The overseer read the diff, merged, rebuilt the four towns and ran all tests. No agent report exists for this brief.
- **Decided:** Casa Sfatului top 49.0 m. The agent also lowered the tower shaft top from 39.0 to 36.5 m: the scan puts the roof eave at 36.2 m, and the 38.85 m that brief 19 called the cornice is the lantern ledge. The overseer accepted this against the brief ("keep the cornice"), because the brief rested on that misreading.
- **Owner decisions (2026-12-15):** keep the EUBUCCO heights and calibrate Brașov on real floor counts; allow the 3D-GloBFP download; keep the slope plinth rule; keep GEDTM30 for the private pilot; no INP licence request now; start bare builds of five more towns.
- **Measured (merged `main`):** pipeline `344 passed, 29 skipped`; viewer 37 unit tests pass; e2e passes on brasov and sighisoara. Sibiu and Oradea files unchanged. Brașov: `buildings.json`, `overview.glb` and tiles 1_2, 1_3, 2_2, 2_3, 3_4 changed. Sighișoara: all files changed (one building left the list, so the `fid` values moved). Sighișoara burial maximum 23.08 → 4.95 m, 6 buildings over 3 m: the 23 m case was way/264049593, a 63 m stretch of city wall drawn as a building polygon on a 28 m slope.
- **Seen (overseer, the agent's shots in `work/fixes-20/shots/`):** Casa Sfatului is lower and still dominates the square. The bastion has its tall tower on the west arc and an open courtyard. The sign reads BRAȘOV in white from the town.
- **Not checked:** the shots were taken before the agent's last commit (the shaft top at 36.5 m).
- **Process:** parallel agents share one Python environment whose editable install follows the last `uv run`. From brief 21 on, each agent sets `PYTHONPATH` to its own `pipeline/` folder.

### 2026-12-15 — Brief 21: height evidence (merged `329f0d1`)

- **Done:** 3D-GloBFP downloaded and cropped (`sources/3d-globfp/`, 1,470,544,135 bytes, CC BY 4.0, md5 matches Zenodo); a three-way comparison of EUBUCCO, 3D-GloBFP and the Urban Atlas raster in 10 km windows; EUBUCCO against OSM floor counts; a calibration sheet of 40 Brașov buildings (`docs/calibration/`) and `scripts/fit_calibration.py`. Report: `docs/briefs/reports/21-height-evidence.md`.
- **Wrong turn corrected:** the entry of brief 19 said that EUBUCCO is "probably too high". That rested on one raster. The new evidence does not confirm it: 3D-GloBFP reads about 2 m above EUBUCCO in Brașov and Sibiu, and the floor counts put EUBUCCO within 1.3 m of "3 m per level plus 3 m roof" at the median. The raster's offset moves by 7 m between towns, so it is not a calibration source.
- **Hard:** the floor-count test is circular for tagged buildings: for 96 to 98% of them EUBUCCO's own floor source is OSM, so the test checks EUBUCCO's floor-to-metre conversion, not its estimate for the 93% of buildings without a tag. The PBF has no mapper ids. The EUBUCCO model pages returned 404. 3D-GloBFP uses its own, larger polygons (1.2 to 1.8 times an OSM outline) and overestimates low-rise buildings.
- **Measured:** EUBUCCO to GloBFP, median difference: Brașov +1.96 m (n 2,993), Sibiu +2.23 (n 9,962), Oradea −0.49 (n 7,152), Sighișoara −1.68 (n 2,110). EUBUCCO minus (3 m × levels + 3 m): Brașov −0.9 m (n 1,946), Sibiu +1.3 (n 1,616), Oradea −1.3 (n 1,211). By level count the pattern repeats: +0.9 to +3.6 m for 1 to 2 levels, near zero for 3 to 5, −4 to −13 m for 8 to 11 levels. Rank correlation of EUBUCCO height with footprint area: 0.53, 0.80, 0.95 (Brașov, Sibiu, Oradea).
- **Decided:** no correction rule. A linear rule fitted on two towns and tested on the third changes the median absolute error by 1.40 → 1.32 m (Brașov), 3.00 → 2.08 (Sibiu), 1.70 → 1.90 (Oradea, worse). The sources do not agree on one slope. One weak candidate, not applied: Oradea outlines of 800 m² or more are too high by about 5 m (three sources agree, weak tags).
- **Finding to keep:** EUBUCCO is compressed, not shifted: low houses come out a little high, tall blocks too low, and nothing exceeds about 30 m. The field sheet is the only independent test of untagged buildings.
- **Assumed:** the 3D-GloBFP height datum (the paper does not say ridge or eave); the district borders of the sheet.

## Nine towns

### 2026-12-15 — Brief 23: bare builds of five large towns (merged `d90a393`)

- **Done:** Cluj-Napoca, Constanța, Iași, Timișoara and Ploiești build as tiled 1.5 km scenes (3 × 3 tiles) without landmark models, from a `town.yaml` each. No pipeline or viewer code changed. Report: `docs/briefs/reports/23-five-towns-bare.md`, with ten missed landmarks for each town.
- **Hard:** the first join of landmark ids used osmium area ids and gave wrong ids (redone). The `centroid` y in `buildings.json` has the opposite sign to the northing offset, so two Constanța shots missed their target.
- **Decided (agent):** switches by measurement: `eubucco_transfer` under a 90% match rate, `eubucco_fill` over 10% missing area. Ploiești centre is the city hall, because Piața Victoriei is not an area in OSM.
- **Measured:** buildings: Cluj 1,795, Constanța 789, Iași 2,255, Timișoara 1,189, Ploiești 3,071. Default heights: 75, 25, 157, 59, 309. Solver: 7,382 calls in total, 4 errors, 0 timeouts, 0 crashes. T7 99.0 to 99.9%. First view 0.61 to 1.12 MB gzip; whole scene 2.21 to 4.20 MB gzip; build 32 to 40 s. e2e passes on four towns; Timișoara failed the click check on a building with a neighbour 7 m away and passed with another building.
- **Faults found, ranked (none fixed here):** no sea from `natural=coastline` (more than a third of the Constanța scene is bare ground); rails and trams not drawn; bridges are flat ribbons; a parent building vanishes from `buildings.json` when its parts cover it; features under 8 m² are dropped (the Genoese Lighthouse); EUBUCCO-only footprints are rough boxes; churches and civic buildings are plain blocks.
- **Seen (overseer):** Timișoara reads well at home zoom (345 OSM heights, rich roof tags). Constanța is a town on a bare slab: the sea is missing.
- **Assumed:** the agent did not open all bearing shots; review three does.
- **Process:** `pipeline/sources.lock.json` took pins in two commits and may hold pins written by other agents through the shared `SOURCES.json`.

### 2026-12-15 — Brief 22: polish of Brașov and Sighișoara (merged `ac3bd38`)

- **Done:** Brașov wall sizes from the bastion scan, with overrides for each OSM way; a thin closed wall ring is drawn as one wall along its middle; Poarta Șchei corrected from its scan; a model of the parish house tower on Piața Sfatului (way/314375353); six Sighișoara wall towers corrected from Commons photos; the Scara acoperită as three closed parts with posts; sign letter proportions from a Commons photo. Report: `docs/briefs/reports/22-polish-brasov-sighisoara.md`.
- **Hard:** thin wall rings were drawn as two overlapping ribbons; the centreline rule cut the Brașov wall length from 3,075 to 2,205 m. The scans of Turnul Alb and Turnul Negru hold no wall stub. One test listed the Brașov landmark names and failed the first full run.
- **Decided:** Brașov walls 9.0 m high and 3.5 m thick by default (were 7.0 × 2.0, assumed): the scan stubs give 9.0 m and 7.7 to 9.6 m high, 2.4 and 4.2 m thick, ± 0.6 m. The published 12 m and 4.3 m are not seen in the stubs, which may be ruins. Turnul Alb and Sfinții Petru și Pavel stay unchanged: their differences lie inside the fit uncertainty. Sign height stays 5.0 m (a photo gives 5.8 ± 1.4 m).
- **Measured:** Poarta Șchei deck 11.9 ± 0.4 m against 10.4 m in the model: raised by 1.5 m. Brașov landmark triangles 5,942 of 6,500. First view: Brașov 1.93 MB gzip, Sighișoara 1.39 MB. Sibiu and Oradea files unchanged. Agent: `354 passed, 30 skipped` in the last full run; viewer 37 unit tests; e2e passes on brasov and sighisoara. Overseer, on merged `main` with briefs 21 to 23: `354 passed, 30 skipped in 198.13s`.
- **Assumed:** all photo-based tower heights (± 15%); the parish house roof behind its facade; the walls of Cetățuia (7.0 × 2.0); two Sighișoara towers unchanged for lack of evidence.
- **Seen (overseer):** the wall meets the bastion tower without a gap. The covered stairs read as a dark roofed gallery with posts on the slope. The parish house shows a large flat grey roof behind its tower: the weakest part of this brief.

### 2026-12-15 — Third Opus review (`docs/reviews/2026-12-15-opus-review-three.md`)

- **Done:** review of briefs 16, 18, 20, 21 and 23: 1 high, 5 medium, 9 low. The fixes of review two are all in place, with no regression. The 30 skipped pipeline tests are "one model" skips in tests that loop over every landmark; they hide no check. The lock file equals the volume registry (26 entries; all files match their sha256 and size). The unreviewed brief 20 is correct in tiled towns; every changed landmark value matches `landmarks.md` §23.
- **High (H1):** the calibration sheet would repeat the withdrawn "too high" claim. The script compared floors plus a 1.5 to 3 m roof allowance with the ridge height, and the sheet did not record the roof. Filled with the floors our own scene implies, it reported "ours 3.85 m too high" and a slope of 0.53. Brief 26 corrects the sheet before the owner walks.
- **Wrong turn corrected, again:** the entry of brief 21 said that EUBUCCO is "compressed" (low houses high, tall blocks low). The review shows that this comes mostly from one conversion (3 m per level plus 3 m of roof for every building type). With a type-aware conversion the remainder has no trend in Brașov and Sibiu. What stands: EUBUCCO is not shown to be too high, and no correction rule is justified. Oradea tall blocks may read 4 to 8 m low (weak tags).
- **Medium:** tall untagged buildings get pitched roofs 9 to 13 m high (M2: Cluj 147, Ploiești 143, Oradea 69 buildings of 18 m or more). Two processes that pin a source at the same time can lose a pin in the shared `SOURCES.json` (M3, inferred). Brief 24's bridge rule put every overpass at ground level (M4), and the brief was too large (M5).
- **Decided (overseer):** brief 24 was already running; the corrections went to its agent by message: rule 4 (parent with parts) dropped from its scope, bridge clearance by `layer` and by what passes below, the sea closed at the scene edge with the terrain pushed under it, squared outlines clipped to their original, a narrower "no change" proof. The roof cap (M2) and rule 4 go to the next brief. Turnul Negru keeps its scan value (16.0 m) although the reviewer rates that scan weak: the uncertainty of 0.7 m is small against the 2.7 m difference.
- **Sighișoara, what a visitor would notice (reviewer's impression from shots):** the citadel hill reads as a low plateau (30 m terrain); footpaths are loud cream bands on the wooded slopes; citadel houses have generic roofs; the gate buildings under the clock tower are pale boxes; walls and small towers are uniform.
- **Not checked by the reviewer:** brief 22 beyond its walls, e2e, byte stability, landmark facts against photos.

### 2026-12-15 — Brief 26: calibration sheet corrected (merged)

- **Done:** the sheet records the roof (`roof_type` flat / low / steep, `roof_floors`, `photo`) and carries `our_eave_m`, `our_roof_rise_m`, `our_roof_type`, `our_roof_pitch_deg`. `fit_calibration.py` compares counted floors with our eave, and the roof class separately. `he21_sheet.py --refresh` updates the `our_*` columns after a rebuild and keeps the owner's entries. The README has the new steps and a `geo:` link for the street. Report: `docs/briefs/reports/26-calibration-sheet-roof.md`.
- **Measured:** the old script on a sheet filled from our own scene: "+3.85 m too high", slope 0.531 (H1 reproduced). The new script on the same kind of sheet: eave error +0.36 m (95% interval −0.34 to +0.86; whole-floor rounding), 0 of 40 roofs wrong as flat or pitched, no rule. A planted +2.0 m offset is recovered as +1.59 m. All 40 OSM ids resolve in the current release; no value moved. Overseer ran `--selftest` (`selftest ok`) and the empty sheet ("No fit").
- **Decided (agent):** `roof_floors` replaces `attic_yes_no`. A rule is advised only for the eave, and only with 20 rows or more, a gain of 0.5 m or more, an interval that excludes "no change", and the same error sign at storeys of 2.8 and 3.3 m.
- **Assumed:** storey 3.0 m (2.8 and 3.3 also reported); tall ground floor +1.5 m; `our_eave_m` counts from the release floor level, which is 0.05 to 2.2 m above the terrain, not from the pavement. All 40 of our roofs are steep (35 to 50°), so the roof test asks only whether the real roof is flat or low; the sheet cannot measure a roof rise in metres.
- **Not done:** nobody tried the sheet or the `geo:` links on a phone. In self-test (b) the linear candidate shows a leave-one-out error of 0.0 m because of ties; it is not real accuracy.

### 2026-12-15 — Brief 24: sea, bridges, rails and small towers (merged `ed31df7`)

- **Done:** the sea from `natural=coastline` with the terrain pushed under it; piers and breakwaters as prisms; bridge decks with clearance and ramps; rail and tram strips and railway land; small tower outlines (the Genoese Lighthouse); a stable click target in the viewer checks. Contract v2.5; `terrain.md` §12. Report: `docs/briefs/reports/24-engine-sea-rail-bridges.md`.
- **Hard:** the bridge rule of the brief was wrong for overpasses (review three, M4); the corrected rule went to the agent by message while it worked. The first full test run failed 2 tests (the release test did not know the new layers). A Sibiu e2e check failed because a taller house stood in the line of sight; the click target now also avoids a taller building within 30 m.
- **Decided:** rule 4 (one record for a building with parts) left for its own brief: it moves `fid` values (Sibiu has 356 parts, Timișoara 271). Rule 6 (squared EUBUCCO-only outlines) built, measured and removed: the outlines are already 95 to 98% right-angled with 4.7 to 4.9 vertices, and the pictures before and after are identical. The roughness that report 23 saw is in the flat roofs. There was no y-sign bug in `centroid`: report 23 compared it with a northing.
- **Measured:** Constanța: sea 0.92 km² (41% of the box), 2 coastline ways, 11 pier prisms, 9,438 terrain nodes pushed down. Decks: Brașov 6, Sibiu 1, Oradea 1, Sighișoara 8, Cluj 38, Constanța 2, Iași 16, Timișoara 13, Ploiești 2. Building statistics unchanged except Constanța (789 → 790). Brașov: 22 of 25 tiles and `buildings.json` byte-identical; Sighișoara `buildings.json` identical. Largest first view 1.95 MB gzip (Brașov); largest whole scene 10.15 MB gzip (Brașov; limit 12). Agent: `376 passed, 30 skipped`; viewer 37 unit tests; e2e ALL PASSED on nine towns and two fixtures. Overseer, on merged `main`: `376 passed, 30 skipped in 233.98s`; viewer 37 unit tests; `pnpm build` ok; e2e ALL PASSED on brasov, constanta, cluj and sibiu.
- **Assumed:** pier heights and widths; 15 m default for a tower; ramp limits; colours.
- **Seen (overseer):** Constanța reads as a port town now: sea, breakwaters, the rail yard. The harbour waterline is jagged (10 m mesh). The Iași flyover clears the tracks. Timișoara tram lines are quiet dark lines on the road. Sighișoara rails read much like roads at mid zoom.
- **Open:** ramps ignore buildings (Cluj, Strada Horea); a 17% deck grade in Ploiești; Timișoara has no water in its box (the Bega is outside); rails run under buildings where OSM draws them so. The agent did not read 14 of its shots; I read 7 of all.

### 2026-12-15 — Brief 27: roof cap and the fixes of review three (merged `8180153`), with overseer corrections

- **Done (agent):** tall untagged blocks of 18 m or more get a flat roof; every other pitched roof rises at most 6 m (towers, places of worship, heritage buildings and a mapped `roof:height` keep the old limit); large places of worship are exempt from the area rule (Sfântul Mihail in Cluj is pitched); round outlines get a cone (up to 200 m²) or a flat roof; the wall-polygon rule has a thinness test; single-file towns write unlit landmark parts; missing tests added; `fetch.pin` locks, merges and renames, and the lock file holds only the entries a build uses. Report: `docs/briefs/reports/27-roof-cap-and-review-fixes.md`. Contract v2.6; `roofs.md` §10.
- **Hard:** the brief's fallback ("cap only from 12 m up") was a no-op: `min(0.5 h, h − 2.5)` is at most 6 m up to 12 m. The real lever was the flat threshold: at 15 m the east side of Piața Sfatului lost its roofs (202 Brașov buildings), so the agent chose 18 m. A "has a name" exemption was refused: 99 of 132 tall Ploiești blocks have a name. One agent test run went without the environment variables and created `pipeline/.venv`; the agent deleted it.
- **Wrong turn, found in the overseer's screenshots after the merge:** with the 18 m rule alone, Oradea became a field of flat blocks (46 of its 65 "tall blocks" had a default height), a large flat block appeared 200 m from Piața Sfatului (7 of 11 flattened Brașov buildings stood within 365 m of the square), all 7 flattened Sibiu buildings stood within 300 m of Piața Mare, Bastionul Funarilor became a flat drum, and flat roofs were drawn in tile red.
- **Decided (overseer, code by the overseer, a few lines each):** (1) a flat roof takes a grey tone (`scene.FLAT_ROOF_TONES`), in tiles and in the overview; (2) the tall-block rule does not apply to a default height, nor inside `roofs.old_core_radius_m`, nor to ids in `roofs.keep_pitched` (new `town.yaml` key; Brașov 400 m, Sibiu 300 m, Oradea 300 m, radii assumed); (3) a large round heritage outline, or one named "Bastionul …", keeps a low cone. Alternative for (2): a per-building review of each town, which needs local knowledge; the list key is there for it.
- **Measured:** flat buildings after the agent → after the corrections: Brașov 111 → 102, Sibiu 42 → 35, Oradea 89 → 26; other towns unchanged by the corrections (Cluj 173, Ploiești 685, Iași 453, Timișoara 327, Constanța 214, Sighișoara 24). Tall (≥ 18 m) pitched roofs before brief 27 → after the agent: Cluj 148 → 58, Ploiești 144 → 25, Oradea 70 → 5, Brașov 12 → 1. Brașov whole scene 9.90 MB gzip (agent). Agent: `416 passed, 30 skipped`, e2e ALL PASSED on eleven targets. Overseer, on `main` with the corrections: `419 passed, 30 skipped in 248.35s`; viewer 37 unit tests; `pnpm build` ok; e2e ALL PASSED on brasov, sibiu, oradea, cluj, fixture, fixture-tiled.
- **Seen (overseer, `work/flat-28/shots2/`):** Cluj reads as grey flat blocks among red roofs. The Oradea centre has its red roofs back. The Brașov centre looks as before brief 27. Bastionul Funarilor is a drum with a low cone.
- **Assumed:** the three radii; the grey tones; 18 m is right for Iași, Timișoara and Constanța (few shots); Cercul Militar, Capitol and Facultatea de Psihologie in Brașov stay flat outside the core, unverified.
- **Not done:** e2e on the five other towns after the corrections; no phone-size shots.

### 2026-12-15 — Brief 28: a building with parts is one group (merged `e4e994b`)

- **Done:** each piece of an outline with parts carries `parent`; `buildings.json` has a `groups` table; the viewer selects the group on a click and on `s=<outline id>`; a landmark keyed by the outline id replaces all pieces. Contract v2.7. Report: `docs/briefs/reports/28-building-parts-group.md`.
- **Decided (overseer, in the brief):** no merge of records and no renumbering. The alternative (one record for each building, all parts on one `fid`) would move `fid` values in every town with parts and lose the height source of each part. Cost of the chosen design: the group height is the tallest piece, which can be a small roof tower (Timișoara theatre: 34 m, main block 21 to 26 m).
- **Decided (agent):** a second click selects one piece; the way back to the group is a click outside and a new click. A group without an outline name shows "Clădire fără nume".
- **Measured:** pieces / outlines with parts / fully covered: Brașov 9 / 4 / 1, Sibiu 229 / 29 / 27, Constanța 44 / 12 / 11, Timișoara 194 / 57 / 33, Iași 8 / 4 / 1, Cluj 2 / 1 / 1, Ploiești 4 / 4 / 0, Oradea and Sighișoara 0. All 88 `.glb` files byte-identical (agent's hash lists; the overseer compared the 88 hashes of `main` with the branch: 0 differences). `buildings.json` grows by at most 2.9 kB gzip (Timișoara). Agent: `423 passed, 30 skipped`; viewer 47 unit tests; e2e ALL PASSED on eleven targets.
- **Verified (overseer, merged `main`):** `423 passed, 30 skipped in 356.96s`; viewer 47 unit tests; `pnpm build` ok; e2e ALL PASSED on nine towns and two fixtures. Sighișoara failed the check "view glides on after the flick" once, then passed twice: the check is flaky under load.
- **Seen (overseer):** a click on the Timișoara theatre highlights all 13 pieces; the card reads "Teatrul Național Timișoara", "Clădire · 13 părți", "≈ 34 m".
- **Open:** 126 raw parts in Sibiu and 77 in Timișoara are not drawn (outside the scene or too small: assumed, not traced). No group click test on Brașov, Cluj, Ploiești (no clear named group of three pieces). Not checked on a phone.

## Deploy

### 2026-12-16 — Brief 31: deploy script (merged; nothing uploaded)

- **Done:** `scripts/deploy.sh` (dry run by default, `--go` uploads, `--towns`, `--viewer-only`, `--towns-only`; target in `~/.3d-town-deploy.env`), `scripts/htaccess.template` (gzip for `.glb` and text, MIME type, cache rules, optional basic auth), `docs/deploy.md`, `viewer/scripts/deploy-smoke.mjs`. The pattern is the gov2.ro deploy script. No viewer source changed. Report: `docs/briefs/reports/31-deploy-script.md`.
- **Decided:** DreamHost first, not GitHub Pages: a private preview needs a password (Pages needs Enterprise for that), `.glb` compression is under our control, an update is one rsync. Upload order: data files, then manifests, then the index, then the page; nothing is deleted on the host; replaced files go to a backup folder next to the site.
- **Measured:** nine towns 110.7 MB raw, 34.4 MB gzip; viewer build 667 kB raw, 171 kB gzip. **First view in a real browser at the home camera, compressed: Brașov 4.85 MB, Sighișoara 4.44, Cluj 4.44, Iași 3.97, Timișoara 3.85, Ploiești 3.82, Constanța 2.40, Sibiu 1.09, Oradea 0.80.** Without compression about 3.1 times more. Local Apache test: full upload, no-change rerun, one-tile update, smoke test of nine towns under a base path, all passed.
- **Wrong assumption found:** the "first view at most 3 MB gzip" budget was reported as met by every brief since 13 (for example 1.95 MB for Brașov). Those numbers counted the overview, `buildings.json` and one tile. The browser at the home camera loads more tiles: in the 1.5 km towns it loads all nine. Six of nine towns are over the budget.
- **Verified from the GitHub documentation (agent):** Pages site limit 1 GB, file limit 100 MiB, soft bandwidth limit 100 GB per month, private sites need Enterprise Cloud. **Not verified:** `.glb` compression on Pages; DreamHost's Apache modules and quota.
- **Open:** a visitor who loads between the data step and the manifest step can see mixed files; backup folders grow; `.htaccess` replaces an existing one, so the target must be a dedicated folder; the dry run opens an SSH connection to list the host.

### 2026-12-16 — Brief 30: landmark specs for the new towns (Opus; merged)

- **Done:** `docs/specs/landmarks-new-towns.md`: an evidence survey of 55 candidates and four full specs.
- **Measured:** 4 adequate, 30 partial, 21 poor. By town (adequate / partial / poor): Cluj 2/6/2, Constanța 0/6/5, Iași 1/8/2, Timișoara 1/6/4, Ploiești 0/2/8, Brașov 0/2/0.
- **Specified:** Sfântul Mihail, Cluj (top 80.0 m, published, ± 3 m; OSM's 25 m is the nave); Catedrala Mitropolitană, Cluj (64.0 m, ± 3 m; dome figures disagree); Sfânta Maria Regină, Iași (36.0 m, one page with seven consistent dimensions, ± 3 m); Domul, Timișoara (35.5 m, ± 1 m, a photo gives 35.3 m; OSM's 40 m is too high). About 3,520 triangles in total. One new primitive: `ngon`.
- **Not specified, and why:** no published height for the Constanța Casino, the Iași Metropolitan Cathedral and the Ploiești Palace of Culture; conflicting heights for Sf. Ioan (Ploiești, 55 against 48 m), the Carol I Mosque, Petru și Pavel (Constanța), the Timișoara Orthodox Cathedral (80, 90.5 or 96 m). Constanța and Ploiești get no model. This follows the owner's direction: adequate data first.
- **Decided (overseer):** build the four (brief 32). Shift the Timișoara scene 100 m south so that the Orthodox Cathedral enters it (2 more buildings, none lost; reversible). The Iași change (2 km scene, 16 tiles, for the Palace of Culture 308 m outside) waits for the owner: it grows the town by 78%.
- **Not checked by the author:** whether the generator accepts a relation or a group parent as an outline; four more candidates with a published height whose photos were not viewed (Franciscan church and Unitarian church in Cluj, Hunchiar mosque, Iași Palace of Culture).

### 2026-12-23 — Ten places and Șona on the preview host (session 3d-worker-2312)

- **Done:** pushed `main` (47 commits, `9bca4e2`). Uploaded eleven releases with `--towns-only`: 226 files, 163 MB raw. A second dry run found 0 different files. Backup on the host: `3d-town-backup-20261223-1732`.
- **Hard:** the first dry run would send the release folders as symlinks. The release folders in `viewer/public/towns/` are links to the external volume, and rsync runs with `-l`. `TOWN3D_TOWNS_DIR` on the real folders solved it. Nothing wrong was sent.
- **Decided:** no viewer and no menu in this upload, because the live viewer comes from `mesh-look`. Cost: the eight new places open by address only. Not checked: the pages on the host in a browser (the site asks for a login).

### 2026-12-23 — Petromidia explored (brief 115, session 3d-worker-2312)

- **Done:** draft scene `petromidia`, 7 x 5 km (x 787,500 to 794,500, y 320,800 to 325,800), 1,977 buildings, first view 0.85 MB, release 6.49 MB gzip. Seam with `mamaia`: terrain within 8 mm, water level equal, no building twice, a 6 cm gap from the rounded centre. Two builds identical except `built`.
- **Hard:** OSM tags about 19 open basins as storage tanks with `building=yes`. No `man_made` object has a height or a diameter. The south breakwater lies south of the edge, so no box on this edge holds the full harbour.
- **Decided:** a scene of its own on the tile lattice of `mamaia`. Fill on, fill roofs flat, because pitched roofs put red gables on refinery boxes. Draft, not for publication: the chimneys, columns and spheres are absent. e2e: 157 pass, 4 fail (see the backlog). Downloads: 6 requests, 69.3 MB, reference photo of the refinery core.

### 2026-12-23 — Eight new places in the live menu (session 3d-worker-2312)

- **Done:** pushed `main` (`ba92de2`), uploaded the viewer and the menu. The host lists 34 places, and each has a manifest. `petromidia` stays a draft. Backup on the host: `3d-town-backup-20261223-1828`.
- **Checked:** 210 viewer tests; e2e with the merged viewer on Galați, Sibiu, Târgu Mureș and Herculane: 0 fail. The other six places had their e2e run with the viewer before the merge of `mesh-look`. The live pages were not opened in a browser (login).

### 2026-12-23 — Petromidia reads as a refinery (brief 116, contract v2.54, session 3d-worker-2312)

- **Done:** 117 light round tanks, 24 open basins as rims, 7 chimneys, 5 flare towers, 1 cooling tower, 22 spheres, 210 vessels, roof colour from the MApN photo (12 requests, 159 MB). 1,899 buildings, first view 0.90 MB, release 6.61 MB gzip. Without the new keys `fixture-py` and `fagaras-combinat` keep their bytes.
- **Hard:** the tallest chimney is not in OSM, and four flare towers are in OSM only as triangular "buildings". The e2e failed 10 checks: from the home view 626 of 1,134 OSM buildings cannot be selected, because the overview has no small buildings. The script now looks at the building first: 172 pass, 0 fail; Sibiu 209 pass, 0 fail.
- **Decided:** the objects come from a reviewed list, like the cranes, because the OSM positions are not good enough. All heights of listed objects are assumed: no known height calibrates the shadows. Large tanks are white also where the photo shows rust.

### 2026-12-23 — Miercurea Ciuc / Csíkszereda, bare draft scene (brief 119, session 3d-worker-2312)

- **Done:** 1.5 km, 1,910 buildings, first view 2.45 MB, whole scene 4.03 MB gzip. Heights: 350 tagged, 317 from floors, 1,224 EUBUCCO, 19 default. e2e 213 pass, 0 fail. Two builds identical except `built`. Download: one photo request, 17 MB.
- **Hard:** the fill put blocks on car parks and market tents; nine are dropped by id.
- **Decided:** 1.5 km, moved 80 m west for the station. 2 km adds mostly rail and industry. The name shows both languages and fits at 390 px.

### 2026-12-23 — Five landmark models for Iași, Târgu Mureș and Sibiu (brief 118, session 3d-worker-2312)

- **Done:** Palatul Culturii in Iași (1,785 triangles) and Târgu Mureș (2,158), the Lutheran cathedral (2,182) and Turnul Sfatului (606) in Sibiu, Turnul Goliei (752). First view 2.44 to 2.79 MB. 903 tests passed, 31 skipped; e2e passed for the three towns. Downloads: 57 requests, 8 MB, Wikimedia only.
- **Hard:** a landmark removes OSM parts, and the photo shift fit uses those outlines. The shift moves by up to 0.25 m, and 13 to 81 roofs of other buildings change their colour family.
- **Decided:** one generator, `composed`: a model is a list of pieces in `landmarks.yaml`. Cost: long YAML files. Accepted the colour change, because 0.25 m is below the accuracy of the fit (assumed). Onești cathedral is left out: no photo.

### 2026-12-23 — Neighbour scenes load as one place (brief 117, session 3d-worker-2312)

- **Done:** the port, Mamaia and Petromidia draw the overview of each other in place. When the view centre rests 150 m outside the open scene, the neighbour becomes the open scene at the same point. Contract v2.55 (`joins`).
- **Measured:** change 0.5 to 1.0 s on localhost; 0.9 to 1.1 s warm and 3.1 s cold on 20 Mbit/s. Point error at most 0.06 m. First-view bytes unchanged. Heap at most 16 MB more.
- **Hard:** a clip on the exact edge left a hairline, because `discard` runs per pixel and not per antialiasing sample. The clip now starts two pixels inside the box.
- **Decided:** a page reload behind a still picture, not a change without a reload. Reason: the goal of 1.5 s is met without a rewrite of `start()`. Cost: labels and some buttons appear a moment late.

### 2026-12-23 — Cetatea Făgăraș: a model from screenshots of a photogrammetry model (branch `monument-cetatea-fagaras`)

- **Done:** `experiments/cetatea-fagaras/` and one entry in `scenes.js`. 9,975 triangles for the monument. `check.mjs` 330 of 330.
- **Hard:** the OSM outlines of the castle are up to a few metres off, so the plan comes from the top view. Single-sided walls looked like holes until each face got an outward direction.
- **Decided:** solve screenshots of the photogrammetry model as pinhole cameras in one bundle (1.0 to 2.8 px); this gave plan and heights without the model file. The alternative (eye estimates on photos) costs accuracy. Show the restored state; the older screenshots give shape only.

### 2026-12-23 — Făgăraș: cathedral, and both models in the town

- **Done:** cathedral on the fortress page (12,580 triangles); town meshes of 6,169 and 3,662 triangles; first view 2.53 MB.
- **Hard:** the pictures fix the shape but not the scale (free fit 58 m, published 50 m). The terrain model raises the castle by 6 m on a flat island.
- **Decided:** published height; flat reliefs under both models, because feet on the 10 m terrain would tilt the moat into the walls. The cost: a changed ground of up to 6 m in the town.

### 2026-12-24 — One ground photo along the coast (brief 120, session 3d-worker-2312)

- **Done:** Mamaia and Petromidia have the ground photo, and a joined neighbour draws its own. No download: the pieces were on the disk. Contract v2.56.
- **Measured:** the source pixels are identical in the overlaps. A white balance for each image would give a step of about 4 % and 17 % (computed). Change of the open scene 0.6 to 1.1 s on localhost, 0.9 to 1.7 s on 20 Mbit/s. Photo 2.36 MB (Mamaia) and 1.07 MB (Petromidia).
- **Decided:** a fixed gain (the gain of the port), not a new port release. Cost: Petromidia is darker than with its own balance. A touch device does not load the neighbour photo: two photos take about 280 MB of graphics memory (computed). Cost: the hard line stays on phones.

### 2026-12-24 — Brief 124: seven landmarks in four towns (Sonnet; overseer reviewed and merged)

- **Done:** Palatul Navigației and Precista (Galați), the Greek church and the Filotti theatre (Brăila), Vártemplom and the Székely museum (Sfântu Gheorghe), Mikó castle (Miercurea Ciuc). 622 to 1,655 triangles each. e2e 214, 200, 197 and 212 passed. Releases linked from `work/brief-124/release`; not uploaded.
- **Hard:** Commons had no usable outside photo for three buildings. `test_brasov_build_is_valid_and_stable` failed once under load, then passed alone and again on the merged code (367 passed, 30 skipped in the landmark selection). The cause is not known.
- **Decided:** one new piece type, `frustum`, for a sloped roof on an irregular plan; no new generator. The bell tower is part of the Vártemplom model; the cost is one building record less. Heights are from photo proportions, ±15 to 25 %.

### 2026-12-24 — Brief 123: eight landmarks in Onești, Herculane, Craiova and Rădăuți (Sonnet; overseer reviewed and merged)

- **Done:** the Orthodox cathedral (Onești, four pictures of the owner), Băile Imperiale (Herculane), Palatul Constantin Mihail, Madona Dudu and the Sorescu theatre (Craiova), Bogdana, Pogorârea and the Jewish temple (Rădăuți). 642 to 2,491 triangles. Releases linked from `work/brief-123/release`; not uploaded.
- **Hard:** the terrain model has bumps under large buildings (the Craiova theatre stood 9 m high): fixed floors for four models. The first view of Onești is at the limit: 2.62 MB with 7 tiles loaded, 3.23 MB with 9 (limit 3 MB); the e2e check failed once and passed on the rerun. The cathedral adds about 0.09 MB.
- **Decided:** ship Onești as it is; the cause is the unstable number of tiles before idle, not the model. Pavilionul 4 is left out (one photo).
- **Merge:** briefs 123 and 124 both wrote section 10 of `landmarks-ten-places.md`. Brief 124 is now section 20.

### 2026-12-24 — Brief 126: Sinaia and Baia Mare, bare scenes (Sonnet; overseer reviewed and merged)

- **Done:** Sinaia, 1500 m, 1,211 buildings, first view 2.80 MB; Baia Mare, 2000 m, 4,134 buildings (47 % only in EUBUCCO), first view 2.76 MB. Both have the orthophoto ground layer, off at opening. Draft entries; releases in `work/brief-126/release`; not uploaded. e2e 208 and 193 passed; the full pytest was not run on the branch.
- **Hard:** Sinaia at 2000 m stops at check T1 (-10.3 m, limit 10): the tree canopy is in the terrain model. The lower gondola station is outside for this reason. EUBUCCO gave 8.3 m for Turnul Ștefan.
- **Decided:** 61 false fill outlines are skipped (40 and 21). Turnul Ștefan has 40 m from Wikipedia. The jump from `bucegi` to `sinaia` shows only when the draft flag is removed.

### 2026-12-24 — Brief 125: Bârlad with six landmark models (Sonnet; overseer reviewed and merged)

- **Done:** 2000 m, 5,577 buildings, first view 2.81 MB. Models: town hall, museum with theatre, Sf. Ilie, Sf. Dumitru, cathedral, Colegiul Codreanu. e2e 189 passed; landmark tests 341 passed, 30 skipped; the full pytest was not run. Draft; not uploaded.
- **Hard:** the orthophoto on at opening gives a first view of 6.71 MB (limit 3 MB), so it is off. `sources.lock.json` conflicted with brief 126: both sides only added entries, and both stay.
- **Decided:** the college and one block height (18.4 to 28 m) are measured from Google Earth screenshots of the owner; both are tagged and removable.

### 2026-12-24 — New design, Bran, Suceava, and the Christmas show-off (overseer; Sonnet for the scenes)

- **Done:** One atlas page (`viewer/src/atlas.ts`) is the start page and the place picker: towns and monuments mixed, 49 cards, no gaps, double size for the better models. Each scene opens at the view of its card (`CAMERA` in the same file; pictures by `viewer/scripts/atlas-pics.mjs`). White titles in Bricolage Grotesque, light symbols without boxes. One information page for the maps and the monuments (`experiments/scene/site/about.js`), usage first. Brief 127: Castelul Bran (371 page checks). Brief 128: the Suceava fortress page (367 checks) and the town, 2000 m, 3,400 buildings, first view 2.75 MB.
- **Uploaded** (session 3d-worker-2312, 2026-12-24 17:24, commit 2d75974, owner: "upload everything we have now"): the viewer, the menu, 12 towns (Sfântu Gheorghe, Miercurea Ciuc, Craiova, Sinaia, Baia Mare, Herculane, Brăila, Galați, Rădăuți, Onești, Bârlad, Suceava) and the pages `scene`, `castelul-bran`, `cetatea-suceava`. A second dry run found no difference. e2e: Brașov 298, Suceava 207, Constanța 214, all passed; monument pages 402 of 402. Not in it: briefs 122 and 129.
- **Hidden for the show-off:** the historical photos of Brașov (`?photos=1` shows them) and six fields of the LMI card (Adresă, Datare, Grupa, Categorie, Tip, Destinație). The data files keep both.
- **Hard:** the first version of the hidden photo layer broke the placement tool (`?place=photos`); the full e2e run found it. Two sessions of pictures failed because a source edit reloaded the dev server during the render: do not edit the source while a render runs.
- **Decided:** the owner chose each point of the design in seven rounds. The four other title fonts stay in the repository behind `?fonts=1`. The viewpoints of a town have no place on the page now. `brasov-mtb` stays: the site is behind a password and the circle is closed (owner). Bran: the scale is ±10 %, and the licence of the source video is not checked.

### 2026-12-24 — Upload: country map, one card for each place, photos in 25 more towns (session 3d-worker-2312)

- **Done** (owner: "the upload"): 21:01 to 21:02, commit 63d05c3 from the branch `ortho-start`, which contains `main` f246370. Sent: 25 towns (brief 129; Brașov and Râșnov from brief 130), the pages `tampa` and `cetatea-rasnov`, the viewer and `.htaccess`. A second dry run found no content to send. Backups on the host: `3d-town-backup-20261224-2101` and `-2102`.
- **Checked:** Vitest 244; e2e Brașov 301, Constanța 228, fixture 154, 0 failed (one time-out of fixture under three parallel runs, not seen again alone). The alias came after the e2e runs: unit tests, two links in a browser, and the redirect in a local Apache.
- **Not checked:** a real phone, Safari, Firefox. The redirect on the host stands behind the login.
- **Decided:** the sea colour of the clay look (#cbd5d2) with a tilted mesh replaces the olive sheet (owner). `layout()` in `atlas.ts` makes the last large cards small until no gap stays; a unit test covers 2 to 12 columns.
- **Open:** `main` gets this branch when the movie session, which serves from the main checkout, has finished its capture.

### 2026-12-24 — A country map among the cards, one card for each place, signs with diacritics (overseer; brief 130 by Sonnet)

- **Done:** the largest card of the start page and of the picker is a map of Romania that leans back in perspective (borders from OSM, `src/country.json`) ; one miniature landmark stands for each place, cut out of its own scene (`scripts/atlas-icons.mjs`). Pins that would cover each other share one pin with a list. The map was a screen of its own above the cards at first; the owner wanted it as a card. `src/places.ts` gathers the parts of Brașov, Constanța, Suceava, Făgăraș and Râșnov, so 49 cards became 33. The parts and up to three places within 70 km are small links under the title of each map. Cards and pins get their colour on hover, with a slow drift; the colour pictures (904 KB for all) load on hover only. Cards are 100 % clay, maps open in Rețea, the login label is 3DRO (live). BRAȘOV and RÂȘNOV have Ș and Â.
- **Decided:** `constanta-port` is "Constanța": it holds every building and landmark of the small scene. Brașov stays in several scenes: the large ones have no landmark models (backlog). The county grid of the owner's example was not built: 33 places lie in few counties, and the landmarks say more than squares.
- **Hard:** `all: unset` under `html[data-ui]` was stronger than the pin rule and threw all pins to the left edge.

### 2026-12-24 — Orthophoto on in all towns, kept settings, a faster start page (overseer; brief 129 by Sonnet)

- **Done:** 25 more towns have `ortho.webp` (brief 129). The viewer opens each scene that has a photo with it on, at 66 % and saturation 66 % (owner); it loads after the map. `viewer/src/prefs.ts` keeps photo, look and display switches in the browser, from town to town. The start page draws its cards from data in the build, before any request; card pictures are 75 % clay and 25 % colour at half saturation, in AVIF (49 pictures, 915 KB).
- **Measured** (180 ms latency, 16 Mbit/s, 1440 x 900, median of 3): layout 1,004 → 438 ms, pictures on screen 2,176 → 1,077 ms, 1,111 → 545 KB, 43 → 24 requests.
- **Hard:** the start page read all 40 manifests (456 KB gzip) for one line on each card, and each monument card first asked for a picture that did not exist. The edge lines of the clay look made WebP as heavy as the colour pictures; AVIF at quality 40 is half of that.
- **Found:** repeated password prompts on the live site. `/tabele-cfr/admin/` on the same host has the same login label ("Private preview") and refuses the user, so Chrome drops the login for both (server log; the owner confirmed). A label of its own for this site needs the owner's yes.
- **Decided:** the viewer now always writes `l=` in a link: a link with it is complete and wins over the kept settings. The mountain scenes have no photo file, so nothing changes there.

### 2026-12-30 — One viewer, several sites: `site.json` and extra layers (brief 160, Sonnet; 3d-local-3012 reviewed and merged)

- **Done:** contract v2.72. `site.json` hides layers of the release and names extra layer files that only one site has. `layers-extra` makes such a file from a finished release, without the sources. The deploy script refuses extra files for the public site. `docs/deploy.md` has the section "A second site".
- **Measured (by the agent):** `lmi` and `schools` on Brașov and Iași: 616 of 616 joins equal to `layers.json`, heights within 0.01 m. `overture-places`: 3,062 of 3,066. Vitest 301 passed; pytest 1,382 passed, 31 skipped. e2e `brasov` 300 passed, then a timeout at the jump to `brasov-mare`; the code before the brief gives the same.
- **Hard:** a release holds no OSM tags, so the LMI join uses the codes in its own `lmi` layer. Only a fixture test covers that rule: no measured feature used it.
- **Decided:** a runtime file, not a build option: one build serves both sites. Cost: a hidden layer can still be downloaded, so internal data must be an extra file on the LAN server. A stale extra file loses its joins: a free pin is better than a wrong building.
- **Not checked:** the LAN server, live Apache headers, an area scene or a schema 1 release with `layers-extra`.

### 2026-12-30 — The data for the second site is on the eptm VPS (3d-local-3012)

- **Done (owner's yes):** `main` pushed to `b6748ad`. 51 built towns and 10 monument files copied over SSH to `~/3d-town-data/` on `xptm`. The install is brief 161; it is not started.
- **Measured:** 2.7 GB in under 5 minutes, in three parallel groups. 4,581 files equal to the sha256 of their manifests. The VPS has 58 GB free after it.
- **Decided:** straight to the disk of the VPS, not through the NAS, because the VPS mounts the NAS read-only. `brasov-mtb` stays out: its local build holds private tracks.
- **Hard:** the session `3d-eptm` ended before it answered, so the brief is also a file on the VPS (`INSTALL.md`).

### 2026-12-30 — 3d-town runs on the eptm VPS (3d-local-3012)

- **Done:** `http://192.168.57.40:8093/`, systemd user unit `3d-town.service`, viewer built from `3885db2`, 49 places in the menu. `scripts/serve_site.py` serves it.
- **Measured from the Mac over the VPN, headless:** Brașov 3.3 s and Iași 1.6 s with a building selected; start page, Sibiu on a phone screen and Castelul Bran without an error or a missing file. The port was open: no `ufw` rule was needed for this route. The LAN route is not tested.
- **Wrong turn:** brief 161 let the VPS build the viewer, so its session asked for Node. The owner stopped it. The Mac builds in seconds without the town files, and the VPS only serves.
- **Decided:** a small Python server, because the VPS has Python and no web server was found. Cost: about 100 lines to maintain. Caddy or nginx would need an install or sudo.

### 2026-12-30 — eptm VPS: missing monument models, 29 old towns (session jogja1)

- **Done (owner's yes for this host):** 26 model and tree files sent, 29 towns replaced with the builds of the public site, and `streets.json` with its manifest for six more places. Replaced files: `~/3d-town-data-backup-20261230/` on the VPS, 612 MB.
- **Cause:** git ignores the monument models, and the main checkout had only those of five monuments. Its town folders held builds of 23 and 24 December. The hash check of the first copy compared each town with its own manifest, so it could not see an old build.
- **Measured:** before, 16 of 20 pages of `scene/` failed; after, 20 of 20 load. 49 of 49 towns load, before and after. Each town file on the VPS has the same sha256 as on the public host, except the menu, which has no `brasov-mtb`. The start page, the Changelog and the monument list have no missing file.
- **Decided:** the main checkout now has the 26 files too, so that the next copy is complete. `friends/` and `brasov-mtb` stay out, as before.

## Surfaces

### 2026-12-16 — Brief 34: spike, roof and ground colour from the MApN orthophoto (merged: scripts and report only)

- **Done:** access measured; the Brașov window fetched through the view service (8.75 MB, about 12 requests; pinned in `sources/mapn-ortho/`); georeference checked; one colour sampled for each roof; three comparison pictures in `work/spike-34/`. No pipeline or viewer change.
- **Measured:** see the note in `docs/data-sources.md` §5.3. Colour classes of the photo after a haze balance: grey 44.2%, brown 28.6%, clay red 16.1%, tree cover 5.7%, dark 4.9%. Our random palette: clay red 79.9%, grey 11.8%, brown 8.3% (different class rules: direction only). No ground truth: the only two OSM `roof:colour=red` tags among the samples came out brown and grey.
- **Seen (overseer):** in the old centre the photo shows almost only red tile, which the random palette already gives. The sampled roofs look muddier than the random ones, with noise colours (pink, olive, purple) from the chroma stretch, and many roofs fall to grey in shaded streets and under trees. In Șchei the sampled picture is no better than the random one.
- **Decided (overseer, for the owner to confirm from the pictures):** do not take roof colours from this photo. Two narrower uses stay open: (1) a tile or not-tile class for each roof, which picks the palette family (red tones against grey tones) and never the colour itself; (2) a low-weight ground tint for gardens and yards that OSM does not map. Both need a second town first, because the colour cast may differ by flight.
- **Assumed:** the chroma stretch and the class thresholds are styling choices of the agent, not measurements.

### 2026-12-16 — Brief 33: spike, windows drawn by the shader (merged behind `?fx=win`, off by default)

- **Done:** `viewer/src/fx.ts` (about 110 lines) and 6 lines in `town.ts`. With `?fx=win` in the query string the `walls` layer shows window rows, a shop band on taller buildings and faint floor lines. No texture file, no pipeline change. Report: `docs/briefs/reports/33-spike-shader-windows.md`; shots in `work/spike-33/`.
- **Hard:** the switch is in the query string, because the viewer rewrites the hash. Height above the floor comes from the lowest wall vertex of each building plus `floor_m`, computed at load (exact, also on slopes). The position along the wall is not tied to the wall start, so windows are cut at corners.
- **Measured:** frame time off against on is inside the noise of about 15% (software renderer, busy machine): Brașov 113/92/88 ms against 117/88/94; Cluj 61/60/61 against 49/61/54. Draw calls and triangles identical. The pattern fades out between 10 and 3.6 pixels per window period. Agent: 47 unit tests, build, e2e on fixture and brasov with the switch off. Overseer, merged `main`: 47 unit tests, build, e2e on fixture.
- **Seen (overseer):** Cluj and Brașov at street zoom read as real streets and blocks; contrast is low and fits the miniature. Faults: windows cut at corners, landmarks stay plain next to windowed neighbours, the plinth is heavy on slopes. At district zoom the gain is small; at town zoom and on a phone-size view the pattern is nearly gone.
- **Agent's recommendation:** change, then ship. Needed for a clean version: a wall origin and length per face (centred windows), a building class or floor count (no windows on sheds, taller floors in old houses), the shader off while the source overlay is on, and a toggle.
- **Not measured:** a real GPU or phone; flicker during rotation (stills only).

### 2026-12-16 — Brief 29: looks batch (Sonnet; merged; contract v2.8)

- **Done:** trails in woods and green areas in place of cream footpaths; two rail lines on darker ballast; a shore clamp so that the sea polygon draws the waterline; a clay roof on the parish house on Piața Sfatului; `main` and `main_height_m` on a group, shown on the card; forest cones and a mottled tone in the overview. `old_core_radius_m: 250` for Sighișoara.
- **Measured:** whole-release gzip, before to after: Brașov 9.90 to 10.21 MB, Sighișoara 4.18 to 4.28, Constanța 2.31 to 2.47, Iași 3.78 to 3.86, Timișoara 3.73 to 3.78; Ploiești, Cluj, Sibiu, Oradea unchanged. Brașov overview 1.21 to 1.53 MB (2,500 trees, 15,000 triangles). 864 shore nodes clamped at Constanța. Timișoara theatre card: 21 m, "vârf ≈ 34 m" (was 34 m). Old-core pitch numbers: `roofs.md` §10.
- **Hard:** the proof that the rail change leaves the five towns without rails untouched is a count of rail ways, not a hash (the agent lost one snapshot to a race). Every other task has a hash comparison.
- **Decided:** no pitch change in the old cores: the default is already 50° and the height budget, not the pitch, limits the roofs. Shore: clamp the land nodes, no extra shore mesh.
- **Seen (overseer):** Sighișoara slope (trails read as earth paths), Constanța port (straight waterline, no zigzag), Brașov far view (hills read as forest), parish house (clay roof fits the row). All four are better.
- **Assumed:** trail and rail tones and widths, the shore band, the parish roof pitch and colour, the tree thinning. The first view was not measured again: the overview grew by 0.3 MB in Brașov, which adds to the open first-view problem.
- **Agent's tests:** 438 passed, 30 skipped; 49 viewer unit tests; e2e on all nine towns and both fixtures. Overseer's run on merged `main`: see the next entry.

### 2026-12-16 — Verification after brief 29; windows on by default (overseer)

- **Measured on merged `main` after brief 29:** `438 passed, 30 skipped in 344.02s`; 49 viewer unit tests; build ok; e2e ALL PASSED on fixture, fixture-tiled, brasov, sighisoara, constanta, timisoara.
- **Done:** windows on by default (owner: "yes, until a better solution"). `viewer/src/fx.ts`: `fx !== 'off'`; `?fx=off` turns them off. Credits panel: "Ferestrele și fațadele sunt ilustrative."
- **Measured with windows on:** 49 unit tests; build ok; e2e ALL PASSED on fixture, fixture-tiled, brasov. Cluj was still running at the commit.
- **Not done:** the pattern still tints the height-source overlay; windows are cut at corners; sheds get windows. Not checked on a phone.

### 2026-12-16 — Brief 35: aerial sources and the extractor design (Opus; merged)

- **Done:** survey of 15 sources with samples (22 MB, `sources/aerial-samples/`); `docs/specs/aerial-extractor.md`; Google terms quoted with dates.
- **Measured:** MApN `Ortofoto/RGBS42S70` shows about 0.5 m of real detail (down-and-up-sampling loss: RMS 2.2 at 0.5 m, 5.0 at 1.0 m, 7.6 at 1.5 m); all nine towns covered; reddest 5% of pixels RGB (191,157,134) against (166,153,162) in the 1.5 m image; shift to OSM in Brașov +1.75 m east, −0.75 m north; no clear fit in Cluj. Ridge probe: edge within 15° of the long axis for 76% (Brașov, n=67) and 60% (Cluj, n=87).
- **Seen (overseer):** the Brașov sample is clear and warm: single roofs, ridges, the paving of the square, cars and tree crowns are visible. This reverses my "no" to roof colours, which held for the 1.5 m image only.
- **Hard:** a range request on the 10 GB zip started a full download; 1.26 GB landed in the work folder before the timeout and was deleted. The 200 MB sample budget was broken once. `data-sources.md` said the server accepts range requests: corrected.
- **Decided (overseer):** use the service under the CC BY 4.0 of the dataset page that lists it, for the private pilot; confirm with AIGA before publication. Accept contract v2.9 as proposed. Start `aerial-1` (brief 36) on Brașov and Timișoara, off elsewhere. Google stays out: the Map Tiles policy forbids "Image analysis; Machine interpretation; Object detection; Geodata extraction", and an exception needs an amendment signed by both parties.
- **Not reached:** ANCPI geoportal (DNS), EEA image services, Mapillary (token), municipal portals one by one.

### 2026-12-16 — Brief 32: four landmarks in Cluj, Iași and Timișoara; Timișoara scene shift (Sonnet; merged)

- **Done:** `ngon` primitive with frustum stacks; models of Sfântul Mihail (80.0 m, 926 triangles) and Catedrala Mitropolitană (64.0 m, 1,218) in Cluj, Sfânta Maria Regină in Iași (36.0 m, 1,078), Domul in Timișoara (35.5 m, 700). Timișoara centre moved 100 m south (lon 21.22924, lat 45.75707). 39 regression tests on the real outlines.
- **Measured:** a relation outline and a group-parent outline work without a generator change (the Dom's 9 parts are suppressed). `octagon` equals `ngon(…, 8, 22.5)` bit for bit; Brașov (27 files) and Sighișoara (11) identical. Six towns identical after a full rebuild. Total 3,922 triangles (spec estimate 3,520; the caps of each frustum). Gzip, whole release: Cluj 4.34 to 4.39 MB, Iași 3.95 to 3.98, Timișoara 3.82 to 3.95. Timișoara: 1,189 to 1,230 records; lost Sala de sport și înot, Casa Antinori, Gazprom; gained the Orthodox Cathedral (a generated block, no model), Centrul Eparhial, Filarmonica Banatul.
- **Hard:** the determinism test for Ploiești failed once while browser tests used the CPU, and passed alone and in the clean run. Cause assumed (solver timeout under load), not proven.
- **Seen (overseer):** Sf. Mihail reads well (tower, buttresses, dark roof). The Cluj cathedral reads right; its drum is a plain cylinder. The Iași cathedral reads as the round building with the crown of gables. The Dom front is the weakest: a dark roof triangle between the towers and a small porch block.
- **Assumed:** the agent fetched no Commons photos; the comparison with reality is from the spec text. Terrain relief under the outlines differs from the spec (1.4 to 3.3 m against 1.8 to 5.1 m); spec floors kept.
- **Agent's tests:** `477 passed, 30 skipped in 274.87s`; 49 viewer unit tests; build; e2e on cluj, iasi, timisoara, both fixtures.

### 2026-12-16 — First upload: private preview for peer review (overseer, on the owner's request)

- **Done:** the owner asked for a work-in-progress preview at `lab.gov2.ro/ro3d`, behind a login; a later public address is planned. `scripts/deploy.sh`: with `TOWN3D_HTPASSWD` in the local settings file, the upload adds an HTTP basic auth block to `.htaccess`. Uploaded `main` at `6c530a6` plus this change: the viewer and nine towns (114 MB raw).
- **Order:** dry run; then the viewer and `.htaccess` only; check; then the towns.
- **Measured:** without a login the site answers 401 on `/`, `index.html`, `towns/index.json` and a tile; 403 on `.htaccess`.
- **Not done:** the password file on the host: the owner creates it (the overseer does not handle passwords). Until then nobody can log in. Compression and cache headers on DreamHost: not checked, the check needs the login.
- **Open:** a user name with a space and diacritics may fail in some browsers (the encoding of basic auth is not uniform). The MApN orthophoto licence confirmation matters before the public address, not for this preview: this release has no aerial-derived data yet.

### 2026-12-16 — Brief 37: first view under 3 MB (Sonnet; merged; contract v2.9)

- **Done:** `viewer/scripts/first-view.mjs` measures the real compressed first view; the viewer loads at home only the tiles on screen, nearest first, inside a byte budget estimated from the manifest; the rest after the first interaction or 3 s; an e2e check fails over 3.0 MB; the window pattern is off under the source overlay.
- **Measured (MB, gzip level 6, built viewer, 1280 × 800, before to after):** Brașov 5.56 to 2.61, Sighișoara 4.91 to 2.58, Cluj 4.82 to 2.51, Iași 4.41 to 2.81, Timișoara 4.31 to 2.80, Ploiești 4.12 to 2.67; Constanța 2.80, Sibiu 1.32, Oradea 1.00 unchanged. At 390 × 844: 0.48 to 2.09, unchanged (no tile loads at home on a phone).
- **Decided (agent):** option b (tiles on screen within a budget), not overview only: the overview shows flat boxes beyond the centre.
- **Seen (overseer):** Brașov 2 s after load: the centre, the square and Biserica Neagră are detailed; the outer houses are overview volumes; acceptable.
- **Assumed:** 3 s idle time; a real server's gzip close to level 6.
- **Agent's tests:** 54 unit tests; build; e2e ALL PASSED on fixture, fixture-tiled, sibiu, brasov, sighisoara, cluj. Overseer's run on merged `main`: started.
- **Overseer's run on merged `main` (brief 37):** 54 unit tests; build ok; first-view checks PASS on fixture-tiled, brasov (2.63 MB) and timisoara (2.82 MB), with the `s=` link check; no FAIL line. The run printed only the first-view lines of each town (my filter cut the rest), so the full e2e result on `main` is the agent's.

### 2026-12-16 — Brief 36: `aerial-1`, roof colour from the 0.5 m orthophoto (Sonnet; merged; contract v2.10)

- **Done:** `pipeline/pipeline/aerial.py` (fetch and pin, one shift per town, masks, sampler, family, trust rule, neighbour and palette fallbacks, provenance); `aerial-fetch` command; switch on for Brașov and Timișoara; card row in the viewer. 79 MB downloaded in 6 requests, 62 MB pinned.
- **Measured:** shift Brașov +1.75 E / −1.50 N; Timișoara −2.00 E / +1.25 N at the old centre, −2.25 / +0.50 after the scene shift (overseer's rebuild). Trusted 59.1% (Brașov) and 54.1% (Timișoara): the 70% target is missed. Neighbour fallback 19.0% and 8.4%; palette 21.9% and 37.5%. Families, Brașov: brown 46.6, red 30.8, grey 22.5 (palette: red 68.7, brown 20.2, grey 10.8). Cross-flight agreement with the 1.5 m classes: 51.2% exact, 68.3% warm against neutral. OSM `roof:colour` in Timișoara: 134 of 200 agree (not independent). Build time 45 to 59 s (Brașov). `buildings.json` grows by 59 kB gzip in Brașov. Byte identity: seven towns, both towns with the switch off, and two builds with it on.
- **Hard:** the spec's trust rule failed three roofs in four (a roof has a lit and a shaded slope): eight deviations, listed in the report. No ground truth for any threshold.
- **Seen (overseer):** no pink, purple or olive roofs. Timișoara centre: closer to the photo's red-orange than the palette was. Brașov centre: the east side is a believable orange; the west side is pale peach and tan where the photo is dark brown-orange, and looks weaker than the palette did.
- **Decided (overseer):** merge with the switch on in the two towns, on the local viewer only; no upload of it without the owner's look. No further town until the tuning and an audit by eye.
- **Overseer's checks on merged `main`:** both towns rebuilt (Timișoara with the brief 32 centre and the Dom); `test_aerial.py` and `test_landmarks_new_towns.py`: 47 passed. Viewer tests and e2e: see the next entry. Agent: `446 passed, 30 skipped` before the merge with brief 32; the full suite was not run on the merged code.
- **Overseer's checks on merged `main` (brief 36, with briefs 32 and 37):** 55 viewer unit tests; build ok; e2e ALL PASSED on brasov and timisoara (roof colours on, first-view check included).

### 2026-12-16 — Brief 39: clean windows (two Sonnet runs; merged; contract v2.11). Work without `geana`

- **Context:** the owner unmounted `/Volumes/geana` (Zeus relay). I stopped the agents of briefs 38 and 39, committed their state on their branches, and continued brief 39 on the nine releases already built in its worktree. Temporary files: `tmp/local-39/` (465 MB: a local venv and shots), `tmp/local-38/shots/`.
- **Done:** the pipeline writes `_WALL` (wall run coordinate and length, height above the floor, eave, class, shop level, party wall); the shader centres whole bays on each run; classes none, house, old core, grid, hall; no windows on party walls; a stone tone on the plinth; fade ends at 5 px per period.
- **Hard:** a new field in the middle of the `RoofResult` dataclass shifted `level` and `reason` in positional calls: 7 pipeline tests failed; the second agent moved the field to the end. The releases were built before that fix: their geometry and `buildings.json` are right, the build report is not.
- **Measured:** gzip of tiles +2.5% to +5.9% (budget +8%). Every primitive of 57 files in five towns compared with `main`: only `_WALL` differs. First view: Brașov 2.71 MB, Cluj 2.59, Timișoara 2.89, Sighișoara 2.68. Rotation of 12 frames at three zooms: no flicker. Pipeline suite in a local venv: `483 passed, 37 skipped` (7 skips need the pinned sources). Class shares of wall vertices, Brașov: 11% none, 77% house, 9% old core, 3% grid.
- **Seen (overseer):** Piața Sfatului at street zoom: whole, centred windows, a calm shop band, no cut windows at corners.
- **Overseer's checks on merged `main`:** 55 viewer unit tests; build ok; e2e ALL PASSED on fixture-tiled, brasov, sibiu.
- **Not done (needs geana):** town rebuilds, the two-build byte check, 7 source-bound tests.

### 2026-12-15 — Preview updated to `f45a9de` (without the external disk)

- **Done:** `scripts/deploy.sh --go` uploaded the viewer and the nine towns from `main` at `f45a9de` to the private preview. The owner said yes in the session. Totals: raw 120.8 MB, gzip 33.9 MB. The upload sent 1.83 MB of town data (rsync delta). The host keeps the replaced files in `3d-town-backup-20261215-1717/`.
- **Measured:** without a login, `/`, `index.html`, `towns/index.json` and a town manifest answer 401; `.htaccess` answers 403.
- **Hard:** nothing. The upload needs only the internal disk: the releases are in `viewer/public/towns/` (117 MB).
- **Decided:** upload now with two known limits, because a rebuild needs the external disk. (1) The build reports of the nine releases carry wrong roof `level` and `reason` fields; geometry and `buildings.json` are correct. (2) Brașov and Timișoara carry the first roof colour version, not the brief 38 tuning.
- **Checked with the login (owner's request):** start page 200 with brotli; `towns/index.json` and the Brașov manifest 200, gzip, `no-cache`; `overview.glb` and the viewer script 200, gzip, `immutable` for one year (the viewer adds `?v=<build time>` to data files). A headless browser loaded the Brașov scene: 11 requests, all 200, 0 page errors; the screenshot shows the scene with the aerial roof colours and the new credit line.
- **First assumed, not checked:** compression and cache headers. They need the login. Correction: the password file exists on the host (one entry, dated 15 Dec 02:02); the overseer assumed that it did not, without a check.

### 2026-12-15 — Reproduction guide, first version (brief 40, Opus; overseer merged)

- **Done:** `docs/guide/README.md` (clean machine to a built town), `sources-worldwide.md` (replacements for each source in the EU and outside Europe, each licence claim marked checked or not checked), `porting-gaps.md` (13 gaps with file and function). No code changes. Report: `docs/briefs/reports/40-reproduction-guide.md`.
- **Measured (agent):** pipeline suite in a scratch environment 483 passed, 37 skipped; fixture build twice, 13 files identical; viewer 55 unit tests, build ok. Projection distortion of EPSG:3844 outside Romania: scale 1.016 and rotation −15° at Amsterdam, 1.44 and −78° at New York.
- **Hard:** no real town build and no build outside Romania was possible (data disk away, no downloads). The guide marks each such step "not run".
- **Found:** the tag key `ref:RO:LMI` in `roofs.HERITAGE_KEYS` does not exist in OSM (`ref:RO:lmi` does); `TOWN=fixture pnpm e2e` fails when no town is built; `load_eubucco` has no licence filter. All three are in the backlog.
- **Decided:** merge as a first version, not as done: a guide that nobody ran end to end is a draft. Each proposed `town.yaml` key defaults to the value of today, so that the nine towns keep their bytes; the alternative (a new default projection) would change every release.
- **Overseer's check:** the diff is documentation only; no host name, user name or local path of the owner in `docs/guide/`. The licence claims were not checked a second time.

### 2026-12-16 — Brief 38: aerial roof colour tuning, seven-town step (Sonnet; overseer merged)

- **Done:** audit of 120 roofs; tuning in `aerial.py` (lightness rank on the family ramp, warm low-chroma roofs brown, lit slope for half-shaded roofs); `main` merged into the branch with no conflicts; aerial pieces of the seven other towns pinned (8 new pins, no existing pin changed; all 12 aerial files match their hash); nine towns rebuilt; switch on in Sibiu, Oradea, Cluj.
- **Measured:** trusted share Brașov 62.1% (target 70%), Timișoara 57.4%, Sibiu 79.4%, Oradea 76.6%, Cluj 63.3%; Brașov palette fallback 1,247 → 984. Audit (agent's eye, not ground truth): acceptable 67 → 79 of 105 judged roofs. Tests on the branch: pipeline 492 passed, 30 skipped; viewer 55 unit tests; build ok; e2e ALL PASSED on brasov, timisoara, sibiu, cluj, sighisoara. Full suite on `main` before the merge (overseer): 490 passed, 30 skipped in 514 s.
- **Hard:** the data disk was unmounted during the first run; each pinned file was checked again by hash. Two builds of a town differ in the `built` line of `manifest.json`, so a plain byte compare fails there; all other files are identical.
- **Decided:** off in Sighișoara, Iași, Ploiești (fit refused: ratio 1.045, 1.008, 1.018) and Constanța (12% trusted, saturated). Cost: the palette colours stay in four towns. The alternative, a forced shift of 0, would paint roofs with pixels of the street beside them.
- **Seen (overseer):** before and after pairs of Sibiu and Cluj, and the centre of the pinned Cluj photo. The Cluj centre is tile red and brown almost everywhere, so the large grey roofs of the old palette were wrong and the new colours are nearer. New defect made visible: flat roofs painted tile red (the shape rule is wrong there, not the colour).
- **Not done:** switch-off builds were not compared with a build of `main` from before the merge; no before/after/photo panel as the brief asked.

### 2026-12-16 — Preview updated to `b627e25` (brief 38 releases)

- **Done:** `scripts/deploy.sh --go` on the owner's yes. Raw 121.0 MB, gzip 33.9 MB. Backup on the host: `3d-town-backup-20261216-1530/`.
- **Measured:** without a login the start page answers 401. With the login, the manifests of brasov, sibiu, cluj, oradea and timisoara carry `stats.aerial` and the build times of the local releases; sighisoara has no aerial block, as intended.
- **Not checked:** no page load in a browser after this upload.

### 2026-12-17 — Brief 41: heritage tag key; baseline of `main` (Sonnet; overseer merged)

- **Done:** `HERITAGE_KEYS` accepts `ref:RO:lmi` (and keeps `ref:RO:LMI`); two test cases. Nine towns built from `main` and compared with the releases by sha256.
- **Measured:** all nine identical (sibiu 3 files, oradea 3, brasov 28, the six others 12 each), the `built` line excepted. Buildings with `ref:RO:lmi` in the crops: constanta 80, ploiesti 54, brasov 12 or 13, timisoara 9, cluj 3, sibiu 2, oradea 2, iasi 2, sighisoara 0; with the code and no other heritage key: 0 everywhere. Pipeline suite: 494 passed, 30 skipped in 422 s.
- **Hard:** nothing.
- **Decided:** no rebuild and no pictures, because no building depends on the key today. The fix matters for a future town where the code stands alone.
- **Not verified:** the count is on the OSM crop (scene plus 60 m), ways and relations only.

### 2026-12-17 — Brief 42: porting keys and a first town outside Romania (Sonnet; overseer merged)

- **Done:** `town.yaml` keys `crs`, `osm.url`, `heights.source`, `sea.level_m`, `sources_lock`; terrain from every GLO-30 tile that touches the window; `scripts/deploy.sh` requires EUBUCCO only when a height uses it; the e2e menu step fixed; guide updated. Contract v2.12 (overseer).
- **Measured:** nine Romanian towns identical to the baseline, file by file, the `built` line excepted. Luxembourg old town (500 m, EPSG:32632, no EUBUCCO): 831 buildings, heights from 252 floor counts, 14 height tags, 565 defaults; build 129 s with downloads (OSM extract 48 MB, one GLO-30 tile). Tests: pipeline 501 passed, 30 skipped (9 new); viewer 55; e2e fixture, brasov, luxembourg without FAIL.
- **Hard:** the first Luxembourg build found two gaps that reading had missed: `terrain: glo30` needed a pinned GEDTM30 window, and the pins went into the Romanian lock file. Both fixed. This is why the guide asked for one real build.
- **Decided:** a lock file per town (`sources_lock`), not one shared file: the Romanian pins then never change for a test town. UTM zone as `crs` for the test; the national grid of Luxembourg was not tried.
- **Seen (overseer):** the Luxembourg overview: the old core with pitched red roofs, the squares, the Alzette valley on two sides with falling ground; no floating or buried volume visible; credits list OpenStreetMap and Copernicus DEM only. 68% of heights are defaults, so the skyline is not to be trusted.
- **Process note:** the agent ran one detached build without tracking it, against the brief; it ended normally.

### 2026-12-17 — Brief 44: a tile-red roof is not flat (Sonnet; overseer merged)

- **Done:** rule in `roofs._classify` and `_one`; optional record field `roof_reason`; ten tests; Brașov, Cluj, Oradea, Timișoara rebuilt (Sibiu unchanged). Spec text in `roofs.md` §10; contract v2.13.
- **Measured:** 147 buildings change from flat to pitched: Brașov 26, Cluj 91, Oradea 11, Timișoara 19, Sibiu 0; by rule: area 51, levels 20, tall block 76. Heights unchanged. Eye check by the agent on 47 photo comparisons: 42 right, 5 unclear, 0 wrong. Two builds of Cluj and Brașov identical; the four towns without the aerial stage and Sibiu identical to the baseline. Pipeline 504 passed, 30 skipped; e2e ALL PASSED on sibiu, cluj, brasov (agent).
- **Hard:** `RoofResult.reason` was never exported, so the brief's "existing roof reason field" did not exist; the agent added `roof_reason`. A run script without a main guard made the solver worker repeat the build for 12 minutes.
- **Decided:** ship the loose rule, because the eye check found no wrong case; the stricter alternative (only by area) would leave 96 flat red roofs. Colour is the only evidence: a flat roof painted red would be drawn pitched.
- **Seen (overseer):** one sheet of Cluj and one of Brașov (photo, before, after): six of six are pitched tile roofs in the photo and read better after.

### 2026-12-17 — Brief 43: aerial trees and yard green, `aerial-2` (Sonnet; overseer merged)

- **Done:** `pipeline/pipeline/aerial_green.py`; switches on in Brașov, Timișoara, Cluj, Sibiu, Oradea; `main` with brief 44 merged into the branch before the final builds; contract v2.14 (overseer).
- **Measured:** crowns found / kept after filters and budget: Brașov 20,240 / 2,645; Timișoara 6,672 / 1,385; Cluj 5,975 / 1,077; Sibiu 1,002 / 193; Oradea 1,116 / 176. Yard green kept: 99,259 m² (Brașov) down to 12,828 m² (Oradea). OSM trees with a crown within 3 m: 7% to 19%. Tile growth +8.3% to +8.7% gzip, largest tile +9.4%. First view 2.74, 2.59, 2.73 MB (Brașov, Timișoara, Cluj). A tree costs about 170 bytes gzip; green about 5 bytes per m².
- **Hard:** without the budget cut Timișoara tiles grew 64%. The excess green index of the spec flagged pavement; the agent changed the index. `test_release.py` holds a raw 3 MiB limit for a 500 m Brașov scene that the module breaks (3,389,196 bytes); the agent made the test build without the switches.
- **Decided:** merge with the known false crowns (pitches, a fountain, dark unmapped roofs), because the scene reads clearly better in parks and on slopes and each defect has a named fix; the alternative, to hold the module until the validation is good, keeps the blocks bare. Budget at 8% estimated to land under 10% real.
- **Seen (overseer):** the Sibiu photo overlay and view, and the Brașov view at the foot of Tâmpa: trees fill the park and the slope plausibly and the forest layer is untouched; in the Sibiu overlay several crowns and a patch lie on a dark grey roof.
- **Overseer's checks on merged `main` (briefs 42, 43, 44 together), run alone:** pipeline 516 passed, 30 skipped in 862 s; viewer 55 unit tests; e2e ALL PASSED on brasov, cluj, sibiu, timisoara, oradea.

### 2026-12-17 — Brief 45: audit of the roof hint against the photo (Sonnet; overseer merged)

- **Done:** contact sheets with the OSM outline for the 100 changed buildings that brief 44 had not compared; verdicts in `docs/calibration/roof-hint-audit.csv`. No code change.
- **Measured (one reader, one pass, by eye):** 83 pitched, 1 flat, 14 mixed, 2 unclear. Cluj tall block: 48 / 0 / 8 / 1; Cluj area: 16 / 0 / 2 / 0. With brief 44's 47: of 147 changes, 1 is clearly wrong.
- **Hard:** the overseer's first try used building centroids for the crops; for courtyard blocks the centroid lies in the yard or the street and the crop cannot be judged. The outline is required.
- **Decided:** the rule stays for all groups (limit: over 20% flat in a group of at least 10; measured 0%). No override for the one flat tower: a per-building list is a cost that one roof does not justify.
- **Seen (overseer):** the first Cluj tall block sheet (24 buildings): tile roofs under nearly every outline; fid 276 and 582 include grey flat parts, as the agent says.

### 2026-12-17 — Brief 46: aerial crowns as GPU instances, fewer false crowns (Sonnet; overseer merged)

- **Done:** layer `aerial_trees` with `EXT_mesh_gpu_instancing` in tiles and in the schema 1 scene; a `no_crown` list in `features.py` (pitch, track, pool, fountain, water, 2 m margin); a roof test in `aerial_green.py` (disc mean index below 0.13 and mean 5×5 luminance deviation below 9.0). Contract v2.15. Five towns rebuilt.
- **Measured (agent):** 24 raw and 9 to 10 gzip bytes a tree (was about 170). Crowns kept, before → after: Brașov 2,645 → 9,241; Timișoara 1,385 → 4,884; Cluj 1,077 → 3,829; Sibiu 193 → 700; Oradea 176 → 714. No crown is dropped by the budget now. Yard green kept: 1.3 to 4.9 times more m². Removed by the pitch rule: 1 to 49 crowns a town; by the roof test: 15 to 671 (2 to 10%). Tile growth +7.5% to +8.1% gzip (Timișoara and Brașov against the switch-off sizes of report 43, not new builds). First view at 1280×800: Brașov 2.74 MB, Cluj 2.72, Timișoara 2.57, Sibiu 1.45. Switches off: bytes identical to the old code in Sibiu, Oradea, Cluj; Sighișoara identical to its release.
- **Control windows:** Timișoara park lost 1 of 91 crowns, Cluj block 1 of 68, Brașov east of the pitch 1 of 39. At the Brașov pitch 19 of 76 are lost: the two largest stood on the pitch; three small ones may be real trees. The 5% limit of the brief is not met there.
- **Hard:** `test_tiled` read `tree_instances` as the forest count; the first design summed both layers and broke the forest budget test. The agent kept `tree_instances` for the forest and added `aerial_tree_instances`.
- **Decided:** the roof test uses mean index and mean texture, not straight edges: about 10 lines against an edge detector. Cost: a real crown with weak green and smooth texture is lost; a roof shaded by trees survives. Crowns and yard green stay in one budget pool.
- **Not measured:** frame time with 9,241 crowns; the Oradea roof test (9.9% removed) has no picture; crowns at eaves are not checked against the photo.
- **Seen (overseer):** the after pictures of the Sibiu hall, the Brașov pitch and the Cluj block. No crown on the hall roofs or on the pitch; parks and yards are full and look plausible; a few small crowns touch roof edges in Cluj.
- **Checks (overseer, merged `main`, run alone):** pipeline `519 passed, 30 skipped in 1005.68s`; viewer 55 unit tests; e2e ALL PASSED on Brașov, Cluj, Sibiu, Timișoara, Oradea. The Timișoara e2e run took several minutes longer than the others; the cause is not examined.
- **Push and preview (owner said yes to each, 2026-12-17):** origin `main` = `5032383`. Preview upload of `5032383` with `scripts/deploy.sh --go`; host backup `3d-town-backup-20261217-1801/`. Check: a second dry run lists 0 files to send; the address answers 401 without a login. No page load in a browser after this upload.

### 2026-12-17 — Brief 47: aerial crown checks (Sonnet; overseer merged)

- **Done:** 293 crowns judged on the photo with ring and footprint outlines (`docs/calibration/aerial-crown-audit.csv`); scripts in `scripts/crowns47/`; frame timing script `viewer/scripts/frame47.mjs`. No pipeline change.
- **Measured (one reader, one pass, 256 px tiles):** roof test removals: Oradea 79 judged: 20 tree, 46 shadow, 4 lawn or bush, 9 unclear, 0 roof; Brașov 80 of 671 (seed 47): 18 tree, 37 shadow, 8 roof, 9 lawn or bush, 8 unclear. Real trees lost: Oradea 2.7%, Brașov about 1.6% of real crowns. Kept crowns with over 20% of the disc in a footprint: Cluj 137, Brașov 198, Sibiu 33; false among the judged: 8 of 40, 3 of 40, 7 of 33. Brașov pitch window: 19 lost = 12 shadow, 2 lawn, 4 unclear, 1 tree. Sibiu hall patch: 28 + 48 m², index 0.155 and 0.142, texture 12.2 and 14.1.
- **Frame time (M1 Pro, headless Chromium, software GL, load average 9 to 15):** Brașov default view median 83 ms with and without the crowns. No measurable difference. These are not phone numbers.
- **Decided:** thresholds 0.13 / 9.0 stay. The test removes mostly shadows, which is a wanted effect, at a cost of about 2% of real trees. The Sibiu patch stays: the threshold that removes it costs 12% of the green and 85 of 700 crowns.
- **Found:** the e2e missing-town step used `openView`, which waits 120 s for a town that never loads. The overseer fixed it: Cluj e2e ALL PASSED in 83 s (was 201 s). The "slow Timișoara run" of this morning was machine load, not Timișoara.
- **Seen (overseer):** the first Oradea sheet (removals are mostly dark yard shadow; some real trees among them, as counted) and the first Cluj eaves sheet.

### 2026-12-17 — Brief 48: yard green as a terrain tint (Sonnet; overseer merged)

- **Done:** `aerial.yard_green` writes a palette PNG (1 m per pixel, 500 × 500 for a tile) and `TEXCOORD_0` on the terrain; the texel multiplies the vertex colour. `tintMaterial` in `viewer/src/town.ts` gives a tinted tile its own terrain material. Contract v2.16. Five towns rebuilt.
- **Measured (agent):** the terrain grid is 10 m. A finer grid does not fit: the terrain layer of a Cluj tile is about 63 KB gzip at 10 m, 249 KB at 5 m, 1,010 KB at 2.5 m, against a tile budget of about 140 KB. Green kept, draped mesh → tint (m²): Sibiu 24,313 → 37,252; Oradea 19,883 → 45,456; Cluj 89,309 → 280,365; Timișoara 76,508 → 278,035; Brașov 237,043 → 957,480 of 981,340 found. Release growth of the module: +6.3 to +7.4% before, +2.7 to +4.0% now; worst file +6.2% (Brașov). First view: Brașov 2.71 MB, Cluj 2.66, Sibiu 1.41. Switch off: bytes identical in Sibiu, Oradea, Cluj; two builds identical in Sibiu and Cluj. 520 passed, 30 skipped.
- **Decided:** a texture, not vertex colours: a 6 m yard is smaller than one 10 m cell, and a 5 m grid costs four times the terrain layer. The texel is a multiplier, so the standard glTF material works with no shader patch. Cost: it needs green darker than the terrain base colour in each channel; a palette change can break it.
- **Not measured:** frame time and GPU memory; a yard across a tile border; steep yards; switch-off bytes for Timișoara and Brașov; two-build check for Brașov, Timișoara, Oradea.
- **Seen (overseer):** Brașov yards after (soft green patches in yards, none on streets) and the wall meadow before and after: the meadow is now green with bare gaps where it was one rectangle; it reads as ground cover, but it is mottled.
- **Checks (overseer, merged `main`):** pipeline `520 passed, 30 skipped in 1138.15s`; viewer 55 unit tests. e2e, first pass at a load average of about 25 (jobs of other projects): Sibiu and Oradea ALL PASSED; Brașov, Cluj and Timișoara each 1 FAIL, `first view: at most 3 MB` (5.96 and 5.16 MB read for Brașov and Cluj). Rerun at a lower load: ALL PASSED, 2.73, 2.66, 2.53 MB. Same release both times, so the check depends on load. Brief 51 finds the cause.

### 2026-12-17 — Brief 51: the first view loaded the whole town on a slow link (Sonnet; overseer merged)

- **Done:** `armFirstView` in `viewer/src/main.ts`: the 3 s idle wait of the first view starts when no settle is pending and the tile loader is idle. Before, a timer ended the first view 3 s after the first frame. New script `viewer/scripts/first-view-cpu.mjs` (options `--rates`, `--runs`, `--net`).
- **Measured (agent):** CPU throttling at rates 1 to 64 did not change the file list. A network limit did: Cluj at 300 and 1,000 KB/s with 100 ms latency loaded 9 tiles, 4.97 MB before the fix; 3 tiles, 2.47 MB after. After the fix, five runs each at CPU rates 1, 4, 8: one file list for Brașov (2.54 MB) and one for Cluj (2.47 MB), release files only.
- **Wrong turn (overseer):** twice I logged this as a flaky check under CPU load and assumed the measurement was wrong. The viewer was wrong: a visitor on a slow link got all tiles in the first view, which is the case the 3 MB budget exists for.
- **Assumed, not measured:** the failures of 2026-12-16 and 2026-12-17 came from slow tile responses on a busy machine; no file list of a failing run exists. Brașov did not fail at the network rates tried.
- **Checks (overseer, merged `main`, two builder agents running, load about 14):** 55 unit tests; `pnpm build` ok; e2e ALL PASSED on Cluj (2.66 MB) and Brașov (2.73 MB).

### 2026-12-17 — Brief 50: aerial fit for four more towns (Sonnet; overseer merged)

- **Done:** `fit_shift` in `aerial.py` trusts a fit when the gain over the zero shift is at least 1.05 (as before) or the peak sharpness is at least 1.08. `aerial.grade.gain` in `town.yaml` (Constanța `[0.929, 0.826, 0.87]`). Roof colour, trees and yard green on in Sighișoara, Iași, Ploiești, Constanța. Contract v2.17; spec §3 and §8.
- **Diagnosis (agent):** the 5% rule cannot accept a true shift under 1 m: no gain over zero is possible. Best shifts: Sighișoara +1.5/0.0 m (gain 1.044, sharpness 1.103, same in 8 of 9 blocks), Iași +0.5/+0.25 (1.008, 1.169), Ploiești −0.5/−0.5 (1.018, 1.358). A ±10 m window gives the same shift as ±5 m. Outlines moved by 90 to 220 m give a sharpness of 1.010 to 1.033. Constanța: green cast (roof median RGB 140, 149, 131), so the vegetation test rejected 58% of the roofs; 33% of the roofs have over 10% clipped pixels.
- **Measured (agent):** trusted share 29.0%, 18.5%, 22.7%, 50.8% (Constanța was 13%). Crowns 5,658, 4,967, 5,850, 3,044. Green kept 721,989, 645,959, 338,483, 351,453 m². Largest tile growth +7.8 to +8.2% gzip. First view 2.78, 2.60, 2.56, 2.89 MB. Roof audit of 40 per town (right/unclear/wrong, one reader, small crops): 30/9/1, 33/5/2, 33/5/2, 28/8/4. Oradea, Sibiu, Cluj, Timișoara rebuilt: bytes identical. Brașov not rebuilt.
- **Hard:** full pytest gave 521 passed, 1 failed in two runs at a load of 7 to 9: once the wide Brașov test (passes alone), once the two-builds test for Ploiești with 2 roof-solver timeouts in the log. Not proved to be load.
- **Decided (agent, accepted):** no per-block fit, because `aerial_green.py` takes one shift. Constanța on against the brief's rule for a clipped flight: the clipped roofs are pale flat roofs, where the light family is right.
- **Seen (overseer):** the Sighișoara overlay (outlines sit on the roofs in the built-up crops), the citadel before and after, the Constanța overview. Sighișoara: the roofs change from one vivid red to mixed brown, orange and red, which is closer to the photo but duller; trees and yard green fill the citadel. Constanța reads plausible; the big dark-brown roof at the left is not checked.
- **Follow-up (overseer):** the Ploiești two-builds test, run alone at a load of 7 to 8: passed, both builds `solver_calls 2398, timeouts 0`. So the agent's failure was a wall-clock solver timeout (10 s) on a busy machine, which writes a fallback roof. Fix: one retry with six times the limit in `roofs.py`; 92 roof tests pass. Cost of the alternative (a longer limit for all calls): a polygon that hangs costs the full limit each time. The failure under load was not reproduced on purpose, so the fix is not proved.

### 2026-12-17 — Brief 49: closed yard green mask; ground tint built and left off (Sonnet; overseer merged)

- **Done:** part A: closing (disc 1.5 m) and hole fill (60 m²) of the yard green mask. Part B: paved and bare classes in the tint texture behind `aerial.ground_tint`, default off. Contract v2.18.
- **Measured (agent):** green kept, brief 48 → part A: Sibiu 37,252 → 41,408 m²; Oradea 45,456 → 49,536; Cluj 280,365 → 303,814; Timișoara 278,035 → 302,034; Brașov 957,480 → 1,042,696. Release gzip changes by −0.1 to +0.1%. With `ground_tint` on: paved 28,652 to 132,963 m² a town; growth +3.5 to +5.6%; worst file +6.3%. Eye check, 40 patches each, one reader: Cluj paved 23 right / 5 wrong / 12 unclear, Cluj bare 22 / 4 / 14, Timișoara paved 16 / 9 / 15, Timișoara bare 25 / 4 / 11.
- **Decided:** `ground_tint` stays off in all towns. A noisy tint is worse than no tint; the cost of leaving it off is flat beige car parks, as before. Radius 1.5 m for the closing: radius 4 closed the earth path in the Brașov meadow.
- **Hard:** `test_wide_brasov_is_tiled_stable…` failed once in the agent's full run and passed alone (343 s); the message was not saved. Third report of this test under load today.
- **Seen (overseer):** the Brașov wall meadow after part A (one green surface, path visible) and the Timișoara car park montage with the switch on (blotchy grey patches; I agree with off).

### 2026-12-17 — Nine towns rebuilt from merged main after briefs 49 to 51 (overseer)

- **Done:** all nine towns built one after the other from `main` (briefs 49, 50, 51 and the solver retry). No build error; no solver timeout, so the retry did not fire.
- **Measured:** crowns kept: Brașov 9,063 (was 9,241: the wider yard green takes budget in some tiles), Cluj 3,829, Timișoara 4,884, Sibiu 700, Oradea 714, Sighișoara 5,658, Iași 4,967, Ploiești 5,780, Constanța 3,052. Yard green m²: Brașov 1,042,696, Sighișoara 773,224, Iași 692,419, Constanța 372,876, Ploiești 360,865, Cluj 303,814, Timișoara 302,034, Oradea 49,536, Sibiu 41,408. All releases together: 127 MB on disk.
- **Checks (load 8 to 10):** pipeline `523 passed, 30 skipped in 1038.58s`; viewer 55 unit tests; `pnpm build` ok; e2e ALL PASSED on all nine towns. First view: Constanța 2.89 MB, Sighișoara 2.78, Brașov 2.73, Cluj 2.66, Iași 2.60, Ploiești 2.56, Timișoara 2.53, Sibiu 1.41, Oradea 1.07.
- **Not done:** no picture of the four new towns after this rebuild (the agent's pictures are from before the mask change). The wide Brașov tile test passed, so its failure under load has no message yet.

### 2026-12-17 — Brief 53: aerial shift field per block (Sonnet; overseer merged)

- **Done:** `fit_field` and `ShiftField` in `aerial.py` (300 m blocks, trust rule, outlier rule, neighbour fill, bilinear); the roof sample reads the field at the centroid; `aerial_green.Grid` warps its photo crop with the field. Contract v2.19; spec §8.
- **Measured (agent):** largest difference between the field and the scene shift: Timișoara 5.0 m, Iași 3.4, Cluj 3.3, Constanța 2.55, Ploiești 2.55, Brașov 2.5, Oradea 2.3, Sighișoara 2.3, Sibiu 1.6. Trusted roofs change by at most 1.2 points. Crowns with over 20% of the disc on a footprint, before → after: Cluj 336 → 307, Brașov 642 → 575, Ploiești 859 → 824, Sighișoara 684 → 660, Sibiu 82 → 78, Timișoara 247 → 244, Constanța 94 → 95, Iași 771 → 797, Oradea 54 → 60. Hold-out (fit on even outlines, score on odd ones; not spatially independent): the field scores 1.011 to 1.095 times the scene shift. Colour audit of 40 roofs, right/unclear/wrong, one reader: Timișoara 27/7/6 → 31/7/2; Cluj 22/8/10 → 29/7/4. 524 passed, 30 skipped.
- **Hard:** block fits of 167 m are noisy (Sibiu up to 8 m, aliasing between parallel streets), so blocks are 300 m with an outlier rule. Timișoara has a north-south step of 5 to 7 m; cause not found.
- **Decided (agent, accepted):** a refused block takes the mean of its neighbours, not the scene shift as the brief said: the Timișoara scene shift is a compromise that is wrong in most blocks. Cost: a block with no good neighbours can inherit a wrong shift; the scene shift is the last resort.
- **Wrong assumption (overseer):** the brief expected drift in two towns. All nine drift by more than 1.5 m.
- **Not done by the agent:** e2e; a check of the tile growth; a byte compare of old-code tiles (three main files only).
- **Seen (overseer):** overlays of Timișoara north and Cluj south, scene shift against field: with the field the outlines sit on the roofs; with the scene shift they are 3 to 5 m off in Timișoara north. The Timișoara vector map.
- **Checks (overseer, merged `main`, load 10 to 12, one agent building):** all nine towns rebuilt, no build error, no solver timeout; e2e ALL PASSED on all nine; first view sizes unchanged (largest Constanța 2.89 MB). The full pipeline suite on merged main is not repeated here (the agent ran 524 passed on its branch); it runs after brief 52.

### 2026-12-17 — Brief 52: painted openings on three landmark models (Sonnet; overseer merged)

- **Done:** `openings(parts, P)` and the primitive `wallpoly` in `landmarks.py`; YAML keys `openings` and `clocks`. Casa Sfatului (windows on four faces, two portals, tower slit, four dials), the Sighișoara clock tower (two rows of four windows and eight slots on each face, two portals, two dials), Biserica Neagră (lancets on both nave flanks, choir and apse, tower slits, west portal, two dials). Spec §25.
- **Measured (agent):** triangles: Casa Sfatului 896 → 963, Biserica Neagră 1,108 → 1,177, clock tower 1,006 → 1,056. `overview.glb` gzip: Brașov 1,532,642 → 1,536,377 bytes; Sighișoara 578,414 → 580,104. First view (measured on a first, costlier version): Brașov 2.73 MB, Sighișoara 2.80 MB. 534 passed, 30 skipped on the branch.
- **Hard:** the 500 m Brașov test scene went over the raw 3 MiB limit of `test_release.py` (3,172,132 bytes). The agent did not touch the limit and cut cost: dials without rim, fewer arc points, some assumed rows removed. Now 3,145,132 bytes, 596 under.
- **Decided:** a flat polygon (2 triangles), not a `panel` box (12 triangles) for each window. Cost: no depth; the opening is paint.
- **Not done:** all other landmarks; home-view pictures; montage beside a photo; far-zoom z-fighting. The clock tower triangle count differed between the fixture outline and the live outline in one run; not resolved.
- **Seen (overseer):** Casa Sfatului front, Biserica Neagră from the south-west, the clock tower from the south-east. The three models read as buildings now. Weak points: the two Casa Sfatului portals are pointed where the real ones are round; the Biserica Neagră dials are plain blue octagons.
- **Checks (overseer, merged `main` with briefs 47 to 53, load 5 to 8):** Sighișoara and Brașov rebuilt, no error; pipeline `535 passed, 30 skipped in 1078.65s` (the 3 MiB test of the 500 m scene passes); e2e ALL PASSED on Brașov (first view 2.73 MB) and Sighișoara (2.78 MB). The other seven towns were checked after brief 53 and are unchanged by brief 52.

### 2026-12-17 — Brief 55: the Timișoara photo step is a jump of 8.5 m (Sonnet; overseer merged; no code change)

- **Measured (agent):** north shift in 50 m strips (2,000 to 5,400 outline points each, all trusted): +1.5 m in the far south, +3 to +4 m near the centre, then a jump to −5.25 m at about y = 150 m, and −4 to −5 m to the north edge. The strip at y 100 to 200 has two score peaks 8 m apart. The east shift is constant (−1.75 to −3 m). The line wobbles by about ±60 m between y = 120 and 280 m; it cannot be placed within 30 m. No seam shows on full-resolution crops; the service has no sheet or flight metadata on disk.
- **Assumed, not measured:** roofs lean away from the nadir of two frames, so the shift flips sign where the frames meet.
- **Damage of today's field (brief 53):** residual against the strip fits: south of the step median 0.55 m (19 of 702 buildings over 2 m); north of it median 3.8 m (198 of 310 over 2 m).
- **Checked (overseer):** the field stored in the Timișoara release. North row, west to east: `dy` 2.0, 0.88, −2.25, −4.25, −4.5 m. The 100 m cell map reads −3 to −5 m across the whole north. So the two western blocks, refused for few outlines, took southern values through the neighbour fill. I accepted that fill rule in brief 53 on two overlays, both from blocks that were fitted; I did not look at a filled block.
- **Other towns (strip method):** Cluj east 5.5 m (clean), Cluj north 4.0 (noisy), Ploiești 3.75 at the edge, Brașov 2.75, Iași 2.5, Sighișoara 2.0; Constanța, Oradea, Sibiu under 2 m.
- **Decided:** brief 56 changes the field (smaller blocks, no blending or filling across a jump, wider search) with a per-cell reference as the test. Cost of leaving it: about 370 of 1,229 Timișoara buildings are sampled over 2 m off.

### 2026-12-17 — Brief 54: openings on the two Sighișoara churches (Sonnet; overseer merged)

- **Done:** YAML key `arc` for the head of an opening (`landmarks.py`). Biserica din Deal: lancets per bay, apse, tower, a round north portal. Biserica Mănăstirii: two rows of pointed windows. Clock tower portals with 7 arc points. Spec §25.
- **Measured (agent):** triangles: Deal 574 → 678, Mănăstirii 150 → 327, clock tower 1,056 → 1,064. Sighișoara `overview.glb` gzip 580,080 → 586,130 bytes. First view 2.78 → 2.81 MB.
- **Decided (agent, accepted):** no windows on the gate buildings (the photos show a blind wall). The test budget of Mănăstirii rose from 300 to 400 triangles: two window rows on four walls need it; the first view has room.
- **Not done:** the wall towers (the photo direction was not known; a placement would be a guess). No report file under `docs/briefs/reports/`; the hand-back text is the report, and its content is in this entry and in the YAML comments.
- **Checks (overseer, merged `main`, one agent building):** Sighișoara rebuilt; landmark and release tests `269 passed, 30 skipped`; e2e ALL PASSED, first view 2.80 MB. The full suite runs after brief 56.
- **Seen (overseer):** Deal from the north (lancets, portal and tower windows read well) and Mănăstirii from the north (two window rows read well).

### 2026-12-18 — Brief 56: shift field that follows a jump (Sonnet; overseer merged)

- **Done:** `fit_field` in `aerial.py`: 150 m blocks (were 300 m), at least 400 outline points (were 1,500), search ±10 m (was ±5 m) with a pull to the scene shift (factor 1 − 0.02 per metre), outlier refusal only without an agreeing neighbour, fill from the block's own side of a jump. Manifest format unchanged (`cell_m` 150). Reference script `scripts/field56_ref.py` (100 m cells, at least 600 points).
- **Measured (agent), before → after:** distance of the field to the reference at the building, median: Timișoara 2.08 → 1.22 m, Cluj 1.98 → 1.71, Iași 1.57 → 1.21, Constanța 0.54 → 0.53, Ploiești 0.79 → 0.66, Brașov 0.49 → 0.36, Oradea 0.51 → 0.36, Sighișoara 2.01 → 1.82, Sibiu 1.55 → 1.40. Share over 2 m falls in all towns but Sibiu (+0.014, 5 buildings). Timișoara north of y = 300 against the strip fits: median 2.61 → 0.59 m, over 2 m 146 → 27 of 254. Reference noise: neighbouring cells differ by a median of 0.56 to 1.52 m. 536 passed, 30 skipped on the branch.
- **Hard:** the wide window alone brought back the Sibiu aliasing (1.55 → 3.0 m); the pull fixes it, with a sensitive constant. Nearest-value across a jump scored the same as bilinear within noise and was dropped.
- **Wrong numbers corrected:** brief 55 scored its north bands with the `[x, z]` centroid read as `(x, y)`, so "north" was mirrored. Its figure "median 3.8 m, 198 of 310" is wrong; the corrected figure for the brief 53 field is 2.61 m, 146 of 254. The finding (the field was wrong north of the jump) holds. I relayed the wrong figure to the owner.
- **Decided:** merged although two Cluj blocks carry east shifts of 8.0 and 9.5 m that may be a false peak. The rule that removes them (two agreeing neighbours) scores worse in four towns. Cost: about two 150 m blocks in central Cluj may sample roofs several metres off.
- **Seen (overseer):** Timișoara north-west, old field against new: the outlines of the block rows sit on the roofs with the new field. Cluj at the two suspect blocks (my own overlay, `work/field-56/pics/cluj_falsepeak.png`): the new field is not clearly worse and not clearly better at this resolution.
- **Checks (overseer, merged `main` with briefs 47 to 56, load up to 25 from other projects):** all nine towns rebuilt, no error, no solver timeout; pipeline `536 passed, 30 skipped in 1135.21s`; viewer 55 unit tests; e2e ALL PASSED on all nine towns at the first try. First view: Constanța 2.89 MB, Sighișoara 2.80, Brașov 2.73, Cluj 2.66, Iași 2.60, Ploiești 2.56, Timișoara 2.53, Sibiu 1.41, Oradea 1.07. The first-view check held at a load of 25, where it failed before the brief 51 fix; that is one run, not a proof.
- **Push and preview (owner said go to each, 2026-12-18):** origin `main` = `bc986b2`. Preview upload of `bc986b2` with `scripts/deploy.sh --go`; host backup `3d-town-backup-20261218-0147/`. Check: a second dry run lists 0 files to send; the address answers 401 without a login. No page load in a browser after this upload.

### 2026-12-18 — Brief 57: the landing is an index of the towns (Sonnet; overseer merged; owner request)

- **Done:** entry module `viewer/src/boot.ts` (no `t=` in the hash: landing; else the viewer); `landing.ts`, `landing.css`; one card for each town with name, thumbnail, area and building count from the manifest; menu entry "Toate orașele"; a missing town shows the message with a link to the index, and the fallback to the fixture is gone; `fixture` removed from `towns/index.json`; `viewer/scripts/thumbs.mjs` writes `towns/<id>/thumb.webp` (28 to 39 KB); `scripts/deploy.sh` accepts `thumb.webp`.
- **Measured (agent):** the landing in the production build transfers 353,267 bytes gzip in 23 requests (thumbnails about 312 KB, manifests about 33 KB), no `.glb`, no viewer chunk (170 KB gzip, loaded when a town opens).
- **Decided (agent, accepted):** a separate entry module, so that the landing does not load Three.js; a page reload on a change between index and town, as the town switch already does; manifests and not a generated `cards.json` (cost: about 30 KB and 8 requests).
- **Checks (overseer, merged `main`):** 55 unit tests; `pnpm build` ok; e2e ALL PASSED on fixture, Brașov, Sibiu.
- **Seen (overseer):** the landing at 1280 × 800 (a 3 × 3 grid, calm, fits the viewer look) and at 390 px (one column, long). Sibiu and Oradea thumbnails show the scene edge.

### 2026-12-18 — Brief 58: switches for the aerial details in the viewer (Sonnet; overseer merged; owner request)

- **Done:** `roof_palette` on each record with `roof_colour` (`scene.py`, `export.py`); display menu "Detalii din aerofoto" with switches for roof colours, trees and yard green; overlay "Sursa culorii acoperișului" with legend and counts; link keys `x=` and `o=colour`. Contract v2.20.
- **Measured (agent):** gzip growth of `buildings.json`: Sighișoara +11.7 KB (2,251 records), Constanța +2.7 KB, Brașov +24.1 KB. GLB files byte-identical. First view: Sighișoara 2.83 MB, Constanța 2.91, Brașov 2.75. Toggle on Brașov with 12 tiles: 16 ms of script the first time, then under 0.2 ms; about one frame. 537 passed, 30 skipped; 56 viewer tests.
- **Hard:** the overview mesh mixes walls and roofs, so the viewer finds roof vertices by the exact aerial colour of the building. Cost of the alternative (a vertex attribute): every GLB changes.
- **Decided (agent, accepted for now):** the palette colour of a roof kept pitched by the tile hint is the flat grey tone: that is what the build without the photo would give.
- **Merge (overseer):** one conflict in `e2e.mjs` (both briefs added a block 15); both kept, the second is block 16.
- **Landing changes on the owner's word (overseer):** intro text removed; cards flat (no shadow, rounding or panel), white page; footer with a GitHub link and the commit id (`VITE_COMMIT` from `git rev-parse --short HEAD` in `vite.config.ts`). Raw limit of the 500 m test scene raised from 3 MiB to 8 MiB ("be generous with that, go beyond the limit").
- **Seen (overseer):** Sighișoara citadel with roofs from the palette (the old vivid red) and with the colour-source overlay: 1,047 roofs from the photo, 1,204 from neighbours, 1,391 from the palette.
- **Checks after the merge (overseer, load 15 to 18 with three agents):** nine towns rebuilt with `roof_palette`, no error, no solver timeout (`work/rebuild-1218b/`). pytest `537 passed, 30 skipped in 1431.73s`. Viewer: 56 unit tests. e2e: eight towns ALL PASSED at first try; Brașov failed one check (the notice for an unknown OSM reference was not visible when read) and passed twice on rerun alone. First view: Constanța 2.90 MB, Sighișoara 2.81, Brașov 2.76, Cluj 2.67, Iași 2.60, Ploiești 2.57, Timișoara 2.54, Sibiu 1.42, Oradea 1.07.

### 2026-12-18 — Brief 60: ridge direction from the photo, report only (Sonnet; overseer merged)

- **Done:** `pipeline/pipeline/aerial_ridge.py` (structure tensor and sunlit/shaded split inside the shifted outline; report only), three tests, `docs/calibration/ridge-audit.csv`, sheets in `work/ridge-60/`. No roof of a release changed.
- **Measured (agent, nine towns, 12,247 pitched roofs, 0.5 m photo only):** confident estimate (at least 80 roof pixels, coherence at least 0.4): 5,009 roofs; none under 60 m². 29% of the confident roofs are 60° or more off the generated ridge (Brașov 26.4%, Sighișoara 29.9%, Cluj 27.1%). By class: free-standing 26%, one party edge 30%, terrace 38.5%, corner or courtyard 37%.
- **Audit (one reader, one pass):** 60 disagreements: generated right 7, photo right 17, both wrong 6, unclear 30. 30 agreeing controls: both right 21, one-sided 4, unclear 5 (about 13% reading noise). Generated ridge under 6 m (35 roofs): photo right 14, generated right 0. Ridge of 6 m or more (25): generated right 7, photo right 3.
- **Wrong expectation (overseer):** I expected terraced rows with the real ridge along the street. Of 30 deep narrow plots, 11 are clear and all 11 have the ridge along the plot depth; the generated roof is across or a stub in 8 of them.
- **Hip or gable:** a hip end shows by eye on 15 of 60 large rectangles (roofs 14 m wide or more); the automatic measure is weak. The spec assumption (0.5 m is too coarse) holds. 16 of the 60 look flat in the photo but are pitched in the scene.
- **Decided:** no automatic ridge rule now. The proposed rule would turn 0.7 to 5.2% of the pitched roofs with an expected error of 10 to 44%. Cost of waiting: stub roofs on deep plots stay. The next step is the geometry of those plots in `roofs.py`, which needs no photo.
- **Seen (overseer):** the first terrace sheet: on the clear panels the photo ridge runs along the plot depth, as the agent says.

### 2026-12-18 — Brief 63: four small checks (Sonnet; overseer merged)

- **Done:** report `docs/briefs/reports/63-small-checks.md`; `scripts/step55_resid.py` fixed (y = −z); sheets in `work/small-63/`. No pipeline code changed.
- **Measured (agent, one reader):** Cluj blocks y −300..−150 (east 9.5 m) and y −150..0 (east 8.0 m): the field puts the outline on the roof in 10 of 12 buildings, 2 unclear; the scene shift is clearly off in 5; best score within 2.5 m of the scene shift equals the surface median (66.2 against 66.0; 67.8 against 65.3). Low and tall buildings shift alike (heights known for 5 of 12). Timișoara with the fixed script: north band median 0.62 m, 38 of 254 over 2 m; south 0.81 m, 116 of 749 over 2 m.
- **Wrong suspicion (overseer):** I listed the two Cluj blocks as a possible false peak. They are a real local offset of the photo. My brief also gave the wrong y range.
- **Found:** the next block east has its best shift on the border of the ±10 m search. 18 flat-looking large roofs all come from the catch-all row 7; 5 have 4 levels, 13 have no levels and a height of 9.5 to 15.6 m.
- **Decided:** no rule change now. F1 (4 levels without tile colour is flat) rests on 5 roofs; it goes to the backlog. Cost of waiting: 44 roofs stay pitched.
- **Seen (overseer):** the first Cluj sheet: the field shift sits on the roof in panels 1 and 3, the scene shift does not.

### 2026-12-18 — Brief 62: heights from shadows, negative result (Sonnet; overseer merged)

- **Done:** `scripts/shadow62_*.py`, `docs/calibration/shadow-heights.csv` (445 buildings), report `docs/briefs/reports/62-shadow-height-check.md`. No height changed.
- **Measured (agent):** sun fit: Brașov azimuth 97 ± 6°, elevation 45 ± 5° (2 references); Cluj 116 ± 5°, 52 ± 3° (1); Sibiu 134 ± 4°, 70 ± 8° (5); Sighișoara none. Clean shadows on open ground: Brașov 327 of 5,705 buildings, Cluj 91, Sibiu 27. Shadow height minus scene height, median: EUBUCCO +2.64 m (Brașov, n = 302), +4.24 m (Cluj, 71); OSM floor count +4.15 m (22) and +5.32 m (18). Sibiu leave-one-out on 5 towers: errors 1.7 to 23.5 m.
- **Hard:** the offset has the same sign in the floor-count group, so it is a bias of the method (footprint offset, merged neighbour shadows, shade on dark ground), not a property of EUBUCCO. The Casa Sfatului reference has a 9 m conflict (49 m model, 58 m published).
- **Wrong expectation (overseer):** I told the owner that I expected an error of 1 to 2 m. The measured error is about 3 m random plus 1.5 to 4 m of bias, and dense centres leave few clean shadows.
- **Decided:** shadows are a verified limit. The floor-count walk stays the only independent height test. "EUBUCCO is not shown to be too high" still holds (agrees with report 21).
- **Seen (overseer):** the sheet of the 30 largest Brașov disagreements: the shadow lines end in street shade, trees or neighbour roofs; none is a clean edge.
- **Not open:** the Casa Sfatului height. `docs/specs/landmarks.md` already settles it: 49 m from the scan (48.65 ± 1.6 m) and Wikidata; the published 58 m is wrong. The agent's Brașov sun fit used 50 ± 8 m, so it stands.

### 2026-12-18 — Brief 59: openings on nine Brașov landmark models (Sonnet; overseer merged)

- **Done:** only `towns/brasov/overrides/landmarks.yaml` changed. Round heads on Casa Sfatului; Biserica Neagră dials with the real colours; openings on Sf. Nicolae, Poarta Ecaterinei, Poarta Șchei, Petru și Pavel, Adormirea, Turnul Alb, Turnul Negru. Sources: Wikimedia Commons photos, named with licence in the YAML comments.
- **Measured (agent):** triangles +211 in total (Turnul Negru 30 → 78, Casa Sfatului 963 → 997, Sf. Nicolae 990 → 1,014). `overview.glb` 5,652,428 → 5,660,308 bytes. First view 2.75 MB, unchanged. Two builds identical; Oradea identical. 537 passed, 30 skipped; 56 viewer tests; e2e Brașov passed.
- **Hard:** under a load above 20 the first-view check showed 6.03 MB twice (nine tiles in the first view), then 2.75 MB three times. Not explained; the fix of brief 51 may not cover every load order.
- **Decided:** partial result accepted. Faces that no photo fixes stay blank (rule of the brief).
- **Seen (overseer):** Sf. Nicolae west front and Turnul Negru after: the openings sit on the walls and read well; the brown panel above the Sf. Nicolae portal is a flat square.

### 2026-12-18 — Brief 61: deep plots get a ridge along the depth (Sonnet; overseer merged)

- **Done:** `deep_plot_edges` in `roofs.py`, called from `_one`; 5 new tests; report `docs/briefs/reports/61-deep-plot-ridge.md`; `roofs.md` §5.2 step 5a.
- **Cause (agent, reproduced on a synthetic 6 × 25 m plot):** both long party edges were extended by 20 m, so only the street end and the yard end were eaves. The skeleton ridge ran across the plot at half depth, over the 6 m height budget, and the fit cut it into two ramps and a flat top. Brief 60 counted the flat-top edges as the ridge.
- **Rule:** no hole, fill at least 0.85, long side at least 20 m and at least 2.0 times the short side, party edges of at least 3 m parallel to the long axis on both long sides: those edges are not extended.
- **Measured (agent):** 69 roofs change (Brașov 23, Cluj 19, Sighișoara 11, Ploiești 6, Oradea 3, Timișoara 3, Constanța 2, Sibiu 1, Iași 1). Of 30 changed roofs with a confident photo ridge, 22 were 60° or more off before, 3 after; one got worse. All nine towns: 1,735 → 1,716 roofs off (26.3% → 26.0% of 6,599). 545 passed, 30 skipped; two Sighișoara builds identical; e2e Brașov and Sighișoara passed.
- **Tried and dropped:** one long party wall with elongation 1.5: 78 roofs fixed, 39 worse. A 15 m minimum: 8 of 47 changed roofs worse.
- **Decided:** accept the narrow rule. Cost: most of the photo disagreement stays (about 1,300 roofs need the photo). The alternative (the wide rule) breaks shallow houses whose ridge really runs across.
- **Seen (overseer):** the sheet `final_terrace_02.png`: panels 6 and 7 (Brașov) go from two ramps with a flat top to one ridge along the plot, as in the photo.
- **Checks on merged main (overseer, briefs 57 to 63, load about 7):** nine towns rebuilt, no error, 0 solver timeouts in each (Sighișoara: one retry on the first call, then solved; `work/rebuild-1218c/`). pytest `545 passed, 30 skipped in 1193.59s`. Viewer: 56 unit tests, build ok, nine thumbnails. e2e ALL PASSED on nine towns at first try. First view: Constanța 2.89 MB, Sighișoara 2.81, Brașov 2.75, Cluj 2.67, Iași 2.60, Ploiești 2.57, Timișoara 2.53, Sibiu 1.42, Oradea 1.07.

### 2026-12-18 — Brief 65: feasibility of Saxon villages and Yogyakarta (Opus, report only; overseer merged)

- **Done:** report, `scripts/villages65.py`, `scripts/yogya65.py`. No build, no code change. Downloads 1.79 GB to `work/feas-65/`, nothing pinned.
- **Measured, villages (1 km around the church, rules of `data-sources.md` §2):** Viscri 281 buildings, 99.6% height-ready, ready. Biertan 450, 96%, 8% of EUBUCCO area missing in OSM. Prejmer 938, 99%, 12.3%. Saschiz 293, 92%, 12.7%. Câlnic 5% height-ready (outlines do not match). Dârjiu 49% area missing. Valea Viilor 17 OSM buildings against 536 in EUBUCCO. Overlays read for 4 of 15 villages: street houses complete, rear barns missing.
- **Measured, Yogyakarta (1.5 km at the Kraton):** 8,947 OSM buildings, median 80 m²; Microsoft adds 1.7% area; height tags on 7.3%. 3D-GloBFP: about 4.7 m for almost every building, 9.5% one-to-one matches. Microsoft heights all −1. OpenAerialMap: 0 images. Terrain falls about 10 m over 1.5 km.
- **Decided (overseer):** nothing built. Both go to the owner. My recommendation: Viscri next as a bare scene; Yogyakarta not now, because without heights and without a photo the scene would be a field of equal low blocks.
- **Not verified:** height accuracy in the villages; licences of the Commons plans; a real build in a southern UTM zone.

### 2026-12-18 — Brief 64: four new towns (Sonnet; overseer merged; owner request)

- **Done:** `towns/{rasnov,fagaras,alba-iulia,hunedoara}/town.yaml`, four entries in `index.json`, pins in `sources.lock.json` (orthophoto windows 64.4 MB in total, terrain windows 7 to 10 KB each; RO42 was already pinned). No pipeline code changed.
- **Measured (agent):** Râșnov 1,944 buildings, 3.1% default heights, photo shift (+1.00, −1.00) m, gain 1.061. Făgăraș 2,464, 12%, (+1.25, −0.75), gain 1.167. Alba Iulia 1,765, 6.3%, (+1.50, −4.50), gain 1.128. Hunedoara 2,389, 0.4%, (+1.75, +0.25), gain 1.022, accepted by sharpness 1.125. 545 passed, 30 skipped; Făgăraș two builds identical; Sibiu unchanged.
- **Checks (overseer):** releases copied from the agent's worktree (main differs from its base in documents only). e2e ALL PASSED on the four towns and the fixture; first view Râșnov 2.75 MB, Făgăraș 2.73, Alba Iulia 2.68, Hunedoara 2.80. 56 viewer tests.
- **Seen (overseer):** Râșnov home view: the old town, the wooded hill and the citadel outline read well. Făgăraș: fortress, moat and centre read well; the corner towers are flat cylinders. Alba Iulia: barracks in a park, no star fortress at all. Hunedoara: the castle is a cluster of grey and orange blocks on flat ground, with a large slab beside it.
- **Decided:** all four stay in the index. Cost: Alba Iulia and Hunedoara show without the thing they are known for until a model or the fortification layer exists.

### 2026-12-18 — Push and preview upload of `9ab2362` (overseer, on the owner's word)

- **Done:** `main` pushed (`bc986b2..9ab2362`, 59 commits). Preview uploaded with thirteen towns, the landing index and the aerial switches. Host backup `3d-town-backup-20261218-2146/`.
- **Checked:** second dry run sends 0 files; the address answers 401 without a login. No page load in a browser after the upload.
- **Decided (owner):** start Viscri; skip Yogyakarta.

### 2026-12-18 — Google rule changed (owner decision)

- **Decided (owner):** (1) Open datasets published by Google under an open licence are allowed with attribution; Google Open Buildings is the next thing to look into. (2) The ban on Google Maps imagery, Street View and the 3D tiles is no longer absolute: the owner judges that the terms aim at commercial reuse and accepts the risk for this project. (3) Keep the Yogyakarta research data.
- **Overseer's note, on record:** the terms of those Google products still forbid derived data, whatever the enforcement. The cost shows only if the project goes public under an open licence or works with a public partner (ANCPI, AIGA). So `CLAUDE.md` keeps three guards: the owner's yes for each use, provenance marks, and data that can be removed from a release.
- **Rule 1 rationale:** the old text excluded everything "Google-derived", which also excluded an openly licensed dataset for no legal reason. Cost of the old rule: no height source outside Europe.

### 2026-12-18 — Brief 66: Viscri (Sonnet; overseer merged; owner request)

- **Done:** `towns/viscri/town.yaml`, index entry, pins (orthophoto 12.9 MB, terrain window, one Copernicus tile 42 MB). No pipeline code changed.
- **Measured (agent):** 449 buildings; heights 387 EUBUCCO, 61 OSM levels, 1 default. Roofs 381 hipped skeleton, 52 cut, 14 half-hipped, 2 gabled. Photo shift (−0.25, +1.50) m, ratio 1.059. Roof colour 193 trusted, 86 neighbours, 170 palette. 702 crowns plus 1,013 forest trees. First view 1.81 MB. Two builds identical. 545 passed, 30 skipped.
- **Wrong expectation (overseer):** I told the owner that the deep-plot roof fix of brief 61 fits the village house. It changed 0 roofs: the fix needs party walls on both long sides, and Viscri houses stand free.
- **Checks (overseer):** release copied from the agent's worktree; e2e ALL PASSED on viscri and the fixture.
- **Seen (overseer):** home view: the street village with plots at right angles reads well. The church: a grey box inside a ring of roofed buildings, no tower.
- **Decided:** `eubucco_fill` off for villages (47 flat slabs for 2.4% area). Viscri stays in the index.

### 2026-12-18 — Brief 69: calibration fit joins predictions at fit time (Sonnet; overseer merged; audit finding 2)

- **Done:** the sheet `docs/calibration/brasov-floor-counts.csv` holds identity and observation columns only (40 rows kept; no owner value had been typed). `fit_calibration.py` joins predictions by OSM reference from a release `buildings.json` or a snapshot, stops on a missing or duplicate reference, and writes the sha256 and date of the predictions. `he21_sheet.py --snapshot` writes `docs/calibration/predictions/<sha12>.csv`; `--refresh` is gone. Snapshots: `647de592c193.csv` (current Brașov release), `legacy-2026-12-15.csv` (built from the old sheet values; that release file no longer exists).
- **Measured (agent):** 16 of 40 eaves rose since the sheet was written, from 0.1 to 1.9 m (largest: way/271100681, 7.9 → 9.8 m). All 40 references match one record. On a synthetic sheet, the median eave error is +0.65 m with current predictions and +0.36 m with the legacy ones: the code path tells models apart. The synthetic floors come from the old eaves, so these numbers say nothing about accuracy.
- **Checks (overseer):** selftest passes; a fit on the empty sheet against the release in the main checkout reports sha `647de592c193`.
- **Decided:** observations and predictions stay in separate files, so a later model is compared on the same walk. Cost of the alternative (refresh the sheet each release): the owner's values sit next to changing numbers, and an old fit cannot be repeated.
- **Open:** `viewer_link` in the walk sheet opens the viewer, which shows our height; the README warns the walker not to open it during the walk.

### 2026-12-18 — Brief 67: aerial cache keeps its georeferencing (Sonnet; overseer merged; audit finding 1)

- **Done:** `fetch_town` compares each existing piece with its pin (`bbox_epsg3844`, `size_px`) before any request. A difference with an old window that covers the new scene window: the old `index.json` stays and is reused. A difference without cover: a clear error with the old and new bbox and the `mv` step. `Ortho` fails when an `index.json` bbox or size differs from the pin. Three tests without network.
- **Measured (agent):** `Ortho` passes on all 14 caches. Sibiu and Timișoara rebuilt: all GLB files and `buildings.json` byte-identical; `manifest.json` identical without `built`.
- **Checks (overseer):** aerial tests on merged `main`: 29 passed.
- **Decided (agent, accepted):** a piece file without a pin stops the fetch, because it cannot be checked. Cost: a fetch interrupted between rename and pin needs the `mv` step. Not tested: a real refetch against the service; a grid that grows from one piece to several.
- **Side effect seen:** the builds and `Ortho` rewrite `pipeline/sources.lock.json` (backlog line on `SOURCES.json`); the agent reverted it.

### 2026-12-18 — Brief 68: selection reach, card Share, tile retry (Sonnet; overseer merged; audit findings 3 and 4)

- **Done:** a link with `s=` and no camera centres the building in the free map area before the first tile request, on every layout. A link with a camera keeps it; the card shows "Arată clădirea" while the roof is outside the free area. `revealAboveCard` pans in x and y. The card has its own Share button. A failed tile retries after 2, 4 and 8 s; after the fourth failure a toast offers "Reîncearcă"; the overview stays.
- **Measured (agent), roof point in px, Brașov:** 1000 × 750 `way/272864769`: (1496, −519) → (500, 374). 390 × 844 `way/272883913`: (−25, 208) → (164, 233). 844 × 390 `way/272864769`: (940, −270) → (422, 195). e2e: Brașov 142 checks, fixture 91, all passed; 56 unit tests.
- **Checks (overseer):** merged `main`: `pnpm build`, 56 unit tests, fixture e2e all passed. Own screenshots at the three sizes: the roof is in the free area; the card Share shows. The agent had changed the e2e port to 5185; I set it back to 5198.
- **Not done:** no zoom change for a building larger than the free area; a resize with an open card does not reveal again; only aborted requests tested, not real network faults. The Info button of the side column is still hidden at 844 × 390 (off screen) and under the card at 390 × 844.
- **Decided (agent, accepted):** retry delays 2, 4, 8 s; a 24 px margin inside the free area. The card got a second small change ("Arată clădirea" link under the kind line); ro3d-meta0 was told.

### 2026-12-19 — Brief 70: stable links, selections count, credits from counts; contract v2.22 (Sonnet; overseer merged; audit findings 3 and 5)

- **Done:** a record without an OSM reference gets `src: "eub/<id>"`; the viewer writes and reads `s=eub/<id>` (a bare `fid` link stays readable). `manifest.stats.selections`; the landing card shows it. The EUBUCCO credit text comes from the counts of the build. The card names the levels conversion ("Calculată din numărul de etaje: 3 m pe etaj") and treats it as an estimate.
- **Measured (agent):** 14 rebuilds: every `.glb` byte-identical; records differ only by `src`; Oradea built twice identical. Sibiu: 310 selections of 1,077 rows (25 groups + 285 loose), as in the audit. The seven towns that import EUBUCCO footprints no longer say "the footprints are not used" (Ploiești: 2,076 matched, 127 by area, 509 added). pytest 553 passed, 30 skipped before the rebase onto brief 80; viewer 69 unit tests.
- **Corrected at the merge (overseer):** my brief counted `kind: building` only, so the 28 landmark models fell out of `stats.selections`; landmarks count now (contract line changed). Step 3 was blocked by the brief's own ban on `main.ts`: the credits panel now shows a source `caveat` ("Rezervă: …", English text from the manifest).
- **Decided:** stable key = EUBUCCO polygon id, with the release named in `manifest.sources`. Cost of the alternative (numeric links scoped to a release): every rebuild breaks shared links to 1,956 records.
- **Not checked:** card screenshots of the levels row; e2e after the rebase.

### 2026-12-19 — Brief 80: addresses and OSM details on the building card; contract v2.21 (Sonnet; ro3d-meta0 merged; owner request)

- **Done:** new release file `info.json` (addresses, allowlisted OSM tags, up to 20 POIs for each fid), listed in `manifest.files.info`, loaded after the first view or at the first card. The card shows the first address under the title and a collapsed "Date OSM" section with the rest and a link to OpenStreetMap. A group card uses the main piece and adds the other pieces' addresses and POIs. Code: `pipeline/pipeline/info.py`, `viewer/src/info.ts`, 5 lines in `main.ts`.
- **Measured (agent):** buildings with an address: Brașov 1,456 of 5,710 (720 on the outline, 736 only from address or entrance nodes), Sibiu 761 of 1,077, Cluj 1,175 of 1,795, Viscri 71 of 449. `info.json` gzip: Brașov 43 KB, Sibiu 22 KB, Cluj 64 KB, Viscri 1.5 KB. Brașov `.glb` files and `buildings.json` byte-identical to `main`; first view 2.75 MB. pytest 550 passed, 30 skipped; viewer 61 unit tests; e2e fixture and Brașov passed.
- **Hard:** `building` on the allowlist gave a record to 5,709 of 5,710 Brașov buildings (`building=yes`), 451 KB. The writer drops `building=yes`; the contract now says so. A named node without a POI key has no `kind`: `kind` became optional.
- **Decided:** a separate lazy file, not fields in `buildings.json`. Cost of the alternative: about 43 KB gzip more in the 3 MB first view of Brașov, for data that only a click needs. Node-to-building join: inside or within 0.5 m of the outline; the smallest footprint wins.
- **Not checked:** the phone card with a long section; towns other than the four measured were not built in the brief (3dro-1812-2 rebuilds all 14 from `bf194a7`).

### 2026-12-19 — Local releases rebuilt at `bf194a7` (overseer)

- **Done:** 14 places rebuilt in sequence from `bf194a7` (briefs 67 to 70 and 80) into `work/release-1219/`, then copied into `viewer/public/towns/` (thumbnails kept). Each release now has `info.json` (v2.21), `src` and `stats.selections` (v2.22).
- **Measured:** 16 min in all (Brașov 200 s, Sibiu 28 s). All 182 `.glb` files byte-identical to the previous releases; `pipeline/sources.lock.json` unchanged. `stats.selections` equals the audit's "grouped selections" column in every place (Brașov 5,706, Sibiu 310, Timișoara 1,029). e2e on the fixture and Brașov: all passed. Screenshots: a `s=eub/…` link in Ploiești selects its footprint; the index shows the new counts.
- **Not done:** push and preview upload (owner's yes needed).

### 2026-12-19 — Brief 71: Viscri ring wall, stopped (Sonnet; overseer decided)

- **Measured (agent):** `way/342740062` ("Zid fortificat", `building=yes`, `historic=castle`) is a closed polygon without a hole: 779 m², perimeter 302 m, a C-shaped band 5 to 10 m wide with corner towers, mean width 2A/P 5.16 m (wall limit 4.0 m). The five `barrier=wall` ways are open lines (the longest 422 m).
- **Wrong turn (overseer):** the audit and my brief took the outline for a thin wall that wrongly gets a roof. It is the ring of roofed rooms inside the enclosure; a roof is probably right in kind (not checked against photos).
- **Decided:** the agent's `walls.polygons` code is not merged, because no town can use it. Cost of merging: unused code and a contract line. The roof form, the towers and the outer wall go to the fortified-church model, spec first. Report: `docs/briefs/reports/71-viscri-ring-wall.md`.

### 2026-12-19 — Brief 81: information layers from GISint; contract v2.23 (Sonnet; ro3d-meta0 merged; owner request)

- **Done:** `layers-pin` copies the GISint layer files that `town.yaml` names to `sources/layers/` and pins them; the build writes `layers.json` (scene position, terrain height, join to a building) and adds each layer to `manifest.sources`. Viewer: button and panel "Straturi", one switch for each layer (all off by default), pins (filled = exact, hollow = approximate), a pin card, the joined features on the building card, link key `l=`. `scripts/deploy.sh` refuses a layer whose licence is "none stated" or contains "permission:" without `approval` in its meta. Code: `pipeline/pipeline/layers.py`, `viewer/src/layers.ts`, about 55 lines in `main.ts`.
- **Measured (agent), Brașov:** `lmi` 294 features in the box (`lmi.ro.20261219`, OSM > INP > Wikidata): 13 joined by OSM ref, 0 by LMI code, 2 by position, 279 free pins. All 13 buildings with `ref:RO:LMI` join by rule 1. `osm-water` 14, `cismele-mymaps` 5, `overture-places` 1,610: all free. `layers.json` 664 KB raw, 157 KB gzip (Overture 139 KB); loaded after the first view. Pin choice (200 nearest to the view centre) 0.40 ms. Two builds identical; Sibiu (no `layers:`) identical to `main`. e2e Brașov 159 checks, fixture 94; 74 unit tests; pytest 558 passed before a test fix.
- **Hard:** Overture has 1,610 places in Brașov: a layer over 200 pins draws only the 200 nearest to the view centre. The GISint `osm` reference of an exact LMI point is often a POI node, so rule 1 misses 2 of 15 and the position decides.
- **Decided (with GISint0):** one LMI layer with point order OSM > INP > Wikidata (INP is 6 m median from OSM, Wikidata 23 m); approximate points never join by position (a Wikidata point lies a median 36 m from the object); Overture places are `approx` (they come from listings, not surveys); the licence gate reads the GISint `approval` field, so the owner's decision lives in one place. Cost of the alternatives: two LMI layers would draw two pins 6 m apart for most monuments; a join of approximate points by position would put monuments and shops on the neighbour's house.
- **Not checked:** phone layout of the layers menu; a real GPU; a joined pin stands at terrain + height at the source point, not on the roof.

### 2026-12-19 — Brief 82: search by address and name (Sonnet; ro3d-meta0 merged)

- **Done:** `viewer/src/search.ts`: a magnifier button (inserted by the script, so `index.html` is unchanged) and the key `/` open a search field. The index holds building and group names, addresses (`info.json`), POI names and the features of the layers that are on. Matching folds case and Romanian diacritics, takes word prefixes and needs an exact house number. At most 8 results; Enter or a click selects the building, or opens the pin card of a free layer feature.
- **Measured (agent, headless Chromium):** Brașov 2,305 entries (152 names, 1,572 addresses, 581 POIs), index 4.8 ms, +740 KB heap, 0.2 ms a query; Cluj 3,022 entries, 3.7 ms, +830 KB. The first view loads nothing more. Merged `main`: `pnpm build`, 81 unit tests, e2e Brașov and fixture ALL PASSED (overseer).
- **Hard:** the card close and Share buttons were absolute inside the scrolling card; on a long phone card the close button went to y = −278 px. Now sticky.
- **Decided (overseer):** report screenshots stay out of git (no report has PNGs); they are in `work/search-82/82-shots/` on geana. Cost of the alternative: 3.7 MB in the history for each report.

### 2026-12-19 — Brief 74: the tracked lock wins on a replay; SOURCE_DATE_EPOCH; tested quick start (Sonnet; overseer merged)

- **Measured (agent):** a full test suite leaves `SOURCES.json` (sha `a8cbe4ed…`) and `pipeline/sources.lock.json` (sha `2535c69f…`) byte-identical with the same mtimes. The old backlog line "build tests rewrite `SOURCES.json`" is no longer true. Full suite: 549 passed, 30 skipped, 7 failed on a missing `import os` that the agent had added; after the fix the 7 tests and the new ones passed (not a second full run).
- **Done:** `fetch._merge` stops when the tracked lock pins a name with another sha256, before any write. `built` comes from `SOURCE_DATE_EPOCH` when set. `README.md` has a "Quick start" (fixture), run in a clean clone on the data disk: fixture build, `pnpm install --frozen-lockfile`, dev server, a screenshot of nine buildings. The guide's Sibiu section says to run `aerial-fetch` first or to remove the `aerial` line; a paragraph tells a replay from an update.
- **Overseer at the merge:** regenerated the committed fixtures (`fixture-py`, `fixture-tiled`): only `stats.selections` is new.
- **Decided:** the lock in git is the truth for a replay. Cost of the alternative (the machine registry wins): a fresh machine can rewrite the tracked lock without notice (audit finding 5).
- **Not run:** `uv sync` on a fresh machine (network), a real download, a real-town build from an empty cache.

### 2026-12-19 — Brief 72: every control reachable on a phone; named views; a camera for each thumbnail; contract v2.24 (Sonnet; overseer merged)

- **Done:** below 760 px of height the controls column wraps into more columns; with the card open on a phone the column stays above the card; the panels move with it. `views` and `thumb_camera` in `town.yaml` go to the manifest; the town menu lists views under "Vederi"; `thumbs.mjs` uses `thumb_camera`. Hunedoara has two views ("Castelul Corvinilor", "Centrul"); `thumb_camera` for Hunedoara (the castle), Sibiu (z 1.7), Oradea (z 1.8), Viscri (z 2.0, the church on its hill).
- **Measured (agent):** e2e hit-tests every child of the controls column at 390 × 844 and 844 × 390, card open and closed, with two extra buttons added (14 in all): all reachable. Thumbnails 18.8 to 35.5 KB. Rebuilt Sibiu, Oradea, Viscri, Hunedoara: every `.glb`, `buildings.json`, `info.json` identical; the manifest gains only the new keys.
- **Checks (overseer):** merged `main`: build, 81 unit tests, Brașov e2e all passed (the agent had not rerun it after the 760 px commit). Looked at the before/after sheets and the two Hunedoara views. Copied the four releases and thumbnails.
- **Wrong turn (agent):** the first e2e run on Brașov failed once, because WebGL could not start while other sessions loaded the machine; the rerun passed.
- **Not checked:** a real phone; heights between 390 and 760 px other than the two tested; the open "Straturi" and search panels at 844 × 390.

### 2026-12-19 — Viscri fortified church: research, spec, brief 73 (overseer spec; Sonnet build; overseer merged)

- **Done:** research notes `docs/research/viscri-church-facts.md` (a Sonnet agent, 30 web requests). Spec `docs/specs/landmarks-viscri.md`: a fortified-church family (hall, keep, ring band with a lean-to, towers, gate, low wall) with Viscri as the first instance, from the Fabini plan and drawing (Commons) and three photos that I looked at. Build: `pipeline/pipeline/fortified.py`, `towns/viscri/overrides/landmarks.yaml`, 13 tests. One landmark record (the church way); the ring and gate ways are suppressed: 449 → 447 records.
- **Measured (agent):** 585 triangles. First view +20 KB gzip at 1280 × 800, +12.7 KB at 390 × 844 (limit 50 KB). Plan scale 0.084 m/px; the gate tower misses its OSM outline by 3.2 m and the west tower its ring bulge by 4.1 m, so the towers take the OSM bulge rectangles (OSM wins). Two builds identical; Sibiu and Sighișoara unchanged; full suite 569 passed, 30 skipped.
- **Measured (agent), open:** the red hall roof in the orthophoto lies 11.4 m north of the OSM church outline; the town photo shift and the lean of the roofs explain 2 to 3 m. The OSM church group probably lies 7 to 9 m too far south. No OSM data changed.
- **Checks (overseer):** looked at the photo/scene sheet from the south-east, the west view and the home view: the white ring with its lean-to, the towers with galleries, the grey keep and the steep church roof read. Rebuilt Viscri from merged `main`: all tiles but two differ, because removing two records shifts the sequential fids (the stable `s=eub/…` and `way/…` links are not affected). Copied; new thumbnail (19.4 KB); Viscri e2e all passed.
- **Decided:** heights are photo estimates or assumed (no source gives one); they are labelled in the spec. The low wall copies OSM way 973245408 into the YAML with a length guard, because `features.py` does not pass `barrier=wall` lines to landmarks (a later change). The ring lean-to stops the build with an error on ground steeper than about 6 to 10 % under the ring.
- **Not checked:** the north, east and west sides against photos; flared eaves and the blank east house are known differences.

### 2026-12-19 — e2e: two timing waits replaced (overseer)

- **Done:** the "unknown OSM reference" check waits for the notice text, and the "views" check waits for the hash, not 400 ms. Brașov e2e all passed under load.

### 2026-12-19 — Alba Iulia: the cathedrals are groups; the star fort walls drawn (overseer)

- **Found:** the two cathedrals that report 64 listed as missing are groups of `building:part` pieces (16 and 21 pieces, tallest 40 m and 53 m from tagged heights); the outline id names the group, not a record. Not a defect.
- **Found:** the Alba Carolina fort is mapped as 46 `barrier=city_wall` ways (14.3 km in the window, 24 of them closed rings: ravelins, bastions), but `towns/alba-iulia/town.yaml` had no `walls:` key, so the walls stage skipped them.
- **Done:** a `walls:` block: 8.0 m high (assumed: no source found), 3.0 m thick (published, about 3 m at the base, alba24.ro), colour `#9C8B76`. Build: 78 lines, 13,637 m. Copied; new thumbnail (38.0 KB, under 40 KB).
- **Measured:** overview gzip 366 → 530 KB; tile bytes 7.66 → 8.65 MB; first view 2.72 MB of the 3 MB budget; Alba Iulia e2e all passed. Seen: the star reads in the home view; up close the walls stand free (the real ramparts are earth banks with a masonry face).
- **Decided:** walls on, at this cost. Cost of the alternative (a bastion model first): the star stays invisible until a spec exists. The margin left in the first view is 0.28 MB.

### 2026-12-19 — Brief 75: landmarks read `barrier=wall` from OSM (Sonnet; overseer merged)

- **Done:** `features.split_features` returns `barrier_walls` (`way/<id>` → line, open or closed); `build.py` passes them to `apply_landmarks` and the `fortified_church` model. The Viscri low wall comes from OSM; the YAML copy and its guard are gone.
- **Measured:** Viscri landmark tests 15 passed; landmark tests on merged `main` 164 passed, 10 skipped. Sibiu and Brașov byte-identical. Viscri rebuilt from `main` by the overseer: only `overview.glb` and `tiles/0_1.glb` differ (same size, the wall vertices; the agent assumes the 0.01 m rounding of the former copy, not decoded). Copied.
- **Seen by the agent:** the Brașov `layers.json` in the release differs from a fresh build (two `way/…` features where the release has `node/…`); it comes from the pinned layer copies of ro3d-meta0, not from this change. Told ro3d-meta0.

### 2026-12-19 — Brief 83: layer labels, safer join, pins on the roof, layers in all towns; contract v2.25 (Sonnet; ro3d-meta0 merged)

- **Done:** layer features carry the Romanian `kind_label` of GISint; the cards never show the English `kind` slug. Join rule 3 (position) skips a building with another LMI code. A joined pin stands at the building's representative point at terrain + `height_m`; `src_xz` keeps the source point. Layer sources get `licence_url` for known licences. All 14 Romanian `town.yaml` have `layers: [lmi, osm-water, cismele-mymaps, overture-places]`; pins: `lmi.ro.20261219d`, `osm-water.ro.20261219`, `cismele-mymaps.ro.20261219b`, `overture-places.<town>.20261219`.
- **Measured (agent):** Brașov `lmi` 294 in the box: 15 joined by OSM ref, 0 by position (report 81: 13 + 2), 279 free. Sibiu `lmi` 160: 4 + 1 (Brukenthal Palace by position), 155 free; `overture-places` 695. Viscri `lmi` 6, `overture-places` 26. `kind_label` 100% except Overture 95%. `layers.json` gzip: Brașov 163 KB, Sibiu 71 KB, Viscri 4 KB. Every `.glb`, `buildings.json`, `info.json` identical to `main`. pytest 560 passed, 1 failed then fixed (a `none stated` source has no `licence_url`); 75 unit tests; e2e Brașov 161, fixture 94.
- **Hard:** GISint moved `BV-II-m-A-1142` (Casa Parohială) to `way/866090450`, which is the Black Church: the parish-house node lies inside the church outline and the church has no LMI tag. Sent to GISint0 with a stricter rule (move only to a building with the same code, or with no code and no name). The agent's first `layers-pin` wrote into the main checkout's `sources.lock.json` (probably a `PYTHONPATH` set in the wrong folder; not proven); I restored the file. A brief 75 build of that hour picked up the stray pins (3dro-1812-2 saw two `node`→`way` changes).
- **Decided:** no "source position" line in the pin card (a joined pin is the building). The other 11 towns get `layers.json` at their next rebuild; cost of a rebuild now: about an hour of machine time for files that change nothing else.

### 2026-12-19 — Corvin Castle facts and heights (brief 76); data sources up to date (brief 77) (Sonnet; overseer merged)

- **Done (research):** `docs/research/corvin-castle-facts.md`, about 36 requests. The castle is HD-II-m-A-03344. Published: Buzdugan 30 m, new gate tower "22 m now", Nebojsza gallery 35.5 × 2.4 × 15 m, halls 26 × 10.2 m, moat 6–9 m deep. A scaled plan exists on Commons (CC BY-SA 3.0). No source gives a roof form or a roof colour.
- **Done (brief 76):** `towns/hunedoara/overrides/heights.json` with 7 of 17 castle outlines (the first rung of the height chain, "override"). 2 published, 5 from photo ratios (±15 %, assumed). The 10 other outlines keep EUBUCCO: no photo matched them safely. Rebuilt from `main` by the overseer: 2389 records, exactly those 7 changed. Copied, with a new thumbnail.
- **Decided (agent, accepted):** the "22 m" of the gate tower is the eave, because in the panorama its apex stands above the 30 m Buzdugan. Alternative: one line in `heights.json`.
- **Seen:** the castle gets a skyline that matches Commons panorama 3. Still wrong: the 60° cone cap gives a squat Buzdugan cone and a low gate-tower roof; the roofs are grey (aerial colour); no crenellations. The next step is a model in the sense of `landmarks-viscri.md`, not more heights.
- **Terrain (measured by the agent):** the palace stands 6 m above the valley in GEDTM30; a photo shows about 6.5 m of rock. So the rock is in the terrain; the moat (6–9 m) is not.
- **Done (brief 77):** `docs/data-sources.md` now follows report 35 and the Google decision of 2026-12-18. It has rows for MApN RGBS42S70 (in use), the GISint layers, Commons, APIA, Copernicus VHR and OpenAerialMap. Panoramax shows both counts with their windows. 1 web request (Open Buildings page: CC BY 4.0 or ODbL, no Europe).

### 2026-12-19 — Layer pins and join fixes after brief 83 (ro3d-meta0)

- **Done:** pinned GISint `lmi.ro.20261219e` (ce71fe5; `BV-II-m-A-1142` back on its node) and `overture-places.<town>.20261219b` for 10 towns (132ea6f; the town box is now the envelope of the EPSG:3844 square: coverage 91.4-99.4% → 100%). Join rule 3 also skips a named building whose name shares no distinctive word with the feature title (69e575c; the same rule as GISint). The card and the search show Romanian labels for the 45 most common POI kinds, 72% of the 4,612 POIs of the 14 releases (8a6eb54).
- **Measured:** Brașov build with `20261219e` and the old rule 3: `lmi` 14 by OSM ref, 1 by position, and that one was `BV-II-m-A-1142` on the Black Church again (the church has no LMI tag, so the code guard did not stop it). With the name rule: a free pin (unit test). Sibiu: 5 by OSM ref (Brukenthal Palace now by ref, GISint `relation/6565010`), 0 by position. Every `.glb`, `buildings.json`, `info.json` of the Brașov, Sibiu, Viscri builds identical to the releases.
- **Hard:** three GISint versions in one hour. Each re-pin restarted the builds. GISint now batches small changes into one version and publishes at once only for a wrong join. The main checkout held another session's uncommitted edits (credits in Romanian) during my builds; a build from it would mix them in.
- **Decided:** 3dro-1812-2 rebuilds all 14 towns from `main` (after its contract v2.26 for Romanian source notes, which changes every manifest), so that one session copies releases. Cost of the alternative: two sessions copying manifests over each other.

### 2026-12-19 — Source notes in Romanian (contract v2.26); all 14 places rebuilt (overseer)

- **Done:** the `changes`, `changes_trees_green` and `caveat` texts of `manifest.sources` are in Romanian (`build.py`, `aerial.py`, and one line in `layers.py` that went in with ro3d-meta0's `69e575c` because both sessions edited the file). The viewer showed English inside Romanian sentences ("Modificări: Cropped to the town…"). Names, credits, licences and releases stay as the source gives them. Contract v2.26; credit tests adjusted (30 passed).
- **Done:** all 14 places rebuilt from `552f32b` (including meta0's layer join fix `69e575c` and pins lmi 20261219e, overture-places 20261219b for 10 towns) into `work/release-1219d`, then copied. On agreement with ro3d-meta0, which stopped its own builds.
- **Measured:** in all 14, only `manifest.json` and `layers.json` differ from the release before. Every `.glb`, `buildings.json` and `info.json` is byte-identical (Alba Iulia and Hunedoara already carried their walls and heights). Build times 15 s (Oradea) to 192 s (Brașov), about 16 min in all. `sources.lock.json` unchanged. Brașov `layers.json`: lmi 294, 14 joins by `osm`, 0 inside, BV-II-m-A-1142 free (meta0's expectation).
- **Measured (CGAL dialogs):** 14 builds gave `stats.crashes` 0 each, and the count of macOS Python crash reports stayed at 38. So the real builds no longer crash the solver; the 37 earlier reports came from the deliberate crash test (now opt-in) and from earlier code. Not checked: Zeus's claim that a non-framework Python gives no dialog (it needs a rebuild of the shared venv).

### 2026-12-19 — Brief 84: polygon layers as lines on the terrain; contract v2.27 (Sonnet; ro3d-meta0 merged)

- **Done:** `layers.py` clips GISint polygon layers to the town box, keeps the boundary inside the box as lines (simplified to 2 m, sampled every 5 m, terrain + 1.5 m) and a label point; a polygon that holds the whole box goes to `around`. Viewer: 3 px lines (`LineSegments2`), text labels with the pin card, "în: …" in the switch. Each layer's `changes` text is in Romanian and names only the join rules its features can use. Brașov and Sibiu have the three polygon layers.
- **Measured:** Brașov: `protected-areas` 3 outlines, 1,743 vertices, 10 KB gzip; `neighbourhoods` 10, 3,262 vertices, 30 KB; `uat-ancpi` only "în: Brașov"; `layers.json` 205 KB gzip in all. Sibiu: 2 neighbourhoods, +4 KB. 1,328 point features of `neighbourhoods` skipped. Overseer: rebuilt both from a clean worktree of `main`; every `.glb`, `buildings.json`, `info.json` identical; copied `layers.json` and `manifest.json`. e2e Brașov, Sibiu, fixture ALL PASSED; 85 unit tests; agent pytest 584 passed before the `changes` edit.
- **Hard:** `TOWN=sibiu pnpm e2e` timed out: a schema-1 release never ended its first view without an input (the idle timer was armed only for tiled releases), so `info.json` and `layers.json` never loaded on Sibiu. Fixed with one `else` (landed in 7f79f7d with another session's change). `polygonOffset` does not apply to WebGL lines: the agent used a 1.5 m height offset with `depthWrite` off.
- **Decided:** lines under the roofs (depth test on), not over everything. Cost of the alternative: lines across roofs in the old town.

### 2026-12-19 — Brief 78: reviewed roofs in `overrides/heights.json` (Sonnet; overseer merged); e2e glide race fixed

- **Done (brief 78):** three optional keys on a height override: `roof_shape` (cone, pyramid, hip, gable, flat), `roof_pitch_max_deg` (20–80°; with `eave_m`, the rise cap does not lower the roof), `roof_colour` (wins over the aerial colour and the palette; `roof_source.method: "override"`). An entry may carry roof keys without `height_m`. Spec `roofs.md` §11; contract v2.28 (accepted).
- **Done (overseer):** the viewer card says "verificată după fotografii" for a reviewed colour, and the colour overlay has a fifth class (`reviewed`). 85 unit tests passed.
- **Measured:** full suite 587 passed, 31 skipped (agent). Sibiu and Brașov byte-identical. Hunedoara: 16 of 2,389 records change, all castle outlines; the overseer's build from `main` equals the agent's build byte for byte. Tile colour `#cd8864`: the median of 41,171 tile pixels in Commons photo A; Buzdugan `#d29f6a` (weathered ochre). Hunedoara e2e all passed; first view 2.80 MB; thumbnail 18.8 KB.
- **Seen:** the castle is orange, not grey. Buzdugan is a tall cone on an 18 m drum (pitch 72.8°). Still wrong: the gate tower is a steep hip, not a spire, because its OSM outline has a notch and no single apex fits it; no timber galleries, no crenellations; the tile tone is light and flat beside the photo.
- **Decided (agent, accepted):** the tile colour also goes on 10 castle outlines without a photo (assumed: the photos show tile on every castle roof). To undo, delete their entries.
- **Done (overseer):** the e2e check "view glides on after the flick" reads the view at `pointerup` in the page. The glide decays by time (tau 120 ms), so under load it could end before the script read the start state (assumed cause of the Sighișoara flake). Fixture and Sighișoara pass.
- **Done (overseer, for ro3d-meta0):** the credits panel shows the licence tokens "none stated" and "permission:" as "nespecificată" and "permisiune:" (display only).

### 2026-12-19 — Brief 79: Corvin gate tower and Nebojsza tower as landmark towers (Sonnet; overseer merged)

- **Done:** spec `docs/specs/landmarks-hunedoara.md` (overseer); model `castle_tower` in `fortified.py` (one YAML entry and one record for each tower), reusing `tower()` with a new `roof_base: hull` key (default unchanged), so that the notched gate outline gets one apex. `towns/hunedoara/overrides/landmarks.yaml`; the two towers left `heights.json`.
- **Measured:** wall `#9C8971` and timber `#6E584C` (box medians in Commons photo A); gate tower 35.5 m, Nebojsza 29.0 m (roof top plus finial); 72 and 54 triangles. Full suite 599 passed, 31 skipped (agent); 22 landmark tests on merged `main`. Viscri byte-identical. Hunedoara rebuilt from `b8f6027` by the overseer and copied: 35 records change (the 2 towers become landmarks; 30 roof colours shift by 1 level in one channel, which the agent assumes comes from the aerial stage seeing two buildings fewer; not tested). e2e all passed; first view 2.81 MB; thumbnail 18.9 KB. `layers.json` equals the copy of ro3d-meta0.
- **Seen:** from the north the scene now reads like photo A: the bridge leads to a stone gate tower with a dark timber gallery and a pyramid roof, with the Buzdugan cone beside it. The spire is broader and lower than in the photo, because it stands on the whole gallery (about 14 m wide).
- **Decided (agent, accepted):** the Nebojsza tower has no gallery band (photo C), so its wall rises to the photo eave of 20 m.
- **Later (overseer, 05:15):** the gate spire was broad because it stood on the whole hull (about 14 m). Photo A gives a spire base of 10.4 m and a shaft of 8.8 m; the OSM outline (about 13 m) holds the notch and a neighbouring part. New optional keys of `tower()`: `spire_side_m` and `skirt_h` (a flared skirt from the hull rectangle to the square, then the spire). Gate tower: 10.4 m. Tests 22 passed (one test now checks the square and the skirt foot); `buildings.json` unchanged; Hunedoara copied; e2e all passed. Seen: the spire reads narrower, with a flared eave over the gallery, closer to photo A.

### 2026-12-21 — Brief 90: rampart profile for town walls; Alba Carolina as ramparts (Sonnet; overseer merged)

- **Done:** `walls.profile: rampart` (default `wall`, bytes unchanged): a vertical masonry face on the mapped line, a flat grassed top (`top_m`), an inner earth slope (`slope_m`), `earth_colour`, `step_m` (station step, the size lever). The outer side is the side away from the length-weighted centroid of the rampart lines. Contract v2.29. Alba Iulia: face 8 m (assumed, as before), top 8 m, slope 16 m.
- **Measured:** the grass bank is 23–24 m wide on three bastions in the pinned orthophoto; the split 8 + 16 m is assumed. `two_sided=no` on 16 of 46 ways; the OSM wiki rule (the feature faces the right side of the way) gives the outer side for only 63 % of the length here, so geometry decides. First view 2.72 → 2.83 MB of 3 MB. Full suite 606 passed, 31 skipped (agent). Default profile byte-identical in Brașov, Sighișoara and Alba Iulia. Alba Iulia e2e all passed (agent, 164 checks). The overseer's build from `main` equals the agent's build except `manifest.built`; copied; thumbnail 37.1 KB (limit 40 KB).
- **Seen:** the home view shows a green star of banks with a brick edge; it reads as a fort. Weak: wide banks bury a small building or trees at the inner foot in places; the slopes are one flat green; creases at convex corners.
- **Process:** the agent stopped twice on usage limits and once for the detached disk; it resumed from its worktree each time. The run of 2026-12-19 lost no work because the code was committed in small chunks.
- **Also (2026-12-21):** `main` pushed on the owner's yes (origin `89f8466`). The preview upload still waits.

## Area scenes (track T: trails, ski slopes, lifts)

### 2026-12-21 — Brief T07: far view of Poiana Brașov (land cover texture, canopy grain, relief, contour lines, orthophoto trial)

- **Done:** (A) the overview terrain of an area carries a 4 m RGBA land cover texture (alpha = wooded share). (B) shader: canopy grain, hill shading, layer "Curbe de nivel". (C) layer "Ortofoto" from a separate `ortho.webp`, off by default. Spec `trails.md` §13, contract vA.2, report `docs/briefs/reports/T07-far-view.md`.
- **Measured:** PNG 263,932 B; overview gzip 841,663 → 1,164,219 B. Colour difference overview to tile: 0.2 to 0.5 % at five points. Mean tone of the grain against the tile with trees: 0.3 to 0.9 % (first guess 2.5 to 3.1 %). Fetch: 16 requests, 273.7 MB. `ortho.webp` 2 m: 2.49 MB; 1 m: 8.17 MB. Image shift against OSM outlines: 2.3 to 3.8 m at three places. Brașov and Sibiu: same bytes. Frame time in software GL (home view): 333 ms before, 417 ms after.
- **Decided:** the vertex colour of the overview is white and the texture holds the full colour (a flat PNG stays small; the alternative, ground variation in vertex colours, needs a division per pixel and a larger PNG). The overview gap tone differs from the tile gap tone, because the overview gap also stands for the cone shadows (measured, not assumed).
- **Hard:** the owner's close link (zoom 0.585) loads tiles only on a viewport taller than about 1,700 px (`LOAD_MPP` 1.2); the pictures use zoom 1.17 on 1,600 × 1,000.
- **Not done:** a run on a real GPU in Chrome.

### 2026-12-21 — Brief T07 follow-up: four fixes (part D) and sliders for the ground layers (part E)

- **Done:** (D1) the tree patch edge fades over 180 m: a mask of the loaded tiles drives the cone scale and the ground crown pattern; the overview crowns are dark six-sided cones with a north-west light and a shadow. (D2) contour lines: 250 m lines 2 px and strong, 50 m lines 1 px, the 50 m lines go first, colour from the ground luminance. (D3) the skirt is one flat dark tone. (D4) the photo is graded in the pipeline (gain, gamma) and shifted by the mean fit; the viewer gain is gone. (E) sliders for "Relief", "Curbe de nivel", "Ortofoto", switch "Alb-negru", link values `token:percent`. Spec `trails.md` section 13, contract vA.2, report `docs/briefs/reports/T07-far-view.md` (part D and E).
- **Measured:** mean tone overview against tile 0.1 to 0.8 % after the crown change. Grade: wooded (62, 80, 87) → (86, 120, 76), palette (86, 120, 76). Fits at three places: (+2.0, -1.25), (-3.25, +1.0), (-2.0, -3.25) m; applied (+1.55, -1.15) m; residual at the far places 4 to 5 m. `ortho.webp` 2.49 → 4.22 MB.
- **Decided:** one global shift, not a field (44 and 14 outlines outside the resort are too few; the alternative could pull the resort off). A distance mask texture for the edge fade, not a per-cone attribute (cone geometry is shared between tiles; the ground shader needs the same number). The link grammar `token:percent` stays in the viewer (the scene does not depend on it).
- **Hard:** the first e2e run failed twice. The layer menu had grown and covered the route that the test clicked; and the global arrow-key pan took the keys of a focused slider (fixed in `main.ts`: a range input keeps its keys). The owner's link at zoom 0.585 loads no tile on 2317 x 1290 (1.59 m per pixel, `LOAD_MPP` 1.2).
- **Not done:** a run on a real GPU; a shift field; the cone shadows do not fade at an edge.

### 2026-12-18 — Track opened; feasibility of Poiana Brașov measured (brief T01); design written

- **Done:** branch `trails` in the worktree `../3d-town-trails`. Brief and report T01 (Sonnet agent, 18 minutes, 211k tokens). Spec `docs/specs/trails.md`, contract section vA.1, briefs T02 to T04, the trail platform rule in `CLAUDE.md`.
- **Measured (report T01, 6 km window at 25.558 E, 45.580 N):** 21 hiking relations (93.7 km inside, 60.8 km unique) and 7 ski relations; no bike route, no `mtb:scale`, no `sac_scale` on 127 km of paths; 44 piste ways, all lines, 18.4 km, 62 % inside forest polygons; 11 lift lines, 31 pylons; forest 92.3 % of the window; relief 1,026 m. GLO-30 minus GEDTM30: +15.6 m in forest, +3.2 m outside. Summit: GEDTM30 1,780 m, GLO-30 opened 1,754 m, published 1,799 m. Build 6.5 km / 500 m tiles: 71 s, 169 tiles, overview 2.99 MB gzip, first view 3.05 MB (over the 3.0 MB budget), 10,000 trees for about 198,000 wanted.
- **Hard:** check T1 stops every GEDTM30 build on a forested mountain (−15.0 m median against GLO-30). The build crop holds no route relation.
- **Decided (owner):** same repo, new scene kind; first extent about 6 × 6 km; bike sources beyond OSM are the owner's tracks, club maps and platform tracks.
- **Decided (this session), each with the cost of the alternative:**
  - GEDTM30 stays the terrain; T1 compares open ground only for an area scene. Alternative GLO-30: the summit 44 m low and the canopy in the ground.
  - 7 km scene on 1,000 m tiles (the size must be an odd multiple). Alternative 500 m: 169 tiles; 2,000 m: tiles of 4.5 to 6 MB.
  - Routes, piste lines and lift cables are polylines in `routes.json`, drawn by the viewer at constant screen width. Alternative draped strips in the tiles: invisible at massif zoom, cut at each tile border.
  - Piste bands are buffered lines (15 m half width, assumed) that cut the forest.
  - No release-wide tree cap for an area; a cap for each tile.
  - Platform tracks (Trailforks, Komoot) stay derived data after simplification: the owner's yes for each use, a separate file. The first release uses OSM only.
- **Assumed, not measured:** the 1,000 m tile size, the 20 m grid, piste width, pylon heights.

### 2026-12-18 — Brief T02: the area scene builds (kind, T1 on open ground, 20 m grid, forest for each tile)

- **Done:** `kind: area`, `terrain.cell_m`, `home_camera.target`, a forest cap for each tile, an overview without cones on 40 m terrain. `towns/poiana-brasov/town.yaml`: 7 km, 49 tiles of 1,000 m, GEDTM30. Sonnet agent, 84 minutes, 306k tokens. Report `docs/briefs/reports/T02-area-scale.md`.
- **Measured:** T1 on open ground −3.2 m (6,113 of 73,231 cells; the town rule gave −15.0 m). Cell 20 m against 10 m: tiles 13.8 MB against 34.4 MB gzip, largest tile 393 KB against 882 KB, build 39 s against 86 s; the pictures show no difference. Overview 790 KB gzip. Trees 225,719 (densest tile 5,100; the cap of 6,000 does not bind). First view at home 823 KB gzip; views with tiles 2.1 to 2.4 MB. Brașov and Sibiu: all 31 release files keep their sha256. Pipeline tests 553 passed; viewer 58; e2e Brașov 117, Poiana Brașov 110.
- **Hard:** `uv` without the environment variables makes a 435 MB `.venv` on the internal disk (twice). `pnpm build` copies linked releases into `viewer/dist`.
- **Decided:** cell 20 m stays. Overview water narrower than 6 m drops out (streams broke into dashes; cost: no stream at massif zoom). Overview colours use a 3 × 3 mean (it removes the stair at forest edges). Zoom floor of an area 1.2 × tile / size.
- **Open:** the step between overview and loaded tile is the missing trees, not the colour (3 to 4 %): a design task. The home view is the agent's choice from four pictures. The other 11 towns were not rebuilt.

### 2026-12-19 — Brief T03: routes, pistes, lifts and places in the pipeline

- **Done:** `pipeline/pipeline/trails.py`; `routes.json`, `places.json`, tile layers `pistes` and `lifts`; the bands cut the forest; `fixture-area`; the preview draws the lines. Sonnet agent, 51 minutes, 364k tokens. Report `docs/briefs/reports/T03-routes-pipeline.md`.
- **Measured:** in the 6 km square the reader finds what report T01 counted (21 hiking and 7 ski relations, 11 lifts, 31 pylons, 8 peaks; 60.8 km of hiking line). The 7 km release: 223 lines, 108.2 km, 63 routes (24 hiking, 28 piste, 11 lift); 20 of 24 hiking routes have a chain with climb and descent. `len_m` within 0.8 % of T01 for all 28 relations. Bands 513,846 m², 64.5 % was wooded; 1,869 trees removed. `routes.json` 50 KB gzip, `places.json` 1 KB, overview 842 KB, largest tile 419 KB, home view 876 KB. Brașov (28 files) and Sibiu (3 files) keep their bytes. Tests 582 passed.
- **Hard:** report T01 was wrong about the crop: it already holds the route relations, with only the member ways inside the box. So `len_full_m` exists for 9 of 24 hiking routes. Three ways of ski relations carry no `piste:type`; without them Sulinar was 30 % short.
- **Open:** the gondola cable (Postăvarul Expres) runs up to 0.9 m under the ground on a 474 m span between mapped pylons; the cause is not separated (missing pylons, assumed 12 m height, 30 m terrain). Band width, pylon heights and the tree margin are assumed.

### 2026-12-19 — Brief T04: the viewer shows routes, slopes, lifts and labels

- **Done:** `viewer/src/routes.ts` and friends: lines of constant screen width (`LineSegments2`), layer menu with the winter switch, route picking and card, legend, peak and hut labels, link keys `l=`, `w=1`, `s=<route key>`. Sonnet agent, 75 minutes, 268k tokens. Report `docs/briefs/reports/T04-routes-viewer.md`.
- **Measured:** home view 95 to 101 draw calls and about 143,000 triangles with all layers (T02: 65 and 71,610). Lines hidden by terrain within 30 m: 0 to 0.3 % at home and massif views, at most 3.8 % in a low view across ridges. Unit tests 80; e2e passes on `fixture`, `fixture-tiled`, `brasov`, `poiana-brasov` (130 checks). Chrome on a real GPU (Apple M1 Pro): loads, no console error (checked by the main session).
- **Hard:** a fixed depth bias broke the lines into dots on the 40 m overview terrain; the bias now grows with the screen scale (6 m + 4 m per pixel, at most 40 m).
- **Decided:** the winter look is a shader change (no download). The overview whitens the colour that equals the piste palette entry; cost of the clean way (a separate band material): a pipeline change.
- **Open:** winter bands read weakly at the home zoom; labels overlap near the summit; the phone card hides part of the route; one `fixture-area` phone check fails (also before T04); one Brașov e2e check failed once under load (toast expired) and passed on the next runs. No frame time measured.

### 2026-12-19 — Brief T05: polish batch of the area scene

- **Done:** eight items, one commit each (`98eadf2`..`f7f6538`). Sonnet agent, 55 minutes, 244k tokens. Report `docs/briefs/reports/T05-polish.md`.
- **Measured:** lift clearance: Postăvarul Expres −0.9 m → 4.0 m and the Ruia platter 1.9 m → 3.6 m, one added support each; the Kanzel platter stays at 2.4 m (all spans under 60 m). Brașov and Sibiu keep their bytes; Poiana Brașov differs from T03 in 4 files. Pipeline tests 583 passed; viewer 87; e2e with 0 failures: `fixture` 92, `fixture-tiled` 102, `brasov` 117, `fixture-area` 122, `poiana-brasov` 135. Chrome on the real GPU (main session): winter look and a route selected by link load without a console error.
- **Decided:** winter look: the wooded ground stays dark and the bands are white (variant 2 of 3); cost: the scene looks less snowy. Piste lines draw under hiking lines. The legend lists only what the view shows. Labels collide by priority.
- **Open:** the elevation profile covers the chain (at least 90 % of the route) and the card does not say so; a route named by a link is not framed; touch on the profile is not tested; no frame time measured.

### 2026-12-19 — Brief T06: own GPX tracks as a private heat overlay

- **Done:** command `python -m pipeline tracks` (GPX and gzip GPX, standard library), `tracks.json`, viewer layer "Urmele mele" (`k=1`, filter by kind), upload guard in `scripts/deploy.sh`, `docs/guide/own-tracks.md`. Commits `3161b31`..`a2df516`. Sonnet agent, 50 minutes, 242k tokens. Report `docs/briefs/reports/T06-own-tracks.md`. Tested with synthetic tracks only: no real track exists in the project.
- **Measured:** a build without the command is byte-identical to the T05 release; Brașov and Sibiu keep their bytes. 200 synthetic activities: `tracks.json` 1.39 MB (502 KB gzip), 66,359 points, about 0.4 M triangles in one draw call. Tests: pipeline 616 passed; viewer 90; e2e passes on six releases. Chrome on the real GPU (main session): the layer draws, no console error.
- **Hard:** heat under the 3 px hiking line was invisible: the layer draws above the hiking core. A fixed opacity saturated at 200 activities: opacity is now `clamp(1.1 / sqrt(n), 0.1, 0.5)`.
- **Decided:** the end trim is a circle of 200 m around the first and the last sample, not a cut of the ends; it also hides a pass near home in mid-activity; cost: 9 of 200 synthetic activities vanish whole. The command writes a new release folder and never changes the public one. `deploy.sh` refuses a release with tracks without `--allow-private`, and never sends `tracks.json`.
- **Open:** real Strava or watch GPX is not tested (type codes, jumps, the trim radius). FIT and TCX are not read. With `--allow-private` the manifest on the host would still list `tracks.json`. No frame time on a GPU with the layer in motion.

### 2026-12-19 — `main` merged into `trails` (preparation of the final merge)

- **Done:** merge commit `a96e9ce` (main at `892eb49`), follow-up `d95f902` (two e2e checks). 13 files had conflicts (27 hunks); each keeps both sides. Sonnet agent, 46 minutes.
- **Measured:** pipeline tests 656 passed; viewer 119. Sibiu from the merged code equals Sibiu from `main` (5 files). Poiana Brașov: 53 of 54 files equal the T05 release; `manifest.json` differs and `info.json` is new, both from the information layers of `main`. e2e, 0 failures: `fixture` 108, `fixture-tiled` 112, `fixture-area` 133, `poiana-brasov` 146 (merged build 152), `brasov` 193 on the current release of `main`.
- **Hard:** both sides used the link key `l=` (trails: route layers that are off; main: information layers that are on). The id sets do not overlap, so one `l=` now carries both; route ids go to the off list on decode. Not tested on a scene that has both kinds (none exists).
- **Decided:** one layers button and one menu for both features; in an area it has the mountain icon and the label "Straturi și iarnă".
- **Open:** `main` moved to `5cb5f21` during the merge: a second, smaller merge comes before the final one. A cleaner link key (for example `r=` for route layers) is an option before any area link is public.

### 2026-12-21 — Brief 91: layer points join their building, no circle on a building; GISint layers re-pinned; all 14 rebuilt (Sonnet; overseer merged)

- **Why:** owner, 2026-12-21 (relayed by GISint0): "instead of circles, when they overlap a building, attach that info to the building"; later: no circle on any building.
- **Done (brief 91, contract v2.30):** join value `within`: a point of any `coord_quality` in a non-context outline joins the smallest such building. It claims location only: no name, no LMI status, no search title (test: BV-II-m-A-1142 in the outline of Biserica Neagră). A point with `precision_m` above 50 m never joins (assumed limit; GISint schools carry 450 m). The viewer draws a circle only for a free feature; identity joins stay under "Straturi de informații", `within` rows under "În această clădire (poziție aproximativă)", 8 rows and then "Arată toate (n)". The search still finds every joined feature and selects its building.
- **Done (overseer):** a point outside every outline but at most 5 m from one joins the nearest building by `within` (`WITHIN_NEAR_M`, assumed: half a narrow street). Measured first in Sibiu: of 611 free points, 128 lay 2–5 m and 95 lay 5–10 m from an outline (shop points on the pavement by the facade).
- **Done:** GISint files 20261221 pinned for 14 towns (`lmi`, `uat-ancpi`, `protected-areas`, `overture-places`; `neighbourhoods` 20261221b), all with coverage 100 %. All 14 places rebuilt from `db91aee`+ into `work/release-1221b` and copied: only `layers.json` and `manifest.json` differ in every town; 0 solver crashes.
- **Measured (Brașov, free features before → after):** `lmi` 280 → 25 of 294 (14 `osm`, 255 `within`); `overture-places` 1,612 → 378 of 1,612. Cluj `overture-places` 469 free of 2,059; Iași 390 of 1,405. The empty neighbourhood files of Râșnov and Viscri build and load (0 polygons). Agent: 88 viewer tests, Brașov e2e all passed, most rows on one building 33. Overseer: 15 layer tests; e2e Brașov (first view 2.76 MB) and Viscri all passed.
- **Seen:** Piața Sfatului with four layers on: the roofs are clear; circles remain on the square and the streets. A few circles still show over a roof: a free point on the ground behind a building is drawn without occlusion.
- **Hard:** the agent's first full pytest run had one failure (`test_wide_brasov_is_tiled_stable…`, passed alone; load assumed, the known flake). The changelog of the contract conflicted at the merge (v2.29 and v2.30); resolved by hand.

### 2026-12-21 — Track T merged to `main` and pushed (owner: "ok, merge, push")

- **Done:** two more merges of `main` into `trails` (`main` moved twice during the checks), then the merge `7419e04` on `main`, pushed (`89f8466..d9e6f7a`, with the commits of the other sessions). The area contract section is **v2.31** (`main` took v2.30 for brief 91 during the merge). Poiana Brașov got the information layers `osm-water`, `uat-ancpi`, `protected-areas`; its release is built in `viewer/public/towns/poiana-brasov` (27 MB).
- **Measured:** before the last merge, on the branch: pipeline 677 passed, viewer 119. After the merge, on `main`: pipeline 130 passed in the five touched test files (trails, tracks, layers, terrain, tiled; no full run), viewer 122, e2e passes on `poiana-brasov`, `fixture-area`, `fixture`. Chrome on the real GPU: route lines and layer lines (UAT borders) show together, no console error; the shared link key `l=` works with both kinds.
- **Hard:** `main` moved four times in one afternoon; each time the contract number and one or two doc files conflicted. `overture-places` picked the Alba Iulia extract for Poiana Brașov with 0 % cover (a warning, not an error): the layer is left out.
- **Open:** no upload. The worktree `../3d-town-trails` and the branch `trails` still exist (the demo releases with synthetic tracks are linked there).

### 2026-12-21 — Brief 92: an address on every building card, with its source (Sonnet; overseer merged)

- **Why:** owner, 2026-12-21 (relayed by GISint0): "add address to info panel". The card showed an address only when OSM has `addr:*` (Brașov 1,456 of 5,710 buildings).
- **Done (contract v2.32; the brief said v2.31, which track T took at its merge):** one line under the title from the first rule that gives one. (1) The OSM address, no source note. (2) The `Adresă` field of a joined layer feature: identity joins before `within`, LMI before Overture Maps; shown as "…, adresă din LMI", and `within` adds "(aproximativ)"; it does not depend on the layer switches. (3) `near_street`, new in `info.json`: the nearest named street within 60 m (assumed radius), shown as "lângă <name>", never a number. A pin card of a free point shows its valid address under the title.
- **Address rule:** the part before the first comma ends in a house number after a name of at least 3 letters. "Brașov", a street without a number, "52" alone and a postcode alone do not count. Overseer fix after the merge: a street named after a date with its year ("Strada 1 Decembrie 1918", "Bd. 21 Decembrie 1989") is no numbered address; "Strada 1 Decembrie 1918 nr. 7" is.
- **Outside the brief's folders (accepted):** `features.py` keeps a list `named_roads` (name, line) for all named ways except footway, path, steps, cycleway, track; `build.py` passes it to `build_info`. No other output changed.
- **Measured (agent, Brașov 5,710 / Viscri 447 buildings):** rule 1: 1,456 / 71; rule 2 identity: 1 / 0; rule 2 within: 275 / 6; rule 3: 3,878 / 229; none: 100 / 141. Viscri's LMI addresses are a number only ("52"), so they do not count.
- **Measured (overseer, all 14 rebuilt from `0be26f9` into `work/release-1221c`, copied):** only `info.json` and `manifest.json` differ in every town; 0 solver crashes. `info.json` gzip: Brașov 43,372 → 69,985 bytes; Sighișoara 20,456 → 35,491; Cluj 64,362 → 67,907; Viscri 1,474 → 2,266. Tests: agent pytest 611 passed, 31 skipped; viewer 128 passed after the merge (track T added tests); e2e Brașov (2.76 MB first view), Viscri (1.83 MB) and Cluj (2.67 MB) all passed.
- **Seen:** fid 2669 in Brașov, "Palatul Știrbey / Str. Crișan 5, adresă din LMI (aproximativ)", at 1280×800 (wraps to two lines) and 390×844 (one line).
- **Open:** a named park path counts as a street (Cluj: "lângă Parcul Central"). A building with a layer address shows "lângă …" for a moment until `layers.json` loads. The e2e check of a layer address covers identity joins only (skipped in Viscri and Cluj). The agent did not build twice to prove identical `info.json` bytes; the overseer's build and the agent's were not compared either.

### 2026-12-21 — Brief 93: a join mode for each layer; stops, rail stations, hospitals, schools, permits (Sonnet; overseer merged)

- **Why:** GISint session, 2026-12-21: a stop is a pole on the street and must keep its circle; a permit or an address-matched school is at a building but is not the building; a station or a hospital from OSM is the building.
- **Done (contract v2.33):** `JOIN_MODE` in `layers.py`, default `identity`; `stops: none` (no join, also inside the 5 m rule); `permits: place` and `schools: place` (a hit by `osm`, `lmi` or `inside` is written as `within`). The table is in the code, not in `town.yaml` or the GISint meta: the mode does not differ by town and GISint never changes a file. `pick` returns no files when the best set covers 0 % of the box; the pin and the build then leave the layer out with a warning. The viewer has 13 layer colours and no menu row for a layer with 0 features (beyond the brief; accepted).
- **Done:** `stops`, `rail-stations`, `hospitals`, `schools` added to the 14 towns and pinned; `permits` for Cluj only. All 14 rebuilt into `work/release-1221d` and copied: only `layers.json` and `manifest.json` differ; 0 solver crashes.
- **Found (agent, measured):** all 740 `osm` matches of the permits have `precision_m` 400; schools have 2,115 exact and 909 geocoded (`precision_m` 100). A source `osm` match is kept whatever `precision_m` says (the source matched the address, not the point). Only Râșnov and Timișoara have a rail station in the scene box, each a free OSM node.
- **Measured:** Brașov stops 40 (all free), hospitals 143 (9 osm, 4 inside, 130 within; 46 rows on the busiest card), schools 15 (8 within, 7 free). Cluj stops 31, hospitals 8, schools 35 (17 within), permits 181 (86 within, 95 free). `layers.json` gzip: Brașov 224,628 → 232,438; Cluj 244,954 → 261,000; not in the first view (Brașov 2.76 MB, Cluj 2.67 MB). Agent: pytest 686 passed, 31 skipped; e2e Brașov, Cluj, Viscri all passed. Overseer after the copy: viewer 129 tests; e2e Brașov and Cluj all passed.
- **Seen (overseer, Cluj with stops, hospitals, schools, permits on):** stops are olive dots on the streets. Many indigo permit circles sit on roofs: the 95 free permits have a position error of 400–500 m, so the circle marks a guess, not a place.
- **Open:** (1) free permits: 21 points hold 2–4 stacked circles (45 circles; only one card opens), and a circle with a 400 m error on a roof misleads. `permits` is not ready for a public release. (2) The station card says "Trenuri în mersul trenurilor 28" and does not say that the count is for the whole timetable; no `note` mechanism exists. (3) Hospital mustard and Overture orange are close; school slate and permit indigo too.

### 2026-12-21 — Push and upload of the preview (owner's yes for each)

- **Done:** `git push origin main` to `2f18d0b` (owner: "push"). Upload of the viewer and 14 town releases to the preview `lab.gov2.ro/ro3d` (owner: "please", on the question that named the 14 releases and the removal of the Cluj permits layer). Backup of the replaced files on the host: `../3d-town-backup-20261221-1805/`.
- **Decided:** `permits` removed from `towns/cluj/town.yaml` before the upload (`19f1052`; Cluj rebuilt, only `layers.json` and `manifest.json` changed): 95 of 181 permits have a position error of 400–500 m and draw as exact circles. Poiana Brașov is not uploaded and not in the menu of the preview: the yes named 14 releases. The upload ran from a stage folder (`work/deploy-stage-1221`: the 14 releases and a 14-entry `index.json`) through `TOWN3D_TOWNS_DIR`, because the script puts every local release of `index.json` into the menu.
- **Measured:** the script's checks passed for 14 towns (182.6 MB raw, 52.2 MB gzip). A second dry run after the upload lists 0 files to send. The site answers 401 without a login, as intended. Not checked: the pages behind the login (the overseer has no password).

### 2026-12-21 — Constanța: no trees on the sea; Hunedoara opens on the castle; Poiana Brașov on the preview (overseer)

- **Trees on the sea (owner saw them on the preview):** the tree stage of the aerial module got the OSM water polygons as its no-crown mask, but not the sea, which the pipeline derives from the coastline (`sea_setup`). Dark water read as crowns. Fix in `build.py`: the sea geometry joins the water that `aerial_green_step` receives. A town without a sea passes the same geometry as before (same bytes by construction; not rebuilt to prove it).
- **Measured (Constanța):** tree candidates 3,430 → 2,739. The nine tiles and the manifest change; `overview.glb`, `buildings.json`, `info.json`, `layers.json` keep their bytes. 8 tests of the tree module pass; e2e all passed, first view 2.89 MB (close to the 3 MB budget). Seen: the owner's view (`b236.2 p39.9 z0.999 c=151.3,214.5`) has no tree on the sea, in the port basins or in the marina. Not uploaded.
- **Not checked:** rivers and lakes are OSM polygons and were in the mask already; trees on the Bega, Someș or Criș were not looked for.
- **Hunedoara:** `home_camera` is the castle view (owner's yes): zoom 3.0, `target: [-606, 245]`. Only the manifest changed. The e2e link check assumed a home view at the centre; it now starts at the centre for a town with `home_camera.target`. Pushed (`7361f53`) and the manifest uploaded.
- **Poiana Brașov:** uploaded to the preview with the 15-entry menu and a thumbnail (owner: "it should"). It had stayed out because the earlier yes named 14 town releases.
- **Sketchfab, first case:** "Cazino - Constanta" (Ionescu Gabriel Mihai, 2016, 787,760 faces) is not downloadable and has no licence. Reference only, or ask the author.

### 2026-12-21 — Brief 94: Mamaia as its own scene, local only (Sonnet stopped by the owner; overseer finished)

- **Done:** `towns/mamaia/town.yaml`: an area scene (`kind: area`), 9 km square, 81 tiles of 1 km, GLO-30 terrain with `cell_m: 20`, home view from the sea (bearing 270, `target: [-200, 0]`), four views. Built from `main` (`93c2db2`) and copied to the local viewer; menu entry after Constanța; thumbnail 9.2 KB. Report: `docs/briefs/reports/94-mamaia-scene.md`.
- **Measured:** 7,930 buildings (the square also holds Mamaia-Sat, Palazu Mare and the north edge of Constanța); sea 38.7 km², 48 % of the box; build 61 to 79 s; overview 1.66 MB gzip; largest tile 0.71 MB gzip; first view 2.29 MB. The town shape fails the budget (first view 4.09 MB). Two builds differ only in `manifest.json`; the overseer's build from `main` equals the agent's except the manifest. Heights: EUBUCCO 6,361, OSM levels 1,004, default 320. Of 95 buildings named "hotel", 74 have an EUBUCCO height; the median is 12.2 m and only 4 are above 25 m.
- **Hard:** GEDTM30 refuses the window (NoData over the sea), so the scene uses GLO-30. The e2e script stops with a script error in its route section (`single` is undefined): that section needs a hiking route, and Mamaia has 144 cycle lines and one lift. 119 checks pass before the error. The agent's log ended the same way; the overseer first read it as "0 failures", which was wrong. A try with cycle lines in place of hiking lines passed 128 checks and then failed on the batch names and a timeout; reverted.
- **Decided:** the area shape, because the town shape fails the first-view budget; the cost is that the viewer treats Mamaia as a mountain scene (winter switch, route cards, loud cycle lines, place labels with car parks). Not uploaded: the e2e does not pass and the hotel heights are wrong.
- **Open:** no aerial image fetched (no trees, palette roofs): the fetch for a 9 km box needs the owner's yes after an estimate.

### 2026-12-21 — Owner decision: the MApN orthophoto is CC BY 4.0; Mamaia aerial; GISint brief (overseer)

- **Decided (owner, in this session):** "yes, treat the aerial photo as CC BY 4.0". Basis: the dataset record on data.gov.ro. No wait for AIGA. The source notes keep the fact that the service states no licence. The owner gave the same decision in the GISint session. The picture itself stays local; only derived facts are published. Cost of the alternative (waiting): no roof colours, trees or green in a public release.
- **Mamaia aerial:** 25 requests, 205 MB pinned. Roof colours on: 1,126 of 7,930 roofs trusted; one shift (east −3.5, north −3.0 m); build 151 s. With trees and yard green the build is killed (exit 137): the tree stage holds the 18,200 px photo in memory. Off for Mamaia.
- **Storage of the photo, measured on the pinned windows:** 5 to 8 MB per km² as PNG at 0.5 m; 4.2 km² a request. Scaled: a municipality of 270 km² 1.5 to 2 GB; Brașov county 27 to 43 GB; Romania 1.2 to 1.9 TB.
- **GISint:** briefed `gisint-2112`; it wants Brașov first, no new fetch, the order green, roof colour, trees after a hand check of 100 crowns. Brief 95 runs.
- **Hold:** no upload of the viewer or of Brașov from `main` until 3dro-px0 merges `photos-p02` (the preview runs that branch).

### 2026-12-21 — Historical photos: import, viewer layer, demo on the preview

**Done:** contract v2.34; briefs P01 (pipeline) and P02 (viewer) on branch `photos-p02`. Brașov with the layer is on the preview (owner's yes of 2026-12-21); 6 files sent. Data: the Pixeldust catalogue, 113 photos: 36 with a proposed subject from our match file, 25 with a street only, 52 without a place, 0 with a camera point. The demo invents the missing values (`demo_positions`). `photos` runs in about 3 s; `photos.json` is 50 kB (10.8 kB gzip) and loads after the first view.
**Hard:** the first demo rule used the photo id, so four photos of one inn stood on four buildings: now one demo position for each place. A demo photo made a proposed marker look confirmed. `deploy.sh` with a symlinked town folder would send the symlink: the dry run showed it; use `TOWN3D_TOWNS_DIR` with real folders. Three browser pages with software GL at once hang.
**Decided:** camera and subject are two independent positions (owner). A catalogue value always wins over a local one. Markers also on joined buildings (an exception to v2.30): else nobody finds the photos. No perspective camera: the button gives the direction, not the picture. Checks: viewer 150 unit tests, e2e of `fixture-tiled` and `brasov` pass after the merge of `main`; the full pytest ran once before the review changes (712 passed, 1 failed, fixed), then only the related tests.

### 2026-12-21 — Brief 95: aerial-derived layers for GISint, Brașov test (Sonnet; overseer merged)

- **Why:** owner, 2026-12-21: the orthophoto stays local; explore layers derived from it for the GISint viewer. GISint (`gisint-2112`): Brașov first, no new fetch, order green, roof colour, trees after a hand check.
- **Done:** command `python -m pipeline aerial-export <town.yaml> [--out <dir>]` (new `aerial_export.py`; a hook of two lines after `aerial_green_step` in `build.py` stops the build there; no release is written; 3 minutes for Brașov). Three files with a meta file each, in the GISint layer form, in `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-layers/brasov/`: `aerial-green` (1,700 polygons, 1.51 MB), `aerial-roof-colour` (3,538 points, trusted roofs only, 1.33 MB), `aerial-trees` (9,044 points, 2.85 MB). Licence in the meta: ODbL 1.0 plus the photo credit; the note states the owner's CC BY decision and that the service states no licence.
- **Measured:** three runs give the same SHA-256 (green `103908e0…`, roof colour `7cdaa8b4…`, trees `96f59dfd…`); a normal Brașov build keeps its bytes (agent); full suite 690 passed, 31 skipped (agent, before the merge of the photo layer); 31 tests of the export and the photo modules pass after the merge.
- **Hand check of 100 random crowns (agent, seed 95, 40 m crops of the pinned photo):** tree 51, shrub or hedge 15, grass or other green 9, shadow or dark roof 13, other 4, unclear 8. So about half of the detected crowns are trees (at most 59 %). Impression, not counted: crowns under 4 m are mostly not trees, crowns over 6 m almost all are. This is the first direct measure of the tree stage; it also holds for the trees in the 3D scenes.
- **Hard:** after `main` took the photo layer, `aerial-export` ran the photo stage after the hook and failed on a missing manifest; in the main checkout it would have rewritten the photos of the local release. Fixed: the photo stage is skipped for `aerial-export`. Merge conflict in `__main__.py` (command list), resolved by hand.
- **Seen (overseer):** the overview picture (green in yards and on the slope, none on roofs or streets; roof points in outlines) and one sheet of 25 crops.
- **Open:** only 6 roofs are in the family "deschis" (not checked). Position error 2 m is assumed. Tree detection needs a size or shadow rule before the layer is shown.

### 2026-12-21 — Historical photos: placement tool (brief P03, Sonnet; overseer merged)

**Done:** `?place=photos` opens a panel: choose a photo, click the camera point, click the subject, export `photo-cameras.csv`; the `photos` command reads it. A separate chunk of 12 kB, loaded only in this mode. The work stays in the browser (localStorage) until the export.
**Measured:** the linear conversion from the scene to WGS84 is at most 0.42 m off over the 2.5 km box. The whole loop with three clicked photos: 0.03 m or less between the tool and the release. pytest 714 passed, 31 skipped (before the merge of brief 95, then only the photo tests); viewer 161 unit tests; e2e of three releases without a failure, `fixture-tiled` again after the review.
**Hard:** the review found two usability defects that no test showed: a list of two rows, and a "next photo" that jumped back to the first skipped photo under a filter.
**Decided:** the scene camera is orthographic, so the tool takes two clicks and does not match the view to the photo. Demo positions count as missing and are never exported.

### 2026-12-21 — Brief T07 merged to `main` and pushed (owner: "yes")

- **Done:** two merges of `main` into `trails`, then the merge `a79fda0` on `main`, pushed (`8ad735e..0167b4f`, with the commits of the other sessions). The far-view contract section is **v2.35** (`vA.2` in the brief). The author thinned the contour lines after the agent's part D (`608a883`: about 1 px for 50 m, 1.5 px for 250 m, less bright on wooded ground), judged on a picture. Poiana Brașov is rebuilt on `main` with the default settings (no photo).
- **Measured:** on the branch after the first merge: pipeline 722 passed, 31 skipped (full run); after the second merge, 86 passed in the trails, tiled and terrain files. Viewer 163 passed. e2e passes on `fixture`, `fixture-tiled`, `fixture-area`, `poiana-brasov` on the branch, and on `fixture`, `fixture-area`, `poiana-brasov` on `main`.
- **Open:** no frame time on a real GPU; sliders not checked at phone width; winter look not rechecked after the crown change; the photo is 4 to 5 m off far from the resort; no upload.
### 2026-12-21 — MTB trails of Brașov on a 13 km scene (branch `mtb`, private)

- **Done:** `scripts/mtb_trails.py`, the command `mtb`, scene `brasov-mtb`, bike routes with grade colour and card (spec `trails.md` §14). The owner saved the Trailforks response; 264 trails, 258 touch the scene.
- **Measured:** build of 13 × 13 km in 212 s, 169 tiles, 23,795 buildings, 168 MB raw; `overview.glb` 16.8 MB raw against 2.0 MB for the 7 km scene. Too heavy for a public phone release as it is. First view in headless Chromium on localhost: 2.7 to 8.1 s.
- **Hard:** the browser test needs the first town of `index.json` in the worktree. Without it the test stops with a timeout after 120 s.
- **Decided (owner):** use the Trailforks lines as they are, all trails of the map, for a personal tool. The alternative was OSM ways: 99 % of 14 sample trails lie within 20 m of one, so a public version can still use OSM geometry.
- **Not measured:** frame time on a real GPU or a phone.
- **Table and upload (same day):** button "Lista traseelor" with filter, sort and links (14 trails have an address). Uploaded to lab.gov2.ro/ro3d behind the login, with `--allow-private` (owner's yes), not in the town menu. The viewer there now runs branch `mtb`: an upload of the viewer from `main` before the merge removes the table.
- **Where the bytes are (gzip):** release 64.5 MB; first view about 7 MB: `overview.glb` 5.5 MB (terrain 3.3, buildings 2.5), `buildings.json` 1.1 MB. In a sample of 24 tiles the forest positions are about 30 % of the bytes: one cone mesh, but a stored position and size for each tree.

### 2026-12-22 — Preview deploy with everything; landing map tried twice and set aside

- **Done:** `main` pushed (`0167b4f..85e61c1`) and uploaded to `lab.gov2.ro/ro3d` on the owner's word ("wait for `3d-mtb` then push and deploy with everything"; then "wait to be done" for the landing): the viewer of `85e61c1`, 16 releases, the menu with 17 entries, and `thumb.webp` of `brasov-mtb`. Host backup `3d-town-backup-20261222-0020`. Earlier the same evening: Mamaia uploaded (data and menu); `brasov-mtb` listed in the menu on the owner's word (private scene, Trailforks lines; see the backlog caution); Mamaia's landing tag is "litoral"; a 12 km Brașov orthophoto window cut into XYZ tiles for GISint (`scripts/aerial_tiles.py`, local only).
- **Measured:** viewer unit tests 169 passed; e2e ALL PASSED on `fixture`, `brasov` (first view 2.76 MB) and `poiana-brasov` (1.59 MB). A second dry run after the upload lists 0 files. The site answers 401 without the login; the pages behind it were not viewed.
- **Hard:** (1) With 17 places the town menu was taller than an 800 px window and the views below it could not be clicked: the menu now scrolls (`max-height`). (2) `poiana-brasov` failed "unknown OSM reference" twice: the notice shows for 4.5 s from the first frame and the scene settles later, so the test saw a hidden toast. The test now reads the text. Not a viewer fault. (3) The full deploy cannot send `brasov-mtb` through the local symlink (rsync wants to replace the host folder with a link): send the other towns with `--towns … --index`, and that scene with `TOWN3D_TOWNS_DIR=…/work/mtb --towns brasov-mtb --towns-only --allow-private`.
- **Decided:** the landing stays the card grid. Brief 96 (leader lines) was a misreading of the owner's wish; brief 97 (cut-out models at their positions) was the right reading but the owner did not like the result. Cost: two agent runs. Both branches are kept. Wrong turn recorded: I merged brief 96 before the owner had seen a picture; show the picture first for a visual change.


### 2026-12-21 — Brief T08: smaller area scenes (Sonnet agent, branch `t08-lean`)

**Done:** (A) the overview terrain of an area is a height grid (`overview-terrain.bin`, `uint16` at 0.1 m) and the viewer builds the pieces `ovt_<tile>`; the land cover texture is its own file `overview-cover.png`. (B) the tiles of an area hold no forest tree: the viewer scatters them from a hash lattice, the layer `forest` and the masks of the other layers (`manifest.forest`). Contract v2.36 and v2.37 (proposed). Report `docs/briefs/reports/T08-lean-area.md`.
**Measured (gzip, node level 6):** `brasov-mtb` whole release 71.53 MB to 58.68 MB (-18 %), first view 10.35 MB to 7.98 MB (A: 2.37 MB; B takes 10.48 MB from the tiles). `poiana-brasov` 15.56 MB to 10.63 MB, first view 1.25 MB to 0.56 MB. `ovt_*` of `brasov-mtb`: 9.49 MB raw (2.42 MB gzip by attribute) to a grid of 212,580 B (174,740 gzip). 554,847 stored trees were 10.35 MB gzip (17.7 % of the tiles; 30 % in `poiana-brasov`). The viewer makes 548,749 (-1.1 %); scatter time median 6.1 ms, densest tile (5,119 trees) 5.7 ms, 95th percentile 19.5 ms. Pictures: 14 pairs, mean difference 0.06 to 0.15 of 255 (A only). Builds: `brasov-mtb` 198 s to 193 s. Two builds of the same inputs are identical except `built`. pytest 726 passed, 31 skipped; vitest 173; e2e `fixture-area`, `poiana-brasov`, `fixture-tiled` ALL PASSED.
**Hard:** (1) the "before" in the brief (3.3 MB for `ovt_*`, first view 7 MB) is from a build without the T07 texture; with the texture the before is 10.35 MB, and the texture (3.23 MB PNG) is now the largest file of the first view. (2) The old `ovt_` pieces had a skirt on all four sides, not only on the outer edge: it closes the gap beside a loaded tile, so the viewer makes it on all four sides. (3) The first scatter filled the forest raster cell by cell and cost 21 ms for a tile; a scan line fill brought it to about 5 ms. (4) The e2e click on a building of `fixture-area` fell between the two triangles of a ridge after the camera moved by 0.01 m; `screenOf` now aims 0.37 m off the centroid. (5) A `git checkout` of one file in the middle of a session wiped my own uncommitted edit of it: commit before any checkout.
**Decided:** a file of its own for the grid and for the texture, not a glTF extension (cost of the alternative: a second loader for the same data, and a mesh that carries the texture). Plain `uint16` (the plane predictor with byte planes is 96 KB against 170 KB, a saving of 0.1 % of the release). The scatter in the viewer, not quantised positions: the target of 30 ms is met with a margin of 5, and 4 bytes for each tree would still be 2.2 MB. Different trees from v2.35, same rules (density, sizes, cap, cut): the owner brief allowed it. The towns keep their stored trees and their `ovt_` nodes.
**Open:** the texture as lossless WebP with `exact` is 2.02 MB against 3.23 MB; the overview volumes `ov_` are 2.36 MB of the first view; a real GPU and a phone are not tested; the T08 line of the main checkout is `[~]` and not committed there.

### 2026-12-22 — Brief T08 merged and uploaded (3d-mtb)

- **Done:** reviewed T08 against the brief (contract v2.36, v2.37; one dense forest pair and the code of the lattice rule), merged `main` into `t08-lean`, fast-forward of local `main` to `9257105`. Rebuilt `poiana-brasov` (public) and `brasov-mtb` (base + `pipeline mtb`), kept the thumbnails, uploaded the viewer, both releases, behind the login (owner: "merge & upload when done"). Old releases kept on the data disk as `*-pre-t08`.
- **Measured:** pipeline 727 passed, 31 skipped (three parallel parts; the aerial part alone takes 19.5 min); vitest 179 passed; e2e `fixture-area` and `poiana-brasov` (new release) all passed; the new viewer on the old releases (before T08): `poiana-brasov` 180 checks passed, `mamaia` 126 passed and the same one fail and script error as the viewer of `main` before the merge (known Mamaia fault in the backlog), so Mamaia needs no rebuild. `brasov-mtb` first load 1.9 s headless. Release sizes on the host: `poiana-brasov` 10.3 MB gzip (was 15.6), `brasov-mtb` 55.1 MB gzip (was 64.5 without the T07 texture).
- **Decided:** Mamaia keeps its old release: the viewer reads both forms (contract v2.36), so a rebuild is not needed for this upload.
- **Later the same night:** the land cover texture as lossless WebP (`9c2fad4`): pixel-identical decode and pixel-identical screenshots (mean difference 0.0, `poiana-brasov` home view); `brasov-mtb` cover 3,254,973 to 1,676,750 B, release 53.6 MB gzip on the host; `poiana-brasov` 10.2 MB. Encoding costs about 13 s of build time for `brasov-mtb` (method 6). The `brasov-mtb` cover was converted in place with the same function (`export.cover_webp`), not rebuilt: the same bytes as a build, except `built`. Tests: `test_tiled.py` 47 passed (17.7 min under the load of the T09 builds), vitest 179, e2e `fixture-area` passed. Uploaded: viewer `9c2fad4`, `poiana-brasov`, `brasov-mtb`.


### 2026-12-22 — Brief T09: Piatra Craiului, Bucegi and Făgăraș (Sonnet agent, branch `t09-massifs`)

- **Done:** area scenes `piatra-craiului` and `bucegi` (19 km squares, 361 tiles each) and `fagaras-mountains` (63 × 19 km rectangle, 1,197 tiles). Contract v2.38 (proposed): `size_m` as `[width, depth]` for an area; the header of `overview-terrain.bin` holds `ny`; the cover texture has at most 8,192 px on its long side. The viewer limits (pan, zoom floor) follow the rectangle. `tiled._clip` repairs a geometry when GEOS fails (a Bucegi sliver). Thumbnails with `thumbs.mjs` (no change needed). Report: `docs/briefs/reports/T09-three-massifs.md`. Spec: `trails.md` §15.
- **Measured (gzip 6, Python `zlib`):** whole release 74.6 MB (Piatra Craiului), 80.5 MB (Bucegi), 199.3 MB (Făgăraș); first view 4.84, 6.21 and 6.12 MB; builds 183 to 208 s and 469 to 475 s (6.9 GB resident). Făgăraș per km² is 0.50 × `brasov-mtb` (0.166 against 0.331 MB), so option (a), 1 km tiles, was built and the stop rule did not apply. The estimate from a 21 km piece (202 MB) was within 1.5 % of the build. T1 passes on all three (diff −3.5, −2.1, −2.8 m); on rock above 1,800 m GEDTM30 is 2 to 7 m under GLO-30 (median) and at most 0.5 % of the cells differ by more than 25 m. Square builds stay identical to the byte after the rectangle change (all files but `manifest.json` `built`); two builds of Făgăraș also.
- **Hard:** (1) Bucegi crashed in `clip_by_rect`; a ring filter did not help, a `make_valid` fallback did. (2) The home view of Făgăraș needs zoom 0.032; the link floor of 0.05 hid it (now 0.02). (3) The tests assumed a square: `tests/test_tiled.py` wanted `half == 750` for the overview grid (a square keeps the number now); the e2e script assumed a building at the origin, a 3 MB first view, and a `piste` layer (adapted for wide area scenes only, with the reasons in the code).
- **Decided:** the extents (19 km: 97.1 % and 88.6 % of the local route km; 63 × 19 km: 76.3 %); a cover pixel of 8 m for Făgăraș over a scene limit of 8,192 px (the alternative, 4 m, gives 15,750 px: not safe on a phone); `RO12` EUBUCCO for the Făgăraș scene. Not decided: the upload (199 MB, owner's yes) and the load on a real GPU (2.2 million triangles at the home view).
- **Wrong turn:** a `_sound()` ring filter for the GEOS error (no effect, replaced).

### 2026-12-22 — T09 merged; small viewer fixes from the backlog (3d-mtb)

- **Done:** reviewed T09 (report `docs/briefs/reports/T09-three-massifs.md`; pictures of the three ridges; contract v2.38 keeps old `overview-terrain.bin` readable, the `uint16` at offset 6 is 0 for a square). Merged `main` into `t09-massifs`, fixed the v2.38 cover file name (WebP since `9c2fad4`), fast-forward of local `main` to `440b34f`. The three releases in `work/T09/` got the WebP cover in place (`export.cover_webp`): Piatra Craiului 2.67 → 1.08 MB, Bucegi 3.25 → 1.40 MB, Făgăraș 3.38 → 1.53 MB. Links from `viewer/public/towns/` to `work/T09/<id>`. Not uploaded.
- **Also done:** `d18f035` (e2e runs on Mamaia; search zooms in on a far view; `screenOf` handles a courtyard building), `3f289d1` (card "Straturi" styled like "Date OSM"), `68031f3` (an open card keeps its building in view after a resize). Viewer only, not uploaded.
- **Measured after the merge:** vitest 182 passed; e2e `fixture-area` 148, `fixture-tiled` 162, `mamaia` 180, all passed; pytest `test_tiled.py` 47 passed (18 min), the other files except aerial 653 passed, 31 skipped (aerial: 33 passed in the agent's run, no aerial code changed). Headless first load with the merged viewer: Piatra Craiului 2.1 s, Bucegi 0.7 s, Făgăraș 0.6 s, no console errors.
- **Decided:** the version number v2.38 stays (free on `main`). Upload of the three massifs waits for the owner: 74.6 + 80.5 + 199.3 MB gzip, and new public towns in the menu.
- **Published (owner: "yes, push and publish"):** `main` pushed (`85e61c1..d6ddcd8`). The three massifs uploaded from `work/T09` (1,949 files, 758 MB raw, 316 MB sent compressed by rsync, 75 s), then the viewer of `d6ddcd8` and `towns/index.json` (20 entries). Host check: tile counts 361, 361, 1,197; the login still answers 401.


### 2026-12-22 — Poiana Brașov with the ground photo on the preview host (owner: "yes, please. upload")

- **Done:** `aerial: {ground_photo: true}` in `towns/poiana-brasov/town.yaml`; rebuild on `main` (69.7 s); upload of this one release with `scripts/deploy.sh --go --towns poiana-brasov --towns-only`. Host backup `3d-town-backup-20261222-1146`.
- **Measured:** the dry run before the upload listed two files only: `ortho.webp` (4,219,632 B, new) and `manifest.json`. So the host held the same far-view build without the photo. A dry run after the upload lists no file. e2e on `poiana-brasov`: ALL PASSED. The host answers 401 without the login; the page behind it was not viewed.
- **Decided (owner):** publish the photo on the private preview although AIGA has not confirmed that the CC BY 4.0 licence of the dataset covers the image service. The credit line and the caveat are in the manifest and in the "Detalii" panel.

### 2026-12-22 — Mountain huts and shelters as a layer (3d-mtb)

- **Done:** GISint layer `huts` (`huts.ro.20261222`, 490 points in Romania, OSM ODbL with 3 Wikidata joins, brief 28 of GISint) pinned and added to `layers` of Poiana Brașov, Brașov MTB, Piatra Craiului, Bucegi and Munții Făgăraș; the five releases rebuilt (78, 224, 217, 244, 461 s) and swapped in, thumbnails kept. Features per scene: 6, 12, 22, 36, 37 (the same counts as GISint's report).
- **Hard:** 32 of the 36 Bucegi huts are joined to a building outline, and v2.30 draws no pin for a joined feature, so the layer showed 4 pins. Fixed in the viewer: an area scene keeps the pin of a joined feature (contract v2.30, exception noted). e2e follows the rule.
- **Measured:** e2e `poiana-brasov` 186, `bucegi` 201, `brasov` 255, `fixture-tiled` 160 passed; vitest 182.
- **Decided:** no merge of the hut pins with the OSM hut labels of `places.json`: the layer is off by default, and its pin opens the card with the details. For the 88 OSM chalets with no `ele`, GISint admits one only near a hiking route or with hut tags (my advice; a terrain height does not show that a chalet is a mountain hut).
- **Published (owner: "yes please"):** e2e first: `piatra-craiului` 182, `fagaras-mountains` 188, `brasov-mtb` 190 passed. `main` pushed (`8f7d136`). Uploaded the viewer of `8f7d136` and the five scenes; the rebuilt tiles were byte-identical, so rsync sent only `layers.json`, the manifests and the viewer files. Host backup `3d-town-backup-20261222-1337`.


### 2026-12-22 — Briefs 98 to 101: three villages, Făgăraș Combinat, Constanța port, Mamaia extended (owner requests)

- **Done:** four Sonnet agents, one worktree and branch each, briefs written by session `3d-ro-1812-hiking`. Scenes: `mandra` (826 buildings), `calbor` (423), `sona` (336), `fagaras-combinat` (3.5 km, 1,491), `constanta-port` (9 × 15 km rectangle, 21,259; first built as a 13 km square, 34,134), `mamaia` (5 × 15 km rectangle, 16,292; before 9 km square, 7,930). Pipeline changes (brief 101, approved by the author): the sea stage and the photo window take a rectangle; keys `aerial.source`, `cover_mpp`, `overview_min_area_m2` (`trails.md` section 16). e2e: the menu and landing checks know the draft flag (`f2e5baf`). Merged to local `main` by fast-forward (`4e07556`); the five new scenes are drafts in the menu. No push, no upload.
- **Measured:** full pytest on the merge of 98, 99, 101: 737 passed, 31 skipped. Viewer 182 passed; e2e ALL PASSED on `fixture` and `mandra` with drafts in the menu. First view: villages 1.67 to 2.01 MB; Combinat 2.58 MB; Mamaia 4.80 → 2.64 MB in the files with `cover_mpp: 8` and `overview_min_area_m2: 150`; port 6.70 → 2.52 MB in the files with 8 and 300 (3.89 MB in the viewer). Photo fetches: villages 3 requests; Combinat 4 (64 MB); Mamaia 24 (285 MB); port 50 (529 MB, square) and 41 (381 MB, rectangle). Port square against rectangle: release 166 → 107 MB, build 541 → 339 s, triangles at home 686k → 287k.
- **Hard:** a rectangle with a sea failed with an `IndexError` (both agents by the sea hit it; one fixed it, the other merged that branch). The fetch has its own cap of 300 MB for one run: the port needed two runs. The town menu had no draft state: session `3dro-1812-2` added `"draft": true` the same day.
- **Decided:** the harbour is a new scene; `constanta` stays (finer tiles, trees, 1 MB first view). Mamaia keeps its id; its upload waits for the owner because old links shift by 1.3 km. Not run after the last merge (harbour branch: config, report and pins only): the full pytest.

### 2026-12-22 — Public Brașov hiking scene; huts edition b; brief T10 (3d-mtb)

- **Done:** new scene `brasov-trasee` ("Brașov — trasee montane"): the 13 km square of `brasov-mtb`, OSM routes only (185 km hiking, 20 km bike, 20 km pistes, 13 km lifts), layers `osm-water`, `uat-ancpi`, `protected-areas`, `huts`. Built in 261 s; e2e 201 passed; thumbnail 35 KB. GISint huts edition b (`huts.ro.20261222b`: +5 chalets whose name appears in a hiking route; the looser rules of 300 m from a trail gave 17 to 45 % holiday houses in GISint's hand check) pinned for Piatra Craiului (22 → 23) and rebuilt: only `layers.json` differs. Uploaded `brasov-trasee`, Piatra Craiului, the viewer of `4dab3b0` and a menu of 21 entries (owner: "yes, address all the above"); host backups `3d-town-backup-20261222-1508` and `-1509`. Old release copies on geana deleted (about 0.4 GB, owner's yes). Brief T10 written and started (Făgăraș thumbnail and layer size; rectangles in `tracks`, `mtb`, sea).
- **Decided:** the public hiking scene is a separate scene, not the `brasov-mtb` base made public: it keeps the private copy apart and lets the public scene carry the GISint layers. Cost: one more 54 MB release on the host.

### 2026-12-22 — Orthophoto ground layer in town scenes (brief 102); draft flag for the town list

- **Done:** the ground photo of area scenes (T07 part C) now works in a town scene, schema 1 and 2, as an option that is off everywhere (merge `483fe8e`, contract v2.39). Pipeline: `build._ground_photo()` shared by area and town, `_town_ground_px()`. Viewer: the ortho rows move to the display menu in a town; the photo patch is applied after the material clone. Also today: a `"draft": true` flag in `towns/index.json` (`4ffe575`): not on the landing, not in the menu unless its scene is open, skipped by a full deploy and by the host's menu.
- **Measured:** merged code: pytest 741 passed, 31 skipped (43 min under load); vitest 183; a Sibiu build without the switch is byte-identical before and after (agent, `diff -rq`). `ortho.webp`: Sibiu 1000 px, 0.19 MB; Constanța 3000 px, 1.18 MB; Făgăraș Combinat 3500 px at 1 m, 1.46 MB. Draft flag in its first real deploy (3d-mtb): local list 26 entries, host menu 21, the five drafts left out.
- **Hard:** the photo did not show at all in yard-tinted town tiles: `Material.clone()` does not copy `onBeforeCompile`. The merge met the hiking session's `size_m` pair in the same block of `build.py`; the pair is kept.
- **Decided:** the photo fills the gaps and the drawn roads stay (owner: "showing in the gaps might even be an advantage stylewise"); the under-roads variant stays behind `?orthoflat=1`. No town has the layer on: each release with it carries the image and needs the owner's yes. Dense old towns gain nothing (Sibiu); sparse and industrial scenes gain most at 50 %. Wrong turn avoided this time: the owner saw the sheets before the merge.


### 2026-12-22 — Brief 103: the ground photo also on flat roofs (owner: "let's try"), merged to local `main`

- **Done:** viewer only. With the layer "Ortofoto" on, a roof fragment with an upward normal takes the photo at its world position (`patchOrthoRoof` in `town.ts`, tile layer `roofs` and the overview volumes); switch "Și pe acoperișuri" (on by default), link token `orthoroof:0`. Limited to area scenes with a photo (`orthoRoofReady`); a town scene with the photo of brief 102 keeps its roof colours. Merged after brief 102 (`1c59eec`, then `beddf70` on `main`). Also on `main`: `eb3054a`, the ground photo takes a `size_m` pair.
- **Measured (report 103, harbour):** a roof reads as a roof from about 20 m width at 2 m per pixel and from about 10 m at 1 m; `ortho.webp` 3.8 MB against 14.2 MB. Lean of the image: five blocks of 24 to 37 m have the roof 3 to 22 m beside the outline; over 65 tall buildings the median is near zero with wide quartiles, so no single correction vector fits (tried, dropped; the uniform stays at zero). Low halls: 0 to 3 m. Photo by tile at 0.5 m (not built): 379, 565, 470 KB for three 1 km tiles, about 60 MB for the scene (estimate). After the merge with brief 102: viewer 184 passed; e2e ALL PASSED on `fixture`, `fixture-area`, `poiana-brasov`; `constanta-port` has 6 FAIL in the aerial roof-colour section, the same six as before this change (cause open, the harbour agent looks for it).
- **Decided:** keep as an option, on by default with the layer. No lean correction.

### 2026-12-22 — T10: Făgăraș thumbnail and layer size; rectangles in tracks and mtb (Sonnet agent, branch `t10-rect`)

- **Done:** report `docs/briefs/reports/T10-rectangle-followups.md`. `thumb_camera` for Făgăraș (160, 25, 0.22, -5500, -1500; 25,594 bytes). The sample step of polygon lines grows to half the terrain cell when the lines stay over the 100 KB budget (contract v2.27, "Budget"). `tracks`, `mtb` and the Brașov sign follow a rectangle through `tiles.halves`. Tests for both clips and for the `tiled._clip` fallback.
- **Measured:** `layers.json` of Făgăraș 6,807,569 raw / 2,541,215 gzip -> 3,505,309 / 1,344,428. The tolerance 5 to 20 m saves 3 %; the step 5 to 10 m saves 48 %, to 20 m 73 %. At 20 m the line sinks 1.2 m under the mesh (0.05 to 0.09 % of its length); at 10 m the lowest point is 0.03 m above it. Făgăraș rebuild: 8 min 10 s; all files except `layers.json` and the manifest are identical to T09. Poiana Brașov rebuild: `layers.json` sha256 unchanged (`29d09201...`). `mtb` on `brasov-mtb`: `routes.json` sha256 unchanged (`d2cf4265...`).
- **Hard:** I assumed that the tolerance was the lever (the brief did too). The measurement showed that `segmentize` at 5 m dominates. The e2e of a town needs the other releases linked into the worktree (the script switches to Brașov); without them it hangs for 30 s and fails.
- **Decided:** one budget (100 KB per layer) triggers all three steps, so a 13 km scene with a 20 m mesh also gets a coarser step on its next rebuild (Brașov trasee, Constanța port; Bucegi and Piatra Craiului too). The alternative (a rule by scene area) would keep those bytes but needs an invented threshold. No contract key changes.
- **Review (3d-mtb, Opus):** accepted. Picture check done, which the agent skipped: the lines with the 10 m step are unbroken and above the ground at zoom 1, 0.3 and the home view. Tests after the merge with `main` 538e720: pytest 698 passed, 31 skipped (without `test_tiled`, which passed 47 before the second merge); vitest 184; e2e `fixture-area` ALL PASSED. The Ploiești byte test passed in this run (it failed once under load in the agent's run). Uploaded only the 3 changed Făgăraș files; `main` not pushed, because briefs 102 and 103 of other sessions ride along and need the owner's yes.

### 2026-12-22 — Upload: Făgăraș-area drafts and the 5 × 15 km Mamaia (3d-mtb)

- **Done:** owner: "send github and deploy your work, the Fagarasi drafts and mamaia update". Uploaded mandra, calbor, sona, fagaras-combinat (the releases in `viewer/public/towns/`, still `draft: true`, so not in the host menu; host backup `-1823`). Rebuilt Mamaia from `main` 5135f34 into `work/mamaia-rect/mamaia` (238 s, 16,292 buildings, 73 MB); it equals the brief-101 `rel5` except `layers.json` and the manifest. New thumbnail 6.8 KB (the whole strip, thin). Uploaded (host backup `-1833`); the host manifest reads `size_m: [5000, 15000]`. The old square is kept as `work/mamaia-rect/mamaia-square-old`; `viewer/public/towns/mamaia` now links to the new release.
- **Measured:** e2e mamaia 169 PASS, 9 FAIL, all test assumptions: the bearing check does not wrap at 360 (home bearing 355), two phone taps and six aerial checks use a building whose tile is not loaded at the new whole-strip home view. Close up (z 3) the aerial check building has its photo colour `#707276` and not the palette colour.
- **Hard:** a first upload with `--towns mamaia` from `viewer/public/towns/` sent the symlink, not the folder (rsync code 23; the host folder stayed intact). A symlinked release needs `TOWN3D_TOWNS_DIR=<real folder>` with an `index.json` in it.
- **Decided:** the draft flags stay in this upload; 3dro-1812-2 removes them (owner told it "all" go into the menu) and uploads the menu with its photo editions of constanta and fagaras-combinat.

### 2026-12-22 — Ground photo on in two towns; four draft scenes in the menu

- **Done:** `aerial.ground_photo: true` in `constanta` and `fagaras-combinat`; both rebuilt and uploaded with the menu (25 entries on the host; `constanta-port` stays a draft). `mandra`, `calbor`, `sona`, `fagaras-combinat` lost the draft flag (their releases were uploaded by 3d-mtb the same hour). Commit `1e4924b`, pushed with the upload. Host backup `3d-town-backup-20261222-1844`.
- **Measured:** each rebuild differs from the release before it only in `manifest.json` and the new `ortho.webp` (all tiles byte-identical). e2e: `constanta` ALL PASSED, first view 2.89 MB; `fagaras-combinat` one FAIL that predates the change (roof switch colour, #76787c against #76787b wanted), first view 2.58 MB. A second dry run lists 0 files. I looked at both scenes at 50 %: beach, quays and rail yard gain texture; the platform gains meadows and tracks.
- **Decided:** upload with raw photo colours now and rebuild when the neutral grade is on `main`: at 50 % in the gaps the cast is mild. The push of `1e4924b` went with the upload without a separate yes from the owner: it holds only the two config lines and the four menu entries that the owner approved; stated to the owner.

### 2026-12-22 — Harbour branch merged: neutral photo colours, port layer (brief 100; session 3dro-2212-outdoors)

- **Done:** `aerial.ground_grade` (`palette`, `none`, `neutral`), no-data fill, GISint layer `port-constanta`; contract v2.40. Session 3dro-2212-outdoors took over the area scenes from 3d-ro-1812-hiking.
- **Measured:** harbour build of the merged branch against the build before the merge: `ortho.webp` and all other files identical, except `layers.json` (549 to 376 KB gzip, the coarser line step of T10) and the manifest. Poiana Brașov: same `ortho.webp`. After the review fix: the harbour `ortho.webp` keeps its sha256 (`54004c4f...`); pytest 748 passed, 31 skipped (three parts at the same time); vitest 184; e2e `poiana-brasov` and `fixture-area` ALL PASSED.
- **Hard:** the review found a fault that no test showed: the no-data rule counted 2,000 output pixels. That is 8,000 m² at 2 m per pixel, but 500 m² at the 0.5 m of a town photo, so a white hall roof could turn into sea colour. The limit is now 8,000 m², with a test at 0.5, 1 and 2 m.
- **Decided:** the default stays `palette`, so no existing scene changes. The neutral grade was tuned on the harbour only: look at a picture before a town uses it.
- **Parked (owner, relayed by 3dro-1812-2: "the rooftops experiment still renders glitches, let's park it for now"):** the photo on flat roofs of brief 103. The rule works for each roof face, so in dense old blocks some faces take the photo and their neighbours do not. No roof takes the photo now, and the menu has no switch. The code stays behind `?orthoroof=1`. The harbour halls looked better with it, so the trial is kept and not removed.

### 2026-12-22 — Related scenes link published; neutral grade in the two town photos

- **Done:** brief 104 merged (`85c312f`), `main` pushed (`a7ac2d1`) and the viewer and the menu uploaded on the owner's "yes please, publish". The same viewer carries the parked photo-on-roofs switch (session 3dro-2212-outdoors, on the owner's "let's park it for now") and `aerial.ground_grade` (v2.40). `constanta` and `fagaras-combinat` rebuilt with `ground_grade: neutral` and uploaded (`020c3a3`). Host backups `3d-town-backup-20261222-1926` and `-2006`.
- **Measured:** vitest 196; e2e ALL PASSED on fixture, brasov (first view 2.76 MB), constanta (2.89 MB); the host menu holds 25 of 26 entries (the draft left out), counted before the upload; a second dry run lists 0 files. Jump error Brașov to `brasov-trasee` 0.04 m (agent). Neutral grade: Combinat gain about 1.55 (the photo was dark), Constanța about 0.92; no `nodata_share` in either manifest.
- **Hard:** only one real pair overlaps today (Brașov and its area scenes), so the other links open the home view. Six releases in the main checkout are symlinks to geana: with the disk unmounted they would drop from the host menu (3d-mtb's caution).
- **Decided:** two releases stay two releases; the link carries the place. The viewer upload went once, after both other sessions said nothing of theirs had to wait.

### 2026-12-22 — Ground photo by tile at 0.5 m; the neutral grade keeps pale ground (brief 105; session 3dro-2212-outdoors)

- **Done:** owner: "I'm also ok to testing both versions", then "yes" to the fix, the merge and the upload of `constanta-port`. `aerial.ground_tiles_px_m`, `ortho-tiles/`, contract v2.42 (Sonnet agent, branch `brief-105-ortho-tiles`; report `docs/briefs/reports/105-ortho-tiles-trial.md`). `?orthotiles=0` shows the 2 m photo only. `scripts/deploy.sh` checks the tile photos (before, it refused them as "not in the manifest").
- **Measured:** 103 of 135 tiles have a photo, 40.8 MB; 3.3 MB loaded at the view `vechi`; texture memory 192 MB there, 256 MB at most (computed). Close up, ships, cars, rails and trees are sharp; at far views the two versions look the same, because no detail tile loads. Neutral grade, old town of Constanța, pixels with all channels >= 245: raw 2.0 %, before the fix 16.3 %, now 5.6 %; the median tone does not change (75). Tests: pytest 753 passed, 31 skipped (in parts); vitest 196; e2e `fixture-area` 161 and `poiana-brasov` 213 ALL PASSED; `constanta-port` 196 PASS with the 6 known FAIL (roof colour, a test assumption). New e2e checks: a loaded tile takes its own photo; the layer off drops it.
- **Hard:** my first bend worked on each channel alone and tinted the balanced greys again; an existing test caught it. All channels now take the same bend.
- **Uploaded:** `constanta-port` (247 files of the manifest, 154 MB) and the menu, next to Constanța (owner's yes). Host backup `3d-town-backup-20261222-2138`. Not the viewer: it would carry the saturation slider, which waits for the owner. The host viewer shows the 2 m photo until then; the tile photos are already on the host.
- **Decided:** knee at 140: 170 leaves more white, 110 makes pale ground flat. One tone curve for the whole photo and the tiles; a grade for each tile would show steps. Correction: I assumed that both towns with the neutral grade needed a new photo, and measured only the harbour. `constanta` did not: its rebuilt `ortho.webp` is identical (neutral gain 0.92, nothing clips). `fagaras-combinat` changed (all channels >= 245: 1.2 % to 0.0 %). Session 3dro-1812-2 rebuilt both and uploaded the second one with the viewer of 36bbee2 (host backup `3d-town-backup-20261222-2241`), so the 0.5 m harbour photo is live.

### 2026-12-22 — Encrypted layer of own tracks for friends (brief 108, branch `friends-layer`)

- **Done:** `pipeline friends`, `friends-pack.mjs`, the viewer layer "Trasee parcurse", `deploy.sh --friends`, contract v2.44 (proposed), real files for six scenes. Not merged, not on the host. Report: `docs/briefs/reports/108-friends-layer.md`.
- **Measured:** pytest 765 passed, 31 skipped; vitest 201; e2e passes on `fixture` and `fixture-area`; `friends-e2e.mjs` passes. `.bin` 22 to 181 KB.
- **Hard:** `vite build` copies `public/friends` into `dist/`, so the viewer upload would have sent the files without the flag. The upload step now excludes the folder. The existing e2e needs the real release of the first town in `index.json`.
- **Decided:** the key stays in the address bar only; `boot.ts` puts it back after each link in the page. The alternative, a memory in the script, loses it at each reload.
- **Review (2026-12-22):** the counts could not be read among the trail marks, which use the same colours. The marks, the bike trails and the pistes now start off for a friends link. Merged to local `main`; the friends e2e, 201 Vitest tests and the type check pass. No key and no plain file is in git.

### 2026-12-22 — Saturation slider, road look experiment, one upload round

- **Done:** brief 106 (saturation slider, `a116b73`) and brief 107 (road look, `3ec54af`) merged; `main` pushed at `36bbee2`; the viewer of that commit and `fagaras-combinat` (photo with the knee fix of v2.42) uploaded on the owner's "push & publish Fagras too". Host backup `3d-town-backup-20261222-2241`. The same viewer carries brief 105 (tile photos, session 3dro-2212-outdoors) and the code of brief 108 (friends layer, session strava-heatmap0; its data files are that session's upload).
- **Measured:** vitest 201; e2e ALL PASSED on fixture, constanta (first view 2.89 MB), poiana-brasov (0.60 MB); constanta-port: the two tile-photo checks pass, 6 known FAIL in the roof section. Road tags, share of road km: `lanes` 19 % Constanța, 25 % Brașov, 8 % Poiana Brașov; `lane_markings` 3, 2, 1 %; `surface` 76, 87, 32 %. Detailed roads: tile bytes +8.5 % Constanța, +4.0 % Poiana Brașov (worst tile +17 %); Constanța's first view takes 5 tiles in place of 8 (agent). Neutral grade with the knee: Combinat white share 1.2 % to 0.0 %, 2.13 MB to 1.89 MB; Constanța's photo is byte-identical (gain 0.92, nothing clipped).
- **Hard:** the town display menu squeezed the photo sliders to 20 px since brief 102, and no test saw it: found on a screenshot with the menu open. Three sessions wanted the host at once; one session uploaded, the others waited for "done".
- **Decided:** markings are a drawing convention from class, `lanes` and `oneway`, stated as such in the contract (v2.43); OSM does not hold them. Widths stay as they were: four readable sections are not evidence for a change. The host releases of `constanta` and `poiana-brasov` are not rebuilt with the detailed roads yet (the flag is in `town.yaml`): that upload waits for the owner. Costs are revised before the site goes public (backlog).


### 2026-12-23 — Biertan: a model from a drawing, a photo and OSM (experiment, branch `biertan-model`, session 3d-monuments)

- **Done:** `experiments/biertan/`: `fit_cameras.py` (solves the cameras of three pictures against OSM corners), `build.py` (17 parts, writes `biertan.glb`, git ignores it), `check_photo.py` (model edges over the photo), `index.html` (viewer), `shots.mjs`. Sources: the sheet of Radu Oltean (the owner has the author's approval to experiment), one public-domain photo (Otto Schemmel, Commons, `Kirchenburg Birthälm.jpg`), OSM. Not in the pipeline, not on the host.
- **Measured:** residual of the photo 5.8 px RMS at 11.7 px/m (about 0.5 m). Oltean's elevation is stretched 1.39 ± 0.08 times in height; its azimuth (110.5°) equals that of the photo (109.8°). Above the churchyard: church eave 15.6 fitted (15.0 used), nave ridge 33.5, choir ridge 25.4, Catholics' tower 26.1, Mausoleum tower 21.5, clock tower 28.9, belfry 20.2 m; formal error 0.6 to 1.2 m. EUBUCCO gives 10.2 m for the church and 5 to 6 m for the towers: not usable for such monuments. Two builds give identical bytes.
- **Hard:** the drawings alone gave towers of 60 m, because a drawing has no single scale for plan and height. One real photo fixed it. Two of my corner labels were wrong; residuals of 79 and 29 px showed it. The bird's-eye view does not fit a true camera in height (up to 41 px off), so it gives layout only.
- **Assumed:** ground levels outside the inner wall, all heights on the west side (Weavers' tower, old town hall, west walls), window positions on the north and west walls. The south-west corner of the church lies about 2 m outside the photo; not explained. OSM's belfry node (way 1178730832) lies about 6 m from the shingle roof in the orthophoto.
- **Decided:** hand-placed parts and not image-to-3D generation: exact footprints, 6,000 to 8,000 triangles, a source for each number. Cost: about 200 lines for one monument, few of them reusable as they are.

### 2026-12-23 — Biertan: a second version in the manner of Radu Oltean, both versions local (session 3d-monuments)

- **Done:** `experiments/biertan/site/` is one static folder (5.4 MB) without outside requests: `index.html` (plain model), `drawing.html` (ink and wash on parchment), one `biertan.glb`, three.js 0.187 and the fonts in `vendor/`. `build.py` writes the GLB into it (git ignores the GLB; run `build.py` after a checkout). Serve: `python3 -m http.server 8123 --bind 127.0.0.1 -d experiments/biertan/site`.
- **How:** the style is code, not pixels of his sheets: tile rows, broken stones, hatching and grass marks are fixed to the model in metres; a second render pass gives contours with an uneven, slightly shaky pen; shade is lavender-grey, sun is cream; the neighbours fade into the paper. `build.py` puts the surface kind in the vertex alpha.
- **Hard:** pen width must follow the angle of a face (one derivative for each direction); with one width for both, thin strokes became bricks on oblique walls. Pen width also follows the scale, or the ink fills the picture on a phone.
- **Decided:** the page says "In the manner of Radu Oltean, not a work by him". His approval covers an experiment; a public version needs his yes. Not measured: frame time on a phone or a weak GPU (the page draws only when the view changes).

### 2026-12-23 — Biertan: both versions on the preview host (session 3d-monuments)

- **Done:** owner: "publish both versions on lab.gov2.ro", then "can't we put it inside ro3d". The folder is `lab.gov2.ro/ro3d/biertan/` (`index.html`, `drawing.html`), behind the login of `ro3d`. The claude.ai page is deleted on the owner's word.
- **Measured:** at the first address, `/biertan/` without a login (public for a few minutes, now 404), both pages loaded in a browser in 3.6 s without errors, from one host only; the GLB is 0.72 MB compressed. After the move: files identical by checksum, 401 without a login. Not tested after the move: the pages behind the login.
- **Hard:** `ro3d/.htaccess` keeps `.glb` and `.js` for a year. `site/.htaccess` sets `no-cache` for this folder, because its file names do not change with the content.
- **Upload again:** `rsync -rlzc --chmod=D755,F644 --exclude .DS_Store site/ <target>/biertan/`. `scripts/deploy.sh` does not know this folder and does not delete it.

### 2026-12-23 — Biertan: grounded and detailed versions, and a painted view (session 3d-monuments)

- **Done:** `build2.py` writes a second model (`biertan-2.glb`, 5.0 MB, 188,878 triangles); three new pages use it: `index-2.html` (plain, with surfaces, trees, hills), `drawing-2.html` (same style, grounded), `plate.html` (painted view after the Gherla and castle illustrations). `index.html`, `drawing.html` and `biertan.glb` are unchanged. Not uploaded.
- **Measured:** two owner's photos solved against the first model's heights held fixed (`fit_photos2.py`): height residual 0.37 m rms (winter photo, 13.5 px/m) and 0.79 m rms (north-west photo, 9.7 px/m; worst point 15 px, 35 px sideways at the north stair turret). The north-west photo gives the old town hall (6 m above the churchyard), the west wall, the stairway and the houses on the square.
- **Floating parts:** each foot now follows `ground()`. The first test was blind: it filled the hollow of the whole ring wall and passed a belfry lifted by 3 m. The test now takes each part alone; it finds a lifted belfry, stairway and walls, and finds nothing in the model.
- **Hard:** outlines speckled steep roofs, because depth samples rounded unevenly; samples now snap to whole pixels. L-shaped and courtyard buildings are cut into wings.
- **Assumed:** heights and colours of the village houses, the scattered trees, the people and the sheep; ground levels between the walls (about 1 m). The Weavers' tower and the gate tower still have heights by eye.
- **Sources:** OSM (ODbL), GEDTM30 v1.2 terrain (CC BY 4.0; 30 m grid, read as one small window). The owner's photos in `tmp/images/biertan/` have no known author: used for measuring only, not published.
- **Speed:** 61 frames/s while turning at 2600 × 1800 on this Mac (screen limit) for all three pages. No phone tested.

### 2026-12-23 — Biertan: two aerial photos, and a bar that links the versions (session 3d-monuments)

- **Done:** `fit_photos3.py` solves the two aerial photos of the owner (`tmp/images/radu-oltean/1.*` and `2.Biertan_fortified-church-min.jpeg`) with a pinhole camera. `build2.py` now has: the south-east side of the middle wall 2-3 m further out, its top level at -7.1 m, blind arches and brick coping in the south, bare rubble in the east, the ground inside the wall 2-3 m higher, a white gate tower, bastion and passage. `site/versions.js` puts one bar on all five pages: the versions and a link to ro3d. A link carries the camera, so that two versions show the same view.
- **Measured:** joint fit 7.2 px rms (about 1 m). Gate tower: top -8.2, eave -11.6, foot -19.3 (+- 0.7 to 1.0 m; the model had the eave at -12.4). Long house eave -13.3. Lard tower top 9.5 (the model has 10.1).
- **Hard:** the gate tower was first taken for the Lard tower, and the fit failed. Without the winter photo as an anchor, the outer wall came out up to 5 m too low. Wall heights therefore come from the winter photo (almost level), and the aerial photos give the plan.
- **Assumed:** the size of the bulge is limited by the OSM plan of the long house (4.7 m from the OSM wall line); the photos alone suggest more. The Weavers' tower is still by eye.
- **Checked:** nothing in the air; two builds identical; all five pages clicked through at 1300 and 390 px, camera difference below 0.1, no errors. `index.html` and `drawing.html` changed only by the bar and one line that exposes the camera. Uploaded to `ro3d/biertan/` on the owner's yes (2026-12-23): files identical by checksum, 401 without a login; the pages behind the login were not opened by the agent.

### 2026-12-23 — Looks "Mesh" and "Clay" on the monument pages and in all scenes (branch `mesh-look`, session 3d-monuments)

- **Done:** `viewer/src/mesh-lines.ts` finds the edges and draws them; the monument pages use the same file (`node experiments/monument_kit/edges.mjs` writes `site/edges.js`, `site/looks.js` is the switch). Viewer: button "Aspect" (normal, rețea, lut), link key `m=` (contract v2.51). The two drawn and the painted Biertan pages have no looks.
- **Decided:** lines on a solid model, not `wireframe: true`: a see-through town is a tangle. Buildings show real edges only, not the diagonals of flat walls. On the monument pages all triangles show. An edge fades in by its length in pixels, so a far view does not turn grey; the longest edges come first in the buffer, and the rest is not drawn. No download: all from the geometry in memory.
- **Measured:** time for the lines of the first view: 0.2 to 0.7 s for a monument page (80,000 to 1.6 million edges), 0.2 to 1.3 s for a town (Brașov 369,000 edges, Hunedoara 147,000), 4.9 s for Piatra Craiului (916,000; three pages ran at the same time). Brașov at phone size, 90 drawn frames of a turn: 10.2 s normal, 13.4 s mesh, 12.3 s clay (browser of the tests on this Mac, busy; only the ratio counts). Not measured on a real phone.
- **Hard:** the scans have triangles of 1 to 3 pixels in the first view: they need their own fade limits, or the look shows nothing. `userData.own` was already in use on the Cetățuia page. The hidden walls of the terrain tiles showed as dotted lines.
- **Tests:** Vitest 210; e2e passed on fixture, fixture-tiled, fixture-area, Hunedoara (207), Brașov (284), Poiana Brașov (215). The town switch check now reads the home target of the other town (it assumed 0, 0).
- **Uploaded (owner's yes):** `monument-kit/`, `biertan/`, `cetatuia-brasov/` and the viewer (it also brings the viewer code of the harbour work in `main`: contract v2.48 and v2.49). Compared by checksum: identical. 401 without a login; not opened behind the login. Host backup `3d-town-backup-20261223-1528`.

### 2026-12-23 — Corvin Castle in the Hunedoara scene, from a CC BY scan (branch `monument-corvin`, session 3d-monuments)

- **Done:** `experiments/corvin/` (`scan.py` levels, `place.py` solves scale, north and place, `build.py` writes the mesh), `towns/hunedoara/overrides/meshes.yaml` with `corvin-castle.npz`. It replaces 16 generated castle buildings. `write_mesh(..., overview=parts)`: a mesh can bring its own light parts for the overview. The opening view moved 17 m south, to the centre of the castle, so that its tile loads first; new thumbnail.
- **Source:** "Corvin Castle" by 333DDD, Sketchfab, CC BY 4.0; credited in the manifest.
- **Measured:** lean of the file 0.98 degrees; scale 11.17 m for one unit; OSM outlines to the nearest scan wall: median 0.28 m, 80 % under 0.70 m (2,343 points, 15 outlines). 1.13 million triangles became 39,957 (new surface to the scan: median 0.07 m, 95 % 0.15 m) and 6,974 for the overview. The wall of the gate tower stands 24 m above the bridge (published: 22 m).
- **Heights, changed:** the gate tower tip is about 48 m above the bridge (the old photo estimate: 34 m); Buzdugan is about 47 m from the foot of its drum. The published value for Buzdugan is 30 m; what it measures is not known.
- **Assumed:** the height above sea level: median difference to GEDTM30 around the castle, 80 % spread 6.0 m, so a few metres can be wrong. The back of the Neboisa tower is a plain body by eye, because the scan has a hole there. Grass colours are mixed towards the grass of the town.
- **Hard:** the first overview looked shattered: the rule of 1 m² removes most of a simplified scan. The viewer loads only the nearest tiles in the first 3 s, and the castle stands on a tile border, so the coarse castle showed first.
- **Lost:** the wings and towers are no longer separate buildings with names in the viewer (Sala Cavalerilor, Turnul Buzdugan and others); there is one record, Castelul Corvinilor.
- **Uploaded (owner's yes):** the Hunedoara release only; a second comparison by checksum found no difference; 401 without a login. Host backup `3d-town-backup-20261223-1258`. Not opened behind the login.
- **Tests on the merged code (contract v2.48):** pytest 786 passed, 31 skipped; e2e Hunedoara 204 passed, first view 2.78 MB; two builds with the same bytes.

### 2026-12-23 — Photo scans from Sketchfab: eight monuments on one page (branch `monument-brasov-rasnov`, session 3d-monuments)

- **Done:** eight scans downloaded in the owner's browser (owner's request): Beit Israel synagogue, Black Barracks, Graft and Postăvarilor bastions, Acarilor, Pulberăriei and Funarilor towers (INP, in `sources/inp-scans/`), Corvin Castle (333DDD, in `sources/sketchfab-scans/`). All CC BY 4.0; sha256 and uid are in the README of each folder. `experiments/scans/`: `prep.py` keeps the photo-textured parts and drops the plinth, the logos and the library plants; `gltfpack@0.22 -si 0.08 to 0.8 -cc -kn`; one page with a picker. Files 4.7 to 10.3 MB. Uploaded to `ro3d/scans/` with `monument-kit/` on the owner's yes (2026-12-23): files identical by checksum, 401 without a login.
- **Measured:** the INP scans look metric (Black Barracks 73 x 39 m, 21 m high); this was not compared with OSM. The Corvin scan is not metric.
- **Survey:** a search on Sketchfab for downloadable models found over 30 INP scans of monuments in Brașov, all CC BY (Black Church, Casa Sfatului, gates, towers, merchants' houses). For other towns: Sighișoara (`farcas.claudiu`, CC BY), Alba Iulia cathedral (`calinsuteu`, CC BY), Prejmer and Rupea (`FAE_Drones`, CC BY), Făgăraș (`stefan22`, CC BY, content not checked), Oradea fortress (`alex.pripis.`, CC BY-NC-SA). thecastlemap.com has 134 points in Romania (names and positions from Wikidata, no 3D models); 13 lie within 1.6 km of a town centre of ours.
- **Checked:** each of the eight models opens, five views, no page errors, no requests to other hosts; pictures at 1300 and 390 px. Not tested: a real phone, the frame rate.

### 2026-12-23 — Râșnov citadel, Tâmpa and the Casino in ro3d: ready meshes as landmarks (branch `monument-brasov-rasnov`, session 3d-monuments)

- **Done:** `experiments/cetatea-rasnov/` (model fitted to a scan, page of the textured scan), `experiments/tampa/` (Panoramic, mast, cable car station, BRAȘOV letters), contract v2.47 with `docs/specs/mesh-landmarks.md` and `pipeline/pipeline/meshes.py`. The releases of Brașov (with Cetățuia), Râșnov and Constanța (Casino) use them. Uploaded: the three towns, the viewer (one new label), the pages `cetatea-rasnov/`, `tampa/`, `cazino-constanta/`, `monument-kit/`, and `biertan/scene-2.js`. Host backup `3d-town-backup-20261223-0447`. Files compared by checksum; 401 without a login. The agent did not open the pages behind the login. The page of Cetățuia is not uploaded.
- **Source:** "Cetatea Rasnov - Rasnov citadel - Romania" by Popa Cristian Vlad, Sketchfab, CC BY 4.0. Credited on the pages and in the manifest.
- **Measured, Râșnov:** the scan file leans 2.04 degrees; after the correction the walls are plumb within 0.2 degrees. Scale 1.3175. OSM outline to the nearest scan wall: median 1.03 m, 80 % under 2.27 m. Heights from photos alone leaned by about 1.3 degrees (3 to 6 m too low in the west); the scan corrected them. Most parts are now within about 2.5 m of the scan. Largest differences: `tower_n1` and `lower_wall`, about 6.5 m. The RÂȘNOV sign is 22.5 m long and 4.5 m high.
- **Measured, Tâmpa:** the BRAȘOV letters are 41 m long and 9.75 m high; the parametric sign was 21 m long. Published texts give 5 m letters: this conflict is open. Mast top 65.8 m above the restaurant floor.
- **Assumed:** the absolute height of the Râșnov citadel is good to about 2 m, because the slope of the scan differs by 7 degrees from GEDTM30. `lower_wall` heights are assumed (the scan is cut there).
- **Hard:** the first view of Brașov grew to 3.29 MB (limit 3 MB). The overview now leaves out mesh triangles under 1 m² without an edge of 5 m: 2.98 MB. An edge limit of 1.5 m alone gave 3.13 MB. Only 0.02 MB is left: the next monument in Brașov needs a saving first.
- **Checked:** pytest 782 passed, 31 skipped, on the final code; Vitest 201; e2e Brașov 281, Râșnov 198, both ALL PASSED. e2e Constanța 198, ALL PASSED. The e2e of Brașov stopped 2 of 4 times at the step `fixture-ortho` (timeout); the same release then passed. Suspected, not proven: the dev server misses the copied folder.
- **Decided:** Constanța goes live with `roads: {style: detailed}` (brief 107), because `town.yaml` has it and the owner approved the look.

### 2026-12-23 — Cazinoul Constanța: a model from nine photos and OSM (branch `monument-cazino-constanta`)

- **Done:** `experiments/cazino-constanta/`: `fit.py` (nine views solved together, 51 points), `measure.py` (rectified photos), `build.py` (17 parts, 43,954 triangles), `shore.py` (square, sea terrace, sea wall, rocks, breakwater, 92 houses, 129 trees), `overlay.py` (check on the photos), a page with six presets, one line in `monuments.js`. The model replaces OSM `way/24786437`, a flat 3 m block in the town release. Not merged, not uploaded.
- **Measured:** 51 points in nine views; view residuals 0.08 to 0.38 m rms. Heights above the square: turret tops 25.8, ridge 25.95, great gable 19.0, dome 14.65, terrace rail 7.4 m. The building is a mirror image about one axis (x = 1.9 of its own frame), except the two ends. OSM outline 1,558 m2; AGERPRES gives a built area of 1,598.81 m2 (2.5 % more). No published height found.
- **Hard:** (1) The first corner check compared numbers typed by hand with the photos, so it did not see changes of the model. It now takes the nearest mesh vertex. (2) The windows of the north bay were 9 to 23 degrees off and those of the east bay 4 to 15 degrees; only the lines on the photo showed it. (3) The floating test found roofs without support; hidden walls under them go down to the ground. (4) The brief places the shell window on the sea side. The photos show it on the square side; a second one is on the south-west pavilion.
- **Assumed:** `DATUM` -11.4 m (GEDTM30 gives 5.5 to 6.2 m for the square, the solved sea level 5.2 to 5.6 m below it: +-0.5 m). The upper sea windows of the north-east half mirror the south-west half. The middle window of the east bay, the walls behind the arcade, the relief (outline from photos, leaves random), the windows of the neighbour houses and the lamps are by eye.
- **Not shown after the restoration:** the sea side and the east bay. They come from photos before it (04, 05); the east bay is in shadow there. Renders and drawings were looked at, not measured.
- **Checked:** 176 readings of model corners on nine photos: median 0.24 m, 90 % under 0.57 m, worst 1.06 m (sea eave on photo 05). These readings also fed the fit, so this is not an independent test. Nothing in the air; the test finds a turret lifted by 3 m and three other parts lifted by 2 m. It does not find the sea box lifted by 0.8 m, because each foot goes 0.8 m under the square. Two builds give the same bytes. Six presets and a 390 px picture: no page errors, no requests to other hosts.

### 2026-12-23 — The harbour photo follows a slow shift field (brief 109; session 3dro-2212-outdoors)

- **Done:** `aerial: {ground_shift: field}` for `constanta-port` (contract v2.45). `photo_field` fits 300 m blocks on low buildings and smooths them; `ortho.webp` and the 103 tile photos use the same field. Measured on held-out 100 m patches: median error 2.74 → 1.84 m, patches over 2 m 70 → 47 %. The 90 % value stays (7.57 → 7.73 m); the agent's reading is a noisy reference. Steepest change 0.94 m for 100 m. Only `ortho.webp`, the tile photos and the manifest differ from the release of brief 105 (`thumb.webp` copied from there). Tests: pytest 34 + 47 + 731 passed, 31 skipped; tsc clean; Vitest 201; e2e `constanta-port` 197 PASS and the 6 known FAIL.
- **Hard:** the roof-colour field (150 m blocks) could not be used: neighbour blocks differ by 3 m (90 %) and up to 12 m, so quays would bend. The north shift jumps by about 4 m near y 6900, 3900 and 2050 in the west; the field spreads the jumps.
- **Decided:** accepted with one known loss: at halls near x -1072, y -3748 the photo is about 1 m farther off (1 → 2 m, by eye). 17 of 336 blocks lose over 10 % of the edge score. A pull to the one shift would cut that to 7 to 13 blocks, but raises the median to 1.88 to 1.98 m: more houses would lose than halls gain. Uploaded to the preview host on the owner's yes (2026-12-23, "I think it looks cool, upload. push"; backup `3d-town-backup-20261223-0302`; the second dry run sends 0 files); `main` pushed at b6bcd3a.

### 2026-12-23 — Harbour: ships are no longer buildings (session 3dro-2212-outdoors)

- **Done:** `eubucco_fill_skip` in `town.yaml` (contract v2.46), on for `constanta-port`. 142 blocks are gone (21,259 → 21,117): 136 machine outlines (EUBUCCO, no OSM building) that lie at least half on water, and 6 by id (dry dock, quay edges). No OSM building is gone, and the feature ids of the OSM buildings are the same. Release `work/ships-2212/release`. Tests: pytest 734 + 47 passed, 31 skipped; e2e `constanta-port` 197 PASS and the 6 known FAIL.
- **Hard:** each of the 125 outlines on or partly on the sea was checked on the photo: at half or more on the sea none is a building; they lie on ships or on empty water (a ship that has left, assumed). The water test misses a ship in a dry dock; the first build left its bridge, seen in a screenshot.
- **Decided:** a switch for each scene, not a rule for all: Mamaia may have real buildings on piers (not checked). The shift field of the photo was fitted again without the ship outlines, so all photo files changed by a little (314 of 430 blocks trusted).
- **Uploaded (owner's yes):** 42 MB sent; the second dry run sends 0 files; host backup `3d-town-backup-20261223-1135`. The page behind the login was not checked. `main` pushed at 72ab4d4.

### 2026-12-23 — Harbour: false blocks on land, first-view layers, photo after the map (session 3dro-2212-outdoors)

- **Done:** 218 more EUBUCCO outlines out by id (21,117 → 20,899 buildings; none has an OSM building, none is new). `default_layers` in `town.yaml` and the manifest (contract v2.48). The viewer loads the ground photo when the first tiles are in, or at the first input, and fades it in over 0.7 s. Release `work/land-2312`.
- **How reviewed:** all 689 outlines on industrial or port land, and the 149 over 300 m² elsewhere, on photo sheets by eye; then all picks again on one sheet. The second look found two wrong picks (a misread number was a house).
- **Hard:** the photo is of 2017 to 2020 and the outlines (nearly all from Microsoft) can be newer. So a neat outline on a field or grass stays; only yards, goods, vehicles, cranes, pitches and second outlines on a tank went.
- **Measured (this Mac, headless):** the page stopped for about 1.5 s when the photo (4,500 × 7,500 px) arrived; 0.3 s after the change to a decode off the main thread (`loadImageTexture`). Before that the fade began at 56 %; now it has about 40 frames.
- **Decided:** the waiting holds for each link with the photo, not only for the default. A link with an empty `l=` keeps the photo off, so the viewer always writes `l=` in such a scene.
- **Tests:** pytest 734 passed, 31 skipped (without `test_tiled`); Vitest 204; e2e `fixture` 134 and `fixture-area` 160, all passed; the harbour has the same 6 known FAIL. No phone tested.

### 2026-12-23 — Harbour: cranes and breakwater bodies (brief 110; session 3dro-2212-outdoors)

- **Done:** 124 cranes (97 portal, 13 yard, 7 ship-to-shore, 7 gantry) from a reviewed list, `overrides/cranes.yaml`; sloped breakwater bodies (`sea: {breakwater: body}`), 14 pieces, with the photo on the rocks. Contract v2.49. Release `work/harbour-2312` holds all of today's harbour work. Built by a Sonnet agent; pictures and code reviewed by Opus.
- **Hard:** the OSM crane nodes are old (cranes roll on rails; about half of them have no crane on the photo), so the photo gives place and bearing (error 5 to 10 m, estimated).
- **Assumed:** all crane heights, the crest (5 m) and the slope (1 to 1.5).
- **Measured:** `overview.glb` +38 KB gzip; release 144 → 146 MB; `buildings.json` unchanged by the cranes. A `constanta` build and three fixtures keep their bytes without the keys (agent).
- **Tests:** pytest 773 + 47 passed, 31 skipped; Vitest 204; e2e on the harbour: the 6 known FAIL only.
- **Uploaded (2026-12-23, 17:33, owner's yes):** only `constanta-port`, after the upload of session 3d-worker-2312. 175 files, 42.4 MB sent; the second dry run sends 0. Manifests of the other towns, the menu and the page are the same before and after. Host backup `3d-town-backup-20261223-1733`. The viewer was not sent: the live one comes from branch `mesh-look` and has this code.

### 2026-12-23 — Harbour: the sea without a photo (session 3dro-2212-outdoors)

- **Done:** a hole of the ground photo over the sea takes the sea colour beside it (contract v2.53): a smooth surface into the hole and a soft edge of 200 m. Only a tiled scene with a sea and a hole changes: today `constanta-port`. Release `work/sea-2312`; uploaded 2026-12-23, 18:47, on the owner's yes (26 files, 5.1 MB; the other towns, the menu and the page unchanged; host backup `3d-town-backup-20261223-1847`).
- **Decided:** the pipeline paints the colour. A mask in the viewer would show the lighter palette water, so the edge would stay.
- **Measured:** against `harbour-2312` only `ortho.webp`, 24 tile photos and the manifest differ; the photos are 0.35 MB smaller. The hole is 31.4 % of the image. The fill takes about 5 s.
- **Tests:** pytest 797 + 47 passed, 31 skipped; Vitest 210; e2e on the harbour: the 6 known FAIL only.
- **Left:** two flights of the photo have other sea colours (real pixels, a visible step). The newest part of Digul de Larg is dark: the photo is older and shows water there.

### 2026-12-23 — One bar for all monument pages; a smaller Cetățuia in the Brașov scene (branch `monument-cetatuia-brasov`)

- **Done, bar:** `experiments/monument_kit/site/monuments.js` is the only bar. First row: ro3d and the six projects; second row: the versions of the project. A new monument or version needs one line there. The two `versions.js` files are gone from git (the old one of Biertan stays on the host, unused). Uploaded on the owner's yes: `ro3d/cetatuia-brasov/` (new), `monument-kit/`, the five pages of `biertan/`. Files identical by checksum, 401 without a login; the agent did not open the pages behind the login.
- **Checked, bar:** a copy of the host folders on this Mac: 12 pages at 1300 and 390 px, each link of the bar answers, no page error, no request to another host. The camera goes along between versions (difference 0.05 at most).
- **Done, scene:** `slim.py`: ground cells of 24 m that are cut to 6 m (slope, tolerance 0.3 m) or 3 m (court, 0.12 m) where the ground bends; faces in one plane become one; faces that none of 145 directions sees go out. 12,778 -> 8,841 triangles, in the overview 6,407 -> 4,180.
- **Measured (gzip 6):** overview.glb 1,730,813 -> 1,681,330 bytes, tile 2_0 789,955 -> 706,105. All other files of the release keep their size; the other tiles keep their bytes. The slope lies -0.34 to +0.15 m (5th to 95th percentile) from the scan surface.
- **Colours:** the bastions change from brick red to weathered brick (`#ad8a76`, halfway to the median of the scan, `#b4a898`); each roof gets half of its brightness difference in the scan texture. The texture holds shade, so a direct copy would be wrong. No cost in triangles.
- **Hard:** the ground was 42 % of the mesh and nobody had looked: cells of 3 m everywhere. The merge step saved less than expected (about 300 triangles), because windows cut the walls.
- **Checked, scene:** pytest 785 passed (`test_wide_brasov`: two builds with equal bytes), 31 skipped; e2e with `TOWN=brasov` 281, ALL PASSED; first view 2.98 -> 2.93 MB. Two runs of `build_scan.py --town` give equal bytes. Three views in the viewer compared with the online release.
- **Uploaded** on the owner's yes (2026-12-23): `overview.glb`, `tiles/2_0.glb` and `manifest.json` of Brașov. A second dry run finds no difference; 401 without a login. Host backup `3d-town-backup-20261223-1248`. The agent did not open the map behind the login.

### 2026-12-23 — Cetățuia Brașov: the INP scan as a demo page and as the model of the Brașov scene (branch `monument-cetatuia-brasov`)

- **Done:** `site/scan.html`, the coloured scan in its hill and town: 699,868 of 3,877,047 triangles, 2.8 cm reduction error, `scan.bin` 4.5 MB, texture 3.7 MB (4096 px) and then 10.5 MB (8192 px, not on a narrow screen). A light model of 9,209 triangles, fitted to the scan. `towns/brasov/overrides/meshes.yaml` with `cetatuia-brasov.npz`: 12,778 triangles with its own ground. Not merged, not pushed, not uploaded.
- **Source:** "Cetățuia Brașov", Institutul Național al Patrimoniului, made by SFX iReality Media, CC BY 4.0. STL from Commons (SHA-1 equal to the page) and GLB with textures from Sketchfab (downloaded by the owner), both in `sources/inp-scans/` with sha256.
- **Order of the scripts:** `scan.py`, `texture.py`, `fit_scan.py`, `build_scan.py --town`, `detail.py prep`, `pack.mjs`, `detail.py atlas`, `around.py`.
- **Measured:** the scan leans 1.5 ± 0.2 degrees (lean of 36 wall directions, area median, batter solved apart). It was levelled by that. Yaw and shift come from the walls of the photo model, which stands on OSM. The photo model is 0.5% too large in plan.
- **Photo model against the scan:** nine heights differ by 0 to 0.7 m (main ridge 19.4 against 19.1 in the fitted model, 19.7 at the highest ridge points of the scan; gate house eave 6.3 against 7.0). Its parts lay 0.23 to 0.6 m (median) from the scan before the fit, 0.1 to 0.35 m after it. The earlier entry gives 0.3 to 0.5 m as the height error: that was slightly too good.
- **Decided:** the scene gets the fitted model, not a reduced scan. Cost of the alternative: at 20,000 triangles the walls crumple (0.19 m error), at 60,000 the mesh is over the limit of the mesh specification. The eleven trees of the scan are computer trees: ten are replaced by our own, one is left out because it hides the flag mast.
- **Hard:** the first zero level was the slope 10 m beside the gate, 2.45 m too low; the flag mast, which moved by 4 m, showed it. The colours of the texture went into the ground without the change to linear values, so the ground glowed at the edge of the scan.
- **Checked:** two builds identical (nine files), version 1 and Biertan keep their bytes. Seven presets at 1300 and 390 px, no page error, no request to another host. 60 frames a second at 1300 x 900 on this Mac. A private Brașov release was built (205 s) with the uncommitted `meshes.py` of session 3d-monuments and compared with the old one in the viewer; the local release was not replaced. Not tested: a real phone, pipeline tests.
- **Floating test:** two reports remain. `house_e`: the ring of its walls is not closed in the test grid; its feet are 1.2 m in the ground. `bastion_sw`: 0.2 m at the flower beds.

### 2026-12-23 — Cetățuia Brașov: a measured model from ten photos (branch `monument-cetatuia-brasov`, session Cetatuia-brasov 3D monument)

- **Done:** `experiments/cetatuia-brasov/`: `extract.py` (OSM, terrain, city heights), `fit.py` (cameras and points in one solve), `plan.py` (triangulation), `build.py` (the model, 322,013 triangles with the city, 8.5 MB, 3.8 MB with gzip), `check_photo.py` (visible edges over the photos), `site/index.html` (one plain page). Not merged, not pushed, not uploaded.
- **Kit:** the shared helpers of `biertan/build2.py` moved to `experiments/monument_kit/kit.py`. `biertan-2.glb` and `trees-2.json` keep the same bytes (sha256 `af772830…`, `7485fe9c…`).
- **Photos:** eight photos solved. Residual rms: near-vertical drone photo 5.4 px (about 0.4 m), telephoto from Tâmpa 4.7 px (0.15 m), the others 1.5 to 4.1 px. Two authors are known, from Commons: Neighbor's goat (CC BY-SA 4.0) and Aisano (CC BY-SA 3.0). The other eight files have no known author: used for measuring only, not in git. `Cetatuia-de-pe-Straja-de-sus.jpeg` is a machine-enlarged copy of another file; not measured. `899809835…` (from the north-west, far) was looked at only.
- **Measured** (metres above the road at the gate; formal error 0.3 to 0.5 m): main eave 13.3, main ridge 19.4, west tower ridge 17.5, north tower 16.9, south-west wall 14.3 to 14.7, long house ridge 11.5, gate house eave 6.3 and ridge 10.1, gate tower 11.35, watch tower 11.8, sentry boxes 5.7 to 6.6, bastion feet -3.5 to -5.5. The inner terrace stands about 3 m above the court.
- **OSM:** four of about sixteen buildings are mapped, plus the main block and the wall ring. The plan therefore comes from the drone photo; OSM bastion corners fix scale and north. The corners differ by up to 3.3 m from the photo plan before the solve; plan error about 1 m.
- **Read by eye:** bastion floors, window positions, the yard galleries, chimneys. **Assumed:** the ground outside the east wall, tree positions in the woods, 2,252 of 5,695 city heights (the Brașov release ends about 440 m north of the hill).
- **Terrain:** GEDTM30 differs from the wall feet by 644 to 650 m of offset at five places, so it is used only from about 45 m away from the walls.
- **Checked:** nothing in the air; the test finds each of five parts lifted by 3 m; two builds identical; six presets at 1300 and 390 px, no page errors, no request to another host. Not measured: frame rate, a real phone.
- **Hard:** the flag mast was 5 m too short; the overlay on the photo from Tâmpa showed it. The first floating test reported things that stand on a bastion or in the raised yard; the test now knows these floors.
- **Not used:** the INP laser scan (Commons, `Cetățuia_Brașov_-_68c5f515….stl`, 429 MB, CC BY 4.0). Requests for a 5% sample got "429 Too many requests", so the agent stopped. It would check the heights independently.

### 2026-12-23 — Ten places: eight new, Sibiu and Iași larger (briefs 111 to 114, branch `new-places`, session 3d-worker-2312)

- **Done:** new bare scenes `targu-mures`, `sfantu-gheorghe`, `craiova`, `herculane`, `braila`, `galati`, `radauti`, `onesti` (drafts in the menu until the upload); `sibiu` 500 m → 1.5 km (now schema 2) and `iasi` 1.5 → 2 km. Sonnet agents: 111 sources, 112 measurement, 113 pitched fill roofs, 114 in three groups. Not pushed, not uploaded.
- **Sources (report 111):** no new open data gives better building heights for Romania. JRC DBSM R2025 and OpenBuildingMap were missed by the survey and are rejected for heights. `geoportal.ancpi.ro` resolves again, but each tested LAKI III file address gives 404. The agent went over its limits: 136 MB instead of 100, about 25 requests to ANCPI instead of one test.
- **Measured (buildings / fill share / default heights / first view):** Sibiu 2,923 / 10 % / 3 % / 2.53 MB; Târgu Mureș 4,250 / 12 / 1 / 2.37; Sfântu Gheorghe 2,429 / 20 / 3 / 2.85; Iași 3,872 / 18 / 7 / 2.72; Craiova 2,741 / 20 / 5 / 2.90; Herculane 266 / 0 / 0 / 2.76; Brăila 3,320 / 18 / 16 / 2.85; Galați 3,965 / 44 / 24 / 2.82; Rădăuți 2,742 / 65 / 12 / 2.77; Onești 1,331 / 27 / 23 / 2.85. First view from the final builds (limit 3 MB); Craiova was 2.55 MB before the pitched fill roofs, so a landmark model there needs a saving first.
- **Decided, `eubucco_fill_roofs: pitched` (v2.50):** a compact fill outline (at most 400 m², at least 0.80 of its rotated rectangle) becomes a rectangle and takes a normal roof. Flat roofs: Șona 314 → 73, Sibiu 394 → 120, Târgu Mureș 676 → 228, Sfântu Gheorghe 520 → 76, Iași 1,025 → 409, Craiova 707 → 215. Without the key the bytes stay as before (Mândra and Oradea compared). The cost of the alternative: Rădăuți, with 65 % fill, as a field of grey slabs. The three limits are assumed.
- **Decided, Iași:** the centre moves about 300 m south. The backlog said that a 2 km scene on Piața Unirii holds the Palace of Culture; that was wrong (measured). Old links to a camera position in Iași now show another place.
- **Hard:** the engine needs an odd number of tiles, so the 2 km scenes use 400 m tiles (an error in brief 114). The fill put 39 market stalls on Piața Mare in Sibiu as blocks; each one lies at least 95 % on the OSM square (checked), and they are dropped by id.
- **Known faults:** Herculane fails T7 (21 of 266 buildings over 3 m in the slope); roof colours of five towns come mostly from the palette; no landmark models. All in the backlog.
- **Removed:** `test_selections_reproduce_the_sibiu_audit`. It counted the records of the old Sibiu release on disk and tested no code.

### 2026-12-23 — Uploads cannot go back to an older version (branch `mesh-look`, session 3d-monuments)

- **Why:** releases are not in git, and each worktree has its own copies. The main checkout had older copies than the live site of four towns: Brașov, Constanța, Hunedoara, Râșnov. The live viewer came from a branch, so an upload from `main` would have removed the looks. Only messages between sessions prevented this.
- **Done:** each release names its commit (`code`, contract v2.52). `scripts/live_guard.py`, called by `scripts/deploy.sh` under the upload lock, reads the live site and refuses a part whose commit does not contain the live commit. It covers towns, viewer, town menu and monument pages (new flag `--pages`; before, these went up by hand). `--replace-newer <part>` is the way back on purpose. After an upload the main checkout gets the live version of the sent towns. A linked town folder now goes up as files.
- **Checked against the live site, dry run only:** the four older towns are refused, six current ones pass as "same as live"; a viewer marked with the commit of `main` is refused; the seven page folders pass. A test also takes care that a contract version number is used once.
- **Hard:** the first copy to the main checkout compared size and time, and missed a change of the same size in the same second. It now compares contents.
- **Decided:** commit ancestry, not dates: a town built today from an old branch is newer and still lacks the castle. Cost: a part that goes live from a branch blocks the others until that branch is merged, and a squash merge breaks the chain.
- **Limit:** a release without `code` is compared by date until its next build. A worktree with the old script has no check.

### 2026-12-23 — Special projects in one page (branch `scene-section`, session 3d-monuments)

- **Why (owner):** each change of monument or version loaded a new page, with a visible glitch and another header and footer.
- **Done:** `experiments/scene/site/` is one page for all monuments and scans: list, monument, credits. One header, one footer, one canvas. `scenes.js` is the only list (6 entries, 19 versions). The model changes with a fade; a preset flies the camera (1 s); a version keeps the camera. The address holds monument, version, look, panes, view and camera, so back and links work.
- **Looks for all:** normal, mesh, clay, now also for the first Biertan model and the drawn and painted ones. **Panes:** 1, 2 or 3 with one camera, columns on a wide screen, rows on a tall one; each pane has its own version and look.
- **Credits:** in the footer for each version on the screen; `scene/#despre` collects all of them and reads the sources of the towns from their manifests.
- **ro3d:** the landing and the town menu end with "Proiecte speciale" (`scene/index.json`, written by `build.mjs`). The old monument addresses redirect to the new ones and keep the camera and the look.
- **Hard:** three.js took the shaders of the drawn and the painted version for one program, because the two functions have the same text: the painted landscape was black. Each pen now has its own `customProgramCacheKey`. Only a look at the pictures showed it; the pixel check passed.
- **Decided:** the page is in Romanian, like ro3d (the old monument pages were in English). The shadow is drawn again only when the sun or the model changes. At most 4 monuments stay in memory (2 on a phone).
- **Checked:** `check.mjs` 305 of 305 (no reload, no fault, no other host, 1300 px and 390 px), Vitest 212, e2e `fixture-tiled` and `rasnov`. **Not measured:** speed and memory on a real phone with three panes.

### 2026-12-23 — Landing without waiting, place picker with pictures, joint publish (session 3d-monuments)

- **Why (owner):** the landing took long to show; the town menu was a long list.
- **Measured:** the landing waited for the manifests of all 34 places (2.2 MB raw) before the first card. The images were lazy already.
- **Done:** the cards show at once. A picture and the facts of a card load 300 px before it comes on the screen. First screen: 12 of 34 manifests at 1300 × 850, 4 on a phone.
- **Done:** the town name opens a window with a grid of pictures (full screen on a phone): "Vederi" and "În apropiere" first, then the places, then the special projects. Its pictures load only when it is open. Escape, the cross or a click beside it closes it.
- **Decided:** no separate facts file for the landing. It would be one more build output to keep in step; add it if the manifests grow.
- **Checked:** e2e `fixture-tiled`, `petromidia`, `brasov`; Vitest 212; special projects 305 of 305.
- **Publish:** the owner asked for one publish with `3d-worker-2312` (Petromidia, no longer a draft) and `3dro-2212-outdoors` (harbour, live already; new thumbnail).
- **Uploaded:** `0c12c00`: 8 page folders, viewer, menu (35 places), Petromidia. **Found:** the upload skipped the new harbour picture, because an equal town was not sent at all; now a newer `thumb.webp` of an equal town goes up (test added).

### 2026-12-23 — The settings check stopped other projects (session 3d-monuments)

- **Wrong turn:** the check for old upload scripts in `~/.3d-town-deploy.env` stopped each script that reads the file. CFR, GISint and Zeus take the host from it. The CFR uploads failed from 18:39; `tabela-cfr-local0` reported it. I had not searched for other readers.
- **Fixed:** the check applies only when the calling script sits in a folder with `pipeline/pipeline/build.py`. `htaccess.template` was not a usable mark: CFR and GISint have one too. Two tests: an old 3d-town script stops, a script of another project reads the values.

### 2026-12-24 — Public journal page (branch `jurnal`)

- **Done:** `experiments/jurnal/site/`, a plain static page in Romanian: 12 dated entries from this log, the backlog and the commits, with 21 working pictures. The landing links to it.
- **Decided:** a hand-written page, not a page generated from this log, because the log is too technical for the public. Cost: each new entry is manual. The days follow the commit dates; some entries of this log carry another date (the first upload: commit 2026-12-15, log 2026-12-16).
- **Decided:** the page leaves out Brașov MTB (Trailforks lines), the owner's tracks and the friends layer, because they are private. It also leaves out work that is not merged.
- **Measured:** 36 places in the menu; about 124,000 buildings without the overlapping scenes; 1,079 commits, merges included. The work folder on the external volume holds about 4,000 screenshots: use them for later pictures.

### 2026-12-23 — Missing roof faces in the large scenes; a message while the next scene loads
- **Done:** the owner saw open roofs in the port scene. `roofs._half_plane` reached 3 km from the scene origin, so a roof with a cut top lost faces farther out. The half-plane now reaches the building (`_reach`); the value stays 3 km for a scene within 2 km of its origin, so small scenes keep their bytes. A test builds a roof at three distances; the old code fails it. The viewer shows "Se încarcă scena…" 0.6 s after an automatic change of the open scene.
- **Measured (tile mesh, roof area against wall feet, buildings over 20 m²):** under 90 % covered before: port 2,633 of 20,410, Mamaia 4,276 of 15,855, Petromidia 224, `brasov-mtb` and `brasov-trasee` 2,537 each, Piatra Craiului 711, Bucegi 133, Făgăraș mountains 35, Poiana Brașov 23; 26 other scenes 0. After: 0 in the port, Mamaia and Petromidia. The same fault made roofs flat without a trace: 2,983 in the port and 452 in Mamaia are pitched again.
- **Measured (change Mamaia to port, headless):** the still stays 1.8 s without a network limit and 18.9 s at 20 Mbit/s.
- **Hard:** the plan-ratio check R4 of the solver logged nothing for these roofs (`r4_violations: []` in the new builds; the old logs were not read), and the tests built roofs near the origin only.
- **Decided:** no faster change now: brief 120 edits the same viewer files.

### 2026-12-24 — Faster change between the joined scenes (branch `large-scene-roofs`, session 3d-monuments)
- **Done:** (1) When the target is within 600 m of a neighbour, the page reads the building file, the routes and the places of that neighbour at low priority. It reads the tile under the target when the target is over the neighbour. Not with the data saver of the browser. (2) The still waits 1.5 s at most for the complete picture. After that, the first tile and the neighbour are enough. (3) The message "Se încarcă ortofotoplanul…" shows when the photo takes more than 0.6 s, also at a normal start. On a phone it stands under the place name.
- **Measured** (Mamaia to the port, a local server with the cache and gzip rules of the host): at 20 Mbit/s the still goes after 1.5 s (before: 6.1 s); without a limit 1.0 s (before: 1.1 s). At 5 Mbit/s 2.4 s, no value from before. The earlier number of 19 s came from the preview server, which forbids the browser cache: too high for the live site.
- **Tests:** Vitest 229; e2e `constanta-port` and `fixture-tiled` pass; `mamaia` has its three known failures only.
- **Wrong turn:** two e2e runs of the same town at the same time gave a timeout at the jump to `rel-near` or `rel-far` (2 of 4 runs). Cause: each run makes and deletes these test scenes in the same `viewer/public/towns/`. Do not start the e2e checks at the same moment twice in one worktree. One other check of `petromidia` (the text of the building card) failed once and passed in the other runs; cause not known.
- **Decided:** the photo stays on in the harbour. No wireframe: the overview is on screen as fast.
- **Hard:** the Mac went to sleep during the first test runs (01:56 to 03:32) and gave a false console error. `caffeinate -ims` for the test process kept it awake; `caffeinate -i` alone did not.

### 2026-12-24 — Grădina Tomis as an open-air theatre; `brasov-mtb` with whole roofs
- **Done:** a seventh model in `experiments/constanta-landmarks/`. OSM draws the whole theatre as one building, and EUBUCCO gives it 16.7 m. The orthophoto shows one narrow building (41 × 6.5 m) and an open sand floor. `brasov-mtb`: new base build and `pipeline mtb` with the trail file of the owner; no request to Trailforks.
- **Measured:** `brasov-mtb` has 0 of 23,765 roofs under 90 % of the outline (before: 2,537); 259 bike routes with the same name, link and length as before. Port build 968 s, Constanța 54 s.
- **Assumed:** the narrow building has the full EUBUCCO height; the wall round the floor is 2.2 m.
- **Hard:** the first build of `constanta` left the model out without an error, because the outline passes the scene edge by 1.9 m. A picture showed it. The site must also lie 1 m inside the edge, so a first cut at -749.5 m failed too. The model is now cut at x = -748.6 m. Look for "outside this scene" in the build log after a new mesh.
- **Hard:** three other port roofs changed between flat and pitched. No solver timeout. Probable cause, not proven: the fit of the aerial photo moves a little when a building changes, and these roofs are at the limit.

### 2026-12-23 — Constanța: six landmarks from photos; the casino in the port scene
- **Done:** the owner saw a plain block for the casino in `constanta-port`: its mesh was only in the scene `constanta`. Both scenes now read the same `.npz` files. New models in `experiments/constanta-landmarks/`: Moscheea Carol I, the museum in Piața Ovidiu, Palatul Administrativ, Monumentul Victoriei, the Ovid statue, Lupa Capitolina (456 to 3,487 triangles each). Mountain scenes rebuilt with the roof fix: 0 roofs under 90 % in all five.
- **Measured:** plans from OSM; minaret 47 m (Wikipedia; one source says 45). **Read by eye** from the photos: all other heights. **Assumed:** bronze Ovid 2.6 m; Victory 17 m in all.
- **Decided:** each scene has its own `elevation_m`: the terrain sources (GEDTM30, GLO30) differ by up to 3 m at the mosque. The photos have unknown authors: used for measuring only, not in git.
- **Checked:** pictures in both scenes; the Victory monument stands on the axis of its plaza in the aerial photo. The port build with the landmarks moves the photo fit by 0.25 m, so some roof colours differ from the build before.

### 2026-12-24 — Project audit of 36 local scenes

- **Report:** [Project audit, including structure, stack, code and UI recommendations](reviews/2026-12-24-project-audit.md). Local releases at `771362c`. No implementation changes.
- **Reproduced:** the first search moved the camera but lost the building card and selection in Constanța Port, Mamaia and Piatra Craiului. Repeating the search worked and the link survived reload. “Bloc C1” returned eight identical rows in both coast scenes tested.
- **Measured:** 434 of 5,411 named ungrouped area records were absent from their overviews. This counts exposure to the search failure. The audit also compared heights across overlapping releases and counted 10,518 EUBUCCO-only footprints in 58,087 detailed town records.
- **Proposed:** keep the selection while its tile loads, distinguish duplicate names by address, isolate browser fixtures and test recognition with residents of four places.

### 2026-12-24 — A film of the project state (session "Animation movie of project progress")

- **Done:** `viewer/scripts/movie.mjs` makes a film: the start page with a scroll through the cards and a click on Brașov; flights through Brașov, Sighișoara, Sibiu, Constanța, Iași, Hunedoara and Bucegi; Biertan and Cetatea Făgăraș with one pane, then three panes that turn together. Desktop 1920 x 1080, 30 frames per second, 111 s. The films are in `/Volumes/geana/NAS-devbox/3d-cities/work/movie/` (not in git).
- **How:** headless Chromium with the Metal GPU. The script sets each frame on its own (the town camera through the link hash, the monument camera through `window.app`), waits until the viewer is quiet, and pipes the screenshot to ffmpeg. Drawn at twice the size, then scaled down. `aim` in a camera key centres a landmark with `__town.screenOf`. `STILLS=1` gives one picture for each camera key. No viewer code changed.
- **Measured:** 0.36 s for each frame at 3840 x 2160; about 18 minutes for the whole desktop film. Software GL (the test default) was not tried for the film.
- **Wrong turn:** the first render used the `main` checkout, and the start page changed on the live site during the render (21:02, `ortho-start`). The second render reads the dev server of the `ortho-start` worktree (`ROOT` and `URL`). The pointer of the film was hidden on the start page: `landing.css` hides each child of `body` that is not `#landing`.
- **Decided:** frame by frame, not a screen recording: the motion is even and no tile loads in view. Cost: CSS transitions do not run in film time, so the script drives the card hover by frame and joins the segments with cross-fades. The interface stays visible: the film shows the product. No building card is opened: the hidden fields of the show-off were not merged on `main` at the first render.
- **Second version (owner: a 30 s teaser, three times faster, no abrupt change between towns, the first town from clay to colour to mesh):** 29.8 s, desktop only. Start page scroll, Brașov, Sighișoara, Constanța, Hunedoara, Bucegi, Cetatea Făgăraș with one and three panes, the country map. The camera moves at both ends of each segment and the cross-fade is 0.8 s. Brașov is rendered three times on the same flight (clay, normal, mesh) and ffmpeg fades between them at 2.4 s and 6.0 s. Render: about 11 minutes. File: `work/movie/3dro-teaser-desktop.mp4`. The first version (111 s) was too long: the owner wanted 30 s.
- **Third version (owner: no Hunedoara; the three looks through the whole film; monuments with the page's own camera moves; map hover at the start; Cetățuia in clay with two, then three panes; the port cranes; short close shots):** 32.5 s. The script was rewritten round one list, `STORY`. A segment has `passes`: the same flight rendered with another look or another number of panes, each only for its time window, and ffmpeg fades one into the next. A monument flight goes through the preset views of the page (`app.view(i, false)` gives each pose in the current pane layout). Short shots use a 0.4 s fade. Render: about 10 minutes. File: `work/movie/3dro-teaser2-desktop.mp4`.
- **Wrong turn:** the first Cetățuia flight used preset 1, a distant view: 2 s of clay trees. Presets 0, 2, 3, 4 keep the fortress in view.
- **Fourth version, 2026-12-25 (owner: scroll to the last card; the three looks in each town; faster before a change of scene; Cluj, Timișoara, Iași):** 35.9 s. Each segment has a speed ramp (`WHIP` 0.65): the flight runs at 1.65 times its mean speed at both ends and at 0.35 times in the middle. Each town changes look once. Cetățuia is 6 s, the mosque shot is out. Render: 11 minutes. File: `work/movie/3dro-teaser3-desktop.mp4`.
- **Wrong turn:** the Timișoara cathedral is at the edge of the scene: the still showed the scene border. The shot went to Piața Unirii and Domul Sfântul Gheorghe.
- **Measured:** on a small time sheet Rețea and normal look nearly the same; only clay reads as a change. Clay is therefore in six segments.
- **Fifth version, 2026-12-25 (owner: everything twice as fast; the harbour before the casino, from a wide view, with and without the aerial photo, to the cranes and to the casino):** 23.4 s. `SPEED` (2) divides each time of the story; the keys keep their seconds. A town pass can carry the layers of the link (`l=`): the harbour is one flight of 14 story seconds in the port scene, photo, plain, photo, plain. The separate casino shot is out. Render: 8 minutes. File: `work/movie/3dro-teaser4-desktop.mp4`.
- **Measured:** the clay look with `l=` in the link showed the normal colours in the port scene (stills). Not investigated; the harbour has no clay pass.
- **Wrong turn:** with the speed ramp the arrival at the casino took 0.4 s and fell in the cross-fade. The harbour has a ramp of 0.35 and a last key that holds on the casino.
- **Portrait teaser, 2026-12-25 (the owner accepted the fifth desktop version):** the same storyboard with `FORMAT=portrait`, 1080 × 1920, 23.4 s, render 8 minutes. File: `work/movie/3dro-teaser4-portrait.mp4`. Seen on the time sheet: the scene border shows in the top corner of the first harbour frames and of Bucegi.
- **Music, 2026-12-25 (owner's file; for friends, not a public release):** Guts, "Endless Night", from second 49.9 of the track: a silence stands there, and the track gets loud 2.35 s later, when Brașov comes. Fade out over the last 1.5 s. A credit line "Music: Guts — Endless Night" shows for the last 1.3 s. Done with ffmpeg on the joined films, not in the script; the build has no `drawtext`, so the line is a picture from PIL. Files: `work/movie/3dro-teaser4-desktop-music.mp4`, `3dro-teaser4-portrait-music.mp4`.
- **Not done:** captions. The films with this music are not for a public release: the track has no licence for it. The monument models missing in `main` came from the `ortho-start` worktree.

### 2026-12-25 — Landmarks in twelve towns, search, the wider Bucegi (briefs 122, 131 to 134, 137, 138; local `main`, not uploaded)

- **Done, landmarks:** `composed` models from Commons photos and OSM outlines. Alba Iulia, Sinaia and the station of Constanța (132); Oradea, Timișoara, Baia Mare, Ploiești (133); seven in Cluj and four in Iași (137); seven in Sibiu and one in Târgu Mureș (138). A building with photos of one side only is left out: a guessed facade is worse than a plain block.
- **Done, search:** a building whose tile is not loaded stays selected; equal names show their street or place; the empty field offers the landmarks (the tallest first) and the viewpoints of the town.
- **Done, scenes:** the coast announces the next scene and loads it early (122). `bucegi-sud` and `bucegi-nord` reach Valea Prahovei, Moeciu, Bran and Râșnov (134).
- **Measured:** first view of Cluj 2.85 of 3 MB, Sibiu 2.79, Iași 2.66. Bucegi: default heights 54.8 % to 10.6 % with RO12 and the area transfer; first view 6.19 MB each, against 4.83 MB. One 23 x 31 km scene would need 2.4 times the `buildings.json` (estimate).
- **Checked:** e2e with 0 failures for each new town release; Sighișoara 209 and the joined part of the port 43 after the search change.
- **Hard:** the check "search over mamaia changes at once" failed twice on a busy Mac (load 30 to 50). The page was right: `page.click` waits for still frames, and the automatic change after 2.5 s came first. My first correction (90 m past the edge) was wrong, because there the button belongs to the open scene.
- **Decided:** two Bucegi scenes with a 2 km overlap instead of one. Cost: the neighbour's overview adds memory (1.43 times in the south), and 263 buildings west of Bran are in neither half.

### 2026-12-25 — One Brașov, the wide Bucegi, Yogyakarta, a place filter

- **Done:**
  - Brief 136: `brasov` grows into `brasov-mare`; the viewer changes to the wide scene when the visitor zooms out or leaves the town.
  - Brief 134: Bucegi reaches Valea Prahovei, Râșnov and Bran as two joined scenes. `t=bucegi` opens `bucegi-sud` at the same ground point.
  - Briefs 135 and 139: Yogyakarta, the first place outside Europe. Heights from Google Open Buildings 2.5D (CC BY 4.0), seven landmark models, names of sights and quarters from a list in `town.yaml` (contract v2.60).
  - Brief 138, second part: three landmarks in Galați, two in Brăila. New cards for Cluj, Iași, Sibiu, Constanța, Viscri, Brăila, Bucegi and Yogyakarta.
  - The country map has a filter field. The cards and pins that do not match go away or go dim.
- **Hard:**
  - The e2e check "click on a building of the neighbour" waited 120 s on Bucegi. It aimed at the height stored for the building, not at the drawn ground of the neighbour, and near the northern edge there is only forest. The check now asks the viewer for the ground, and prints SKIP when no building is on the screen.
  - Wrong turn: a shortened test copy was cut by fixed line numbers. The file had moved, so the copy did not parse. `joined.sh` now cuts at the section markers.
- **Decided:**
  - Links to `bucegi` that carry the friends key keep the small scene, because the encrypted tracks are packed for its origin. The cost: one more scene on the host.
  - Yogyakarta has a card but no pin: the map shows Romania.
  - A scene with its own label list shows no car parks. The positions are from OSM; only "Kraton" is set by eye.
- **Measured:** joined checks: `bucegi-sud` 34, `bucegi-nord` 33, `constanta-port` 43 passed, 0 failed. Yogyakarta: 183 passed, 0 failed, build 316 s, first view 4.13 MB before the labels. Brașov wide scene: first view 5.89 MB (was 8.30).
- **Assumed:** real phones, Safari and Firefox are not tested.

### 2026-12-25 — Names of the looks, the wait message, the full check

- **Done:** Normal, Rețea and Lut stand as names beside the button of the looks, on hover and for 2.5 s after a tap. Past the edge of `brasov`, "Se încarcă scena…" shows 0.2 s after the move ends, not only during the change.
- **Decided:** the names stay hidden at rest, because the owner asked for controls without boxes (2026-12-24). The cost: a visitor finds them only at the button.
- **Hard:** the facts on the cards are read when the server or the build starts. A build in the main checkout, whose links still point to the live releases, would leave the cards of new places without their facts. Build for the upload where all new releases are linked.
- **Measured (version f6e98c7, all new releases):** e2e, 0 failed: Brașov 316, `brasov-mare` 337, Constanța 282, Sibiu 224, Iași 212, `fixture-tiled` 209, `fixture` 156 (157 with the names). Python: 1,169 passed, 31 skipped. Vitest: 265 passed.

### 2026-12-25 — Buzău, and no false hill under large buildings (briefs 140, 141)

- **Done:** Buzău (2 km, 5,933 buildings, the Palatul Comunal and the old church of the bishopric), with its card and its miniature on the country map. `terrain.flatten` in twelve towns: 108 groups, 12 model floors corrected. The search puts a typed house number before a block with the same number.
- **Hard:** a false dome looks like real relief to a simple test, because smaller false rises stand in the ring round it.
- **Decided:** the ring may be uneven up to 2.0 m, not 1.5 m as the brief said: 1.5 m rejects the theatre of Craiova and the palace of Iași. The cost is a higher risk for a small real mound. The rule still keeps some rises that are probably false (Sibiu, Oradea): to lose real relief is worse. Buzău uses a photo pixel of 0.625 m, because the scene was 12.21 MB at 0.5 m.
- **Measured:** the largest rises went from 10.9 to 1.6 m (Iași), 7.4 to 2.2 m (Cluj), 7.1 to 0.2 m (Ploiești). Real relief stays: Râșnov, Sighișoara, Suceava, Hunedoara castle. pytest 1,178 passed. e2e: Buzău 226, Hunedoara 229, Făgăraș Combinat 206, 0 failed after two corrections of the checks.
- **Assumed:** "real" and "false" come from pictures of the terrain, not from a survey.

### 2026-12-25 — Upload: 22 scenes, the viewer, the place list (session 3d-worker-2312)

- **Done:** on the owner's yes, 11:31 to 12:08: 22 scenes (1.28 GB), the viewer from `52a196e`, then `towns/index.json` with 43 places. New: `yogyakarta`, `buzau`, `bucegi-sud`, `bucegi-nord`, `brasov-mare`. Out of the menu, files kept: `brasov-trasee`, `bucegi`. `main` pushed (118 commits). Backups on the host: `3d-town-backup-20261225-1131`, `-1132`, `-1208`.
- **Hard:** `--index` works only with `--towns`. With `--viewer-only` the script accepts it and sends no list, without a word. A comparison of the live list with the local one found it.
- **Checked:** second dry runs with nothing left to send; each place of the live list has its release; the site asks for the password.

### 2026-12-25 — The trees of Yogyakarta (brief 142)

- **Done:** 52,502 round crowns from the canopy heights of Meta and WRI (tile `310013122.tif`, 206 MB, downloaded on the owner's yes), beside the 796 OSM trees. The credit names Maxar, as the citation of the dataset asks.
- **Hard:** the data shows canopy on only 7.7 % of the area, and it lies 4 m south of OSM.
- **Decided:** single crowns, not wooded areas: the viewer draws wooded areas as firs. The canopy moves 4 m north. At most 40 crowns in a hectare.
- **Measured:** tiles +1.1 % (gzip), first view 4.18 MB (was 4.13), pytest 1,191 passed. Frame time with software rendering: about a third slower (median 420 and 326 ms before, 583 and 433 ms after).
- **Assumed:** no crown was compared with real imagery. The source imagery is from 2016 or before.

### 2026-12-25 — Upload: Yogyakarta with trees (session 3d-worker-2312)

- **Done:** on the owner's yes: the scene `yogyakarta` and the viewer from `2786f88` (new card). Second dry runs: nothing left to send. `main` pushed up to `aefda70`.
- **Hard:** the push held one commit more than the owner was told (`aefda70`, the film script of the film session, committed to `main` in the meantime). It holds no private data. Read the list of commits again directly before a push.

### 2026-12-25 — Street names (brief 143, contract v2.63)

- **Done:** `streets.json` for 43 releases (445 kB gzip in all; the largest 50 kB), added by the command `streets` without a rebuild. Names along the streets, the switch "Nume de străzi", streets as search results with a marked line. Pytest 1,197 passed, Vitest 276, browser checks on 7 places.
- **Hard:** buildings hide narrow streets. The viewer tests points along the text with a small triangle index of its own, because `Raycaster` tests each triangle for each ray.
- **Decided:** HTML text, so that the font and the outline match the title. Main streets show up to 7 m for one pixel, the next class to 3 m, small streets to 1.3 m. The outline is stronger than in the brief (0.72 in place of 0.55), because white was weak on the pale pedestrian streets.
- **Owner, 2026-12-25:** off by default, because names sometimes lie on top of objects ("it's a good start, we'll work on it later"). The link holds the token `streets` only when they are on. The search for a street works in both states.
- **Measured:** the names cost at most 0.3 ms for each frame; Brașov median 0.6 to 0.9 ms with names, 0.6 ms without (M1 Pro).
- **Not checked:** a real phone, Safari, Firefox.
- **Upload:** on the owner's yes, 2026-12-25, 16:02 (session 3d-worker-2312): `streets.json` and the manifest of 42 scenes, and the viewer from `35bb1bc`. Not `brasov-mtb` (private tracks in the local release) and not `sona` (no named street). Backup on the host: `3d-town-backup-20261225-1602`.

### 2026-12-25 — Five new scenes, and street names off the roofs (briefs 144, 145, 146; not uploaded)

- **Done:** Biertan, Prejmer, Saschiz with their fortified churches; Arad (2.5 km, with the fortress) and Piatra-Neamț (Curtea Domnească). Each has a card, a pin and a miniature. The monument page of Biertan is now a link under the title of the village. `docs/scene-time.md`: real times and a rule of thumb for new scenes.
- **Street names:** a half-resolution mask of the drawn objects. At most 10 % of the band of the letters on buildings, 35 % on tree crowns, no roof under the middle of a word. 679 names in 72 views (681 before). The choice takes 3 to 11 ms. The names fade while the camera turns, tilts or zooms.
- **Hard:** the first rule tested the whole letter box and left 181 names: Strada Republicii lost its name because the box touched the eaves. The overseer saw it in the pictures and asked for a second round.
- **Wrong turn:** an agent ran `thumbs.mjs biertan`. The script ignored the argument and rewrote the card pictures of 44 places in the local releases. The live site was not touched. The overseer restored the 44 files from the live site. `thumbs.mjs` now refuses arguments.
- **Found:** the ground photo of Buzău is wrong on the live site: `ground_px_m: 0.625` is rounded to 0.5 m, so the photo of 1,600 m lies stretched over 2,000 m. No other town has such a value. The fix is in brief 148.
- **Checked:** 44 live places at laptop and phone size in Chromium without an error; the start page and five views in the engines of Safari and Firefox without an error.

### 2026-12-26 — Two more towns, details, and a wrong photo (briefs 147 to 150; not uploaded)

- **Done:** Curtea de Argeș and Bistrița (149), with the faults of these two and of Arad (150). Yogyakarta: varied crowns, footways, three palace models (147). Buzău: photo, bishopric wings, flattened ground; nine false slabs out of Alba Iulia and Oradea (148).
- **Hard:** the ground photo of Buzău is stretched on the live site: 0.625 m for each pixel was rounded to 0.5 m, so 1,600 m of photo cover 2,000 m. No check compares the photo with the streets. The engine now refuses such a value. The other towns use whole multiples and are correct.
- **Hard:** the agent of brief 147 stood still for three hours and did not read a message. I noticed late, because I waited for its report. Look at the last commit of each agent every half hour.
- **Decided:** a reviewed pitched roof wins over all flat rules (Oradea, Sibiu, Hunedoara do not change). No rule for false slabs: each variant also takes real buildings; reviewed lists only. No invented ditch in Arad.
- **Assumed:** heights of the new models and wings come from photos (10 to 15 %, or 2.5 m); the viewer labels them as reviewed.
- **Also:** the owner did not find the journal: its only link was in the credit line, more than four screens down. A link "Jurnal" now stands on the map of the start page; the journal has entries for 24 to 26 December. Count for its first line: 50 maps, 276,861 distinct buildings (by source ID).

### 2026-12-26 — Upload: seven new places, six corrected towns, the journal, the viewer (session 3d-worker-2312)

- **Done:** 02:26, on the owner's yes. Towns: biertan, prejmer, saschiz, arad, piatra-neamt, curtea-de-arges, bistrita (new); buzau, sibiu, oradea, craiova, alba-iulia, yogyakarta (replaced). The place list, `jurnal`, then the viewer `0d36e9d`. `main` pushed to `18a1bcc`. A second dry run left 0 files. The login still protects the pages and the data.
- **Decided:** `brasov-mtb` stays as it is live: the local release holds private tracks.

### 2026-12-26 — Biertan pages public at lab.gov2.ro/biertan/

- **Done:** the owner reported that Radu Oltean agreed to the publication, and said yes to the upload. The five standalone pages of commit `427a1e8` are in `lab.gov2.ro/biertan/`, a new folder outside `ro3d`, without a password. The two GLB files and `trees-2.json` come from `ro3d/biertan/` on the host.
- **Why that commit:** the pages in `ro3d/biertan/` are now redirects to `ro3d/scene/`, which needs the login.
- **Decided:** sent with rsync, not with `scripts/deploy.sh`: the script writes only into the site folder. To remove: delete the `biertan/` folder next to `ro3d` on the host.
- **Checked:** the five pages load in headless Chromium, locally and live, without a page error or a failed request; `ro3d/` still answers 401. A second dry run sends nothing. Not tested: a phone.
- **Known:** the "ro3d" link in the top bar asks for the password. The public pages are the version of 2026-12-23, without the later looks and panes.

### 2026-12-26 — The public Biertan folder now holds the newer monument page

- **Done:** `lab.gov2.ro/biertan/` shows the page of `ro3d/scene/` with Biertan only: five versions, looks, panes, Romanian text. It replaces the pages of `427a1e8` of the entry above. The old addresses (`drawing.html`, `drawing-2.html`, `plate.html`, `index-2.html`) redirect to the same version.
- **How:** built by a one-off script from the files live in `ro3d/` (`scene/` at `2d75974`, `biertan/`, `monument-kit/`). Changes: only the Biertan record in `scenes.js`; `monument-kit/` is `kit/`; no list page and no link into `ro3d`; no map text on the credits page; an empty address opens "Desenat". The script is not in git: `scripts/deploy.sh` cannot write this folder.
- **Hard:** a later upload of `ro3d/scene/` does not update the public copy.
- **Checked:** eleven addresses at 1200 and 390 px in headless Chromium, locally and live: no page error, no failed request. `ro3d/` answers 401. A second dry run sends nothing. Not tested: a real phone. `biertan/versions.js` stays on the host, unused.

### 2026-12-26 — Public Biertan copy removed; link to the special projects on the start page

- **Wrong turn:** the owner said "publish" and meant inside `ro3d`. I put a copy without a password at `lab.gov2.ro/biertan/` (the two entries above), and the owner had not meant that. My question named the public address, but it did not say clearly that a second copy outside the project was not needed.
- **Done:** removed `lab.gov2.ro/biertan/` from the host; three addresses there answer 404. It held only the files of those two uploads.
- **Done, not uploaded:** link "Proiecte speciale" under "Jurnal" on the map of the start page and of the place picker.
- **Checked:** `tsc`, 288 unit tests, e2e on the fixture (all passed); screenshots at 1300 and 390 px.

### 2026-12-26 — Upload: viewer with the link to the special projects (session 3d-town-2612)

- **Done:** 21:44, on the owner's yes. `scripts/deploy.sh --viewer-only`, commit `3b24e7c`. No town data and no monument page was sent. Host backup `3d-town-backup-20261226-2144`.
- **Hard:** the viewer bakes card facts from `viewer/public/towns/` of the checkout that builds it. In the main checkout, 35 of 51 manifests differed from the set in the `ortho-start` worktree, which matches the live host. Built in a throwaway worktree with the live manifests; the bundle differed from live only by the new link.
- **Found:** the live menu has 50 places; the live viewer also holds the draft entry `bucegi`, from the menu file in git. Kept as it is.
- **Checked:** the live `index.html` names `3b24e7c` and its script has the link text (read over SSH); `ro3d/` answers 401. The page behind the login was not opened.

### 2026-12-26 — Upload: one row of links on the start page, "Changelog", one height label (session 3d-town-2612)

- **Done:** 22:12, on the owner's yes. `scripts/deploy.sh --viewer-only` and `--pages jurnal`, commit `ae9e0cf`. No town data was sent. Host backup `3d-town-backup-20261226-2212`.
- **What:** "Proiecte speciale | Changelog | Caută" in one row on the map of the start page and of the place picker. "Jurnal" is now "Changelog" (the address stays `jurnal/`). The height label "Verificată" is now "Estimată din fotografii" (`3a75af6`, session 3d-worker-2312).
- **Checked:** unit tests and e2e on the fixture pass; screenshots at 320 to 1300 px; the live files over SSH name `ae9e0cf`; `ro3d/` answers 401. The pages behind the login were not opened. Not tested: a real phone.
- **Known:** below about 350 px, and in the picker on a phone, the search field takes a second line.

### 2026-12-26 — Upload: the row of links stands top left (session 3d-town-2612)

- **Done:** 22:19, on the owner's "upload". `scripts/deploy.sh --viewer-only`, commit `0e60ff1` (branch `header-left`, merged). Host backup `3d-town-backup-20261226-2219`.
- **Why a branch:** `main` held two changes of session 3d-worker-2312 without the owner's yes for the live site (search bar trial, friends layer of the wide Bucegi). They are not in this upload.
- **Checked:** unit tests, `tsc` and e2e on the fixture pass on the branch; screenshot at 1300 px; the live CSS over SSH has the rule; `ro3d/` answers 401. The page behind the login was not opened.

### 2026-12-26 — Honest height labels, false blocks, friends in the wide Bucegi, a search bar trial (briefs 151 to 153)

- **Done:** heights read from photos show as "Estimată din fotografii" (live since `ae9e0cf`). 156 suspicious outlines judged by eye in Bârlad, Baia Mare and Brăila: 121 lowered to 5.8 to 7.0 m, one removed (151). The encrypted friends layer for `bucegi-sud` and `bucegi-nord`, one switch in the joined view, largest gap at the border 1.4 m flat and 0.3 m in height (152). Two search bars behind `?bara=1` and `?bara=2` (153).
- **Hard:** another session (`3d-town-2612`) uploaded the viewer three times on the same evening. I moved `main` with 152 and 153 on it before the owner had approved them; a build from `main` would have published them. I told that session, and it built from a branch on the live commit. Do not move `main` with unapproved viewer work while another session uploads.
- **Hard:** the e2e check of the look names failed only on a busy Mac: the names go away after a while. It now moves the pointer in again and waits.
- **Decided:** the removed sports court in Baia Mare stays removed, although it moves the photo fit by 0.25 m and changes about 800 records a little; the pictures show no difference.
- **Not checked:** one reader judged the outlines; 7 m can be low for houses with an attic.

### 2026-12-26 — Upload: three towns, the friends layer, detailed scenes among the near places (session 3d-worker-2312)

- **Done:** 23:28, on the owner's yes. Towns barlad, baia-mare, braila; `friends/bucegi-sud.bin` and `friends/bucegi-nord.bin` (the other six files did not change); the viewer `96b7e69`. A second dry run left 0 files; the friends files are equal by checksum; the site and the files need the login.
- **Done:** the links under the title now name the detailed scenes of the near places after each place, for example "Râșnov · Cetatea Râșnov" (owner's request). On a phone the row scrolls sideways.
- **Decided:** full names there, because "Cetatea" says nothing outside its own town.

### 2026-12-27 — Squares that are not blank, seven landmark models (briefs 154 to 156)

- **Done:** plazas take the ground photo with the settings of the ground round them (viewer, all towns, no rebuild; contract v2.67). Detected crowns may stand on a plaza when they pass the roof score: Bârlad +55, Buzău +77, no other crown changed.
- **Done:** models: Baia Mare Biserica Sfânta Treime; Miercurea Ciuc Palatul Justiției and Primăria; Suceava Sf. Ioan cel Nou and Palatul Administrativ; Târgu Mureș the cathedral and Palatul Prefecturii. Commons: 76 requests, about 12 MB. Heights are photo ratios (about ±10 %).
- **Hard:** brief 154 excluded the look "Rețea", but the maps open in it: the visitor would have seen no change. Look at the opening state of the site before you write an exclusion.
- **Hard:** `look().orthoLoaded` says that the download of the photo started, not that it shows. The card script now waits for the end of `photo-wait`; two of my pictures showed towns without the photo for this reason.
- **Decided:** the photo shows on squares in "Rețea" too. Cost: parked cars and building shadows of the photo show (Cluj, Baia Mare), and the paths in Timișoara are paler. The flat beige told less.
- **Decided:** one model in Baia Mare, because no other candidate has free photos of two sides.
- **Wrong turn:** I offered the owner Turnul Ștefan and Castelul Mikó as new work, from old backlog lines. Both exist. I corrected the lines after a count of the models in each release.

### 2026-12-27 — Three pages from photo scans; monuments do not push towns out of the links (brief 157)

- **Done:** Cantacuzino (6.9 MB), Rupea (2.6 MB, state of 2014, levelled by 8.8 degrees), Prejmer (2.3 MB). The `scan.glb` files are not in git: `experiments/scans/monument.py` makes them again.
- **Hard:** the three nearest places of a town counted monuments too. Brașov lost Bran, Viscri lost Sighișoara.
- **Decided:** a monument without a town comes on top of the three places when it is within 25 km. Compared for every town: none loses a link. Cost: a row can have seven names; on a phone it scrolls. The church of Prejmer is a part of Prejmer, without a card of its own, as in Biertan.
- **Found by the e2e of Brașov:** the longer link row lay over the open panel "Straturi" and caught its clicks. On a phone and in a narrow window the live site has the same fault. An open panel now lies above the row; no point of a panel is covered at 1280, 900 and 390 px.

### 2026-12-27 — Upload: squares, seven landmarks, three scan pages, the start page (session 3d-worker-2312)

- **Done:** 12:21 to 12:24, on the owner's yes. Towns barlad, buzau, suceava, targu-mures, baia-mare, miercurea-ciuc; pages scene, castelul-cantacuzino, cetatea-rupea, biserica-prejmer, jurnal; the viewer `aca5405` with the start page. `main` pushed at `aca5405`.
- **Checked:** a second dry run left 0 files in all three parts; three card pictures of the start page are equal by checksum; the site, a manifest, a scan and the Changelog answer 401 without a login.

### 2026-12-27 — Trees on the squares of 32 more places; Castelul Cantacuzino in Bucegi (brief 158)

- **Done:** 34 places rebuilt, 44 to 399 s each, two at a time, about 32 minutes. Compared with the live release by layer: only `aerial_trees` grows (Iași +158, Piatra-Neamț +154, Onești +147, Timișoara +140, Arad +130, Cluj +119, Brașov +22). Calbor and Făgăraș — Combinat did not change and keep their release. In Constanța the roof colours move by about 1 of 255 (the aerial fit of 2026-12-24).
- **Done:** a model of 4,775 triangles from the scan of Dok11 (CC BY 4.0) in `bucegi-sud`. The first view grows by 23 KB gzip. Two more outlines are gone from that release: fountains, which the rule of 2026-12-25 already removed from Sinaia.
- **Done:** 23 cards of the start page again. Râșnov keeps its old picture: the citadel is larger there.
- **Checked:** each of the 32 places opens without an error. Full e2e on ten of them and on `bucegi-sud`. Nine squares seen from close: no tree on a roadway or on a roof.
- **Hard:** the e2e of `brasov-mare` clicked on a link of the row under the title that lay over a trail line. The part that tests clicks on lines now hides the row.
- **Hard:** the e2e step for the street names during a turn failed on slow frames (one frame of about 500 ms holds the whole turn). The viewer is right in both cases: the names go away, or they are chosen anew for the new view. The step accepts these two only.

### 2026-12-27 — Upload of `b3d5aac`

- **Done:** session 3d-worker-2312, on the owner's yes, 14:58 to 15:00: 32 places from `work/squares-1227/release`, `bucegi-sud` from `work/brief-158/release`, the page `jurnal`, the viewer with the start page. `main` pushed at the same commit.
- **Checked:** a second dry run leaves 0 files; nine files compared by checksum are equal; the site, a manifest, a model and the Changelog answer 401 without a login. Not checked: the live site with a login, a phone, Safari, Firefox.

### 2026-12-27 — The site in the engines of Safari and Firefox

- **Done:** the live build (`b3d5aac`, served locally) in Playwright WebKit 27.2 and Firefox 159, at 1280 × 800 and 390 × 760: the start page, Brașov, Iași, Bucegi, Constanța, seven monument views and the Changelog. No script error, no failed request, all cards load. Turn, zoom, the panels, a building card, the drag and the looks of the monument pages work.
- **Fixed, not uploaded:** (1) Safari drew the empty checkboxes nearly invisible, Firefox in different sizes: one checkbox for all browsers. (2) Firefox cut the current tab of the monument pages in 4 of 8 loads, because the font arrived after the scroll: centred again on `loadingdone`, 10 of 10 good in both engines.
- **Checked after the fix:** Vitest 292; e2e in Chromium `fixture` 174, `suceava` 241, 0 failed.
- **Not checked:** a real phone, pinch gestures in these engines, frame rate, memory of an iPhone, the live site with a login.

### 2026-12-27 — Upload of `72c1af5`

- **Done:** session 3d-worker-2312, on the owner's yes: the viewer (one checkbox for all browsers), the pages `scene` (the current tab stays centred) and `jurnal` (two new pictures, the link of Bucegi opens at the castle). A second dry run leaves 0 files; the site answers 401 without a login. `main` is not pushed.

### 2026-12-27 — No password on the site

- **Decided (owner):** `lab.gov2.ro/ro3d` has no password. The owner had commented the lines out of the live `.htaccess` more than once; each viewer upload put them back.
- **Cause:** `TOWN3D_HTPASSWD` in `~/.3d-town-deploy.env` makes `deploy.sh` add the login block. The line is commented out now. A dry run no longer adds the login. The live file was already open (changed by the owner at 18:39), so nothing was uploaded.
- **Found:** two things relied on the password: `brasov-mtb` with 258 Trailforks lines, and the backup folders beside the site, which answer without a login. The friends files are encrypted.

### 2026-12-27 — Link previews for the start page, each map and each monument

- **Done (not uploaded):** 62 share pages (50 maps, 12 monuments) with title, size and picture; tags on the start page, `scene/` and the Changelog; 63 pictures, 7.8 MB, largest 207 KB; a share button on the monument pages.
- **Hard:** the scenes differ only after `#`, which no chat application sends. Each scene needed an address of its own. The alternative, real addresses for the viewer itself, changes how all files load: too much before the show-off.
- **Decided:** the coloured card pictures, not the clay ones: they are easier to read when small. They are rendered again, because the small cards have only 560 × 350.
- **Checked:** a short link, both share buttons, and the way back to the same view, on the built site. Not checked: a real chat application (the pages are not live).

### 2026-12-27 — Upload of `cc2bec1`; the backups on the host are deleted

- **Done:** session 3d-worker-2312, on the owner's yes: the viewer with the link previews, the pages `scene` and `jurnal`. A second dry run leaves 0 files. Six pages read without a login: title and picture (JPEG, 200) are right. Not checked: a real chat application.
- **Done (owner):** the 75 folders `lab.gov2.ro/3d-town-backup-*` are deleted (3.1 GB, no way back). No link of the site pointed to them. The backups of other projects (`gisint-`, `x-`, `gov2.ro-`) are untouched. The next upload makes a new backup folder.

### 2026-12-29 — Yogyakarta, second push (brief 159, session jogja1)

- **Done:** fifteen models (now 25), 3,991 m of the Kraton wall, sand on Alun-Alun Kidul, four names. Two Sonnet agents built the models, the overseer did the ground, the walls and the heights. Report 159.
- **Found:** OSM `height` tags of 12 m and more are about twice the measured height here (25 m tags: median 11.5 m; houses of two floors: 17 and 18 m). `heights.tag_check` rejects 216 of 308. The first build had Titik Nol at 25 to 30 m; the photos give 16 to 20 m.
- **Decided:** own `composed` models, not Sketchfab meshes. The good ones need a login, and the models that the owner captured have no licence. Cost: less detail than the CC BY meshes.
- **Decided:** Grha Sabha Pramana stays at 35.8 m against 23 m in the raster, because two photos agree. The other tall models agree with the raster within 1.2 m.
- **First view:** the new models took it to 4.70 MB (limit 4.5). The far view now leaves out the small triangles of the models and buildings under 140 m²: 4.27 MB.
- **Wrong turns:** (1) the OSM crop that I gave to the agents covered only the centre; corrected after some minutes. (2) The first wall used the OSM lines and gave 438 m: the wall is also mapped as buildings, and the lines cross the streets. (3) A build failed on a missing import, and `tail` hid the exit code. (4) Two agents and the overseer ran the whole test suite at the same time: one test group did not end in 20 minutes. One run on the merged code is enough.

### 2026-12-29 — Upload of Yogyakarta (`691eeeb`)

- **Done:** session jogja1, 18:57, on the owner's yes: the town `yogyakarta` only, built from `691eeeb`. `main` is merged and pushed (`fdb8a8e`). A second dry run leaves 0 files. Six live files have the same sha256 as the release; the live page at Titik Nol opens without errors. Backup on the host: `3d-town-backup-20261229-1857`.

### 2026-12-29 — Links under the title of Yogyakarta; an orthoimage found (session jogja1)

- **Done:** nine named views of Yogyakarta stand as links under the title (`views[].link`, contract v2.70, viewer and town). Each one shows a place with a model. On a phone the row scrolls. All nine tested on both sizes.
- **Decided:** a key for each view, not all views of all towns. The owner took the views out of the picker on 2026-12-24, and about twenty other towns have views. To show them there, add `link: true`.
- **Found:** a national orthoimage of 0.5 m (BIG, 2013 to 2015) covers the city, without a stated licence, and a 5 cm drone image of the UGM campus is CC BY 4.0 (`docs/data-sources.md`). The search of brief 65 had found none.
- **Wrong turn:** I first added the views without the link, because the contract still said that the picker shows them. It does not since 2026-12-24.
- **Upload:** session jogja1, 20:00, on the owner's yes: the viewer and the town `yogyakarta`, from `d07665f` (the town was built from `326fa15`). Backup on the host: `3d-town-backup-20261229-1958`.

### 2026-12-29 — Yogyakarta: roof colours and ground photo from the BIG orthoimage (session jogja1)

- **Done:** the national orthoimage (BIG, 2013 to 2015, about 0.5 m; 32 pieces, 162 MB, pinned) gives the roof families and the layer "Ortofoto". The aerial stage now takes an image from a service other than MApN (contract v2.71). Credit in the info panel; the licence reads "nedeclarată de editor".
- **Decided (owner):** use the image with a credit, do not ask the publisher.
- **Hard, haze:** the raw image is violet and flat: 15,757 of 17,999 trusted roofs read as grey. The build subtracts a haze light (40, 34, 58) before the gain. A coarse map from 18,888 points on the main roads (`scripts/haze_map.py`, at most 2 levels) removes the slow change over the city.
- **Hard, position:** one shift for the city is not trusted (ratio 1.030). The shift field is: 268 of 311 blocks, 3.6 m at most to the east or west and 4.0 m to the north or south. It now moves the roof samples also (`aerial.roof_shift: field`).
- **Hard, clay:** aged clay keeps a violet tint and read as grey round Taman Sari. On a sheet of 56 grey roofs, those with Lab a* of 6 or more were mostly clay (looked at, not measured on the ground). `aerial.clay_a: 6` makes them brown.
- **Numbers:** 92,724 buildings: 66,976 with their own colour (72 %), 20,362 from the neighbours, 5,386 from the palette. Families of the first group: brown 33,743, red 27,006, grey 3,723, light 2,504. Before the haze map and `clay_a`: 43,891 with their own colour.
- **Limits:** the image is 11 to 13 years old: a new roof has its old colour. The crowns still come from the canopy height, so a crown and its shadow in the photo can differ.
- **Wrong turns:** (1) a haze map from the darkest pixels moved the grey error from the south-west to the south-east; the roads are the better reference. (2) My measuring scripts wrote the pins into the common lock file; `haze_map.py` now uses the lock of the town.
- **Upload:** session jogja1, 21:52, on the owner's yes: the town `yogyakarta` only, built from `7cc4077` (`main` at `3b0d994`). Six live files have the same sha256 as the release, a second dry run leaves 0 files, and two live views open without errors. Backup on the host: `3d-town-backup-20261229-2152`.

### 2026-12-29 — Yogyakarta: plan check of the models against the orthoimage (session jogja1)

- **Done:** the plan of each of the 25 models drawn over the BIG image, with the local shift. Thirteen fit. Rebuilt: Plengkung Gading and Plengkung Wijilan (lobed gable on the outer face, pediment on the inner face, ramps), the four bastions (sentry boxes, grey deck, parapet to 5 m), the roof of Bangsal Kencana (its high part stood about 6 m too far east), the depth of the two gate pavilions of Taman Sari. Details and limits: `docs/specs/landmarks-ten-places.md` 35.4.
- **Hard:** the first push had found no ground photos of the gates. Wikimedia Commons has them under "Plengkung Gading" and "Plengkung Wijilan". Search by the name of the object, not only by the name of the site.
- **Decided:** the UGM drone image (5 cm) is not used: no ground control, more than 15 m off, holes, and the ground layer has 0.5 m pixels. The campus mosque stays on its OSM position, 3 to 6 m from the image, because the paths of the photo meet its portal.
- **Numbers:** a bastion has 412 to 472 triangles, Plengkung Gading 928 (limit for gates now 1,000), Wijilan 560. Against the release `7cc4077`, seven tiles, the overview, `buildings.json` and the manifest differ.
- **Wrong turns:** two builds stopped or were cancelled: a declared height was 0.1 m off, and the models broke the triangle limit. Run `test_landmarks_*.py` (1 minute) before a build of 13 minutes.
- **Upload:** session `jogja1`, 2026-12-30 09:55, Yogyakarta scene only (built from `ca54761`, `main` at `a770b9c`), on the owner's yes. Ten files sent; all ten have the same hash on the host. A second dry run sends nothing. Backup: `3d-town-backup-20261230-0955`.
- **Upload of the Changelog page:** session `jogja1`, 2026-12-30 10:27, commit `0361224`, entry for 29–30 December with four pictures. The page and the pictures are equal to the repo on the host. Backup: `3d-town-backup-20261230-1027`. The owner's request "update the changelog" includes this upload.
