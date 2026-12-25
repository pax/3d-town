# Spec A — Roofs for the Brașov square (pipeline v2)

Status: ready for implementation · Author: brief 03 research · 10 December 2026

This spec replaces step 6 (*Roofs v1*) of `docs/briefs/01-pipeline.md`. It keeps the one-module, one-entry-function rule of that brief.
Each value carries a label: **measured** (I measured it in this session), **published** (a source states it), or **assumed** (my choice; change it after a local review).

## 1. Decision

Use a **row-aware straight skeleton** for every pitched roof. Before the solver runs, extend the footprint by 20 m across each party wall (a wall that touches another building). The solver then puts no slope against a neighbour. Party walls become vertical gables, narrow row houses get a ridge parallel to the street, rear wings get a single slope towards the courtyard, and courtyards (holes) get eaves on all sides.

The solver is CGAL's straight skeleton through **`compas_cgal` 0.10.0** (PyPI wheel for macOS arm64, Python 3.12). It solved **300 of 300** real footprints of the square (measured). It can crash the Python process on some inputs, so the pipeline sanitises each polygon and runs the solver in a crash-tolerant worker process.

Fit the roof inside the EUBUCCO total height: keep the pitch if the roof fits; else lower the pitch to 35°; else cut the top flat. Fallbacks: plain skeleton without extension → directional gable → flat roof.

## 2. What the footprints of the square look like (measured)

Input: one OSM API map request, `https://api.openstreetmap.org/api/0.6/map?bbox=25.584,45.638,25.594,45.645`, fetched 2026-12-10, sha256 `0ac49228445e9757b72ba3de97a204bcdb77289f911229653caecb9e1ac7f411`, saved as `/Volumes/geana/NAS-devbox/3d-cities/research/osm/square.osm`.
Selection: closed building ways and building multipolygon relations whose representative point lies in the 500 × 500 m square around lon 25.5890, lat 45.6420 (EPSG:3844, same projection as the contract).

| Property | Value |
|---|---|
| Buildings in the square | **300** (294 ways, 6 multipolygon relations = 2.0%) |
| Invalid geometries | 0 |
| With holes (courtyards inside one outline) | 6 (2.0%), all of them relations |
| Near-rectangular: area / minimum-rotated-rectangle area ≥ 0.95 / 0.90 / 0.85 / 0.80 | 9.7% / 17.7% / 26.3% / 34.7% |
| Area, median (deciles 10–90%) | 282 m² (89 … 725 m²); largest 1,803 m² (Biserica Neagră) |
| Vertices per outline, median (deciles 10–90%) | 8 (4 … 14) |
| Long side / short side of the rotated rectangle, median | 2.2 (deciles 1.2 … 4.1) |
| With a shared wall (≥ 2 m of boundary within 0.3 m of another building) | **263 (87.7%)** |
| With shared walls on two or more neighbours (middle of a row) | 208 (69.3%) |
| Connected rows (shared-wall components) | 68; largest 26, 25, 20 buildings; 37 free-standing |
| With an exposed edge ≥ 3 m whose 15 m outward ray crosses an OSM highway | 262 (87.3%) |
| `roof:shape` tags | 6 (2.0%): gabled 2, pyramidal 1, hipped 1, mansard 1 (Casa Sfatului), skillion 1 (Turnul Alb) |
| `height` tag / `building:levels` / `roof:levels` | 1 / 17 / 4 |
| `building:part` ways | 6 inside the square, all on the two landmarks |
| `building=*` values | yes 236, house 23, retail 23, apartments 10, church 3, school 2, terrace 1, detached 1, government 1 |
| EUBUCCO v0.2 height, matched by best IoU ≥ 0.65 (RO12.parquet, sha256 `056dc64e…`) | 560 of 585 outlines in the OSM box; median of the square 13.1–13.2 m, deciles 9.8 … 16.9 m |

Conclusion from the numbers: a long-axis gable fits at most one building in four. Courtyards are mostly **gaps between separate outlines**, not holes. Almost nine buildings in ten share a wall, so the roof rule must handle party walls.

## 3. Options compared

All numbers are measured on the 293 non-landmark buildings without a `roof:shape` tag, with EUBUCCO heights (8 m when no match), pitch 50°.
"Ridge ∥ street" is the share of the 227 row buildings with a street-facing edge whose longest horizontal ridge lies within 20° of that edge. It measures the algorithm, not the truth (see §8).

| Option | Solver failures | Ridge ∥ street | Party walls | Courtyard eaves | Verdict |
|---|---|---|---|---|---|
| Gable on the long axis of the rotated rectangle (v1) | 0 | 41% | hips or gables at random | no | Fallback only. Wrong for the 74% non-rectangular outlines. |
| Straight skeleton on each outline | 0 / 300 | 25% (98 without a ridge) | hips slope into the neighbour: a saw-tooth of pyramids | yes | Rejected as main rule. Kept as fallback 1. |
| Straight skeleton on merged rows (union of each row), roof clipped per building | 0 / 65 blocks after sanitising; 2 / 66 blocks crashed the process without it; one run lost 14 buildings to timeouts | 27% (111 without a ridge) | continuous roof | yes | Rejected: deep merged blocks give a maze of short ridges and tall roofs. |
| **Straight skeleton with party walls extended 20 m** | 3 / 293 → fallback 1 solved them | **44%** (67 without a ridge) | vertical gables | yes | **Chosen.** |
| Hipped cap with a low pitch | — | — | hips into the neighbour | no | Rejected: looks modern, loses the steep Saxon roofscape. |

## 4. The solver library

- Package: `compas_cgal==0.10.0` (CGAL wrapper of ETH Zurich Block Research Group; wheel `compas_cgal-0.10.0-cp312-abi3-macosx_11_0_arm64.whl`, uploaded 2026-07-23). Source: `https://pypi.org/pypi/compas_cgal/json`.
- Install, measured on this Mac (macOS 15, arm64):
  `UV_CACHE_DIR=… uv venv -p 3.12 && uv pip install compas_cgal==0.10.0 shapely pyproj numpy` → `compas_cgal 0.10.0`, `compas 2.16.0`, `shapely 2.2.0`, Python 3.12.16.
- Functions: `compas_cgal.straight_skeleton_2.interior_straight_skeleton(points, as_graph=False)` and `interior_straight_skeleton_with_holes(points, holes, as_graph=False)`.
  - Input: 3D points with z = 0. Outer ring counter-clockwise (normal +z). Each hole clockwise (normal −z). No closing duplicate point.
  - Output: `(points, indices, edges, edge_types)`. `indices` are CGAL vertex ids; `edges` refer to those ids, not to row numbers. Map them with `pos = {id: point}`.
  - The output z is **0**. The solver returns no event time. Compute the height yourself (§5.4).
  - The solver returns edges, not faces. Rebuild the faces with `shapely.polygonize` (§5.3).
- Other candidates: `polyskel`, `bpypolyskel`, `scikit-geometry`/`skgeom` have no PyPI release for this platform (PyPI JSON returned no project). `cgal` 6.0.1 (SWIG bindings) has an arm64 wheel but I did not test it.

### 4.1 Proof run (measured)

Script: `/Volumes/geana/NAS-devbox/3d-cities/research/scripts/skel.py` (not in git). It runs the solver on every outline of the square, rebuilds the faces, and checks: face count = contour edge count; each face holds exactly one contour edge; face areas sum to the outline area within 0.5%.

| Run | Result |
|---|---|
| 300 outlines, vertices cleaned only | 300 / 300 valid, 0 failures, 0.68 s total |
| 300 outlines, Douglas–Peucker 0.3 m | 300 / 300 valid, 0.65 s total |

The 20 hardest outlines (all 6 with holes, then the least rectangular), all solved:

| OSM id | Holes | Contour edges | Area / rect. area | Area m² | Time ms | Free roof height at 50° m |
|---|---|---|---|---|---|---|
| relation/3622296 | 2 | 21 | 0.547 | 601.7 | 11.8 | 6.31 |
| relation/3622299 | 2 | 13 | 0.897 | 517.9 | 4.9 | 6.91 |
| relation/3624976 | 1 | 12 | 0.621 | 1153.0 | 3.9 | 9.78 |
| relation/3711287 | 1 | 10 | 0.753 | 267.7 | 3.1 | 4.48 |
| relation/3622297 | 1 | 14 | 0.784 | 522.2 | 5.6 | 7.23 |
| relation/3622298 | 1 | 12 | 0.853 | 375.2 | 4.0 | 6.04 |
| way/270789222 | 0 | 16 | 0.276 | 471.2 | 6.1 | 6.03 |
| way/270789215 | 0 | 12 | 0.289 | 434.6 | 3.7 | 4.46 |
| way/270789202 | 0 | 10 | 0.300 | 538.4 | 2.6 | 6.95 |
| way/270789226 | 0 | 12 | 0.362 | 393.3 | 3.7 | 4.29 |
| way/270786595 | 0 | 14 | 0.365 | 425.0 | 4.8 | 4.21 |
| way/271102962 | 0 | 10 | 0.387 | 157.6 | 3.1 | 3.70 |
| way/314071476 | 0 | 12 | 0.387 | 665.6 | 3.9 | 6.60 |
| way/271055673 | 0 | 15 | 0.397 | 657.6 | 5.6 | 7.89 |
| way/270786579 | 0 | 16 | 0.404 | 788.4 | 6.1 | 9.67 |
| way/270786583 | 0 | 8 | 0.404 | 379.6 | 1.8 | 5.90 |
| way/271393445 | 0 | 10 | 0.427 | 415.2 | 2.7 | 5.44 |
| way/270786580 | 0 | 11 | 0.429 | 600.8 | 3.1 | 5.60 |
| way/271102969 | 0 | 18 | 0.436 | 528.9 | 8.2 | 4.51 |
| way/270789271 | 0 | 12 | 0.439 | 757.1 | 3.5 | 6.91 |

### 4.2 The crash (measured) and its cure

The merged-row test crashed the Python process with **SIGSEGV (exit −11)** on 2 of 66 polygons. A `try/except` cannot catch it. The cause, isolated on one 14-building block with 7 courtyards: two holes **touch at one point** (distance 0.0 m). Shapely calls such a polygon valid; CGAL does not accept it. Removing either hole stopped the crash. A Douglas–Peucker simplification of 1 m on the same polygon made the process die with SIGKILL instead.

Cure, measured: shrink each hole that comes within 0.10 m of the outer ring or another hole by a 0.10 m mitre buffer, and drop holes under 4 m². After this, 0 of 66 polygons crashed.

## 5. Algorithm

Entry function (one module, as brief 01 asks): `roofs.build(buildings, terrain, cfg) -> list[RoofResult]`. All coordinates are scene metres in EPSG:3844 minus the origin, before the y/z swap of glTF.

### 5.1 Classify each building (first match wins)

| # | Condition | Roof | Pitch θ |
|---|---|---|---|
| 1 | `kind == "landmark"` | none here; the landmark model replaces the volume (`docs/specs/landmarks.md`) | — |
| 2 | the building has `building:part` children | build each part as its own building with its own tags and `min_height`; do not draw the outline | per part |
| 3 | `roof:shape` = `flat` | flat (§5.7) | — |
| 4 | `roof:shape` = `gabled`, `hipped`, `pyramidal`, `skillion`, `half-hipped`, `mansard`, others | tag rules (§5.8) | `roof:angle` if present, else by type below |
| 5 | flat type: `building` ∈ {garage, garages, carport, roof, industrial, warehouse, service}, or `building:levels` ≥ 5, or area > 1,500 m² | flat | — |
| 6 | tower: `building=tower`, `man_made=tower`, `castle_type` ∈ {tower, defensive}, or `name` starts with "Turnul " and area < 200 m² | pyramidal on the outline (skeleton without extension) | 60° |
| 7 | all other buildings | row-aware skeleton (§5.2) | by type below |

Pitch by type (all **assumed** unless marked):

| Type | θ | Evidence |
|---|---|---|
| Houses and all other `building` values (yes, house, retail, apartments, terrace, school, government, …) | **50°** | Assumed. Saxon town houses are steep; Commons photos of the square (§9) show roofs about as tall as the façade. The 2024 draft city regulation sets "în pante (interval 30-45%)" for subzone LI1, pre-1918 urban fabric (`2.2.1 Regulament local de urbanism`, PDF page 96). The unit is unclear (% or degrees), and the rule governs *new* work, so it does not describe the historic stock. |
| `building=church`, `chapel` (not landmarks) | 55° | Assumed. Black Church nave: **58.6°** derived from published eave 21 m, ridge 42 m and the measured OSM nave width 25.67 m. |
| Towers | 60° | Assumed. |
| Small outbuildings: area < 40 m² | 30° | Assumed. |
| Minimum after lowering (§5.5) | 35° (25° for outbuildings) | Assumed. |

### 5.2 Prepare the polygon

1. Take the OSM outline (ways and multipolygon relations, with holes). For a MultiPolygon, treat each part as its own polygon of the same building.
2. Clean each ring: remove vertices closer than 0.05 m to the previous one, and vertices where the direction turns by less than 1°. Do **not** run Douglas–Peucker (`ROOF_SIMPLIFY_M = 0.0`). Use the same cleaned rings for the walls, so that roof and walls close.
   If the acceptance run (§7) shows more than 2% fallbacks, set `ROOF_SIMPLIFY_M = 0.3` and apply the same simplification to the walls.
3. Orient: outer ring counter-clockwise, holes clockwise (`shapely.geometry.polygon.orient(p, 1.0)`).
4. Find the **party-wall edges**: for each outer edge of length ≥ 1.0 m, take the point 0.5 m outside its midpoint (along the outward normal). The edge is a party wall when that point lies inside another building outline of the full building set (landmarks and tagged buildings included).
5. **Extend** (row-aware rule): for each party-wall edge `(a, b)` with outward unit normal `n`, build the quad `a, b, b + E·n, a + E·n` with **E = 20 m** (assumed; it must exceed the deepest half-depth, measured max 12.8 m). Union the outline and all quads. If the union is a MultiPolygon, keep the part that contains the outline. Buildings without a party wall are not extended.
   5a. **Deep plot (brief 61, 2026-12-18).** If the outline has no hole, its fill (area over the area of the minimum rotated rectangle) is at least 0.85, its long side is at least 20 m and at least 2.0 times its short side, and party edges of at least 3 m that run parallel to the long axis (within 20°) lie on both long sides, then do not extend these long-side party edges. Party edges at the ends are extended as before. Reason: the extension of both long sides leaves only the street end and the yard end as eaves; the skeleton ridge then runs across the plot, and the height budget cuts it into two ramps and a flat top (measured: 11 clear terrace plots of brief 60, all with the real ridge along the plot depth). The long party wall carries the eave; the roof does not lean over the neighbour. Plots with a party edge on one long side only, shorter plots, and notched outlines keep the extension: the photo shows a ridge across the plot there as often as along it. Measured: 69 roofs change in nine towns; of 30 changed roofs with a confident photo ridge, 22 were 60° or more off before and 3 after. The 20 m limit was set on Brașov, Sighișoara and Cluj (15 m made 8 of 47 changed roofs worse).
6. Sanitise holes (§4.2): drop holes < 4 m²; shrink by 0.10 m each hole that comes within 0.10 m of another ring. If the result is invalid, apply `buffer(0)` and re-orient.

### 5.3 Run the solver and rebuild the faces

1. Call `interior_straight_skeleton` (no holes) or `interior_straight_skeleton_with_holes` in the worker process (§6).
2. Make one `LineString` per skeleton edge, `shapely.polygonize(unary_union(lines))`. Keep the cells whose representative point lies inside the solved polygon. This drops the courtyard cells.
3. Assign each cell to the contour edge that lies on its boundary (tolerance 1e-6 m). Reject the result when a cell holds 0 or ≥ 2 contour edges, when the cell count differs from the contour edge count, or when the cell areas differ from the polygon area by more than 0.5%. A rejected result is a solver failure.

### 5.4 Height of the roof surface

For a point `p` in cell `f` of contour edge `e`: `d(p)` = perpendicular distance from `p` to the line through `e`. Roof height above the eave: `z(p) = d(p) · tan θ`.
Neighbouring cells agree on their shared skeleton edges, because a skeleton node is equidistant from the lines of all its edges.

Clip every cell by the **original, unextended** outline (`cell ∩ outline`). The pieces cover the outline. On a party wall the pieces end at `z > 0`: that is the vertical gable.

`d_max` = largest `d` over all piece vertices of the building. Free roof height `r_free = d_max · tan θ`.

### 5.5 Fit the roof into the height budget

Inputs: `h = height_m` (total, as the contract says), `θ` from §5.1.

1. Budget: `r_max = min(0.5 · h, h − 2.5)` (assumed: a roof at most as tall as the wall; an eave at least 2.5 m).
2. If `r_free ≤ r_max`: keep θ. `roof_h = r_free`.
3. Else lower the pitch: `θ' = atan(r_max / d_max)`. If `θ' ≥ θ_min` (35°, 25° for outbuildings): use θ'. `roof_h = r_max`.
4. Else use `θ_min` and **cut the top**: every piece point with `d > d_cut = r_max / tan θ_min` lies on a flat top at `z = r_max`. Split each piece by the line at distance `d_cut` parallel to its contour edge (`piece ∩ half-plane`). `roof_h = r_max`.
5. `eave_m = h − roof_h`. Ridge (maximum roof z) equals `h` within 0.01 m.

Measured outcome on the square (row-aware rule, θ = 50°, EUBUCCO heights): full pitch 111 buildings (38%), pitch lowered 155 (53%), flat top 24 (8%), solver fallback 3 (1.0%). Eave median 7.0 m (deciles 5.2 … 8.8), roof height median 6.3 m (4.1 … 8.4).

### 5.6 Mesh

- Roof: triangulate each piece in 2D with `shapely.constrained_delaunay_triangles` (Shapely ≥ 2.1; tested with 2.2.0). Lift each vertex to `z_base + eave_m + z(p)`. Orient the triangles so that the normal points up (`normal.y > 0` in glTF axes).
- Walls (layer `walls`): for each edge of the cleaned outline, collect the roof vertices that lie on the edge (tolerance 1 mm), sort them along the edge, and build one vertical polygon: bottom edge at `z_base − 0.3 m`, top edge along the roof profile. On a normal edge the profile is flat at the eave. On a party-wall edge it follows the gable. Triangulate the polygon in the (along-edge, z) plane. Do the same for each hole ring (courtyard walls).
- Vertex weld: merge vertices closer than 1 mm. Roof and walls of one `fid` then form a closed surface except the bottom ring.
- Two neighbours that share a wall both build a wall on that line, facing opposite ways. Each shows only the part above the lower roof. The viewer must keep back-face culling on (Three.js default `FrontSide`).
- `roof_shape` in `buildings.json`: `skeleton` (row-aware), `skeleton_cut` (flat top, step 4), `skeleton_single` (fallback 1), `gabled_fallback`, `flat`, or the OSM tag value.

### 5.7 Flat roofs

Top at `z_base + h`. Add a parapet 0.3 m high and 0.25 m wide along the outer ring (assumed), so that a flat roof does not read as a missing roof. `eave_m = h`.

### 5.8 OSM roof tags

| Tag | Rule |
|---|---|
| `gabled` | Directional gable: ridge along `roof:orientation=along` (long axis of the rotated rectangle, default) or `across`. `z(p) = (D/2 − |s(p) − s_mid|) · tan θ`, where `s` is the coordinate across the ridge and `D` the depth of the rotated rectangle. Clip by the outline. |
| `hipped`, `half-hipped`, `mansard`, `gambrel`, `double_saltbox`, `quadruple_saltbox` and unknown values | Skeleton without extension (§5.3), θ from §5.1. |
| `pyramidal` | Skeleton without extension. |
| `skillion` | One plane, low side along the longest edge that faces a street (§2 ray test), else the longest edge; rises across the outline to `h`. `roof:direction` wins if present. |
| `roof:height` | Use it as `roof_h` when `≤ 0.6 · h`; compute θ from it. |
| `roof:angle` | Use it as θ. |

### 5.9 Fallback chain

1. Row-aware skeleton (§5.2–5.5).
2. **Fallback 1:** skeleton of the cleaned outline without extension. Measured: solved the 3 buildings that step 1 lost.
3. **Fallback 2:** directional gable along the street-facing edge (or the long axis), clipped by the outline (§5.8 formula).
4. **Fallback 3:** flat roof with parapet (§5.7).

Log the fallback level of every building (`--debug`).

## 6. Run the solver safely

A segfault kills the interpreter, so no solver call runs in the main process.

- Start one worker with `multiprocessing.get_context("spawn")`. It reads `(fid, wkt)` jobs from a queue, imports `compas_cgal`, and sends back `(fid, faces_wkt, edge)` or `(fid, error)`.
- The main process waits at most **10 s** for each answer. On a timeout or a dead worker: record the job as a solver failure, start a new worker, and continue with the next job.
- Measured cost: about 3 ms per footprint in process (300 footprints in 0.68 s). Forking one process per call took 2–3 minutes for 900 calls; use the long-lived worker.
- Measured instability: one run of the merged-row variant lost 14 buildings to failures; a second identical run lost none. I did not find the cause. The chosen rule lost 3 in its only run. The acceptance check (§7) guards this.

## 7. Acceptance checks (scriptable)

Run them in `pytest` on the Brașov build and on the fixture. Each check prints the offending `fid` list.

| # | Check | Limit |
|---|---|---|
| R1 | Max roof vertex z − `z_base` ≤ `height_m` + 0.01 m for every `fid` | 0 violations |
| R2 | Min roof vertex z − `z_base` ≥ `eave_m` − 0.01 m | 0 violations |
| R3 | `height_m − eave_m ≤ 0.5 · height_m + 0.01` | 0 violations (except tags §5.8) |
| R4 | Projected roof area / cleaned outline area within 0.995 … 1.005 | 0 violations |
| R5 | Closed surface: after the 1 mm weld, every edge of the walls + roof triangles of one `fid` has exactly 2 triangles, except edges at `z_base − 0.3 m` | 0 violations |
| R6 | No roof triangle with `normal.y < 0.05` unless it is a wall | 0 violations |
| R7 | Degenerate triangles (area < 1e-4 m²) | removed; count printed |
| R8 | Buildings at fallback 2 or 3 | ≤ 2% of the buildings in the square (measured 0%) |
| R9 | Solver crashes and timeouts | printed; ≤ 2% |
| R10 | Roof step wall time | ≤ 60 s for the square |

## 8. What I did not verify

- **The truth of the street rule.** I assumed that Brașov houses have the ridge parallel to the street (eaves to the street). Commons photos of Piața Sfatului (§9) show this for the houses on the square. I did not check the side streets. The 44% figure measures the algorithm against that assumption only.
- **Pitches.** No source gives roof pitches of Brașov town houses. 50° is an assumption; check it with a local reader on ten houses.
- **EUBUCCO height meaning.** I treated it as the total height, as the contract does. If it is closer to the eave, many roofs are cut flat for nothing.
- Dormers, chimneys, firewall copings and roof colour per material are out of scope.

## 9. Sources

- OSM data © OpenStreetMap contributors, ODbL 1.0: `https://api.openstreetmap.org/api/0.6/map?bbox=25.584,45.638,25.594,45.645` (fetched 2026-12-10).
- EUBUCCO v0.2, RO12: `https://s3.eubucco.com/eubucco/v0.2/buildings/parquet/nuts_id=RO12/RO12.parquet` (pinned copy in `sources/`, read only).
- compas_cgal: `https://pypi.org/pypi/compas_cgal/json`.
- Brașov draft local regulation (Quattro Design, October 2024): `https://www.brasovcity.ro/file-zone/urbanism/pug/consultare/1.%20Piese%20scrise/2.2.1_Regulament%20local%20de%20urbanism.pdf`.
- Black Church heights: `https://ro.wikipedia.org/wiki/Biserica_Neagră` (CC BY-SA 4.0).
- Photos (evidence only, nothing copied): `https://commons.wikimedia.org/wiki/File:Biserica_Neagr%C4%83,_vedere_din_Pia%C8%9Ba_Sfatului,_Bra%C8%99ov,_Rom%C3%A2nia.jpg` (CC BY-SA 4.0), `https://commons.wikimedia.org/wiki/File:Altes_Rathaus_von_Kronstadt_von_S%C3%BCdosten.jpeg` (FAL).
- Measurement scripts (not in git): `/Volumes/geana/NAS-devbox/3d-cities/research/scripts/` — `measure.py`, `skel.py`, `blocks.py`, `final.py`, `heights.py`.

## 10. Amendment (accepted 2026-12-15, from brief 27 and review three): tall blocks, large churches, round outlines, rise cap

In §5.1, after row 5 (flat type):

5a. A building with `building` in {apartments, residential, yes, commercial, office, retail, hotel, industrial} (a missing tag counts as `yes`), no `roof:*` tag, no `building:levels`, no reviewed eave, no heritage tag (`historic`, `heritage`, `wikidata`, `wikipedia`, `ref:RO:LMI`) and `height_m` ≥ 18 m: flat (§5.7). The wall keeps the total height. Measured: at 15 m the old centres of Brașov and Sibiu lose their roofs; at 18 m the 147 (Cluj), 143 (Ploiești) and 69 (Oradea) blocks of review three become flat.

Row 5 (area over 1,500 m2): not for `building` in {church, cathedral, chapel, monastery, synagogue, mosque, temple}.

6a. Round outline (no hole, at least 8 vertices, `4πA/P²` ≥ 0.85; only for rows 6 and 7): area ≤ 200 m2: a cone, `roof_shape: cone`, one apex at the centroid, one planar facet per edge, pitch from the class on the radius `√(A/π)`, same budget as §5.5; larger: flat (§5.7).

**§5.5 step 1:** `r_max = min(0.5·h, h − 2.5, 6.0 m)`. The 6.0 m cap does not apply to towers (row 6), places of worship, buildings with a heritage tag, and a mapped `roof:height`. It binds only above h = 12 m. With a reviewed eave, `r_max = h − eave_hint` as before.

**Overseer additions (2026-12-15):** a round outline over 200 m² with a heritage tag, or with a name that starts with "Bastionul", keeps a low cone (pitch at most 30°, rise at most 6.0 m) and is not flat. A flat roof takes a grey tone, never a tile tone (`scene.FLAT_ROOF_TONES`; assumed colours).

**Limits of row 5a (overseer, 2026-12-15, after screenshots):** row 5a does not apply (a) to a building with `height_method: default`: a default height is no evidence of a tall block; (b) inside `roofs.old_core_radius_m` of the scene centre, set in `town.yaml`; (c) to an OSM id listed in `roofs.keep_pitched` in `town.yaml`. Such a building keeps a pitched roof with the capped rise. Reason: with row 5a alone, 7 of the 11 flattened Brașov buildings stood within 365 m of Piața Sfatului and all 7 Sibiu ones within 300 m of Piața Mare, and the centre of Oradea became a field of flat blocks (46 of its 65 "tall blocks" had a default height). Radius: Brașov 400 m, Sibiu 300 m, Oradea 300 m (assumed from the extent of the old cores, not surveyed).

**Known cost:** outside the old core, row 5a cannot tell an institution with a real pitched roof from a block without tags (Brașov: Cercul Militar, Capitol, Facultatea de Psihologie). Add a `roof:shape` tag in OSM, or the OSM id to `roofs.keep_pitched`, where one is wrong.

**Old-core pitch (verified limit, brief 29).** Sighișoara has `old_core_radius_m: 250` (wall ring: median 156 m, maximum 269 m from the centre; no byte change). The median pitch of skeleton roofs in the old cores is 42–45° in Brașov, 38–40° in Sibiu and Oradea, and 36.5° in Sighișoara. The default is already 50°; the height budget lowers the rest (only 9–26% of roofs sit at the default; 220 Sighișoara roofs sit at the 35° floor). A steeper default does not reach those roofs. The lever is better heights, not the pitch.

**Tile colour hint (brief 44, accepted 2026-12-17).** A building that row 5 (`building:levels` at least 5, or area over 1,500 m²) or row 5a makes flat gets the pitched roof of row 6 or 7 when all of these hold: the aerial stage gave it a trusted roof colour (not a neighbour colour, not a palette colour) of the family `red` or `brown`; it has no `roof:shape` tag; its `building` value is not a flat type of row 5 (garage, garages, carport, roof, industrial, warehouse, service). The height fit of §5.3 applies; the total height does not change. `buildings.json` carries `roof_reason: "aerial_tile"` for such a building. A town without the aerial stage is not affected. Measured: 147 buildings in five towns (Brașov 26, Cluj 91, Oradea 11, Timișoara 19, Sibiu 0); 82 become `skeleton_cut`, 65 `skeleton`. Eye check against the photo on 47 of them (agent): 42 right, 5 unclear, 0 wrong. Limit: the family is a colour reading, not a shape reading; a flat roof painted red or brown would be drawn pitched (none seen in the sample). The "known cost" examples of this section in Brașov (Cercul Militar, Facultatea de Psihologie) are pitched now.

**Fill buildings (brief 113, 2026-12-23).** An EUBUCCO fill outline (brief 14) is flat, because a skeleton roof on a jagged machine outline is noise. With `eubucco_fill_roofs: pitched` in `town.yaml`, a compact outline (no hole, at most 400 m², at least 0.80 of its minimum rotated rectangle) first becomes a rectangle of the same area. Then the rules of this document choose its roof. Another fill outline loses the flat rule only with a trusted `red` or `brown` colour from the aerial stage (the same evidence as the tile colour hint). The rectangle is an assumption about the shape, not a measurement. The three limits are assumed. Exact rule: scene contract v2.50.

## 11. Reviewed roof override (brief 78, proposed 2026-12-19)

An entry of `towns/<id>/overrides/heights.json` may carry three more keys. A town without them builds the same bytes as before. `height_m` may be left out when the entry has roof keys only: the height chain then runs as usual.

- `roof_shape`: `cone`, `pyramid`, `hip`, `gable` or `flat`. It replaces the shape of the rule table (§5.1) for that outline. Output `roof_shape`: `cone`, `pyramidal`, `hipped`, `gabled`, `flat`. `cone` and `pyramid` put one apex at the centroid with one facet per edge (the outline must be star-shaped round the centroid; a notch makes that fail, e.g. the gate tower of Corvin Castle). `hip` is the straight skeleton; for a row or tower outline (rules 6 and 7) that is the normal roof, so only the label changes to `hipped`. `gable` has the ridge along the long axis. A reviewed `cone`, `pyramid`, `hip` or `gable` wins over each flat rule too (brief 150): the flat types and `roof:shape=flat` of row 3, the levels and area rules of row 5, the tall block of §10 and the large round outline. When the shape does not fit, the rule table decides and the reason says so.
- `roof_pitch_max_deg` (20 to 80): the steepest pitch of the roof. Default: the pitch of its rule row (60 for a tower, §5.1). The roof takes the pitch that its height budget needs, up to this cap. With `eave_m` and `height_m` both given, the rise is `height_m − eave_m` and it is lowered only when its pitch passes the cap.
- `roof_colour`: `#rrggbb`. It wins over the aerial colour and the palette. The record gets `roof_colour`, `roof_family` (the family of the nearest palette tone, Lab distance), `roof_source: {method: "override"}` and `roof_palette`.

Precedence: override, then `roof:shape` tag, then rule table. With `roof_shape` or `roof_pitch_max_deg` and a reviewed eave, the rise cap of §10 (6.0 m) does not apply: a reviewed eave and apex are not lowered by a generic cap. A bad value (shape not listed, pitch outside 20 to 80, colour not `#rrggbb`) stops the build.
