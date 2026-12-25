"""Write a release: scene.glb, buildings.json, manifest.json (see docs/specs/scene-contract.md)."""
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess

import numpy as np
import trimesh

from .info import write_info
from .layers import write_layers
from .streets import write_streets



COVER_FILE = "overview-cover.webp"


def cover_webp(png):
    """The land cover texture of an area (contract v2.36) as lossless WebP. `exact` keeps the colour under alpha 0, so the pixels are those of
    the PNG. Measured 2026-12-22: brasov-mtb 3,254,973 B PNG to 1,676,750 B, poiana-brasov 263,932 B to 106,990 B; the decoded pixels are identical."""
    import io
    from PIL import Image
    buf = io.BytesIO()
    Image.open(io.BytesIO(png)).save(buf, "WEBP", lossless=True, exact=True, method=6, quality=100)
    return buf.getvalue()

def srgb_to_linear_u8(c):
    """COLOR_0 is linear in glTF. The palette is written in sRGB: convert the RGB channels."""
    c = np.asarray(c, np.uint8).copy()
    x = c[:, :3] / 255.0
    lin = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    c[:, :3] = np.round(lin * 255).astype(np.uint8)
    return c


RELEASE_LICENCE = "ODbL 1.0"        # OSM and EUBUCCO are ODbL: the release is a derivative database
RELEASE_LICENCE_URL = "https://opendatacommons.org/licenses/odbl/1-0/"


def _glb(layers, instances=None, tint=None):
    """The `scene.glb` of a schema 1 release. `instances`: as in `_glb_v2` (brief 46: `aerial_trees`). `tint`: as in `_glb_v2` (brief 48)."""
    scene = trimesh.Scene()
    for name, (v, f, c, fid, *extra) in layers.items():
        mesh = trimesh.Trimesh(vertices=v, faces=f, process=False)
        mesh.visual = trimesh.visual.ColorVisuals(mesh, vertex_colors=srgb_to_linear_u8(c))
        if fid is not None:
            mesh.vertex_attributes["_FEATURE_ID"] = fid.astype(np.float32)
        if extra:
            mesh.vertex_attributes["_WALL"] = extra[0]       # facades.py: uint16 x 4
        _ = mesh.vertex_normals          # fill the cache so that the exporter writes NORMAL
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    _add_instance_meshes(scene, instances or {})
    glb = scene.export(file_type="glb", include_normals=True)
    for name, (_v, _f, _c, trans, scales) in (instances or {}).items():
        glb = add_instancing(glb, name, trans, scales)
    return add_tint(glb, tint) if tint else glb


def _add_instance_meshes(scene, instances):
    for name, (v, f, c, _t, _s) in instances.items():
        mesh = trimesh.Trimesh(vertices=v, faces=f, process=False)
        mesh.visual = trimesh.visual.ColorVisuals(mesh, vertex_colors=srgb_to_linear_u8(np.column_stack([c, np.full(len(c), 255)])))
        _ = mesh.vertex_normals
        scene.add_geometry(mesh, node_name=name, geom_name=name)


def _glb_v2(layers, normals=None, instances=None, tint=None, cover=None):
    """Like `_glb`, for a tile or the overview. `normals`: {layer: (N, 3)} replaces the computed vertex normals (a
    tile border needs the normals of the whole surface). `instances`: {layer: (verts, faces, colours, translations,
    scales)}: a prototype mesh that the file repeats with EXT_mesh_gpu_instancing. `tint`: None, or {"png": bytes, "box": (x0, y0, x1, y1)}
    (brief 48): the yard tint texture of the `terrain` layer, see `add_tint`. `cover` (an area overview, brief T07): None, or {"png": bytes, "box": (x0, y0, x1, y1)},
    the land cover texture of every `ovt_` node, see `add_cover`."""
    normals, instances = normals or {}, instances or {}
    no_normals = {n for n in layers if n.startswith(("ov_", "ovs_", "ovw_")) or n in ("lifts", "breakwaters")}      # overview volumes and surfaces, the lift supports and the breakwater bodies: the viewer flat-shades them
    scene = trimesh.Scene()
    for name, (v, f, c, fid, *extra) in layers.items():
        mesh = trimesh.Trimesh(vertices=v, faces=f, process=False)
        mesh.visual = trimesh.visual.ColorVisuals(mesh, vertex_colors=srgb_to_linear_u8(c))
        if fid is not None:
            mesh.vertex_attributes["_FEATURE_ID"] = fid.astype(np.float32)
        if extra:
            mesh.vertex_attributes["_WALL"] = extra[0]       # facades.py: uint16 x 4
        if name in normals:
            mesh.vertex_normals = normals[name]
        if name not in no_normals:
            _ = mesh.vertex_normals
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    _add_instance_meshes(scene, instances)
    glb = scene.export(file_type="glb", include_normals=None)      # a mesh writes NORMAL when its normals are cached
    for name, (_v, _f, _c, trans, scales) in instances.items():
        glb = add_instancing(glb, name, trans, scales)
    glb = add_cover(glb, cover) if cover else glb
    return add_tint(glb, tint) if tint else glb


def add_tint(glb, tint, node_name="terrain"):
    """Brief 48: give the mesh of the node `node_name` a base colour texture (the PNG `tint["png"]`) and TEXCOORD_0. The texture covers the local
    box `tint["box"]` = (x0, y0, x1, y1) (metres, y north); row 0 of the image is the north edge. A vertex outside the box reads the edge texel
    (clamp). The viewer multiplies the vertex colour by the texture."""
    magic, version, _ = struct.unpack("<4sII", glb[:12])
    assert magic == b"glTF" and version == 2
    jlen, _ = struct.unpack("<I4s", glb[12:20])
    gltf = json.loads(glb[20:20 + jlen])
    off = 20 + jlen
    blen, _ = struct.unpack("<I4s", glb[off:off + 8])
    binary = bytearray(glb[off + 8:off + 8 + blen])
    node = next(n for n in gltf["nodes"] if n.get("name") == node_name)
    prim = gltf["meshes"][node["mesh"]]["primitives"][0]
    pos = gltf["accessors"][prim["attributes"]["POSITION"]]
    view = gltf["bufferViews"][pos["bufferView"]]
    v = np.frombuffer(bytes(binary[view["byteOffset"]:view["byteOffset"] + view["byteLength"]]), np.float32).reshape(-1, 3)
    x0, y0, x1, y1 = tint["box"]
    uv = np.column_stack([(v[:, 0] - x0) / (x1 - x0), (y1 + v[:, 2]) / (y1 - y0)]).astype(np.float32)      # scene z = -north
    for data, kw in ((uv.tobytes(), {"target": 34962}), (bytes(tint["png"]), {})):
        while len(binary) % 4:
            binary.append(0)
        gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(data), **kw})
        binary += data
    gltf["accessors"].append({"bufferView": len(gltf["bufferViews"]) - 2, "componentType": 5126, "count": len(uv), "type": "VEC2"})
    prim["attributes"]["TEXCOORD_0"] = len(gltf["accessors"]) - 1
    gltf["images"] = [{"bufferView": len(gltf["bufferViews"]) - 1, "mimeType": "image/png"}]
    gltf["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}]
    gltf["textures"] = [{"sampler": 0, "source": 0}]
    gltf["materials"] = [{"name": "terrain_tint", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0.0, "roughnessFactor": 1.0}}]
    prim["material"] = 0
    gltf["buffers"][0]["byteLength"] = len(binary)
    j = json.dumps(gltf, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    binary += b"\0" * (-len(binary) % 4)
    total = 12 + 8 + len(j) + 8 + len(binary)
    return (struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(j), b"JSON") + j +
            struct.pack("<I4s", len(binary), b"BIN\0") + bytes(binary))


def add_cover(glb, cover, prefix="ovt_"):
    """Brief T07: give every node whose name starts with `prefix` the same base colour texture (the RGBA PNG `cover["png"]`) and its own TEXCOORD_0. The texture
    covers the local box `cover["box"]` = (x0, y0, x1, y1) (metres, y north), row 0 = the north edge; a vertex outside the box reads the edge texel. The RGB is
    the colour of the ground; the alpha is the wooded share (scene contract v2.35). The viewer multiplies the vertex colour by the texture."""
    magic, version, _ = struct.unpack("<4sII", glb[:12])
    assert magic == b"glTF" and version == 2
    jlen, _ = struct.unpack("<I4s", glb[12:20])
    gltf = json.loads(glb[20:20 + jlen])
    off = 20 + jlen
    blen, _ = struct.unpack("<I4s", glb[off:off + 8])
    binary = bytearray(glb[off + 8:off + 8 + blen])
    x0, y0, x1, y1 = cover["box"]

    def push(data, **kw):
        while len(binary) % 4:
            binary.append(0)
        gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(data), **kw})
        binary.extend(data)
        return len(gltf["bufferViews"]) - 1

    gltf["images"] = [{"bufferView": push(bytes(cover["png"])), "mimeType": "image/png"}]
    gltf["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}]
    gltf["textures"] = [{"sampler": 0, "source": 0}]
    gltf["materials"] = [{"name": "overview_cover", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0.0, "roughnessFactor": 1.0}}]
    for node in gltf["nodes"]:
        if not str(node.get("name", "")).startswith(prefix):
            continue
        prim = gltf["meshes"][node["mesh"]]["primitives"][0]
        pos = gltf["accessors"][prim["attributes"]["POSITION"]]
        view = gltf["bufferViews"][pos["bufferView"]]
        start = view["byteOffset"] + pos.get("byteOffset", 0)
        v = np.frombuffer(bytes(binary[start:start + pos["count"] * 12]), np.float32).reshape(-1, 3)
        uv = np.column_stack([(v[:, 0] - x0) / (x1 - x0), (y1 + v[:, 2]) / (y1 - y0)]).astype(np.float32)      # scene z = -north
        gltf["accessors"].append({"bufferView": push(uv.tobytes(), target=34962), "componentType": 5126, "count": len(uv), "type": "VEC2"})
        prim["attributes"]["TEXCOORD_0"] = len(gltf["accessors"]) - 1
        prim["material"] = 0
    gltf["buffers"][0]["byteLength"] = len(binary)
    j = json.dumps(gltf, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    binary += b"\0" * (-len(binary) % 4)
    total = 12 + 8 + len(j) + 8 + len(binary)
    return (struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(j), b"JSON") + j +
            struct.pack("<I4s", len(binary), b"BIN\0") + bytes(binary))


def add_instancing(glb, node_name, translations, scales):
    """Add EXT_mesh_gpu_instancing to the node `node_name` of a GLB: one instance for each row of `translations`
    (N, 3) and `scales` (N, 3), float32."""
    magic, version, _ = struct.unpack("<4sII", glb[:12])
    assert magic == b"glTF" and version == 2
    jlen, _ = struct.unpack("<I4s", glb[12:20])
    gltf = json.loads(glb[20:20 + jlen])
    off = 20 + jlen
    blen, _ = struct.unpack("<I4s", glb[off:off + 8])
    binary = bytearray(glb[off + 8:off + 8 + blen])
    attrs = {}
    for key, arr in (("TRANSLATION", translations), ("SCALE", scales)):
        arr = np.ascontiguousarray(arr, np.float32)
        assert arr.shape == (len(translations), 3)
        while len(binary) % 4:
            binary.append(0)
        gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(binary), "byteLength": arr.nbytes})
        binary += arr.tobytes()
        gltf["accessors"].append({"bufferView": len(gltf["bufferViews"]) - 1, "componentType": 5126,
                                  "count": len(arr), "type": "VEC3"})
        attrs[key] = len(gltf["accessors"]) - 1
    node = next(n for n in gltf["nodes"] if n.get("name") == node_name)
    node.setdefault("extensions", {})["EXT_mesh_gpu_instancing"] = {"attributes": attrs}
    gltf.setdefault("extensionsUsed", []).append("EXT_mesh_gpu_instancing")
    gltf["buffers"][0]["byteLength"] = len(binary)
    j = json.dumps(gltf, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    binary += b"\0" * (-len(binary) % 4)
    total = 12 + 8 + len(j) + 8 + len(binary)
    return (struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(j), b"JSON") + j +
            struct.pack("<I4s", len(binary), b"BIN\0") + bytes(binary))


def _ref(path):
    data = Path(path).read_bytes()
    return {"path": Path(path).name, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def _building_table(buildings):
    """The buildings.json records, by fid."""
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
        if b.roof_reason is not None:
            table[str(b.fid)]["roof_reason"] = b.roof_reason
        if b.floor_m is not None:
            table[str(b.fid)]["floor_m"] = b.floor_m
        if b.source is not None:
            table[str(b.fid)]["source"] = b.source
        if b.osm is None and b.source and b.source.get("id"):      # contract v2.22: a link key that survives a rebuild
            table[str(b.fid)]["src"] = "eub/" + str(b.source["id"])
        if b.parent is not None:
            table[str(b.fid)]["parent"] = b.parent
        if b.roof_rgb is not None and b.aerial is not None:          # contract v2.9: the roof colour came from the aerial stage
            table[str(b.fid)].update(roof_colour="#%02x%02x%02x" % b.roof_rgb, roof_family=b.aerial.family, roof_source=b.aerial.source(),
                                      roof_palette="#%02x%02x%02x" % b.roof_palette_rgb)       # brief 58: the viewer switch
    return table


def _group_table(buildings):
    """The `groups` table (contract v2.7): one entry for each OSM outline that has pieces in the release. `fids`: every piece, by
    `fid`; `top`: the tallest piece; `height_m`: its height; `main`: the piece with the largest footprint (the card shows its height and
    source); `main_height_m`: its height (contract v2.8). A group whose pieces were
    all replaced (a landmark) has no entry. Null when no record has a parent."""
    by_parent = {}
    for b in sorted(buildings, key=lambda b: b.fid):
        if b.parent is not None:
            by_parent.setdefault(b.parent, []).append(b)
    groups = {}
    for parent, pieces in sorted(by_parent.items()):
        top = max(pieces, key=lambda b: (b.height_m, -b.fid))
        main = max(pieces, key=lambda b: (b.poly.area, -b.fid))      # the largest footprint: its height is the height of the building (brief 29)
        groups[parent] = {"name": pieces[0].parent_name,
                          "kind": "landmark" if any(b.kind == "landmark" for b in pieces) else
                                  "building" if any(b.kind == "building" for b in pieces) else "context",
                          "height_m": round(top.height_m, 2), "top": top.fid,
                          "main": main.fid, "main_height_m": round(main.height_m, 2), "fids": [b.fid for b in pieces]}
    return groups


def selection_count(buildings):
    """`stats.selections` (contract v2.22): what a visitor can select inside the detailed square. One for each group that is not
    context, plus one for each record without a `parent` that is not context (buildings and landmark models)."""
    groups = _group_table(buildings)
    return (sum(g["kind"] != "context" for g in groups.values())
            + sum(b.parent is None and b.kind != "context" for b in buildings))


def _buildings_json(table, buildings):
    out = {"schema": 1, "buildings": table}
    groups = _group_table(buildings)
    if groups:
        out["groups"] = groups
    return json.dumps(out, ensure_ascii=False, separators=(",", ":"))


def _built_now():
    """The `built` stamp: SOURCE_DATE_EPOCH (UTC) when it is set, so that two builds of the same inputs give the same bytes."""
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    when = datetime.fromtimestamp(int(epoch), timezone.utc) if epoch else datetime.now(timezone.utc)
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def _code(town_id):
    """`code` (contract v2.52): the commit that the release was built from. `dirty`: the pipeline or the town had changes that were not committed.
    scripts/deploy.sh uses it: a release may replace the live one only when its commit contains the live commit. Empty outside a git checkout."""
    root = Path(__file__).resolve().parents[2]
    def git(*args):
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    commit = git("rev-parse", "HEAD")
    if not commit:
        return {}
    dirty = git("status", "--porcelain", "--", "pipeline/pipeline", f"towns/{town_id}")
    return {"code": {"commit": commit, **({"dirty": True} if dirty else {})}}


def _write_ortho(out, manifest, ortho):
    """`ortho.webp` and `manifest.files.ortho` (scene contract v2.35; towns v2.39). With tile photos (brief 105, trial): `ortho-tiles/<tile id>.webp` and `files.ortho.tiles`."""
    (out / "ortho.webp").write_bytes(ortho["webp"])
    manifest["files"]["ortho"] = {**_ref(out / "ortho.webp"), "px_m": ortho["px_m"], "size": ortho["size"], "quality": ortho["quality"], "box": list(ortho["box"]),
                                  "shift_m": ortho["shift_m"], **({"shift_field": ortho["shift_field"]} if ortho.get("shift_field") else {}), **({"grade": ortho["grade"]} if ortho.get("grade") else {}), **({"fits": ortho["fits"]} if ortho.get("fits") else {}), **({"nodata_share": ortho["nodata_share"]} if ortho.get("nodata_share") else {}), **({"nodata_fill": ortho["nodata_fill"]} if ortho.get("nodata_fill") else {})}
    if ortho.get("tiles"):
        (out / "ortho-tiles").mkdir(exist_ok=True)
        refs = {}
        for tid, data in ortho["tiles"]["webp"].items():
            path = out / "ortho-tiles" / f"{tid}.webp"
            path.write_bytes(data)
            refs[tid] = {**_ref(path), "path": f"ortho-tiles/{tid}.webp"}
        manifest["files"]["ortho"]["tiles"] = {"px_m": ortho["tiles"]["px_m"], "files": refs}


def write_release(out_dir, town, origin, layers, buildings, sources, built=None, instances=None, tint=None, ortho=None):
    """`origin`: dict with lon, lat, east, north, elevation. `buildings`: list of Building. `instances`: None, or {layer: instanced mesh} (brief 46)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "scene.glb").write_bytes(_glb(layers, instances, tint))
    table = _building_table(buildings)
    (out / "buildings.json").write_text(
        _buildings_json(table, buildings), encoding="utf-8")
    manifest = {
        "schema": 1, "id": town["id"], "name": town["name"],
        "built": built or _built_now(),
        **({} if built else _code(town["id"])),
        "origin": {**origin, "crs": origin.get("crs", "EPSG:3844")},
        "licence": RELEASE_LICENCE, "licence_url": RELEASE_LICENCE_URL,
        "size_m": town["size_m"], "buffer_m": town["buffer_m"], "home_camera": town["home_camera"],
        **{k: town[k] for k in ("views", "thumb_camera", "default_layers") if town.get(k)},
        "files": {"scene": _ref(out / "scene.glb"), "buildings": _ref(out / "buildings.json")},
        "sources": sources,
        "stats": {"buildings": len(buildings), "selections": selection_count(buildings),
                  "by_height_method": dict(Counter(b.height_method for b in buildings)),
                  "by_roof_shape": dict(Counter(b.roof_shape for b in buildings))},
    }
    if town.get("_aerial"):
        manifest["stats"]["aerial"] = town["_aerial"]
    if ortho:
        _write_ortho(out, manifest, ortho)
    if town.get("_info") is not None:
        manifest["files"]["info"] = write_info(out, town["_info"])
    if town.get("_layers"):
        manifest["files"]["layers"] = write_layers(out, town["_layers"]["layers"])
    if (town.get("_streets") or {}).get("streets"):
        manifest["files"]["streets"] = write_streets(out, town["_streets"])
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def write_tiled_release(out_dir, town, tiling, origin, overview, tiles, buildings, sources, built=None, trails=None, ortho=None):
    """Write a release of schema 2: `overview.glb`, `tiles/<i>_<j>.glb`, `buildings.json`, `manifest.json`.
    `overview`: {"layers": layers, "normals": ..}; `tiles`: {(i, j): {"layers": .., "normals": .., "instances": ..}}.
    `buildings`: Building list; `Building.tile` (set by the caller) names the tile of each building.
    `trails` (an area scene): the dict of `trails.build` plus `trees_removed`; it writes `routes.json` and `places.json` (scene contract v2.31).
    `ortho` (an area scene with `aerial: {ground_photo: true}`, brief T07): the dict of `aerial.ground_photo`; it writes `ortho.webp` (scene contract v2.35)."""
    out = Path(out_dir)
    (out / "tiles").mkdir(parents=True, exist_ok=True)
    grid = overview.get("grid")       # an area (scene contract v2.36): the terrain is a height grid and the land cover is a PNG, both next to the GLB
    (out / "overview.glb").write_bytes(_glb_v2(overview["layers"], overview.get("normals"), cover=None if grid else overview.get("cover")))
    if grid:
        from .overview_grid import pack
        (out / "overview-terrain.bin").write_bytes(pack(grid["h"], grid["half"], grid["cell"], grid["skirt_bottom"]))
        if overview.get("cover"):
            (out / COVER_FILE).write_bytes(cover_webp(overview["cover"]["png"]))
    tile_refs = []
    for (i, j), t in sorted(tiles.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        tid = tiling.id(i, j)
        path = out / "tiles" / f"{tid}.glb"
        path.write_bytes(_glb_v2(t["layers"], t.get("normals"), t.get("instances"), t.get("tint")))
        ref = _ref(path)
        ref["path"] = f"tiles/{tid}.glb"
        ref["gzip_bytes"] = len(gzip.compress(path.read_bytes(), 6))
        tile_refs.append({"id": tid, "i": i, "j": j, "bounds": tiling.bounds(i, j),
                          "buildings": sum(1 for b in buildings if getattr(b, "tile", None) == tid),
                          "tree_instances": len(t["instances"]["forest_trees"][3]) if t.get("instances", {}).get("forest_trees") else 0,
                          **({"aerial_tree_instances": len(t["instances"]["aerial_trees"][3])} if t.get("instances", {}).get("aerial_trees") else {}), **ref})
    table = _building_table(buildings)
    for b in buildings:
        table[str(b.fid)]["tile"] = getattr(b, "tile", None)
    (out / "buildings.json").write_text(
        _buildings_json(table, buildings), encoding="utf-8")
    manifest = {
        "schema": 2, "id": town["id"], "name": town["name"],
        "built": built or _built_now(),
        **({} if built else _code(town["id"])),
        "origin": {**origin, "crs": origin.get("crs", "EPSG:3844")},
        "licence": RELEASE_LICENCE, "licence_url": RELEASE_LICENCE_URL,
        "size_m": town["size_m"], "buffer_m": town["buffer_m"], "home_camera": town["home_camera"],
        **{k: town[k] for k in ("views", "thumb_camera", "default_layers") if town.get(k)},
        "tiles": {"tile_m": tiling.tile_m, "grid": [tiling.nx, tiling.ny], "list": tile_refs},
        "files": {"overview": {**_ref(out / "overview.glb"), "gzip_bytes": len(gzip.compress((out / "overview.glb").read_bytes(), 6))},
                  "buildings": _ref(out / "buildings.json")},
        "sources": sources,
        "stats": {"buildings": len(buildings), "selections": selection_count(buildings),
                  "by_height_method": dict(Counter(b.height_method for b in buildings)),
                  "by_roof_shape": dict(Counter(b.roof_shape for b in buildings))},
    }
    if town.get("_roads_detailed"):      # brief 107 (experiment): written only with the flag
        manifest["roads"] = {"style": "detailed"}
    if town.get("kind") == "area":      # scene contract v2.31: written only for an area
        manifest["kind"] = "area"
    if town.get("_forest_rule"):      # scene contract v2.37: the viewer scatters the forest trees of an area
        manifest["forest"] = town["_forest_rule"]
    if grid:      # scene contract v2.36
        manifest["files"]["overview_terrain"] = {**_ref(out / "overview-terrain.bin"), "gzip_bytes": len(gzip.compress((out / "overview-terrain.bin").read_bytes(), 6)),
                                                 "n": grid["h"].shape[1] - 1, **({"ny": grid["h"].shape[0] - 1} if grid["h"].shape[0] != grid["h"].shape[1] else {}), "cell_m": grid["cell"]}
        if overview.get("cover"):
            c = overview["cover"]
            manifest["files"]["overview_cover"] = {**_ref(out / COVER_FILE), "gzip_bytes": len(gzip.compress((out / COVER_FILE).read_bytes(), 6)), "box": list(c["box"]), "mpp": c["mpp"], "size": c["size"]}
    if overview.get("cover"):       # scene contract v2.35
        c = overview["cover"]
        manifest["stats"]["overview_cover"] = {"mpp": c["mpp"], "size": c["size"], "png_bytes": len(c["png"]), "alpha": "wooded", "wooded_share": round(c["wooded_share"], 4)}
    if trails:
        for name, content in (("routes", trails["routes"]), ("places", trails["places"])):
            (out / f"{name}.json").write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            manifest["files"][name] = {**_ref(out / f"{name}.json"), "gzip_bytes": len(gzip.compress((out / f"{name}.json").read_bytes(), 6))}
        manifest["stats"]["routes"] = {**trails["stats"], "trees": trails.get("trees_removed", 0)}
    if ortho:
        _write_ortho(out, manifest, ortho)
    if town.get("_aerial"):
        manifest["stats"]["aerial"] = town["_aerial"]
    if town.get("_canopy"):
        manifest["stats"]["canopy"] = town["_canopy"]
    if town.get("_info") is not None:
        manifest["files"]["info"] = write_info(out, town["_info"])
    if town.get("_layers"):
        manifest["files"]["layers"] = write_layers(out, town["_layers"]["layers"])
    if (town.get("_streets") or {}).get("streets"):
        manifest["files"]["streets"] = write_streets(out, town["_streets"])
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest
