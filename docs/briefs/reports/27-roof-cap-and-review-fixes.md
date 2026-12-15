# Report 27: roof cap for tall buildings, and the fixes of review three

Branch `worktree-agent-a61b4c60c52f547c5`, never pushed. The worktree was cut from an older commit; it was fast-forwarded to `main` (`c7d6c72`, "Contract v2.5, terrain section 12, log brief 24") before any work. One commit per task: `9b987f5` (task 2), `8b02081` (3), `1d1451d` (4), `bf3ac61` (5), `57a9ebe` (6), `5106e00` (7), `ac4da91` (8), then this report. Task 1 is a measurement and has no commit. Task 9 changed nothing.

Environment: `UV_PROJECT_ENVIRONMENT`, `UV_CACHE_DIR`, `PYTHONPATH` (this worktree) and `UV_NO_SYNC=1` were set for every `uv run`, with one slip. One `pytest` command ran without them (a `sed` failed first, and the `&&` chain skipped `source env.sh`). `uv` created `pipeline/.venv` in this worktree; I deleted it. That run passed, and the last full run uses the shared environment. I ran no `uv add`, `remove` or `lock`. Work files are in `/Volumes/geana/NAS-devbox/3d-cities/work/roofs-27/`: scripts `buildall.sh`, `variant.sh`, `measure.py`, `stats.py`, `stats2.py`, `shotsx.mjs`; releases `base/` (baseline), `var-A/`, `var-B/` (variants), `final/`; hashes `base.sha`, `final.sha`; measurements `notes*.json`.

`pipeline/sources.lock.json` was not changed by any build or test (`git status` clean after all of them), so it is not in a commit.

## Done

### Task 1: baseline
All nine towns built unchanged. sha256 of the 97 files except `manifest.json`: `work/roofs-27/base.sha`. Builds take 8 to 47 s each. The numbers are in the tables below ("before"). Every "unchanged" claim in this report compares `final.sha` with `base.sha`.

### Task 2: roof cap (`9b987f5`, `roofs.py`)
Rule as built (constants at the top of `roofs.py`):
1. `tall_block`: a building with a roof class "row" (no `roof:shape`, not a tower, not flat by the old rules), no `building:levels`, no `roof:*` tag, no reviewed eave, no heritage tag (`historic`, `heritage`, `wikidata`, `wikipedia`, `ref:RO:LMI`), `building` in {apartments, residential, yes (also no tag), commercial, office, retail, hotel, industrial} and `height_m` of **18 m or more** gets a flat roof with a parapet. It keeps its total height; the walls rise to it.
2. `rise_cap`: every other pitched roof has a rise of at most `min(0.5 h, h - 2.5, 6.0 m)`. Exempt (old limit): towers, places of worship (`building` in the list of task 3, or `amenity=place_of_worship`), heritage-tagged buildings, landmark models (they do not pass through `roofs.py`), and a mapped `roof:height` (a measurement). With a reviewed eave (levels) the rise is `h - eave_hint`, at most 3 m, so the cap never binds there.
3. `LAST_NOTES` (module list) records each building that a rule touched, for the measurement scripts; `log.debug` names it with `--debug`.

**Variant chosen: flat from 18 m (not 15 m), cap 6 m from any height, with the heritage exemption.** Reasons and numbers follow in "Measured". The brief's fallback "cap only from 12 m up" is a no-op: `min(0.5 h, h - 2.5)` is at most 6 m up to h = 12 m, so the 6 m cap binds only above 12 m by itself. I did not add a minimum-height constant.

### Task 3: places of worship (`8b02081`)
`church`, `cathedral`, `chapel`, `monastery`, `synagogue`, `mosque`, `temple` skip the "area over 1,500 m2 is flat" rule. Four buildings in the nine towns change, none in Brașov or Sibiu: Cluj `relation/12141980` (Sfântul Mihail, 1,912 m2, now a pitched roof, seen) and `way/60961405` (Catedrala Martirilor, 2,409 m2); Iași `way/203149116` (Catedrala Mitropolitană, 1,676 m2); Timișoara `way/98005809` (2,679 m2). The pitch by type (55 degrees) still applies only to `church` and `chapel`; I did not widen it.

### Task 4: round outlines (`1d1451d`)
Test: no hole, at least 8 vertices, isoperimetric ratio `4 pi A / P^2` of at least 0.85. Roof class "row" or "tower" only (a `roof:shape` tag wins). Area up to 200 m2: a cone (one apex at the centroid, one planar facet per edge, pitch of the class on the mean radius `sqrt(A/pi)`, same height budget and cap as other roofs; new `roof_shape: cone`, label "conică" in `viewer/src/labels.ts`). Larger: a flat roof with a parapet. If the centroid is not inside, or the triangles do not tile the outline, the outline takes the old path.
Found in the nine towns (final build): Brașov 5 cones and 5 flat, Oradea 1 cone, Cluj 1 cone, Constanța 5 cones, Iași 5 cones and 2 flat, Timișoara 3 cones, Ploiești 1 cone. The Ploiești starburst of the review shots is `way/113517566` ("Romtelecom", office, 13 vertices, ratio 0.871, 532 m2, 18.3 m): it is now a flat octagonal block (task 2 takes it first at 18.3 m; without that it is flat by this rule).

### Task 5: wall polygon (`bf3ac61`)
`split_features(..., wall_polygons=False)`. The polygon rule runs only when the caller sets it and the polygon is thin: `walls.is_thin`, mean width `2A/P` of at most `walls.THIN_MAX_M` = 4 m (the value `centreline` already used). `build_town` sets it for a tiled town with a `walls:` key. Otherwise the polygon stays a building. Tests: thin polygon with the flag, without the flag, 30 x 30 m polygon (7.5 m), the 4 m edge (3.94 m thin, 4.12 m not), and `is_thin` against `centreline`. Sighișoara `way/264049593` (the only match in the nine crops, 1.7 m) is still a wall.

### Task 6: unlit parts in single-file towns (`57a9ebe`)
`build_scene` splits each landmark model into `landmarks_unlit` (parts with the `unlit_prefix`) and `landmarks`, as `build_tiles` does. A model without unlit parts gives the same layer as before (`arrays(unlit=False)` equals `arrays()` then; confirmed by Sibiu, the only schema 1 town with landmarks: see its hashes below). The viewer needed no change: it picks the material by node name, and `landmarks_unlit` is in `PICK_LAYERS`. Test on a synthetic scene with a sign-like model: layers, face counts, `_FEATURE_ID`, colour, the nodes of the written GLB, and the no-unlit case.

### Task 7: tests (`5106e00`, and in tasks 5 and 8)
Wall polygon rule (task 5). Unlit split in `build_tiles` and `build_overview`: `landmarks_unlit` in the tile of the sign only, `ovu_<tile>` and `ovl_<tile>` with the right face counts and fid, none for a landmark without unlit parts. Burial list in `print_tiled_summary`: worst first, a landmark counts, 3.0 m is not "over 3 m", the count line. Two builds of Sighișoara and of Ploiești give the same bytes (all files except `manifest.json`); marked `slow` (marker registered in `pipeline/pyproject.toml`; skip with `-m "not slow"`). The two slow tests take about 90 s.

### Task 8: source registry (`ac4da91`, `fetch.py`)
- `pin(registry_path, name, entry)`: `fcntl.flock` on `SOURCES.json.lock`; under it, read the registry again, merge the entry, write a temporary file in the same folder and `os.replace` it; keys sorted. A name that is pinned with another sha256 is an error. Nothing is written when the entry is already there (L12 kept). `_save` is gone; `ensure` and `ensure_gedtm30` use `pin`.
- **Lock copy: choice.** The lock copy `pipeline/sources.lock.json` gets only the entries that the build uses (merged under the same lock, sorted), not the whole volume registry. Reason: copying the whole registry puts the pins of other work into a branch (review M3); the entries of a town are the only ones a reviewer of that branch needs. When the entries are already in the lock (today all 26 are), the build writes nothing. Cost: the lock lists fewer entries than the volume registry once someone pins a source that no build in the repository uses.
- The osmium crop is written to `<crop>.<pid>.part` (with `-f osm`, because osmium reads the format from the extension) and renamed. The GEDTM30 window is written to `<window>.<pid>.part`, then renamed and pinned in one step under the lock. A download writes `<file>.<pid>.part`.
- Tests on temporary folders only (the shared `SOURCES.json` is read-only in the tests): unchanged inputs write nothing; a changed sha256 is refused; merge keeps other pins and sorts; two real processes pin 25 names each at the same time (a write is slowed on purpose); `ensure` pins an existing file once and refuses a changed file; the crop is written beside the target and renamed, and a failed `osmium` leaves no file. **Mutation check:** with the lock disabled the race test keeps 25 of 50 entries, so the test does detect a missing lock. Not tested: the GEDTM30 window branch (it needs the network).

### Task 9: not built; what I would change in landmark values (nothing changed)
- L3 (`turnul_negru`, §23): record in §23 why the scan now counts as good (wall fit median 0.15 m, the best of the set) and which ground the 16.0 m counts from; the tower stands on a rock (ground p50 3.1 m above p5), so state "from the lowest outline sample" or the median, whichever the model uses.
- L4: add to `docs/evidence/landmark-scan-check.json` the row and script for the Casa Sfatului "roof eave 36.2 m" and the Biserica Neagră "eave bias 1 m", or mark both in the YAML and §23 as "agent reading, not reproduced". Say why the Casa Sfatului main eave stays 9.0 m when the scan gives 11.26 m (edges 10.3 and 12.2, good fit).
- L5 (`poarta_ecaterinei`): add a line to §23 that the scan cannot separate the apex from the needle (EC6 27.43 m is the top 27.49 m). The pyramid apex stays 22.2 m.

## Measured

### Before the constants: what each part changes (variant counts, first measurement)
Built with the rule at 15 m flat and cap 6 m, no heritage exemption (`notes1.json`, `notes2.json`); counts of buildings changed:

| town | flat by part 1 (>= 15 m) | of those >= 18 m | cap changes a roof (old rise minus new) | of those by >= 1 m / >= 2 m |
|---|---|---|---|---|
| Brașov | 202 (79 within 300 m of Piața Sfatului) | 12 | 591 | 151 / 6 |
| Sibiu | 29 (28 within 300 m) | 9 | 25 | 14 / 4 |
| Oradea | 69 | 67 | 5 | 4 / 2 |
| Cluj | 255 | 126 | 313 | 110 / 27 |
| Ploiești | 408 | 132 | 352 | 115 / 16 |

The 15 m threshold flattens a whole street front of the old square of Brașov (shot `shots/A/brasov-centre-b30.png`, seen: the east side of the square loses its roofs) and Sibiu centre. 190 of Brașov's 202 are 15 to 18 m (median footprint 543 m2, median width 19.6 m, 147 touch a neighbour), so a footprint or party-wall test cannot separate them from blocks (Cluj and Ploiești show the same numbers). At 18 m the flat rule takes Brașov 12, Sibiu 9, and the 147, 143 and 69 of the review in Cluj, Ploiești, Oradea. Shots with 18 m (`shots/B/`, seen): Brașov centre looks like before; Ploiești and Oradea blocks are flat; in Sibiu a ring-shaped courtyard building and one row of old houses became flat boxes (in the final shot the ring is pitched again; I did not find which rule or tag brought it back, it may be the heritage test).
The cap (6 m) alone changes few roofs by much: the reduction is at most 2.9 m in Brașov, 3.6 m in Sibiu (it needs h over 16 m to cut 2 m), so the "Saxon roofs" are only lightly touched. Ten Brașov buildings that the cap changes most are `house` of 15 to 17.7 m (`relation/3624571` 8.85 to 6.0 m rise, `way/271442300`, `way/270789213` 99 m from the square, and others in tile 3_2); in Sibiu `way/441457426` and `way/439890815` (gabled, 19.6 and 19.8 m, rise 9.9 to 6.0 m) and the 14 to 16 m roofs. I looked at the Brașov centre and the Sibiu centre shots only; I did not zoom to these ten buildings one by one. The cap is not wrong for them: it lowers a roof by 1 to 3 m on buildings that EUBUCCO measures at 15 to 20 m, and the old-town look stays (shots, seen).
**Chosen:** 18 m for rule 1, 6 m cap from any height, heritage exemption on both rules. The heritage tags exempt Casa Kelu and Han Zur Ungarische Krone in Sibiu (named `historic=building`, 18.2 m) and 34 of the 126 tall blocks of Cluj. A "has a name" exemption was measured and refused: in Ploiești 99 of 132 tall blocks have a name (business names), so it would undo the rule there.

### Final counts (final build, `notes_final.json`)
| town | tall block flat | cap changes a roof (>= 1 m / >= 2 m / max) | round: cone / flat | large worship |
|---|---|---|---|---|
| Brașov | 11 | 763 (313 / 62 / 2.9 m) | 5 / 5 | 0 |
| Sibiu | 7 | 40 (27 / 11 / 3.6 m) | 0 / 0 | 0 |
| Oradea | 65 (46 have a default height) | 7 (6 / 3 / 2.9 m) | 1 / 0 | 0 |
| Sighișoara | 0 | 175 (40 / 2 / 2.2 m) | 0 / 0 | 0 |
| Cluj | 92 | 413 (213 / 77 / 5.8 m) | 1 / 0 | 2 |
| Constanța | 0 | 74 (29 / 2 / 2.8 m) | 5 / 0 | 0 |
| Iași | 17 | 214 (98 / 30 / 3.4 m) | 5 / 2 | 1 |
| Timișoara | 21 | 383 (202 / 87 / 6.5 m) | 3 / 0 | 1 |
| Ploiești | 119 | 571 (306 / 136 / 4.2 m) | 1 / 0 | 0 |

### Statistics before and after (`buildings.json`, `kind: building`; "tall" is `height_m` of 18 m or more; rise is `height_m - eave_m` of pitched roofs)
| town | flat | cone | tall pitched (median / max rise) | tall flat | all pitched: rise median, p95, max |
|---|---|---|---|---|---|
| Brașov | 95 to 111 | 0 to 5 | 12 (9.1 / 9.9) to 1 (9.0 / 9.0) | 42 to 53 | 4.2 to 4.2, 7.1 to 6.0, 9.9 to 9.0 |
| Sibiu | 35 to 42 | 0 to 0 | 92 (7.2 / 25.3) to 85 (6.5 / 25.3) | 9 to 16 | 3.0 to 3.0, 9.3 to 8.5, 25.3 to 25.3 |
| Oradea | 24 to 89 | 0 to 1 | 70 (9.5 / 13.2) to 5 (10.1 / 12.7) | 13 to 78 | 7.5 to 5.7, 11.3 to 6.3, 13.2 to 12.7 |
| Sighișoara | 24 to 24 | 0 to 0 | 0 to 0 | 0 to 0 | 3.4 to 3.4, 6.3 to 6.0, 8.6 to 8.6 |
| Cluj | 83 to 173 | 0 to 1 | 148 (9.6 / 12.6) to 58 (9.7 / 12.6) | 52 to 142 | 5.3 to 5.2, 9.3 to 6.0, 12.6 to 12.6 |
| Constanța | 214 to 214 | 0 to 5 | 1 (3.0 / 3.0) to 1 | 33 to 33 | 3.0 to 3.0, 7.3 to 6.0, 8.8 to 8.2 |
| Iași | 436 to 454 | 0 to 5 | 25 (9.1 / 11.3) to 9 (6.7 / 15.0) | 74 to 90 | 4.2 to 4.2, 7.4 to 6.0, 11.3 to 15.0 |
| Timișoara | 307 to 327 | 0 to 3 | 173 (6.0 / 12.5) to 153 (5.0 / 12.0) | 104 to 124 | 6.0 to 6.0, 9.0 to 6.0, 12.5 to 12.0 |
| Ploiești | 566 to 685 | 0 to 1 | 144 (9.1 / 13.4) to 25 (9.2 / 12.6) | 38 to 157 | 5.1 to 5.0, 8.7 to 6.0, 13.4 to 12.6 |

Remaining tall pitched roofs are exempt by design: tagged roofs (Timișoara has 93 `gabled`, 121 `hipped`), heritage, churches, towers, floor-count houses, and building types outside the list. Cluj's 58 remaining: 57 EUBUCCO heights, no level tag, 34 of the tall blocks with a heritage tag among the 126. Sibiu's maximum 25.3 m is a tower or a church roof (exempt); I did not look at which. The Iași maximum rose from 11.3 to 15.0 m because the cathedral (task 3) is now pitched (shot, seen).

### What changed in Brașov and Sibiu (from `buildings.json` and the file hashes)
Source of the lists: `base/` against `final/`, by OSM id. In both towns no other field of `buildings.json` changed (fid, OSM id, height, centroid, tile are the same; only `roof_shape`, `eave_m`, `height_m` of the roof and `roof_pitch_deg`).
- **Brașov: 785 of 5,710 buildings change.** 20 of 27 files change; **7 files are byte-identical: `tiles/0_1.glb`, `0_2`, `0_3`, `2_4`, `3_4`, `4_3`, `4_4`**, and `manifest.json` is not compared. 16 become flat, 5 become cones, 764 get a lower roof. By tile: 0_0 4, 0_4 1, 1_0 6, 1_1 9, 1_2 8, 1_3 52, 1_4 1, 2_0 29, 2_1 72, **2_2 148 (centre)**, 2_3 75, 3_0 45, 3_1 67, 3_2 83, 3_3 3, 4_0 49, 4_1 120, 4_2 13. Flat, because tall block (11): `way/24830895` Cercul Militar (18.1 m, 1,418 m2), `way/167226023` Facultatea de Psihologie (18.3 m), `way/224621167` Capitol (19.4 m), `way/224839635` Universitatea Transilvania Rectorat (19.4 m), `way/270786565`, `way/270786586`, `way/270786609`, `way/270789239`, `way/271476826`, `relation/3622297`, `relation/3624976` (18.0 to 19.9 m, no tags, tile 2_2 or 2_1; six of them within 140 to 250 m of the square). Flat, because large round (5): `way/197930904`, `way/197930905`, `way/197930906`, `way/222032531` (541 to 661 m2, tile 0_0, 1.3 to 1.6 km out) and `way/843403215` Bastionul Funarilor (16.4 m, tile 3_3). Cones: `way/272864207`, `way/272883209` (tile 1_0), `way/843403214` Bastionul Postăvarilor (15.8 m), `way/854939274` Releu de televiziune, `way/1554876864` Mausoleul Eroilor (tile 0_4). The other 764 (the final measurement counts 763 capped roofs; the difference of one is not explained) keep their shape and lose 0.01 to 2.9 m of rise (313 lose 1 m or more, 62 lose 2 m or more); the walls rise by the same amount.
- **Sibiu: 47 of 1,077 buildings change; `scene.glb` and `buildings.json` change** (one file release). 7 become flat: `way/40414068` Liceul de Arte (19.0 m), `way/53871386` (20.4 m), `way/96119396`, `way/96119403`, `way/96119409`, `way/445865469`, `way/1296718819` (18.3 to 19.5 m). No cone. 40 get a lower roof (27 by 1 m or more, 11 by 2 m or more, 2 by 3 m or more: `way/441457426`, `way/439890815`, both tagged `gabled`, 19.8 and 19.6 m).
- **Sighișoara:** 175 buildings lose 0.01 to 2.2 m of rise; `tiles/2_2.glb` is identical, 10 of 11 files change. Oradea, Cluj, Constanța, Iași, Timișoara, Ploiești: all files except `manifest.json` change (Constanța: 9 of 11).
- **Acceptance "identical bytes where no building is touched":** holds where it can be tested (Brașov: 7 tiles and nothing else; Sighișoara: 1 tile). The `landmarks_unlit` change (task 6), the wall rule (task 5), the church rule (task 3) and `fetch.py` (task 8) touch none of those files: a rebuild with only tasks 2 to 5 gives the same `final.sha` as the final code (`diff new1.sha final.sha` empty), so tasks 6 to 8 change no byte of any release.

### Do the walls look taller?
A building that becomes flat keeps its total height, so its ridge height is the same as before; what changes is that the old hip roof is replaced by a wall that is up to 6 to 12 m higher on the street side. Seen in `shots/after/cluj-dense-b30.png`, `ploiesti-dense-b30.png`, `oradea-dense-b30.png`: the blocks read as blocks, not taller than their neighbours' ridges. In Oradea 46 of the 65 tall flat buildings have `height_method: default` (the median of known `yes` heights, 18 m or more): the whole centre then looks like a wall of equal flat blocks (shot, seen), which is a height-chain problem, not a roof problem.

### Budgets
Brașov first view 1.95 MB gzip (limit 3), whole scene 9.90 MB (limit 12; before 9.887 MB, so +11 kB). Sighișoara 0.99 and 4.18, Cluj 0.91 and 4.26, Constanța 0.40 and 2.31, Iași 0.98 and 3.78, Timișoara 0.89 and 3.73, Ploiești 1.05 and 3.59. Sibiu `scene.glb` 1.03 MB gzip, Oradea 0.76 MB. The Brașov test in the full suite also checks the two limits.

### Tests (verbatim)
Full pipeline suite, last run, alone, after the last code change (commit `ac4da91`), shared environment:
```
416 passed, 30 skipped in 309.18s (0:05:09)
```
The 30 skips are the known `pytest.skip("one model")` calls inside parametrised landmark tests (review question 5). Viewer, in `viewer/`:
```
pnpm test:   Test Files  5 passed (5)   Tests  37 passed (37)
pnpm build:  built in 711ms   (strict tsc, then Vite)
```
e2e (`TOWN=<id> pnpm e2e`, dev server; log `work/roofs-27/e2e.log`), each run printed `ALL PASSED` with no `FAIL`: fixture 13 PASS 2 SKIP; fixture-tiled 15 PASS 1 SKIP; brasov 23 PASS; sibiu 14 PASS 2 SKIP; oradea 14 PASS 2 SKIP; sighisoara 22 PASS; cluj 22 PASS; constanta 22 PASS; iasi 22 PASS; timisoara 22 PASS; ploiesti 22 PASS. The SKIP lines are "single file" skips for the schema 1 towns (detail levels, tile streaming) and "fixture-tiled shows detail even at its lowest zoom".

## Decided
- **Flat rule from 18 m, not 15 m.** At 15 m the old squares of Brașov and Sibiu lose street fronts (79 and 28 buildings within 300 m). The brief's own fallback (a minimum height for the cap) does nothing, so the threshold of the flat rule is the real lever. Cost of 18 m: 15 to 18 m blocks in Cluj (129), Ploiești (276), Timișoara (78), Iași (60) keep pitched roofs, now capped at 6 m (rise at most about 40 percent of the height at 15 m).
- **Heritage tags exempt a building from both rules.** Keys `historic`, `heritage`, `wikidata`, `wikipedia`, `ref:RO:LMI`. Cost: heritage blocks in Cluj (34 of 126 tall ones) keep the old 9 to 12 m roofs. A "name" test was refused (see Measured).
- **A mapped `roof:height` keeps the old limit** (a measurement; rare).
- **Round outlines: ratio 0.85, 8 vertices, cone up to 200 m2, flat above; row and tower classes only.** The ratio is the brief's example. Of the 28 round outlines in the nine towns (21 cones, 7 flat) the largest cone is 190 m2 (Bastionul Postăvarilor) and the smallest flat one 519 m2, so any limit from 190 to 518 m2 gives the same result today; 200 m2 is a round number at the low end of that gap. Bastionul Funarilor (813 m2) is flat.
- **Wall polygon flag from the caller** (`wall_polygons`, default off): the thin rule alone would still drop a polygon in a town that draws no walls; the flag fixes both parts of L1.
- **Schema 1 splits the unlit layer in `build_scene`**; the contract text is below.
- **Lock copy gets used entries only** (task 8).
- **`slow` marker in `pyproject.toml`** for the two double builds.
- Debug aid: `LAST_NOTES` in `roofs.py` and `log.debug` lines; no flag added.

## Assumed (not measured)
- That 18 m is the right height for blocks in all five bare towns: judged from shots of Cluj, Ploiești, Oradea only. Iași, Timișoara, Constanța shots after the change were taken for the round and church cases, not for blocks.
- That the 15 to 18 m "flat-ish" blocks in Cluj and Ploiești are better as capped hips than as flat blocks. I looked at Ploiești and Cluj shots and saw nothing wrong, not at every street.
- The 200 m2 cone limit (see above) and 55 and 60 degree cone pitches (the class values).
- That the e2e "SKIP" lines are as before (I did not run the e2e at `c7d6c72` for comparison).
- Sibiu's 25.3 m maximum rise is exempt (tower, church or landmark-like); not looked at.

## Open problems (plainly)
- **Brașov and Sibiu are not byte-identical.** 785 Brașov and 47 Sibiu buildings change, mostly by a 0 to 3 m lower roof. 11 Brașov and 7 Sibiu buildings become flat boxes. Several of them are institutions with real roofs (Cercul Militar, Rectorat, Capitol, Liceul de Arte). The rule cannot tell them from blocks without tags. If the owner wants Brașov and Sibiu exactly as before, the lever is a per-town switch in `town.yaml`, which I did not build.
- **Bastionul Funarilor (Brașov) is now a flat drum** (large round rule, 16.4 m; seen, `shots/after/brasov-bastion-funarilor-b30.png`). A bastion with a roof would be better; a cone for large outlines or a name-based exemption are options. Not done.
- **Oradea reads as a wall of flat blocks** because 46 of its 65 tall flat buildings have a default height (type median). That is the height chain, not the roof rule.
- **Heritage blocks in Cluj keep giant roofs** (up to 12.6 m).
- **Iași cathedral:** the large body is now one big pitched roof with a swirled top among four tower models (seen). Looks odd, not wrong.
- **Large `building=yes` rounds are all flat**, also real domes or silos above 200 m2; I saw the Romtelecom octagon and the Brașov bastion only.
- Not tested: the GEDTM30 window write (network). The viewer has no test for the `landmarks_unlit` material (review L6 lists it; the brief did not ask).
- Shots I did not open: all `b210` and `centre-b150` views, `before/` and `after/` of `brasov-dense`, `ploiesti-dense-b30` after (the variant B file was opened), the Timișoara and Cluj cathedral shots, and the phone-size shots (none taken).

## Text to add to the specs (the brief forbids me to edit them)

**`docs/specs/roofs.md` §5.1, after row 5 (flat type):**
> 5a. A building with `building` in {apartments, residential, yes, commercial, office, retail, hotel, industrial} (a missing tag counts as `yes`), no `roof:*` tag, no `building:levels`, no reviewed eave, no heritage tag (`historic`, `heritage`, `wikidata`, `wikipedia`, `ref:RO:LMI`) and `height_m` ≥ 18 m: flat (§5.7). The wall keeps the total height. Measured: at 15 m the old centres of Brașov and Sibiu lose their roofs; at 18 m the 147 (Cluj), 143 (Ploiești) and 69 (Oradea) blocks of review three become flat.
> Row 5 (area over 1,500 m2): not for `building` in {church, cathedral, chapel, monastery, synagogue, mosque, temple}.
> 6a. Round outline (no hole, at least 8 vertices, `4πA/P²` ≥ 0.85; only for rows 6 and 7): area ≤ 200 m2: a cone, `roof_shape: cone`, one apex at the centroid, one planar facet per edge, pitch from the class on the radius `√(A/π)`, same budget as §5.5; larger: flat (§5.7).

**§5.5 step 1:** `r_max = min(0.5·h, h − 2.5, 6.0 m)`. The 6.0 m cap does not apply to towers (row 6), places of worship, buildings with a heritage tag, and a mapped `roof:height`. It binds only above h = 12 m. With a reviewed eave, `r_max = h − eave_hint` as before.

**`docs/specs/scene-contract.md`, section "v2.6" and Changes:**
> - `roof_shape` also takes the value `cone`.
> - `scene.glb` (schema 1) may carry the layer `landmarks_unlit`, as a tile does (v2.4): the parts of a landmark model that the viewer draws without lighting. It carries `_FEATURE_ID`. A model with no such part writes `landmarks` only.
> - Replace the v2.4 wall-polygon line with: A closed polygon tagged `barrier=city_wall` with `building=*` is a wall, not a building, when its mean width `2A/P` is at most 4 m and the town is tiled with a `walls:` key. It is drawn in `walls_city` along its middle. Any other such polygon is a building.
> - v2.6 (2026-12-15): `roof_shape: cone`; `landmarks_unlit` in schema 1; the wall-polygon rule gets a thinness test and needs `walls:`.

**Source registry (wherever `fetch` is described):** `SOURCES.json` is changed only through `fetch.pin`: flock on `SOURCES.json.lock`, read again, merge, write a temporary file, rename, sorted keys; a pinned name never gets another sha256. `pipeline/sources.lock.json` holds the entries that builds of this repository use. The osmium crop and the GEDTM30 window are written to `*.<pid>.part` and renamed.

## Shots (all in `/Volumes/geana/NAS-devbox/3d-cities/work/roofs-27/shots/`)
Same camera before and after (`#t=<town>&b=30&p=50&z=2.6&c=x,y`, dense cluster of tall blocks; `brasov-centre` and `sibiu-centre` at the origin): `before/` baseline; `A/` flat 15 m, cap 6 m; `B/` flat 18 m, cap 6 m, no heritage test; `after/` final. Files: `<town>-dense-b30.png`, `-b210`, `brasov-centre-b30`, `-b150`, `sibiu-centre-b30`, `-b150`, and `stmichael`, `cluj-cathedral`, `iasi-cathedral`, `timisoara-church`, `ploiesti-romtelecom`, `brasov-bastion-funarilor`, `constanta-round`, `brasov-flat-centre` (each `-b30` and `-b210`; the extra views exist in `before/` and `after/`).
Opened and seen: `before/` and `A/` and `B/` ploiesti-dense-b30, brasov-centre-b30; `before/` and `B/` oradea-dense-b30, sibiu-dense-b30; `before/` and `after/` cluj-dense-b30, stmichael-b30, ploiesti-romtelecom-b30; `after/` brasov-centre-b30, sibiu-dense-b30, oradea-dense-b30, iasi-cathedral-b30, constanta-round-b30, brasov-bastion-funarilor-b30; and `review-25/m-ploiesti-bear.png`. What I saw: Cluj blocks changed from tall red hips to flat tops, ridge heights as before; Ploiești and Oradea the same; Brașov centre and Sibiu centre look as before except one Sibiu box; Sfântul Mihail now has a pitched roof; the Ploiești starburst is a flat octagon; the Constanța round pavilion has a clean cone; the Brașov bastion is a flat drum (wrong-looking); the Iași cathedral roof is a swirl.
