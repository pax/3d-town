"""The friends layer, step 1 (brief 108): refusals, clip, drape, a self-crossing line, counts by type, and the deploy guard.
Synthetic data only; no build, no network."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from pipeline import friends
from tests.test_tracks import BACK, E0, FWD, HALF, N0, REPO, terrain


def geojson(path, lines, kinds, area="bucegi", audience="friends"):
    feats = [{"type": "Feature", "properties": {"kinds": k, "activities": sum(k.values())},
              "geometry": {"type": "LineString", "coordinates": [list(BACK.transform(E0 + x, N0 + y)) for x, y in line]}}
             for line, k in zip(lines, kinds)]
    head = {"type": "FeatureCollection", "private": True, "parameters": {"area": area}, "features": feats}
    if audience:
        head["audience"] = audience
    path.write_text(json.dumps(head), encoding="utf-8")
    return path


def build(tmp_path, lines, kinds):
    f = friends.read_segments(geojson(tmp_path / "s.geojson", lines, kinds), "bucegi")
    return friends.build_segments(f, FWD, E0, N0, HALF, terrain())


def test_refuses_a_file_that_is_not_for_friends(tmp_path):
    for audience in (None, "public"):
        p = geojson(tmp_path / "a.geojson", [[(0, 0), (50, 0)]], [{"run": 2}], audience=audience)
        with pytest.raises(ValueError, match="audience"):
            friends.read_segments(p, "bucegi")


def test_refuses_another_area_scene_and_a_repo_output(tmp_path):
    p = geojson(tmp_path / "a.geojson", [[(0, 0), (50, 0)]], [{"run": 2}])
    with pytest.raises(ValueError, match="for the area"):
        friends.read_segments(p, "mamaia")
    with pytest.raises(ValueError, match="not a scene"):
        friends.run(REPO / "towns/brasov/town.yaml", [p], tmp_path / "out")
    with pytest.raises(ValueError, match="git repository"):
        friends.run(REPO / "towns/bucegi/town.yaml", [p], REPO / "pipeline/out/friends")


def test_clip_and_drape(tmp_path):
    c = build(tmp_path, [[(-900, 100), (900, 100)], [(600, 600), (700, 700)]], [{"ride": 2}, {"ride": 3}])
    assert c["schema"] == 1 and len(c["segments"]) == 1      # the second line lies outside
    xyz = np.array(c["segments"][0]["xyz"]).reshape(-1, 3)
    assert xyz[0, 0] == pytest.approx(-HALF, abs=0.2) and xyz[-1, 0] == pytest.approx(HALF, abs=0.2)
    assert np.allclose(xyz[:, 2], -100, atol=0.2)              # scene z = -north
    assert np.allclose(xyz[:, 1], 0.1 * 100 + 0.05 * xyz[:, 0], atol=0.2)      # height above the origin on the synthetic terrain


def test_a_line_that_leaves_and_returns_gives_two_pieces():
    out = friends.clip_line(np.array([(0.0, 0.0), (20.0, 0.0), (0.0, 5.0)]), 10.0, 10.0)
    assert len(out) == 2 and out[0][-1][0] == 10 and out[1][0][0] == 10


def test_a_self_crossing_line_stays_one_piece(tmp_path):
    loop = [(-100, -100), (100, 100), (100, -100), (-100, 100)]
    c = build(tmp_path, [loop], [{"hike": 2}])
    assert len(c["segments"]) == 1


def test_counts_by_type(tmp_path):
    c = build(tmp_path, [[(0, 0), (100, 0)]], [{"run": 3, "ride": 5, "water": 1, "other": 1}])
    assert c["segments"][0]["n"] == {"run": 3, "ride": 5, "other": 2}
    assert set(c["segments"][0]) == {"n", "xyz"}


def test_run_writes_a_private_file_from_two_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(friends, "load_terrain_of", lambda *a: (FWD, E0, N0, HALF, terrain()))
    a = geojson(tmp_path / "a.geojson", [[(0, 0), (100, 0)]], [{"run": 2}])
    b = geojson(tmp_path / "b.geojson", [[(0, 50), (100, 50)]], [{"ski": 4}])
    out = friends.run(REPO / "towns/bucegi/town.yaml", [a, b], tmp_path / "plain")
    content = json.loads(out.read_text())
    assert out.name == "bucegi.json" and out.stat().st_mode & 0o777 == 0o600
    assert sorted(k for s in content["segments"] for k in s["n"]) == ["run", "ski"]


def deploy(tmp_path, *flags):
    """A dry run of deploy.sh with a local target and a synthetic town and friends folder."""
    towns = tmp_path / "towns"
    shutil.copytree(REPO / "viewer/public/towns/fixture", towns / "demo")
    (towns / "index.json").write_text('[{"id":"demo","name":"Demo"}]')
    env = {**os.environ, "TOWN3D_DEPLOY_ENV": "/dev/null", "TOWN3D_DEPLOY_TARGET": str(tmp_path / "host") + "/",
           "TOWN3D_TOWNS_DIR": str(towns), "TOWN3D_FRIENDS_DIR": str(tmp_path / "friends")}
    return subprocess.run(["bash", str(REPO / "scripts/deploy.sh"), "--towns-only", "--towns", "demo", *flags],
                          env=env, capture_output=True, text=True)


def test_deploy_sends_friends_only_with_the_flag(tmp_path):
    f = tmp_path / "friends"
    f.mkdir()
    (f / "bucegi.bin").write_bytes(b"F3DT\x01" + bytes(40))
    r = deploy(tmp_path, "--go")
    assert r.returncode == 0, r.stderr
    assert not (tmp_path / "host/friends").exists()


@pytest.mark.parametrize("name,data", [("bucegi.json", b"{}"), ("brasov.bin", b"F3DT\x01"), ("bucegi.bin", b'{"schema":1}')])
def test_deploy_refuses_a_wrong_file(tmp_path, name, data):
    f = tmp_path / "friends"
    f.mkdir()
    (f / name).write_bytes(data)
    r = deploy(tmp_path, "--friends", "--go")
    assert r.returncode != 0 and "CHECK FAILED" in r.stderr
    assert not (tmp_path / "host/friends").exists()


def test_the_three_lists_of_scenes_are_equal():
    pack = (REPO / "viewer/scripts/friends-pack.mjs").read_text()
    deploy_sh = (REPO / "scripts/deploy.sh").read_text()
    js = re.findall(r"'([a-z-]+)'", re.search(r"SCENES = \[(.*?)\]", pack).group(1))
    sh = re.findall(r"([a-z-]+)\.bin", re.search(r"^ +(brasov-mtb\.bin\|.*)\) ;;$", deploy_sh, re.M).group(1))
    assert js == sh == list(friends.SCENES)
    assert {"bucegi", "bucegi-sud", "bucegi-nord"} <= set(js) and "brasov" not in js


@pytest.mark.parametrize("scene", ["bucegi-sud", "bucegi-nord"])
def test_the_halves_of_the_wide_bucegi_run_and_deploy(tmp_path, monkeypatch, scene):
    monkeypatch.setattr(friends, "load_terrain_of", lambda *a: (FWD, E0, N0, HALF, terrain()))
    a = geojson(tmp_path / "a.geojson", [[(0.0, 0.0), (50.0, 0.0)]], [{"run": 2}], area=scene)
    assert friends.run(REPO / f"towns/{scene}/town.yaml", [a], tmp_path / "plain").name == f"{scene}.json"
    f = tmp_path / "friends"
    f.mkdir()
    (f / f"{scene}.bin").write_bytes(b"F3DT\x01" + bytes(40))
    r = deploy(tmp_path, "--friends", "--go")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / f"host/friends/{scene}.bin").exists()


def test_deploy_with_the_flag_sends_the_bin_files(tmp_path):
    f = tmp_path / "friends"
    f.mkdir()
    (f / "bucegi.bin").write_bytes(b"F3DT\x01" + bytes(40))
    r = deploy(tmp_path, "--friends", "--go")
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in (tmp_path / "host/friends").iterdir()) == ["bucegi.bin"]
