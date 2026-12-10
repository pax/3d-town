# Brief 02 — Three.js viewer

**For:** Sonnet. **Folder:** `viewer/`. **Branch:** your worktree branch. **Do not push.**

## Goal

A static web viewer that loads one town release and lets a visitor turn it through 360° on a phone.
The one-minute review of `docs/pilot-decision.md` must pass: turn the square, select a house, read the basis of its height, reopen the same view from a link.

## Read first

`CLAUDE.md`, `docs/pilot-decision.md`, `docs/specs/scene-contract.md`, and for the controls only: `docs/reference/cartografia-3d-românia/components/TownViewport3D.tsx`.

## Constraints

- Vite + TypeScript + Three.js, with `pnpm`. No React, no Next.js, no UI framework. Plain DOM for the interface.
- Look up the current Three.js API (GLTFLoader, OrbitControls or MapControls, OrthographicCamera, raycasting) in the installed package sources or docs before you write code. Do not write it from memory.
- The viewer reads only the files of the contract. Do not change `docs/specs/`. If the contract blocks you, stop and report.
- The real Brașov release comes from another agent, in parallel. Develop against `viewer/public/towns/fixture/`. If that folder does not exist in your worktree, write a small Node script `viewer/scripts/make-fixture.mjs` that produces a contract-valid fixture, and use that.
- Interface text in Romanian with diacritics. Short sentences.

## Features

1. **Scene**: load `manifest.json`, then `scene.glb` and `buildings.json`. Town id from the URL hash, default `brasov`, fallback `fixture`.
2. **Camera**: orthographic tabletop. Continuous bearing through 360°, tilt limited to 20°–80° from the horizon, pan limited to the scene bounds, zoom with limits. The camera never enters the ground. Touch: one finger pans, two fingers rotate and zoom. Mouse: drag pans, right-drag or Shift-drag rotates, wheel zooms. Keyboard: arrows pan, Q/E rotate, +/- zoom.
3. **Buttons**: compass (click resets north), reset to `home_camera`, rotate left/right, zoom in/out. Each button has an accessible name.
4. **Light**: one directional key light with soft shadows, ambient fill. Render on demand (no continuous loop when nothing changes). Cap the pixel ratio at 2.
5. **Picking**: click or tap a building. Read `_FEATURE_ID` from the hit face. Highlight all geometry with that id. Show a card: name (if any), height without spurious decimals ("≈ 13 m"), the label of the `height_method` from the contract in Romanian, and the source details.
6. **Overlay**: a toggle colours each building by `height_method`, with a legend and counts from `manifest.stats`.
7. **Link**: keep the state in the URL hash as the contract defines. "Copiază linkul" copies it. A reload restores camera, selection and overlay.
8. **Credits**: always visible short credit line from `manifest.sources`; a panel with full credits and the sentence that heights are estimates and the map is not for measurement.
9. **Failure**: if WebGL or a file fails, show a readable message, not a blank page.

## Checks

- `pnpm build` passes with strict TypeScript.
- `pnpm test` runs unit tests for the hash encode/decode round trip and the `_FEATURE_ID` lookup.
- `pnpm shots` runs Playwright (headless Chromium) and saves PNG files to `viewer/shots/`: four bearings (30°, 120°, 210°, 300°), one with a selected building and the card, one with the overlay, one at 390 × 844 (phone). Look at the images yourself and fix what is wrong before you report. Git ignores `viewer/shots/`.
- A Playwright test proves the link round trip: set a view, select a building, reload the URL, compare the state.

## Done when

All checks pass on the fixture, and on `brasov` if that release is present.

## Report

Commit in small chunks. End with a file `docs/briefs/reports/02-viewer.md` (commit it) with **Done / Hard / Decided / Measured / Assumed / Open**. Include draw calls, triangle count and load time for the fixture. Do not edit `docs/backlog.md` or `docs/activity-log.md`: the overseer merges your report into them.
