"""Ready meshes as landmarks (docs/specs/mesh-landmarks.md)."""
import numpy as np
import pytest
from shapely.geometry import box

from pipeline.landmarks import LandmarkError
from pipeline.meshes import add_meshes, load_meshes, patch_relief, write_mesh
from pipeline.scene import Building

TRI = np.array([[[0, 0, 0], [4, 0, 0], [0, 0, 6.0]]])
PARTS = {"wall": [(TRI, "#ff8000")], "sign_letters": [(TRI + 1, "#ffffff")]}
HULL = [(-10, -10), (10, -10), (10, 10), (-10, 10)]


@pytest.fixture
def town(tmp_path):
    z = np.full((9, 9), 50.0)
    z[:, :3] = np.nan
    write_mesh(tmp_path / "m.npz", PARTS, HULL, (-20, -20, 5, z))
    (tmp_path / "meshes.yaml").write_text("m: {name: M, mesh: m.npz, osm: way/9, east: 1020, north: 2000, elevation_m: 100, height_m: 6, replaces: [way/1], unlit: [sign_]}\n")
    return tmp_path


def _b(fid, osm, x):
    return Building(fid=fid, osm=osm, poly=box(x - 1, -1, x + 1, 1), kind="building")


def test_two_writes_give_the_same_bytes(town):
    write_mesh(town / "n.npz", PARTS, HULL, (-20, -20, 5, np.where(np.arange(9) < 3, np.nan, np.full((9, 9), 50.0))))
    assert (town / "m.npz").read_bytes() == (town / "n.npz").read_bytes()


def test_the_mesh_replaces_the_buildings_of_the_site(town):
    m = load_meshes(town / "meshes.yaml", 1000, 2000, box(-100, -100, 100, 100))
    out = add_meshes(m, [_b(1, "way/3", 80), _b(2, "way/1", 45), _b(3, "way/2", 21)], 90.0)
    assert [(b.fid, b.osm) for b in out] == [(1, "way/3"), (2, "way/9")]
    model = out[1].model
    v = model.arrays(unlit=False)[0]
    assert v.min(0).tolist() == [20, 10, 0] and v.max(0).tolist() == [24, 16, 0]      # x east, y up above the origin of the town, z south
    assert model.has_unlit and model.arrays(unlit=False)[2][0].tolist() == [255, 128, 0]
    model.overview_skip = (1e6, 1e6)
    assert model.arrays(overview=True) is None and model.arrays() is not None
    with pytest.raises(LandmarkError):
        add_meshes(m, [_b(1, "way/3", 80)], 90.0)


def test_relief_sets_only_the_known_nodes(town):
    m = load_meshes(town / "meshes.yaml", 1000, 2000)
    elev = np.full((21, 21), 7.0)
    new = patch_relief(m, elev, 100, 100, 10)
    assert (elev == 7).all() and new[10, 12] == 150 and new[10, 10] == 7 and new[0, 0] == 7
    assert (new == 150).sum() == 2 * 4            # x = 10 and x = 20 (local 20 and 30 minus the unknown columns), four rows


def test_outside_or_missing(town, tmp_path):
    assert load_meshes(town / "meshes.yaml", 1000, 2000, box(-15, -15, 15, 15)) == []
    assert load_meshes(tmp_path / "none.yaml", 0, 0) == []


def test_the_overview_can_have_its_own_lighter_parts(town):
    write_mesh(town / "m.npz", PARTS, HULL, overview={"wall": [(TRI * 2, "#102030")]})
    model = add_meshes(load_meshes(town / "meshes.yaml", 1000, 2000), [_b(2, "way/1", 45)], 90.0)[0].model
    near, far = model.arrays(unlit=False), model.arrays(unlit=False, overview=True)
    assert near[0].max(0).tolist() == [24, 16, 0] and far[0].max(0).tolist() == [28, 22, 0] and far[2][0].tolist() == [16, 32, 48]
    assert model.arrays(unlit=True, overview=True) is None
