# Opus review three — Sighișoara, the scan corrections, nine towns (2026-12-15)

Brief: `docs/briefs/25-review-three.md`. Read-only on code. Temp files and my screenshots: `/Volumes/geana/NAS-devbox/3d-cities/work/review-25/` (`shots/`, `m-*.png` contact sheets, `walls.py`, `sim_sheet.py`, `sheet-as-scene.csv`).

## Scope and how I checked

- Code state: `main` at `16a761b` when I started. **`main` moved during the review:** brief 22 merged at 01:46 (`ac3bd38`, `16e0364`) and `fc77252` followed. The Brașov and Sighișoara releases were rewritten at 01:46. Brief 22 was not in my scope. I read only its wall diff (`walls.centreline`, per-way wall values), because it touches question 1. Some of my screenshots predate brief 22, some follow it.
- Ran: `pytest` on `test_landmarks.py`, `test_landmarks_sighisoara.py`, `test_heights.py`, `test_roofs.py` (before brief 22: `304 passed, 29 skipped`; after: `312 passed, 30 skipped`); viewer unit tests (`37 passed`); the sheet fit with a simulated filled sheet; sha256 of all 26 pinned files; a scan of the nine OSM crops for `barrier=city_wall` with a building tag; GLB node lists; 12 new screenshots of the current releases (headless Chromium, `review-25/shots.mjs`).
- Not run: the source-dependent pipeline tests (`test_release.py`, `test_tiled.py` build tests, `test_terrain.py` window test), e2e, any build.
- Looked at (Read tool): all 20 bearing shots of the five towns, their `far`, `coast`, `port`, `overlay`, `stmichael`, `cathedral`, `river`, `theatre` shots; 8 Sighișoara shots of brief 18; 4 shots of brief 20; my 12 shots.
- No Commons or Wikipedia page fetched. Landmark judgements below are impressions from the spec text and the screenshots.

## Count

1 high, 5 medium, 9 low.

## Findings

### High

**H1 — High — `scripts/fit_calibration.py:13-15, 47`, `docs/calibration/README.md`, `brasov-floor-counts.csv`: the sheet cannot tell a roof from a height error, and it will say "EUBUCCO too high" even if our heights are right.**
- What: EUBUCCO `height` is the ridge (`CLAUDE.md`, decision "Height priority"). Our scene puts the eave of each sheet building far below that: for the 40 sheet buildings the scene roof rise (`height_m − eave_m` in `buildings.json`) has a median of 5.6 m (p25 4.1, p75 6.6; old town 5.9, Șchei 5.6, new centre 5.6; no flat roof among them). The script converts counted floors with `ROOF_M` 1.5 m (3.0 m with an attic). The sheet records no roof height and no roof shape.
- Verified (ran, `review-25/sim_sheet.py`): I filled the sheet with exactly the floors that our own scene implies (`floors = round(eave_m / 3)`, no attic, no tall ground floor). The script reports `our_minus_observed` median **+3.85 m** and advises a **linear rule with slope 0.53** (leave-one-out 0.88 m against 3.85 m). With every attic set to `yes` it still reports +2.35 m. So a correct model fails the test by 2.4 to 3.9 m, and the advice is "lower and compress": the claim that was withdrawn.
- Also: 3.0 m per storey is a block value; old-town storeys are higher (assumed 3.3 to 4 m). The ground-floor extra of 1.5 m covers only part of that.
- Fix (before the walk, 30 minutes): add a column `roof_rise_floors` (the roof height in storeys of the facade: 0, 0.5, 1, 1.5, 2) or `roof_type` (flat / low / steep / very steep), and ask for one photo of each facade. In the script, compare the counted floors with our `eave_m` (wall top) and the roof column with `height_m − eave_m`, and report both; never advise a rule from the total height alone.

### Medium

**M1 — Medium — `docs/activity-log.md` ("Finding to keep", brief 21), report 21 "Plain conclusion" 2: "compressed, not shifted" is mostly an artefact of one floor-to-metre conversion.**
- What: the "compression" is the residual against `3 m × levels + 3 m` for all building types. One-level and two-level houses have high storeys and steep roofs; 8 to 11 level blocks have 2.6 to 2.8 m storeys and flat roofs. Then the pattern "high for 1 to 2 levels, low for 8 to 11" follows without any EUBUCCO error.
- Verified (ran on `docs/evidence/floor-count-check.json`, `by_levels`): with an assumed type-aware conversion (≤3 levels: 3.3 m per storey + 4 m roof; ≥8 levels: 2.75 m + 1 m; between: 3.0 m + 2 m), the EUBUCCO median minus the conversion is within −2.2 … +2.9 m for every level class in Brașov (n ≥ 38 each) and −0.6 … +2.0 m in Sibiu. No trend with levels. Oradea 7 to 10 levels stays −4 to −8 m (weak, mass-edited tags). The conversion values are my assumptions; the point is that the reading depends on them.
- Also verified: the 12 Brașov buildings with both a `height` tag and an EUBUCCO estimate give EUBUCCO minus tag −2.5 m median (n 12, `vs_osm_height_tag`). Too few to use, but it points the other way from "too high".
- What holds: withdrawing "too high" is right; "no rule" is right; the area dependence (rank 0.53 / 0.80 / 0.95) is real; the floor test is circular for tagged buildings.
- Fix: reword the log line to: "No shift and no compression are shown in Brașov and Sibiu beyond what the floor-to-metre conversion explains. Oradea tall blocks read low (weak tags). Untagged buildings are untested; the field sheet tests them."

**M2 — Medium — `pipeline/pipeline/roofs.py:92` (`_classify`) and `:421` (`_fit`): tall untagged buildings get pitched roofs 9 to 13 m high.**
- What: a building is flat only by type, by a `building:levels` tag ≥ 5 or by area > 1,500 m². An untagged block with an EUBUCCO height of 25 m gets a skeleton roof, and `r_max = min(0.5 h, h − 2.5)` lets that roof rise to half the height.
- Verified (ran on the releases): buildings ≥ 18 m with a skeleton roof: Cluj 147 (median rise 9.6 m, max 12.6), Ploiești 143 (9.1, max 13.4), Oradea 69 (9.5, max 13.2), Iași 21, Brașov 12. Seen in the Ploiești and Cluj bearing shots: blocks as tall red hip roofs. Report 23 did not list it.
- Fix: treat an untagged building with `height_m` ≥ 15 m (the 5-level rule in metres) as flat, or cap the roof rise at about 6 m. Rebuild and compare Cluj and Ploiești shots.

**M3 — Medium — `pipeline/pipeline/fetch.py:30-36, 50-85, 110-150`: the shared registry has a lost-update race, and each build copies the whole volume registry into the branch.**
- What: `ensure` reads `SOURCES.json`, hashes the file (seconds for the 335 MB PBF), then writes the whole registry. A pin that another process adds in that window is lost. `_save` writes the volume registry into `pipeline/sources.lock.json` of the branch that builds, so a branch picks up other agents' pins. Writes are not atomic (the GEDTM window and the osmium crop are written in place; a parallel reader can see a partial file).
- Verified (ran): today the lock is identical to `SOURCES.json` (26 entries), and all 26 files on the volume match their sha256 and size. The race is inferred from the code, not observed.
- Fix: see question 7.

**M4 — Medium — `docs/briefs/24-engine-sea-rail-bridges.md` rule 3: the bridge rule is wrong for overpasses and fragile on 30 m terrain.**
- What: "a deck from the terrain height at one end to the terrain height at the other end, straight" puts every road-over-road or road-over-rail bridge at ground level: no clearance. The approach ramps are not in a DTM, so both ends sit at grade. "At least 1.5 m above the water or ground at mid-span" contradicts "straight". Over rivers, a 30 m cell at the abutment mixes bank and water, so the ends can sag. The draped road under the deck is not removed (roads are one merged surface, `build.py:227`).
- Verified: read. The overpass case is inferred from how the DTM and OSM bridge ways work.
- Fix: deck height = max(end terrain heights, ground under the deck + clearance), clearance 1.5 m over water and 5 m over a road or rail (from `layer`); ramps on the approach ways if a step shows; subtract the deck footprint from the road and plaza surfaces. Details under question 6.

**M5 — Medium — `docs/briefs/24-engine-sea-rail-bridges.md`: eight rules in one Sonnet run, with an id change in the middle.**
- What: rule 4 (one record for a parent with parts) changes `fid` values and `buildings.json` in Brașov, Sibiu and others, and interacts with landmark `suppress` lists. It sits in the same run as sea, rails, bridges, towers and outline squaring. Two earlier agents died mid-brief (brief 20). A late failure in rule 4 blocks the merge of everything else.
- Verified: read.
- Fix: split. Run rules 7 and 8 first (small), rule 4 as its own brief with a check of every landmark key and the calibration sheet ids, then rule 1. Rails, bridges, towers and squaring after that. Add M2 (roof cap) ahead of rails.

### Low

**L1 — Low — `pipeline/pipeline/features.py:150-153` (brief 20): the wall-polygon rule has no "thin" test, though the contract (v2.4) says "a thin closed polygon".**
- What: any closed way or polygon relation with `barrier=city_wall` and any `building` value (also `building=no`) becomes a wall along its outline, and leaves the building list. A gate tower or bastion mapped this way would become a hollow wall ring, and a landmark keyed to it would find no outline. In a schema-1 town, or a town without `walls:` in `town.yaml`, the polygon disappears (walls are built only for tiled scenes, `build.py:243-248`). Brief 22's `walls.centreline` (≤ 4 m mean width) collapses thin rings, but a wide polygon still becomes a ring.
- Verified (ran, `review-25/walls.py`): in the nine crops only one object matches, Sighișoara way/264049593 (212.5 m², mean width 1.7 m). Safe for today's data.
- Fix: apply the rule only when `2 × area / perimeter` ≤ 4 m (the brief 22 measure); otherwise keep the building. Add a test.

**L2 — Low — `pipeline/pipeline/scene.py:222-223`: schema 1 ignores the unlit layer.**
- What: `build_scene` calls `b.model.arrays()` (all parts, lit). A schema-1 town with a sign would draw the letters lit, with no warning. The contract v2.4 names tiles and overview only.
- Verified: read. In the releases only Brașov has `landmarks_unlit` (tile 3_4) and `ovu_3_4` (ran). The viewer side handles the layer in both shapes (read `town.ts`: material, pick list, shadows, overview prefixes).
- Fix: split the layer in `build_scene` as in `tiled.py`, or state in the contract that schema 1 has no unlit layer.

**L3 — Low — `towns/brasov/overrides/landmarks.yaml` (`turnul_negru`), `docs/specs/landmarks.md` §23: Turnul Negru was changed from a scan that brief 19 rated weak.**
- What: the overseer's brief-19 decision was "weak-fit scans change nothing", and the log lists Turnul Negru as weak. Brief 20 raised it 13.9 → 16.0 m; §23 lists it as corrected and leaves it out of "unchanged for lack of a good fit" without a reason. The scan's wall fit is in fact its best (median 0.15 m), but the scale comes from the shaft width and the tower stands on a rock (ground p50 3.1 m above p5): which ground the 16.6 m counts from is open.
- Verified: read (`landmark-scan-check.json`, log).
- Fix: record in §23 why Turnul Negru counts as good now, and from which ground level.

**L4 — Low — §23 and `landmark-scan-check.json`: two brief 20 values have no evidence in the repository.**
- What: the Casa Sfatului "roof eave 36.2 m" and the Biserica Neagră "eave bias of 1 m" appear only in the YAML comments and §23. The evidence file holds 38.85 m for the tower (called "cornice") and 23.48 m for the nave eave. Also: the scan puts the Casa Sfatului main eave at 11.26 m (edges 10.3 and 12.2; good fit) against 9.0 m in the model; §23 does not say why it stays.
- Verified: read.
- Fix: add the 36.2 m measurement and the bias derivation to the evidence file (script and row), or mark both as "agent reading, not reproduced".

**L5 — Low — `towns/brasov/overrides/landmarks.yaml` `poarta_ecaterinei` EC7: the needle was raised, the roof was not.**
- What: the scan row "main roof apex EC6" is 27.43 m, the same as the top (27.49 m): the detector found one point. Brief 20 raised only the needle top to 26.5 m; the pyramid apex stays 22.2 m and the ball stays at 23.0 to 23.5 m. The needle is now 4.3 m long (was 2.8 m). Seen in my shot `bv-ecat-b90`: it reads acceptably.
- Verified: read, seen.
- Fix: none needed now; note in §23 that the scan does not separate the apex from the needle.

**L6 — Low — tests: merged behaviour without a test (question 5).**
- The wall-polygon rule (`features.py`), the unlit split in `build_tiles` and `build_overview` (only `Model.arrays` is tested), the viewer material for `landmarks_unlit`, the burial list in the tiled summary, the stability (two builds, same bytes) of Sighișoara and the five new towns, and the agreement of `fit_calibration.py` with the scene's own eaves (H1 would have been caught by such a test).
- Verified: read, grep.

**L7 — Low — `pipeline/pipeline/roofs.py:92`: a church over 1,500 m² gets a flat roof.**
- What: Cluj, Biserica Sfântul Mihail (relation/12141980, `building=church`, `height=25`) is a 25 m flat-topped block with a jagged buttress outline in the middle of the home view (`stmichael.png`, seen; `roof_shape: flat` in `buildings.json`, ran). The area rule runs before the church pitch. The 80 m tower is missing too (report 23 lists the landmark).
- Fix: exempt `church`, `cathedral`, `chapel` from the area rule.

**L8 — Low — `pipeline/pipeline/fetch.py:84-95`: the osmium crop is written in place.** A second build of the same town that starts during the extract reads a partial file (`out.exists()`). Inferred. Fix: write to `.part` and rename.

**L9 — Low — process: the review target moved during the review.** Brief 22 merged into `main` while this review ran, and rewrote the Brașov and Sighișoara releases. Fix: freeze `main` (or give the reviewer a commit) during a review.

## Question 1 — brief 20 (no agent report)

- **Unlit layer, schema 2:** correct (read and ran). `Model.arrays(unlit=…)` splits by the `L` prefix; tiles get `landmarks_unlit`, the overview `ovu_<tile>`; both keep `_FEATURE_ID`. The viewer draws them with `MeshBasicMaterial`, picks them, casts shadows, and hides `ovu_` with the other overview pieces. `overviewShown` includes `ovu_`. Only the sign has unlit parts (test). Missing: a test of the tile and overview split (L6).
- **Unlit layer, schema 1:** not handled; the letters would be drawn lit (L2). No schema-1 town has a sign today.
- **Wall-polygon rule:** safe for the nine towns today: one match only (ran). No "thin" guard; a schema-1 town or a town without `walls:` would lose such a polygon (L1). Brief 22 now draws it along its middle.
- **Landmark values against §23:** every changed value in the YAML equals §23 (read: Casa Sfatului 49.0 / T1 36.5 / head 37.0 … 49.0; Neagră eave 22.5, ridges 40.0 and 35.8; Negru 14.0 / 16.0; Ecaterinei 26.5; Nicolae 47.5 / 17.8 / 32.2 and NI10 to 47.5; bastion corners). Against the evidence: the heights follow the scan rows within the stated rounding; Turnul Negru came from a scan rated weak (L3); two values have no evidence row (L4); the Ecaterinei apex is ambiguous (L5). The bastion layout matches the scan apex positions (tower 0 at (−20.9, −2.7), tower 1 at (16.6, −9.7)) within about 1.5 m; the scan scale for the bastion is weak (wall fit median 4.1 m), so the layout is "better than before", not verified.
- **Picture:** Casa Sfatului at 49 m with the head from 36.5 m reads as a squat cap (`bv-casa-b0`, after brief 20's last commit). It still dominates the square. Impression: plausible; I did not compare with a photo.

## Question 2 — Sighișoara

- Compared with `landmarks-sighisoara.md` from the shots: Turnul cu Ceas has shaft, gallery, four turrets, onion and needle (seen); Biserica din Deal has a tower that rises only about 1 m above the nave ridge, as the spec measured (seen; the spec's own photo note says the top is uncertain); Biserica Mănăstirii and the Scara read as specified (seen). I did not fetch Commons photos, so no landmark is verified against a photo here.
- **Five faults a visitor would notice first (my ranking, impression from screenshots):**
  1. The hill does not read as a hill. From the lower town the citadel looks like a low plateau; the 60 m rise and the steep scarps are smoothed by the 30 m terrain (`sg-hill-b180-p15`, `sg-hill-b90-p15`).
  2. Footpaths are bright cream bands, 2 m wide, all over the forested slopes and the grass: they are the loudest lines in every citadel view.
  3. The houses inside the citadel look like any other street: 98% EUBUCCO heights, generic hip roofs, no steep Saxon roofs or street-front gables.
  4. The clock tower's gate buildings are pale roofless boxes around its foot (`sg-ma-b300`).
  5. Walls are one uniform 7 m grey ribbon, and the smaller wall towers are plain boxes with hip roofs.
- **Is the hill convincing with 30 m terrain?** Only from a high tilt, where the walls trace the rim and the forest marks the slopes. From a walking-height view, no. A viewer option for vertical exaggeration (for example 1.5×) would help more than finer terrain for this town; it is a suggestion, not tested.

## Question 3 — fixes of review two

All M1 to M5 and L1 to L12 are in the code as report 16 says (read: courtyard test at 1 m, e2e block 11, T7 assert in the wide test, `rise` per vertex, NI5 to NI7 moved, tile by anchor, 3 m inner skirt, T1 `v` 12.62, N tower `d` 7.28, placement tests, sha256 check, per-fid faces test, forest at y = 0, EC5 base, `ridge_t`, registry written on change). No regression found. Brief 20 moved the bastion S and E towers and re-tested them inside the ring (new test). L12 holds, but the lock copy now carries other agents' pins (M3).

## Question 4 — the height evidence

- The withdrawal of "EUBUCCO is probably too high" is right. It rested on one unvalidated raster whose offset moves by 7 m between towns.
- "Compressed, not shifted" is not supported for Brașov and Sibiu: it is mostly the single `3 × levels + 3` conversion (M1). "No rule" is right.
- **The sheet is badly designed in one point that decides the result:** it does not record the roof, and the script compares a near-eave estimate with EUBUCCO's ridge. If the owner counts floors that match our own scene exactly, the script says "ours 3.9 m too high, slope 0.53" (H1, ran). Fix the sheet before the walk.
- The rest of the design is sound: untagged buildings only, three districts, balanced by footprint and height class, street-visible, stable links by OSM id (all 40 ids and heights match the current release, ran after brief 22). What 40 rows can show: a median offset to about ±1 m (assumed per-building conversion error 2 to 3 m); a gross slope; not a district rule (8 rows in Șchei) and not a rule for tall buildings (no sheet building above 18 m).
- Small points: the sheet shows `our_height_m` to the counter (anchoring); hide that column on the printout.

## Question 5 — tests

- All 30 skips (29 before brief 22) are `pytest.skip("one model")` inside tests parametrised over every landmark: `test_landmarks.py:386` (10) and `test_landmarks_sighisoara.py:121, 132` (10 each) (ran with `-rs`). They hide no check: each runs for its one model. The 7 skips of brief 16 were source checks; the sources are now present.
- Untested merged behaviour: L6.

## Question 6 — the five bare towns and brief 24

**What report 23 missed (seen in the shots):**
- Tall untagged blocks with 9 to 13 m pitched roofs in Ploiești and Cluj (M2).
- Cluj's central church is a 25 m flat block with a jagged outline, in the middle of the home view (L7).
- Constanța: piers and breakwaters are drawn as roads running into the bare "sea" ground (`coast.png`, `port.png`).
- Ploiești: round and polygonal buildings get skeleton roofs that read as orange starbursts.
- Iași: the town looks flat from far; I did not measure the relief.

**Brief 24:**
- Right next engine work? Partly. For the owner's priorities, the roof cap (M2) and the parent-with-parts fix (rule 4) matter more than rails, because they change what every town shows and which ids links hit. Sea is high value for one town only. Order I would use: 7, 8 → 4 (own brief) → M2 → 1 → 3 → 2 → 5, 6.
- Rule 1 (sea): underspecified at the shore. Say how open coastline pieces close against the box edge; force terrain nodes inside the sea polygon below the sea surface, so that the smoothed 30 m cliff (Constanța has 10 to 20 m cliffs) does not cut the waterline far from the OSM coastline; name the sea level (0 m on the terrain datum, measured).
- Rule 2 (rails): name the draw offset of the new layer against roads (the viewer `SURFACE_OFFSET` needs an entry) and the order at level crossings. Big yards (Ploiești) need a merged surface, not 3 m strips per track, or they will flicker.
- Rule 3 (bridges): wrong for overpasses (M4).
- Rule 4 (parts): say which height and method the parent record carries (the highest part?), what happens when parts cover only part of the parent, and how landmark `suppress` lists and `fid` links change.
- Rule 6 (squaring): require that the squared outline does not grow into an OSM neighbour.
- Acceptance "no change in a tile without a rail, bridge …": rule 2's `landuse=railway` tone and rule 6 change ground and outlines in tiles that have neither; restate the proof as "tiles without any of the listed features".

## Question 7 — process

- The lock is consistent with the volume today: `pipeline/sources.lock.json` equals `SOURCES.json` (26 entries), and every pinned file matches its sha256 and size (ran). `RO32` and `RO41` lie on the volume unpinned; nothing uses them.
- Smallest change that makes parallel work safe:
  1. In `fetch._save` (one function): take `fcntl.flock` on `sources/SOURCES.json.lock`, re-read the registry, merge the new entry (refuse a different sha256 for an existing name), write to a temporary file and rename; write JSON with `sort_keys=True`, so that two branches that add pins merge without a conflict at the end of the file.
  2. Write the osmium crop and the GEDTM window to `.part` and rename (L8).
  3. Keep the shared editable install out of the way: set `UV_NO_SYNC=1` in the commands of `CLAUDE.md` (or use the venv Python directly) together with the per-worktree `PYTHONPATH`. That stops `uv run` from re-pointing the install.

## Not checked

- Brief 22 beyond its wall diff; brief 22 merged during this review.
- e2e on any town; the source-dependent pipeline tests; byte stability of any build.
- Landmark facts against Commons or Wikipedia photos (none fetched); the eight Sighișoara wall towers one by one.
- The terrain relief of Sighișoara and Iași in numbers.
- `scripts/he21_*.py` line by line (I checked their outputs in the evidence JSON, not the code).
- The fit plots in `work/checks-19/plots/` and `work/evidence-21/plots/`.
