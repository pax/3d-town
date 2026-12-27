# Ready meshes as landmarks

A monument that `/monument` builds from photos in `experiments/<name>/` stands in its town scene without a second model in the pipeline.
Code: `pipeline/pipeline/meshes.py`. Test: `pipeline/tests/test_meshes.py`. Examples: Râșnov (a citadel with its ground) and Brașov (a building, a sign).

## Files

`towns/<id>/overrides/meshes.yaml` names one or more meshes. The `.npz` files lie beside it, in git.

```yaml
cetatea-rasnov:                 # the key: `height_source.id` of the record
  name: Cetatea Râșnov
  mesh: cetatea-rasnov.npz
  osm: relation/20659881        # `osm` of the record
  east: 536677.78               # EPSG:3844 of the model origin
  north: 454651.42
  elevation_m: 728.47           # height above sea level of z = 0 of the model
  height_m: 44                  # the height that the viewer shows
  eave_m: 40                    # optional; default: height_m
  replaces: [way/1]             # optional: generated buildings to remove; an id that is not in the scene stops the build
  clear: true                   # optional, default true: remove each generated building whose inner point lies in the site
  unlit: [sign_letters]         # optional: prefixes of part names that the viewer draws without lighting
  credits:                      # optional: entries for `sources` of the manifest, with the keys of the contract
    - {name: ..., release: ..., licence: ..., licence_url: ..., credit: ..., url: ..., changes: ...}
```

`write_mesh(path, parts, hull, relief=None)` writes the `.npz`. Model metres: x east, y north, z up.

| Argument | Meaning |
|---|---|
| `parts` | `{name: [(triangles (M, 3, 3), "#rrggbb"), ...]}`, as `experiments/monument_kit` holds them. Leave the surroundings out. |
| `hull` | The outline of the site, one ring. No tree stands in it. It is also the outline of the record. |
| `relief` | Optional `(x0, y0, step, z)`: ground heights on a grid, rows = y, NaN = the terrain stays. |

## Rules

1. The town terrain has cells of 10 m. It cannot show a ditch or a wall foot. A model with its own ground brings a fine `surface` part, and a `relief` that stays under it: the lowest ground within 14.2 m (the diagonal of a cell), less 0.4 m.
2. At its outer edge the `surface` part goes 0.6 m under the terrain. There is no gap.
3. A model without its own ground needs no `relief`, but its feet follow the terrain of the town (`terrain.npz`, the same nodes and the same diagonal as `pipeline/terrain.py`).
4. A site that is not whole inside the scene is left out, with a line in the log.
5. The whole mesh goes to one tile and to the overview. `write_mesh(..., overview=parts)` gives the overview its own lighter parts; a simplified scan needs them, because all its triangles are small. Keep it under about 45,000 triangles. The overview leaves out the triangles that are under 1 m² and have no edge of 5 m, because the first view of a town must stay under 3 MB.
6. The model is flat coloured. The surface patterns of the monument page do not come along.
7. The same input gives the same bytes, in the `.npz` and in the release.

## The fortified churches of brief 144

Test: `pipeline/tests/test_villages.py`. Labels: **published**, **plan**, **scan**, **photo**, **assumed**. No measure below is published.

| Town | Script | Plan | Heights | Ground |
|---|---|---|---|---|
| `biertan` | `experiments/biertan/town.py` (the model of `build2.py`, no village) | plan: OSM outlines | photo and assumed, as `build2.py` states for each number | own `surface` and `relief`; `elevation_m` = median of (town terrain − model ground) on the edge of the site |
| `prejmer` | `experiments/prejmer/town.py`, outlines in `plan.py` | scan (Institutul Național al Patrimoniului, CC BY 4.0, credit in the release) | scan; colours, galleries and tower stages: photo | flat `relief` at the median terrain under the site |
| `saschiz` | `experiments/saschiz/town.py` | plan: OSM outlines | photo, ±15 % or worse; tower finial 50 m | none; walls start under the lowest terrain of the site |

- **Surface of Biertan.** The looks with lines draw each edge of a mesh. The fine grid of `build2.py` read as hatching. `town.py` makes a triangle net that follows the ground within 0.25 m (about 7,000 triangles).
- **Prejmer on the map.** The fit of the scan outline to the orthophoto gives yaw −12.6°, scale 0.995. The scale is not applied. The position includes the photo shift of the build (−2.14 m east, +0.31 m north).
- **Omitted.** Saschiz: the peasant fortress on the hill (no walls in OSM in the window). Prejmer: the trees of the courtyard.

## Castelul Cantacuzino in `bucegi-sud` (brief 158)

Script: `experiments/castelul-cantacuzino/build.py <out.npz>`. Test: `pipeline/tests/test_cantacuzino.py`. About 4,800 triangles.

- **Source:** the scan of Dok11 (CC BY 4.0), turned, scaled and placed as report 157 states. No published measure is used.
- **Method:** each value is read by hand on a top view, a height map and four elevations of the scan (about ±0.5 m). The model is twelve blocks with hip roofs, two towers, openings, chimneys, the fountain and the two terraces.
- **Left out:** the banner, the glass tent, the umbrellas and tables, the white gazebos, the cars and the trees.
- **Assumed:** the windows behind the banner and in the walls that the scan does not show well; the depth of each wall below the ground.
- **Ground:** `relief` comes from about 34 ground points of the scan. `elevation_m` = median of (scene terrain − scan ground) at those points.
- **Files:** `meshes.yaml` and the `.npz` lie in `towns/sinaia/overrides/`, because `bucegi-sud` uses that folder. In the scene `sinaia` the site is outside and the pipeline leaves it out.
