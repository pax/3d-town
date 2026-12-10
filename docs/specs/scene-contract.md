# Scene contract v1.2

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

## Changes

- v1.1 (2026-12-10): `terrain.source` in `town.yaml`; landmarks allowed in the buffer ring; `roof_shape` values listed; `height_source` shape for landmarks. The schema number stays 1: the viewer needs no change.
- v1.2 (2026-12-10, after the Opus review): release licence in the manifest; `tower` roof shape; `centroid` inside the footprint; `roof_pitch_deg` and `floor_m`; selection by OSM reference in the URL. Each `sources` entry can carry `licence_url` and `changes`.
