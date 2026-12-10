# Backlog

Statuses: `[ ]` open, `[~]` in progress, `[x]` done, `[-]` dropped.

## Pilot: Brașov, 500 × 500 m around Piața Sfatului

- [x] Research report, height audit, pilot decision (`docs/pilot-decision.md`).
- [x] Scene contract v1 (`docs/specs/scene-contract.md`).
- [~] (claude-md-codebase-documentation, 2026-12-10, main) Oversee briefs 01–03 and the next phases.
- [x] Brief 01: build pipeline, first version (`docs/briefs/01-pipeline.md`).
- [x] Brief 02: Three.js viewer (`docs/briefs/02-viewer.md`), tested on the fixture only.
- [x] Viewer screenshots on the real `brasov` release.
- [x] Brief 03: specs for roofs, landmarks, terrain (`docs/specs/`).
- [x] Brief 04a: roofs v2 and terrain v2 (`docs/briefs/04a-roofs-terrain.md`).
- [x] Buried uphill walls in Brașov: floor rule with plinth. Over 3 m: 1 detailed, 13 context.
- [ ] Roof pitch: 161 of 300 roofs get a lowered pitch, because the EUBUCCO height is taken as the total height. Check on real houses whether it is the eave height.
- [x] Brief 04b: parametric landmarks (`docs/briefs/04b-landmarks.md`).
- [ ] Landmark polish: round arcade arches, larger onion cap on the Casa Sfatului tower.
- [ ] Next three landmarks: Turnul Alb, Turnul Negru, Poarta Ecaterinei (`docs/specs/landmarks.md` §4).
- [x] Brief 05: repeat in Sibiu (`docs/briefs/05-sibiu.md`). Zero engine changes.
- [x] Size target: the contract now sets 3 MB of gzip transfer. Sibiu is 3.45 MB raw, 1.06 MB gzip.
- [ ] Terrain checks T2 and T6 name Brașov values. Make them town-neutral (spec change).
- [ ] Sibiu landmarks (Turnul Sfatului, cathedral polish) and the dormers called "the eyes of Sibiu".
- [x] Brief 06: viewer polish for real towns (`docs/briefs/06-viewer-polish.md`).
- [x] Opus review of pipeline and viewer (`docs/reviews/2026-12-10-opus-review.md`).
- [x] Brief 07: pipeline fixes from the review, floor rule on slopes (`docs/briefs/07-review-fixes-pipeline.md`).
- [ ] Sibiu fails the new burial check T7: 97.8% of detailed buildings at most 3 m into the slope, limit 98% (10 of 452 over). A floor cap of 3.0 m gives 99.1%.
- [ ] Review F15: the pipeline report said 588 EUBUCCO matches, the current code gives 585 of 595. Cause not found.
- [ ] The Brașov build tests rewrite `SOURCES.json` on the NAS and `pipeline/sources.lock.json` on each run.
- [ ] Z-fighting on double party walls in Sibiu previews (may go away with `FrontSide` in the viewer, brief 08).
- [~] (agent, 2026-12-10) Brief 08: viewer fixes from the review (`docs/briefs/08-review-fixes-viewer.md`).
- [ ] Style comparison: plain extrusions, pitched roofs, voxels, four bearings each.

## Needs a person

- [ ] Recognition test: four of five local reviewers identify the square from two opposite views.
- [ ] Phone timing trace on a named mid-range Android phone.
- [ ] Waits for owner: terrain source. GEDTM30 (bare earth, CC BY 4.0) is in use, but its record says "use for testing purposes only". The fallback is GLO-30, a surface model that is 7.7 m too high on the forested hill.
- [ ] Waits for owner: Casa Sfatului tower height. 58 m is in use (ro.wikipedia, and about 57 m from a photo). Wikidata says 49 m, the OSM tag says 40 m.
- [ ] Local review of roof pitches and ridge directions on about ten houses.
- [ ] Write to ANCPI for the download address of terrain tiles G12 (Brașov) and G09 (Sibiu), and for LiDAR plans.
- [ ] Partner requests (city floor counts, digital twin geometry, heritage surveys). See `docs/height-sources.md`.

## Verified limits

- [-] ANCPI terrain for the pilot: `geoportal.ancpi.ro` does not resolve and the tile download links fail (2026-12-10). The product is a 5 m grid from contour lines, not LiDAR. No LiDAR covers Brașov or Sibiu.
- [-] Terrain finer than 30 m from open sources for Brașov or Sibiu: none reachable (2026-12-10). See `docs/specs/terrain.md` §2.
