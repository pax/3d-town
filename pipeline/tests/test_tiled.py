"""Scene contract v2: tiles, overview, forest. Synthetic checks first, then the wide Brasov build."""
import gzip
import hashlib
import json
from pathlib import Path
import struct

import numpy as np
import pytest
from shapely import Polygon, box
from shapely.affinity import translate

from pipeline import forest
from pipeline.export import add_instancing, write_tiled_release
from pipeline.scene import Building, build_scene
from pipeline.terrain import Terrain
from pipeline.tiled import assign_tiles, build_overview, build_tiles, extrude
from pipeline.tiles import Tiling

REPO = Path(__file__).resolve().parents[2]
TILING = Tiling(1500, 500)         # 3 x 3 tiles: the centre tile spans -250 .. 250


def make_terrain(half=750.0, cell=10.0):
    n = int(2 * half / cell)
    ax = -half + cell * np.arange(n + 1)
    X, Y = np.meshgrid(ax, ax)
    elev = 600 + 0.06 * Y - 0.04 * X + 4 * np.sin(X / 90.0) * np.cos(Y / 70.0)
    return Terrain(half, cell, elev, 600.0)


def house(fid, cx, cy, w=14, d=10):
    return Building(fid=fid, osm=f"way/{1000 + fid}", poly=box(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2),
                    height_m=9.0, height_method="default", height_source={"dataset": "default"})


# ---- tile grid and assignment ---------------------------------------------------------------

def test_tiling_needs_an_odd_number_of_whole_tiles():
    assert Tiling(2500, 500).n == 5
    for size in (2000, 2400, 1250):
        with pytest.raises(ValueError):
            Tiling(size, 500)


def test_tile_edges_lie_a_half_tile_from_the_origin():
    assert TILING.bounds(1, 1) == [-250, -250, 250, 250]
    assert TILING.bounds(0, 0) == [-750, -750, -250, -250]
    assert TILING.local_box(0, 0) == (-750, 250, -250, 750)         # y is north: the north-west tile has the large y


def test_a_building_belongs_to_the_tile_of_its_representative_point():
    # a long building that reaches from the centre tile into the east tile: its point lies in the east tile
    long_house = Building(fid=1, osm="way/1", poly=box(200, -5, 400, 5), height_m=9.0)
    a = house(2, -249.9, 0)            # just inside the centre tile
    b = house(3, -250.1, 0)            # just inside the west tile
    c = house(4, 0, 100)               # north of the origin: row 0 is the north edge, so this is the middle row
    edge = Building(fid=5, osm="way/5", poly=box(240, -5, 260, 5), height_m=9.0)     # point at x = 250: the east tile
    out = Building(fid=6, osm="way/6", poly=box(740, -5, 760, 5), height_m=9.0)
    counts = assign_tiles([long_house, a, b, c, edge, out], TILING)
    centre_x = long_house.poly.representative_point().x
    assert long_house.tile == ("2_1" if centre_x >= 250 else "1_1")
    assert (a.tile, b.tile, c.tile) == ("1_1", "0_1", "1_1")
    assert edge.tile == "2_1" and out.tile == "2_1"
    assert sum(counts.values()) == 6


def test_a_point_on_a_border_goes_to_the_east_or_south_tile_and_a_point_outside_to_the_edge_tile():
    assert TILING.index(250.0, 0.0) == (2, 1)
    assert TILING.index(0.0, 250.0) == (1, 1)          # 250 m north is the border of the north row: the south side of it
    assert TILING.index(0.0, -250.0) == (1, 2)
    assert TILING.index(-9999, 9999) == (0, 0)
    assert TILING.index(9999, -9999) == (2, 2)


# ---- terrain tiles --------------------------------------------------------------------------

def test_tile_meshes_cover_the_grid_once_and_share_normals_on_the_border():
    t = make_terrain()
    all_faces, normals_by_pos = 0, {}
    for i, j in TILING.all():
        x0, y0, x1, y1 = TILING.local_box(i, j)
        v, f, c, n = t.tile_mesh(x0, y0, x1, y1, (1, 2, 3), TILING.outer_sides(i, j))
        grid_faces = 2 * 50 * 50
        all_faces += grid_faces
        assert len(n) == len(v) == len(c)
        skirt = len(f) - grid_faces
        assert skirt == 2 * 50 * len(TILING.outer_sides(i, j))           # two triangles for each skirt edge
        for p, nn in zip(v[: 51 * 51], n[: 51 * 51]):
            key = (round(p[0], 3), round(p[2], 3))
            if key in normals_by_pos:
                assert np.allclose(normals_by_pos[key], nn, atol=1e-9), "a border vertex is lit differently by two tiles"
            normals_by_pos[key] = nn
    assert all_faces == 2 * 150 * 150
    assert len(normals_by_pos) == 151 * 151                               # every grid node, shared nodes counted once


def test_outer_skirts_face_outward_and_inner_borders_have_none():
    t = make_terrain()
    v, f, _, n = t.tile_mesh(*TILING.local_box(0, 0), (9, 9, 9), TILING.outer_sides(0, 0))
    assert TILING.outer_sides(0, 0) == "NW" and TILING.outer_sides(1, 1) == ""
    sk = n[51 * 51:]
    assert {tuple(np.round(x, 6)) for x in sk} == {(0.0, 0.0, -1.0), (-1.0, 0.0, 0.0)}    # north is -z
    a, b, c = (v[f[51 * 51 * 0 + 2 * 50 * 50:, k]] for k in range(3))                      # skirt faces
    face_n = np.cross(b - a, c - a)
    face_n /= np.linalg.norm(face_n, axis=1, keepdims=True)
    vert = np.array([face_n[k] @ sk[f[2 * 50 * 50 + k, 0] - 51 * 51] for k in range(len(face_n))])
    assert (vert > 0.99).all(), "a skirt face looks inwards"


# ---- forest ---------------------------------------------------------------------------------

def test_the_forest_prototype_costs_the_stated_triangles_and_faces_outward():
    v, f, c = forest.prototype()
    assert len(f) == forest.TREE_TRIS
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    centre = tri.mean(axis=1) - np.array([0.0, 0.5, 0.0])
    assert (n[:, 1] > 0).all() and ((n * centre).sum(axis=1) > 0).all()


def test_forest_points_stay_inside_the_wood_at_a_fixed_density_and_seed():
    wood = Polygon([(0, 0), (400, 0), (400, 300), (0, 300)]).difference(box(100, 100, 150, 150))
    a = forest.scatter(wood, 14.0, seed=1, max_trees=10_000)
    b = forest.scatter(wood, 14.0, seed=1, max_trees=10_000)
    assert np.array_equal(a, b) and not np.array_equal(a, forest.scatter(wood, 14.0, seed=2, max_trees=10_000))
    import shapely
    assert shapely.contains_xy(wood, a[:, 0], a[:, 1]).all()
    assert abs(len(a) - wood.area / 14.0 ** 2) < 0.1 * wood.area / 14.0 ** 2      # one tree for each 14 x 14 m
    d = np.sqrt(((a[:, None, :] - a[None, :, :]) ** 2).sum(-1)) + np.eye(len(a)) * 1e9
    assert d.min() > 14.0 * 0.2                                                   # the jitter keeps trees apart


def test_the_forest_budget_caps_the_triangles():
    wood = box(0, 0, 1000, 1000)
    cap = 500
    pts = forest.scatter(wood, 14.0, seed=1, max_trees=cap)
    assert len(pts) == cap and len(pts) * forest.TREE_TRIS == 3000
    assert forest.MAX_TREE_TRIS == 60_000
    # the same trees survive when the cap is lifted a little: the thinning is by a fixed rank
    more = forest.scatter(wood, 14.0, seed=1, max_trees=cap + 100)
    assert {tuple(p) for p in pts} <= {tuple(p) for p in more}


def test_instancing_extension_adds_a_translation_and_a_scale_for_each_tree():
    import trimesh
    v, f, c = forest.prototype()
    mesh = trimesh.Trimesh(v, f, process=False)
    scene = trimesh.Scene()
    scene.add_geometry(mesh, node_name="forest_trees", geom_name="forest_trees")
    trans = np.arange(12, dtype=np.float32).reshape(4, 3)
    out = add_instancing(scene.export(file_type="glb"), "forest_trees", trans, np.ones((4, 3)))
    jlen, _ = struct.unpack("<I4s", out[12:20])
    gltf = json.loads(out[20:20 + jlen])
    assert "EXT_mesh_gpu_instancing" in gltf["extensionsUsed"]
    node = next(n for n in gltf["nodes"] if n.get("name") == "forest_trees")
    attrs = node["extensions"]["EXT_mesh_gpu_instancing"]["attributes"]
    assert gltf["accessors"][attrs["TRANSLATION"]]["count"] == 4 and gltf["accessors"][attrs["SCALE"]]["count"] == 4
    assert struct.unpack("<I", out[8:12])[0] == len(out)
    blen, _ = struct.unpack("<I4s", out[20 + jlen:28 + jlen])
    assert gltf["buffers"][0]["byteLength"] == blen
    bv = gltf["bufferViews"][gltf["accessors"][attrs["TRANSLATION"]]["bufferView"]]
    data = np.frombuffer(out[28 + jlen + bv["byteOffset"]: 28 + jlen + bv["byteOffset"] + bv["byteLength"]], np.float32)
    assert np.array_equal(data, trans.ravel())


def test_extrude_makes_a_closed_prism_with_outward_faces():
    ring = Polygon([(0, 0), (10, 0), (10, 6), (4, 6), (4, 3), (0, 3)])            # an L shape
    v, f, c = extrude(ring, -1.0, 8.0, (200, 200, 200), (180, 60, 40))
    n = len(ring.exterior.coords) - 1
    assert len(v) == 3 * n and len(c) == len(v)
    tri = v[f]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    centre = tri.mean(axis=1) - np.array([5.0, 3.0, 3.5])
    up = nrm[:, 2] > 1e-9
    wall = np.abs(nrm[:, 2]) < 1e-9
    assert up.sum() == n - 2 and wall.sum() == 2 * n
    # a wall faces away from the middle of the prism (the L shape is not convex: test against the edge midpoint)
    mid = tri[wall].mean(axis=1)
    inside = np.array([ring.buffer(-1e-3).contains(__import__("shapely").Point(x, y)) for x, y, _ in mid + nrm[wall] * 1e-3 / np.linalg.norm(nrm[wall], axis=1, keepdims=True)])
    assert not inside.any(), "a wall faces into the prism"
    assert abs(sum(np.linalg.norm(x) / 2 for x in nrm[up]) - ring.area) < 1e-6


# ---- tiles, ids and the overview --------------------------------------------------------------

def synthetic_scene(seed=1):
    terrain = make_terrain()
    rng = np.random.default_rng(5)
    buildings = [house(k + 1, *rng.uniform(-700, 700, 2)) for k in range(60)]
    buildings += [house(61, 249.0, 0.0, w=30), house(62, 0.0, -249.0, d=30)]       # reach over a tile border
    road = box(-740, -4, 740, 4)
    wood = box(300, 300, 700, 700)
    surfaces = [("roads", "road", road, 0.10), ("forest", "forest", wood, 0.05)]
    pts = forest.scatter(wood, 14.0, seed)
    return terrain, buildings, surfaces, pts


def test_every_building_is_in_exactly_one_tile_and_keeps_its_id_in_the_overview(tmp_path):
    terrain, buildings, surfaces, pts = synthetic_scene()
    tiles, bases = build_tiles(buildings, terrain, surfaces, [], pts, 1, TILING)
    cover = {"forest": surfaces[1][2]}
    overview, stats = build_overview(buildings, terrain, TILING, cover, 1)
    seen = {}
    for (i, j), t in tiles.items():
        for name in ("walls", "roofs"):
            if name in t["layers"]:
                for fid in np.unique(t["layers"][name][3]):
                    seen.setdefault(int(fid), set()).add(TILING.id(i, j))
    assert set(seen) == {b.fid for b in buildings}
    assert all(len(v) == 1 for v in seen.values())
    assert {b.fid: {b.tile} for b in buildings} == seen
    ov = set()
    for name, (v, f, c, fid) in overview["layers"].items():
        if name.startswith("ov_"):
            tile = name[3:]
            ids = {int(x) for x in np.unique(fid)}
            assert all(next(b for b in buildings if b.fid == k).tile == tile for k in ids)
            ov |= ids
    assert ov == {b.fid for b in buildings}                        # all are large enough for the overview
    assert set(bases) == set(seen)


def test_a_tiled_scene_has_the_same_faces_for_each_building_as_an_untiled_one():
    """The fids are set before the tiling here, so this cannot show that fids are stable: it checks that the walls
    of each building are the same with and without tiles. Fid stability is `test_building_ids_do_not_depend_on_the_tiling`."""
    terrain, buildings, surfaces, pts = synthetic_scene()
    flat_layers, _ = build_scene([Building(**{**b.__dict__, "tile": None}) for b in buildings], terrain,
                                 [s for s in surfaces if s[0] != "forest"], [], 1)
    tiles, _ = build_tiles(buildings, terrain, surfaces, [], pts, 1, TILING)
    untiled = {int(x) for x in np.unique(flat_layers["walls"][3])}
    tiled = set()
    for t in tiles.values():
        if "walls" in t["layers"]:
            tiled |= {int(x) for x in np.unique(t["layers"]["walls"][3])}
    assert tiled == untiled
    # every building has the same number of wall vertices whatever the tiling
    per_tile = {}
    for t in tiles.values():
        if "walls" in t["layers"]:
            ids, counts = np.unique(t["layers"]["walls"][3], return_counts=True)
            per_tile.update({int(k): int(c) for k, c in zip(ids, counts)})
    ids, counts = np.unique(flat_layers["walls"][3], return_counts=True)
    assert per_tile == {int(k): int(c) for k, c in zip(ids, counts)}


def test_forest_trees_are_instanced_in_the_tile_that_holds_them_and_stay_within_the_budget():
    terrain, buildings, surfaces, pts = synthetic_scene()
    tiles, _ = build_tiles(buildings, terrain, surfaces, [], pts, 1, TILING)
    total = 0
    for (i, j), t in tiles.items():
        inst = t["instances"].get("forest_trees")
        if inst is None:
            continue
        trans = inst[3]
        x0, z0, x1, z1 = TILING.bounds(i, j)
        assert ((trans[:, 0] >= x0) & (trans[:, 0] < x1) & (trans[:, 2] >= z0) & (trans[:, 2] < z1)).all()
        total += len(trans)
    assert total == len(pts) and total * forest.TREE_TRIS <= forest.MAX_TREE_TRIS
    assert "forest" in tiles[(2, 0)]["layers"] and "forest" not in tiles[(0, 2)]["layers"]     # the wood lies north-east


def test_a_tiled_release_writes_files_that_match_the_manifest(tmp_path):
    terrain, buildings, surfaces, pts = synthetic_scene()
    tiles, _ = build_tiles(buildings, terrain, surfaces, [], pts, 1, TILING)
    overview, _ = build_overview(buildings, terrain, TILING, {}, 1)
    town = {"id": "synth", "name": "Synthetic", "size_m": 1500, "buffer_m": 0, "home_camera": {"bearing": 30, "tilt": 50, "zoom": 1.0}}
    origin = {"lon": 25.0, "lat": 45.0, "east": 0, "north": 0, "elevation": 600}
    m = write_tiled_release(tmp_path, town, TILING, origin, overview, tiles, buildings, [], built="2026-01-01T00:00:00Z")
    assert m["schema"] == 2 and m["tiles"]["tile_m"] == 500 and m["tiles"]["grid"] == [3, 3] and len(m["tiles"]["list"]) == 9
    for ref in [m["files"]["overview"], m["files"]["buildings"], *m["tiles"]["list"]]:
        data = (tmp_path / ref["path"]).read_bytes()
        assert len(data) == ref["bytes"]
        assert hashlib.sha256(data).hexdigest() == ref["sha256"], ref["path"]
        if "gzip_bytes" in ref:
            assert len(gzip.compress(data, 6)) == ref["gzip_bytes"]
    table = json.loads((tmp_path / "buildings.json").read_text())["buildings"]
    assert {k: v["tile"] for k, v in table.items()} == {str(b.fid): b.tile for b in buildings}
    assert sum(t["buildings"] for t in m["tiles"]["list"]) == len(buildings)
    first = m["tiles"]["list"][0]
    assert first["bounds"] == TILING.bounds(first["i"], first["j"])


# ---- the wide Brasov build ------------------------------------------------------------------

SOURCES = Path("/Volumes/geana/NAS-devbox/3d-cities/sources/SOURCES.json")
needs_sources = pytest.mark.skipif(not SOURCES.exists(), reason="pinned sources are not on this machine")


@needs_sources
def test_wide_brasov_is_tiled_stable_and_within_the_forest_budget(tmp_path):
    from pipeline.build import build_town
    a, b = tmp_path / "a", tmp_path / "b"
    ma = build_town(REPO / "towns/brasov/town.yaml", a)
    from pipeline.build import LAST_T7
    t7 = dict(LAST_T7)
    assert t7["share"] >= 0.98, f"T7: {t7['over_3m']} of {t7['detailed']} buildings are buried over 3 m (limit 2 %)"     # M3
    build_town(REPO / "towns/brasov/town.yaml", b)
    assert ma["schema"] == 2 and len(ma["tiles"]["list"]) == 25
    for ref in [ma["files"]["overview"], ma["files"]["buildings"], *ma["tiles"]["list"]]:
        assert (a / ref["path"]).read_bytes() == (b / ref["path"]).read_bytes(), ref["path"]
    trees = sum(t["tree_instances"] for t in ma["tiles"]["list"])
    assert 0 < trees * forest.TREE_TRIS <= forest.MAX_TREE_TRIS
    table = json.loads((a / "buildings.json").read_text())["buildings"]
    assert all(r["tile"] for r in table.values())
    assert sum(t["buildings"] for t in ma["tiles"]["list"]) == len(table)
    # one OSM way is not listed as context and as building: a tiled scene has no context at all
    assert {r["kind"] for r in table.values()} <= {"building", "landmark"}
    centre = next(t for t in ma["tiles"]["list"] if t["id"] == "2_2")
    first = ma["files"]["overview"]["gzip_bytes"] + len(gzip.compress((a / "buildings.json").read_bytes(), 6)) + centre["gzip_bytes"]
    assert first <= 3 * 1024 * 1024, "first view: overview, buildings.json and the centre tile"
    assert sum(t["gzip_bytes"] for t in ma["tiles"]["list"]) + ma["files"]["overview"]["gzip_bytes"] <= 12 * 1024 * 1024
    # the central tile of the wide scene holds the landmarks
    names = {r["name"] for r in table.values() if r["kind"] == "landmark"}
    assert {"Casa Sfatului", "Biserica Neagră", "Turnul Alb", "Turnul Negru", "Poarta Ecaterinei",
            "Bastionul Țesătorilor", "Biserica Sfântul Nicolae", "Poarta Șchei"} == names
    tiles = {t["id"]: t["bounds"] for t in ma["tiles"]["list"]}
    for r in table.values():
        if r["kind"] == "landmark":        # a landmark belongs to the tile of its point (bounds are x, z)
            x0, z0, x1, z1 = tiles[r["tile"]]
            assert x0 <= r["centroid"][0] < x1 and z0 <= r["centroid"][1] < z1, r["name"]
    assert {r["tile"] for r in table.values() if r["name"] in ("Casa Sfatului", "Biserica Neagră")} == {"2_2"}


@needs_sources
def test_building_ids_do_not_depend_on_the_tiling(tmp_path):
    """The same town in 25 tiles and in one tile: the same ids, OSM references, heights and points."""
    from pipeline.build import build_town
    import shutil
    wide = REPO / "towns/brasov/town.yaml"
    tiled = build_town(wide, tmp_path / "tiled")
    one_yaml = tmp_path / "town" / "town.yaml"
    one_yaml.parent.mkdir()
    one_yaml.write_text(wide.read_text().replace("tile_m: 500", "tile_m: 2500"))
    shutil.copytree(REPO / "towns/brasov/overrides", one_yaml.parent / "overrides")
    one = build_town(one_yaml, tmp_path / "one")
    assert tiled["stats"]["buildings"] == one["stats"]["buildings"] and len(one["tiles"]["list"]) == 1
    a = json.loads((tmp_path / "tiled/buildings.json").read_text())["buildings"]
    b = json.loads((tmp_path / "one/buildings.json").read_text())["buildings"]
    key = lambda r: (r["osm"], r["height_m"], r["eave_m"], r["roof_shape"], r["centroid"])
    assert {k: key(r) for k, r in a.items()} == {k: key(r) for k, r in b.items()}
    assert {r["tile"] for r in b.values()} == {"0_0"} and len({r["tile"] for r in a.values()}) > 10
