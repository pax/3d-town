# Report 01 — Build pipeline for the Brașov square

Branch: `worktree-agent-a8eaa2a07c0d52d24`. Not pushed.

Build command (from `pipeline/`):

```sh
UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache uv run python -m pipeline build ../towns/brasov/town.yaml [--debug]
uv run python -m pipeline --fixture            # synthetic release
uv run python -m pipeline preview ../viewer/public/towns/brasov   # PNGs to pipeline/out/preview/
```

## Done

- `pipeline/` (Python 3.12, uv): fetch + pin (`SOURCES.json`), osmium crop, features, height chain, DEM terrain, roofs, scene, export, fixture, preview (numpy z-buffer, back-face culling).
- Release written to `viewer/public/towns/brasov/` (git ignores it) with the contract layer names, `_FEATURE_ID`, linear `COLOR_0`.
- Fixture committed in `viewer/public/towns/fixture/`: 9 synthetic buildings on a slope, all six `height_method` values, a `landmarks` layer, roads, green, trees.
- 92 tests pass.

## Build summary (Brașov, pinned inputs)

- 603 buildings: 307 detailed, 296 context.
- by height_method: eubucco_estimate 557, osm_levels 28, default 10, osm_height 8. No override, no landmark_model.
- by roof_shape: flat 428 (296 are context), pyramidal 91, gabled 70, hipped 14.
- scene.glb 2,427,592 bytes (target 3 MB); buildings.json 187,537 bytes.
- Vertices: terrain 10,201, roads 13,643, green 3,070, water 251, walls 10,588, roofs 6,909, context 13,912, trees 112.
- Build time 2.7 s after the downloads. EUBUCCO matches: 588 of 595 outlines (IoU >= 0.65, unique both ways).
- Wall base below terrain (highest terrain under footprint minus base): median 0.98 m, p95 3.34 m, max 10.55 m; 40 buildings over 3 m (Warthe slope).

## Tests (verbatim)

```
........................................................................ [ 78%]
....................                                                     [100%]
92 passed in 5.70s
```

Covers: unit parsing, chain priority and provenance, type median, 8 m default, match uniqueness; ridge <= `height_m`, nothing below the eave, roof area equals footprint area (5 footprints x 4 shapes x 4 heights); fixture and Brașov GLB validity (node names, NORMAL/COLOR_0/`_FEATURE_ID` FLOAT, ids exist in `buildings.json`, roof/road/terrain normals up, walls vertical, courtyard walls face outward/inward); identical `buildings.json` and `scene.glb` bytes over two builds (fids stable).

## What I saw in the previews

Four oblique views, a plan and two zooms in `pipeline/out/preview/` (git ignores them). Orientation matches known places (Casa Sfatului in the square, Biserica Neagră south, Warthe hill with the towers to the west). Courtyards stay open, no inverted faces (culling shows no holes), no floating buildings, street grid and square look right.

Problems still visible:
- Elongated or irregular footprints sometimes get dark crease triangles in a hipped or pyramidal roof (a rectangle-frame hip on a non-rectangle).
- Courtyard blocks and footprints over 1,500 m² are flat. The Black Church is a tall flat volume with a rounded apse.
- On the Warthe slope, buildings show tall buried uphill walls (base is the lowest terrain point, so nothing floats).
- Hairline gaps may exist where sliver triangles (< 0.002 m²) were dropped.

## Hard

- Painter's-algorithm previews showed fake jagged wall bases; replaced by a z-buffer.
- Draping roads by clipping to terrain triangles made 38k vertices (GLB 3.57 MB). Welding shared vertices gave 13.6k and 2.44 MB.
- Numerical slivers gave downward normals in roofs and roads; slivers are dropped in `_roof_faces` and `Terrain.drape`.
- A zoom preview that cropped by triangle centre produced fake spikes (half-quads). Now only the framing is cropped.

## Decided

- Match includes relations and all OSM buildings (the audit used only untagged closed ways). Uniqueness is stricter, the IoU rule is the same.
- Height chain: `osm_levels` = levels x 3 m for the wall, plus the roof rise (30 degree pitch, max 5.5 m) for pitched roofs. For flat roofs, height = levels x 3. OSM `height` and EUBUCCO are totals (ridge).
- `default` uses the median of known heights of the same `building` value when there are at least 5 samples, else 8 m. Heights are clipped to 3-150 m.
- Roof rules: tag first (gabled, hipped, pyramidal, flat; others fall back to auto), then gabled for near-rectangular (area/MRR >= 0.85) elongated footprints, hipped for squarish, pyramidal for star-shaped, flat for holes, area > 1,500 m² or < 15 m². Pitched total never exceeds `height_m`; minimum eave 3 m, else flat. Context buildings are flat.
- Parts (`building:part`): own chain if tagged, else inherit the parent's height. The parent keeps only the area outside its parts (pieces >= 8 m²). `min_height` is ignored.
- Terrain 8 m grid over 800 m, DSM smoothed (3x3 minimum, Gaussian sigma 1.5 px). Building base = lowest terrain under the footprint minus 0.2 m.
- Footprints are clipped to the terrain square. fid = order by OSM way/relation id.
- `COLOR_0` converted sRGB to linear (overseer note). The preview converts back.
- Used `.osm` XML crop (osmium `--strategy=smart -S types=multipolygon`), standard-library parser. No extra dependency.
- `landmarks` layer exists only in the fixture. The contract allows absent layers; Brașov has none in v1.
- The `.venv` (408 MB) is on the internal disk. UV cache set to the NAS for later runs.

## Measured

- Matches 588/595; heights table above; GLB bytes above; 92 tests in 5.7 s; DEM range in the 800 m box 578.8-668.5 m.
- Downloads: Geofabrik Romania PBF 335 MB (the brief said 190 MB), RO12.parquet 190 MB, DEM tile 42.5 MB. All in `sources/`, pinned in `SOURCES.json`.

## Assumed (not measured)

- The EUBUCCO bbox column and geometry are in EPSG:3035 (as the audit script assumes).
- 3 m/level and a 3 m roof allowance represent ordinary housing; 30 degree pitch is typical.
- The Geofabrik `latest` file date is the download date (2026-12-10); the server gave no Last-Modified for the pre-downloaded files.
- Height accuracy was not checked against any independent source. 557 heights come from EUBUCCO estimates.
- GLB loads in a real viewer: validated only with trimesh and a JSON header check, not with three.js.

## Open

- Roof solver v2 (courtyards, L-shapes, towers; wrong hip creases).
- Landmarks and overrides folder (`towns/brasov/overrides/heights.json` is read when present; none exists).
- Terraced bases on the Warthe slope (40 buildings buried more than 3 m on one side).
- Trees: only 112 OSM nodes; crowns are 14-triangle blobs.
- Merge: the viewer agent also committed a fixture at the same path; the overseer resolves it.
