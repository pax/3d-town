"""Write a release: scene.glb, buildings.json, manifest.json (see docs/specs/scene-contract.md)."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh


def srgb_to_linear_u8(c):
    """COLOR_0 is linear in glTF. The palette is written in sRGB: convert the RGB channels."""
    c = np.asarray(c, np.uint8).copy()
    x = c[:, :3] / 255.0
    lin = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    c[:, :3] = np.round(lin * 255).astype(np.uint8)
    return c


RELEASE_LICENCE = "ODbL 1.0"        # OSM and EUBUCCO are ODbL: the release is a derivative database
RELEASE_LICENCE_URL = "https://opendatacommons.org/licenses/odbl/1-0/"


def _glb(layers):
    scene = trimesh.Scene()
    for name, (v, f, c, fid) in layers.items():
        mesh = trimesh.Trimesh(vertices=v, faces=f, process=False)
        mesh.visual = trimesh.visual.ColorVisuals(mesh, vertex_colors=srgb_to_linear_u8(c))
        if fid is not None:
            mesh.vertex_attributes["_FEATURE_ID"] = fid.astype(np.float32)
        _ = mesh.vertex_normals          # fill the cache so that the exporter writes NORMAL
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    return scene.export(file_type="glb", include_normals=True)


def _ref(path):
    data = Path(path).read_bytes()
    return {"path": Path(path).name, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def write_release(out_dir, town, origin, layers, buildings, sources, built=None):
    """`origin`: dict with lon, lat, east, north, elevation. `buildings`: list of Building."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "scene.glb").write_bytes(_glb(layers))
    table = {}
    for b in sorted(buildings, key=lambda b: b.fid):
        c = b.poly.representative_point()       # a point inside the footprint (the area centroid can lie outside)
        table[str(b.fid)] = {
            "osm": b.osm, "name": b.name, "kind": b.kind,
            "height_m": round(b.height_m, 2), "eave_m": b.eave_m, "levels": b.levels,
            "roof_shape": b.roof_shape, "height_method": b.height_method,
            "height_source": b.height_source, "centroid": [round(c.x, 2), round(-c.y, 2)],
        }
        if b.roof_pitch_deg is not None:
            table[str(b.fid)]["roof_pitch_deg"] = b.roof_pitch_deg
        if b.floor_m is not None:
            table[str(b.fid)]["floor_m"] = b.floor_m
    (out / "buildings.json").write_text(
        json.dumps({"schema": 1, "buildings": table}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    manifest = {
        "schema": 1, "id": town["id"], "name": town["name"],
        "built": built or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "origin": {**origin, "crs": "EPSG:3844"},
        "licence": RELEASE_LICENCE, "licence_url": RELEASE_LICENCE_URL,
        "size_m": town["size_m"], "buffer_m": town["buffer_m"], "home_camera": town["home_camera"],
        "files": {"scene": _ref(out / "scene.glb"), "buildings": _ref(out / "buildings.json")},
        "sources": sources,
        "stats": {"buildings": len(buildings),
                  "by_height_method": dict(Counter(b.height_method for b in buildings)),
                  "by_roof_shape": dict(Counter(b.roof_shape for b in buildings))},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest
