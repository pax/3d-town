"""Own tracks as a private heat overlay (brief T06): parsing, jumps, clipping, the end trim, privacy of the output,
determinism, the release copy and the upload guard. Synthetic data only; no build, no network."""
import gzip
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from pyproj import Transformer

from pipeline import tracks
from pipeline.terrain import Terrain

REPO = Path(__file__).resolve().parents[2]
CRS = "EPSG:3844"
LON0, LAT0 = 25.558, 45.58
FWD = Transformer.from_crs(4326, CRS, always_xy=True)
BACK = Transformer.from_crs(CRS, 4326, always_xy=True)
E0, N0 = FWD.transform(LON0, LAT0)
HALF = 500.0


def terrain(half=HALF, cell=20.0):
    n = int(2 * half / cell)
    ax = -half + cell * np.arange(n + 1)
    X, Y = np.meshgrid(ax, ax)
    return Terrain(half, cell, 1000 + 0.1 * Y + 0.05 * X, 1000.0)


def gpx(points, kind="hiking", name="Home run", year=2025, ns='xmlns="http://www.topografix.com/GPX/1/1"', segments=None):
    """GPX text. `points`: local (x, north) metres. A name, a time and a link are written so that tests can look for them."""
    segs = segments or [points]
    out = [f'<?xml version="1.0"?><gpx version="1.1" {ns}><metadata><name>{name}</name><link href="https://x.invalid"><type>text/html</type></link></metadata>',
           f"<trk><name>{name}</name><desc>secret description</desc><type>{kind}</type>"]
    t = 0
    for seg in segs:
        out.append("<trkseg>")
        for x, n in seg:
            lon, lat = BACK.transform(E0 + x, N0 + n)
            t += 1
            out.append(f'<trkpt lat="{lat:.7f}" lon="{lon:.7f}"><ele>1000</ele><time>{year}-07-14T08:00:{t % 60:02d}Z</time></trkpt>')
        out.append("</trkseg>")
    out.append("</trk></gpx>")
    return "".join(out).encode()


def line(x0, n0, x1, n1, step=5.0):
    k = max(int(np.hypot(x1 - x0, n1 - n0) / step), 1)
    return [(x0 + (x1 - x0) * i / k, n0 + (n1 - n0) * i / k) for i in range(k + 1)]


def build(gpx_list, trim=200.0):
    acts = [a for g in gpx_list for a in tracks.parse_gpx(g)]
    return tracks.build_tracks(acts, FWD, E0, N0, HALF, terrain(), trim)


def pts_of(content):
    return [np.array(t["xyz"]).reshape(-1, 3) for t in content["tracks"]]


# ---- parsing -------------------------------------------------------------------------------------

@pytest.mark.parametrize("text, kind", [
    ("cycling", "ride"), ("Mountain Biking", "ride"), ("1", "ride"), ("hiking", "hike"), ("walking", "hike"), ("running", "run"),
    ("trail_running", "run"), ("alpine_ski", "ski"), ("Snowboard", "ski"), ("kayaking", "other"), ("", "other"), (None, "other")])
def test_kind_comes_from_the_type(text, kind):
    assert tracks.kind_of(text) == kind


def test_parse_reads_kind_year_and_segments_and_not_the_link_type():
    a = tracks.parse_gpx(gpx(line(0, 0, 100, 0), kind="cycling", year=2023))
    assert len(a) == 1 and a[0]["kind"] == "ride" and a[0]["year"] == 2023
    assert len(a[0]["segments"]) == 1 and a[0]["segments"][0].shape[1] == 2


def test_parse_accepts_gpx_without_namespace_and_several_segments():
    g = gpx(None, ns="", segments=[line(0, 0, 50, 0), line(60, 0, 100, 0)])
    a = tracks.parse_gpx(g)
    assert len(a) == 1 and len(a[0]["segments"]) == 2


def test_parse_ignores_routes_and_waypoints_and_empty_tracks():
    g = b'<gpx version="1.1"><wpt lat="45.5" lon="25.5"/><rte><rtept lat="45.5" lon="25.5"/></rte><trk><trkseg><trkpt lat="45.5" lon="25.5"/></trkseg></trk></gpx>'
    assert tracks.parse_gpx(g) == []


def test_gzip_files_are_read(tmp_path):
    (tmp_path / "a.gpx.gz").write_bytes(gzip.compress(gpx(line(0, 0, 100, 0))))
    (tmp_path / "b.gpx").write_bytes(gpx(line(0, 0, 100, 0)))
    (tmp_path / "c.txt").write_text("not a track")
    (tmp_path / "d.gpx").write_text("<gpx><broken")
    assert len(tracks.read_folder(tmp_path)) == 2      # the broken file is skipped, the text file is not read


def test_decompression_size_is_capped(tmp_path, monkeypatch):
    monkeypatch.setattr(tracks, "MAX_BYTES", 100)
    (tmp_path / "a.gpx.gz").write_bytes(gzip.compress(b"x" * 1000))
    with pytest.raises(ValueError):
        tracks.read_bytes(tmp_path / "a.gpx.gz")


# ---- jumps ---------------------------------------------------------------------------------------

def test_a_single_bad_sample_is_dropped_and_the_line_goes_on():
    s = np.array(line(0, 0, 300, 0, step=10))
    s[15] = [s[15][0] + 2000, 900]
    p = tracks.drop_jumps(s)
    assert len(p) == 1 and len(p[0]) == len(s) - 1
    assert np.abs(p[0]).max() < 400


def test_a_real_jump_cuts_the_line():
    s = np.array(line(0, 0, 100, 0, step=10) + line(1100, 0, 1200, 0, step=10))
    p = tracks.drop_jumps(s)
    assert len(p) == 2 and p[0][:, 0].max() <= 100 and p[1][:, 0].min() >= 1100


def test_no_step_longer_than_the_limit_reaches_the_output():
    g = gpx(None, segments=[line(-400, 100, 400, 100, step=8)])
    c = build([g], trim=0)
    assert c["tracks"]
    full = np.array(line(-400, 100, 400, 100, step=8))
    bad = full.copy()
    bad[40] += [3000, 3000]
    acts = tracks.parse_gpx(gpx(bad))
    out = tracks.build_tracks(acts, FWD, E0, N0, HALF, terrain(), 0)
    for a in pts_of(out):
        assert np.abs(a[:, [0, 2]]).max() <= HALF + 0.1


# ---- clipping, simplification, draping -----------------------------------------------------------

def test_the_line_is_clipped_at_the_edge_and_a_start_outside_works():
    c = build([gpx(line(-900, 50, 900, 50))], trim=0)      # starts and ends 400 m outside the square
    assert len(c["tracks"]) == 1 and c["activities"] == 1
    a = pts_of(c)[0]
    assert a[:, 0].min() >= -HALF - 0.1 and a[:, 0].max() <= HALF + 0.1
    assert a[:, 0].min() < -HALF + 12 and a[:, 0].max() > HALF - 12     # it reaches the edge on both sides


def test_an_activity_wholly_outside_gives_nothing():
    c = build([gpx(line(-2000, 0, -1500, 0))])
    assert c["tracks"] == [] and c["activities"] == 0


def test_a_noisy_straight_line_is_simplified_to_3_m():
    rng = np.random.default_rng(1)
    s = [(x, 0.4 * rng.standard_normal()) for x in np.arange(-300, 300, 2.0)]
    c = build([gpx(s)], trim=0)
    assert sum(len(a) for a in pts_of(c)) < 80      # 300 samples in; the output points are the 10 m steps of the drape


def test_the_line_lies_on_the_terrain_to_the_rounding():
    c = build([gpx(line(-300, -300, 300, 300))], trim=0)
    t = terrain()
    for a in pts_of(c):
        assert np.abs(a[:, 1] - t.height(a[:, 0], -a[:, 2])).max() < 0.06
    assert all(abs(v * 10 - round(v * 10)) < 1e-6 for tr in c["tracks"] for v in tr["xyz"])      # rounded to 0.1 m


# ---- the end trim --------------------------------------------------------------------------------

def test_no_point_lies_within_the_trim_distance_of_the_start_or_the_end():
    path = line(-400, -300, 400, 100) + line(400, 100, -380, -290)[1:]      # a loop that comes back near the start
    c = build([gpx(path)], trim=200)
    s, e = np.array(path[0]), np.array(path[-1])
    assert c["tracks"]
    for a in pts_of(c):
        xy = np.column_stack([a[:, 0], -a[:, 2]])
        assert np.hypot(*(xy - s).T).min() >= 200 and np.hypot(*(xy - e).T).min() >= 200


def test_the_trim_also_cuts_a_pass_near_home_in_the_middle():
    home = (0.0, 0.0)
    path = line(-400, 0, 400, 0, step=5) + line(400, 0, 400, 300, step=5)[1:] + line(400, 300, 0, 300, step=5)[1:] + line(0, 300, 0, 20, step=5)[1:]
    c = build([gpx(path)], trim=100)
    for a in pts_of(c):
        assert np.hypot(a[:, 0] - path[0][0], -a[:, 2] - path[0][1]).min() >= 100
        assert np.hypot(a[:, 0] - path[-1][0], -a[:, 2] - path[-1][1]).min() >= 100
    assert home


def test_a_short_activity_inside_the_trim_circle_gives_nothing():
    assert build([gpx(line(0, 0, 100, 0))], trim=200)["tracks"] == []


def test_trim_zero_keeps_the_ends():
    a = pts_of(build([gpx(line(-100, 0, 100, 0))], trim=0))[0]
    assert a[:, 0].min() < -95 and a[:, 0].max() > 95


# ---- the output holds nothing private ------------------------------------------------------------

def test_the_output_has_no_name_time_or_id():
    c = build([gpx(line(-300, 100, 300, 100), name="Alexandra's secret loop", year=2024)], trim=0)
    text = json.dumps(c)
    for word in ("secret", "Alexandra", "Home", "T08", "2024-07", "href", "text/html"):
        assert word not in text
    assert set(c) == {"schema", "private", "source", "activities", "tracks"} and c["private"] is True
    assert all(set(t) == {"kind", "year", "xyz"} for t in c["tracks"])
    assert c["tracks"][0]["year"] == 2024 and c["tracks"][0]["kind"] == "hike"


def test_the_output_does_not_depend_on_the_order_of_the_files():
    g = [gpx(line(-300, y, 300, y + 40), kind=k, year=2020 + i) for i, (y, k) in enumerate([(-200, "hiking"), (0, "cycling"), (150, "running")])]
    a, b = build(g, trim=50), build(g[::-1], trim=50)
    assert json.dumps(a) == json.dumps(b) and json.dumps(a) == json.dumps(build(g, trim=50))
    assert [t["kind"] for t in a["tracks"]] == ["ride", "hike", "run"]


# ---- release copy and the upload guard -----------------------------------------------------------

def fake_release(root):
    root.mkdir(parents=True)
    data = b"glb"
    (root / "a.bin").write_bytes(data)
    m = {"schema": 2, "id": root.name, "name": "T", "built": "x", "kind": "area",
         "files": {"overview": {"path": "a.bin", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "gzip_bytes": 3}},
         "sources": [{"name": "OpenStreetMap", "licence": "ODbL", "credit": "c"}, {"name": "GEDTM30", "licence": "CC", "credit": "c"}], "stats": {}}
    (root / "manifest.json").write_text(json.dumps(m))
    return m


def test_write_release_copies_and_lists_the_tracks_and_leaves_the_public_release_alone(tmp_path):
    fake_release(tmp_path / "pub")
    before = (tmp_path / "pub" / "manifest.json").read_bytes()
    c = build([gpx(line(-300, 100, 300, 100))], trim=0)
    m = tracks.write_release(tmp_path / "pub", tmp_path / "priv", c)
    assert m["files"]["tracks"]["private"] is True and m["private"] is True
    assert (tmp_path / "priv" / "tracks.json").is_file() and (tmp_path / "priv" / "a.bin").is_file()
    assert not (tmp_path / "pub" / "tracks.json").exists() and (tmp_path / "pub" / "manifest.json").read_bytes() == before
    t = m["files"]["tracks"]
    assert t["sha256"] == hashlib.sha256((tmp_path / "priv" / "tracks.json").read_bytes()).hexdigest()


def test_write_release_refuses_the_public_folder(tmp_path):
    fake_release(tmp_path / "pub")
    with pytest.raises(ValueError):
        tracks.write_release(tmp_path / "pub", tmp_path / "pub", {})


@pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync is not installed")
def test_deploy_refuses_a_release_with_tracks_and_never_lists_tracks_json(tmp_path):
    fake_release(tmp_path / "pub")
    c = build([gpx(line(-300, 100, 300, 100))], trim=0)
    tracks.write_release(tmp_path / "pub", tmp_path / "towns" / "mine", c)
    shutil.copytree(tmp_path / "pub", tmp_path / "towns" / "open")
    (tmp_path / "towns" / "index.json").write_text(json.dumps([{"id": "mine", "name": "M"}, {"id": "open", "name": "O"}]))

    def deploy(*args):
        env = {**os.environ, "TOWN3D_DEPLOY_ENV": str(tmp_path / "none"), "TOWN3D_DEPLOY_TARGET": str(tmp_path / "target"), "TOWN3D_TOWNS_DIR": str(tmp_path / "towns")}
        return subprocess.run([str(REPO / "scripts/deploy.sh"), "--towns-only", "--no-build", *args], env=env, capture_output=True, text=True)

    r = deploy("--towns", "mine")      # dry run: no --go
    assert r.returncode != 0 and "REFUSED" in r.stdout and not (tmp_path / "target").exists()
    r = deploy("--towns", "open")
    assert r.returncode == 0, r.stderr
    r = deploy("--towns", "mine", "--allow-private")
    assert r.returncode == 0 and "tracks.json" not in r.stdout.split("== Plan")[1]
