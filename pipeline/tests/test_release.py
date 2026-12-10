from collections import Counter
import json
from pathlib import Path
import struct

import numpy as np
import pytest
import trimesh

from pipeline.fixture import build_fixture
from pipeline.terrain import Terrain
from test_roofs import edge_counts, weld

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
            # the terrain skirt (v2, docs/specs/terrain.md section 5.8) is vertical: T5
            ok = (n[:, 1] > 0) | ((name == "terrain") & (np.abs(n[:, 1]) < 1e-6))
            assert ok.all(), f"a {name} face looks down"
    for b in table.values():
        assert b["height_method"] in METHODS
        assert b["eave_m"] <= b["height_m"] + 1e-6
    return table, scene


def weld_edges(v, f, tol=1e-3):
    """Weld vertices within `tol`; return the vertices and a Counter of edge -> triangle count."""
    v, f = weld(v, f, tol)
    return v, edge_counts(f)


def terrain_of(scene):
    """Rebuild the Terrain from the grid vertices of the terrain mesh (the skirt follows the grid)."""
    g = scene.geometry["terrain"]
    v = np.asarray(g.vertices)
    n = int(round(-9 + np.sqrt(80 + len(v))))
    grid = v[: (n + 1) ** 2]
    ax = np.unique(np.round(grid[:, 0], 4))
    half = float(ax[-1])
    cell = 2 * half / n
    h = grid[:, 1].reshape(n + 1, n + 1)          # rows follow -z, that is north ascending
    return Terrain(half, cell, h.astype(float), 0.0), g


def check_scene_v2(folder, table, strict_roofs=True):
    """Checks R1 to R6 and T3 to T5 of docs/specs/roofs.md and docs/specs/terrain.md on a release."""
    scene = trimesh.load(folder / "scene.glb", process=False)
    terrain, tg = terrain_of(scene)
    # T5: the terrain is closed except the skirt bottom; normals up except on the skirt
    v = np.asarray(tg.vertices)
    wv, count = weld_edges(v, np.asarray(tg.faces))
    floor = v[:, 1].min()
    bad = [e for e, c in count.items() if c != 2 and not (abs(wv[e[0], 1] - floor) < 1e-3 and abs(wv[e[1], 1] - floor) < 1e-3)]
    assert not bad, f"T5: {len(bad)} terrain edges are open"
    # T4: draped vertices lie 0.04 to 0.12 m above the terrain
    for name in ("roads", "green", "water"):
        if name in scene.geometry:
            p = np.asarray(scene.geometry[name].vertices)
            d = p[:, 1] - terrain.height(p[:, 0], -p[:, 2])
            assert d.min() >= 0.04 - 2e-3 and d.max() <= 0.12 + 2e-3, f"T4: {name} offsets {d.min():.3f} .. {d.max():.3f}"
    walls, roofs_ = scene.geometry["walls"], scene.geometry["roofs"]
    wf = np.asarray(walls.vertex_attributes["_FEATURE_ID"]).ravel()
    rf = np.asarray(roofs_.vertex_attributes["_FEATURE_ID"]).ravel()
    wv_, wfaces = np.asarray(walls.vertices), np.asarray(walls.faces)
    rv_, rfaces = np.asarray(roofs_.vertices), np.asarray(roofs_.faces)
    rn = face_normals(roofs_)
    problems = {"R1": [], "R2": [], "R3": [], "R5": [], "R6": [], "T3": []}
    for fid in sorted({int(x) for x in np.unique(wf)}):
        rec = table[str(fid)]
        wsel = np.nonzero(wf == fid)[0]
        base = wv_[wsel, 1].min() + 0.3                       # z_base; the walls start 0.3 m below it
        bottom = wv_[wsel][wv_[wsel, 1] < base - 0.3 + 1e-3]
        if (terrain.height(bottom[:, 0], -bottom[:, 2]) < bottom[:, 1] + 0.3 - 2e-3).any():
            problems["T3"].append(fid)
        rsel = np.nonzero(rf == fid)[0]
        z = rv_[rsel, 1] - base
        h, eave = rec["height_m"], rec["eave_m"]
        if z.max() > h + 0.01:
            problems["R1"].append(fid)
        if z.min() < eave - 0.01:
            problems["R2"].append(fid)
        if rec["roof_shape"] in {"skeleton", "skeleton_cut", "skeleton_single", "gabled_fallback", "flat"} and h - eave > 0.5 * h + 0.01:
            problems["R3"].append(fid)
        fr = rfaces[np.isin(rfaces[:, 0], rsel)]
        if (rn[np.isin(rfaces[:, 0], rsel)][:, 1] < 0.05).any():
            problems["R6"].append(fid)
        wfr = wfaces[np.isin(wfaces[:, 0], wsel)]
        pv = np.concatenate([wv_[wsel], rv_[rsel]])
        pf = np.concatenate([np.searchsorted(wsel, wfr), len(wsel) + np.searchsorted(rsel, fr)])
        pw, pc = weld_edges(pv, pf)
        ymin = pw[:, 1].min()
        open_e = [e for e, c in pc.items() if c != 2 and not (abs(pw[e[0], 1] - ymin) < 1e-3 and abs(pw[e[1], 1] - ymin) < 1e-3)]
        if open_e:
            problems["R5"].append(fid)
    found = {k: v for k, v in problems.items() if v}
    assert not found, f"offending fids: {found}"


def test_fixture_release_is_valid_and_fids_are_stable(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    build_fixture(a)
    build_fixture(b)
    table, _ = check_release(a)
    check_scene_v2(a, table)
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
    check_scene_v2(a, table)
    assert (a / "buildings.json").read_bytes() == (b / "buildings.json").read_bytes()
    assert (a / "scene.glb").read_bytes() == (b / "scene.glb").read_bytes()
    assert len(table) > 300
    assert (a / "scene.glb").stat().st_size <= 3 * 1024 * 1024
