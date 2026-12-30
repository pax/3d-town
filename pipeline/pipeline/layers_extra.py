"""Brief 160, contract v2.72: `layers-extra` makes `extra/<set>/<town>.json` from a release and point or polygon layers in the GISint
format. It reads the release, not the sources: it runs on a server without the OSM and EUBUCCO files, and it pins nothing."""
import json
import logging
import re
import struct
from pathlib import Path

import numpy as np
import shapely
from pyproj import Transformer
from shapely import STRtree

from . import fetch
from .layers import _gisint_candidates, layers_text, make_layer, pick, town_box
from .scene import Building

log = logging.getLogger("pipeline")

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")
IDENTITY = ("osm", "lmi", "inside")
SEAM_M = 0.01      # the union of projected triangles can leave hairline gaps
_DTYPE = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
_WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def read_glb(path):
    """Yield (node name, attributes, triangle index (T, 3)) of each mesh of a release GLB. The release writes no node transform."""
    data = Path(path).read_bytes()
    jlen = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:20 + jlen])
    start = 20 + jlen + 8      # the header of the binary chunk

    def read(i):
        a = gltf["accessors"][i]
        view = gltf["bufferViews"][a["bufferView"]]
        dtype, width = np.dtype(_DTYPE[a["componentType"]]), _WIDTH[a["type"]]
        offset = start + view.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = view.get("byteStride") or dtype.itemsize * width
        raw = np.frombuffer(data, np.uint8, stride * (a["count"] - 1) + dtype.itemsize * width, offset)
        rows = np.lib.stride_tricks.as_strided(raw, (a["count"], dtype.itemsize * width), (stride, 1))
        return np.ascontiguousarray(rows).view(dtype).reshape(a["count"], width)

    for node in gltf["nodes"]:
        if "mesh" not in node:
            continue
        for prim in gltf["meshes"][node["mesh"]]["primitives"]:
            attrs = {k: read(v) for k, v in prim["attributes"].items() if k in ("POSITION", "_FEATURE_ID")}
            index = read(prim["indices"]).ravel() if "indices" in prim else np.arange(len(attrs["POSITION"]))
            yield node.get("name", ""), attrs, index.reshape(-1, 3).astype(np.int64)


def _plan(positions, index):
    """The triangles in local metres (x east, y north) as (T, 3, 2), with twice the signed area of each."""
    t = np.stack([positions[:, 0], -positions[:, 2]], 1).astype(np.float64)[index]
    u, v = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    return t, u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]


class MeshTerrain:
    """`height(x, y)` and `cell` of the terrain meshes of a release, as `terrain.Terrain` has them."""

    def __init__(self, parts):
        """`parts`: [(positions (N, 3) in scene axes, triangle index)]. The vertical skirt has no area in the plan and drops out."""
        tri, z = [], []
        for positions, index in parts:
            t, area = _plan(positions, index)
            keep = np.abs(area) > 1e-3
            tri.append(t[keep])
            z.append(positions[:, 1].astype(np.float64)[index][keep])
        self.tri, self.z = np.concatenate(tri), np.concatenate(z)
        self.cell = round(float(np.median(np.ptp(self.tri, axis=1).max(axis=1))), 1)
        self.tree = STRtree(shapely.polygons(self.tri))

    def height(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        points = shapely.points(x.ravel(), y.ravel())
        found = np.full(x.size, -1)
        p, t = self.tree.query(points, predicate="intersects")
        found[p] = t
        out = found < 0      # off the mesh by a rounding: the nearest triangle
        if out.any():
            found[out] = self.tree.nearest(points[out])
        a, b, c = (self.tri[found][:, k] for k in range(3))
        u, v, w = b - a, c - a, np.stack([x.ravel(), y.ravel()], 1) - a
        area = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        s = np.clip((w[:, 0] * v[:, 1] - w[:, 1] * v[:, 0]) / area, 0, 1)
        r = np.clip((u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]) / area, 0, 1 - s)
        za, zb, zc = (self.z[found][:, k] for k in range(3))
        return (za + s * (zb - za) + r * (zc - za)).reshape(x.shape)


def read_release(folder):
    """(manifest, buildings, terrain, {fid: centroid (x, y north)}) of a release. The outline of a building is the union of the plan
    triangles with its `_FEATURE_ID`; a building without a triangle in the detailed meshes takes the overview volume."""
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    table = json.loads((folder / manifest["files"]["buildings"]["path"]).read_text(encoding="utf-8"))
    detail = [folder / t["path"] for t in (manifest.get("tiles") or {}).get("list", [])] or [folder / manifest["files"]["scene"]["path"]]
    overview = [folder / manifest["files"]["overview"]["path"]] if "overview" in manifest["files"] else []
    terrain_parts, sets = [], []
    for paths in (detail, overview):
        found = {}
        for path in paths:
            for name, attrs, index in read_glb(path):
                if name == "terrain":
                    terrain_parts.append((attrs["POSITION"], index))
                if "_FEATURE_ID" not in attrs:
                    continue
                t, area = _plan(attrs["POSITION"], index)
                fid = np.rint(attrs["_FEATURE_ID"].ravel()[index[:, 0]]).astype(int)
                keep = np.abs(area) > 1e-4      # a wall has no area in the plan
                for f in np.unique(fid[keep]):
                    found.setdefault(int(f), []).append(t[keep & (fid == f)])
        sets.append(found)
    triangles = {**sets[1], **sets[0]}
    groups = table.get("groups") or {}
    buildings, missing = [], 0
    for key, rec in table["buildings"].items():
        fid = int(key)
        if fid not in triangles:
            missing += 1
            continue
        poly = shapely.union_all(shapely.polygons(np.concatenate(triangles[fid]))).buffer(SEAM_M, join_style="mitre").buffer(-SEAM_M, join_style="mitre")
        buildings.append(Building(fid=fid, osm=rec.get("osm"), poly=poly, tags={}, parent=rec.get("parent"), height_m=rec["height_m"],
                                  kind=rec.get("kind") or "building", name=rec.get("name"), parent_name=(groups.get(rec.get("parent")) or {}).get("name")))
    if missing:
        log.warning("%d buildings of the release have no triangle: they take no join", missing)
    centroids = {int(k): (r["centroid"][0], -r["centroid"][1]) for k, r in table["buildings"].items()}
    return manifest, buildings, MeshTerrain(terrain_parts), centroids


def lmi_codes_of(folder, manifest, buildings):
    """Give the buildings the LMI codes that the release shows: the identity joins of its `lmi` layer. Return `outline_tags`."""
    ref = manifest["files"].get("layers")
    layers = json.loads((Path(folder) / ref["path"]).read_text(encoding="utf-8"))["layers"] if ref else []
    lmi = next((layer for layer in layers if layer["id"] == "lmi"), None)
    if lmi is None:
        log.warning("the release has no `lmi` layer: no feature joins by its LMI code")
        return {}
    by_fid = {b.fid: b for b in buildings}
    own, outlines = {}, {}
    for f in lmi["features"]:
        b = by_fid.get(f.get("fid"))
        if b is None or not f.get("lmi") or f.get("join") not in IDENTITY:
            continue
        codes = outlines.setdefault(b.parent, set()) if b.parent else own.setdefault(b.fid, set())
        codes.add(f["lmi"])
    for fid, codes in own.items():
        by_fid[fid].tags = {"ref:ro:lmi": ";".join(sorted(codes))}
    return {osm: {"ref:ro:lmi": ";".join(sorted(codes))} for osm, codes in outlines.items()}


def _meta(path, layer_id):
    meta = json.loads(path.read_text(encoding="utf-8"))
    for key in ("licence", "credit"):
        if not str(meta.get(key) or "").strip():
            raise RuntimeError(f"layer {layer_id}: {path.name} has no `{key}`")
    if (meta["licence"] == "none stated" or "permission:" in meta["licence"]) and not meta.get("approval"):
        log.warning("layer %s: the licence \"%s\" needs `approval` and has none. Do not put this file on the public site.", layer_id, meta["licence"])
    return meta


def run(release, source, layer_ids, set_id, out):
    """Write `<out>/extra/<set>/<town>.json` and return its path. Deterministic."""
    if not SLUG.match(set_id) or not all(SLUG.match(i) for i in layer_ids):
        raise RuntimeError("a set and a layer id hold small letters, digits and '-' only")
    source = Path(source)
    manifest, buildings, terrain, centroids = read_release(release)
    origin, town = manifest["origin"], manifest["id"]
    crs = origin.get("crs", "EPSG:3844")
    fwd = Transformer.from_crs(4326, crs, always_xy=True)
    e0, n0 = fwd.transform(origin["lon"], origin["lat"])
    box = town_box({"centre": {"lon": origin["lon"], "lat": origin["lat"]}, "crs": crs, "size_m": manifest["size_m"], "buffer_m": manifest.get("buffer_m", 0)})
    outline_tags = lmi_codes_of(release, manifest, buildings)

    def on_the_building(feats):      # the release knows the point of each outline: the pins stand where the release puts them
        for f in feats:
            if f.get("fid") in centroids:
                f["rp"] = centroids[f["fid"]]

    layers, inputs = [], []
    for lid in layer_ids:
        cands = _gisint_candidates(source, lid)
        if not cands:
            raise RuntimeError(f"layer {lid}: no file in {source}/index.json")
        files, cov = pick(cands, town, box)
        if not files:
            log.warning("layer %s: no file covers the town box; the layer is left out", lid)
            continue
        if cov < 0.995:
            log.warning("layer %s covers only %.0f %% of the town box", lid, cov * 100)
        meta, documents = None, []
        for c in sorted(files, key=lambda c: c["extent"]):
            digest = fetch.sha256(c["file"])
            if digest != c["sha256"]:
                raise RuntimeError(f"{c['file']}: the sha256 differs from index.json")
            meta_c = _meta(c["meta"], lid)
            meta = meta or meta_c
            documents.append(json.loads(c["file"].read_text(encoding="utf-8")))
            inputs += [{"name": c["file"].name, "sha256": digest}, {"name": c["meta"].name, "sha256": fetch.sha256(c["meta"])}]
        entry, stats, _ = make_layer(lid, meta, documents, buildings, outline_tags, terrain, manifest["size_m"], manifest.get("buffer_m", 0),
                                     fwd, e0, n0, after_join=on_the_building)
        layers.append(entry)
        log.info("layer %s: %d features in the town box, joins %s", lid, stats["in_box"], stats.get("joined", "none (polygons)"))
    path = Path(out) / "extra" / set_id / f"{town}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(layers_text({"schema": 1, "town": town, "built": manifest["built"], "layers": layers, "inputs": inputs}).encode("utf-8"))
    log.info("%s: %d bytes", path, path.stat().st_size)
    return path
