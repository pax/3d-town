"""Brief 160, contract v2.72: `layers-extra` reads a release and point layers in the GISint format."""
import hashlib
import json
import logging

import numpy as np
import pytest
from pyproj import Transformer

from pipeline.fixture import build_fixture, build_tiled_fixture
from pipeline.layers_extra import MeshTerrain, read_release, run


@pytest.fixture(scope="module", params=[build_fixture, build_tiled_fixture], ids=["one-file", "tiled"])
def release(request, tmp_path_factory):
    out = tmp_path_factory.mktemp("release")
    request.param(out)
    return out


def _source(root, release, meta_extra=None, layer="pins"):
    """A GISint folder with one point layer: a point on the first building (with the LMI code `X-1`) and a point outside the box."""
    manifest, buildings, _, centroids = read_release(release)
    o = manifest["origin"]
    fwd = Transformer.from_crs(4326, o["crs"], always_xy=True)
    back = Transformer.from_crs(o["crs"], 4326, always_xy=True)
    e0, n0 = fwd.transform(o["lon"], o["lat"])
    b = max(buildings, key=lambda b: b.poly.area)
    x, y = centroids[b.fid]
    features = [{"type": "Feature", "id": i, "geometry": {"type": "Point", "coordinates": list(back.transform(e0 + px, n0 + py))},
                 "properties": {"title": i, "kind": "k", "coord_quality": "approx", **extra}}
                for i, px, py, extra in [("on", x, y, {}), ("code", 0.0, 0.0, {"lmi": "X-1"}), ("far", 90_000.0, 0.0, {})]]
    meta = {"id": layer, "title": "Puncte", "bbox": [20.0, 40.0, 30.0, 50.0], "licence": "CC0 1.0", "credit": "nimeni", **(meta_extra or {})}
    root.mkdir(parents=True, exist_ok=True)
    (root / "p.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    (root / "p.meta.json").write_text(json.dumps(meta))
    digest = hashlib.sha256((root / "p.geojson").read_bytes()).hexdigest()
    (root / "index.json").write_text(json.dumps({"layers": [{"id": layer, "extent": "ro", "file": "p.geojson", "meta": "p.meta.json", "sha256": digest}]}))
    return b, (x, y), digest


def test_the_file_joins_the_release_and_two_runs_give_the_same_bytes(release, tmp_path):
    b, (x, y), digest = _source(tmp_path / "in", release)
    path = run(release, tmp_path / "in", ["pins"], "lan", tmp_path / "a")
    manifest, _, terrain, _ = read_release(release)
    assert path == tmp_path / "a" / "extra" / "lan" / f"{manifest['id']}.json"
    assert path.read_bytes() == run(release, tmp_path / "in", ["pins"], "lan", tmp_path / "b").read_bytes()
    got = json.loads(path.read_text(encoding="utf-8"))
    assert (got["schema"], got["town"], got["built"]) == (1, manifest["id"], manifest["built"])
    assert {"name": "p.geojson", "sha256": digest} in got["inputs"] and len(got["inputs"]) == 2
    features = {f["id"]: f for f in got["layers"][0]["features"]}
    assert "far" not in features
    on = features["on"]
    assert (on["fid"], on["join"], on["xz"]) == (b.fid, "within", [round(x, 2), round(-y, 2)])
    assert on["y"] == pytest.approx(float(terrain.height(x, y)) + b.height_m, abs=0.01)


def test_an_lmi_code_joins_the_building_that_the_lmi_layer_of_the_release_joins(release, tmp_path):
    copy = tmp_path / "release"
    import shutil
    shutil.copytree(release, copy)
    manifest = json.loads((copy / "manifest.json").read_text(encoding="utf-8"))
    b, _, _ = _source(tmp_path / "in", release)
    (copy / "layers.json").write_text(json.dumps({"schema": 1, "layers": [{"id": "lmi", "features": [{"lmi": "X-1", "fid": b.fid, "join": "osm"}]}]}))
    manifest["files"]["layers"] = {"path": "layers.json"}
    (copy / "manifest.json").write_text(json.dumps(manifest))
    got = json.loads(run(copy, tmp_path / "in", ["pins"], "lan", tmp_path / "out").read_text(encoding="utf-8"))
    code = next(f for f in got["layers"][0]["features"] if f["id"] == "code")
    assert (code["fid"], code["join"]) == (b.fid, "lmi")


@pytest.mark.parametrize("missing", ["licence", "credit"])
def test_a_layer_without_licence_or_credit_stops_the_command(release, tmp_path, missing):
    _source(tmp_path / "in", release, {missing: ""})
    with pytest.raises(RuntimeError, match=missing):
        run(release, tmp_path / "in", ["pins"], "lan", tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_a_missing_approval_gives_a_warning(release, tmp_path, caplog):
    _source(tmp_path / "in", release, {"licence": "none stated"})
    with caplog.at_level(logging.WARNING, logger="pipeline"):
        run(release, tmp_path / "in", ["pins"], "lan", tmp_path / "out")
    assert "approval" in caplog.text


def test_mesh_terrain_reads_the_height_in_a_triangle_and_ignores_the_skirt():
    positions = np.array([[0, 0, 0], [10, 1, 0], [0, 2, -10], [0, -10, 0]], float)      # y up, z = -north
    t = MeshTerrain([(positions, np.array([[0, 1, 2], [0, 1, 3]]))])                    # the second is vertical
    assert float(t.height(2.0, 3.0)) == pytest.approx(0.2 + 0.6)
    assert t.cell == 10.0
