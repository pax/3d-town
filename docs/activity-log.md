# Activity log

## Pilot: Brașov square

### 2026-12-10 — Contract, briefs and overseer setup

- **Done:** `CLAUDE.md`, scene contract v1, briefs 01–03, backlog, initial commit `0c89e8b`. Three agents started in separate worktrees (two Sonnet, one Opus).
- **Hard:** the internal disk of the Mac has about 680 MB free. Agents keep caches and data on the NAS volume.
- **Decided:**
  - 500 m square first, parametric landmarks in code, Sibiu second (owner, 2026-12-10).
  - EPSG:3844 for all towns. The alternative, one UTM zone per town, puts Oradea in another zone and adds a per-town branch.
  - A written contract between pipeline and viewer. Without it the two builds cannot run in parallel.
  - Agents write reports to `docs/briefs/reports/`; the overseer writes the backlog and this log. Parallel branches that edit the same two files conflict on merge.

### 2026-12-10 — Brief 02: Three.js viewer (merged, `f88918e`)

- **Done:** Vite + TypeScript + Three.js viewer in `viewer/`: orthographic orbit, touch and keyboard, picking by `_FEATURE_ID`, height card, overlay by height method, link state in the URL hash, credits, failure messages. Full detail: `docs/briefs/reports/02-viewer.md`.
- **Hard:** GLTFLoader gives `_FEATURE_ID` as `_feature_id`. Playwright needs CDP for two-finger tests.
- **Decided:** own camera controller of about 150 lines, not MapControls (cost: no inertia). Static shadow map. Vertex colours are linear.
- **Measured (fixture, headless Chromium with software GL, 1280×800):** 9 unit tests pass, 26 end-to-end checks pass, 9 draw calls per frame, 6,946 triangles, bundle 637 kB (162 kB gzip), first load 1,358 ms on localhost.
- **Assumed:** real GPU and phone frame rates, iOS Safari behaviour, picking speed on the real scene (no BVH).
