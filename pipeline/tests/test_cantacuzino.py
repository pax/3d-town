"""Brief 158: the mesh of Castelul Cantacuzino in the scene `bucegi-sud` (docs/specs/mesh-landmarks.md)."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import yaml
from shapely.geometry import Point, box

from pipeline.meshes import load_meshes

ROOT = Path(__file__).resolve().parents[2]
OVERRIDES = ROOT / "towns/sinaia/overrides"
E0, N0 = 535500.28, 434499.98      # origin of `bucegi-sud`


def test_the_script_writes_the_committed_file(tmp_path):
    spec = importlib.util.spec_from_file_location("cantacuzino", ROOT / "experiments/castelul-cantacuzino/build.py")
    build = importlib.util.module_from_spec(spec)
    sys.modules["cantacuzino"] = build
    spec.loader.exec_module(build)
    build.main(str(tmp_path / "out.npz"))
    with np.load(tmp_path / "out.npz") as a, np.load(OVERRIDES / "castelul-cantacuzino.npz") as b:
        assert a.files == b.files
        for k in a.files:
            np.testing.assert_array_equal(a[k], b[k])


def test_the_mesh_is_light_and_lies_in_bucegi_sud_only():
    [m] = load_meshes(OVERRIDES / "meshes.yaml", E0, N0, box(-11500, -10500, 11500, 10500))
    assert len(m["data"]["tri"]) <= 20000
    assert m["P"]["height_m"] >= m["data"]["tri"][..., 2].max() - 0.5
    assert m["site"].contains(Point(542600 - E0, 435050 - N0))
    sinaia = yaml.safe_load((ROOT / "towns/sinaia/town.yaml").read_text())
    from pyproj import Transformer
    e, n = Transformer.from_crs(4326, 3844, always_xy=True).transform(sinaia["centre"]["lon"], sinaia["centre"]["lat"])
    assert load_meshes(OVERRIDES / "meshes.yaml", e, n, box(-750, -750, 750, 750)) == []


def test_the_scene_has_the_view():
    town = yaml.safe_load((ROOT / "towns/bucegi-sud/town.yaml").read_text(encoding="utf-8"))
    view = next(v for v in town["views"] if v["id"] == "cantacuzino")
    assert abs(view["cx"] - (542604.84 - E0)) < 40 and abs(view["cz"] + (435057.5 - N0)) < 40
