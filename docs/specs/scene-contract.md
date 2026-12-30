# Scene contract v1.2 and v2

This contract is the interface between the pipeline (`pipeline/`) and the viewer (`viewer/`).
The pipeline writes the files. The viewer reads them. Change this file before you change either side.

## Folders

| Path | Content | In git |
|---|---|---|
| `towns/<id>/town.yaml` | Build input for one town. | yes |
| `towns/<id>/overrides/` | Reviewed heights and landmark definitions. | yes |
| `/Volumes/geana/NAS-devbox/3d-cities/sources/` | Pinned source downloads, with `SOURCES.json` (URL, date, sha256, licence). | no |
| `/Volumes/geana/NAS-devbox/3d-cities/work/<id>/` | Intermediate files. | no |
| `viewer/public/towns/<id>/` | The release that the viewer loads. Git ignores it. | no |
| `viewer/public/towns/fixture/` | A small synthetic release for viewer tests. | yes |

## Coordinates

- Metric grid: EPSG:3844 (Stereo 70) for all towns. Absolute datum error of a few metres is accepted, because all layers use the same transform.
- `origin`: the town centre from `town.yaml`, in EPSG:3844, with the terrain elevation at that point.
- Scene axes (glTF, Y up): `x = east - origin.east`, `y = elevation - origin.elevation`, `z = -(north - origin.north)`. The unit is the metre.

## `town.yaml`

```yaml
id: brasov
name: Brașov
centre: {lon: 25.5890, lat: 45.6420}   # Piața Sfatului
size_m: 500          # the detailed scene is a square of this side
buffer_m: 150        # context ring: buildings as plain grey volumes, terrain apron
eubucco_region: RO12
seed: 1
home_camera: {bearing: 30, tilt: 50, zoom: 1.0}
terrain: {source: gedtm30}   # gedtm30 (default) or glo30; see docs/specs/terrain.md
```

## Release files

### `manifest.json`

```json
{
  "schema": 1,
  "id": "brasov",
  "name": "Brașov",
  "built": "2026-12-10T20:00:00Z",
  "origin": {"lon": 25.589, "lat": 45.642, "east": 0, "north": 0, "elevation": 0, "crs": "EPSG:3844"},
  "size_m": 500,
  "buffer_m": 150,
  "home_camera": {"bearing": 30, "tilt": 50, "zoom": 1.0},
  "files": {"scene": {"path": "scene.glb", "sha256": "", "bytes": 0},
            "buildings": {"path": "buildings.json", "sha256": "", "bytes": 0}},
  "licence": "ODbL 1.0",
  "licence_url": "https://opendatacommons.org/licenses/odbl/1-0/",
  "sources": [{"name": "OpenStreetMap", "release": "", "licence": "ODbL 1.0", "credit": "© OpenStreetMap contributors", "url": ""}],
  "stats": {"buildings": 0, "by_height_method": {}}
}
```

### `scene.glb`

One glTF binary file. One mesh for each layer. The node name is the layer name.

| Node name | Content | `_FEATURE_ID` |
|---|---|---|
| `terrain` | Ground surface, detailed square and apron. | no |
| `roads` | Street and square surfaces, draped on the terrain. | no |
| `water`, `green` | Optional surfaces. | no |
| `walls` | Building walls in the detailed square. | yes |
| `roofs` | Building roofs in the detailed square. | yes |
| `context` | Buildings in the buffer ring, plain volumes. | yes |
| `landmarks` | Parametric landmark models. They replace the generated volume of the same building. A landmark can stand in the buffer ring. | yes |
| `trees` | Optional. | no |

- `_FEATURE_ID` is a FLOAT vertex attribute. Its value is the integer `fid` of the building. The viewer reads it for picking and for the source-colour overlay.
- Vertex colours (`COLOR_0`) carry the default palette. The viewer can replace them.
- Normals are present. No textures in v1.
- Target size: at most 3 MB of transfer for the first view (`scene.glb` + `buildings.json`, gzip). The host must serve both files compressed. Measured 2026-12-10: Brașov 0.94 MB, Sibiu 1.06 MB.

### `buildings.json`

```json
{
  "schema": 1,
  "buildings": {
    "17": {
      "osm": "way/123456",
      "name": "Casa Sfatului",
      "kind": "landmark",
      "height_m": 12.8,
      "eave_m": 9.3,
      "levels": null,
      "roof_shape": "gabled",
      "height_method": "eubucco_estimate",
      "height_source": {"dataset": "EUBUCCO v0.2", "id": "", "iou": 0.91, "interval_m": [10.5, 15.0]},
      "centroid": [12.5, -40.2]
    }
  }
}
```

- The key is the `fid` as a string. A `fid` is stable for the same pinned inputs.
- `height_m` is the total height (ridge). `eave_m` is the wall height.
- `centroid` is `[x, z]` in scene coordinates. It is a point inside the footprint (the representative point), not the area centroid.
- `roof_pitch_deg` (optional): the pitch that the roof uses after the height fit.
- `floor_m` (optional): height of the ground floor above the lowest outline sample of the terrain (the plinth). The wall bottom is 0.3 m lower. `height_m` and `eave_m` are measured from the floor.
- `kind`: `building`, `landmark` or `context`.
- `roof_shape`: `skeleton`, `skeleton_cut`, `skeleton_single`, `gabled_fallback`, `tower`, `flat`, `landmark`, or the value of an OSM `roof:shape` tag (see `docs/specs/roofs.md`).
- For a landmark, `height_source` is `{"dataset": "docs/specs/landmarks.md", "id": "<landmark id>"}`.
- `height_method` is one of these values, in priority order:

| Value | Meaning | Label in the viewer |
|---|---|---|
| `override` | Reviewed value from `towns/<id>/overrides/`. | Reviewed |
| `landmark_model` | Parametric landmark model. | Illustrative model |
| `osm_height` | OSM `height` tag. | Mapped height |
| `osm_levels` | OSM `building:levels` × 3 m, plus the roof allowance. | From floor count |
| `eubucco_estimate` | EUBUCCO v0.2 match (IoU ≥ 0.65, unique in both directions). | Estimated |
| `default` | Local type median, else 8 m. | Default |

## Viewer URL state

The viewer keeps its state in the URL hash: `#t=<id>&b=<bearing°>&p=<tilt°>&z=<zoom>&c=<x>,<z>&s=<fid>&o=<overlay>`.
`s` can be a `fid` or an OSM reference (`s=way/123456`). The viewer writes the OSM reference, because a `fid` changes when the OSM input changes. It still reads a number.
A reload of the same URL restores the same camera, selection and overlay.

## Schema 2: tiled release (accepted 2026-12-11, from brief 09)

A town with `tile_m` in `town.yaml` builds a tiled release. The sections above describe schema 1, which Sibiu and the fixtures use. The viewer loads both.

- `town.yaml`: `tile_m` (tile side, metres) and `forest` (bool). `size_m` must be an odd multiple of `tile_m`; `buffer_m` must be 0. Tile (2,2) of a 5 x 5 grid is centred on the origin.
- `manifest.json` `schema: 2`: `files.scene` is replaced by `files.overview` and `tiles: {tile_m, grid, list[{id, i, j, bounds, path, bytes, sha256, gzip_bytes, buildings, tree_instances}]}`. Tile id is `"i_j"`; i counts from the west edge, j from the north edge. Bounds are scene coordinates.
- `buildings.json` stays global and keeps schema 1 records; each record gains `"tile"`. Fids do not depend on the tiling.
- Tile GLB layers: terrain, roads, water, green, forest, walls, roofs, landmarks, trees, and `forest_trees` (instanced with `EXT_mesh_gpu_instancing`, TRANSLATION and SCALE). Terrain tiles use normals from the whole grid. Skirts only on the outer edge of the scene.
- `overview.glb`: per tile `ovt_<id>` (terrain, vertex colours, skirts on four sides) and `ov_<id>` (volumes, no NORMAL, flat-shaded, with `_FEATURE_ID`). The viewer hides both when the tile loads.
- Schema 1 releases load as before.

## v1.3: area-weighted heights and EUBUCCO-only footprints (accepted 2026-12-11, from brief 14)

Add to `town.yaml`:

```yaml
eubucco_transfer: false   # optional. true: area-weighted EUBUCCO height for outlines without a one-to-one match
eubucco_fill: false       # optional. true: EUBUCCO footprints that overlap no OSM building enter the scene
eubucco_fill_skip: {on_water: true, ids: {<EUBUCCO id>: note}}   # optional (v2.46): drop fill footprints that are no building (ships)
eubucco_fill_roofs: pitched   # optional (v2.50): clean outlines and pitched roofs for fill buildings
```

Add to the `buildings.json` record list:

- `osm` is `null` for a building that comes from EUBUCCO only. Then `source` is `{"dataset": "EUBUCCO v0.2", "id": "<EUBUCCO id>"}`. The field `source` is absent for all other buildings. The viewer must not build an OSM link or a `s=way/...` URL from a null `osm`; it uses the `fid`.
- A EUBUCCO-only building has `roof_shape: "flat"` (not with `eubucco_fill_roofs`, v2.50) and `height_source.footprint: "EUBUCCO, no OSM building"`.

Add a row to the `height_method` table, after `eubucco_estimate`:

| Value | Meaning | Label in the viewer |
|---|---|---|
| `eubucco_area` | Mean of the heights of the EUBUCCO v0.2 polygons that overlap the outline, weighted by the overlap area. EUBUCCO covers at least 50 % of the outline. A polygon more than 2 times larger than the outline gives nothing. | Estimată pe suprafață |
| `open_buildings` | v2.59: Google Open Buildings 2.5D Temporal, for a town without EUBUCCO: the 75th percentile of the 1 m pixels inside the OSM outline. `height_source`: `{"dataset": "Open Buildings 2.5D", "rule": "..."}`. | Estimated from satellite images |

`height_source` for `eubucco_area`: `{"dataset": "EUBUCCO v0.2", "ids": ["..."], "covered": 0.91, "spread_m": [9.6, 12.1], "rule": "..."}`. `covered` is the share of the outline (0-1). `spread_m` is the lowest and highest height of the contributing polygons. It is not an error bound.

Update the order list of `height_method`: `override`, `landmark_model`, `osm_height`, `osm_levels`, `eubucco_estimate`, `eubucco_area`, `default`. Add a line to *Changes*: v1.3 (2026-12-11): `eubucco_area`, `osm: null`, `source`, the two `town.yaml` switches. The schema number stays 1.

## Schema 2 overview and detail levels (accepted 2026-12-11, from brief 13)

Schema 2, `overview.glb`: per tile `ovt_<id>` (terrain, 20 m cells, vertex colours, skirts), `ovs_<id>` (main roads, large squares and water draped on that terrain, vertex colours, no NORMAL), `ovl_<id>` (landmark models at full detail, with `_FEATURE_ID`, with NORMAL), `ov_<id>` (flat-top volumes of the other buildings, no NORMAL, with `_FEATURE_ID`). The viewer hides all four when tile `<id>` is loaded and shows them again when it unloads. The viewer may load a tile only when it is close enough for the detail to matter and may unload it at any time; the overview must show the town without any tile.

## v2.2: walls, tile assignment, inner skirt (accepted 2026-12-11, from brief 16)

- Schema 2 tile: optional layer `walls_city` (flat shaded, no NORMAL, not pickable). Overview: optional node `ovw_<tile>` (same rules, no NORMAL).
- A building belongs to the tile of the representative point of its whole outline, also when clipping cuts it into pieces.
- A tile has a vertical skirt of 3 m on each border that has a neighbour tile (the outer skirt of the scene stays deep).
- A landmark record may carry `osm: "node/<id>"`.
- Overview road choice follows the `highway` class, not only the width.

## v2.3: landmark placement extensions (accepted 2026-12-11, from brief 18)

- A landmark record in `buildings.json` may carry `floor_m`: the floor level in metres above the lowest outline sample.
- An entry of `landmarks.yaml` may use `anchor: line` (the outline names an OSM way; the frame starts at its first node), `floor_m: <number>|centroid`, `model: wall_tower` (one shared tower model with parameters) and `expect.angle_tol_deg`.
- `height_source.dataset` of a landmark names its spec file. The viewer shows one label for each spec file.

## v2.4: unlit landmark faces (accepted 2026-12-15, from brief 20)

- A tile may hold a layer `landmarks_unlit`, and the overview a node `ovu_<tile>`. They carry `_FEATURE_ID` like `landmarks` and `ovl_<tile>`.
- The viewer draws them without lighting (a basic material with vertex colours). They can be picked and they cast shadows.
- Use: faces that must keep their colour from every direction, such as the white letters of the Tâmpa sign.
- A thin closed polygon tagged `barrier=city_wall` with `building=*` is a wall, not a building: the pipeline draws it in `walls_city` along its outline.

## v2.5: sea, rails, bridges, piers (accepted 2026-12-15, from brief 24)

- Tile layers (schema 2) and `scene.glb` (schema 1) may carry: `rails` (draped strips: ballast of rail, light rail and narrow gauge 3.0 m, tram 1.4 m; offsets +0.14 and +0.16 m above the terrain; vertex colours; no `_FEATURE_ID`; the viewer draws it over `roads` by polygon offset), `bridges` (deck ribbons and approach ramps of ways with `bridge=*`; closed solids; vertex colours; not pickable), `piers` (grey prisms of `man_made=pier|breakwater|groyne|quay` on the sea; not pickable).
- `water` may hold the sea: a flat surface at sea level, plus a wall 2.5 m deep under its edges on the outer border of the scene. The sea is built from `natural=coastline` (land on the left of the way).
- Overview: `ovs_<tile>` also holds the sea and rails (6 m wide); new node `ovb_<tile>`: decks of main roads and rails, and piers (flat shaded, no NORMAL, not pickable). The viewer hides `ovb_<tile>` when tile `<tile>` is loaded, as for the other overview nodes.
- `centroid` is `[x, z]` in the scene frame (x east, z south = minus the Stereo 70 northing offset). It is the frame of the viewer `c=x,z` parameter. (Already stated; add the second sentence.)
- A closed outline with `man_made=lighthouse|tower|chimney` or `tower:type` and no `building` tag is a building with `roof_shape: tower`; without a `height` tag its height is 15 m with `height_method: default`.

## v2.6: cone roofs, unlit parts in schema 1, wall-polygon rule (accepted 2026-12-15, from brief 27)

- `roof_shape` also takes the value `cone`.
- `scene.glb` (schema 1) may carry the layer `landmarks_unlit`, as a tile does (v2.4): the parts of a landmark model that the viewer draws without lighting. It carries `_FEATURE_ID`. A model with no such part writes `landmarks` only.
- Replace the v2.4 wall-polygon line with: A closed polygon tagged `barrier=city_wall` with `building=*` is a wall, not a building, when its mean width `2A/P` is at most 4 m and the town is tiled with a `walls:` key. It is drawn in `walls_city` along its middle. Any other such polygon is a building.
- **Source registry:** `SOURCES.json` is changed only through `fetch.pin`: flock on `SOURCES.json.lock`, read again, merge, write a temporary file, rename, sorted keys; a pinned name never gets another sha256. `pipeline/sources.lock.json` holds the entries that builds of this repository use. The osmium crop and the GEDTM30 window are written to `*.<pid>.part` and renamed.

## v2.7: buildings with parts as one group (accepted 2026-12-15, from brief 28)

- A record in `buildings.json` may hold `parent`: the OSM id of the outline that the record is a piece of (a `building:part`, the remainder of the outline, or a second item of the same OSM object). A part without a name takes the name of the outline. Records, `fid` values and `_FEATURE_ID` do not change; every `.glb` is byte-identical to v2.6.
- The top-level `groups` object has one entry for each `parent` value, keyed by the outline id: `{name|null, kind, height_m, top, fids[]}`. `height_m` is the height of the tallest piece and `top` is its `fid`. The object is absent when the town has no group. A release without `groups` is valid.
- Viewer: a click on a piece selects the group (all pieces highlighted; the card shows the outline name, "Clădire · N părți" and the height of the tallest piece). A second click on a piece of the selected group selects that piece alone. The URL `s=` may hold a key of `groups`; "copy link" writes the outline id for a group.
- A landmark `outline` in `landmarks.yaml` may be a `parent` id: the model then replaces every piece of the group.

## v2.8: main piece of a group, forest in the overview, trails and rail lines (accepted 2026-12-16, from brief 29)

- **`groups` entry:** optional `main` (`fid` of the piece with the largest footprint; a tie goes to the lowest `fid`) and `main_height_m` (its height). `top` and `height_m` stay the tallest piece. A release without the two fields is valid; the viewer then uses `top` and `height_m`.
- **Viewer:** the card of a group shows `main_height_m` as the main number, with the source of the `main` piece, and a second line `vârf ≈ N m` when `height_m` is clearly higher. The card of a single piece has a link "Toată clădirea" that selects the group.
- **Overview:** `ovb_<tile>` may also hold static forest cones (flat shaded, no NORMAL).
- **Layers (informative):** `roads` may hold earth-toned trail strips; `rails` holds the ballast strip and two rail lines.
- **Known limit:** the largest footprint can be a low base under a tower (Hotel Continental, Timișoara: 7 m shown, top 50 m).

## v2.9 (viewer rule): first view inside the budget (accepted 2026-12-16, from brief 37)

- **First view (schema 2):** the viewer loads the overview, `buildings.json` and, before the first interaction or at most 3 s after the first frame, only the tiles that the screen shows, nearest first, while the estimated compressed transfer stays at or under 3 MB with the viewer shell. It estimates the transfer from `gzip_bytes` in the manifest, so `gzip_bytes` is required for the overview and every tile. The tile under the view centre and the tile of a linked building always load. After the first interaction, or after 3 s, the normal detail rule applies.
- **The budget limits the first view, not the total:** a visitor who waits downloads the rest (Brașov 5.56 MB in all).
- **Windows:** while the source-colour overlay is on, the window pattern is off.
- The 3 s idle time is an assumption. The record fields for aerial roof colour (brief 36) will take the next version number.

## v2.10: roof colour from aerial imagery (accepted 2026-12-16, from briefs 35 and 36)

- **`town.yaml`:** `aerial: {roof_colour: true}`; off by default. With the switch off the release is unchanged. A build never fetches: `python -m pipeline aerial-fetch <town.yaml>` pins the image first.
- **`buildings.json` record, optional:** `roof_colour` (`#rrggbb`, the colour the scene used), `roof_family` (`red`, `brown`, `grey`, `light`), `roof_source` = `{method: "roof_colour/1:trusted" | "roof_colour/1:neighbour" | "override", px?, score?}` (`override`: v2.28). Absent = palette colour. Landmark models keep their specified colours.
- **`manifest.sources[]`:** one entry for the image source, with `credit`, `licence`, `licence_url`, `release`, `url`, `changes` and `caveat` (the service states no licence of its own).
- **`manifest.stats.aerial`:** `dataset`, `service`, `image_date`, `fetched`, `method`, `pinned`, `shift_m`, `fit`, `buildings`, `by_result`, `trusted_by_family`.
- **Viewer:** the card row "Culoarea acoperișului" says "din ortofoto 2017–2020", or "după acoperișurile vecine, din ortofoto 2017–2020". It never says "real colour".
- **Scene colour:** a palette tone of the family, moved halfway toward the sample in lightness and hue; the chroma is the palette's. Deviations from `docs/specs/aerial-extractor.md` §4.1 are listed in `docs/briefs/reports/36-aerial-1.md`.

## v2.11: wall coordinates for the window pattern (accepted 2026-12-16, from brief 39)

- **`_WALL`** (layer `walls`): a vertex attribute with four unsigned 16-bit integers, not normalised.
  - x: offset `c` of the wall coordinate, `(c + 2048 m)` in 1/16 m. The distance along the wall run of a point at scene (X, Z) is `u = X*tx + Z*tz + c`, with `(tx, tz) = (nz, -nx)` over the length of `(nx, nz)` from the face normal.
  - y: length of the wall run in 1/16 m; 0 means no pattern.
  - z: height above the building floor, `(z + 32 m)` in 1/64 m; the plinth lies below 0.
  - w: bits 0–8 eave height above the floor in 1/4 m; bits 9–11 building class (0 none, 1 house, 2 old core, 3 grid, 4 hall); bit 12 shop level; bit 13 party wall.
- A wall run is a chain of outline edges that bend by less than 15 degrees. The viewer centres whole window bays on a run.
- Class 0: outbuildings, sheds, garages, ruins, towers, places of worship, buildings under 30 m² or with an eave under 3.5 m.
- A viewer may draw windows on classes 1 to 4 outside party walls. The plinth takes a stone tone. A release without `_WALL` has no window pattern. Landmark models have no pattern.
- Cost (measured, gzip): tiles +2.5% to +5.9%. Positions, colours, normals, indices and `_FEATURE_ID` are unchanged.

## v2.12: towns outside Romania — projection, OSM extract, heights without EUBUCCO (accepted 2026-12-17, from brief 42)

New optional keys in `town.yaml`. Each default gives the behaviour of v2.11, and the nine Romanian towns build to the same bytes.

- `crs` (default `"EPSG:3844"`): the metric grid of the scene, a projected CRS in metres. `manifest.origin.crs` names it; `origin.east` and `origin.north` are in it. The EUBUCCO match always runs in EPSG:3035. The aerial stage requires EPSG:3844 and stops the build otherwise.
- `osm: {url}` (default: the Geofabrik Romania extract). The OSM entry of `sources` names the extract.
- `heights: {source: eubucco | none}` (default `eubucco`). With `none` the build reads no EUBUCCO file, `eubucco_region` is not required, and `sources` does not list EUBUCCO. A release lists a source only when the build used it.
- `sea: {level_m}` (default 0).
- `sources_lock` (default `pipeline/sources.lock.json`): the lock file for the pins of this town, so that a town outside Romania does not change the Romanian pins.
- Terrain: the build reads every GLO-30 tile that touches the window and merges them; the GLO-30 entry of `sources` lists each tile. With `terrain: glo30` no GEDTM30 window is needed and check T1 is skipped.

Verified with one test town (`towns/luxembourg/`, EPSG:32632, 500 m, 831 buildings, no EUBUCCO). Not verified: a window across a whole-degree line on real tiles, a town outside Europe, a coast outside Romania.

## v2.13: roof reason (accepted 2026-12-17, from brief 44)

- `buildings.json` record, optional: `roof_reason`. Value today: `aerial_tile`, when the roof stage kept a pitched roof for a building that the flat rules by area, levels or tall block would make flat, because of its trusted tile roof colour (`roofs.md` §10). The viewer does not read it yet.

## v2.14: trees and yard green from aerial imagery, `aerial-2` (accepted 2026-12-17, from brief 43)

- `town.yaml`: `aerial: {trees: true, yard_green: true}`, default off. Both need `roof_colour` on, because they use its shift. With the switches off, a build gives the bytes of v2.13.
- The `trees` layer holds OSM tree points and aerial crowns with the same mesh, scaled by the crown radius (height 2.7 × radius, limited to 4 to 16 m). The `green` layer holds OSM green and aerial yard patches. The overview has no aerial trees or patches.
- Budget: a tile (or the scene of a schema 1 town) grows by at most 10% gzip against a build without the module. The build keeps items by area per byte and drops the rest.
- `manifest.stats.aerial.trees_green`, optional: `method` (`trees_green/1`), `veg_share`, `trees_found`, `trees_candidates`, `trees_kept`, `osm_trees`, `osm_trees_matched`, `osm_match_share`, `green_m2`, `green_m2_kept`, `green_polygons`, `unmapped_ground_m2`, `green_share_of_unmapped`, `base_gzip_estimate`, `extra_gzip_estimate`, `min_kept_radius_m`.
- The aerial entry of `manifest.sources` gets `changes_trees_green`.
- The raw 3 MiB limit of a schema 1 `scene.glb` does not apply with the module on; the gzip budget is the rule there.

## v2.15: aerial crowns as instances, fewer false crowns (accepted 2026-12-17, from brief 46)

- `town.yaml`: no new key. `aerial.trees` writes the crowns to the layer `aerial_trees`, not to `trees`. This replaces the `trees` sentence of v2.14.
- Layer `aerial_trees` (tile GLB and schema 1 `scene.glb`): the aerial crowns, instanced with `EXT_mesh_gpu_instancing` (TRANSLATION, SCALE). The prototype is the crown mesh of the `trees` layer at radius 1 and height 1. The scale is (r, h, r) with h = 2.7 r, limited to 4 to 16 m. Positions are snapped to 1/8 m. The layer is not pickable. The `trees` layer holds OSM tree points only. A release without the layer is valid.
- `manifest.tiles.list[].aerial_tree_instances`, optional: the number of instances in `aerial_trees`. `tree_instances` stays the count of `forest_trees`.
- No crown and no yard green inside, or within 2 m of, an OSM `leisure=pitch`, `leisure=track`, `leisure=swimming_pool`, `amenity=fountain` (a node gets a 2 m disc) or a water polygon.
- Roof test: no crown where the crown disc has a mean vegetation index below 0.13 and a mean 5×5 luminance deviation below 9.0. Yard green gets the same test per pixel.
- `stats.aerial.trees_green`: new fields `trees_removed_no_crown_zone`, `trees_removed_roof`, `green_m2_removed_no_crown_zone`, `green_m2_removed_roof`. `trees_kept` counts instances.
- Budget: unchanged (at most 10% gzip against a build without the module). The base of the estimate includes the instanced forest.

## v2.16: yard green as a terrain tint (accepted 2026-12-17, from brief 48)

- `aerial.yard_green` no longer writes draped meshes to `green`. The kept yard patches are a texture of the terrain layer (tile GLB, or the `scene.glb` of schema 1). This replaces the `green` sentence of v2.14.
- Terrain primitive: `TEXCOORD_0` (float32 VEC2) and a material with `baseColorTexture`: a palette PNG, `image/png`, clamp-to-edge, linear filter with mipmaps. One pixel is 1 m. A tile texture covers the tile box (row 0 is the north edge). The `scene.glb` texture covers the patches plus a white border of 2 m. The texel is white outside the patches and (214, 252, 214) (sRGB) inside.
- The viewer multiplies the vertex colour by the texture. A yard gets the `green` palette colour (132, 160, 112) at the terrain base colour; the ground noise and the slope tint stay.
- The `green` layer holds OSM green only. A release without the texture is valid. The overview has no texture.
- `stats.aerial.trees_green.tint_png_bytes`: total size of the PNGs. `green_m2_kept` is the area of the kept patches.
- Budget: unchanged (at most 10% gzip against a build without the module). A patch costs its share of the PNG, plus once the texture coordinates (about 8.5 KB gzip for a 500 m tile).

## v2.17: aerial fit by sharpness, channel gain (accepted 2026-12-17, from brief 50)

- `town.yaml`: `aerial.grade: {gain: [r, g, b]}`, optional. A fixed gain for each channel, applied to the photo window when it is read. The pinned photo is unchanged. Default: none.
- `manifest.stats.aerial.fit`: optional `sharpness` and `accepted_by` (`"sharpness"`), only when the sharpness rule accepted the fit (`docs/specs/aerial-extractor.md` §3).
- `manifest.stats.aerial.grade_gain`: the gain, when set.

## v2.18: closed yard green mask; ground tint classes behind a switch (accepted 2026-12-17, from brief 49)

- Yard green mask: a closing with a disc of 1.5 m radius (gaps up to 3 m) and a fill of holes up to 60 m². Green grows only on unmapped ground that is not a no-crown zone or a photo roof. This changes the bytes of every town with `aerial.yard_green`.
- `town.yaml`: `aerial: {ground_tint: true}`, default off; it needs `roof_colour`. It is off in all towns (2026-12-17): the patches are blotchy, and pale roofs of unmapped buildings read as paved.
- With the switch on, the tint texture of v2.16 gets two more palette entries: paved (146, 146, 130) and bare (156, 148, 118), on unmapped ground only. No channel is brighter than the terrain base colour. Minimum patch 20 m². `manifest.stats.aerial.ground_tint` holds the m² per class.
- Budget: unchanged.

## v2.19: aerial shift field (accepted 2026-12-17, from brief 53)

- `manifest.stats.aerial.shift_field`, optional: `{"origin_m": [x, y], "cell_m": [w, h], "dx": [[...]], "dy": [[...]]}`. `origin_m` is the south-west corner of the block grid in local metres. `dx` and `dy` are the shift in metres (east, north), rows from south to north, columns from west to east, one value for each block centre. `stats.aerial.shift_m` stays the scene shift. The viewer ignores the field.
- The field changes the roof colours, crowns and yard green of every aerial town (`docs/specs/aerial-extractor.md` §8).

## v2.20: palette roof colour and viewer switches for aerial details (accepted 2026-12-18, from brief 58)

- `buildings.json` record, optional: `roof_palette` (`#rrggbb`). It exists exactly when `roof_colour` exists. It is the palette colour that the roof would have without the aerial stage (the flat grey tone when `roof_reason` is `aerial_tile`). The scene never uses it. The viewer shows it when the roof switch is off.
- The viewer reads `roof_colour`, `roof_palette`, `roof_source.method` (`trusted` is the photo, `neighbour`; no `roof_colour` means palette), and `manifest.stats.aerial.trees_green.trees_kept` and `.tint_png_bytes` (whether a town has aerial trees and yard green).
- Viewer: the display menu "Detalii din aerofoto" has three switches (roof colours, trees, yard green), all on by default, and the overlay "Sursa culorii acoperișului". Link: `x=` lists the switches that are off (`roof`, `trees`, `green`); `o=colour` is the overlay. A switch changes colour or visibility only. It does not change the roof shape or the download.
- Landing (brief 57): an address without `t=` shows the index of `towns/index.json`. `towns/<id>/thumb.webp` is an optional build output for the index (at most 40 KB), not part of the release contract.

## v2.21: addresses and OSM details of a building, `info.json` (accepted 2026-12-19, from brief 80)

- New optional release file `info.json`, listed in `manifest.files.info` = `{path, sha256, bytes, gzip_bytes}`. A release without it is valid. The viewer loads it after the first view; it does not count against the first-view budget.
- Shape: `{"schema": 1, "info": {"<fid>": record}}`. A fid without any detail has no record. Keys are sorted; two builds give identical bytes.
- Record, every key optional:
  - `addr`: a list of addresses, `[{"street", "housenumber", "postcode"?, "city"?, "from"}]`. `from` is `"building"` (the `addr:*` tags of the outline or of its `parent`) or the OSM node reference (`"node/123"`) of an address node inside the footprint or on its outline. The building's own address comes first, then nodes sorted by OSM id. Duplicates (same street and number) appear once. `addr:place` stands in for `addr:street` in a village without street names.
  - `tags`: OSM tags of the outline from this allowlist, as strings: `name:ro`, `name:hu`, `name:de`, `old_name`, `alt_name`, `official_name`, `building`, `amenity`, `shop`, `tourism`, `historic`, `heritage`, `ref:RO:LMI` (also read from `ref:RO:lmi`), `wikidata`, `wikipedia`, `website`, `start_date`, `architect`, `building:architecture`, `opening_hours`, `description`, `inscription`. Other tags are not copied. `building=yes` is not copied: it is on almost every outline (Brașov: 5,709 of 5,710 records), so it is no detail.
  - `pois`: the tagged OSM nodes inside the footprint or on its outline that carry `name`, `amenity`, `shop`, `tourism`, `office`, `craft`, `healthcare` or `historic`, sorted by OSM id, at most 20. A named node without one of these keys takes `kind` from its first other tag (sorted), if any: `[{"osm": "node/1", "name"?, "kind"?: "<key>=<value>", "addr"?: "<street> <number>", "website"?, "opening_hours"?}]`. A node that has only `addr:*` tags is an address node (see `addr`), not a POI. `entrance` nodes count only for their address.
- A piece with a `parent` gets the address and tags of its outline when it has none of its own. The `groups` entry does not repeat them.
- Viewer: the card shows the first address under the title, and a section "Date OSM" with the other addresses, the tags (Romanian labels), the POIs and a link to the OSM object. A link is shown only for `http`/`https` values and for `wikidata`/`wikipedia`, built from the value. All text goes in as text, never as HTML.

## v2.22: stable links to EUBUCCO-only records, honest counts and credits (accepted 2026-12-18, from brief 70)

- **Source id.** A record without an OSM reference (`osm: null`, an EUBUCCO-only footprint) gets `src: "eub/<EUBUCCO id>"`. A record with an OSM reference gets no `src`. The id is the EUBUCCO polygon id of the pinned release; the release itself is named in `manifest.sources`.
- **Link.** The viewer writes `s=eub/<id>` for such a record and reads it back through the same index as `way/…`. A link `s=<number>` (a bare `fid`) stays readable for old links, but the viewer no longer writes it for a record that has an OSM reference or a `src`. A bare `fid` that does not exist in the release gives the existing "unknown reference" notice.
- **Counts.** `manifest.stats.selections`: the number of things a visitor can select inside the detailed square: one for each group, plus one for each record without a `parent`, context excluded (buildings and landmark models count; overseer correction at the merge). The landing card shows this number when present, else `stats.buildings`.
- **Language (v2.26).** The `changes`, `changes_trees_green` and `caveat` texts of `manifest.sources` are in Romanian, because the viewer shows them as they are. Names, credits, licences and releases stay as the source gives them.
- **Credits from counts.** The EUBUCCO `changes` text is built from the counts of the build: heights matched (n), heights by area transfer (n), footprints added without an OSM building (n). A part with n = 0 is left out. The sentence "the footprints are not used" appears only when no footprint was added.
- A release without `src` or `stats.selections` stays valid; the viewer falls back.
- Implementation notes: a group of `kind: context` is not counted (a context piece is outside the detailed square). A landmark record without a `parent` is not counted, as the rule above says. On the Sibiu release (1,077 rows) the count is 25 building groups + 285 loose buildings = 310.

## v2.23: information layers, `layers.json` (accepted 2026-12-19, from brief 81)

Input: the point layers of the GISint project, `~/xdev/g2/GISint/docs/contract-out.md` v1 (GeoJSON in EPSG:4326, one `.meta.json` for each file, `data/out/index.json`).

- **`town.yaml`:** optional `layers: [<layer id>, ...]`. Absent = no layers.
- **Pinning:** the command `layers-pin <town.yaml>` reads GISint `data/out/index.json` (root: env `GISINT_OUT`, default `~/xdev/g2/GISint/data/out`). For each listed layer it picks the newest files by extent, in this order: the town id, then county files (the `bbox` of each meta file decides which counties touch the town box), then `ro`, then a named sample box. It takes the first choice whose files together cover the town box; else the choice that covers the largest part, and the build log names the part that is not covered. It copies each file with its meta file to `sources/layers/` and pins both by sha256 in `sources.lock.json` through `fetch.pin`. A build reads only pinned copies; it never reads GISint directly. Features in several files of one layer (county edges) appear once, by `id`.
- **Release file:** optional `layers.json`, listed in `manifest.files.layers` = `{path, sha256, bytes, gzip_bytes}`. The viewer loads it after the first view. Shape:
  `{"schema": 1, "layers": [{"id", "title", "licence", "credit", "separable", "count", "features": [...]}]}`, layers in `town.yaml` order.
- **Feature record:** `{"id", "title", "kind", "coord_quality", "precision_m"?, "fields", "url"?, "lmi"?, "osm"?, "xz": [x, z], "y", "fid"?, "join"?}`. `precision_m` is copied from the source (GISint sets it when an approximate point is off by more than 50 m); the viewer shows it in the pin card. `xz` is the scene position of the source point; `y` is the terrain height there (the top of the building when `fid` is set). Only features whose point lies in the town box are kept. Features sorted by `id`.
- **Join to a building**, first rule that matches:
  1. `osm`: a building record with the same `osm` or the same `parent` → the outline's fid (`join: "osm"`).
  2. `lmi`: a building whose `ref:RO:LMI` tag (key compared without case) equals the code (`join: "lmi"`). Several buildings with the code: the one with the largest footprint.
  3. Point inside a footprint, **only when `coord_quality` is `exact`** (`join: "inside"`). An `approx` or `geocoded` point is never joined by position: a Wikidata point lies a median 36 m from the object (GISint, Brașov sample).
  No match: no `fid`; the feature is a free pin.
- **Sources:** each layer adds one entry to `manifest.sources` with its `title`, `licence`, `credit` and the GISint file name and sha256 as `release`.
- **Licence gate:** a layer whose `licence` is `"none stated"` or contains `permission:` (a combined licence lists one entry for each source) is built, but `scripts/deploy.sh` refuses a release that holds it unless its pinned meta file has `approval` (GISint contract-out, 2026-12-19: the owner's decision, with date and scope). The layer record in `layers.json` copies `approval` when present. No key in `town.yaml`.
- **Viewer:** a menu "Straturi" with one switch for each layer, all off by default. A pin is a small screen-size marker at `(x, y, z)`, one colour for each layer; an `approx` or `geocoded` pin is hollow. A click on a pin opens a card with `title`, `kind`, `fields` (key and value as text), `url` (only `http`/`https`), the coordinate quality in words ("poziție aproximativă") and the layer credit. A pin with a `fid` sits on top of its building; a click on it selects the building. The building card lists the layer features joined to it (title, layer name) under the OSM section. Link key: `l=` lists the layers that are on (`l=lmi,osm-water`).

## v2.24: named views and a thumbnail camera (accepted 2026-12-19, brief 72)

- **`town.yaml`:** optional `views`: a list of `{id, name, bearing, tilt, zoom, cx, cz}`. `name` is Romanian UI text. `cx` and `cz` are local metres, as in the link key `c=`. The home view is not repeated in the list.
- **`town.yaml`:** optional `thumb_camera`: `{bearing, tilt, zoom, cx?, cz?}`. `cx` and `cz` default to 0.
- **Manifest:** `views` and `thumb_camera` are copied unchanged. A key that is absent or empty is left out.
- **Viewer:** when `views` exist, the place picker (the window on the town name) shows them under the heading "Vederi", above the towns. A choice animates the camera to the view and writes the link as any camera move does. The viewer does not read `thumb_camera`.
- **Thumbnail script:** `viewer/scripts/thumbs.mjs` renders the thumbnail from `thumb_camera` when present, else from `home_camera`.
- A release without these keys stays valid and looks as before. The `.glb` files and `buildings.json` do not change.

## v2.25: layer labels, safer position join, pins on the roof (accepted 2026-12-19, from brief 83)

- **Feature record, optional:** `kind_label`, copied from the GISint property `kind_label` (Romanian). The pin card and the building card show `kind_label`; without it they show the layer title only, never the English `kind` slug.
- **Join rule 3** (point inside a footprint, exact points only) skips a building that has an LMI code (`ref:RO:LMI`, key without case) different from the feature's `lmi`. It also skips a named building whose name shares no distinctive word (4 or more letters, without diacritics, not a generic word such as casa, muzeul, biserica, palatul) with the feature title; GISint uses the same rule. Reason: an OSM node of one monument can lie inside the outline of another monument (Brașov: `BV-II-m-A-1142`, the parish house, inside the Black Church, which has no LMI tag).
- **Pin of a joined feature:** `xz` is the representative point of the building (`centroid` of its record) and `y` is the absolute height of the building's top (ridge) in scene coordinates. The source point stays in a new key `src_xz`. A free pin is unchanged.
- **Sources:** a layer entry in `manifest.sources` has `licence_url` when its licence is a known public licence (ODbL 1.0, CC BY 4.0, CC0 1.0, CDLA-Permissive-2.0, Apache-2.0, CC BY-SA 4.0); for a combined licence, the URL of the first known one. Else no `licence_url`.

## v2.27: polygon layers as lines on the terrain (accepted 2026-12-19, from brief 84)

- **Input:** GISint layers with `Polygon` or `MultiPolygon` geometry: `uat-ancpi` (administrative units), `protected-areas`, `neighbourhoods`. A layer holds one geometry type; the build stops on a mixed layer. A neighbourhoods feature with a `Point` geometry is skipped (count it in the log).
- **Build:** each polygon is projected, clipped to the town box, and its boundary inside the box is kept as lines (the box edge is not a boundary). Each line is simplified to 2 m, sampled every 5 m or less, and draped: `y` = terrain height + 1.5 m. A polygon whose boundary does not cross the box but which holds the whole box gets no line and is listed in `around` (for example the town's own UAT).
- **Feature record (polygon layer):** `{"id", "title", "kind", "kind_label"?, "fields", "url"?, "lines": [[[x, y, z], ...], ...], "label": [x, y, z]?}`. `label` is the representative point of the clipped polygon when it lies inside the box at more than 30 m from the box edge. No `fid`, no join to buildings.
- **Layer record, optional:** `"geometry": "polygon"` (absent means points) and `"around": [{"id", "title", "kind_label"?}]`.
- **Viewer:** a polygon layer has a switch in "Straturi" like a point layer (off by default). Lines are thin, one colour for each layer, drawn over the terrain and under the buildings' roofs. A `label` is a small text tag with the title; a click on it opens the same card as a pin (title, kind label, fields, link, credit). `around` features appear as one line in the layer's switch ("în: Municipiul Brașov").
- **Budget:** the lines of one layer add at most 100 KB gzip to `layers.json` for a 2.5 km town; else the simplification grows to 5 m and the build log says so. If the lines still exceed 100 KB gzip, the sample step grows from 5 m to half the terrain cell (brief T10; a 20 m mesh: 10 m; a 10 m mesh: no change), and the log says so. The step matters most: in the 63 km scene of Făgăraș the tolerance 5 m to 20 m saves 3 % of the bytes, the step 5 m to 10 m saves 48 %. A step of a whole cell sinks the line up to 1.2 m under the mesh. No key changes.
## v2.31: area scenes — routes, pistes, lifts, places (accepted 2026-12-18, track T; spec `docs/specs/trails.md`)

The briefs and reports T02 to T06 call this section `vA.1`, its placeholder number on the branch `trails`. Every key below is optional; a scene without `kind: area` builds to the same bytes as before.

- **`town.yaml`:** `kind: town | area` (default `town`). `terrain.cell_m` (default 10): the grid step of the tile terrain; the overview cell is 2 × `cell_m`. `home_camera.target: [x, z]` (default the origin). For `kind: area`: check T1 runs on open ground, T7 is information, the forest has a cap for each tile and no release cap, the overview has no forest cones (`trails.md` §2 to §4).
- **`manifest.json`:** `kind` (absent = `town`); `files.routes` and `files.places` (`path`, `sha256`, `bytes`, `gzip_bytes`); `stats.routes`: `{lines, line_km, by_kind: {hiking, piste, lift, bike}, trees}`; `home_camera.target`.
- **Tile layers:** `pistes` (draped piste bands, meadow tone, 0.10 m over the terrain, vertex colours, not pickable; the viewer recolours it in the winter look) and `lifts` (support prisms, flat shaded, no NORMAL, not pickable). Overview: `ovs_<tile>` also holds the piste bands.
- **`routes.json`** (schema 1). Coordinates are scene coordinates `[x, y, z]` in metres, rounded to 0.1 m, flat in one array; `y` is the terrain height, or the cable height for a lift.

```json
{
  "schema": 1,
  "lines": {
    "12": {"kind": "hiking", "osm": "way/123", "xyz": [0.0, 12.3, -40.0, 9.1, 13.0, -52.4], "len_m": 15.4, "routes": ["relation/456"]}
  },
  "routes": {
    "relation/456": {"kind": "hiking", "name": "Poiana Brașov – Vf. Postăvaru", "ref": null, "network": "lwn",
      "mark": {"colour": "red", "shape": "cross", "osmc": "red:white:red_cross"},
      "len_m": 6400, "len_full_m": 6400, "min_m": 1020, "max_m": 1780,
      "chain": [[12, 0], [13, 1]], "climb_m": 790, "descent_m": 30, "lines": [12, 13]},
    "way/789": {"kind": "piste", "name": "Lupului", "ref": "1", "difficulty": "advanced", "len_m": 2843, "min_m": 1050, "max_m": 1757, "lines": [20]},
    "way/790": {"kind": "lift", "lift": "gondola", "name": "Postăvarul Expres", "len_m": 2070, "rise_m": 640, "clearance_min_m": 3.5, "lines": [31]}
  }
}
```

  - `lines[].kind`: `hiking`, `bike`, `piste`, `lift`. A line id is an integer as a string, stable for the same pinned inputs. `routes` on a line lists the route keys in display order.
  - A route key is the OSM reference of the relation, or of the way when no relation groups it. `min_m` and `max_m` are absolute elevations (not scene `y`).
  - `chain`, `climb_m`, `descent_m`, `len_full_m`, `ref`, `mark` are optional.
- **`places.json`** (schema 1): `{"schema": 1, "places": [{"kind": "peak", "name": "Postăvaru", "osm": "node/26862744", "ele_m": 1799, "xyz": [778.0, 430.0, 1221.0]}]}`. `kind`: `peak, saddle, hut, shelter, spring, viewpoint, cave, station, parking`. `ele_m` is the OSM `ele` tag and is absent without it; `xyz[1]` is the terrain height in the scene.
- **`tracks.json`** (schema 1, optional, private): `{"schema": 1, "private": true, "source": "owner GPX", "activities": N, "tracks": [{"kind": "ride", "year": 2025, "xyz": [...]}]}`. It holds the own tracks of the owner, clipped to the scene square, draped on the terrain, in scene coordinates like `routes.json`. No name, no time stamp, no activity id. `kind`: `ride`, `hike`, `run`, `ski`, `other`. The `tracks` command adds `files.tracks` (with `private: true`) to the manifest of its own copy of the release. A release without `files.tracks` is public. `scripts/deploy.sh` never sends `tracks.json` and refuses a release that lists it without `--allow-private`. The viewer shows the layer **Urmele mele** only when `files.tracks` exists; link key `k=1`.
- **Viewer URL:** `l=` lists the route layers that are off (`hiking`, `piste`, `lift`, `bike`); `w=1` is the winter look; `s=` may hold a route key.
- **`towns/index.json`:** an entry may carry `kind: "area"`.
- **As built (brief T03; reasons in `trails.md` §11):** `len_m` is the horizontal length. `stats.routes.by_kind` counts lines; `line_km_by_kind` gives the km for each kind; `trees` is the number of forest trees that the piste bands removed. `len_full_m` exists only when the crop holds every member way of the relation. A place has a name. Routes on a shared line are ordered: a route with a mark first, then by network (`lwn`, `rwn`, `nwn`, `iwn`), then by OSM number. A ski relation gives a line to each member way, also without `piste:type`; only a way with `piste:type` has a band. A piste band has a gap where a road, a square or water crosses it.

## v2.35: area scenes — land cover texture on the overview, optional ground photo (accepted 2026-12-21, brief T07; the author gives the final number at the merge)

Every key below is optional. A scene without `kind: area` builds to the same bytes as before. A scene with `kind: area` and without `aerial: {ground_photo: true}` has no `ortho.webp`.

- **Overview land cover texture (`kind: area` only).** The nodes `ovt_<tile>` of `overview.glb` carry one shared base colour texture (an RGBA PNG, material `overview_cover`) and a `TEXCOORD_0` for each vertex. The texture covers the scene square (`-size_m/2 .. +size_m/2` on both axes), row 0 is the north edge, 4 m for one pixel (1,750 px for 7 km), clamp at the edge. The vertex colour of `ovt_<tile>` is white: the viewer multiplies the vertex colour by the texture.
  - **RGB** is the colour that a loaded tile shows from above: the bare ground colour of `scene.ground_colour` (the quiet base tone, the rock tint on a slope, the slow variation), covered by the palette colour of `green` (this includes the piste bands), `forest`, `water`, and the flat overview surfaces (`piste`, `road`, `plaza`, `rail`), in the order of the tile. An edge is antialiased (the masks are drawn at 2 × and averaged).
  - **Alpha** is the wooded share: 255 is forest ground (`natural=wood`, `landuse=forest`, without the piste bands, and not covered by a road, a square or water), 0 is any other ground, antialiased. The material is opaque: the viewer reads the alpha as a number and does not blend with it.
  - The tile terrain has no such signal and needs none: its wooded ground is the layer `forest`, and the viewer treats all of that layer as wooded.
  - `manifest.stats.overview_cover`: `{mpp, size, png_bytes, alpha: "wooded", wooded_share}`.
  - The skirt of the overview terrain is white, so the texture colour shows on it too.
- **Ground photo (optional).** `town.yaml`: `aerial: {ground_photo: true, ground_px_m: 2}` for `kind: area` with a pinned orthophoto (`python -m pipeline aerial-fetch`). Default off. It writes `ortho.webp`: the pinned orthophoto cut to the scene square and averaged to `ground_px_m` metres for one pixel (default 2), WebP quality 80. `manifest.files.ortho`: `{path, sha256, bytes, px_m, size, quality, box}`; `box` is `[x0, y0, x1, y1]` in local metres (y north), row 0 of the image is the north edge. Nothing else in the release depends on the file. The release credits (`manifest.sources`) name the imagery with `aerial.credit_entry`; the entry says that the pixels are kept. The viewer loads the file on the first use of the layer "Ortofoto" (link token `ortho` in `l=`).
- **Ground photo, grade and shift (brief T07 part D).** The pixels of `ortho.webp` are graded in the pipeline (a per-channel curve toward the palette tones of the land cover texture) and shifted to meet the OSM building outlines. `manifest.files.ortho` has three more keys: `shift_m` `[east, north]` (the shift applied), `grade` (`gain`, `gamma`, and the wooded and open means before, after and in the palette) and `fits` (the fits at the places that were measured: `centre`, `outlines`, `dx`, `dy`, `points`, `trusted`). A viewer needs none of them.
- **Viewer URL:** `l=` also carries the tokens `contours`, `ortho`, `orthobw` and `relief`, with an optional value (`ortho:60`). They are not information layer ids. The grammar belongs to the viewer, not to the scene: it is in `docs/specs/trails.md` section 13 (part E) and `viewer/src/hash.ts`.
- **Not changed:** `routes.json`, `places.json`, the tile files.

## v2.36: area scenes — the overview terrain as a height grid (proposed 2026-12-21, brief T08 part A; the author gives the final number at the merge)

Every key below is optional. A scene without `kind: area` builds to the same bytes as before: the overview of a town keeps its nodes `ovt_<tile>` in `overview.glb`. An area release written by the pipeline from this version on has the overview terrain and the land cover texture as two files next to `overview.glb`, and `overview.glb` has no `ovt_<tile>` nodes. A viewer reads both forms: a release without `files.overview_terrain` has the nodes (v2.35).

- **`overview-terrain.bin`.** The coarse terrain of the overview (every second node of the tile terrain, 40 m cells for `cell_m: 20`) as heights. Little endian. A header of 28 bytes, then `(n + 1)^2` values of `uint16`.
  - Header: `"OTG1"` (4 bytes), `n` (`uint16`, the cells on each side), 0 (`uint16`), then five `float32`: `cell_m`, `half_m` (the grid covers `-half_m .. +half_m` on both axes, the scene square), `height_offset_m`, `height_scale_m`, `skirt_bottom_m`.
  - Row `j` is the nodes at local north `-half_m + j * cell_m`, so the first row is the south edge; column `i` is the nodes at east `-half_m + i * cell_m`. The scene `z` of row `j` is `half_m - j * cell_m`.
  - Height of a node, in metres above the scene origin: `height_offset_m + value * height_scale_m`. The offset is the lowest node rounded down to 0.1 m. The scale is 0.1 m (0.2 m, 0.4 m, ... when the relief does not fit 65,534 steps). The error of a node is at most half a scale step (0.05 m).
  - `skirt_bottom_m` is the scene Y of the lower edge of the skirts: the lowest coarse node less 10 m (`terrain.SKIRT_DROP_M`), before the rounding of the heights.
- **The pieces.** The viewer builds one mesh for each tile of `manifest.tiles.list`, named `ovt_<tile id>`, from the nodes inside `bounds` (`[x0, z0, x1, z1]`, scene metres; the edges lie on grid lines). Triangulation of each cell: from the north-west node `a`, `b` east of it, `c` south-east, `d` south: triangles `a b d` and `b c d` (the same as `terrain.md` section 5, the tile terrain). Normals: of the whole grid surface, so that two pieces light a shared border alike (the viewer sums the face normals of the triangles round a node). `TEXCOORD_0` of a vertex: `u = (x + half_m) / (2 half_m)`, `v = (half_m + z) / (2 half_m)`. Vertex colour: white (255), as in v2.35. **Skirt:** on all four sides of each piece, one quad for each cell edge, from the node down to `skirt_bottom_m`, facing outward, normal horizontal, vertex colour 0.8 in sRGB (154 of 255 linear). The skirts on the inner sides close the gap beside a loaded tile (L2). The scene looks as it did with the nodes of v2.35 (the normals differ by 0.2 degrees on average: area weights, not angle weights).
- **`overview-cover.webp`** (`overview-cover.png` until 2026-12-22; the viewer takes the name from `files.overview_cover.path` and reads either). The land cover texture of v2.35, the same RGBA pixels, as its own file: lossless WebP that keeps the colour under alpha 0 (`exact`). Measured: `brasov-mtb` 3.25 MB PNG to 1.68 MB, `poiana-brasov` 0.26 MB to 0.11 MB; the decoded pixels are identical. It is no longer inside `overview.glb`, because no node uses it there. The viewer reads it with `premultiplyAlpha: none`, sRGB, clamp, mipmaps, `flipY` false (the sampling that the glTF loader gave the embedded image).
- **`manifest.json`.** `files.overview_terrain`: `{path, sha256, bytes, gzip_bytes, n, cell_m}`. `files.overview_cover`: `{path, sha256, bytes, gzip_bytes, box, mpp, size}` (`box` as in `stats.overview_cover`, local metres, y north). `files.overview.gzip_bytes` counts `overview.glb` only; the first-view budget (v2.9) adds the two new files.
- **Server.** The file type `.bin` needs the same `Content-Type` and compression rule as `.glb` (`scripts/htaccess.template`).
- **Not changed:** `ovs_`, `ov_`, `ovl_`, `ovu_`, `ovw_`, `ovb_` nodes; the tiles; `routes.json`; `places.json`; `ortho.webp`; towns.

## v2.37: area scenes — the viewer makes the forest trees (proposed 2026-12-21, brief T08 part B; the author gives the final number at the merge)

Every key below is optional. A scene without `kind: area` builds to the same bytes as before: a town tile keeps its node `forest_trees` (EXT_mesh_gpu_instancing, 24 bytes for each tree). An area release written from this version on has no `forest_trees` node in its tiles. A viewer reads both forms: a manifest without `forest` means that the tiles hold their trees.

- **`manifest.json`.** `forest`: `{"mode": "viewer", "spacing_m": 14.0, "seed": 1, "cap_per_tile": 6000}`. `tiles.list[].tree_instances` is 0. `stats.routes.trees` and the `build` log count the trees of the reference rule (below), not trees in a file.
- **What the tile carries.** The layers it already has: `forest` (the wooded ground, draped 0.05 m over the terrain, without the piste bands), `pistes`, `roads` (roads, squares, trails and rails), `water`, `roofs`, `walls`, `landmarks`, `landmarks_unlit`. No new data.
- **The lattice.** One tree candidate for each node `(a, b)` of a square lattice in scene coordinates: the node is at `x = a * spacing_m`, `z = b * spacing_m`. The lattice has no relation to the tiling or to the shape of the wood. Hash: `hash32(a, b, k, seed)` with 32-bit wrap at each step: `h = seed ^ 0x9E3779B9; h = (h ^ a) * 0x85EBCA6B; h ^= h >>> 13; h = (h ^ b) * 0xC2B2AE35; h ^= h >>> 16; h = (h ^ k) * 0x27D4EB2F; h ^= h >>> 15; h = h * 0x165667B1; h ^= h >>> 13`; `u(k) = h / 2^32`. `a` and `b` are integers read as `uint32`. Golden values: `hash32(0, 0, 0, 1) = 0x65B9B98E`, `hash32(-3, 7, 2, 1) = 0xE3C55DC6`, `hash32(123, -456, 4, 42) = 0xA7787076`.
  - Position: `x = (a + (u(0) - 0.5) * 0.8) * spacing_m`, `z = (b + (u(1) - 0.5) * 0.8) * spacing_m` (a tree stands at most 0.4 cell from its node). Rank `u(2)`. Crown radius `2.6 + 1.2 u(3)` m, height `7 + 5 u(4)` m: the ranges of `forest.sizes`.
  - A tree belongs to the tile with `x0 <= x < x1` and `z0 <= z < z1` (`bounds` of the tile; a border belongs to the tile east or south of it). A tree is made by the tile that owns it, from the layers of that tile alone.
- **Which trees stand.** A candidate stands when (1) its point lies in a triangle of the layer `forest`; (2) no piste band lies within 2 m (a cell of the layer `pistes`), no road or trail within 1 m (`roads`), no building within 2 m (`roofs`, `walls`, `landmarks`, `landmarks_unlit`), and no water at the point (`water`); (3) the tile has at most `cap_per_tile` such trees: when it has more, the ones with the lowest rank stay. The cap, the ranges of size and the density (one tree for `spacing_m` squared) are the rules of `trails.md` section 4 that held before.
- **How a viewer tests it (as built).** The triangles of the other layers are drawn into a mask of cells of 1 m over the tile (a cell is covered when its centre lies in a triangle, in the plan view). A margin is a square window of cells round the cell of the candidate: 3 cells for a band and a building, 2 for a road and a trail, 0 for water. The window is one cell wider than the margin because the mask has a resolution of 1 m; a tree may stand up to 1 m closer to or farther from the edge than the exact margin. The layer `forest` is drawn into a map of the triangle in each cell. **Height:** the base of a tree is the height of its triangle of `forest` at the point, less 0.35 m (0.05 m of the draping and 0.3 m of ground drop as before). **Mesh:** the prototype of `forest.prototype` (a cone of six sides, radius 1, height 1, without a base, flat shaded, colours `TREE_COLOR_BASE` and `TREE_COLOR_TIP`), scaled `(radius, height, radius)`; the node is named `forest_trees` and the viewer treats it as it treated the node of the file.
- **Reference.** `forest.lattice` and `forest.scatter_lattice` give the same rule on exact polygons (the pipeline uses them for its statistics). Measured on the Poiana Brașov build (225,908 candidates on the wooded ground): the viewer makes 221,695 trees, the reference 224,065 (1.1 % fewer: the mask edges and the window are a little wider than the exact margins). It is a different set of trees from v2.31 to v2.35, with the same density and sizes.
- **Not changed:** towns; the tile layers; `routes.json`; the overview (an area has no forest cones in it); the winter look and the fade of the cones at the edge of the loaded set (they read the node `forest_trees`).

## v2.38: area scenes — a scene that is a rectangle (proposed 2026-12-22, brief T09 part B; the author gives the final number at the merge)

Every key below is optional. A scene with `size_m` as one number builds to the same bytes as before. This version lets an area scene be a rectangle, so that a long massif (Munții Făgăraș: 63 km along the crest, 19 km across) does not need a square of 63 km with 70 % empty tiles.

- **`town.yaml`.** `size_m` may be a pair `[width, depth]` (metres; width east, depth north) for `kind: area` only. Each side must be an odd multiple of `tile_m`; `terrain.cell_m` must divide half of each side. The centre stays at the origin; tile edges lie at `±tile_m / 2 + k * tile_m` as before. A town with a pair is an error.
- **`manifest.json`.** `size_m` is the pair; `tiles.grid` is `[nx, ny]` (it was `[n, n]`); `files.overview_terrain.ny` is the cells in y (absent for a square). `files.overview_cover.size` and `stats.overview_cover.size` are `[nx, ny]` for a rectangle (a number for a square); `box` is `[-w/2, -d/2, w/2, d/2]` as before.
- **`overview-terrain.bin`.** The header keeps its 28 bytes. Field `n` (offset 4) is the cells in x. The `uint16` at offset 6 is 0 for a square and `ny` (the cells in y) for a rectangle. `half_m` (offset 12) is half the width; half the depth is `ny * cell_m / 2`. The body has `(ny + 1) * (n + 1)` values. Row `j` is at local north `-half_y + j * cell_m` (the first row is the south edge, as in v2.36); the scene `z` of row `j` is `half_y - j * cell_m`. `uv` of a vertex: `u = (x + half_x) / (2 half_x)`, `v = (half_y + z) / (2 half_y)`. Every other rule of v2.36 stands.
- **`overview-cover.webp`** (the file of `files.overview_cover.path`). The cover texture covers the rectangle: `nx = 2 half_x / mpp`, `ny = 2 half_y / mpp` pixels. The ground metres for one pixel (`mpp`) are 4 m, doubled until the long side has at most 8,192 pixels (the common limit of a GPU texture): a scene up to 32 km wide keeps 4 m, Munții Făgăraș (63 km) takes 8 m. The viewer reads `box` and `mpp` as before.
- **Tiles.** Tile `(i, j)` has `i` in `0 .. nx - 1` from the west edge and `j` in `0 .. ny - 1` from the north edge. Ids and bounds are as before; the outer skirt is on the sides of the tiles that touch the edge of the rectangle.
- **Viewer.** The view centre is limited to `±(width + buffer_m) / 2` in x and `±(depth + buffer_m) / 2` in z. The lowest zoom is `k * tile_m / max(depth, width / 1.6)` with `k` = 1.2 for an area (0.7 for a town): the whole depth fits the short side of the screen, or the whole width fits the long side of a 1.6 : 1 screen. A square gives the old value. `home_camera` is as before. A viewer that reads only a number in `size_m` cannot show a rectangle.
- **Not changed:** towns; `routes.json`, `places.json`, `layers.json`; the tiles; the forest rule of v2.37; the winter look.

## v2.39: town scenes — the optional ground photo (proposed 2026-12-22, brief 102 trial; the author gives the final number at the merge)

Every key below is optional. A town scene without `aerial: {ground_photo: true}` builds to the same bytes as before (measured on Sibiu: all files identical). This version extends the ground photo of v2.35 from `kind: area` to town scenes, schema 1 and schema 2.

- **`town.yaml`.** `aerial: {ground_photo: true, ground_px_m: N}` is allowed in a town. Default off. `ground_px_m` defaults to 0.5 for a scene up to 2 km and to 1 for a scene up to 4 km, so that the image has at most 4,096 px on a side (Sibiu 500 m: 1,000 px; Constanța 1.5 km: 3,000 px; Făgăraș Combinat 3.5 km: 3,500 px). An area keeps its default of 2 m. `ground_shift` works as in v2.35 (the buildings of the town give the fit).
- **Files.** `ortho.webp` and `manifest.files.ortho` have the shape of v2.35 (`path, sha256, bytes, px_m, size, quality, box, shift_m, fits`). It covers the scene square (`size_m`), not the context ring. Schema 1 and schema 2 both write the file next to the manifest. A town has no land cover texture: the photo keeps its raw colours (`grade` is absent).
- **Credits.** As in v2.35: `manifest.sources` names the imagery and says that the pixels are kept.
- **Viewer.** The rows "Ortofoto", its strength and "Alb-negru" are in the display menu of a town, only when `files.ortho` exists. The link state is `l=ortho[:percent],orthobw`, as in v2.35. The first view does not load the file. A town has no contour lines and no hill shading in this layer.
- **What takes the photo (default).** The terrain, the green, the forest ground (in tiles and in the overview). The drawn roads, plazas, rails and water keep their colour: the photo shows in the gaps. A debug flag `?orthoflat=1` in the page address puts the photo under them too. Roofs, walls, landmarks, bridges and piers never take it. The 3D trees of a town (`trees`, `forest_trees`, `aerial_trees`) are hidden at a strength of 70 % or more, (the rule of an area, extended to `aerial_trees`).
- **Not changed:** the tiles, `buildings.json`, every other file; earlier sections.

## v2.40: ground photo — colour grade modes, no-data areas, rectangle (brief 100, 2026-12-22)

Every key is optional. It extends v2.35 (area scenes) and v2.39 (towns). A scene without the new key builds to the same bytes, except a scene whose photo has a no-data area (below).

- **`town.yaml`: `aerial.ground_grade`**, one of:
  - `palette` (default): the grade of v2.35 toward the land cover palette. A scene without a land cover texture (a town) gets no grade, and `grade` is absent.
  - `none`: the pixels as fetched. `grade` is `{mode: "none"}`.
  - `neutral`: one white balance and one mild tone curve for the whole image. The white reference is the pale grey surfaces (quays, concrete, white roofs). `grade` is `{mode: "neutral", gain, gamma, pale_before, pale_pixels, mean_before, mean_after}`.
  - `none` and `neutral` undo the roof gain `aerial.grade.gain` first. `palette` keeps it, as before.
- **No-data area.** The image service paints flat (253, 253, 253) where it has no photo. A connected area of this colour of at least 8,000 m² takes the palette water colour, in every mode, and does not count in the grade. `files.ortho.nodata_share` is its share of the image (0 to 1). The key is absent when there is none. The viewer has no mask: the area shows as flat water colour, also over land.
- **`files.ortho.size`** is a number for a square scene and `[width, height]` in pixels for a rectangle.
- A viewer needs none of these keys: it places the image by `box`.

## v2.30: layer points inside a building outline, `join: "within"` (proposed 2026-12-21, brief 91)

- **Join rule 4, after `osm`, `lmi` and `inside`:** a feature of any `coord_quality` whose source point lies in the outline of a building joins that building with `join: "within"`. Candidate: the smallest outline that covers the point (ties: the lowest fid), as for `inside`. A building of `kind: context` is no candidate. The LMI-code and name guards of v2.25 do not apply. A feature with `precision_m` above 50 m (`WITHIN_MAX_PRECISION_M`, an assumed value) never joins by `within`: it stays free. A point in no candidate outline stays free.
- **Meaning:** `within` says "the point is located in this building". It is not identity: the building gets no name, no LMI status and no search title from the feature. Example (Brașov): `BV-II-m-A-1142`, the parish house, is `within` the Black Church; the church does not become that monument.
- **Position:** as for the other joins (v2.25). `xz` is the representative point of the building, `y` is the top of the building, `src_xz` keeps the source point. `osm`, `lmi` and `inside` features are unchanged.
- **Viewer:** no feature that has a `fid` (any `join`) is drawn as a pin; only free features keep a circle (owner, 2026-12-21; this replaces the pin on the roof of v2.25, whose fields stay in `layers.json`). Exception (2026-12-22, `huts` layer): in a scene with `kind: area` every feature keeps its circle, also with a `fid`, because a mountain hut is a few pixels wide at the usual zoom (in Bucegi 32 of 36 huts are joined to an outline). The building card still shows the joined fields. Identity joins stay on the building card under "Straturi de informații". The building card (also the card of a group, for the fids of its pieces) lists these features under "În această clădire (poziție aproximativă)", grouped by layer, at most 8 rows, then "Arată toate (n)". A row opens the feature body. A layer that is off shows no rows. The counts in "Straturi" still count every feature. A search entry of a `within` feature selects the building and opens the card with that row open.
- **Build stats:** `stats.<layer>.joined` has a `within` count beside `osm`, `lmi`, `inside` and `free`. The `changes` text of the source names the rule.

## v2.32: one address line on the card, `near_street` in `info.json` (accepted 2026-12-21, brief 92)

- **`info.json` record:** new optional key `near_street`: the name of the nearest named street, a string. A record has it only when it has no `addr`. The street is the nearest centreline within 60 m (`STREET_M`, assumed) of the representative point of the building, from the OSM ways with a `name` and a `highway` class of the road surfaces (motorway to service, living street, pedestrian). Paths, footways, steps, cycleways and tracks never count, and a way without a name never counts. A building with no named street within 60 m gets no key. Ties: the lowest name, then the lowest way order. A building that has `near_street` and nothing else now has a record. Two builds of the same inputs give identical bytes.
- **Viewer, one address line under the title** (`#card-addr`), from the first rule that gives a line:
  1. `addr[0]` of the record: the OSM address, no source note.
  2. The `Adresă` field of a layer feature joined to the building (a group card: to any piece). Identity joins (`osm`, `lmi`, `inside`) come before `within`. Order of layers in each class: `lmi`, `overture-places`, the others. Text: `<address>, adresă din <layer>` (`LMI`, `Overture Maps`, else the layer title); for `within` also ` (aproximativ)`. The address counts only when the part before the first comma ends in a house number (`12`, `12A`, `15-16`, `nr.26`) after a name of at least three letters (a street, or a village in a village without street names). A town alone, a street without number, a number alone and a postcode alone do not count. A street name that ends in a number ("Strada 1 Decembrie") with no house number still passes (known limit). The layer switches do not matter: the line reads `layers.json` even when the layer is off.
  3. `near_street`: `lângă <name>`. Never a number.
- **Pin card of a free point** (v2.23): the `Adresă` field, when it passes the rule of step 2, shows under the title and not in the field list. No source note: the card names the layer already.
- The search is unchanged.

## v2.33: a join mode for each layer (accepted 2026-12-21, brief 93)

- **`JOIN_MODE`** (a table in `pipeline/pipeline/layers.py`; no key in `town.yaml` or in the GISint meta file; the default is `identity`):
  - `identity`: the rules of v2.23 to v2.30 (`osm`, `lmi`, `inside`, then `within`).
  - `place`: a hit by `osm`, `lmi` or `inside` is written as `join: "within"`: the feature is located at the building and is not the building (no name, no LMI status, no search title). The `precision_m` limit of v2.30 still applies to a hit by position. An `osm` match that the source made (the source matched the address) is kept whatever `precision_m` says.
  - `none`: no join. The feature stays free and keeps its circle, also in an outline and also within 5 m of one.
- **Table:** `stops: none`, `permits: place`, `schools: place`. Every other layer, also an unknown one: `identity`.
- **Empty cover:** a layer whose files cover 0 % of the town box is left out of `layers.json` (no empty layer in the menu); `layers-pin` warns and pins nothing for it. A layer with no file at all in GISint, or with no pin, still stops the command or the build.
- **Build stats:** `stats.<layer>.joined` is as before; in a `place` layer the hits count under `within`.

## v2.34: historical photos, `photos.json` (accepted 2026-12-21, briefs P01 to P03)

Input: the JSON files of the photo catalogue Pixeldust (another team; `public/data/inventory.json` and `places.json`, fields in its `docs/DATA-DICTIONARY.md`). The first data set is a proof of concept: the catalogue is incomplete, and later versions replace it. The rules below therefore accept a missing value everywhere, and use a better value as soon as it exists.

Each photo can have two independent positions (owner, 2026-12-21): the **camera** (where the photographer stood) and the **subject** (the building or the place in the photo). One can exist without the other, and one never overwrites the other. The goal is to have both for every photo.

- **`town.yaml`:** optional `photos: {source: pixeldust, approval?: {by, date, scope, note}, demo_positions?: true}`. Absent = no photos.
- **Commands:** `photos-pin <town.yaml>` copies the two files to `sources/photos/` and pins them by sha256 (root: env `PIXELDUST_DATA`, default `~/devbox/pixeldust/public/data`). `photos <town.yaml> [--out <release>]` writes only `photos.json` and its manifest entries into an existing release, so that new catalogue data needs no full build. `build` calls the same function: both ways give identical bytes of `photos.json`.
- **Local files**, both optional, in `towns/<id>/overrides/`:
  - `photo-places.yaml`: `{<place id>: {osm?, lat?, lng?, lost?, status: proposed|checked, note}}`, for entities (`E-…`) and streets (`S-…`).
  - `photo-cameras.csv`: columns `Cod inventariere`, `Lat (punct fotografiere)`, `Lng (punct fotografiere)`, `Direcție (grade)`, the exact headers of the catalogue workbook, then `Lat (subiect)`, `Lng (subiect)`, `OSM (subiect)`. The workbook does not have the last three yet; a column that the catalogue does not know arrives in the `extra` of its JSON under its header text, and the command reads these three there. Every value is optional. The placement tool (brief P03) writes this format.
  - A value of the catalogue always wins over a local value. The command lists the local values that the catalogue has replaced.
- **Release file:** optional `photos.json`, listed in `manifest.files.photos` = `{path, sha256, bytes, gzip_bytes}`. The viewer loads it after the first view. Shape: `{"schema": 1, "title", "credit", "licence", "approval"?, "counts": {"photos", "camera", "subject", "both", "street", "unplaced"}, "places": [...], "photos": [...]}`, both lists sorted by `id`.
- **Place record:** `{"id", "type": "entity"|"street", "title", "alt"?, "built"?, "gone"?, "lost"?: true, "fid"?, "xz"?, "y"?, "position"?: "catalogue"|"local", "approx"?: true, "photos": [<photo id>, ...]}`.
  - Position, first rule that gives one: catalogue `osm`, catalogue `lat`/`lng`, local `osm`, local `lat`/`lng`. An `osm` value that is a building or the `parent` of a group gives the `fid` (a group: its `main` piece), `xz` = centroid and `y` = top of the building. A point gives `xz` and `y` = terrain height. No join by position.
  - `lost` is true when `gone` has a year or the local file says so. A lost place never gets a `fid`: the building that stands there now is another building.
  - A street, and a local value with `status: proposed`, has `approx: true`.
  - A place without a photo is left out. A place without a position stays in the list without `xz`.
- **Photo record:** `{"id", "title", "date"?: {"text", "from", "to", "precision"}, "author"?, "credit"?, "licence"?, "url"?, "places": [...], "camera"?: {"xz", "y", "bearing"?, "bearing_from"?: "catalogue"|"local"|"subject", "fov"?, "position": "catalogue"|"local"}, "subject"?: {"xz", "y", "fid"?, "place"?, "position": "catalogue"|"local", "approx"?: true}}`.
  - `subject`: first rule that gives one: the subject of the photo in the catalogue, the subject of the photo in the local file (each: OSM reference, else point), the first linked entity with a position (`place` = its id). A street is never a subject: it stays a link in `places`. An OSM reference resolves as for a place record; a reference to a building that stands now is wrong for a lost building, so the person gives a point there.
  - `counts`: `camera`, `subject` and `both` count photos with these positions; `street` counts photos with neither, but with a street that has a position; `unplaced` counts the rest.
  - `camera` is the point where the photographer stood. `bearing` is in degrees, 0 = north, clockwise; the ground direction in the scene is `(sin b, -cos b)`. Without a bearing, the direction from the camera to the subject is used (`bearing_from: "subject"`). `fov` is the horizontal field of view in degrees; the catalogue has no such column yet, so the key is absent and the viewer draws an assumed 50°.
  - A camera point outside the town box is dropped and counted in the log.
  - `title`: the description, else the address with the old street name, else the title of the first place, else "Fotografie fără descriere".
  - Never exported: the old file name (`oldName`, `oldNameClean`), `search`, `flags`, `extra`, `row`, and any unknown field.
  - `image` is a reserved key. The proof of concept writes no picture and no link to one.
- **Demo positions** (owner, 2026-12-21, to show the catalogue team how the layer will look): with `demo_positions: true`, each photo without a camera or without a subject gets an invented one, with `"position": "demo"` (an invented bearing: `"bearing_from": "demo"`).
  - A real value, from the catalogue or a local file, always wins; the demo fills only what is missing. The invented values are a fixed function of the photo id: two builds are identical, and a new photo does not move the others.
  - Subject known: the camera stands 25 to 80 m away on a street, looks at the subject, and is not inside a building. Subject unknown: a named building near a street of the old town, then the camera by the same rule. A photo linked to a street uses that street. An entity without a position gets one demo position in its place record (`"position": "demo"`), and all its photos share it: a lost place a point, another place a named building.
  - The file has `"demo": true` and `counts.demo` (photos with at least one invented value); the other counts count real values only. The invented values are never written to a local file or an export.
  - Viewer: while the layer is on and `demo` is true, a line on the screen says "Demonstrație: locurile și unghiurile în violet sunt inventate". The card of a photo or a place with an invented value says "poziție demonstrativă (inventată)". A demo marker and cone have their own style. A building card lists a photo with a demo subject only under the heading "Exemplu demonstrativ".
- **Licence gate:** `scripts/deploy.sh` refuses a release that has `photos.json` without `approval`. The gate covers the texts too: they are the work of the catalogue team.
- **Viewer:** a switch "Fotografii istorice" in "Straturi", id `photos` in the link key `l=`, off by default. Link key `f=<photo id>` opens a photo.
  - A place marker carries its number of photos, also on a place joined to a building. This is an exception to v2.30 (no circle on a joined feature): without a marker nobody finds the buildings that have photos. Marker styles: standing, lost ("dispărut"), approximate (hollow).
  - A photo with a `camera` has a point and a view cone on the ground. When it also has a `subject`, a thin line joins the two points while the photo is open.
  - The building card lists the photos of the building under "Fotografii istorice (n)", oldest first, undated last, also when the switch is off.
  - The menu says how many photos have no position.

## Changes

- v1.1 (2026-12-10): `terrain.source` in `town.yaml`; landmarks allowed in the buffer ring; `roof_shape` values listed; `height_source` shape for landmarks. The schema number stays 1: the viewer needs no change.
- v1.2 (2026-12-10, after the Opus review): release licence in the manifest; `tower` roof shape; `centroid` inside the footprint; `roof_pitch_deg` and `floor_m`; selection by OSM reference in the URL. Each `sources` entry can carry `licence_url` and `changes`.
- v2 (2026-12-11): tiled release with an overview file, for the 2.5 km Brașov scene. Schema 1 stays valid.
- v1.3 (2026-12-11): `eubucco_transfer` and `eubucco_fill` in `town.yaml`, the `eubucco_area` height method, `osm: null` with a `source` field. Both switches are off by default.
- v2.1 (2026-12-11): the overview holds terrain, main roads and water, landmark models and volumes for each tile; the viewer loads and unloads tiles by screen scale.
- v2.2 (2026-12-11): `walls_city` layer and `ovw_` overview nodes, tile assignment by whole outline, 3 m inner skirt on tiles, `osm: "node/..."` on a landmark, overview roads by `highway` class.
- v2.3 (2026-12-11): `floor_m`, `anchor: line`, `model: wall_tower`, `expect.angle_tol_deg` for landmarks.
- v2.4 (2026-12-15): `landmarks_unlit` layer and `ovu_<tile>` nodes; wall polygons become walls.
- v2.5 (2026-12-15): layers `rails`, `bridges`, `piers`; sea in `water`; node `ovb_<tile>`; small tower outlines.
- v2.6 (2026-12-15): `roof_shape: cone`; `landmarks_unlit` in schema 1; the wall-polygon rule gets a thinness test and needs `walls:`.
- v2.7 (2026-12-15): `parent` on a record and the `groups` table; group selection in the viewer; `s=` accepts an outline id.
- v2.8 (2026-12-16): `main` and `main_height_m` on a group; forest cones in `ovb_<tile>`; trails in `roads`; rail lines in `rails`.
- v2.9 (2026-12-16): viewer rule for the first view; windows off under the source overlay.
- v2.10 (2026-12-16): `aerial.roof_colour`; `roof_colour`, `roof_family`, `roof_source` on a record; `stats.aerial`; `caveat` on a source.
- v2.11 (2026-12-16): `_WALL` attribute on `walls`; windows only with it.
- v2.12 (2026-12-17): `town.yaml` keys `crs`, `osm.url`, `heights.source`, `sea.level_m`, `sources_lock`; GLO-30 mosaic; a source is listed only when used.
- v2.13 (2026-12-17): optional `roof_reason` in a building record.
- v2.14 (2026-12-17): aerial trees and yard green; `stats.aerial.trees_green`; tile growth at most 10% gzip.
- v2.15 (2026-12-17): layer `aerial_trees` (GPU instances); `aerial_tree_instances`; no crowns on pitches, pools, fountains, water and photo roofs.
- v2.16 (2026-12-17): yard green is a 1 m tint texture on the terrain (`TEXCOORD_0`, palette PNG); `tint_png_bytes`.
- v2.17 (2026-12-17): `aerial.grade.gain`; `stats.aerial.fit.sharpness` and `accepted_by`; `grade_gain`.
- v2.18 (2026-12-17): closed yard green mask; `aerial.ground_tint` (default off) with paved and bare palette entries.
- v2.19 (2026-12-17): `stats.aerial.shift_field` (shift per 300 m block).
- v2.20 (2026-12-18): optional `roof_palette`; viewer switches and link key `x=`; landing index and `thumb.webp`.
- v2.21 (2026-12-19): optional `info.json` with addresses, allowlisted OSM tags and POIs for each fid; loaded after the first view.
- v2.22 (2026-12-18): `src` (`eub/<id>`) on records without an OSM reference, link key `s=eub/<id>`; `stats.selections`; EUBUCCO credit text from counts.
- v2.23 (2026-12-19): optional `layers.json` from GISint point layers; `layers` in `town.yaml`; deploy gate on `approval`; join by OSM ref, LMI code, or position for exact points only; viewer menu "Straturi", link key `l=`.
- v2.24 (2026-12-19): optional `views` and `thumb_camera` in `town.yaml` and the manifest; "Vederi" in the town menu; thumbnails from `thumb_camera`.
- v2.25 (2026-12-19): `kind_label` on layer features; join rule 3 skips a building with another LMI code; a joined pin stands on the roof (`src_xz` keeps the source point); `licence_url` on layer sources.
- v2.26 (2026-12-19): the `changes` and `caveat` texts of `manifest.sources` are in Romanian (the viewer showed English inside Romanian sentences). No field changes.
- v2.27 (2026-12-19): polygon layers (`uat-ancpi`, `protected-areas`, `neighbourhoods`) as draped lines with labels in `layers.json`; `geometry` and `around` on a layer record.
- v2.28 (2026-12-19, accepted, brief 78): `roof_source.method` may be `"override"` (a reviewed roof colour from `overrides/heights.json`); `roof_shape` may be `pyramidal` or `hipped` from a reviewed roof shape. No other field changes. Viewer: the card says "verificată după fotografii", and the colour overlay has a fifth class "Verificată după fotografii" (`colourSource` = `reviewed`).
- v2.29 (2026-12-21, brief 90): `walls:` in `town.yaml` takes `profile: wall` (default, the ribbon, unchanged bytes) or `rampart`, with `top_m` [6], `slope_m` [10], `earth_colour` [palette green] and `step_m` [6] beside `height_m` and `colour` (the colour of the masonry face). A rampart has a vertical face on the outer side (the side away from the centroid of all wall lines of the town), a flat top at ground + `height_m`, and an inner earth slope that falls to the ground. Same layer `walls_city`, flat shading, no NORMAL, per-vertex colours (face and earth). No manifest or viewer change.
- v2.30 (2026-12-21, accepted, brief 91): `join` may be `within` (a point in a building outline, any `coord_quality`; location, not identity); no circle for any joined feature; a part "În această clădire (poziție aproximativă)" on the building card. A point outside every outline but at most 5 m (`WITHIN_NEAR_M`, assumed) from one joins the nearest such building by `within` too (a shop point on the pavement by the facade).
- v2.31 (2026-12-21, track T, merged from branch `trails`; `vA.1` in the T briefs): `kind: area`, `terrain.cell_m`, `home_camera.target`; `routes.json`, `places.json`; layers `pistes` and `lifts`; link keys `l=` and `w=`; optional private `tracks.json` and link key `k=`.
- v2.32 (2026-12-21, accepted, brief 92): one address line on the card (OSM address; else the address of a joined layer feature with its source, `within` marked approximate; else `near_street`); optional `near_street` on an `info.json` record without `addr`. A street named after a date with its year is no address with a number.
- v2.33 (2026-12-21, accepted, brief 93): a join mode for each layer (`identity`, `place`, `none`) in a table in the pipeline; a layer with 0 % cover is left out.
- v2.34 (2026-12-21, accepted, briefs P01 to P03): optional `photos.json` from the photo catalogue Pixeldust; `photos` in `town.yaml`; commands `photos-pin` and `photos`; two independent positions on a photo, `camera` (with bearing and field of view) and `subject`; link key `f=`; deploy gate on `approval`.
- v2.35 (2026-12-21, track T, brief T07, accepted at the merge to `main`; `vA.2` in the brief and its report): `kind: area` overview terrain carries a land cover texture (RGB ground colour, alpha wooded share) and white vertex colours; optional `files.ortho`, `aerial.ground_photo`; link tokens `contours` and `ortho` in `l=`; part D: `ortho.webp` graded and shifted, `files.ortho.shift_m`, `grade`, `fits`.
- v2.38 (2026-12-22, track T, brief T09, proposed): an area scene may be a rectangle: `size_m` as `[width, depth]`, `tiles.grid` `[nx, ny]`, `overview-terrain.bin` with `ny` at offset 6, the cover texture at most 8,192 px on the long side; the viewer limits follow the rectangle.
- v2.40 (2026-12-22, accepted, brief 100): `aerial.ground_grade` (`palette`, `none`, `neutral`), `files.ortho.grade.mode`, `files.ortho.nodata_share`; `files.ortho.size` as `[width, height]` for a rectangle.

## v2.42: ground photo by tile, and the highlight bend of the neutral grade (brief 105, 2026-12-22)

- **`town.yaml`: `aerial.ground_tiles_px_m`** (number, optional): for `kind: area` with `ground_photo: true`. Absent: no tile photos. It must be a whole number of source pixels (0.5 m), and the tile must be a whole number of its pixels.
- **Files.** `ortho-tiles/<tile id>.webp`, one for each scene tile, on the exact tile square (`tiles.list[].bounds`), row 0 north. A tile fully without photo has no file.
- **Manifest.** `files.ortho.tiles`: `{px_m, files: {<tile id>: {path, sha256, bytes}}}`. The key is absent without tile photos.
- **Place and colour** are those of `ortho.webp`: the same shift, tone curve and no-data areas. No tile has its own grade.
- **Viewer.** With the layer "Ortofoto" on, the ground of a loaded detail tile samples its tile photo. Until it is ready, when it fails, and in the far view, the ground samples `ortho.webp`. With the layer off no tile photo is loaded. `?orthotiles=0` in the page address keeps the whole-scene photo only (for a comparison).
- **`ground_grade: neutral`** (v2.40) bends the tones above `grade.knee` (140 of 255), when the curve would pass 255. Pale ground keeps its detail. A release built before this version has no `knee`.

## v2.41: related scenes in `towns/index.json` (brief 104, 2026-12-22)

- **`towns/index.json`:** an entry may carry `related: ["<id>", ...]`, the ids of scenes that cover the same ground. The viewer shows the link in both directions when either entry names the other; a draft or an unknown id is not shown. The menu section "În apropiere" opens the other scene on the same EPSG:3844 point (`origin.east`/`north` plus the camera target, `z = -north`) when it lies inside that scene's `size_m` box, and at its home view otherwise.

## v2.43: detailed roads (EXPERIMENT, brief 107, 2026-12-22; draft, not accepted; the overseer gives the final number)

- **`town.yaml`:** `roads: {style: detailed}`, default absent. A scene without the key builds to the same bytes as before (checked on `sibiu` and `constanta`). The key needs a tiled scene (schema 2); a schema 1 scene ignores it and logs a warning. `manifest.roads = {"style": "detailed"}` is written only with the flag.
- **Layers (tiles only; never the overview, `ovs_` is unchanged):**
  - `roads` (a town): the carriageways take three vertex colours in place of one: asphalt, paved stone (`surface` = sett, cobblestone, paving_stones, unhewn_cobblestone, stone), earth (`surface` = gravel, unpaved, dirt, compacted, ground and the like). Same geometry, same offset (+0.10 m).
  - `roads_top` (new, draped, vertex colours, no `_FEATURE_ID`, not pickable): in a town, the pavement rim (1.5 m each side of a carriageway of class primary to residential; none on a bridge, where `sidewalk=no`, on an earth road; cut by the carriageways, buildings, squares and water; +0.09 m). In an area scene (`kind: area`), the carriageways again in the three tones (+0.11 m), because the ground photo covers `roads`. The viewer gives `roads_top` no photo.
  - `road_marks` (new, draped, white vertex colour, no `_FEATURE_ID`, not pickable): the markings, +0.12 m. The viewer draws it unlit and a little transparent.
- **The markings are a drawing convention, not data.** OSM holds `lane_markings` on 1 to 3 % of the road km. The lines come from the class, `lanes` and `oneway`. Rule table: no line on service, living_street, pedestrian, track, link roads, stone or earth roads, bridges, or where `lane_markings=no`; `oneway` yes with `lanes` >= 2: dashed lane lines; two-way with `lanes` = 1: none; two-way with `lanes` >= 4: double solid; otherwise by class: motorway and trunk double solid, primary solid single, secondary and tertiary dashed, residential and unclassified dashed only when `lanes` >= 2 is tagged. Dash 3 m on, 6 m off. Line width 0.25 m (double: two lines of 0.25 m with a 0.25 m gap). Each line stops 8 m before a node that another carriageway uses (two ways of one class that meet end to end are one street, not a junction). No zebra crossings.
- **Viewer:** a release with `manifest.roads` shows the row "Drumuri" beside "Ortofoto" in the menu, on by default. It hides `roads_top` and `road_marks` (in a town: the pavements and markings; in an area scene: the carriageways over the photo too). The state is not in the link.
- **Size (measured, brief 107 report):** the two layers add 3.8 % (Poiana Brașov) and 7.5 % (Constanța) to the tile bytes; 1 tile in each scene grows by more than 10 %.
- v2.42 (2026-12-22, accepted, brief 105): `aerial.ground_tiles_px_m`, `ortho-tiles/`, `files.ortho.tiles`; `grade.knee` in the neutral grade.

## v2.44: area scenes — the friends layer (accepted 2026-12-22, brief 108)

The layer shows the popular segments of the owner's own tracks to people who have a link with a key. The viewer is public, so the data file is encrypted. No manifest lists it.

- **Scenes:** `brasov-mtb`, `poiana-brasov`, `mamaia`, `piatra-craiului`, `bucegi`, `bucegi-sud`, `bucegi-nord` (brief 152), `fagaras-mountains`. Never `brasov`. The `friends` command, `friends-pack.mjs` and `deploy.sh` refuse any other scene.
- **Input:** `segments.geojson` files of `trackheat segments --friends` (`gis-toolbench`), for each scene the normal kinds and `--kind ski`. A file without `"audience": "friends"` is refused. So is a file of another area (`parameters.area`).
- **Step 1, plain file:** `python -m pipeline friends <town.yaml> --segments F [F ...] --out <private folder>` writes `<id>.json`: `{"schema": 1, "segments": [{"n": {"run": 3, "ride": 5}, "xyz": [...]}]}`. The command cuts each line to the scene box, step by step, so that a line that crosses itself stays one piece. It puts a vertex at least every 10 m and drapes the line on the terrain. `xyz` has the coordinates of `routes.json`. `n` counts activities by type: `run`, `ride`, `hike`, `ski`, `other` (each other kind counts as `other`). The file has no id, no year and no date. A folder inside a git repository is refused.
- **Step 2, release file:** `node scripts/friends-pack.mjs --plain <folder> --key <file> [--out public/friends] [--new-key]` writes `viewer/public/friends/<id>.bin` (git ignores the folder): the bytes `F3DT`, the version byte 1, a random IV of 12 bytes, then AES-256-GCM of the gzip JSON with its tag. The scene id (UTF-8) is additional authenticated data. One key of 32 bytes serves all scenes. It is one base64url line in a private file (mode 600) outside each git repository; the script makes it when it is missing. Each run packs all plain files and removes the other `.bin` files.
- **Link key:** `h=<base64url key>` in the URL hash. A browser does not send the hash to the server. The key is not part of the view state.
- **Viewer:** only with `h`, in an area scene, the viewer loads its friends module and `friends/<id>.bin` (`cache: no-cache`). A missing file, a wrong key or a broken file give no layer and no message on the page, only one `console.debug`. Without `h` there is no request and no text in the page.
  - `h` stays in the address bar. It goes along on each scene change and on the index of towns. The copy-link button leaves it out. The viewer puts it nowhere else.
  - A change of `h` in an open page reloads the page.
  - Joined view (brief 152): the viewer also loads the file of each joined area scene, when that scene loads. One row, one set of switches and one legend serve all scenes. The lines of a joined scene are cut at the box of the open scene, as its ground is. A tap counts them too.
  - Layer row **Trasee parcurse**, on by default. One switch for each type that occurs. The count of a segment is the sum over the types that are on; 0 hides the segment. Five classes (1–2, 3–5, 6–12, 13–30, over 30) set the width (2 to 6 px) and the colour; the menu has the legend. A tap within 8 px of a segment shows its counts by type in a toast.
  - The tourist marks, the bike trails and the pistes start off when the layer loads, because their colours are the colours of the counts. A link with `l=` keeps its own choice.
- **Deploy:** `scripts/deploy.sh` never sends `friends/` without `--friends`. With it, each file in the folder must be `<id>.bin` of a friends scene and start with `F3DT`; else the script stops. No JSON goes out from that folder.
- **Limit:** a person who has the link can read and copy the data. To end the access, run step 2 with `--new-key` and upload the files again. An old copy of a file stays readable with the old key.

## v2.47: ready meshes as landmarks (2026-12-23)

- `towns/<id>/overrides/meshes.yaml`, optional (`docs/specs/mesh-landmarks.md`): a monument that is built outside the pipeline stands in the scene as a landmark record. The town keeps its bytes without that file.
- **Record.** `kind: "landmark"`, `height_source: {"dataset": "docs/specs/mesh-landmarks.md", "id": "<key>"}`. The outline is the outline of the site: it can hold walls, yards and several houses. `height_m` comes from the YAML file.
- **Files.** The mesh lies in the layers `landmarks` and `landmarks_unlit` of the tile, and in `ovl_<tile>` and `ovu_<tile>`. The viewer needs no change, except for the label of the dataset.
- **Terrain.** A mesh can set terrain nodes under its site. Roads, trees and the neighbouring houses follow the new nodes.

## v2.48: layers of the first view (2026-12-23)

- **`town.yaml` and manifest: `default_layers`** (optional): a list of tokens of the link key `l=`, copied unchanged, for example `[bike, ortho:70, orthosat:35, relief:0]`. A route kind in the list is off; an information layer or a far-view switch in the list is on.
- **Viewer.** A link without `l=` opens with these layers. A link with `l=`, also an empty one, keeps its own choice. In such a scene the viewer always writes `l=`. A release without the key behaves as before.
- **Ground photo.** The viewer loads it after the first view is complete, or at the first input, and fades it in (no fade with `prefers-reduced-motion`). This holds for a link with `ortho` too.

## v2.49: harbour cranes and breakwater bodies (brief 110, 2026-12-23)

- **Cranes: `overrides/cranes.yaml`**, a list `cranes`. Each record: `kind` (`sts`, `portal`, `gantry`, `yard`), `at` ([x, y] local metres, y north, the centre of the legs), `bearing` (0 to 359, clockwise from north), `colour` (`blue`, `yellow`, `red`, `orange`, `grey`); optional `boom` (`up` or `down`, `sts` only), `span_m`, `height_m`, `reach_m` and `back_m` (`gantry` only), `source`. A bad record stops the build. All heights are estimates.
- A crane is not a building: no `_FEATURE_ID`, no record in `buildings.json`. It lies in the layer `piers` of the tile of `at`. A crane higher than 30 m is also in the overview node `ovw_<tile>`.
- **Breakwaters: `sea: {breakwater: body}`** in `town.yaml`. A sloped body (crest 5 m above the sea, run 7.5 m, both assumed) replaces the flat prism. Tiles have the layer `breakwaters` (vertex colours, no NORMAL, flat-shaded); the viewer lays the ground photo on it, and it casts shadows. The overview body is part of `ovs_<tile>`.
- Both keys need a tiled scene. Without them a build gives the same bytes as before.

## v2.45: shift field of the ground photo (brief 109, 2026-12-23)

- **`town.yaml`: `aerial.ground_shift: field`.** `true` (default: one shift) and `false` keep their meaning and their bytes. `field` falls back to the one shift when fewer than 4 blocks are trusted.
- **Manifest.** `files.ortho.shift_field`, optional: the shape of `stats.aerial.shift_field` (v2.19). `ortho.webp` and the tile photos show at a place the image at that place plus the field. It is not the field of the roof colours. `files.ortho.shift_m` stays the one shift of the scene, for information.
- **Viewer.** It ignores the field: the pixels are already in place.

## v2.46: machine footprints on water (2026-12-23)

- **`town.yaml`: `eubucco_fill_skip`** (optional, needs `eubucco_fill`). `on_water: true` drops an EUBUCCO fill footprint with at least half of its area on the sea or an OSM water polygon. `ids` drops reviewed footprints, each with a note; an id that is not in the scene stops the build. OSM buildings are never dropped. Without the key the bytes stay as before.

## v2.50: pitched roofs for fill buildings (brief 113, 2026-12-23)

- **`town.yaml`: `eubucco_fill_roofs: pitched`** (optional, needs `eubucco_fill: true`). Any other value stops the build. Without the key the bytes stay as before.
- **Outline.** A fill outline without a hole, of at most 400 m², with an area of at least 0.80 of its minimum rotated rectangle, becomes that rectangle. The rectangle keeps its centre and takes the area of the outline. The pipeline cuts away OSM outlines, OSM parts, earlier fill outlines and the part outside the scene. If the cut takes more than 10 % of the rectangle, the simplified outline stays.
- **Roof.** A rectangle takes its roof from the rules of `roofs.md`. Another fill outline takes it only when the aerial stage gives a trusted `red` or `brown` colour; else its roof stays flat.
- **Records.** `roof_shape` of a fill building can be any value of the roof rules. `source`, `osm: null`, `height_m`, `height_method`, `height_source` and the order of the records do not change.
- **Credits.** The EUBUCCO `changes` text says that compact added footprints become rectangles of the same area (ODbL: state the changes).

## v2.51: looks of the viewer (2026-12-23)

- **Link key `m=`:** `mesh` (the own colours and the edges of the model) or `clay` (one pale tone and the edges). Absent or unknown: the normal look. It is a viewer state; the release has no new file and no new key.
- **Edges** come from the geometry in memory (`viewer/src/mesh-lines.ts`). The ground shows its grid; buildings and landmarks show only edges between two planes. Trees, roads, water and green have no lines. An edge shows when it is long enough on the screen.
- An overlay (`o=`) keeps its colours on the buildings in the clay look. The ground photo is not visible in the clay look.

## v2.52: the commit of a release (2026-12-23)

- **`manifest.json`: `code`** = `{"commit": "<full hash>", "dirty"?: true}`: the commit that the release was built from. `dirty` says that `pipeline/pipeline/` or `towns/<id>/` had changes that were not committed. A release with a fixed `built` (the fixtures) has no `code`. The viewer ignores the key.
- **Use:** `scripts/deploy.sh` puts a release over the live one only when its commit contains the live commit (`docs/deploy.md`).
- Two builds of the same inputs from the same commit give the same bytes. Two commits give two manifests; the other files stay equal.

## v2.53: sea colour in the holes of the ground photo (2026-12-23)

- It changes the no-data rule of v2.40 for a tiled scene that has a sea. All other scenes keep the palette water colour and their bytes.
- A no-data area takes the colour of the sea in the photo beside it. The colour continues smoothly into the hole; it shows no waves and no other detail.
- The photo gives way to this colour over 200 m of open water before the rim. Land, piers and breakwaters keep the photo, and so does the water within 40 m of them. The last 10 m beside the hole always take the sea colour.
- `ortho.webp` and the tile photos use the same colour surface. A tile without any photo still has no entry in `files.ortho.tiles`.
- `files.ortho.nodata_fill` is `"sea"` when this rule applied. The viewer needs no change.

## v2.54: refinery objects (brief 116, 2026-12-23)

Three optional parts. Without them the bytes stay as before. The two lists need a tiled scene.

- **`town.yaml`: `industry: {tanks: true}`.** A round outline with `man_made=storage_tank`, `silo` or `gasometer` becomes white or light grey, with a low cone, or a flat top from 40 m width. The outline decides "round", not the tag alone. The building keeps its id, its record and its height source. It takes no photo colour.
- **`overrides/basins.yaml`**, a list `basins`. Each record: `osm` (`way/<id>` or `relation/<id>`), `water` (true or false), `why`. The building leaves the release. A low rim takes its place in the layer `piers`, with water inside when `water` is true.
- **`overrides/industry.yaml`**, a list `objects`. Each record: `kind` (`chimney`, `flare`, `cooling_tower`, `sphere`, `vessel`), `at` ([x, y] local metres, y north, the base), `height_m`, `diameter_m`, `colour`, `source`; optional `bands` (2 to 7, chimney or flare), `bearing` and `length_m` (a horizontal vessel), `osm`, `assumed`. A way or relation in `osm` removes that building.
- An object is not a building: no `_FEATURE_ID`, no record in `buildings.json`. It lies in the layer `piers` of the tile of `at`. An object higher than 30 m is also in the overview node `ovw_<tile>`.
- A bad record or an unknown OSM id stops the build. The viewer needs no change.

## v2.55: joined scenes in `towns/index.json` (brief 117, 2026-12-23)

- **`towns/index.json`:** an entry may carry `joins: ["<id>", ...]`, the ids of neighbour scenes that load as one place. The link counts in both directions. A draft or an unknown id is not joined.
- **Requirement:** both scenes are schema 2 releases in EPSG:3844, and each manifest has `origin.east`, `origin.north` and `origin.elevation`.
- **Viewer:** it draws the overview of a joined scene beside the open scene. The box of the open scene wins an overlap. When the view centre rests more than 150 m outside the open scene, the neighbour becomes the open scene at the same point.
- No release changes. A viewer without this version ignores the field.

## v2.56: one ground photo over joined scenes (brief 120, 2026-12-24)

- **`town.yaml`:** `aerial.ground_gain: [r, g, b]`, optional, only with `ground_grade: neutral`. It is a fixed white balance in place of the measured one. `files.ortho.grade.gain` holds it. Joined scenes use one gain.
- **Viewer:** it draws `files.ortho` of a joined scene with the strength and the saturation of the open scene, only while the photo of the open scene is shown. It loads no tile photo of a joined scene.
- **Touch devices:** the viewer does not load the photo of a joined scene (graphics memory; not measured on a real phone).

## v2.57: two EUBUCCO regions (2026-12-25, brief 134)

- **`town.yaml`:** `eubucco_region` may be a list of NUTS 2 codes, for a scene on a region border. The build reads the rows of each file in the order of the list and matches on the joined set.
- **Credit:** `sources` has one EUBUCCO entry. Its `release` names each region with its checksum (`v0.2 RO31, sha256 …; RO12, sha256 …`); its `url` is the file of the first region. With one code the entry is as before.

## v2.58: a wide scene that holds a town (briefs 131 and 136, 2026-12-25)

- **`town.yaml`:** `overrides: <folder>`, optional, relative to the folder of the town. The build reads the hand-written files (landmarks, photos) from that folder. The default is `overrides`.
- **`town.yaml`:** `detail: {centre: {lon, lat}, size_m}`, optional. It is the square of the town inside a wider scene. The old-core roof rule, the roof colours, the greenery from the orthophoto and the ground photo use that square and no other ground. With `detail`, `files.ortho.box` is that square, not the scene.
- **`town.yaml`:** `terrain.window: <name>`, optional. The build reads the terrain window of that name, for a scene that has the ground of another scene.
- **`town.yaml`:** a way in `walls.ways` may carry `drop: true`. The scene does not draw that mapped wall.
- **Nested scenes (`towns/index.json`, `joins`):** the two scenes can be nested: one box holds the whole other box. The viewer does not draw one inside the other.
  - In the inner scene, the camera can go 400 m past the edge and can zoom out below its own limit.
  - The outer scene becomes the open scene when the view centre rests more than 150 m outside the inner scene, or when the visitor zooms out below the inner limit.
  - The outer scene opens at the same ground point, ground width, bearing, tilt and look.
  - In the outer scene, the viewer ignores the inner scene.
- A viewer of an earlier version draws the outer scene beside the inner one. Upload the viewer with or before the new `index.json`.

## v2.59 and v2.60: Yogyakarta (briefs 135 and 139, 2026-12-25)

- v2.59 (2026-12-25, brief 135): `heights: {source: open_buildings, tile: "<cell>_<year>_06_30/<file>.tif"}` in `town.yaml` and the height method `open_buildings`, after `eubucco_area` in the order. The tile has the `crs` of the town; the build pins a 1 m window of it. Measured in Yogyakarta: 99 % of the outlines get a value; against 3,594 floor counts the median error is 1.5 m.
- v2.60 (2026-12-25, brief 139): `labels: [{kind, name, lon, lat}]` in `town.yaml` of an area scene, `kind` = `sight` or `quarter`. They come first in `places.json`, with `osm` = `label/<nn>`; the file then has no `parking`. The viewer shows both kinds at every zoom, a sight before a quarter.

## v2.61: no false hill under a large building (brief 140, 2026-12-25)

- **`town.yaml`:** `terrain.flatten: true`, optional, default off. The build lowers the false rises of the elevation model under large buildings (terrain.md section 13). Without the key the bytes do not change.
- **Release:** no new field. The `changes` text of the GEDTM30 source names the change. `origin.elevation` can change. `tracks`, `mtb`, `photos` and `friends` stop with an error for such a town.

## v2.62: tree crowns from a canopy height map (brief 142, 2026-12-25)

- **`town.yaml`:** `trees: {source: canopy_height, tile: "<quadkey>", shift_m: [east, north]}`, optional. It needs a tiled scene without `aerial.trees`. The tile is a Meta and WRI High Resolution Canopy Height GeoTIFF in `sources/canopy/<quadkey>.tif`. The build pins a window of it; the entry names the tile, its size and its checksum. `shift_m` (default `[0, 0]`) moves the canopy onto the map. Without the key the bytes do not change.
- **Crowns:** layer `aerial_trees` (v2.15), in the gzip budget of each tile (at most 10 % growth). The height of a crown follows the canopy height (4 to 16 m), not 2.7 radii. A crown has canopy of 3 m or more, its centre is on no building, road, square or water, and at most 40 trees lie in a square of 100 m.
- **OSM trees:** a tree of the `trees` layer with canopy at its point takes the radius and the height of the canopy.
- **Wooded ground:** the layer `forest` stays. `manifest.forest` is absent: the viewer scatters no cones.
- **Overview:** `overview-cover.webp` takes a tint of the tree colour from the canopy share of each pixel. Its alpha does not change.
- **Manifest:** a source entry with licence CC BY 4.0; its name says that the trees are estimated from satellite pictures. `stats.canopy`: `method`, `canopy_share`, `crowns_found`, `crowns_capped`, `trees_kept`, `osm_trees`, `osm_trees_in_canopy`, `shift_m`.

## v2.63: street names (brief 143, 2026-12-25)

- **`streets.json`**, optional, in both schemas: `{"schema": 1, "streets": [{"name", "class", "lines": [[x, z, x, z, …], …]}]}`.
  - Coordinates are scene metres (x east, z south), whole metres, simplified with a tolerance of 1 m. No heights: the viewer takes the ground.
  - `name` is the OSM `name`, not translated. The ways are the named ways that are a street for the card (`near_street`): no tunnel, no area, not below the ground, no footway, path, steps, cycleway or track.
  - `class`: 1 = motorway to secondary, with their links; 2 = tertiary and pedestrian; 3 = the rest. One entry has one class: the class with the most length.
  - The pieces of one name are joined where two of them touch, and clipped to the scene (half the side plus the buffer). Parts of one name that are more than 300 m apart are separate entries.
  - Entries are sorted by name, then by the first point. A scene without a named street has no file.
- **Manifest:** `files.streets` = `{path: "streets.json", sha256, bytes, gzip_bytes}`.
- **Command:** `python -m pipeline streets <town.yaml> --out <release>` writes the file and the manifest entry into an existing release. It stops when the pinned OSM extract is not the one of the manifest. No other file changes. A build writes the same bytes.
- **Viewer.** It loads the file after the first view. It shows the names on the map (layer switch "Nume de străzi", off by default: owner, 2026-12-25) and offers each street in the search. A link holds only the on state: the token `streets` in `l=`. A release without the file behaves as before.

## v2.64: a reviewed group for the flattening (brief 148, 2026-12-25)

- **`town.yaml`:** `terrain.flatten_also: [<osm id>, ...]`, optional, only with `terrain.flatten: true` (terrain.md section 13.1). Without the key the bytes do not change.
- **Release:** no new field.

## v2.65: what `override` tells the visitor (2026-12-26)

Every `height_method: "override"` of a real town is a height that we read from photos or from the orthophoto. None is surveyed. The viewer shows it as "Estimată din fotografii", not as "Verificată". No file changes.
A surveyed height, when we have one, needs its own `height_method`: do not put it under `override`.

## v2.66: a reviewed height for a fill outline (2026-12-26, brief 151)

- **Local file:** a key of `overrides/heights.json` may be an EUBUCCO id (a key without `/`). It names an outline of `eubucco_fill`. The entry holds `height_m` and an optional `note`. An id that matches no fill outline stops the build.
- **Release:** such a record has `osm: null`, `height_method: "override"` and `height_source` = `{dataset: "towns overrides", id, note, footprint}`. No new field.

## v2.67: squares that show the photo and keep their trees (2026-12-27, brief 154)

- **Viewer (amends v2.51 and the rule of brief 102).** With the ground photo on, the surface of the colour `plaza` takes the photo by the same strength and saturation as the terrain. The other drawn surfaces (roads, rails, water) keep their colour. The viewer knows the plaza by its vertex colour, in the tiles and in the overview. It holds for the looks normal and "Rețea" (overseer, 2026-12-27: the maps open in "Rețea").
- **Pipeline (amends v2.15).** `aerial.trees` also keeps a crown with its centre on a plaza. The crown disc must have a vegetation index of at least 0.13 and a luminance deviation of at least 9.0. The centre must be 0.5 m clear of a road, a rail, a tram track and water, and 4 m clear of a monument or memorial (`historic=monument|memorial`, `tourism=artwork`, `man_made=obelisk`). The other crown rules apply too.
- **Budget.** These crowns are added after the choice by the gzip budget, so that no other crown or yard green patch changes. They can put a tile a little over the 10% of v2.14.
- **Statistics.** `stats.aerial.trees_green`: `trees_plaza` (found) and `trees_plaza_kept` (in the tiles). `trees_kept` does not count them.

## v2.69: a check of the OSM height tags, and corrected tags (2026-12-29, brief 159)

- **`heights.tag_check: <share>`** in `town.yaml`, only with `source: open_buildings`. An OSM `height` of 12 m or more is rejected when the measured raster height is less than this share of it. The building then takes the raster height, or 3 m for each mapped floor when that is higher. `height_method` is `open_buildings` or `osm_levels`, and the rule in `height_source` names the rejected tag. Without the key, nothing changes.
- Measured in Yogyakarta with 0.65: 216 of 308 such tags are rejected. Houses of two floors carry tags of 17 and 18 m; tags of 25 m measure 11.5 m (median of 22). The raster is not too low on tall buildings there: 57 m for a minaret that OSM tags with 60 m.
- **`osm_tags: {<osm id>: {<key>: <value or null>}}`** in `town.yaml` replaces or removes tags of an OSM area before the build sorts the features. An id that is no area in the crop stops the build.
- **`walls.thin_max_m`** (default 4.0): the largest mean width (2 A / P) at which an outline with a building tag and `barrier=city_wall` becomes a wall.
- **`overview_landmark_skip: [<area m2>, <edge m>]`** in `town.yaml`: the overview leaves out a triangle of a landmark model that is smaller than the area and has no edge of that length. The tiles keep the whole model.

## v2.70: a named view as a link under the title (2026-12-29, owner)

- **`views[].link: true`** (optional): the view is also a link in the row under the title, before the links to other scenes. A click moves the camera; the link holds the view, so it can be copied. A view without the key stays as in v2.24 (not shown in the picker, owner 2026-12-24).

## v2.71: an orthoimage from another service (2026-12-29, owner)

- **`aerial.source: <provider>/<town>`** in `town.yaml` selects another imagery service. A name without a provider stays the MApN service in EPSG:3844. A town with another `crs` must name a provider; the pieces are fetched in the grid of the town.
- **Provider `big-ctsrt-2015`:** the orthorectified satellite mosaic of BIG (Indonesia), 0.5 m, 2013 to 2015. The publisher states no licence. The owner decided on 2026-12-29 to use it with a credit. The source entry of the manifest says so (`licence`: "nedeclarată de editor"). The files `ortho.webp` and `tiles/*.webp` hold the pixels, so they can be removed on their own; the roof colours are values read from the image.
- `aerial.trees` stays refused with `trees.source: canopy_height`.
- **`aerial.grade.haze: [r, g, b]`** (only with `gain`): each pixel becomes (value - haze) × gain. A satellite image has haze light that is an offset, so a gain alone leaves the roofs grey. It holds for the roof colours and the ground photo; the ground photo then takes `ground_grade: none`.
- **`aerial.grade.haze_map: overrides/haze.json`** (only with `haze`): a coarse grid that is added to `haze`, bilinear over the pinned window. `scripts/haze_map.py` writes it from the edges of the main roads, which must be grey.
- **`aerial.clay_a: <Lab a*>`:** a roof that reads as grey, or as no family, is brown when its a* is at least this value and its b* at least -6. For an image in which aged clay has a violet tint. Without the key the rule of v2.10 holds.
- **`aerial.roof_shift: field`:** the roof colours read the image with the shift field of the ground photo (v2.45), also when the one shift of the scene is not trusted.

## v2.72: one viewer, several sites: `site.json` and extra layers (2026-12-30, owner; accepted, brief 160)

The same viewer build and the same town releases serve several sites, each with its own information layers. The first two sites are the public one and an instance on a LAN server.

- **`site.json`** beside `index.html`: `{"schema": 1, "id": "<slug>", "layers": {"hide": ["<layer id>", ...], "extra": [{"set": "<slug>", "towns": ["<town id>", ...]}]}}`. Each key except `schema` is optional. The file in git (`viewer/public/site.json`) is the public site: `{"schema": 1, "id": "public"}`. It changes nothing. Another site puts its own file in its place on the server, outside git.
- **A bad file does no harm:** a missing or invalid file, or another `schema`, gives the public behaviour and one console warning. An unknown key is ignored.
- **`hide`:** the viewer treats a listed layer as absent from `layers.json`: no switch, pin, card line, address, search result or link key. The other layers keep their colours. The id `photos` hides the historical photos. **This is not access control:** the data stays in the release and anybody can download it.
- **`extra`:** for a listed town the viewer loads `extra/<set>/<town>.json` with `layers.json`, after the first view. The shape is that of `layers.json` plus `"town"` and `"built"` (the `built` time of the release that the joins belong to). An extra layer comes after the others. When it has the id of a layer of the release, it replaces that layer in its place. `hide` applies to the layers of the release only.
- **Stale joins:** when `built` differs from the manifest, the viewer ignores `fid` and `join` of the extra layers, draws each feature as a free pin, and writes one console warning. A wrong building is worse than no building.
- **Credits:** the credit list of the scene also shows the title, licence and credit of each extra layer. A hidden layer stays in the credit list, because its data is in the release.
- **Deploy gate:** `scripts/deploy.sh` serves the public site. It refuses a build that holds an `extra/` folder, or a `site.json` that has `extra`.
