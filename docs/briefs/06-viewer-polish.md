# Brief 06 — Viewer polish for real towns

**For:** Sonnet. **Folder:** `viewer/`. **Do not push.**

## Goal

The viewer was built against a synthetic fixture. Make it right for the real Brașov release and ready for a second town.

## Read first

`CLAUDE.md`, `docs/specs/scene-contract.md` (v1.1), `docs/briefs/reports/02-viewer.md`, then `viewer/src/`.

## Setup

The release `viewer/public/towns/brasov/` is git-ignored, so your worktree has none. Copy it from `/Users/pax/xdev/l/3d-town/viewer/public/towns/brasov/` (read only there). If `/Users/pax/xdev/l/3d-town/viewer/public/towns/sibiu/` exists when you finish, copy it too and run the shots on it.

## Tasks

1. **Roof labels**: the card shows the raw `roof_shape` value (`landmark`, `skeleton_cut`). Map every value of the contract to a short Romanian label. Unknown values show as written.
2. **Portrait framing**: at zoom 1.0 on a 390 × 844 screen the square is small. Fit the detailed square (`size_m`) to the shorter screen side at the home zoom.
3. **Surfaces**: set `polygonOffset` on `roads`, `green` and `water`, so that they do not flicker against the terrain. Check at low tilt.
4. **Town switch**: read `towns/index.json` (a list of `{id, name}`; write the file for `brasov`, `sibiu`, `fixture`) and show a small menu on the town name. A town that fails to load shows the existing error message. Changing town resets the camera to its `home_camera`.
5. **Inertia**: short damping on pan and rotate, off when the user prefers reduced motion. Keep render-on-demand: no loop when nothing moves.
6. **Picking cost**: measure the time of one pick on `brasov` (53,000 triangles). Add a BVH only if a pick takes more than 8 ms in headless Chromium; otherwise report the number and add nothing.
7. **Shots script**: `pnpm shots` uses a fixed camera centre tuned for the fixture, so a selected building can be off screen. Centre the "selected" shots on the `centroid` of the chosen building.
8. **End-to-end on a real town**: make `pnpm e2e` accept `TOWN=brasov` and pass on it.

## Constraints

- No new runtime dependency unless task 6 needs a BVH.
- Do not change the contract, `pipeline/` or the releases.
- Look up the Three.js API in `node_modules/three` before you use it.
- The internal disk has about 550 MB free. Keep temp files small.

## Done when

`pnpm build`, `pnpm test`, `pnpm e2e` (fixture and `TOWN=brasov`) pass. `TOWN=brasov pnpm shots` gives correct images; look at them (Read tool).

## Report

Commit in small chunks. End with `docs/briefs/reports/06-viewer-polish.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
