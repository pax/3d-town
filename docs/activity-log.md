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

### 2026-12-10 — Brief 01: build pipeline v1 (merged, `fe70a53`)

- **Done:** `pipeline/` builds `towns/brasov/town.yaml` from pinned sources into `scene.glb`, `buildings.json` and `manifest.json`. The viewer loads the real release. Full detail: `docs/briefs/reports/01-pipeline.md`.
- **Hard:** both agents wrote a fixture to the same path. The merge keeps the viewer fixture, because the viewer tests use its ids. `pipeline --fixture` overwrites it: move that output in brief 04.
- **Decided:** the EUBUCCO match includes relations and all OSM buildings (stricter than the audit script). `osm_levels` gives the wall height; the roof adds its rise. `min_height` is ignored.
- **Measured (Brașov, 500 m square + 150 m ring):**
  - 603 buildings: 307 detailed, 296 context. EUBUCCO matched 588 of 595 outlines.
  - Height method: eubucco_estimate 557, osm_levels 28, default 10, osm_height 8.
  - Roof shape: flat 428 (296 are context), pyramidal 91, gabled 70, hipped 14.
  - `scene.glb` 2,427,592 bytes, 54,185 triangles, 8 draw calls per frame. 92 pipeline tests pass. Two builds give identical bytes.
  - Terrain range in the 800 m box: 578.8–668.5 m. 40 buildings are buried more than 3 m on the uphill side.
  - Viewer on the real scene (headless Chromium, software GL): first load 1,226 ms on localhost.
  - Downloads: Romania PBF 335 MB, RO12.parquet 190 MB, DEM tile 42.5 MB.
- **Assumed:** EUBUCCO geometry is EPSG:3035. 3 m per level, 30° pitch. No height was checked against an independent source.
- **Seen in the screenshots (overseer):** the street plan, the square and the Tâmpa-side slope read correctly. Roofs are the weak point: 132 of 307 detailed buildings are flat, and Biserica Neagră is a flat block.
