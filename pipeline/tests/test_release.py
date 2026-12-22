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
LAYERS = {"terrain", "roads", "water", "green", "walls", "roofs", "context", "landmarks", "trees",
          "rails", "bridges", "piers"}      # brief 24: rails and bridge decks on the ground, piers on the sea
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
    over3 = []        # T7: detailed buildings whose highest bottom-ring vertex lies more than 3 m above the floor
    detailed = 0
    for fid in sorted({int(x) for x in np.unique(wf)}):
        rec = table[str(fid)]
        wsel = np.nonzero(wf == fid)[0]
        wall_bottom = wv_[wsel, 1].min()                      # z_low - 0.3 m
        base = wall_bottom + 0.3 + rec.get("floor_m", 0.0)    # the floor: heights and roof start here (terrain.md section 10)
        bottom = wv_[wsel][wv_[wsel, 1] < wall_bottom + 1e-3]
        if (terrain.height(bottom[:, 0], -bottom[:, 2]) < bottom[:, 1] + 0.01).any():     # T3: terrain above the wall bottom
            problems["T3"].append(fid)
        if rec["kind"] == "building":
            detailed += 1
            if terrain.height(bottom[:, 0], -bottom[:, 2]).max() - base > 3.0:
                over3.append(fid)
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
    return {"T7_over_3m": over3, "T7_share": 1 - len(over3) / max(detailed, 1)}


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


GEDTM_WINDOW = SOURCES.parent / "gedtm30_brasov_window.tif"
needs_sources = pytest.mark.skipif(not (SOURCES.exists() and GEDTM_WINDOW.exists()), reason="pinned sources are not on this machine")
TURNUL_ALB = "way/560348172"


def brasov_500(tmp_path):
    """A town.yaml of the 500 m Brasov (schema 1, with a context ring), next to a copy of the overrides. The town
    file of the repository builds the wide, tiled scene."""
    import shutil
    wide = (REPO / "towns/brasov/town.yaml").read_text()
    text = "".join(line for line in wide.splitlines(True) if not line.startswith(("tile_m", "forest")))
    text = text.replace(", trees: true, yard_green: true", "")      # brief 43: the budget of this test is the plain release; the aerial trees have their own
    text = text.replace("size_m: 2500", "size_m: 500").replace("buffer_m: 0 ", "buffer_m: 150")
    folder = tmp_path / "town500"
    folder.mkdir()
    (folder / "town.yaml").write_text(text)
    shutil.copytree(REPO / "towns/brasov/overrides", folder / "overrides")
    return folder / "town.yaml"


def check_brasov(folder, table):
    manifest = json.loads((folder / "manifest.json").read_text())
    # T2: the origin elevation (Brasov, measured 586.0 m in the DEM cell)
    assert 584 <= manifest["origin"]["elevation"] <= 590, manifest["origin"]
    return manifest


@needs_sources
def test_brasov_build_is_valid_and_stable(tmp_path):
    from pipeline import roofs
    from pipeline.build import build_town
    a, b = tmp_path / "a", tmp_path / "b"
    town = brasov_500(tmp_path)
    build_town(town, a)
    stats = dict(roofs.LAST_STATS)
    build_town(town, b)
    table, scene = check_release(a)
    checks = check_scene_v2(a, table)
    assert checks["T7_share"] >= 0.98, f"T7: over 3 m: {checks['T7_over_3m']}"
    manifest = check_brasov(a, table)
    # F1: a detailed building with a pitched roof from floor counts keeps its wall of levels x 3 m
    pitched = [t for t in table.values() if t["kind"] == "building" and t["height_method"] == "osm_levels" and t["roof_shape"] != "flat"]
    assert pitched and all(abs(t["eave_m"] - 3 * t["levels"]) < 0.01 for t in pitched)
    assert all("floor_m" in t for t in table.values() if t["kind"] != "landmark")
    assert (a / "buildings.json").read_bytes() == (b / "buildings.json").read_bytes()
    assert (a / "scene.glb").read_bytes() == (b / "scene.glb").read_bytes()
    assert len(table) > 300
    # Raw size guard of the 500 m test scene. Owner, 2026-12-18: be generous (was 3 MiB). The download limits are the gzip budgets and the 3 MB first view.
    assert (a / "scene.glb").stat().st_size <= 8 * 1024 * 1024
    # R4, R7, R8, R9, R10 (docs/specs/roofs.md section 7). The numbers go into the report.
    detailed = sum(t["kind"] == "building" for t in table.values())
    print("roof stats:", {k: v for k, v in stats.items() if k != "fit"})
    assert stats["r4_violations"] == [], f"R4: {stats['r4_violations']}"
    assert stats["fallback2"] + stats["fallback3"] <= 0.02 * detailed, "R8"
    assert stats["solver_errors"] + stats["timeouts"] + stats["crashes"] <= 0.02 * stats["solver_calls"], "R9"
    assert stats["seconds"] <= 60, "R10"
    # licence lines of docs/specs/terrain.md section 6, and the release licence (review F22, F24, F25)
    assert manifest["licence"] == "ODbL 1.0" and manifest["licence_url"].startswith("https://opendatacommons.org/licenses/odbl")
    names = {s["name"]: s for s in manifest["sources"]}
    assert names["OpenStreetMap"]["url"] == "https://www.openstreetmap.org/copyright" and "geofabrik" in names["OpenStreetMap"]["download"]
    assert all(s["licence_url"].startswith("https://") for s in names.values() if s["licence"] != "none stated")      # v2.25: a layer without a known public licence has no licence_url
    assert "10 m" in names["GEDTM30"]["changes"]
    assert "CC BY 4.0" in names["GEDTM30"]["licence"] and "doi:10.5281/zenodo.14900180" in names["GEDTM30"]["credit"]
    assert "COPERNICUS" in names["Copernicus DEM GLO-30"]["credit"]
    # T6: the base of Turnul Alb within 5 m of the GEDTM30 value at its centroid (a warning, not a stop)
    rec = next(r for r in table.values() if r["osm"] == TURNUL_ALB)
    # Turnul Alb is a landmark model since brief 12: its walls reach 0.5 m under the lowest terrain value
    layer = scene.geometry["landmarks" if rec["kind"] == "landmark" else "walls"]
    fid = int(next(k for k, r in table.items() if r["osm"] == TURNUL_ALB))
    wsel = np.asarray(layer.vertex_attributes["_FEATURE_ID"]).ravel() == fid
    base = float(np.asarray(layer.vertices)[wsel, 1].min() + (0.5 if rec["kind"] == "landmark" else 0.3)) + manifest["origin"]["elevation"]
    import rasterio
    from pyproj import Transformer
    o = manifest["origin"]
    lon, lat = Transformer.from_crs(3844, 4326, always_xy=True).transform(o["east"] + rec["centroid"][0], o["north"] - rec["centroid"][1])
    with rasterio.open(GEDTM_WINDOW) as src:
        ref = next(src.sample([(lon, lat)]))[0]
    if abs(base - ref) > 5:
        import warnings
        warnings.warn(f"T6: Turnul Alb base {base:.1f} m, GEDTM30 {ref:.1f} m")


@needs_sources
def test_brasov_glo30_fallback_and_licence_lines(tmp_path):
    from pipeline.build import build_town
    import shutil
    town = brasov_500(tmp_path)         # F20: the build needs the landmarks: the helper copies them
    yaml = town.parent / "glo.yaml"
    yaml.write_text(town.read_text().replace("source: gedtm30", "source: glo30"))
    out = tmp_path / "out"
    build_town(yaml, out)
    table, _ = check_release(out)
    check_scene_v2(out, table)
    manifest = check_brasov(out, table)
    assert "GEDTM30" not in {s["name"] for s in manifest["sources"]}          # the Copernicus notice alone
    assert {"Casa Sfatului", "Biserica Neagră"} <= {t["name"] for t in table.values() if t["kind"] == "landmark"}
    assert any("COPERNICUS" in s["credit"] for s in manifest["sources"])


def test_the_source_registry_is_written_only_when_it_changes(tmp_path, monkeypatch):
    """L12: a build of unchanged inputs must not touch SOURCES.json or the lock copy (parallel builds, clean tree)."""
    import os
    from pipeline import fetch
    monkeypatch.setattr(fetch, "LOCK", tmp_path / "lock.json")
    reg = tmp_path / "SOURCES.json"
    fetch.pin(reg, "a", {"sha256": "x"})
    for path in (reg, fetch.LOCK):
        os.utime(path, (1_000_000, 1_000_000))
    fetch.pin(reg, "a", {"sha256": "x"})
    assert reg.stat().st_mtime == 1_000_000 and fetch.LOCK.stat().st_mtime == 1_000_000
    with pytest.raises(RuntimeError, match="pinned with sha256 x"):         # a pin never changes
        fetch.pin(reg, "a", {"sha256": "y"})
    assert reg.stat().st_mtime == 1_000_000 and "y" not in reg.read_text() and "y" not in fetch.LOCK.read_text()


def test_a_pin_merges_into_what_the_registry_holds_and_writes_sorted_keys(tmp_path, monkeypatch):
    """Brief 27 (review M3): the registry is read again under the lock, so a pin that another build added is kept; the lock copy
    holds only the entries that this build pinned."""
    import json
    from pipeline import fetch
    monkeypatch.setattr(fetch, "LOCK", tmp_path / "lock.json")
    reg = tmp_path / "SOURCES.json"
    reg.write_text(json.dumps({"zz": {"sha256": "1"}, "mm": {"sha256": "2"}}))        # pins of other work, unsorted
    entry = fetch.pin(reg, "aa", {"sha256": "3"})
    assert entry == {"sha256": "3"}
    assert list(json.loads(reg.read_text())) == ["aa", "mm", "zz"]                         # merged, sorted
    assert reg.read_text().endswith("}\n") and list(json.loads(reg.read_text())["aa"]) == ["sha256"]
    assert json.loads(fetch.LOCK.read_text()) == {"aa": {"sha256": "3"}}                   # not the pins of other work
    assert fetch.pin(reg, "mm", {"sha256": "2"}) == {"sha256": "2"}                        # a used entry that exists is copied to the lock
    assert list(json.loads(fetch.LOCK.read_text())) == ["aa", "mm"]


def test_two_processes_that_pin_at_the_same_time_lose_no_entry(tmp_path):
    """The race of review M3: each process reads, then writes. A write is slowed down on purpose, so that a missing lock loses entries."""
    import subprocess
    import sys
    code = (
        "import sys, time\n"
        "from pathlib import Path\n"
        "from pipeline import fetch\n"
        "tmp, who = Path(sys.argv[1]), sys.argv[2]\n"
        "fetch.LOCK = tmp / 'lock.json'\n"
        "write = fetch._write_atomic\n"
        "fetch._write_atomic = lambda p, t: (time.sleep(0.01), write(p, t))[1]\n"
        "for k in range(25):\n"
        "    fetch.pin(tmp / 'SOURCES.json', f'{who}{k:02d}', {'sha256': f'{who}{k}'})\n")
    root = Path(__file__).resolve().parents[1]
    procs = [subprocess.Popen([sys.executable, "-c", code, str(tmp_path), who], cwd=root) for who in ("a", "b")]
    assert [p.wait(timeout=120) for p in procs] == [0, 0]
    import json
    expected = sorted(f"{w}{k:02d}" for w in "ab" for k in range(25))
    assert list(json.loads((tmp_path / "SOURCES.json").read_text())) == expected
    assert list(json.loads((tmp_path / "lock.json").read_text())) == expected
    assert not [p for p in tmp_path.iterdir() if p.name.endswith(".tmp")]                   # no temporary file stays


def test_ensure_pins_an_existing_file_once_and_refuses_a_changed_one(tmp_path, monkeypatch):
    import json
    from pipeline import fetch
    monkeypatch.setattr(fetch, "SOURCES", tmp_path / "sources")
    monkeypatch.setattr(fetch, "LOCK", tmp_path / "lock.json")
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / "x.bin").write_bytes(b"data")
    path, entry = fetch.ensure("https://example.invalid/x.bin", "licence")
    assert path.name == "x.bin" and entry["sha256"] == fetch.sha256(path) and entry["bytes"] == 4
    assert json.loads(fetch.LOCK.read_text()) == {"x.bin": entry}
    assert fetch.ensure("https://example.invalid/x.bin", "licence")[1] == entry
    path.write_bytes(b"other")
    with pytest.raises(RuntimeError, match="changed on disk"):
        fetch.ensure("https://example.invalid/x.bin", "licence")


def test_the_osmium_crop_is_written_beside_the_target_and_renamed(tmp_path, monkeypatch):
    """Brief 27 (review L8): a build that starts during the extract never finds a half file at the crop path."""
    import subprocess
    from pipeline import fetch
    pbf = tmp_path / "in.pbf"
    pbf.write_bytes(b"x")
    out = tmp_path / "work" / "crop.osm"
    seen = []

    def fake_run(cmd, check):
        target = Path(cmd[cmd.index("-o") + 1])
        seen.append(target)
        assert target != out and "-f" in cmd and cmd[cmd.index("-f") + 1] == "osm"      # the format cannot come from the .part name
        target.write_text("<osm/>")
        assert not out.exists()
    monkeypatch.setattr(fetch.subprocess, "run", fake_run)
    assert fetch.crop_osm(pbf, (1, 2, 3, 4), out) == out
    assert out.read_text() == "<osm/>" and not seen[0].exists()
    out.unlink()

    def failing_run(cmd, check):
        Path(cmd[cmd.index("-o") + 1]).write_text("half")
        raise subprocess.CalledProcessError(1, cmd)
    monkeypatch.setattr(fetch.subprocess, "run", failing_run)
    with pytest.raises(subprocess.CalledProcessError):
        fetch.crop_osm(pbf, (1, 2, 3, 4), out)
    assert not out.exists() and not list(out.parent.glob("*.part"))



def test_the_tracked_lock_wins_over_an_empty_registry(tmp_path, monkeypatch):
    """Brief 74: a name that the lock holds with another sha256 is an error, even when the machine registry is empty. Neither file changes."""
    import json
    import os
    from pipeline import fetch
    lock = tmp_path / "lock.json"
    lock.write_text(json.dumps({"a": {"sha256": "old"}}))
    monkeypatch.setattr(fetch, "LOCK", lock)
    reg = tmp_path / "SOURCES.json"
    os.utime(lock, (1_000_000, 1_000_000))
    with pytest.raises(RuntimeError, match=r"lock\.json.*old.*new.*deliberate change of the lock"):
        fetch.pin(reg, "a", {"sha256": "new"})
    assert not reg.exists() and lock.stat().st_mtime == 1_000_000 and json.loads(lock.read_text()) == {"a": {"sha256": "old"}}
    fetch.pin(reg, "b", {"sha256": "n"})                                    # a name that the lock lacks is added
    assert json.loads(lock.read_text())["b"] == {"sha256": "n"}


def test_built_follows_source_date_epoch_and_two_builds_have_equal_bytes(tmp_path, monkeypatch):
    from pipeline import export
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    assert export._built_now() == "2023-11-14T22:13:20Z"
    a, b = tmp_path / "a", tmp_path / "b"
    for out in (a, b):
        build_fixture(out)
    assert (a / "manifest.json").read_bytes() == (b / "manifest.json").read_bytes()
    monkeypatch.delenv("SOURCE_DATE_EPOCH")
    assert export._built_now() != "2023-11-14T22:13:20Z"


# ---- brief 102: the ground photo in a town scene ----

def _fake_ortho():
    return {"webp": b"RIFFfake", "box": (-250.0, -250.0, 250.0, 250.0), "px_m": 0.5, "size": 1000, "quality": 80, "pinned": ["p0_0.png"], "date": "2026-01-01",
            "shift_m": [0.0, 0.0], "grade": None}


def test_a_town_without_the_ground_photo_switch_has_no_ortho(tmp_path):
    from pipeline.build import _ground_photo
    assert _ground_photo({"id": "x", "size_m": 500, "aerial": {"roof_colour": True}}, [], 0.0, 0.0) is None
    assert _ground_photo({"id": "x", "size_m": 500}, [], 0.0, 0.0) is None
    build_fixture(tmp_path)
    assert not (tmp_path / "ortho.webp").exists() and "ortho" not in json.loads((tmp_path / "manifest.json").read_text())["files"]


def test_the_ground_photo_of_a_town_takes_half_a_metre_up_to_2_km_and_a_metre_up_to_4_km(monkeypatch):
    from pipeline import aerial, build
    seen = []
    monkeypatch.setattr(aerial, "ground_photo", lambda tid, e0, n0, size, px_m=None, **kw: seen.append((size, px_m)) or _fake_ortho())
    for size in (500, 2000, 3500):
        r = build._ground_photo({"id": "t", "size_m": size, "aerial": {"ground_photo": True, "ground_shift": False}}, [], 0.0, 0.0)
        assert r["webp"]
    build._ground_photo({"id": "t", "size_m": 3500, "aerial": {"ground_photo": True, "ground_shift": False, "ground_px_m": 2}}, [], 0.0, 0.0)
    assert seen == [(500, 0.5), (2000, 0.5), (3500, 1.0), (3500, 2.0)]


def test_a_schema_1_release_writes_ortho_webp_and_the_manifest_entry(tmp_path):
    from pipeline import fixture
    from pipeline.export import write_release
    import pipeline.export as ex
    orig = ex.write_release
    seen = {}
    def wr(*a, **k):
        seen["ortho"] = _fake_ortho()
        return orig(*a, **k, ortho=seen["ortho"])
    fixture.write_release = wr
    try:
        m = fixture.build_fixture(tmp_path)
    finally:
        fixture.write_release = orig
    assert (tmp_path / "ortho.webp").read_bytes() == b"RIFFfake"
    f = m["files"]["ortho"]
    assert f["path"] == "ortho.webp" and f["px_m"] == 0.5 and f["size"] == 1000 and f["box"] == [-250.0, -250.0, 250.0, 250.0]
    assert json.loads((tmp_path / "manifest.json").read_text())["files"]["ortho"]["bytes"] == 8
