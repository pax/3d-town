# Backlog

Statuses: `[ ]` open, `[~]` in progress, `[x]` done, `[-]` dropped.

## Pilot: Brașov, 500 × 500 m around Piața Sfatului

- [x] Research report, height audit, pilot decision (`docs/pilot-decision.md`).
- [x] Scene contract v1 (`docs/specs/scene-contract.md`).
- [~] (claude-md-codebase-documentation, 2026-12-10, main) Oversee briefs 01–03 and the next phases.
- [~] (agent, 2026-12-10) Brief 01: build pipeline, first version (`docs/briefs/01-pipeline.md`).
- [x] Brief 02: Three.js viewer (`docs/briefs/02-viewer.md`), tested on the fixture only.
- [ ] Run the viewer checks on the real `brasov` release (`TOWN=brasov pnpm shots`, `pnpm e2e`).
- [ ] Viewer: portrait framing at zoom 1.0 shows the square small; no inertia; no BVH for picking.
- [~] (agent, 2026-12-10) Brief 03: specs for roofs, landmarks, terrain (`docs/briefs/03-research-roofs-landmarks-terrain.md`).
- [ ] Brief 04: roofs v2 and two parametric landmarks, from the specs of brief 03.
- [ ] Brief 05: repeat in Sibiu with a new `town.yaml`. Log each engine change.
- [ ] Style comparison: plain extrusions, pitched roofs, voxels, four bearings each.

## Needs a person

- [ ] Recognition test: four of five local reviewers identify the square from two opposite views.
- [ ] Phone timing trace on a named mid-range Android phone.
- [ ] Partner requests (city floor counts, digital twin geometry, heritage surveys). See `docs/height-sources.md`.

## Verified limits

(none yet)
