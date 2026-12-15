# Report 29 — Looks batch

Branch `worktree-agent-abd4108000915fdfa`. One commit for each task (hashes in the final message). All eight tasks are decided: tasks 2, 4, 5, 6, 7, 8 kept; task 3 measured and not changed (only a config key); task 1 is the baseline. No push.

Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/looks-29/shots/{before,after}-tN/`. Camera lists: `views_*.json` in the same folder (the hash `c=` is scene x and z, that is x and minus north).

Baseline: all nine towns built unchanged first; hashes of every file except `manifest.json` in `work/looks-29/base/<town>.sha`. After each task the nine towns were rebuilt and compared (`work/looks-29/cmp.sh`); snapshots `base/tN-<town>.sha`.

## Task 2 — Footpaths (kept)

**Rule** (`features.sort_trails`). A line with `highway` = `path`, `footway`, `steps` or `track` (not a bridge) is a *forest trail* when at least 50 % of its length lies in a wooded polygon (`natural=wood`, `landuse=forest`, only in a town with `forest: true`), whatever its `surface`. It is a *green trail* when at least 50 % lies in a green polygon (park, meadow, grass, scrub, wood in a town without the forest layer, ...) and it is unpaved: `surface` in {ground, dirt, earth, grass, gravel, fine_gravel, compacted, unpaved, mud, sand, woodchips, pebblestone, grass_paver}, or no `surface` tag on a path, steps or track. A footway without `surface` in a park stays plain (paved by default: the lawn paths of the Brașov park keep their look). Every other way keeps the old strip (plaza or road).
Trail strip width: 1.2 m (path, footway, steps), 2.0 m for a track (decision: a vehicle uses it; 1.2 m would read as a path). Tone: forest trail (126,110,84) on forest (86,120,76); green trail (166,152,120) on green (132,160,112). Layer `roads`, draped at +0.09 m, under road and plaza (a crossing shows the road). The forest trees keep 1 m clear of a trail.
**Measured** (candidate lines in the scene, by the rule): Brașov 35 forest lines (4.4 km) and 71 green lines; Sighișoara 18 (1.2 km) and 44; Constanța 0 forest, 202 green lines (most are paved, they stay plain).
**Pictures.** Before/after: `sigh-slope-s`, `sigh-citadel`, `brasov-tampa1`, `brasov-tampa3`. Opened: all four before and after pairs. The cream bands on the slopes are gone; trails read as thin earth lines. Brașov centre (`brasov-centre`) unchanged except the trees on the hill at the left edge (the tree scatter depends on the free ground, which the trails change).
**Still wrong:** at Tâmpa far zoom the 1.2 m trail is almost invisible (intended). Paved stairs in a wood now also become earth lines.
**Files.** `features.py`, `build.py`, `scene.py` (two palette keys), `tests/test_looks29.py`. All nine towns change (tiles that hold trails, and the overview by a few bytes because the plaza merge is smaller). `buildings.json` of no town changed.

## Task 3 — Old-core roofs (not changed; one config key)

**Measured** (`roof_pitch_deg` of skeleton roofs, median / quartiles by distance from the centre): Brașov 0–150 m: 42° (35 to 50); 150–300 m: 45°; 300–450 m: 44.5°; 700 m and more: 42°. Sibiu 0–300 m: 38 to 40°. Sighișoara 0–300 m: 36.5° (30 to 44); Oradea 0–300 m: 38 to 40°. The default is already 50°; the fit lowers a roof when the height budget is small.
Inside the core, how many roofs sit at the 50° default: Brașov 137 of 523 (26 %), Sibiu 21 of 145 (14 %), Sighișoara 42 of 462 (9 %, radius 250 m), Oradea 22 of 122. How many sit at the 35° floor: Brașov 95, Sibiu 60, Sighișoara 220 (48 %), Oradea 45. The rest lies between, limited by the height budget.
**Decision:** a default of 55° would change at most those 9 to 26 % of the roofs by 5° (about 0.6 m of rise on a 7 m half span). The roofs the owner sees as shallow are budget-limited (EUBUCCO or default heights); a steeper default does not reach them. No clear gain, so no pitch change and no before/after shot. The real lever is the height of those buildings (the floor-count sheet, `docs/calibration/`), not the pitch.
**Done:** `roofs.old_core_radius_m: 250` in `towns/sighisoara/town.yaml`. Measured from the wall ring: 78 wall vertices at a median 156 m, 95th percentile 244 m, maximum 269 m from the centre; 250 m covers the ring. No flat block of 18 m or more stands within 450 m of the centre, so the key changes no byte (Sighișoara built identical). It protects the citadel from the tall-block rule.

## Task 4 — Rails (kept)

**Rule.** Ballast (128,122,112) becomes (104,96,88), darker than a road (150,148,142). Each rail or light-rail or narrow-gauge way gets two rail lines: bands 0.3 m wide at 0.75 m on each side of the centreline (gauge 1.5 m, wider than the real 1.435 m to show from above), colour (176,172,166), draped +0.17 m (`rail_lines` in `features`, key `rail_line`, layer `rails`). Trams, bridge decks and the overview are unchanged in geometry (the overview rail strip takes the new ballast tone). No sleepers (cost).
**Measured triangles of the `rails` layer (tiles), before → after:** Sighișoara 1,708 → 4,967; Constanța 3,615 → 10,491; Iași 6,359 → 9,802; Timișoara 3,437 → 5,511. Gzip of the whole release: Sighișoara 4.18 → 4.26 MB, Constanța 2.31 → 2.47, Iași 3.78 → 3.86, Timișoara 3.73 → 3.78 (these figures include task 2 and 5 effects, small).
**Pictures:** `sigh-rail-near`, `sigh-rail-mid`, `const-yard-mid`, `const-yard-near`, `iasi-rail-mid`, `timis-rail-mid` (before and after). Opened: sigh-rail-near, sigh-rail-mid (after), const-yard-mid (before and after), sigh-rail-near (before). The tracks now read as rails, not as roads.
**Still wrong:** the Constanța yard top right (many parallel tracks) was not inspected at near zoom; there are no sleepers or switches.
**Towns changed:** Sighișoara, Constanța, Iași, Timișoara (tiles and overview). The others have no rail way in the detailed box (counted: Brașov, Cluj, Ploiești, Sibiu, Oradea: 0). Caveat: the unchanged-bytes proof for this task alone is by that count; the hash snapshot of the task before was lost to a race (see Hard).

## Task 5 — Waterline (kept)

**Cause.** The 10 m terrain nodes inside the sea are 1 m under the surface, but a land node on a quay can lie 3 m high. A mesh triangle that crosses the coastline then crossed the sea plane inside the sea polygon: terrain poked through as a zigzag.
**Rule** (`sea.shore_clamp`, called in `build.sea_setup` after `lower_under`). A land node within 15 m of the sea polygon is kept in [sea + 0.05 m, sea + 0.05 m + 0.12 × distance]. The sea surface (an exact polygon) then draws the waterline, which follows the OSM coastline. No shore strip polygon was needed.
**Measured (Constanța):** 864 land nodes clamped, 9,438 sea nodes lowered (unchanged). A town with no coastline: `sea_setup` returns None, nothing runs. Proof: of the nine towns only Constanța changed (`buildings.json`, overview, 7 tiles: the floor levels of buildings near the quay follow the terrain); the other eight gave identical bytes.
**Pictures:** `const-port-a`, `const-beach`, `const-beach2` (opened before and after), plus `const-port-b`, `const-coast-e`, `const-sw`, `const-wide`. The zigzag is gone in the port and on the beach.
**Still wrong:** the coastline of OSM is polygonal, so the edge has long straight pieces; the shore has no sand tone; the waterline is clean but flat quays within 15 m lose up to 3 m of relief.
**Rivers and lakes:** the fault does not occur: water polygons are draped on the terrain (`terrain.drape`), they are not a plane that the mesh crosses. The fix covers only the sea.

## Task 6 — Parish house (kept)

`casa_parohiala`: the body roof was a gable with a 2 m ridge (18°) in grey (`#9A9690`) that read as flat. Now ridge 18.8 m on the eave 14.5 m (4.3 m rise on the 6.25 m half span, 34°), colour clay `#A0523C`. Triangles: unchanged (same gable, 0 more; limit 60).
**Photos read** (Wikimedia Commons, via `Special:FilePath`, thumbnails 1100 px, no Google source): "Casa parohială (Piata Sfatului 3).jpg" (facade; licence not read), "Brasov - panoramio (2).jpg" (CC BY-SA 3.0 by the Commons metadata; shows the square with the neighbours' red tile roofs of about 40°), "New Dormition of the Theotokos church in Brașov-courtyard.jpg" (a mural; no roof). **No photo shows the roof behind the facade.** So the pitch and colour are assumed from the neighbours, with an uncertainty of about ±10° and the colour. The sight line from the square clears the ridge: it stays hidden behind the facade parapet, as in the photos.
**Pictures:** `parish-b200`, `parish-b20` (before and after, opened). The grey flat surface is now a clay roof in line with its neighbours.
**Files.** `towns/brasov/overrides/landmarks.yaml`. Brașov: overview and tile 2_2 only; other towns unchanged.

## Task 7 — Group card (kept)

Pipeline: each `groups` entry gains `main` (the `fid` of the piece with the largest footprint, ties to the lowest `fid`) and `main_height_m`. `top` and `height_m` keep their meaning. Viewer: the group card shows `main_height_m` as the big number and the source of the main piece; a second line `vârf ≈ 34 m` shows when the rounded top height differs; the card of a single piece shows a link "Toată clădirea" that selects the group again. A release without the new fields shows as before (falls back to `top`).
**Measured:** Timișoara theatre (way/194401985, 13 pieces): was "≈ 34 m"; now "≈ 21 m" and "vârf ≈ 34 m". Groups whose top is at least 1.5 m higher than the main piece: Timișoara 34 of 57, Sibiu 22 of 29, Constanța 6 of 12, Iași 2, Ploiești 1, Brașov 0, Cluj 0.
**Weak case:** Hotel Continental, Timișoara: the main piece (largest footprint) is a 7 m base; the card shows "≈ 7 m" and "vârf ≈ 50 m". It follows the brief but misleads less than before only because of the second line. A better main number may be the footprint-weighted median height; not done.
**Pictures:** `shots/after-t7/card-group.png`, `card-piece.png` (opened). There is no "before" picture: the old card is the old code path (a number "≈ 34 m"); I did not rebuild it.
**Files.** `export.py`, `viewer/src/{types,labels,main,style}.ts/css`, `viewer/index.html`, `viewer/tests/labels.test.ts`, `viewer/scripts/e2e.mjs` (three new checks in the group block), `tests/test_looks29.py`. Seven towns change `buildings.json` only (all GLBs identical); Oradea and Sighișoara have no group and are identical.

## Task 8 — Forest in the Brașov overview (kept)

**Rule** (`tiled.forest_tone`, `tiled.overview_trees`). The forest tone in the overview terrain is 10 % darker and mottled (hash of a 20 m cell plus a slow wave, ±10 %). One forest point in four becomes a static six-triangle cone, 1.5 times the tile size, in the node `ovb_<tile>` (flat shaded, no NORMAL, hides with the tile as the other overview nodes). No viewer change.
**Measured (Brașov):** `ovb` 15,000 triangles (2,500 trees); overview gzip 1.21 → 1.53 MB; whole release 9.90 → 10.21 MB gzip (budget 12). The first view (overview plus the tiles at the home camera) stays under 3 MB: the overview is 1.53 MB and the viewer loads the tiles it needs (not re-measured with the browser; assumed). Tiles unchanged.
**Pictures:** `brasov-far-b30`, `brasov-far-low` (before and after, opened), `sigh-far` (after).
**Also changes Sighișoara** (the only other town with forest in its overview): overview gzip 0.56 → 0.58 MB. Other towns identical.
**Still wrong:** the forest edge stays blurry (20 m cells); trees are the same cone everywhere.

## Budgets (gzip, whole release; includes `buildings.json`)

| Town | Before | After |
|---|---|---|
| Brașov | 9.90 MB | 10.21 MB |
| Sighișoara | 4.18 | 4.28 |
| Constanța | 2.31 | 2.47 |
| Iași | 3.78 | 3.86 |
| Timișoara | 3.73 | 3.78 |
| Ploiești | 3.59 | 3.59 |
| Cluj | 4.26 | 4.26 |
| Sibiu (scene.glb) | 1.03 | 1.03 |
| Oradea (scene.glb) | 0.76 | 0.76 |

## Spec and contract text to add

**`docs/specs/scene-contract.md` (v2.8):**
- `groups` entry: add `main` (`fid` of the piece with the largest footprint; ties to the lowest `fid`) and `main_height_m` (its height). Optional: a release without them is valid; the viewer then uses `top` and `height_m`. `top` and `height_m` stay the tallest piece.
- Viewer: the card of a group shows `main_height_m` as the main number and the source of the `main` piece, and `vârf ≈ N m` as a second line when `height_m` is clearly higher. The card of a single piece of a group has a link "Toată clădirea" that selects the group (same as a first click).
- Overview: `ovb_<tile>` may also hold static forest cones (flat shaded, no NORMAL).
- Colours (informative): `roads` may hold earth-toned trail strips; `rails` holds the ballast strip and two rail lines.
**`docs/specs/terrain.md` §12 (add):** "Shore (brief 29). A land node within 15 m of the sea polygon is kept in [sea level + 0.05 m, + 0.05 m + 0.12 × distance]. The sea surface then draws the waterline: it follows the OSM coastline and no terrain pokes through. Rivers and lakes are draped on the terrain and do not need it." Replace the sentence that gives the waterline error of "at most about half a cell".
**`docs/specs/terrain.md` / features (new short section "Trails"):** the rule of task 2 and the widths and tones above. **Rails:** two lines, gauge 1.5 m, 0.3 m wide, ballast (104,96,88).
**`docs/specs/roofs.md` §10:** add Sighișoara 250 m to the list of old-core radii (no byte change). Add the measurement of task 3 as a verified limit: a steeper default pitch does not reach the budget-limited roofs.

## Tests

- New: `pipeline/tests/test_looks29.py` (15 tests: trail rule by tags, surface, share, bridge, width; rail lines and tram and bridge; shore clamp (range, raise, no sea); group `main`; overview forest tone and trees). Viewer: two tests in `labels.test.ts`; three checks in `e2e.mjs`.
- Last full pipeline run (nothing edited after it): `438 passed, 30 skipped in 269.30s (0:04:29)`.
- Viewer unit tests: `Test Files 5 passed (5)`, `Tests 49 passed (49)`; `pnpm build` ok (tsc strict, Vite).
- e2e (`TOWN=<town> pnpm e2e`, log `work/looks-29/e2e.log`): `ALL PASSED`, exit 0, for fixture, fixture-tiled, brasov, sibiu, oradea, sighisoara, cluj, constanta, iasi, timisoara and ploiesti. No FAIL line in the log. The inertia check did not fail in this run, so no second run was needed.

## Hard

- A race: I copied the "task 2" hash snapshot after a background comparison had overwritten it, so the task 4 isolation proof for non-rail towns is by the rail-way count, not by hash. From task 5 on every task has an exact snapshot comparison.
- The first "before" shots used a flipped camera `c` (local north instead of scene z); redone.
- Task 6: Commons gives no photo of the roof behind the facade; the result is an assumption.
- `shotsx.mjs` import path pointed to a removed worktree; copied to `work/looks-29/` with the path fixed.

## Decided

- Track width 2.0 m (not 1.2 m); trails by 50 % share of length; a paved or unknown-surface footway in a green area stays plain (to keep the Brașov park paths).
- Task 3: no pitch change (numbers above).
- Task 5: clamp the land nodes, no shore strip polygon (simplest: one function, no new mesh).
- Task 8: all towns with forest get the same overview (not only Brașov); only Sighișoara is affected.
- Task 7: `main` by footprint area as the brief says, even where it gives a low base (Hotel Continental).

## Measured versus assumed

Measured: all triangle, byte and pitch numbers above; the wall ring radius; clamped node counts; the hash comparisons. Assumed: trail and rail colours and widths, the 15 m shore band and the 0.12 slope, the parish roof pitch (34°) and colour, the tree scale 1.5 and the one-in-four thinning, the first-view size of Brașov (under 3 MB).

## Open

- The height of the budget-limited roofs in the old cores (task 3 lever).
- A better "main height" for a group with a large low base (Hotel Continental).
- A sand tone for beaches; sleepers on rails; the blurry forest edge in the overview.
- Spec and contract text above is not applied (the brief forbids editing `docs/specs/`).
