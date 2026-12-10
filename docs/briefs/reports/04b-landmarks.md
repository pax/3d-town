# Report 04b — Parametric landmarks

Branch: `worktree-agent-a878f51e0b9a291ca`. Not pushed.
Build: `uv run python -m pipeline build ../towns/brasov/town.yaml` (from `pipeline/`). Tests: `uv run pytest -q`.

## Done

- `pipeline/pipeline/landmarks.py` (new): the primitives of spec 1.3 (NumPy, closed meshes, outward normals, flat shading), the frame and the guard (1.1), the two models (2.2, 3.2), and `apply_landmarks` (the hook).
- `towns/brasov/overrides/landmarks.yaml` (new): all numbers of sections 2 and 3, keyed by the spec part ids. No landmark number lives in code.
- Hook: 4 lines in `build.py` (import and one call), 4 lines in `scene.py` (a `model` field on `Building` and a branch in `build_scene`). `roofs.py` and `terrain.py` are untouched. The terrain is read through `Terrain.height` (via `building_base`).
- The hook removes the generated pieces (the listed ways, plus any `building:part` whose representative point lies in the outline buffered 1 m), writes the model to the `landmarks` layer with the outline `fid`, and writes the `buildings.json` record (`kind landmark`, `landmark_model`, `roof_shape landmark`, `height_source` as the contract says). A town without `landmarks.yaml` builds as before (test).
- Tests: `pipeline/tests/test_landmarks.py` plus `pipeline/tests/landmark_outlines.json` (the 8 OSM polygons, so the tests do not need the OSM crop).

## Tests (verbatim)

```
........................................................................ [ 57%]
.....................................................                    [100%]
125 passed in 6.23s
```

92 old tests and 33 new tests. The new tests cover: every primitive and every part of both models is watertight, winding-consistent and has positive volume (outward normals); at most 5,000 triangles; highest point = `height_m`; the footprint stays in the outline buffered 1.5 m (buttresses: 2.5 m); the wall foot is 0.5 m under the lowest terrain; the guard fails on a 5% larger outline and on a frame rotated 3 degrees; the hook suppresses the parts (none in `walls` or `roofs`, one general-rule part removed); no yaml file changes nothing.

## Measured

| Item | Value |
|---|---|
| Casa Sfatului | 708 triangles, `fid` 563, frame (-4.67, 41.33), a = -65.43 degrees (guard passes), highest point 58.00 m, eave 9.0 m |
| Biserica Neagră | 1,090 triangles, `fid` 569, frame (-64.94, -110.47), a = +18.64 degrees (guard passes), highest point 65.00 m, eave 21.0 m |
| `scene.glb` | 2,611,556 bytes (was 2,427,592 before the landmarks; target 3 MB). `buildings.json` 186,292 bytes |
| Terrain relief under the outline | Casa 0.79 m (base -0.22 m); church 1.82 m (base 3.72 m). Walls go 0.5 m below the lowest point, so no gap shows. On the high side the church wall is buried by up to 1.3 m. |
| Build | 598 buildings (603 before: 3 + 4 generated pieces removed, 2 models added). by `height_method`: `landmark_model` 2. Build time 3.0 s |

## Previews

In `/Volumes/geana/NAS-devbox/3d-cities/work/previews-04b/` (script `shots.py` there; renderer is the pipeline's `preview.render`, orthographic, back faces culled, so an inverted face would show as a hole: none seen).

- Casa alone: `casa-wsw.png`, `casa-ene.png`, `casa-nnw.png`, `casa-sse.png`, `casa-top.png`, `casa-obl.png`. In the scene: `casa-scene-030.png`, `-120`, `-210`, `-300`.
- Church alone: `biserica-n.png`, `biserica-e.png`, `biserica-s.png`, `biserica-w.png`, `biserica-top.png`, `biserica-obl.png`. In the scene: `biserica-scene-030.png`, `-120`, `-210`, `-300`.
- Filename side = the side the camera stands on (`casa-wsw` looks towards ENE).

I looked at: all Casa views listed except `casa-sse` and the scenes `-120/-210/-300`; church `n`, `e`, `s`, `w`, `top`, `obl`, `scene-030`. I did not open the other images (same models, other angles).

### Recognition points (spec 2.3)

| Point | Result |
|---|---|
| WSW: projecting wing with the curved baroque gable and the four-arch arcade; tower straight behind | Seen (`casa-wsw`, `casa-obl`). The arches are rectangular dark openings (spec: a dark panel), not round. |
| ENE: tower as one full-height shaft from the ground in the façade plane | Seen (`casa-ene`). |
| NNW and SSE: tall two-stage hipped roof with dormers; tower at the ENE edge | NNW seen (`casa-nnw`). SSE image not opened; it is the mirror view of the same model. |
| Every side: free-standing block; tower top = tiled pyramid, open lantern, onion, spike | Seen. The onion reads as a small dark bulb; the lantern and the pyramid are clear. |

### Recognition points (spec 3.3)

| Point | Result |
|---|---|
| N / NE: long stone flank with buttresses; two steep roofs, choir lower than nave; tower spire at the far west end | Seen (`biserica-n`, `-obl`, `scene-030`). |
| E: polygonal apse with pinnacled buttresses, cone-like roof; higher nave hip behind it | Seen (`biserica-e`, `-top`). The apse roof is a half-pyramid under the choir gable and reads less cone-like than in the photos. |
| S: tower at the left (west) end with the blue clock at mid-height; long south flank | Seen (`biserica-s`). |
| W: triangular hip of the nave roof; tower at the right (south) corner with the second clock | Seen (`biserica-w`). |

No part is rotated, mirrored, on the wrong corner, floating, shifted off the outline, or dark from inverted normals.

## Hard

- Squinch roof W3: the spec asks for a frustum from a rectangle to an octagon, but a frustum needs equal vertex counts. I use an 8-point bottom ring (each rectangle corner twice) so that the roof has four corner triangles and four trapezoids.
- Coplanar faces: the baroque slab C7 shares its plane with the gable end of C6, and the pinnacle bases float over a sloped buttress top. See Decided.
- The Casa outline has no remainder after the parts are cut out, so no generated piece carries the outline `fid`. See Decided.

## Decided

- `fid` of a landmark: the `fid` of the generated piece with the outline's OSM id if one exists, else the lowest `fid` among the removed pieces, else max + 1. Reason: the contract says "`fid` of the outline way", and the outline piece can be empty after the part cut (Casa: it is). Alternative (always max + 1) changes the numbering of later builds.
- A guard failure raises `LandmarkError` and stops the build (spec: "stop and report"). Alternative (fall back to the generated building) hides the OSM change.
- C7 (baroque gable slab): the front is pushed 5 cm out (`front_extra`), to avoid z-fighting with the gable end of C6.
- C8 piers: they start at the wall and stand 0.15 m proud (offset 0.10 + the 0.05 panel), not floating 0.05 m off the dark panel.
- B7 pinnacles: a 1 m shaft (`shaft_from` 17.9 m) fills the gap between the sloped buttress top and the cone base at 19.0 m. The pinnacle sits 0.5 m from the wall.
- B6 and B8 buttresses start 0.3 m inside the wall (`embed`), so that no gap shows at the corners of the apse.
- T4 pinnacles: the base lies inside the cornice corner, not centred on it, so that it does not overhang.
- C4 dormers (optional, included): the 1.6 m height is a 1.1 m box plus a 0.5 m gable; centres are 3.5 m apart, symmetric about the face centre, with 3 m from the ends. 15 dormers. 1 m skip around the wing and tower, as the spec says.
- Wall foot: parts that start at `h 0` go down to `-foot_m` (0.5 m); `z_base` is the lowest terrain value under the outline, without the 0.2 m that `add_building` subtracts.
- The footprint test allows 2.5 m for buttresses (they stand 1.8 and 2.0 m out), 1.5 m for the rest, as the brief says.
- Part names (`C1`, `B6.apse0`, ...) are kept on the model for the tests. They are not in the GLB.

## Assumed

All spec values are used as written, including those the spec marks as assumed (colours, dormers, the tower split above 44 m, the 58 m versus 49 m height question). I changed none of them.

## Open

- Proposed values (the spec values are kept in the build):
  - Church colours: dark stone (`#7B7264`) under dark tiles (`#5E4436`) renders very dark on the shaded flank; the real church is dark but not this dark in the viewer. Proposal: stone `#8A8172`, tiles `#6B4E3E`. Not tested on the viewer.
  - The onion cap of Casa Sfatului is small (r 2.1 to 2.3 m at 50.5 to 51.4 m) next to a 4.2 m lantern. It reads as a bulb. No value proposed without a photo check.
- The apse roof (B5) is a half-pyramid; the spec's closing triangle lies in the same plane as the choir gable end. This is hidden, but both faces stay in the mesh (about 2 triangles).
- I did not run the viewer (`viewer/` is out of scope); the previews use the pipeline's own rasteriser. The GLB loads with `trimesh` and the `_FEATURE_ID` values match `buildings.json`.
- The previews are in the work folder, not in git. `shots.py` is there, not in the repository.
- Brief 04a edits `build.py` too: the merge point is the one `apply_landmarks` call after the `buildings` list is made, and the import line.
