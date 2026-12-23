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
    assert v[:, 1].min() == pytest.approx(0.0)          # L9: the trunk starts at the ground point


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


def test_views_and_thumb_camera_reach_the_manifest_and_change_no_glb(tmp_path):
    """Brief 72, contract v2.24: the two keys are copied; without them the manifest has neither key and the bytes are the same."""
    terrain, buildings, surfaces, pts = synthetic_scene()
    tiles, _ = build_tiles(buildings, terrain, surfaces, [], pts, 1, TILING)
    overview, _ = build_overview(buildings, terrain, TILING, {}, 1)
    town = {"id": "synth", "name": "Synthetic", "size_m": 1500, "buffer_m": 0, "home_camera": {"bearing": 30, "tilt": 50, "zoom": 1.0}}
    origin = {"lon": 25.0, "lat": 45.0, "east": 0, "north": 0, "elevation": 600}
    a, b = tmp_path / "a", tmp_path / "b"
    ma = write_tiled_release(a, town, TILING, origin, overview, tiles, buildings, [], built="2026-01-01T00:00:00Z")
    extra = {"views": [{"id": "v", "name": "Vedere", "bearing": 0, "tilt": 40, "zoom": 2.0, "cx": -10, "cz": 5}], "thumb_camera": {"bearing": 10, "tilt": 45, "zoom": 1.5}}
    mb = write_tiled_release(b, {**town, **extra}, TILING, origin, overview, tiles, buildings, [], built="2026-01-01T00:00:00Z")
    assert "views" not in ma and "thumb_camera" not in ma
    assert mb["views"] == extra["views"] and mb["thumb_camera"] == extra["thumb_camera"]
    assert {k: v for k, v in mb.items() if k not in extra} == ma
    for f in ["overview.glb", "buildings.json", *[t["path"] for t in ma["tiles"]["list"]]]:
        assert (a / f).read_bytes() == (b / f).read_bytes(), f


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
            "Bastionul Țesătorilor", "Biserica Sfântul Nicolae", "Poarta Șchei", "Litere BRAȘOV pe Tâmpa",
            "Biserica Romano-Catolică Sfinții Petru și Pavel", "Biserica Adormirea Maicii Domnului",
                "Casa parohială (turnul bisericii din Piața Sfatului)", "Restaurantul Panoramic, telecabina și releul Tâmpa",
            "Cetățuia Brașovului"} == names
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


# ---- brief 16: walls, colours, inner skirts, anchors, overview roads ---------------------------------------------

def flat_terrain(half=750.0):
    n = int(2 * half / 10)
    return Terrain(half, 10.0, np.full((n + 1, n + 1), 600.0), 600.0)


def face_normals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return n / np.linalg.norm(n, axis=1, keepdims=True)


def test_a_town_wall_is_a_ribbon_with_outward_faces_and_a_flat_top():
    from shapely import LineString
    from pipeline import walls
    line = LineString([(0, 0), (60, 0)])                      # runs east, north is to its left
    v, f, c = walls.wall_mesh([line], flat_terrain(), 7.0, 2.0, (170, 160, 150))
    n = face_normals(v, f)
    assert len(c) == len(v) and (v[:, 1].max() == pytest.approx(7.0))
    top = n[:, 1] > 0.99
    assert top.any() and np.allclose(v[f[top]][..., 1], 7.0)
    north = (n[:, 2] < -0.99)                                 # left side faces north = -z in the scene
    south = (n[:, 2] > 0.99)
    assert np.allclose(v[f[north]][..., 2], -1.0) and np.allclose(v[f[south]][..., 2], 1.0)
    assert (n[:, 0] > 0.99).any() and (n[:, 0] < -0.99).any()  # end caps at both true ends
    assert v[:, 1].min() == pytest.approx(-walls.SINK_M)


def test_a_wall_follows_the_ground_and_a_cut_end_stays_open():
    from shapely import LineString
    from pipeline import walls
    t = make_terrain()
    line = LineString([(-100, 0), (100, 0)])
    v, f, _ = walls.wall_mesh([line], t, 6.0, 1.5, (1, 2, 3))
    top = face_normals(v, f)[:, 1] > 0.99
    xs, ys = v[f[top]][..., 0].ravel(), v[f[top]][..., 1].ravel()
    assert np.allclose(ys, t.height(xs, np.zeros_like(xs)) + 6.0, atol=0.05)       # top = ground of the centre line + 6 m
    cut = LineString([(-50, 0), (50, 0)])
    v2, f2, _ = walls.wall_mesh([cut], t, 6.0, 1.5, (1, 2, 3), caps_of=[line])      # both ends are cuts of a longer line
    assert not (np.abs(face_normals(v2, f2)[:, 0]) > 0.99).any()


def test_wall_lines_skip_stretches_inside_buildings():
    from shapely import LineString
    from pipeline import walls
    out = walls.wall_lines([("way/1", {}, LineString([(0, 0), (100, 0)]))], box(-10, -10, 200, 10), box(40, -5, 60, 5))
    assert sorted(round(p.length) for p in out) == [40, 40]


def test_a_thin_closed_ring_becomes_one_wall_along_its_middle():
    from shapely import LineString
    from pipeline import walls
    ring = LineString([(0, -1), (100, -1), (100, 1), (0, 1), (0, -1)])        # a wall mapped as two lines and two caps, 2 m wide
    mid = walls.centreline(ring)
    assert mid.length == pytest.approx(100, abs=1.0)
    assert np.allclose(np.asarray(mid.coords)[:, 1], 0.0, atol=0.01)
    wide = LineString([(0, 0), (100, 0), (100, 30), (0, 30), (0, 0)])         # a fortress outline stays as it is
    assert walls.centreline(wide).equals(wide)
    assert walls.centreline(LineString([(0, 0), (50, 0)])).length == 50      # an open line stays as it is


def test_the_walls_have_one_mesh_for_each_pair_of_height_and_thickness():
    from shapely import LineString
    from pipeline import walls
    a, b = LineString([(0, 0), (60, 0)]), LineString([(0, 20), (60, 20)])
    two = {"rgb": (1, 2, 3), "groups": [([a], 9.0, 3.0), ([b], 4.0, 1.0)]}
    v, f, _ = walls.tile_mesh(two, flat_terrain(), box(-10, -10, 100, 30))
    assert f.max() < len(v)
    za = v[np.abs(v[:, 2]) < 2][:, 1].max()
    zb = v[np.abs(v[:, 2] + 20) < 2][:, 1].max()
    assert za == pytest.approx(9.0) and zb == pytest.approx(4.0)


def test_overview_and_tiles_carry_the_walls_and_the_main_roads_choose_by_class():
    from shapely import LineString
    terrain, buildings, surfaces, pts = synthetic_scene()
    wall = {"lines": [LineString([(-700, 100), (700, 100)])], "height_m": 7.0, "thickness_m": 2.0, "rgb": (170, 160, 150)}
    tiles, _ = build_tiles(buildings, terrain, surfaces, [], pts, 1, TILING, wall)
    with_wall = [ij for ij, t in tiles.items() if "walls_city" in t["layers"]]
    assert sorted(with_wall) == [(0, 1), (1, 1), (2, 1)]                 # y = 100 lies in the middle row
    narrow_main = box(-740, 50, 740, 53)                                   # a main road mapped 3 m wide: the width rule drops it
    ov, _ = build_overview(buildings, terrain, TILING, {}, 1, surfaces, narrow_main, wall)
    assert {n for n in ov["layers"] if n.startswith("ovw_")} == {"ovw_0_1", "ovw_1_1", "ovw_2_1"}
    assert any(n.startswith("ovs_") and len(ov["layers"][n][0]) for n in ov["layers"])
    ov2, _ = build_overview(buildings, terrain, TILING, {}, 1, [("roads", "road", box(-740, 50, 740, 53), 0.1)])
    assert sum(len(v[0]) for n, v in ov2["layers"].items() if n.startswith("ovs_")) == 0      # without the class, the width rule drops it


def test_the_pieces_of_one_outline_share_the_tile_of_its_anchor():
    """L1: way/270789191 had one piece in tile 1_2 and one in 2_2."""
    whole = box(240, -5, 260, 5)                      # the outline crosses the border x = 250
    west, east = box(240, -5, 249, 5), box(251, -5, 260, 5)
    a = Building(fid=1, osm="way/1", poly=west, anchor=whole)
    b = Building(fid=2, osm="way/1", poly=east, anchor=whole)
    c = Building(fid=3, osm="way/2", poly=west)
    assign_tiles([a, b, c], TILING)
    assert a.tile == b.tile and c.tile == "1_1"


def test_the_tile_has_a_short_skirt_on_every_inner_border_and_none_where_the_scene_ends():
    t = make_terrain()
    plain = t.tile_mesh(*TILING.local_box(1, 1), (9, 9, 9), "")
    v, f, _, n = t.tile_mesh(*TILING.local_box(1, 1), (9, 9, 9), "", inner="SENW")
    assert len(plain[1]) == 2 * 50 * 50 and len(f) == 2 * 50 * 50 + 2 * 50 * 4
    sk = v[51 * 51:]
    assert len({tuple(np.round(x, 6)) for x in n[51 * 51:]}) == 4          # one outward normal for each side
    drops = [min(abs(sk[k, 1] - e[1]) for e in v[:51 * 51] if abs(e[0] - sk[k, 0]) < 1e-6 and abs(e[2] - sk[k, 2]) < 1e-6) for k in range(0, len(sk), 7)]
    assert min(drops) < 1e-6 and 2.99 < max(drops) < 5.0                   # 3 m under the lower node of each edge quad


def test_the_roof_colours_vary_between_buildings_and_do_not_depend_on_the_tile():
    from pipeline.scene import roof_color
    cols = {roof_color(k, 1) for k in range(1, 400)}
    assert len(cols) > 200
    assert roof_color(17, 1) == roof_color(17, 1) and roof_color(17, 1) != roof_color(17, 2)
    arr = np.array([roof_color(k, 1) for k in range(1, 2000)], float)
    assert arr[:, 0].std() > 15 and arr[:, 2].std() > 10                  # a range wide enough to see
    grey = ((np.abs(arr[:, 0] - arr[:, 2]) < 25)).mean()
    assert 0.03 < grey < 0.25                                             # some grey and slate roofs, clay still the most


def test_a_flat_roof_takes_a_grey_tone_and_a_pitched_roof_keeps_its_tile_tone():
    from pipeline.scene import roof_color
    for k in range(1, 300):
        r, g, b = roof_color(k, 1, "flat")
        assert max(r, g, b) - min(r, g, b) <= 22                   # grey: no clay red on a flat top
        assert roof_color(k, 1, "skeleton") == roof_color(k, 1)    # pitched roofs are unchanged by the flat rule


def test_bare_ground_is_a_quiet_tone_that_varies_and_turns_rocky_on_steep_ground():
    from pipeline.scene import PALETTE, ground_colour
    flat = flat_terrain(200.0)
    x = np.linspace(-150, 150, 400)
    c = ground_colour(flat, x, np.zeros_like(x), 1).astype(float)
    base = np.array(PALETTE["terrain"], float)
    assert np.abs(c / base - 1).max() < 0.065 and c.std(axis=0).min() > 0.5       # varies by position, by +-6 % at most
    n = int(2 * 200 / 10)
    ax = -200 + 10.0 * np.arange(n + 1)
    steep = Terrain(200.0, 10.0, np.tile(0.7 * ax, (n + 1, 1)), 0.0)               # 35 degrees
    s = ground_colour(steep, np.array([0.0]), np.array([0.0]), 1).astype(float)[0]
    assert np.allclose(s / np.array(PALETTE["terrain_rock"], float), 1, atol=0.07)
    assert base.max() - base.min() < 30 and PALETTE["terrain"] != (178, 172, 150)  # quieter than the old beige


# ---- brief 27: unlit landmark parts in every release shape ------------------------------------------------------

def sign_landmark(fid, cx, cy, unlit=True):
    """A landmark of one lit post (1 triangle) and two letters (2 triangles); the letters go to the unlit layer when `unlit`."""
    from types import SimpleNamespace
    from pipeline.landmarks import Model
    tri = lambda x0, h: np.array([[[x0, 0, h], [x0 + 1, 0, h], [x0, 1, h + 1]]], float)
    parts = SimpleNamespace(items=[("post", tri(0, 0), (90, 90, 90)), ("L0.A.0", tri(3, 2), (244, 242, 236)), ("L0.B.0", tri(6, 2), (244, 242, 236))])
    model = Model(parts, (cx, cy, 0.0), 600.0)
    if unlit:
        model.unlit_prefix = ("L",)
    return Building(fid=fid, osm=f"way/{fid}", poly=box(cx - 4, cy - 2, cx + 8, cy + 2), kind="landmark", name="Sign", model=model)


def test_a_single_file_scene_splits_the_unlit_faces_into_their_own_layer():
    """Brief 27 (review L2): schema 1 writes `landmarks_unlit`, as a tile does, so that the viewer draws the letters without light."""
    import io
    import trimesh
    from pipeline.export import _glb
    terrain = make_terrain()
    layers, _ = build_scene([sign_landmark(7, 0.0, 0.0), sign_landmark(8, 100.0, 0.0, unlit=False)], terrain, [], [], 1)
    unlit, lit = layers["landmarks_unlit"], layers["landmarks"]
    assert len(unlit[1]) == 2 and set(unlit[3].tolist()) == {7.0}                        # the two letters of fid 7
    assert len(lit[1]) == 1 + 3 and set(lit[3].tolist()) == {7.0, 8.0}                    # the post of fid 7, and all three parts of fid 8
    assert (unlit[2][:, :3] == (244, 242, 236)).all()
    names = set(trimesh.load(io.BytesIO(_glb(layers)), file_type="glb").geometry)
    assert {"landmarks", "landmarks_unlit"} <= names
    plain, _ = build_scene([sign_landmark(9, 0.0, 0.0, unlit=False)], terrain, [], [], 1)
    assert "landmarks_unlit" not in plain and len(plain["landmarks"][1]) == 3            # no unlit part: one layer, as before


def test_tiles_and_overview_split_the_unlit_faces_and_keep_the_building_id():
    terrain = make_terrain()
    buildings = [sign_landmark(7, 0.0, 0.0), sign_landmark(8, 600.0, 0.0, unlit=False)]
    tiles, _ = build_tiles(buildings, terrain, [], [], np.zeros((0, 2)), 1, TILING)
    overview, _ = build_overview(buildings, terrain, TILING, {}, 1)
    t7, t8 = buildings[0].tile, buildings[1].tile
    assert t7 != t8
    tl7, tl8 = tiles[tuple(map(int, t7.split("_")))]["layers"], tiles[tuple(map(int, t8.split("_")))]["layers"]
    assert len(tl7["landmarks_unlit"][1]) == 2 and set(tl7["landmarks_unlit"][3].tolist()) == {7.0}
    assert len(tl7["landmarks"][1]) == 1                          # the post only
    assert "landmarks_unlit" not in tl8 and len(tl8["landmarks"][1]) == 3
    assert not any("landmarks_unlit" in t["layers"] for key, t in tiles.items() if key != tuple(map(int, t7.split("_"))))
    ov = overview["layers"]
    assert len(ov[f"ovu_{t7}"][1]) == 2 and set(ov[f"ovu_{t7}"][3].tolist()) == {7.0}
    assert len(ov[f"ovl_{t7}"][1]) == 1 and len(ov[f"ovl_{t8}"][1]) == 3
    assert f"ovu_{t8}" not in ov


def test_the_tiled_summary_lists_each_building_buried_over_three_metres(capsys):
    from pipeline.build import print_tiled_summary
    mk = lambda fid, tile, kind="building": Building(fid=fid, osm=f"way/{fid}", poly=box(0, 0, 5, 5), kind=kind, tile=tile)
    buildings = [mk(1, "2_2"), mk(2, "2_2"), mk(3, "1_2"), mk(4, "0_0", "landmark"), mk(5, "3_3")]
    bases = {1: (0.0, 1.0, 1.0), 2: (0.0, 4.5, 4.5), 3: (0.0, 6.2, 6.2), 4: (0.0, 9.0, 9.0), 5: (0.0, 3.0, 3.0)}      # (floor, burial, first-rule burial)
    manifest = {"stats": {"buildings": 5, "by_height_method": {"default": 5}, "by_roof_shape": {"flat": 5}},
                "tiles": {"tile_m": 500, "list": []},
                "files": {"overview": {"bytes": 10, "gzip_bytes": 5}, "buildings": {"bytes": 10}}}
    print_tiled_summary(manifest, buildings, bases, [], {"buildings": 5}, 1.0)
    out = capsys.readouterr().out
    lines = [l.strip() for l in out.splitlines() if l.strip().startswith("burial over 3 m")]
    assert lines == ["burial over 3 m: fid 4, OSM way/4, tile 0_0, burial 9.00 m",         # worst first; a landmark counts as a detailed building
                     "burial over 3 m: fid 3, OSM way/3, tile 1_2, burial 6.20 m",
                     "burial over 3 m: fid 2, OSM way/2, tile 2_2, burial 4.50 m"]          # 3.0 m is not over 3 m: fid 5 stays out
    assert "over 3 m: 3 of 5" in out


@needs_sources
@pytest.mark.slow
@pytest.mark.parametrize("town", ["sighisoara", "ploiesti"])
def test_two_builds_of_the_same_pinned_inputs_give_the_same_bytes(town, tmp_path):
    """Brief 27 (review L6): Sighisoara (walls, forest, landmarks) and Ploiesti (one of the five new towns, no overrides)."""
    from pipeline.build import build_town
    a, b = tmp_path / "a", tmp_path / "b"
    ma = build_town(REPO / f"towns/{town}/town.yaml", a)
    build_town(REPO / f"towns/{town}/town.yaml", b)
    files = sorted(p.relative_to(a) for p in a.rglob("*") if p.is_file() and p.name != "manifest.json")
    assert len(files) > 10 and files == sorted(p.relative_to(b) for p in b.rglob("*") if p.is_file() and p.name != "manifest.json")
    for rel in files:
        assert (a / rel).read_bytes() == (b / rel).read_bytes(), str(rel)
    assert ma["schema"] == 2


# ---- area scene (brief T02, docs/specs/trails.md) ----------------------------------------------------------

def test_the_tile_cap_thins_only_the_dense_tiles_and_ignores_the_other_tiles():
    wood = box(-700, -700, 700, 700)
    pts = forest.scatter(wood, 14.0, seed=1, max_trees=None)
    assert len(pts) > 3 * forest.TREE_TRIS * 1000 // forest.TREE_TRIS        # the uncapped scatter holds more than the release cap would
    capped = forest.cap_per_tile(pts, TILING, 1000, 1)
    owner = np.array([TILING.index(x, y) for x, y in capped])
    counts = {ij: int(((owner[:, 0] == ij[0]) & (owner[:, 1] == ij[1])).sum()) for ij in TILING.all()}
    assert max(counts.values()) == 1000 and min(counts.values()) > 0
    assert {tuple(p) for p in capped} <= {tuple(p) for p in pts}
    # a tile under the cap keeps every tree; the result does not change when another tile changes
    small = forest.cap_per_tile(pts, TILING, 10_000, 1)
    assert np.array_equal(small, pts)
    again = forest.cap_per_tile(pts, TILING, 1000, 1)
    assert np.array_equal(again, capped)
    assert forest.MAX_TILE_TREES == 6000
    assert len(forest.scatter(wood, 14.0, seed=1, max_trees=None)) == len(pts)       # no release cap with None


def test_the_manifest_has_kind_only_for_an_area_and_an_area_overview_has_no_forest_cones(tmp_path):
    terrain, buildings, surfaces, pts = synthetic_scene()
    tiles, _ = build_tiles(buildings, terrain, surfaces, [], pts, 1, TILING)
    origin = {"lon": 25.0, "lat": 45.0, "east": 0, "north": 0, "elevation": 600}
    base = {"id": "synth", "name": "Synthetic", "size_m": 1500, "buffer_m": 0, "home_camera": {"bearing": 30, "tilt": 50, "zoom": 1.0}}
    with_cones, _ = build_overview(buildings, terrain, TILING, {}, 1, surfaces, None, None, None, (), pts)
    without, _ = build_overview(buildings, terrain, TILING, {}, 1, surfaces, None, None, None, (), None)
    assert any(k.startswith("ovb_") for k in with_cones["layers"]) and not any(k.startswith("ovb_") for k in without["layers"])
    m_town = write_tiled_release(tmp_path / "t", base, TILING, origin, without, tiles, buildings, [], built="x")
    m_area = write_tiled_release(tmp_path / "a", {**base, "kind": "area", "home_camera": {**base["home_camera"], "target": [100, -200]}},
                                 TILING, origin, without, tiles, buildings, [], built="x")
    assert "kind" not in m_town and m_area["kind"] == "area" and m_area["home_camera"]["target"] == [100, -200]


def test_an_area_town_yaml_needs_tiles_and_forest_and_a_cell_that_divides_the_half_size(tmp_path):
    import yaml
    from pipeline.build import build_town
    cfg = {"id": "x", "name": "X", "centre": {"lon": 25.5, "lat": 45.5}, "size_m": 1500, "buffer_m": 0, "home_camera": {"bearing": 0, "tilt": 50, "zoom": 1}}
    for extra, msg in (({"kind": "mountain", "tile_m": 500, "forest": True}, "kind must be"),
                       ({"kind": "area"}, "kind area needs"),
                       ({"kind": "area", "tile_m": 500, "forest": True, "terrain": {"cell_m": 7}}, "cell_m")):
        p = tmp_path / "town.yaml"
        p.write_text(yaml.safe_dump({**cfg, **extra}))
        with pytest.raises(ValueError, match=msg):
            build_town(p, tmp_path / "out")


def test_an_area_overview_has_its_terrain_as_a_height_grid_and_a_town_overview_keeps_the_nodes():
    """Brief T08 part A (scene contract v2.36): no `ovt_` node in an area overview; `grid` holds the coarse heights, the bytes round-trip within half a step and are stable."""
    from pipeline.overview_grid import HEADER, pack, unpack
    terrain = make_terrain()
    town_ov, _ = build_overview([], terrain, TILING, {}, 1)
    assert sum(k.startswith("ovt_") for k in town_ov["layers"]) == 9 and "grid" not in town_ov
    ov, _ = build_overview([], terrain, TILING, {}, 1, area=True)
    assert not any(k.startswith("ovt_") for k in ov["layers"]) and not any(k.startswith("ovt_") for k in ov["normals"])
    g = ov["grid"]
    assert g["half"] == 750 and g["cell"] == 2 * terrain.cell and g["h"].shape == (terrain.n // 2 + 1,) * 2
    assert np.array_equal(g["h"], terrain.h[::2, ::2]) and g["skirt_bottom"] == pytest.approx(float(g["h"].min()) - 10.0)
    data = pack(g["h"], g["half"], g["cell"], g["skirt_bottom"])
    assert len(data) == HEADER.size + 2 * g["h"].size and data == pack(g["h"], g["half"], g["cell"], g["skirt_bottom"])
    back = unpack(data)
    assert back["n"] == g["h"].shape[0] - 1 and back["half"] == 750 and np.abs(back["h"] - g["h"]).max() <= 0.05 + 1e-6
    steep = np.array([[0.0, 9000.0], [0.0, 1.0]])       # a relief over 6.5 km does not fit 0.1 m steps: the scale doubles
    assert unpack(pack(steep, 40, 80, -10))["h"].max() == pytest.approx(9000, abs=0.2)


def test_an_area_overview_drops_streams_and_keeps_rivers_and_lakes():
    terrain = make_terrain()
    stream, river, lake = box(-700, -1.25, 700, 1.25), box(-700, 100, 700, 108), box(300, 300, 400, 400)
    surfaces = [("water", "water", shapely_union(stream, river, lake), 0.05)]
    def area_of(a):
        ov, _ = build_overview([], terrain, TILING, {}, 1, surfaces, area=a)
        return sum(len(ov["layers"][k][1]) for k in ov["layers"] if k.startswith("ovs_"))
    from pipeline.tiled import overview_surfaces
    kept = dict(overview_surfaces(surfaces, None, 6.0))["water"]
    assert not kept.intersects(box(-700, -1.25, 700, 1.25).buffer(-0.01)) and kept.contains(box(-690, 101, 690, 107)) and kept.contains(box(310, 310, 390, 390))
    assert dict(overview_surfaces(surfaces, None))["water"].intersects(stream)         # the town rule keeps the stream
    assert area_of(True) > 0 and area_of(True) < area_of(False)


def shapely_union(*g):
    import shapely
    return shapely.unary_union(g)


# ---- area overview: the land cover texture (brief T07) -----------------------------------------

def test_the_area_overview_carries_its_land_cover_as_a_texture_and_a_town_overview_does_not(tmp_path):
    import io
    import struct
    from PIL import Image
    from pipeline.export import _glb_v2
    from pipeline.scene import PALETTE
    terrain = make_terrain()
    wood, meadow, pond = box(300, 300, 700, 700), box(-600, -600, -300, -300), box(-100, 200, 100, 400)
    cover = {"forest": wood, "green": meadow, "water": pond}
    town_ov, _ = build_overview([], terrain, TILING, cover, 1)
    assert "cover" not in town_ov
    ov, _ = build_overview([], terrain, TILING, cover, 1, area=True)
    tex = ov["cover"]
    im = np.asarray(Image.open(io.BytesIO(tex["png"])))
    assert im.shape == (375, 375, 4) and tex["box"] == (-750, -750, 750, 750)          # 1500 m at 4 m for one pixel
    at = lambda x, y: im[int((750 - y) / 4), int((750 + x) / 4)]                        # local metres (y north) to a pixel
    assert tuple(at(500, 500)) == (*PALETTE["forest"], 255)                            # wooded: the forest colour and full alpha
    assert tuple(at(-450, -450)) == (*PALETTE["green"], 0)
    assert tuple(at(0, 300)) == (*PALETTE["water"], 0)
    assert at(600, -600)[3] == 0 and tuple(at(600, -600)[:3]) != PALETTE["forest"]      # bare ground: the ground colour, no wooded share
    edge = at(300, 500)
    assert 0 < edge[3] < 255                                                           # an edge is antialiased
    # the texture is a file of its own (v2.36), and the GLB has neither the `ovt_` nodes nor an image
    ov, _ = build_overview([], terrain, TILING, cover, 1, [("roads", "road", box(-700, 50, 700, 62), 0.1)], area=True)      # a GLB needs a mesh (a road wide enough for the overview)
    glb = _glb_v2(ov["layers"], ov.get("normals"))
    jlen, _ = struct.unpack("<I4s", glb[12:20])
    gltf = json.loads(glb[20:20 + jlen])
    assert not any(n["name"].startswith("ovt_") for n in gltf["nodes"]) and "images" not in gltf
    town = {"id": "synth", "name": "S", "kind": "area", "size_m": 1500, "buffer_m": 0, "home_camera": {"bearing": 0, "tilt": 50, "zoom": 1}}
    m = write_tiled_release(tmp_path, town, TILING, {"lon": 25.0, "lat": 45.0, "east": 0, "north": 0, "elevation": 600}, ov, {}, [], [], built="x")
    webp = (tmp_path / "overview-cover.webp").read_bytes()      # lossless WebP of the PNG: the same pixels, alpha 0 included
    assert webp[:4] == b"RIFF" and webp[8:12] == b"WEBP" and f"{m['files']['overview_cover']['path']}" == "overview-cover.webp"
    assert (np.asarray(Image.open(io.BytesIO(webp))) == np.asarray(Image.open(io.BytesIO(ov["cover"]["png"])))).all()
    f = m["files"]
    assert f["overview_terrain"]["path"] == "overview-terrain.bin" and f["overview_terrain"]["n"] == 75 and f["overview_cover"]["size"] == 375
    assert f["overview_terrain"]["bytes"] == (tmp_path / "overview-terrain.bin").stat().st_size and f["overview_cover"]["gzip_bytes"] > 0


def test_the_credit_of_a_ground_photo_says_that_the_pixels_are_kept_and_the_roof_credit_is_unchanged():
    from pipeline.aerial import credit_entry
    base = {"image_date": "2017-2020", "fetched": "2026-12-21", "pinned": ["x/p0_0.png#sha256:abc"]}
    roof = credit_entry({**base, "by_result": {}})
    assert "niciun pixel din imagine nu este păstrat" in roof["changes"]
    photo = credit_entry({**base, "ground_photo": {"px_m": 2.0}})
    assert "ortho.webp" in photo["changes"] and "2 m pe pixel" in photo["changes"] and "niciun pixel" not in photo["changes"]
    both = credit_entry({**base, "by_result": {}, "ground_photo": {"px_m": 2.0}})
    assert "ortho.webp" in both["changes"] and "Culorile acoperișurilor" in both["changes"]
    assert photo["licence"] == "CC BY 4.0" and photo["caveat"].startswith("setul de date")


def test_the_ground_photo_grade_meets_the_palette_and_keeps_the_order_of_tones():
    """Brief T07 part D item 4a: a bluish photo takes the palette tones on wooded and open ground; the curve is monotone."""
    from pipeline.aerial import grade_ground
    rng = np.random.default_rng(1)
    n = 64
    ref = np.zeros((n // 2, n // 2, 4), np.uint8)
    ref[..., :3] = (135, 157, 119)
    ref[:, : n // 4 + 8, :3] = (86, 120, 76)
    ref[:, : n // 4 + 8, 3] = 255
    img = np.zeros((n, n, 3), np.uint8)
    img[:, : n // 2 + 16] = (62, 80, 87)
    img[:, n // 2 + 16:] = (83, 100, 98)
    img = np.clip(img + rng.integers(-6, 7, img.shape), 0, 255).astype(np.uint8)
    out, g = grade_ground(img, ref)
    wood = out[:, : n // 2 + 16].reshape(-1, 3).mean(0)
    assert np.all(np.abs(wood - (86, 120, 76)) < 2.5), wood
    assert out[..., 1].mean() > out[..., 2].mean() * 0.9 and g["gain"] and len(g["gamma"]) == 3
    assert all(0.8 <= v <= 1.6 for v in g["gamma"])
    for k in range(3):        # a brighter pixel stays brighter: the grade does not lose detail
        a = np.argsort(img[..., k].ravel(), kind="stable")
        assert np.all(np.diff(out[..., k].ravel()[a].astype(int)) >= 0)


def test_the_ground_photo_takes_the_shift_of_the_fit_and_the_mean_shift_weights_the_trusted_fits(monkeypatch):
    """Brief T07 part D item 4b: the image meets the OSM lines. A stripe 10 m east of the centre moves 2 m west on a shift of +2 m east."""
    from io import BytesIO
    from types import SimpleNamespace
    from PIL import Image
    from pipeline import aerial
    e0 = n0 = 1000.0
    rgb = np.zeros((400, 400, 3), np.uint8)
    rgb[:, int((e0 + 10 - (e0 - 100)) / 0.5)] = 255          # window 200 m wide, 0.5 m a pixel: the stripe is the column of x = e0 + 10
    fake = SimpleNamespace(rgb=rgb, px=0.5, xmin=e0 - 100, ymax=n0 + 100, files=["x"], date="2020")
    monkeypatch.setattr(aerial, "Ortho", lambda town_id: fake)
    def column(shift):
        r = aerial.ground_photo("t", e0, n0, 64.0, px_m=2.0, quality=100, shift=shift)
        return int(np.argmax(np.asarray(Image.open(BytesIO(r["webp"])).convert("RGB"))[..., 0].sum(0))), r
    c0, r0 = column((0.0, 0.0))
    c1, r1 = column((2.0, 0.0))
    assert c0 - c1 == 1 and r1["shift_m"] == [2.0, 0.0] and r0["grade"] is None
    groups = [{"trusted": True, "dx": 2.0, "dy": -1.0, "points": 900}, {"trusted": True, "dx": -4.0, "dy": 2.0, "points": 100}, {"trusted": False, "dx": 9.0, "dy": 9.0, "points": 5000}]
    dx, dy, used = aerial.ground_shift_mean(groups)
    assert (round(dx, 2), round(dy, 2), used) == (1.4, -0.7, 2)
    assert aerial.ground_shift_mean([{"trusted": False, "dx": 1.0, "dy": 1.0, "points": 9}]) == (0.0, 0.0, 0)


# ---- area: the viewer makes the forest trees (brief T08 part B, scene contract v2.37) ---------------------------

def test_the_scatter_hash_has_the_values_that_the_viewer_checks():
    for (a, b, k, seed), want in forest.GOLDEN_HASH.items():
        assert int(forest.hash32(a, b, k, seed)) == want
    assert forest.hash32(np.array([1, 2, 3]), np.array([-1, 0, 5]), 3, 7).dtype == np.uint32


def test_the_lattice_does_not_depend_on_the_box_and_a_tile_holds_the_trees_that_stand_in_it():
    whole = forest.lattice((-300, -300, 300, 300), 14.0, 1)
    left = forest.lattice((-300, -300, 0, 300), 14.0, 1)
    right = forest.lattice((0, -300, 300, 300), 14.0, 1)
    assert len(left[0]) + len(right[0]) == len(whole[0])
    assert np.allclose(np.sort(np.concatenate([left[0][:, 0], right[0][:, 0]])), np.sort(whole[0][:, 0]))
    assert 1750 < len(whole[0]) < 1950                      # 600 m x 600 m at one tree for 14 m x 14 m: 1,837
    assert whole[2].min() >= 2.6 and whole[2].max() <= 3.8 and whole[3].min() >= 7 and whole[3].max() <= 12
    assert np.array_equal(whole[0], forest.lattice((-300, -300, 300, 300), 14.0, 1)[0]) and not np.array_equal(whole[0], forest.lattice((-300, -300, 300, 300), 14.0, 2)[0])


def test_the_reference_scatter_keeps_the_trees_on_free_ground_outside_the_cut_and_under_the_cap():
    wood, band = box(-700, -700, 700, 700), box(-30, -700, 30, 700)
    pts, size, removed = forest.scatter_lattice(wood, TILING, 14.0, 1, None, band)
    assert removed > 0 and not (np.abs(pts[:, 0]) < 30).any() and len(size) == len(pts)
    capped, _s, _r = forest.scatter_lattice(wood, TILING, 14.0, 1, 100, band)
    owner = np.array([TILING.index(x, y) for x, y in capped])
    assert max(np.sum((owner == o).all(axis=1)) for o in {tuple(o) for o in owner}) == 100


def test_an_area_release_stores_no_forest_tree_and_names_the_rule(tmp_path):
    import json
    from pipeline.fixture import build_area_fixture
    m = build_area_fixture(tmp_path)
    assert m["forest"] == {"mode": "viewer", "spacing_m": 9.0, "seed": 1, "cap_per_tile": 300}
    assert all(t["tree_instances"] == 0 for t in m["tiles"]["list"])
    for t in m["tiles"]["list"]:
        jlen, _ = struct.unpack("<I4s", (tmp_path / t["path"]).read_bytes()[12:20])
        gltf = json.loads((tmp_path / t["path"]).read_bytes()[20:20 + jlen])
        assert not any(n.get("name") == "forest_trees" for n in gltf["nodes"])
    assert m["stats"]["routes"]["trees"] > 0                # the numbers come from the reference rule: the wood lies under the piste, the band removes trees
