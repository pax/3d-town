# Backlog

Statuses: `[ ]` open, `[~]` in progress, `[x]` done, `[-]` dropped.

## Pilot: Brașov, 500 × 500 m around Piața Sfatului

- [x] Research report, height audit, pilot decision (`docs/pilot-decision.md`).
- [x] Scene contract v1 (`docs/specs/scene-contract.md`).
- [~] (claude-md-codebase-documentation, 2026-12-10, main) Oversee briefs 01–03 and the next phases.
- [x] Brief 01: build pipeline, first version (`docs/briefs/01-pipeline.md`).
- [x] Brief 02: Three.js viewer (`docs/briefs/02-viewer.md`), tested on the fixture only.
- [x] Viewer screenshots on the real `brasov` release.
- [ ] Run `pnpm e2e` on the real `brasov` release.
- [ ] Viewer: portrait framing at zoom 1.0 shows the square small; no inertia; no BVH for picking.
- [x] Brief 03: specs for roofs, landmarks, terrain (`docs/specs/`).
- [~] (agent, 2026-12-10) Brief 04a: roofs v2 and terrain v2 (`docs/briefs/04a-roofs-terrain.md`).
- [x] Brief 04b: parametric landmarks (`docs/briefs/04b-landmarks.md`).
- [ ] Landmark polish: lighter church colours (stone `#8A8172`, tiles `#6B4E3E`), round arcade arches, larger onion cap on the Casa Sfatului tower.
- [ ] Next three landmarks: Turnul Alb, Turnul Negru, Poarta Ecaterinei (`docs/specs/landmarks.md` §4).
- [ ] Brief 05: repeat in Sibiu (`docs/briefs/05-sibiu.md`). Starts when brief 04a is merged.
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
