# Backlog

Statuses: `[ ]` open, `[~]` in progress, `[x]` done, `[-]` dropped.

## Pilot: Brașov, 500 × 500 m around Piața Sfatului

- [x] Research report, height audit, pilot decision (`docs/pilot-decision.md`).
- [x] Scene contract v1 (`docs/specs/scene-contract.md`).
- [x] Oversee briefs 01–08 (2026-12-10 to 2026-12-11).
- [x] Brief 01: build pipeline, first version (`docs/briefs/01-pipeline.md`).
- [x] Brief 02: Three.js viewer (`docs/briefs/02-viewer.md`), tested on the fixture only.
- [x] Viewer screenshots on the real `brasov` release.
- [x] Brief 03: specs for roofs, landmarks, terrain (`docs/specs/`).
- [x] Brief 04a: roofs v2 and terrain v2 (`docs/briefs/04a-roofs-terrain.md`).
- [x] Buried uphill walls in Brașov: floor rule with plinth. Over 3 m: 1 detailed, 13 context.
- [ ] Roof pitch: 161 of 300 roofs get a lowered pitch, because the EUBUCCO height is taken as the total height. Check on real houses whether it is the eave height.
- [x] Brief 04b: parametric landmarks (`docs/briefs/04b-landmarks.md`).
- [x] Brief 05: repeat in Sibiu (`docs/briefs/05-sibiu.md`). Zero engine changes.
- [x] Size target: the contract now sets 3 MB of gzip transfer. Sibiu is 3.45 MB raw, 1.06 MB gzip.
- [ ] Terrain checks T2 and T6 name Brașov values. Make them town-neutral (spec change).
- [ ] Sibiu landmarks (Turnul Sfatului, cathedral polish) and the dormers called "the eyes of Sibiu".
- [x] Brief 06: viewer polish for real towns (`docs/briefs/06-viewer-polish.md`).
- [x] Opus review of pipeline and viewer (`docs/reviews/2026-12-10-opus-review.md`).
- [x] Brief 07: pipeline fixes from the review, floor rule on slopes (`docs/briefs/07-review-fixes-pipeline.md`).
- [x] Sibiu fails the new burial check T7: 97.8% of detailed buildings at most 3 m into the slope, limit 98% (10 of 452 over). A floor cap of 3.0 m gives 99.1%. Fixed by the steep-ground floor rule in brief 16 (99.8%).
- [ ] Review F15: the pipeline report said 588 EUBUCCO matches, the current code gives 585 of 595. Cause not found.
- [ ] The Brașov build tests rewrite `SOURCES.json` on the NAS and `pipeline/sources.lock.json` on each run.
- [x] Brief 08: viewer fixes from the review (`docs/briefs/08-review-fixes-viewer.md`).
- [ ] Review findings still open: F13, F14 (report wording), F21 (no test for links across OSM updates).
- [x] Brief 09: Brașov wider area, 2.5 × 2.5 km in 25 tiles with an overview and forest (`docs/briefs/09-brasov-wide.md`).
- [x] Brief 13: far-zoom detail levels, richer overview, robust viewer checks (`docs/briefs/13-wide-lod.md`).
- [ ] Wide scene: a reloaded tile is fetched again (no in-memory cache); a click at far zoom loads a tile with a visible pop; no trees on the hills in the overview.
- [x] Brief 14: height transfer by area, EUBUCCO-only footprints, Oradea builds (`docs/briefs/14-height-transfer.md`). Oradea is only partly solved.
- [ ] Oradea: 331 of 539 buildings have a default height. Options: a default by footprint-size class (changes the default rule of every town), the Oradea municipal layer of 275 historic buildings (no licence), or local review.
- [x] Oradea: the river has no bed and the bridges are flat strips on the water. Needs a bridge and embankment rule. Done in brief 24 (bridge decks).
- [-] Test the EUBUCCO fill on a town where OSM lacks outlines (for example Mediaș). Oradea had only 52 fill buildings. Dropped: no new towns for now (owner, 2026-12-16).
- [x] Brief 15: Opus review of the wide scene (`docs/reviews/2026-12-11-opus-review-wide.md`): 0 high, 5 medium, 12 low.
- [x] Brief 16: review fixes, floor rule for steep ground, town walls, roof tones, ground colour, the sign on Tâmpa (merged `0f1f640`).
- [x] Plinths of 3 to 5 m on steep slopes stay (owner accepted the floor rule of `terrain.md` §11, 2026-12-15).
- [ ] Landmark fixes L10 (Poarta Ecaterinei turret base) and L11 (bastion ring roof slope) were judged from screenshots only, not against photos.
- [x] Brief 17: Opus specs for two Brașov churches and the Sighișoara landmarks.
- [x] Brief 18: Sighișoara (tiled 1.5 km, 12 landmark models), two more Brașov churches, the corrected sign (merged `c0a9377`).
- [x] Brief 19: landmark heights against ten INP scans, building heights against the Urban Atlas raster (`docs/briefs/reports/19-height-checks.md`).
- [x] Brief 20: landmark corrections from the scans (Casa Sfatului top 49 m), white sign, the Sighișoara buried wall polygon (merged `7a2a05b`; the agent died with the session, the overseer verified).
- [x] Brief 21: height evidence (`docs/briefs/reports/21-height-evidence.md`). EUBUCCO is not shown to be too high overall, and no rule is justified. The "compressed" reading was withdrawn by review three.
- [x] Brief 22: polish of Brașov and Sighișoara (merged `ac3bd38`).
- [ ] Parish house on Piața Sfatului: the roof behind the facade is a flat grey assumption. Model it from a Commons aerial photo.
- [ ] Brașov walls: 9.0 × 3.5 m from scan stubs; published values near Tâmpa are 12 × 4.3 m. The Graft bastion scan (not downloaded) could settle the north side. Cetățuia walls are assumed.
- [x] Brief 23: bare builds of Cluj-Napoca, Constanța, Iași, Timișoara, Ploiești (`docs/briefs/reports/23-five-towns-bare.md`). Nine towns build.
- [x] Brief 24: sea, bridges, rails and trams, small towers (merged `ed31df7`, contract v2.5). Rule 6 (squared outlines) measured and dropped; rule 4 moved to brief 28.
- [ ] Bridges: ramps ignore buildings (Cluj, Strada Horea); a separate road under a ramp is hidden; a quay road under a river bridge raises the deck to 4.5 m; Ploiești has a 17% deck grade.
- [ ] Sea: the waterline is jagged in harbours (10 m terrain mesh): cut the terrain mesh along the coastline. A scene wholly at sea gets no sea.
- [ ] Rails read like roads at mid zoom (Sighișoara): darker ballast or sleepers. Timișoara: the Bega is outside the 1.5 km box; consider a wider or shifted scene.
- [x] Brief 25: third Opus review (`docs/reviews/2026-12-15-opus-review-three.md`): 1 high, 5 medium, 9 low.
- [x] Brief 26: calibration sheet records the roof; the script compares floors with the eave (`docs/briefs/reports/26-calibration-sheet-roof.md`).
- [x] Brief 27: roof cap, large churches, round outlines, wall thinness, unlit parts in single-file towns, safe `SOURCES.json` (merged `8180153`, contract v2.6, `roofs.md` §10), plus overseer corrections: grey flat roofs, no flat-block rule in the old core or from a default height.
- [ ] Waits for owner (optional): which tall Brașov buildings outside the old core have a real pitched roof? Now flat: Cercul Militar, Capitol, Facultatea de Psihologie, and one unnamed block. Add the OSM id to `roofs.keep_pitched` in `towns/brasov/town.yaml`.
- [ ] Roofs: the old-core radii (Brașov 400 m, Sibiu 300 m, Oradea 300 m) are assumed. Sighișoara, Cluj, Timișoara and Iași have old cores too; set a radius when a flat block shows there.
- [ ] Heritage blocks in Cluj keep roofs up to 12.6 m (heritage exemption from the 6 m cap). The Iași cathedral has one swirled hip roof.
- [x] Brief 28: a building with parts is one group: `parent` and `groups` in `buildings.json`, group selection in the viewer (merged `e4e994b`, contract v2.7). No `fid` changed.
- [ ] Groups: the card height is the tallest piece, which can be a small roof tower (Timișoara theatre 34 m); show the height of the largest piece too. No direct way back from a piece to its group. 126 raw parts in Sibiu and 77 in Timișoara are not drawn: trace why.
- [ ] Sighișoara looks: footpaths on wooded slopes are too loud (colour and width); steeper Saxon roofs for citadel houses; gate buildings under the clock tower; the hill reads as a plateau with 30 m terrain (needs a finer terrain source or an exaggeration rule; do not exaggerate without the owner).
- [x] Brief 30: landmark specs for the new towns (`docs/specs/landmarks-new-towns.md`): 4 adequate of 55 surveyed.
- [x] Brief 32: four landmarks (Sfântul Mihail, Catedrala Mitropolitană Cluj, Sfânta Maria Regină Iași, Domul Timișoara) and the Timișoara scene shift, merged.
- [ ] Landmarks, polish: the Dom front (dark roof triangle wider than the curved gable; bell-shaped caps); drum arcade of the Cluj cathedral; the Timișoara Orthodox Cathedral is in the scene as a block (heights conflict: 80, 90.5, 96 m). Compare the four models with Commons photos (not done).
- [ ] Flaky: `test_two_builds…[ploiesti]` failed once under CPU load (brief 32). Do not run the suite beside browser tests.
- [ ] Later (owner, 2026-12-16): Iași scene. The Palace of Culture lies 308 m outside. Option A: 2 km scene, 16 tiles, 3,211 buildings (was 2,255). Option B: keep 1.5 km, move the centre, lose 6 named buildings in the north.
- [ ] Landmarks, next round: candidates with a published height but unviewed photos: Franciscan church (52.25 m) and Unitarian church (48.5 m) in Cluj, Hunchiar mosque (24 m) in Constanța, Palace of Culture (55 m) in Iași. Graft and Cetățuia in Brașov: INP scans exist (Commons, CC BY 4.0), not measured. Constanța Casino and Ploiești Palace of Culture have no published height: a local measurement or the institution could give one.
- [x] Brief 29: looks batch, merged (trails, rail lines, shore clamp at Constanța, parish house roof, main height on the group card, forest cones in the overview; contract v2.8). Old-core pitch: measured, no change (verified limit in `roofs.md` §10).
- [ ] Looks, left from brief 29: the group main height is wrong for a low base under a tower (Hotel Continental, Timișoara: 7 m shown); no sand tone on beaches; no sleepers on rails; blurry forest edge in the overview; paved stairs in a wood drawn as an earth line. The parish house roof (34°, clay) is an assumption: no photo shows it.
- [ ] Waits for owner: fill `docs/calibration/brasov-floor-counts.csv` for 40 Brașov buildings (floors to the eave, roof type, floors in the roof, one photo each; about 2 hours on foot; steps in `docs/calibration/README.md`). Then run `python3 scripts/fit_calibration.py docs/calibration/brasov-floor-counts.csv`. It is the only independent test of the untagged building heights.
- [ ] Tall blocks: EUBUCCO gives nothing above about 30 m. Oradea blocks of 8 to 11 levels may read 4 to 8 m low (weak tags). Test the EUBUCCO `floors` field as a second source for untagged buildings.
- [ ] Oradea default heights: a rule by footprint area (`h = -25.76 + 7.385 ln(area)`, 6 to 30 m) agrees with EUBUCCO matches better than the constant default (median 2.23 m against 6.15 m), but it copies the EUBUCCO bias. Not applied. Related (brief 21): Oradea outlines of 800 m² or more read about 5 m too high in three sources; not applied without field counts.
- [ ] Turnul Alb: the scan top (20.7 ± 0.7 m) is 3.7 m above the model, but the ground level under the tower is uncertain by about 3 m with 30 m terrain. Needs a ground reference.
- [ ] OSM omits the Adormirea transept (2.1 to 2.6 m each side). An upstream OSM edit is the owner's choice.
- [x] Wide scene: burial check T7 passes 95.4% of buildings (limit 98%); 261 buildings over 3 m. Steep ground on 30 m terrain. Fixed in brief 16 (99.5%, 30 buildings over 3 m).
- [ ] Wide scene: the forest cap of 10,000 trees is hit, so trees are thinned.
- [x] Brief 10: `docs/data-sources.md`, 49 sources, matrix of 66 towns.
- [x] Test the INP scans of Brașov monuments (Sketchfab, CC BY 4.0, 35 models) against the parametric landmark models. Done in briefs 19, 20 and 22.
- [x] Compare EUBUCCO heights with Urban Atlas Building Block Height 2021 for Brașov and Sibiu. Done in brief 19; the raster is a verified limit.
- [x] Next town candidates by measured readiness: Sighișoara (100%), Cluj-Napoca (93%). Done: both build. No further towns for now (owner, 2026-12-16).
- [x] Brief 11: landmark specs for the wider Brașov (`docs/specs/landmarks.md` Part 2).
- [x] Brief 12: eight landmark models in the wider Brașov (`docs/briefs/12-landmarks-wide.md`).
- [ ] Further landmark candidates (`landmarks.md` §15.1): Bastionul Graft, two churches, the "Brașov" sign on Tâmpa, Cetățuia, one shared wall-tower model, the cable car stations.
- [ ] Style comparison: plain extrusions, pitched roofs, voxels, four bearings each.

- [ ] Viewer e2e: the check "view glides on after the flick" failed once on Sighișoara and passed on two reruns. Make it independent of frame timing.

- [x] Brief 31: deploy script for a static host (`scripts/deploy.sh`, `docs/deploy.md`). Nothing uploaded.
- [x] First view inside 3 MB in all nine towns (brief 37; measured 1.00 to 2.81 MB at 1280 × 800, 0.48 to 2.09 MB at phone size); e2e check added; windows off under the source overlay.
- [ ] First view, left: the Brașov overview is 1.66 MB (forest cones): a slimmer overview needs a pipeline change. The 3 s idle time before the other tiles load is a guess. The home view shows overview volumes at its edges for up to 3 s.
- [x] Waits for owner: the first upload. Needs `~/.3d-town-deploy.env` with a dedicated DreamHost folder, and a yes for `scripts/deploy.sh --go`. A password on the folder is one commented block in `scripts/htaccess.template`. **Closed 2026-12-17:** the preview at `lab.gov2.ro/ro3d` is live behind a password; uploads on 2026-12-15, 12-16 and 12-17.
- [ ] Deploy: prune backup folders on the host; close the update gap with a release-named folder; check the DreamHost Apache modules after the first upload (`curl -I` commands in `docs/deploy.md`).

- [x] Brief 33: shader windows spike, merged behind `?fx=win` (off by default). Try `http://localhost:5173/?fx=win#t=cluj` at street zoom.
- [x] Waits for owner: windows on by default? If yes, the clean version needs: a wall origin and length per face so that windows are centred and not cut at corners (pipeline attribute, contract change); a building class or floor count (no windows on sheds and halls; taller floors in old houses); the shader off under the height-source overlay; a line in the credits that facades are illustrative; a check on a phone for frame time and flicker. Steps 2 and 3 of the surface proposal (roof material, facade class) follow. **Closed 2026-12-17:** the owner said yes, "until a better solution"; windows are on by default.

- [x] Brief 34: orthophoto colour spike (`docs/briefs/reports/34-spike-orthophoto-colours.md`; pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/spike-34/`). The 1.5 m photo is hazy and blue: it does not give true roof colours.
- [x] Waits for owner (look at `pic1_centre.png`, `pic2_district.png`, `pic3_ground.png`): overseer's reading is no roof colours from the photo. Open, narrower uses: a tile or not-tile class that picks the palette family; a low-weight ground tint for unmapped gardens. Test on a second town before either. **Closed 2026-12-17:** the owner chose detail from aerial imagery; roof colours are on in nine towns.
- [ ] Partner request, later: the 20 cm ANCPI orthophoto, for draped roof texture.

- [x] First upload: private preview at `lab.gov2.ro/ro3d` (login required; owner's request, 2026-12-16). Later public address planned: `3d.gov2.ro`. Each further upload needs the owner's yes.
- [x] Waits for owner: create the password file on the host (`htpasswd -c ~/.htpasswd-ro3d <user>`); then the overseer checks compression and cache headers on DreamHost. **Closed 2026-12-17:** the file exists on the host. Do not run `htpasswd -c` again: it overwrites.

## Owner direction, 2026-12-16

- Owner, 2026-12-16 (later the same day): windows on by default "until a better solution". The project will get as much as possible from aerial imagery and other usable data, with an automated detail extractor. Iași scene change: later.
- [x] Brief 35: aerial sources and extractor design (`docs/specs/aerial-extractor.md`, `docs/briefs/reports/35-aerial-sources.md`). Found: MApN `Ortofoto/RGBS42S70`, about 0.5 m, all nine towns.
- [x] Brief 36: `aerial-1` merged; roof colour from the 0.5 m photo, on for Brașov and Timișoara (contract v2.10). Trusted 59% and 54% (target 70% missed).
- [x] Waits for owner (look at http://localhost:5173/ and at `work/aerial-36/shots/*-trip.png`): keep the aerial roof colours on? Overseer's reading: Timișoara is closer to the photo; the west side of the Brașov centre came out pale peach where the photo is dark brown-orange. **Closed 2026-12-17:** superseded by briefs 38 and 50; the colours stay on.
- [x] Brief 38 (`docs/briefs/38-aerial-colour-tuning.md`): aerial roof colour tuned and merged (2026-12-16). Audit of 120 roofs by an agent's eye: acceptable colour on 67 of 105 before, 79 after. On in Brașov, Timișoara, Sibiu, Oradea, Cluj (trusted share 62%, 57%, 79%, 77%, 63%). Overseer compared Cluj with the photo: the centre is tile red and brown almost everywhere; the grey roofs of the old palette were wrong there. Same check for Sibiu (2026-12-17, centre of the pinned photo): the old town is tile red and brown, with very few grey roofs; the cathedral roof reads dark in the photo and dark grey in the scene. The open risk of report 38 (real grey roofs turned red) is not confirmed in either town.
- [x] Aerial fit for Sighișoara, Iași, Ploiești (brief 50, 2026-12-17): the fit also trusts a sharp score peak (at least 1.08). Shifts +1.5/0.0, +0.5/+0.25, −0.25/−0.5 m. Roof colour, trees and yard green are on. Trusted share 29%, 19%, 23%.
- [x] Aerial: Constanța on with a channel gain against a green cast (brief 50): trusted 13% → 51%. The flight is also clipped on 33% of the roofs; the agent switched it on against the brief, because the clipped roofs are pale flat roofs. Overseer accepted after a look at the overview; one line in `town.yaml` switches it off.
- [x] Aerial shift per block (brief 53, 2026-12-17): a bilinear field of 300 m block shifts, used by roof colour and by trees and green. All nine towns changed; the field differs from the scene shift by 1.6 m (Sibiu) to 5.0 m (Timișoara). Contract v2.19.
- [x] Timișoara photo step diagnosed (brief 55, 2026-12-17, no code change): a jump of about 8.5 m in the north shift along a wobbly line near y = 120 to 280 m, plus a ramp south of it. No seam is visible in the photo. Assumed cause: roofs lean away from the nadir of two photo frames. Cluj has a 5.5 m step in its east shift.
- [x] Shift field that follows a jump (brief 56, 2026-12-18): 150 m blocks, ±10 m search with a pull to the scene shift, no refusal or fill across a jump. Timișoara north of y = 300: median 2.61 → 0.59 m against the strip fits; buildings over 2 m: 146 → 27 of 254. No town has a higher median.
- [ ] Shift field, weak points: (1) the pull constant 0.02 is tuned on nine towns and is sensitive (0.01 fails Sibiu, 0.03 fails Timișoara): a new town needs the overlay check. (2) Cluj: two touching blocks east of Piața Unirii (x 0 to 150, y −150 to 150) have east shifts of 8.0 and 9.5 m, perhaps a false peak; the overseer's overlay is not conclusive at 0.5 m. (3) Crowns with over 20% on a footprint rose in Brașov (575 → 622) and Sighișoara (660 → 681); cause not known. (4) `scripts/step55_resid.py` reads the `[x, z]` centroid as `(x, y)`: its north bands are mirrored; fix or delete it.
- [ ] Aerial: a shift that depends on building height (relief displacement) is the physical model behind the jumps; not tested. It needs heights that are better than the default for most buildings.
- [ ] Aerial: the block size and the outlier limit (300 m, 3 m) rest on nine towns and one pass. Crown overlap with footprints rose in Iași (771 → 797) and Oradea (54 → 60) with the field: not examined.
- [ ] Aerial: Iași and Ploiești have a trusted share of 19% and 23% (roofs under trees, sheds). Check the vegetation limit (30% of the roof).
- [ ] Aerial: check the large dark-brown flat roof in Constanța against the photo. Relief displacement on the Sighișoara citadel hill is not measured.
- [~] Roof-solver timeout made a build depend on machine load (found by brief 50: the Ploiești two-builds test failed with 2 timeouts in the log; alone it passes with 0 timeouts, 2,398 solver calls). A timeout gives a fallback roof, so the bytes differ. Fix 2026-12-17: one retry with six times the limit (`roofs.py`). Not proved under load: the failure was not reproduced on purpose. `test_wide_brasov_is_tiled_stable…` failed once in the same runs and passed alone.
- [ ] Aerial: Brașov trusted share is 62%, under the 70% target.
- [x] Roof shape hint from colour (brief 44, 2026-12-17): a trusted red or brown aerial roof colour is not made flat by area, levels or the tall block rule. 147 buildings in five towns become pitched (Cluj 91). Eye check on 47: 0 wrong, 5 unclear. Contract v2.13 (`roof_reason`).
- [x] Roof hint audit (brief 45, 2026-12-17): the 100 changes not yet compared were judged against the photo with the outline drawn (`docs/calibration/roof-hint-audit.csv`): 83 pitched, 1 flat (Timișoara fid 64, a panel tower), 14 mixed, 2 unclear. Cluj tall block group: 48 pitched, 0 flat, 8 mixed, 1 unclear. The rule stays.
- [ ] Roof hint follow-ups: 14 mixed roofs (a pitched rim with a flat part; Cluj 276 is mostly flat, Brașov 3 Cercul Militar has a flat middle); Timișoara fid 64 is flat and drawn pitched; `heights.is_flat` still treats the changed buildings as flat when it picks the height method; the viewer does not show `roof_reason`.
- [x] Aerial module 2, trees and yard green (brief 43, 2026-12-17): on in the five towns with roof colours. Trees kept: Brașov 2,645, Timișoara 1,385, Cluj 1,077, Sibiu 193, Oradea 176. Tile growth +8.3% to +8.7% gzip; first view under 3 MB. Contract v2.14.
- [x] Aerial crowns as GPU instances (brief 46, 2026-12-17): 9 to 10 gzip bytes a tree (was about 170). All candidate crowns are kept: Brașov 9,241, Timișoara 4,884, Cluj 3,829, Oradea 714, Sibiu 700. Tile growth +7.5% to +8.1% gzip. Contract v2.15.
- [x] Aerial trees, false crowns (brief 46, 2026-12-17): no crown or yard green on pitches, tracks, pools, fountains and water; a roof test (smooth, weakly green) removes 2 to 10% of the crowns.
- [x] Yard green as a terrain tint (brief 48, 2026-12-17): a 1 m palette PNG on the terrain of each tile. All yard green found is kept (Brașov 97.6%): Brașov 957,480 m² (was 237,043), Cluj 280,365, Timișoara 278,035, Oradea 45,456, Sibiu 37,252. Module growth +2.7% to +3.9% of the release. Contract v2.16.
- [ ] Yard green tint, not verified: a yard that crosses a tile border (a step of up to 1 m is possible); steep yards (green times rock tint); frame time and GPU memory of one 500 × 500 texture a tile; pictures of Timișoara and Oradea.
- [x] Yard green mask closed (brief 49, 2026-12-17): gaps up to 3 m and holes up to 60 m² fill; green kept +8.4% to +11.2%; the Brașov wall meadow reads as one surface. Contract v2.18.
- [-] Ground tint classes (paved, bare) from the photo: built behind `aerial.ground_tint`, left off (brief 49). Reason: blotchy 1 m patches where cars stand; pale roofs of buildings that OSM lacks read as paved (8 of 9 wrong patches in Timișoara). Eye check, 40 each: Cluj paved 23 right / 5 wrong / 12 unclear, Timișoara paved 16 / 9 / 15. To reopen: a roof test for unmapped buildings and stronger smoothing, or sharper imagery.
- [x] Aerial crown checks (brief 47, 2026-12-17): thresholds stay. Roof test: 22 to 25% of the removed crowns are real trees (1.6 to 2.7% of all real crowns); most removals are shadows. Crowns over footprints: under 0.7% of kept crowns are false. Frame time: no measurable difference with the crowns on (headless, under load).
- [ ] Aerial trees, still not checked: roof-test removals in Timișoara, Cluj and Sibiu; frame time on a phone or a real GPU; the Sibiu hall patch (77 m², accepted: the threshold that removes it costs 12% of the green and 85 crowns). Crowns near kerbs of narrow streets.
- [x] e2e: the missing-town step waited 120 s in every run (brief 47 found it); fixed, a Cluj run takes 83 s (was 201 s).
- [ ] Aerial trees, validation is weak: 7 to 19% of OSM tree points have a detected crown within 3 m. A shift scan in Sibiu gave a best offset of about (+1.5, +3) m: fit a second shift on vegetation, or match by overlap and not by centre distance.
- [ ] Viewer: all crowns use one mesh, scaled; groups look alike. A second crown shape would help.
- [x] First view loaded the whole town on a slow link (brief 51, 2026-12-17). It was a viewer defect, not a flaky check: the first view ended 3 s after the first frame, also while the first tiles still loaded. Now the 3 s start when the first tiles have loaded. Cluj at 300 KB/s: 9 tiles and 4.97 MB before, 3 tiles and 2.47 MB after. Not verified: a real phone; the built viewer (`PROD=1`); a tile request that never ends.
- [ ] Manifest `built` field differs between two builds, so `manifest.json` fails a plain byte compare. Use `SOURCE_DATE_EPOCH` or exclude the field from the rule.
- [ ] Aerial extractor, next modules in order: trees and yard green, ground tint, footprint-error report, ridge-direction report (spec section 8).
- [ ] Waits for owner, before any publication: a one-line request to AIGA (MApN) to confirm that CC BY 4.0 covers the `RGBS42S70` service. The pilot uses it on the dataset page's licence (overseer's decision, assumed).
- [ ] Partner requests, later: ANCPI 1 m surface model of Brașov and the 20 cm LAKI II orthophoto of Bihor: the only data route to hip roofs and dormers.
- [ ] `docs/data-sources.md`: apply the remaining corrections of report 35 (§5.5 Panoramax count 92 against 188, KartaView restricted; §5.8 new Google clauses; rows for APIA, Copernicus VHR, OpenAerialMap).
- [x] Windows on by default; `?fx=off` turns them off; credits line added.
- [x] Brief 39: clean windows merged (contract v2.11): bays centred on wall runs, classes, no windows on party walls, sheds or churches; stone plinth.
- [x] Rebuild of the nine towns after brief 39 (done with brief 38, 2026-12-16): build reports carry the right `level` and `reason`; two builds of each town are identical except the `built` line of the manifest; full pipeline suite on `main` before the merge: 490 passed, 30 skipped.
- [ ] Windows, left: old-core bays in Brașov are less dense than planned (class 2 needs the pitched-roof flag); landmark models look bare beside windowed neighbours (Casa Sfatului, Sf. Mihail, the Sighișoara clock tower, the parish house): add painted openings to the models; windows are flat, not recessed.
- [x] Painted openings on the landmark models, first three (brief 52, 2026-12-17): Casa Sfatului, the Sighișoara clock tower, Biserica Neagră. Spec `landmarks.md` §25.
- [x] Painted openings on Biserica din Deal and Biserica Mănăstirii; round heads on the clock tower portals (brief 54, 2026-12-17). First view of Sighișoara 2.80 MB.
- [ ] Painted openings, left. Brașov (brief 59): Sf. Nicolae, Poarta Ecaterinei, Poarta Șchei, Bastionul Țesătorilor, Turnul Alb, Turnul Negru, Petru și Pavel, Adormirea, the parish house; round heads for the Casa Sfatului portals. Sighișoara: the wall towers (brief 54 could not tell which face a photo shows; it needs photos with a known direction). Not verified: the clock tower portals after the change (the picture did not show them); the south sides of both churches are assumed from the north rhythm.
- [x] Waits for owner: the raw 3 MiB limit of the 500 m Brașov test scene (`test_release.py`). The scene is 596 bytes under it after the first three landmark models got openings; the next Brașov landmark breaks the test. Options: raise the limit to 3.5 MiB (the first view of the real Brașov release is tiled and is not this file), or change the limit to a gzip size as for the aerial module. Overseer's recommendation: gzip limit, because the download size is what counts. **Closed 2026-12-18:** the owner said "we should be generous with that, go beyond the limit"; the raw limit is 8 MiB.
- [ ] Waits for owner: Google imagery as an extractor input. The overseer does not let agents fetch it: the terms forbid automated extraction, whatever the copyright status of facts. Brief 35 quotes the current clauses; a written licence or permission would change this.

- No new towns for now. Work on the look of the nine towns. Prefer places where adequate data exists.
- Brașov is convincing ("as much as I can tell"). The viewer looks good on the owner's phone.

- [-] Aerial image leads (owner's question, 2026-12-15; checked 2026-12-16, mostly from search snippets: the EEA and ANCPI hosts did not answer): no new open source of 0.5 m or better. (1) The EEA entry "Romanian National Orthophoto Imagery" 50 cm names MApN as originator: probably the image we use already. (2) ANCPI 1:5000 view service (50 cm, from 2005 flights): INSPIRE record states restricted public access and a fee of 125 lei per request. ANCPI records also name a 1:1000 colour orthophoto at 15 cm and a 20 cm product: no open access found. (3) True orthophotos of 320 urban units (cadastre programme): no sign of publication. (4) Open Maps for Europe imagery is 10 m (Sentinel-2). `mapsinitiative.org` not identified.
- [ ] Waits for owner: request to ANCPI for the 15 or 20 cm orthophoto of the pilot towns, on the ground of EU Regulation 2023/138 (high-value datasets): its annex lists orthoimagery, to be published under CC BY 4.0 or less restrictive, through API and bulk download, "at the available spatial resolution"; it applies since about June 2024 (read in a copy of the Official Journal text; date inferred). Romania lists no open orthoimagery under it (country fiche 2025). The owner postponed partner requests; this is the argument for that request when the time comes.
- [x] Waits for owner: yes to upload `main` to the preview at `lab.gov2.ro/ro3d`. The preview holds `5032383` (2026-12-17 afternoon). Missing there: yard green as a ground tint, aerial colours, trees and green in Sighișoara, Iași, Ploiești and Constanța, and the fix for the first view on a slow link (a phone on a slow link now loads the whole town there). **Closed 2026-12-18:** the owner said go; uploaded `bc986b2` on 2026-12-18 (host backup `3d-town-backup-20261218-0147/`).
- [x] Waits for owner: push of `main` (the owner pushes, or says yes). Origin holds `5032383`. **Closed 2026-12-18:** the owner said go; origin `main` = `bc986b2`.
- [x] Landing is an index of the towns; "Scenă de probă" left the menu (brief 57, 2026-12-18, owner request). The landing transfers 353 KB gzip in 23 requests and loads no GLB and no Three.js. `#t=fixture` still opens for the tests.
- [ ] Landing, left: thumbnails use each home view, so Sibiu and Oradea show the scene edge and grey buffer; nine manifests are fetched for two facts (a generated `cards.json` saves about 30 KB and 8 requests); no way back to the index if `towns/index.json` fails to load; focus ring and reduced motion are set in CSS and not looked at; Safari and Firefox not tested. `viewer/scripts/thumbs.mjs` must run after a rebuild that changes the look.
- [x] Switches in the viewer for aerial roof colours, trees and yard green, and the overlay "Sursa culorii acoperișului" (brief 58, 2026-12-18, owner request). Link key `x=roof,trees,green`. Contract v2.20.
- [x] Landing made flat on the owner's word (2026-12-18): no intro text, no card border, shadow, rounding or grey page; a GitHub link and the commit id of the build in the footer.
- [x] Ridge direction from the photo, report (brief 60, 2026-12-18; no roof changed): 5,009 of 12,247 pitched roofs get a confident estimate; 29% of those are 60° or more off the generated ridge. Audit of 60 disagreements by eye: photo right 17, generated right 7, both wrong 6, unclear 30. The photo wins where the generated ridge is a stub under 6 m (14 to 0).
- [x] Openings on nine Brașov landmark models (brief 59, 2026-12-18): +211 triangles, overview +7.9 kB raw, first view 2.75 MB.
- [ ] Brașov landmark openings, left: Bastionul Țesătorilor (loopholes), the parish house (no photo), nave and apse of Sf. Nicolae (curved apse), hill side of Turnul Alb, second dial of Petru și Pavel, belfry and side walls of Adormirea. Not seen in a picture: the Adormirea facade (hidden behind the parish house), the Poarta Șchei plaque colour. The Petru și Pavel window sits on the gable roof surface: check its height.
- [ ] Viewer: the closest zoom (`ZOOM_MAX` 8 in `viewer/src/hash.ts`) is too far to judge landmark openings at street level; the agent of brief 59 raised it locally for pictures. Decide a closer limit, or a separate limit for the picture scripts.
- [x] Deep plots with party walls on both long sides get a ridge along the depth (brief 61, 2026-12-18; `deep_plot_edges` in `roofs.py`, `roofs.md` §5.2 step 5a). 69 roofs change in nine towns.
- [x] Brief 63, four small checks (2026-12-18). The two Cluj blocks with east shifts 8.0 and 9.5 m are real (field on the roof in 10 of 12 buildings, scene shift clearly off in 5, no second peak). `scripts/step55_resid.py` fixed (y = −z). Flat-looking roofs: all from row 7 of the roof class rules. Tower photos with a fixed face found for 6 Sighișoara wall towers; none for Fierarilor and Tăbăcarilor.
- [ ] Shift field, search window: in Cluj the block x 150..300, y −150..0 has its best shift at (10, −1), on the border of the ±10 m search; the field gives (4.0, −2.3). Untested idea of brief 63: retry with ±15 m when the best shift lies on the border. Measure on nine towns with the scoring of brief 56 first.
- [ ] Timișoara north band: the fixed `step55_resid.py` gives a median of 0.62 m and 38 of 254 buildings over 2 m; report 56 gave 0.59 m and 27 of 254. The difference is not explained.
- [ ] Flat roofs, proposal F1 of report 63: `building:levels` ≥ 4 without a trusted tile colour becomes flat (today ≥ 5). 44 roofs in nine towns; in the sample 5 of 5 flat-looking and 0 of 42 others. Small sample, one reader; not built. It changes `docs/specs/roofs.md`. `roof:levels=0` is not a safe flat signal.
- [ ] Sighișoara wall towers: add openings from the photos listed in report 63 (6 towers). First check how the YAML frame (u, v) maps to compass bearing; photo headings may be 10 to 20° off.
- [x] Four new bare towns on the owner's word (brief 64, 2026-12-18): Râșnov, Făgăraș, Alba Iulia, Hunedoara. 1.5 km, 9 tiles each, aerial stage on. The earlier decision "no new towns" ended here.
- [ ] New towns, what they need most (report 64 has the OSM ids): Hunedoara: a model of Castelul Corvinilor (today grey blocks, flat rock), an unidentified grey slab next to the castle, a domed church without an outline, the west third of the window is meadow (move or widen the window). Alba Iulia: the Alba Carolina bastions and curtain walls are missing (check the OSM fortification keys), two cathedrals (way/24040912, way/1450031018) are missing from `buildings.json` (cause unknown). Făgăraș: roofs for the fortress corner towers. Râșnov: the citadel buildings are grey blocks; 8 buildings are buried over 3 m (up to 12.5 m) on the slope; thumbnail 39,048 bytes, close to the 40 KB limit.
- [x] Feasibility of Saxon villages and Yogyakarta (brief 65, 2026-12-18, report only): `docs/briefs/reports/65-villages-and-yogyakarta.md`.
- [~] (claude-md-codebase-documentation, 2026-12-18, brief 66) Viscri as a bare 1.5 km scene.
- [x] Scratch of the Yogyakarta research (`work/feas-65/`, 3.4 GB on the data disk): the owner said keep it (2026-12-18), "we might return later". Do not delete.
- [ ] Google Open Buildings (owner, 2026-12-18: "next we should look into Google Open Buildings"): confirm the licence on the dataset page, coverage, the 2.5D height product (resolution, accuracy claims, years), measure it on the Yogyakarta window against OSM tagged heights, and say what the height chain needs to accept it. Research brief, not written yet.
- [ ] Mountain trails, ski slopes and bike trails: the owner explores this in a separate session (said 2026-12-18). Do not start it here.
- [x] Waits for owner: start the Saxon villages with Viscri? Viscri is the only village rated ready (281 buildings, 99.6% with a usable height). It needs no code as a bare 1.5 km scene. Biertan, Prejmer and Saschiz are one step away (rear barns missing in OSM). Valea Viilor, Câlnic, Dârjiu, Mălâncrav, Richiș, Alma Vii and Copșa Mare are blocked by empty or mismatched OSM. **Closed 2026-12-18:** owner said "start Viscri"; brief 66.
- [x] Waits for owner: Yogyakarta. Footprints are complete (8,947 buildings in 1.5 km), but no open height source works (3D-GloBFP gives about 4.7 m for almost every building; Google 2.5D is excluded by the project rule) and no open orthophoto exists. Recommendation of report 65: not now; first `heights.default_m` and an English text table, then a bare scene as a porting test (about half a day of agent work). **Closed 2026-12-18:** owner said "skip Yogyakarta".
- [ ] Villages, small rules (report 65): a free-standing house gets a hip, Saxon houses have a gable or half-hip to the street; `eubucco_fill` buildings get flat roofs; the walls stage ignores `barrier=wall` (six ring walls); barns tagged `building=yes` get windows. Then a spec for one parametric fortified-church family (hall church, west tower, defence storey, ring wall from OSM).
- [ ] Scratch of brief 65: 3.4 GB in `work/feas-65/` on the data disk (Java OSM extract, global 3D-GloBFP file); nothing pinned; delete on the owner's yes, or keep for a Yogyakarta build.
- [x] Waits for owner: a yes for the next push and the next preview upload (landing index, aerial switches, briefs 57 to 60 are local only; origin and the preview hold `bc986b2`). **Closed 2026-12-18:** pushed and uploaded `9ab2362` on the owner's word.
- [ ] Roof ridge, left after brief 61: about 1,300 elongated roofs with a stub or cross ridge need the photo (party wall on one long side 819 + 982 with the both-sides cases taken out, short party piece 295, party only at the ends 263); free-standing hips with a short ridge (1,426) are a design choice. Before a photo rule: a second reader on the 30 unclear roofs of brief 60. The 20 m limit of step 5a was set on three towns; the other six have only 6 changed confident roofs. One changed roof got worse and nobody looked at it. Brief 60 dropped about 24% of the pitched roofs through its ridge definition; report 61 has the corrected baseline (26.3% of 6,599 confident roofs are 60° or more off).
- [ ] e2e, timing: the check "unknown OSM reference: short notice" reads the toast once after the view settles; under load 15+ on Brașov the toast was not visible (once, 2026-12-18; passed twice on rerun). Wait for the toast text, as the other toast checks do.
- [ ] Aerial switches, left: a roof that the tile hint keeps pitched shows the flat grey tone in palette mode (honest A/B, but grey on a pitched shape); overview roofs are matched by exact colour (a wall with the same colour would recolour too; none seen); Sibiu and Oradea (schema 1) not run in a browser by the agent; the yard green switch has no pixel test. Decide the default of each switch after the owner has compared.
- [ ] Waits for owner (look at `http://localhost:5173/#t=sighisoara`): the citadel roofs changed from one vivid red to mixed brown, orange and red from the photo. Closer to the photo, but duller. Keep? `aerial.roof_colour: false` in `towns/sighisoara/town.yaml` restores the old look and keeps nothing else (trees and green need it).
- [ ] Waits for owner (look at `#t=constanta`): Constanța is on with a colour correction although its photo is clipped on 33% of the roofs. Keep? One line in `towns/constanta/town.yaml` switches it off.
- [ ] Waits for owner: five minutes with the preview on a phone after the next upload: does Brașov move smoothly with 9,000 crowns and the ground texture? Frame time is measured only headless on the Mac.
- [x] Bug: `roofs.py` `HERITAGE_KEYS` had only `ref:RO:LMI`; it now accepts `ref:RO:lmi` too (brief 41, 2026-12-17). No roof changes: in the nine towns each building with the monument code also has `heritage=*` (0 buildings with the code alone; counted on the OSM crops). No rebuild needed.
- [x] Baseline check (open in report 38): nine towns built from `main` are identical to the brief 38 releases, file by file, the `built` line of the manifest excepted (brief 41).
- [x] Bug: `TOWN=fixture pnpm e2e` failed on a checkout with no built town: the menu was still open and the second click closed it (fixed in brief 42).
- [x] Porting keys (brief 42, 2026-12-17): `crs`, `osm.url`, `heights.source: none`, `sea.level_m`, `sources_lock`, GLO-30 mosaic; deploy check and the e2e menu step fixed. Nine towns byte-identical. Test town: Luxembourg old town, 500 m, EPSG:32632, 831 buildings (heights: 252 floor counts, 14 tags, 565 default). Contract v2.12.
- [ ] Porting, not verified: a terrain window across a whole-degree line on real tiles; mixed GLO-30 pixel sizes north of 50°; a town outside Europe; a coast outside Romania; adapters for other height files (3D-GloBFP, Overture); `scripts/deploy.sh` with a town without EUBUCCO was read, not run.
- [ ] EUBUCCO licence filter: `heights.load_eubucco` does not read `geometry_source` (two non-ODbL sources, Prague and Abruzzo; no effect in Romania).
- [~] (first version written, brief 40, `docs/guide/`; not tested end to end, no town outside Romania built) Reproduction guide for other people, worldwide (owner, 2026-12-16): `docs/guide/` or a README section that takes a reader from a clean machine to a built town. Contents: the requirements; how to add a town (`town.yaml`, `index.json`); where each source comes from and what replaces it outside Romania and outside Europe (OSM extract from Geofabrik; EUBUCCO covers the EU only, so name the alternatives such as 3D-GloBFP, Overture or the Microsoft and Google open building heights, with their licences and limits; GEDTM30 and Copernicus GLO-30 are global); the projection (the code uses Stereo 70, EPSG:3844: a town elsewhere needs a local metric CRS, so the CRS must become a `town.yaml` setting first); what is Romania-specific in the code (Romanian UI copy, name tests such as "Turnul" and "Bastionul", heritage tag `ref:RO:LMI`); how to write a landmark spec; the licences and attribution of a release. Before writing: run the guide once on a town outside Romania as the test, and list every step that fails. Write it when the look work settles; the data sources document (`docs/data-sources.md`) is the base.

## Area scenes (track T: trails, ski slopes, lifts)

Spec `docs/specs/trails.md`; reports `docs/briefs/reports/T01` to `T04`. First area: Poiana Brașov + Postăvaru, 7 × 7 km.

- [x] Brief T01: feasibility measured (2026-12-18).
- [x] Brief T02: `kind: area`, T1 on open ground, 1,000 m tiles, 20 m grid, forest for each tile (2026-12-18).
- [x] Brief T03: `routes.json`, `places.json`, piste bands, lift supports (2026-12-19).
- [x] Brief T04: viewer: route lines, layer menu, winter look, route card, labels (2026-12-19). Checked in Chrome on a real GPU (Apple M1 Pro): the scene loads, no console error.
- [x] Brief T05: polish batch (lift clearance, winter bands, label collision, elevation profile, route framing, legend, fixture) (2026-12-19).
- [x] Brief T06: own GPX tracks as a private heat overlay (`trails.md` §12; guide `docs/guide/own-tracks.md`), tested with synthetic tracks only (2026-12-19).
- [ ] Own tracks, left: test with real GPX (type codes, jump rule, 200 m trim circle); FIT and TCX; with `--allow-private` the manifest on the host still lists `tracks.json`; frame time with 200 activities in motion.
- [ ] The step between the overview and a loaded tile: the overview has no trees (colour differs by 3 to 4 % only). Design task: a canopy texture or a tree fade.
- [ ] Wider extent: a square of about 16 × 15 km holds the approaches from Brașov, Râșnov and Timișu de Jos (report T01 §A.0). Not measured as a build.
- [ ] Assumed values to check on the ground or on photos: piste band width (30 m), pylon heights, the snow line of the winter look.
- [ ] The other 11 towns were not rebuilt on the branch (Brașov and Sibiu keep their bytes).
- [ ] At the merge to `main`: give the contract section `vA.1` its `v2.x` number; add the area to the deploy list.
- Waits for owner: merge of branch `trails` to `main` (four briefs, towns keep their bytes), then push and upload.
- Waits for owner: bike trails. OSM holds no bike route around Poiana Brașov. Send GPX files of your own rides or of the community (with the author's permission). Platform tracks (Trailforks, Komoot) need your yes for each use (`CLAUDE.md`).
- Waits for owner: your own tracks. The heat layer works with synthetic tracks. To see yours: export activities as GPX, put them in `towns/poiana-brasov/private/tracks/` (git ignores it), and follow `docs/guide/own-tracks.md`. The Strava bulk export also holds FIT files; the importer reads GPX only, and FIT needs a new dependency (your yes).

## Needs a person


- [x] 3D-GloBFP download allowed (owner, 2026-12-15); brief 21 uses it.
- [x] INP licence: no action now (owner, 2026-12-15). The scene holds no scan geometry; the scans were only measured. Ask INP only before shipping simplified copies of the scans.

- [x] Sibiu floor cap stays 2.0 m for now (owner, 2026-12-11).
- [ ] Publication, later (owner, 2026-12-11): use ODbL for the release. A public page needs gzip on the host and the share-alike offer.

- [ ] Recognition test: four of five local reviewers identify the square from two opposite views.
- [x] Phone timing trace on a named mid-range Android phone. Owner opened the viewer on a phone on 2026-12-16: "looks nice". No timing trace was taken.
- [x] Terrain source: GEDTM30 stays for the private pilot (owner, 2026-12-15). Look again before a publication: its record says "use for testing purposes only".
- [x] Casa Sfatului tower height: 49 m (scan 48.65 ± 1.6 m and Wikidata; owner accepted the recommendation, 2026-12-15).
- [ ] Local review of roof pitches and ridge directions on about ten houses.
- [ ] Write to ANCPI for the download address of terrain tiles G12 (Brașov) and G09 (Sibiu), and for LiDAR plans.
- [ ] Partner requests (city floor counts, digital twin geometry, heritage surveys). See `docs/height-sources.md`.

## Verified limits

- [-] Building heights from shadows in the 0.5 m aerial photo (brief 62, 2026-12-18). Reason: the flight date is unknown, so the sun elevation must be fitted from one to five reference objects per town (Brașov 45 ± 5°, Cluj 52 ± 3°, Sibiu 70 ± 8°, Sighișoara no fit); only 5.7% of the Brașov buildings have a clean shadow on open ground, all low; one wall has about 3 m of random error plus a bias of 1.5 to 4 m; the 30 largest disagreements in Brașov are all measure faults. It does not replace or shorten the floor-count walk. Reopen only with a known flight date and time (a computed sun) and a finer photo.

- [-] 3D-GloBFP as a height source (2026-12-15): its polygons are not OSM outlines (1.2 to 1.8 times larger, many merged), a one-to-one match covers 12 to 45% of outlines, and it overestimates 1 to 3 level buildings by 5 to 9 m. Use it only as a second opinion on tall buildings.
- [-] A single linear correction of EUBUCCO heights for all towns (2026-12-15): fitted on two towns, it makes the third worse (Oradea). The sources do not agree on one slope.
- [-] Urban Atlas Building Block Height 2021 as a height source or as a check of single buildings (2026-12-11): 10 m pixels compare only buildings over about 200 m², the raster reads about 2 m low against mapped heights in Sibiu, it has no skill against EUBUCCO in Oradea (rank correlation 0.14), and it cannot tell ridge from eave. Use it only as a hint of bias for each town.
- [-] Area-weighted EUBUCCO transfer as the fix for Oradea: it lifts only 51 of 382 default heights (2026-12-11). 169 outlines sit under merged EUBUCCO blocks whose heights are inflated (median 34 m against 17 m). Do not raise the block-size limit of 2.0 to get more coverage.
- [-] Validation of the transfer against one-to-one matches: circular. The matched polygon dominates the weighted mean, and no leave-one-out case exists (0 of 829 in Sibiu, 0 of 5,665 in Brașov).
- [-] ANCPI terrain for the pilot: `geoportal.ancpi.ro` does not resolve and the tile download links fail (2026-12-10). The product is a 5 m grid from contour lines, not LiDAR. No LiDAR covers Brașov or Sibiu.
- [-] Terrain finer than 30 m from open sources for Brașov or Sibiu: none reachable (2026-12-10). See `docs/specs/terrain.md` §2.
