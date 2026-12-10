# Report 02 — Three.js viewer

Branch: `worktree-agent-a84768be88163adcf`. All code is in `viewer/`. Nothing is pushed.

## Commands (run in `viewer/`)

- `pnpm install`, then `pnpm fixture` (writes `public/towns/fixture/`, already committed).
- `pnpm dev` (Vite). Open `http://localhost:5173/#t=fixture`.
- `pnpm build` (`tsc --noEmit` with strict, then Vite build). `pnpm preview` serves `dist/`.
- `pnpm test` (Vitest: hash round trip, `_FEATURE_ID` lookup).
- `pnpm e2e` (Playwright: link round trip, limits, drag, touch, failure messages). 26 checks.
- `pnpm shots` (Playwright, saves `viewer/shots/*.png` and `metrics.json`). `PROD=1` uses the built `dist/`. `TOWN=brasov FID=<fid>` runs against another release.

## Done

All nine features of the brief, on the fixture. `brasov` was not present, so it was not tested.

- Scene: manifest, then `scene.glb` and `buildings.json`. Town from `#t=`, default `brasov`, fallback `fixture` (see Decided).
- Camera: orthographic tabletop, own controller (`src/camera.ts`). 360° bearing, tilt 20°–80°, zoom 0.5–8, pan limited to `(size_m + buffer_m) / 2`. The camera sits on a sphere outside the scene and above the highest point at minimum tilt, so it cannot enter the ground.
- Input: mouse (drag pans, right-drag or Shift-drag rotates, wheel zooms at the cursor), touch (one finger pans, two fingers zoom, rotate and tilt), keyboard (arrows, Q/E, +/-, PgUp/PgDn).
- Buttons with Romanian accessible names: compass, home, rotate left/right, zoom in/out, overlay, copy link, credits.
- Light: one directional sun with PCF shadows, hemisphere and ambient fill. Render on demand. Shadow map is rendered once. Pixel ratio capped at 2.
- Picking by raycast, `_FEATURE_ID` read from the hit face, all faces of the building highlighted, card with name, height ("≈ 16 m"), method label, source rows.
- Overlay by `height_method` with legend and counts from `manifest.stats`.
- Link: `#t=&b=&p=&z=&c=x,z&s=&o=method`, written with `replaceState` after 200 ms. "Copiază linkul" copies it. Reload and a new browser context restore the same state (tested).
- Credits line from `manifest.sources`, panel with full credits and the sentence "Înălțimile sunt estimări. Harta nu este făcută pentru măsurători."
- Failure: missing town, bad JSON and no WebGL each show a Romanian message (tested).

## Hard

- GLTFLoader lower-cases custom attributes: `_FEATURE_ID` becomes `_feature_id` (verified in `GLTFLoader.js`, `ATTRIBUTES[name] || name.toLowerCase()`). The viewer reads both spellings.
- Disk was at 100 % (367 MB free) during the work. One file write failed with ENOSPC and I repeated it. No files were lost.
- Playwright cannot do multi-touch directly. The two-finger test uses CDP `Input.dispatchTouchEvent`.

## Decided

- **Own camera controller, not MapControls.** The tilt limits, bearing wrap, hash state and "never below ground" are simpler in 150 lines than as patches on OrbitControls. Cost: no inertia.
- **Fallback rule.** The default town is `brasov`. If it fails to load and no `t=` was given, the viewer loads `fixture` and shows a notice. An explicit `t=` that fails shows an error, not a silent fallback.
- **Vertex colours are linear** (glTF default). The fixture writes linear values. If the pipeline writes sRGB, the town will look too bright.
- **Two-finger vertical drag changes tilt.** Without it a phone cannot change tilt. Pinch zooms at the pinch centre.
- **Static shadows.** The sun is fixed and the scene is static, so the shadow map is rendered once (`shadowMap.autoUpdate = false`).
- **Materials replaced.** The viewer replaces the glTF materials with `MeshLambertMaterial` (vertex colours, double-sided except terrain).
- **Height text.** Under 10 m the card rounds to 0.5 m, from 10 m to whole metres. Estimated, default and landmark-model heights carry the note "Înălțimea este o estimare, nu o măsurătoare."
- **Overlay colours** (hex in `src/labels.ts`) are my choice. The contract has labels only.
- **Pan limit** uses the manifest sizes, not the terrain bounds.
- Hash `o=` takes `method` or is absent.
- No new dependency beyond `three`, `vite`, `typescript`, `vitest`, `playwright`, `@types/three`. TypeScript is 7.0.2 and builds without error.

## Measured (fixture, headless Chromium with SwiftShader, Mac, 1280×800)

- `pnpm test`: `Test Files 2 passed (2)`, `Tests 9 passed (9)`.
- `pnpm e2e`: 26 PASS, `ALL PASSED`.
- `pnpm build`: passes. Bundle `index-*.js` 637 kB (162 kB gzip), CSS 4.8 kB.
- Fixture: `scene.glb` 758 292 bytes, 6 946 triangles, 9 layer meshes.
- Draw calls: 9 per frame (one per layer). The first frame draws 14 calls (shadow pass for 5 caster layers) and 7 170 triangles. No continuous loop. One render per change.
- Load time on localhost, production build: 1 358 ms for the first page in a cold browser, 108 ms for later pages. Includes fetch, parse, shader compile and first render. Network time is not included. This is software GL, so a real GPU should be faster.

## Assumed (not measured)

- Real GPU and phone frame rates. Only SwiftShader ran.
- Behaviour on the real Brașov scene (about 3 MB, thousands of buildings). Picking uses a plain raycast with no BVH. Highlight groups faces by id at load. Both should be tested on `brasov`.
- Contract details the fixture cannot prove: node naming (`mesh.name` or node name), non-indexed vs indexed geometry (both handled), linear vertex colours, `COLOR_0` as VEC3 or VEC4 (handled).
- Real iOS Safari behaviour (pointer capture, address-bar resize).

## Open

- Not run on `brasov`. Run `TOWN=brasov FID=<fid> pnpm shots` and `pnpm e2e` when the release exists.
- Zoom 1.0 in portrait shows the whole square small. A portrait-specific framing would help.
- No inertia, no keyboard focus ring on the canvas, no URL-length check for very long hashes.
- Fixture is not a pipeline output. It has its own layout and only `fid` 1–12.
