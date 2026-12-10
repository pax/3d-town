import json
from pathlib import Path
import struct

import numpy as np
import pytest
import trimesh

from pipeline.fixture import build_fixture

REPO = Path(__file__).resolve().parents[2]
LAYERS = {"terrain", "roads", "water", "green", "walls", "roofs", "context", "landmarks", "trees"}
FID_LAYERS = {"walls", "roofs", "context", "landmarks"}
METHODS = {"override", "landmark_model", "osm_height", "osm_levels", "eubucco_estimate", "default"}


def read_glb(path):
    data = Path(path).read_bytes()
    magic, version, length = struct.unpack("<4sII", data[:12])
    assert magic == b"glTF" and version == 2 and length == len(data)
    clen, ctype = struct.unpack("<I4s", data[12:20])
    assert ctype == b"JSON"
    return json.loads(data[20:20 + clen])


def face_normals(mesh):
    tri = mesh.vertices[mesh.faces]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def check_release(folder):
    gltf = read_glb(folder / "scene.glb")
    named = {n["name"]: n for n in gltf["nodes"] if "name" in n}
    assert set(named) <= LAYERS and {"terrain", "walls", "roofs"} <= set(named)
    for name, node in named.items():
        attrs = gltf["meshes"][node["mesh"]]["primitives"][0]["attributes"]
        assert {"POSITION", "NORMAL", "COLOR_0"} <= set(attrs), name
        assert ("_FEATURE_ID" in attrs) == (name in FID_LAYERS), name
        if "_FEATURE_ID" in attrs:
            acc = gltf["accessors"][attrs["_FEATURE_ID"]]
            assert acc["componentType"] == 5126 and acc["type"] == "SCALAR"      # FLOAT
    manifest = json.loads((folder / "manifest.json").read_text())
    table = json.loads((folder / "buildings.json").read_text())["buildings"]
    assert manifest["schema"] == 1 and manifest["stats"]["buildings"] == len(table)
    for ref in manifest["files"].values():
        assert (folder / ref["path"]).stat().st_size == ref["bytes"]
    # every FEATURE_ID in the GLB is a key of buildings.json
    scene = trimesh.load(folder / "scene.glb")
    ids = set()
    for name in FID_LAYERS & set(named):
        ids |= {str(int(i)) for i in np.unique(scene.geometry[name].vertex_attributes["_FEATURE_ID"])}
    assert ids <= set(table)
    assert (face_normals(scene.geometry["roofs"])[:, 1] > -1e-9).all(), "a roof face looks down"
    assert (np.abs(face_normals(scene.geometry["walls"])[:, 1]) < 0.01).all(), "a wall face is not vertical"
    for name in ("terrain", "roads", "green", "water"):
        if name in scene.geometry:
            n = face_normals(scene.geometry[name])
            assert (n[:, 1] > 0).all(), f"a {name} face looks down"
    for b in table.values():
        assert b["height_method"] in METHODS
        assert b["eave_m"] <= b["height_m"] + 1e-6
    return table, scene


def test_fixture_release_is_valid_and_fids_are_stable(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    build_fixture(a)
    build_fixture(b)
    table, _ = check_release(a)
    assert (a / "buildings.json").read_bytes() == (b / "buildings.json").read_bytes()
    assert (a / "scene.glb").read_bytes() == (b / "scene.glb").read_bytes()
    assert {x["height_method"] for x in table.values()} == METHODS


def test_walls_face_outward_on_the_courtyard_block(tmp_path):
    build_fixture(tmp_path)
    g = trimesh.load(tmp_path / "scene.glb").geometry["walls"]
    fid = g.vertex_attributes["_FEATURE_ID"].ravel()
    sel = fid[g.faces[:, 0]] == 4                                 # courtyard block
    n = face_normals(g)[sel]
    c = g.vertices[g.faces[sel]].mean(axis=1)
    # block centre (-20, -30) in plan, scene z = +30. Outer walls face away from it, inner walls face it.
    d = np.column_stack([c[:, 0] + 20, c[:, 2] - 30])
    dot = (n[:, [0, 2]] * d).sum(axis=1)
    outer = np.abs(d).max(axis=1) > 9
    assert outer.any() and (~outer).any()
    assert (dot[outer] > 0).all() and (dot[~outer] < 0).all()


SOURCES = Path("/Volumes/geana/NAS-devbox/3d-cities/sources/SOURCES.json")


@pytest.mark.skipif(not SOURCES.exists(), reason="pinned sources are not on this machine")
def test_brasov_build_is_valid_and_stable(tmp_path):
    from pipeline.build import build_town
    a, b = tmp_path / "a", tmp_path / "b"
    build_town(REPO / "towns/brasov/town.yaml", a)
    build_town(REPO / "towns/brasov/town.yaml", b)
    table, _ = check_release(a)
    assert (a / "buildings.json").read_bytes() == (b / "buildings.json").read_bytes()
    assert (a / "scene.glb").read_bytes() == (b / "scene.glb").read_bytes()
    assert len(table) > 300
    assert (a / "scene.glb").stat().st_size <= 3 * 1024 * 1024
