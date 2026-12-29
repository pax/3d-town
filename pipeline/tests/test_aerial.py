"""Aerial stage (brief 36): alignment, masks, trust rule, fallbacks, colour range, window pieces. No network, no pinned files."""
from types import SimpleNamespace

import numpy as np
import pytest
from shapely.geometry import Polygon, box

from pipeline import aerial
from pipeline.scene import Building, building_roof_color, roof_color


class FakeOrtho:
    """Same interface as aerial.Ortho: a 0.5 m image whose north-west corner is (xmin, ymax) in EPSG:3844."""
    px = 0.5

    def __init__(self, rgb, xmin=0.0, ymax=None):
        self.rgb, self.xmin = rgb, xmin
        self.ymax = ymax if ymax is not None else rgb.shape[0] * self.px
        self.xmax, self.ymin = xmin + rgb.shape[1] * self.px, self.ymax - rgb.shape[0] * self.px
        self.files = ["fake"]
        self.date = "2026-01-01"

    to_px = aerial.Ortho.to_px


def paint(img, ortho, poly, rgb):
    """Fill `poly` (EPSG:3844) in the image."""
    x0, y0, x1, y1 = poly.bounds
    c0, r0 = ortho.to_px(x0, y1)
    c1, r1 = ortho.to_px(x1, y0)
    img[int(r0):int(r1), int(c0):int(c1)] = rgb


def town(n=12, size=14.0, gap=10.0, rng=None):
    """A grid of square buildings (local coordinates, origin at EPSG:3844 (500, 500))."""
    out = []
    for i in range(n):
        for j in range(n):
            x, y = -100 + i * (size + gap), -100 + j * (size + gap)
            out.append(box(x, y, x + size, y + size))
    return out


def test_fit_finds_a_known_shift_and_refuses_a_flat_image():
    e0 = n0 = 500.0
    img = np.full((1000, 1000, 3), 110, np.uint8)
    o = FakeOrtho(img)
    polys = town()
    for k, p in enumerate(polys):          # roofs in varied tones, drawn 1.5 m east and 1.0 m south of their outlines
        s = Polygon([(x + 1.5, y - 1.0) for x, y in p.exterior.coords])
        paint(img, o, Polygon([(x + e0, y + n0) for x, y in s.exterior.coords]), (170 + (k % 3) * 20, 90 + (k % 5) * 10, 60))
    fit = aerial.fit_shift(o, [p.exterior for p in polys], e0, n0)
    assert fit["trusted"], fit
    assert abs(fit["dx"] - 1.5) <= 0.5 and abs(fit["dy"] + 1.0) <= 0.5, fit
    flat = FakeOrtho(np.full((1000, 1000, 3), 120, np.uint8))
    refused = aerial.fit_shift(flat, [p.exterior for p in polys], e0, n0)
    assert not refused["trusted"]


def test_fit_accepts_a_sharp_peak_at_zero_shift_and_refuses_noise():
    """Brief 50: a true shift near zero cannot beat the zero shift by 5 %. The sharpness (peak against the cells 3 m away) decides then."""
    e0 = n0 = 500.0
    img = np.full((1000, 1000, 3), 110, np.uint8)
    o = FakeOrtho(img)
    polys = town()
    for k, p in enumerate(polys):          # roofs exactly on their outlines
        paint(img, o, Polygon([(x + e0, y + n0) for x, y in p.exterior.coords]), (170 + (k % 3) * 20, 90 + (k % 5) * 10, 60))
    fit = aerial.fit_shift(o, [p.exterior for p in polys], e0, n0)
    assert fit["trusted"] and abs(fit["dx"]) <= 0.5 and abs(fit["dy"]) <= 0.5, fit
    assert fit["ratio"] < aerial.FIT_MIN_RATIO <= 1.2 and fit["sharpness"] >= aerial.FIT_MIN_SHARP and fit["accepted_by"] == "sharpness", fit
    noise = FakeOrtho(np.random.default_rng(3).integers(60, 160, (1000, 1000, 3)).astype(np.uint8))
    nf = aerial.fit_shift(noise, [p.exterior for p in polys], e0, n0)
    assert nf["sharpness"] < aerial.FIT_MIN_SHARP and nf.get("accepted_by") is None, nf      # noise has no sharp peak (a ratio of 5 % alone can still pass by chance)


def _drift_image(shift_of):
    e0 = n0 = 250.0       # the image is 500 m wide: the town must lie inside it (15 m margin)
    img = np.full((1000, 1000, 3), 110, np.uint8)
    o = FakeOrtho(img)
    polys = town()
    for k, p in enumerate(polys):
        dx = shift_of(p.centroid.x)
        paint(img, o, Polygon([(x + e0 + dx, y + n0) for x, y in p.exterior.coords]), (170 + (k % 3) * 20, 90 + (k % 5) * 10, 60))
    return o, polys, e0, n0


def test_field_follows_a_drift_and_is_none_for_a_constant_shift():
    """Brief 53: roofs 1 m east of their outlines in the west and 3 m in the east give a field that is smooth between; a constant shift gives none."""
    o, polys, e0, n0 = _drift_image(lambda x: 1.0 if x < 40 else 3.0)
    rings = [p.exterior for p in polys]
    f = aerial.fit_field(o, rings, e0, n0, (2.0, 0.0))
    assert f is not None
    (w,), _ = f.at(np.array([-90.0]), np.array([0.0]))
    (e,), _ = f.at(np.array([180.0]), np.array([0.0]))
    (m,), _ = f.at(np.array([45.0]), np.array([0.0]))
    assert abs(w - 1.0) <= 0.5 and abs(e - 3.0) <= 0.5 and w < m < e, (w, m, e)
    again = aerial.ShiftField.from_stats(f.to_stats())
    assert np.allclose(again.at(np.array([10.0]), np.array([5.0])), f.at(np.array([10.0]), np.array([5.0])))
    o, polys, e0, n0 = _drift_image(lambda x: 2.0)
    assert aerial.fit_field(o, [p.exterior for p in polys], e0, n0, (2.0, 0.0)) is None


def test_field_follows_a_jump_of_8_m_beyond_the_old_window():
    """Brief 56: roofs 4 m east of their outlines in the west and 4 m west of them in the east (a jump of 8 m, the east shift of Cluj-Napoca). The
    search window of a block (10 m) holds both; the shift is far from the scene shift 0, so a block value is not copied across the jump."""
    o, polys, e0, n0 = _drift_image(lambda x: 4.0 if x < 40 else -4.0)
    f = aerial.fit_field(o, [p.exterior for p in polys], e0, n0, (0.0, 0.0))
    assert f is not None
    (w,), _ = f.at(np.array([-90.0]), np.array([0.0]))
    (e,), _ = f.at(np.array([180.0]), np.array([0.0]))
    assert abs(w - 4.0) <= 1.0 and abs(e + 4.0) <= 1.0, (w, e)


def test_grade_is_set_and_cleared_by_the_roof_stage():
    o = FakeOrtho(np.full((100, 100, 3), 120, np.uint8))
    bs = [Building(fid=1, osm="way/1", poly=box(-20, -20, -6, -6), height_m=9.0)]
    stats = aerial.apply_roof_colour(bs, 500.0, 500.0, "t-grade", ortho=o, grade={"gain": [0.9, 0.8, 0.9]})
    assert aerial.GRADE["t-grade"] == [0.9, 0.8, 0.9] and stats["grade_gain"] == [0.9, 0.8, 0.9]
    assert "grade_gain" not in aerial.apply_roof_colour(bs, 500.0, 500.0, "t-grade", ortho=o)
    assert "t-grade" not in aerial.GRADE


def test_sampler_masks_vegetation_and_shadow():
    clay = np.tile(np.array([190, 110, 80], np.uint8), (200, 1))
    s = aerial.sample_pixels(clay)
    assert s["clean"] == 200 and s["veg"] == 0 and s["shadow"] == 0
    tree = np.tile(np.array([60, 100, 50], np.uint8), (100, 1))
    s = aerial.sample_pixels(np.vstack([clay, tree]))
    assert abs(s["veg"] - 1 / 3) < 0.01 and s["clean"] == 200
    assert abs(s["rgb"][0] - 190) < 1            # the tree does not pull the colour
    dark = np.tile(np.array([40, 30, 30], np.uint8), (100, 1))
    s = aerial.sample_pixels(np.vstack([clay, dark]))
    assert s["shadow"] > 0.3 and s["clean"] == 200


def test_family_never_dark_and_never_a_cast():
    assert aerial.family(srgb := aerial.srgb_to_lab(np.array([190, 100, 70.0]))) == "red"
    assert aerial.family(aerial.srgb_to_lab(np.array([35, 33, 36.0]))) is None          # dark neutral: never a family
    assert aerial.family(aerial.srgb_to_lab(np.array([90, 120, 70.0]))) is None          # green cast
    assert aerial.family(aerial.srgb_to_lab(np.array([150, 120, 170.0]))) is None        # violet cast
    assert aerial.family(aerial.srgb_to_lab(np.array([130, 132, 140.0]))) == "grey"


def test_scene_colour_stays_in_the_family_for_any_rank():
    """The failure of brief 34: pink, purple and olive roofs. Whatever the rank, the colour is a mix of two tones of the family: its lightness,
    hue and chroma stay inside the range of the family tones (4 % brightness variation allowed)."""
    rng = np.random.default_rng(3)
    hue = lambda v: np.degrees(np.arctan2(v[2], v[1]))
    for fam, tones in aerial.FAMILY_TONES.items():
        labs = [aerial.srgb_to_lab(np.array(t, float)) for t, _ in tones]
        for fid in range(60):
            rank = [-0.5, 0.0, 1.0, 1.7, rng.uniform(0, 1), rng.uniform(0, 1)][fid % 6]
            c = aerial.srgb_to_lab(np.array(aerial.scene_colour(fid, 1, fam, rank), float))
            assert min(l[0] for l in labs) - 4 <= c[0] <= max(l[0] for l in labs) + 4, (fam, rank, c)
            if min(np.hypot(l[1], l[2]) for l in labs) > 8:          # the hue of a grey is not defined
                assert min(hue(l) for l in labs) - 4 <= hue(c) <= max(hue(l) for l in labs) + 4, (fam, rank, c)
            assert min(np.hypot(l[1], l[2]) for l in labs) - 4 <= np.hypot(c[1], c[2]) <= max(np.hypot(l[1], l[2]) for l in labs) + 4, (fam, rank, c)
    # a lighter roof of the photo is never a darker scene colour
    for fam in aerial.FAMILY_TONES:
        ls = [aerial.srgb_to_lab(np.array(aerial.ramp_colour(fam, r), float))[0] for r in np.linspace(0, 1, 21)]
        assert all(b >= a - 0.6 for a, b in zip(ls, ls[1:])), (fam, ls)


def test_rank_is_the_share_of_darker_roofs():
    v = np.array([10.0, 20.0, 30.0, 40.0])
    assert aerial._rank(v, 5.0) == 0.0 and aerial._rank(v, 100.0) == 1.0 and aerial._rank(v, 20.0) == 0.375
    assert aerial._rank(np.array([]), 3.0) == 0.5


def test_warm_roof_of_low_chroma_is_brown_not_grey():
    """Brief 38 audit: a roof in half shade has a low chroma but a warm cast (a >= 1, b >= 3.4). Slate has b under 3. A pale warm roof stays 'light'."""
    assert aerial.family((52.0, 2.0, 5.0)) == "brown"
    assert aerial.family((52.0, -1.0, 1.0)) == "grey"
    assert aerial.family((52.0, 1.9, 2.9)) == "grey"
    assert aerial.family((73.0, 1.8, 6.4)) == "light"
    assert aerial.family((45.0, 2.0, 5.0)) is None           # dark and neutral: judged by its lit slope (see `judge`)
    s = {"clean": 200, "rgb": [1, 1, 1], "veg": 0.0, "shadow": 0.0, "lum_iqr": 20.0, "lab_hi": (45.0, 2.0, 1.0), "lab_lit": (55.0, 3.0, 6.0)}
    assert aerial.judge(s)[0] == "brown"
    s["lab_lit"] = (55.0, -1.0, 1.0)
    assert aerial.judge(s)[0] is None


def b_(fid, poly, h=9.0):
    return Building(fid=fid, osm=f"way/{fid}", poly=poly, height_m=h)


def test_trust_rule_neighbour_fallback_and_palette():
    e0 = n0 = 300.0
    img = np.full((1000, 1000, 3), 110, np.uint8)
    o = FakeOrtho(img)
    polys = town(n=4, size=14.0, gap=6.0)
    # three clay roofs, one roof of trees, one roof far away that is red but alone
    for p in (polys[0], polys[2], polys[3]):
        paint(img, o, Polygon([(x + e0, y + n0) for x, y in p.exterior.coords]), (190, 105, 75))
    tree = polys[1]
    paint(img, o, Polygon([(x + e0, y + n0) for x, y in tree.exterior.coords]), (50, 95, 45))
    far = box(60, 60, 74, 74)
    bs = [b_(i + 1, p) for i, p in enumerate(polys[:4])] + [b_(99, far)]
    paint(img, o, Polygon([(x + e0, y + n0) for x, y in far.exterior.coords]), (190, 105, 75))
    # the loose fit sees no edges to measure here: force zero shift by a flat-gradient image outside the roofs (the fit may refuse)
    stats = aerial.apply_roof_colour(bs, e0, n0, "fake", ortho=o)
    by = {b.fid: b.aerial for b in bs}
    assert {by[1].method, by[3].method, by[4].method} == {"trusted"} and by[1].family == "red"
    assert by[2].method == "fallback_neighbour" and by[2].family == "red"        # the tree roof takes the family of its trusted neighbours
    assert by[99].method == "trusted"
    assert stats["by_result"]["trusted"] == 4 and stats["by_result"]["fallback_neighbour"] == 1


def test_palette_when_alone_and_flat_roof_keeps_grey_rule():
    e0 = n0 = 500.0
    o = FakeOrtho(np.full((600, 600, 3), 110, np.uint8))
    b = b_(1, box(0, 0, 14, 14))
    aerial.apply_roof_colour([b], e0, n0, "fake", ortho=o)
    assert b.aerial.method == "fallback_palette" and b.aerial.rgb(1, 1, "gabled") is None
    nb = aerial.RoofColour("fallback_neighbour", "red")
    assert nb.rgb(5, 1, "flat") is None and nb.rgb(5, 1, "gabled") is not None


def test_switch_off_is_the_palette():
    b = b_(7, box(0, 0, 10, 10))
    assert b.aerial is None and building_roof_color(b, 1, "gabled") == roof_color(7, 1, "gabled") and b.roof_rgb is None
    b.aerial = aerial.RoofColour("trusted", "red", 0.5, 100, 0.8)
    assert building_roof_color(b, 1, "gabled") == b.roof_rgb != roof_color(7, 1, "gabled")


def test_window_pieces_cover_the_window_within_the_service_limit():
    cfg = {"size_m": 2500, "buffer_m": 0, "aerial": {}}
    bb = aerial.window_bbox(cfg, 546028.3, 460419.4)
    ps = aerial.pieces(bb)
    assert len(ps) == 4 and all(w <= aerial.MAX_PX and h <= aerial.MAX_PX for _, _, _, w, h in ps)
    assert sum(w * h for _, _, _, w, h in ps) == round((bb[2] - bb[0]) / aerial.PX_M) * round((bb[3] - bb[1]) / aerial.PX_M)
    assert bb[2] - bb[0] >= 2500 + 2 * 50 - 1
    cfg["aerial"]["margin_m"] = 150
    assert len(aerial.pieces(aerial.window_bbox({**cfg, "size_m": 1500}, 0.0, 0.0))) == 1


def test_palette_colour_is_recorded_for_the_viewer_switch():
    """Brief 58: a record with an aerial colour also has the palette colour; a palette roof has neither. A tile-hint roof takes the flat palette tone."""
    from pipeline.export import _building_table
    b = b_(7, box(0, 0, 10, 10))
    building_roof_color(b, 1, "gabled")
    assert b.roof_palette_rgb is None and "roof_palette" not in _building_table([b])["7"]
    b.aerial = aerial.RoofColour("trusted", "red", 0.5, 100, 0.8)
    building_roof_color(b, 1, "gabled")
    rec = _building_table([b])["7"]
    assert b.roof_palette_rgb == roof_color(7, 1, "gabled") and rec["roof_palette"] == "#%02x%02x%02x" % roof_color(7, 1, "gabled") and rec["roof_colour"] != rec["roof_palette"]
    b.roof_reason = "aerial_tile"
    building_roof_color(b, 1, "gabled")
    assert b.roof_palette_rgb == roof_color(7, 1, "flat")


# ---------------------------------------------------------------------------------------------------------------------
# Brief 67: a pinned piece never moves (no network, no pinned files)

def _cfg(tmp_path, lat=45.65, margin=300.0, size_m=100):
    import yaml
    p = tmp_path / "town.yaml"
    p.write_text(yaml.safe_dump({"id": "tt", "centre": {"lon": 25.6, "lat": lat}, "size_m": size_m, "buffer_m": 0,
                                 "aerial": {"margin_m": margin}}))
    return p


def _isolate(monkeypatch, tmp_path):
    import io
    import requests
    from pipeline import fetch
    monkeypatch.setattr(fetch, "SOURCES", tmp_path / "sources")
    monkeypatch.setattr(fetch, "LOCK", tmp_path / "lock.json")

    class Resp:
        headers = {"Content-Type": "image/png"}

        def __init__(self, url):
            w, h = [int(v) for v in url.split("size=")[1].split("&")[0].split(",")]
            buf = io.BytesIO()
            from PIL import Image
            Image.new("RGB", (w, h), (90, 90, 90)).save(buf, "PNG")
            self.data = buf.getvalue()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def raise_for_status(self):
            pass

        def iter_content(self, n):
            yield self.data

    monkeypatch.setattr(requests, "get", lambda url, **kw: Resp(url))
    monkeypatch.setattr(aerial, "PAUSE_S", 0)

    def blocked(*a, **k):
        raise AssertionError("network request")
    return lambda: monkeypatch.setattr(requests, "get", blocked)


def test_refetch_with_a_covering_pinned_window_keeps_the_index(tmp_path, monkeypatch):
    block = _isolate(monkeypatch, tmp_path)
    aerial.fetch_town(_cfg(tmp_path))
    idx_path = aerial.source_dir("tt") / "index.json"
    before = idx_path.read_text()
    block()
    aerial.fetch_town(_cfg(tmp_path, lat=45.65 + 0.0009, margin=50.0))      # centre 100 m north, smaller margin: the old window covers it
    assert idx_path.read_text() == before
    aerial.Ortho("tt")


def test_refetch_with_an_uncovered_window_stops_with_a_clear_error(tmp_path, monkeypatch):
    import pytest
    block = _isolate(monkeypatch, tmp_path)
    aerial.fetch_town(_cfg(tmp_path))
    idx_path = aerial.source_dir("tt") / "index.json"
    before = idx_path.read_text()
    block()
    with pytest.raises(RuntimeError, match=r"tt: .*does not fit.*pinned window.*move the old folder aside"):
        aerial.fetch_town(_cfg(tmp_path, lat=45.65 + 0.0045))                  # 500 m north: not covered
    assert idx_path.read_text() == before


def test_ortho_refuses_an_index_bbox_that_differs_from_the_pin(tmp_path, monkeypatch):
    import json
    import pytest
    _isolate(monkeypatch, tmp_path)
    aerial.fetch_town(_cfg(tmp_path))
    aerial.Ortho("tt")
    idx_path = aerial.source_dir("tt") / "index.json"
    idx = json.loads(idx_path.read_text())
    idx["pieces"][0]["bbox"][1] -= 100.0
    idx["pieces"][0]["bbox"][3] -= 100.0
    idx_path.write_text(json.dumps(idx))
    with pytest.raises(RuntimeError, match="differ from SOURCES.json"):
        aerial.Ortho("tt")


def test_window_of_a_rectangle_is_the_rectangle_plus_margin_and_a_square_keeps_its_window():
    """Brief 101: `size_m` may be a pair. A square gives the window and the pieces of before (pinned names r_c)."""
    sq = aerial.window_bbox({"size_m": 9000, "buffer_m": 0, "aerial": {}}, 789750.06, 311999.96)
    assert sq == (785200.0, 307450.0, 794300.0, 316550.0)                       # the pinned window of Mamaia (brief 94)
    assert aerial.window_bbox({"size_m": [9000, 9000], "buffer_m": 0, "aerial": {}}, 789750.06, 311999.96) == sq
    ps = aerial.pieces(sq)
    assert len(ps) == 25 and ps[0][2] == (785200.0, 314730.0, 787020.0, 316550.0) and (ps[0][3], ps[0][4]) == (3640, 3640)    # p0_0 of the pin
    bb = aerial.window_bbox({"size_m": [5000, 15000], "buffer_m": 0, "aerial": {}}, 790000.0, 313300.0)
    assert bb == (787450.0, 305750.0, 792550.0, 320850.0)
    rp = aerial.pieces(bb)
    assert len(rp) == 24 and {c for _, c, *_ in rp} == {0, 1, 2} and {r for r, *_ in rp} == set(range(8))
    assert all(w <= aerial.MAX_PX and h <= aerial.MAX_PX for _, _, _, w, h in rp)
    assert sum(w * h for _, _, _, w, h in rp) == 10200 * 30200
    assert aerial.source_id({"id": "mamaia"}) == "mamaia" and aerial.source_id({"id": "mamaia", "aerial": {"source": "mamaia-v2"}}) == "mamaia-v2"


def test_ground_photo_of_a_rectangle_has_the_size_and_the_box_of_the_pair_and_a_square_keeps_its_int(monkeypatch):
    """Brief 100: `size_m` may be a pair [width, depth]. The image is depth rows by width columns, the box is the rectangle, `size` is the pair; a square keeps `size` as one number."""
    from io import BytesIO
    from types import SimpleNamespace
    from PIL import Image
    from pipeline import aerial
    e0 = n0 = 1000.0
    rgb = np.zeros((600, 400, 3), np.uint8)                  # window 200 m wide, 300 m deep, 0.5 m a pixel
    rgb[:, int((e0 + 10 - (e0 - 100)) / 0.5)] = 255          # a stripe at x = e0 + 10
    rgb[int((n0 + 150 - (n0 + 50)) / 0.5), :] = 200          # a line at y = n0 + 50
    fake = SimpleNamespace(rgb=rgb, px=0.5, xmin=e0 - 100, ymax=n0 + 150, files=["x"], date="2020")
    monkeypatch.setattr(aerial, "Ortho", lambda town_id: fake)
    r = aerial.ground_photo("t", e0, n0, [64.0, 200.0], px_m=2.0, quality=100)
    img = np.asarray(Image.open(BytesIO(r["webp"])).convert("RGB"))
    assert img.shape == (100, 32, 3) and r["size"] == [32, 100] and r["box"] == (-32.0, -100.0, 32.0, 100.0)
    assert int(np.argmax(img[..., 0].sum(0))) == 21           # x = +10 m: (10 + 32) / 2
    assert int(np.argmax(img[..., 0].sum(1))) == 25           # y = +50 m: (100 - 50) / 2
    sq = aerial.ground_photo("t", e0, n0, 64.0, px_m=2.0, quality=100)
    assert sq["size"] == 32 and sq["box"] == (-32.0, -32.0, 32.0, 32.0)
    import pytest
    with pytest.raises(RuntimeError, match="16,383"):
        aerial.ground_photo("t", e0, n0, [64.0, 40000.0], px_m=2.0)


def test_ground_photo_grade_modes_and_the_empty_region_of_the_service(monkeypatch):
    """Brief 100: `grade_mode` none keeps the pixels, neutral gives one white balance (a grey with a cast becomes grey); the flat 253 grey region of the service takes the water colour
    and does not count; a small pale patch stays."""
    from types import SimpleNamespace
    from pipeline import aerial
    rgb = np.zeros((600, 600, 3), np.uint8)
    rgb[...] = (100, 120, 90)
    rgb[:, :300] = (200, 180, 160)                                  # grey-ish ground with a cast
    rgb[:, 300:] = (253, 253, 253)                                 # the service has no photo here
    rgb[10:14, 10:14] = (253, 253, 253)                            # a pale roof: not a hole
    fake = SimpleNamespace(rgb=rgb, px=0.5, xmin=0.0, ymax=300.0, files=["x"], date="2020")
    monkeypatch.setattr(aerial, "Ortho", lambda town_id: fake)
    r = aerial.ground_photo("t", 150.0, 150.0, 300.0, px_m=2.0, quality=100, grade_mode="none")
    from io import BytesIO
    from PIL import Image
    img = np.asarray(Image.open(BytesIO(r["webp"])).convert("RGB")).astype(int)
    assert r["size"] == 150 and r["grade"] == {"mode": "none"}
    assert abs(r["nodata_share"] - 0.5) < 0.01 and np.abs(img[70, 20:60] - (200, 180, 160)).max() <= 4
    assert np.abs(img[70, 100] - aerial.NODATA_FILL).max() <= 4   # the hole: the water colour
    assert np.abs(img[5, 5] - (200, 180, 160)).max() <= 4                                                              # outside the roof patch
    n = aerial.ground_photo("t", 150.0, 150.0, 300.0, px_m=2.0, quality=100, grade_mode="neutral")
    g = n["grade"]
    assert g["mode"] == "neutral" and abs(g["pale_before"][0] - 200) < 1 and abs(g["pale_before"][1] - 180) < 1
    im = np.asarray(Image.open(BytesIO(n["webp"])).convert("RGB")).astype(int)
    assert abs(im[70, 40, 0] - im[70, 40, 1]) <= 3 and abs(im[70, 40, 1] - im[70, 40, 2]) <= 3      # the cast is gone
    import pytest
    with pytest.raises(ValueError):
        aerial.ground_photo("t", 150.0, 150.0, 300.0, px_m=2.0, grade_mode="x")


def test_ground_photo_modes_none_and_neutral_undo_the_roof_gain_and_palette_keeps_it(monkeypatch):
    """Brief 100: `aerial.grade.gain` is applied to the window when it loads (`Ortho`); the modes none and neutral undo it, the default palette mode does not (same bytes as before)."""
    from io import BytesIO
    from types import SimpleNamespace
    from PIL import Image
    from pipeline import aerial
    rgb = np.zeros((600, 600, 3), np.uint8)
    rgb[...] = (100, 90, 80)                                         # what the window holds after a gain of 0.5
    fake = SimpleNamespace(rgb=rgb, px=0.5, xmin=0.0, ymax=300.0, files=["x"], date="2020")
    monkeypatch.setattr(aerial, "Ortho", lambda town_id: fake)
    monkeypatch.setitem(aerial.GRADE, "t", [0.5, 0.5, 0.5])
    def px(mode):
        r = aerial.ground_photo("t", 150.0, 150.0, 300.0, px_m=2.0, quality=100, grade_mode=mode)
        return np.asarray(Image.open(BytesIO(r["webp"])).convert("RGB")).astype(int)[10, 10]
    assert np.abs(px("none") - (200, 180, 160)).max() <= 4
    assert np.abs(px("palette") - (100, 90, 80)).max() <= 4


def test_nodata_mask_measures_the_region_in_square_metres():
    """A white hall roof of 50 x 50 m is no hole at any pixel size; a region of 100 x 100 m is one at any pixel size."""
    from pipeline import aerial
    for px in (0.5, 1.0, 2.0):
        n = int(200 / px)
        for side, hole in ((50, False), (100, True)):
            empty = np.zeros((n, n), np.float32)
            empty[:int(side / px), :int(side / px)] = 1.0
            assert aerial.nodata_mask(empty, px).any() == hole


# ---- brief 105: a ground photo for each tile ----------------------------------------------------------------

def _tile_window(tmp_path, monkeypatch, gain=None):
    """A pinned window of 700 m x 700 m at 0.5 m in two pieces, for a scene of 600 m with tiles of 200 m at (350, 350): tile (i, j) covers the source pixels from 100 + 400 i, 100 + 400 j.
    The colour changes slowly, so that WebP keeps it. The service is empty (253) east of x = 430; tile (0, 0) has one marker stripe."""
    import json
    from types import SimpleNamespace
    from PIL import Image
    from pipeline import aerial
    x, y = np.meshgrid(np.arange(1400), np.arange(1400))
    rgb = np.dstack([60 + x // 12, 60 + y // 12, np.full_like(x, 100)]).astype(np.uint8)
    rgb[:, 860:] = 253                        # from x = 430: the east 40 pixels of column 1 and all of column 2 (x 450 to 650)
    rgb[100:140, 100:500] = 200               # the north edge of tile (0, 0): row 0 of its image
    folder = tmp_path / "t"
    folder.mkdir()
    parts = []
    for name, c0, c1 in (("p0_0.png", 0, 700), ("p0_1.png", 700, 1400)):
        Image.fromarray(rgb[:, c0:c1]).save(folder / name)
        parts.append({"file": name, "bbox": [c0 * 0.5, 0.0, c1 * 0.5, 700.0], "w": c1 - c0, "h": 1400})
    (folder / "index.json").write_text(json.dumps({"bbox": [0.0, 0.0, 700.0, 700.0], "px_m": 0.5, "pieces": parts}))
    monkeypatch.setattr(aerial, "source_dir", lambda town_id: folder)
    whole = np.clip(np.rint(rgb * np.array(gain or [1, 1, 1], np.float32)), 0, 255).astype(np.uint8)
    monkeypatch.setattr(aerial, "Ortho", lambda town_id: SimpleNamespace(rgb=whole, px=0.5, xmin=0.0, ymax=700.0, files=["x"], date="2020"))
    if gain:
        monkeypatch.setitem(aerial.GRADE, "t", gain)
    return aerial


def _webp(data):
    from io import BytesIO
    from PIL import Image
    return np.asarray(Image.open(BytesIO(data)).convert("RGB")).astype(float)


def test_ground_tiles_lie_on_the_tile_squares_with_row_0_north_and_a_tile_without_photo_has_no_file(tmp_path, monkeypatch):
    from pipeline.tiles import Tiling
    aerial = _tile_window(tmp_path, monkeypatch)
    whole = aerial.ground_photo("t", 350.0, 350.0, 600.0, px_m=2.0, quality=100, grade_mode="none")
    tiles = aerial.ground_tiles("t", whole["cut"], Tiling(600.0, 200.0), 0.5, quality=100)
    assert sorted(tiles) == ["0_0", "0_1", "0_2", "1_0", "1_1", "1_2"]          # the column x 450 to 650 is empty
    a = _webp(tiles["0_0"])
    assert a.shape == (400, 400, 3)
    assert np.abs(a[10, 200] - 200).max() <= 4 and np.abs(a[60, 200, 2] - 100) <= 4            # the marker is at the north edge
    b = _webp(tiles["0_1"])                                                                     # the next tile to the south starts 400 source pixels further down
    assert abs(b[200, 200, 1] - (60 + (100 + 400 + 200) // 12)) <= 4 and abs(b[200, 200, 0] - (60 + 300 // 12)) <= 4
    assert np.abs(_webp(tiles["1_0"])[200, 399] - aerial.NODATA_FILL).max() <= 4               # x = 430 to 450: the hole takes the water colour
    shifted = aerial.ground_photo("t", 350.0, 350.0, 600.0, px_m=2.0, quality=100, grade_mode="none", shift=(2.0, -2.0))
    s = _webp(aerial.ground_tiles("t", shifted["cut"], Tiling(600.0, 200.0), 0.5, quality=100)["0_1"])
    assert abs(s[200, 200, 0] - (60 + (300 + 4) // 12)) <= 4 and abs(s[200, 200, 1] - (60 + (700 + 4) // 12)) <= 4


@pytest.mark.parametrize("mode", ["neutral", "palette", "none"])
def test_a_ground_tile_has_the_colour_of_the_whole_photo(tmp_path, monkeypatch, mode):
    from pipeline.tiles import Tiling
    aerial = _tile_window(tmp_path, monkeypatch, gain=[0.9, 0.8, 0.85])
    ref = None
    if mode == "palette":
        ref = np.zeros((64, 64, 4), np.uint8)
        ref[..., :3], ref[:, :32, 3] = (110, 140, 100), 255
    r = aerial.ground_photo("t", 350.0, 350.0, 600.0, px_m=2.0, quality=100, grade_mode=mode, reference=ref)
    assert "_curve" not in (r["grade"] or {})
    whole = _webp(r["webp"])
    tile = _webp(aerial.ground_tiles("t", r["cut"], Tiling(600.0, 200.0), 0.5, quality=100)["1_1"])
    mean4 = tile.reshape(100, 4, 100, 4, 3).mean((1, 3))                  # 4 x 4 tile pixels = 1 pixel of the whole photo
    diff = np.abs(mean4 - whole[100:200, 100:200])[:, :90]                # west of the empty area
    assert diff.mean() < 1.5 and np.percentile(diff, 99) <= 4, (diff.mean(), diff.max())


def test_the_knee_of_the_neutral_tone_keeps_the_detail_of_pale_ground():
    """Without the knee, 215 to 255 all become white at a gain of 1.25. With it the curve rises to the end, does not touch the tones under the knee and has no step."""
    x = np.repeat(np.arange(256.0)[:, None], 3, 1)
    gain = np.array([1.25, 1.0, 0.9])
    plain, y = aerial._tone(x, gain, 0.9), aerial._tone(x, gain, 0.9, 140.0)
    assert plain[215, 0] == 255 and y[215, 0] < 240 and abs(y[255, 0] - 255) < 1e-6
    assert (np.diff(y, axis=0) > 0).all() and np.diff(y[:, 0]).max() < 6
    assert np.allclose(y[plain < 140], plain[plain < 140])
    grey = aerial._tone(np.array([[160.0, 200.0, 200.0 / 0.9]]), gain, 0.9, 140.0)                       # three channels that the gain makes equal stay equal
    assert np.ptp(grey) < 1e-6
    low = np.array([1.0, 0.9, 0.8])
    assert np.allclose(aerial._tone(x, low, 0.9, 140.0), aerial._tone(x, low, 0.9))                      # nothing clips: no bend


# ---- brief 109: the ground photo follows a smooth shift field ---------------------------------------------------

def _photo_scene(tmp_path, monkeypatch, drift, east_limit=600.0):
    """A pinned window of 1,300 m at 0.5 m, centre (650, 650), for a scene of 1,200 m. Buildings of 14 m on a grid of 40 m, west of `east_limit`; the image
    holds each building `drift(x)` = (east, north) metres away from its outline. Return (aerial, window, outlines, image without drift)."""
    import json
    from PIL import Image
    n = 2600
    img, true = np.full((n, n, 3), 110, np.uint8), np.full((n, n, 3), 110, np.uint8)
    o = FakeOrtho(img, ymax=1300.0)
    outlines = []
    for i, x in enumerate(range(-570, 560, 40)):
        for j, y in enumerate(range(-570, 560, 40)):
            if x >= east_limit:
                continue
            x2, y2 = x + (j % 3) * 5, y + (i % 4) * 4          # not one lattice: a lattice gives false peaks one period away
            p = box(x2, y2, x2 + 14, y2 + 14)
            outlines.append((p.exterior, 9.0))
            colour = (170 + ((i + j) % 3) * 20, 90 + ((i * j) % 5) * 10, 60)
            dx, dy = drift(x2 + 7)
            paint(img, o, box(x2 + 650 + dx, y2 + 650 + dy, x2 + 664 + dx, y2 + 664 + dy), colour)
            paint(true, o, box(x2 + 650, y2 + 650, x2 + 664, y2 + 664), colour)
    folder = tmp_path / "t"
    folder.mkdir()
    Image.fromarray(img).save(folder / "p0_0.png")
    (folder / "index.json").write_text(json.dumps({"bbox": [0.0, 0.0, 1300.0, 1300.0], "px_m": 0.5, "pieces": [{"file": "p0_0.png", "bbox": [0.0, 0.0, 1300.0, 1300.0], "w": n, "h": n}]}))
    monkeypatch.setattr(aerial, "source_dir", lambda town_id: folder)
    monkeypatch.setattr(aerial, "Ortho", lambda town_id: o)
    return aerial, o, outlines, true


def _encode(a):
    from io import BytesIO
    from PIL import Image
    buf = BytesIO()
    Image.fromarray(np.rint(a).astype(np.uint8)).save(buf, "WEBP", quality=100, method=6)
    return buf.getvalue()


def _drift(x):
    return 1.0 + 3.0 * np.clip((x + 400) / 800, 0, 1), -2.0          # east 1 m in the west, 4 m in the east, 0.4 m for 100 m


def test_photo_field_corrects_a_drift_in_the_whole_photo_and_in_the_tiles(tmp_path, monkeypatch):
    from pipeline.tiles import Tiling
    aerial, o, outlines, true = _photo_scene(tmp_path, monkeypatch, _drift)
    field = aerial.photo_field(o, outlines, 650.0, 650.0, 1200.0)
    assert field is not None and aerial.field_slope(field)[0] <= aerial.PHOTO_MAX_SLOPE
    x = np.array([-500.0, 0.0, 500.0])
    dx, dy = field.at(x, np.zeros(3))
    assert np.abs(dx - _drift(x)[0]).max() < 0.5 and np.abs(dy + 2.0).max() < 0.5, (dx, dy)
    ideal = true[100:2500, 100:2500].astype(float)                       # the scene square without drift
    ideal2 = _webp(_encode(ideal.reshape(600, 4, 600, 4, 3).mean((1, 3))))          # the same compression as the result, so that its own error cancels
    fixed = aerial.ground_photo("t", 650.0, 650.0, 1200.0, px_m=2.0, quality=100, grade_mode="none", field=field)
    one = aerial.ground_photo("t", 650.0, 650.0, 1200.0, px_m=2.0, quality=100, grade_mode="none", shift=(2.5, -2.0))
    assert fixed["shift_field"] == field.to_stats() and "shift_field" not in one and "field" not in one["cut"]
    luma = lambda a: a @ aerial.LUM
    wrong = lambda got, want: (np.abs(luma(got) - luma(want)) > 20).mean()          # share of pixels that hold a roof where the ground is, or the reverse
    for part in (slice(0, 150), slice(450, 600)):
        e = lambda r: wrong(_webp(r["webp"])[:, part], ideal2[:, part])
        assert e(fixed) < 0.4 * e(one), (e(fixed), e(one))
    tiles = aerial.ground_tiles("t", fixed["cut"], Tiling(1200.0, 400.0), 0.5, quality=100)
    plain = aerial.ground_tiles("t", one["cut"], Tiling(1200.0, 400.0), 0.5, quality=100)
    for tid, i in (("0_1", 0), ("2_1", 2)):
        e = lambda t: wrong(_webp(t[tid]), ideal[800:1600, i * 800:(i + 1) * 800])
        assert e(tiles) < 0.4 * e(plain), (tid, e(tiles), e(plain))


def test_two_tiles_of_a_shift_field_agree_at_their_border(tmp_path, monkeypatch):
    """Each pixel is a function of its place only: two tiles together hold the same pixels as one tile of both."""
    aerial, o, _, _ = _photo_scene(tmp_path, monkeypatch, _drift)
    field = aerial.ShiftField(-600.0, -600.0, 400.0, 400.0, [[-1.3, 0.4, 2.1]] * 3, [[0.0, 0.0, 0.0], [1.7, 0.9, -0.6], [-2.2, 0.3, 1.1]])
    origin = (650.0, 650.0, 0.0, 1300.0, 0.5)
    window = lambda c, r, w, h: o.rgb[r:r + h, c:c + w]
    both, _ = aerial._warp(window, (2600, 2600), field, -100.0, 100.0, 400, 200, origin)
    west, _ = aerial._warp(window, (2600, 2600), field, -100.0, 100.0, 200, 200, origin)
    east, _ = aerial._warp(window, (2600, 2600), field, 0.0, 100.0, 200, 200, origin)
    assert np.abs(both - np.concatenate([west, east], axis=1)).max() < 0.05


def test_a_constant_shift_field_gives_the_pixels_of_the_one_shift(tmp_path, monkeypatch):
    from pipeline.tiles import Tiling
    aerial = _tile_window(tmp_path, monkeypatch, gain=[0.9, 0.8, 0.85])
    field = aerial.ShiftField(-300.0, -300.0, 300.0, 300.0, np.full((2, 2), 2.0), np.full((2, 2), -2.0))
    a = aerial.ground_photo("t", 350.0, 350.0, 600.0, px_m=2.0, quality=100, grade_mode="neutral", shift=(2.0, -2.0))
    b = aerial.ground_photo("t", 350.0, 350.0, 600.0, px_m=2.0, quality=100, grade_mode="neutral", shift=(2.0, -2.0), field=field)
    assert a["webp"] == b["webp"] and a["nodata_share"] == b["nodata_share"]
    assert aerial.ground_tiles("t", a["cut"], Tiling(600.0, 200.0), 0.5) == aerial.ground_tiles("t", b["cut"], Tiling(600.0, 200.0), 0.5)


def test_photo_field_keeps_the_nearest_value_over_an_empty_area_without_a_step(tmp_path, monkeypatch):
    aerial, o, outlines, _ = _photo_scene(tmp_path, monkeypatch, _drift, east_limit=0.0)
    field = aerial.photo_field(o, outlines, 650.0, 650.0, 1200.0)
    assert aerial.field_slope(field)[0] <= aerial.PHOTO_MAX_SLOPE
    x = np.arange(0.0, 601.0, 10.0)
    dx, dy = field.at(x, np.full_like(x, 100.0))
    assert np.abs(np.diff(dx)).max() <= 0.1 and np.abs(np.diff(dy)).max() <= 0.1      # 1 m for 100 m
    assert abs(dx[-1] - 1.9) < 0.4 and abs(dy[-1] + 2.0) < 0.4, (dx[0], dx[-1])      # the drift at the nearest fitted blocks (x about -150), far out: no step back


def test_photo_field_gives_none_with_too_few_blocks(tmp_path, monkeypatch, caplog):
    aerial, o, outlines, _ = _photo_scene(tmp_path, monkeypatch, _drift, east_limit=-300.0)
    few = [(r, h) for r, h in outlines if r.centroid.y < -300]
    with caplog.at_level("INFO", logger="pipeline"):
        assert aerial.photo_field(o, few, 650.0, 650.0, 1200.0) is None
    assert "the one shift is used" in caplog.text
    assert aerial.photo_field(o, [(r, aerial.FIT_MAX_HEIGHT_M + 1) for r, _ in outlines], 650.0, 650.0, 1200.0) is None      # tall buildings do not count


def test_the_manifest_holds_the_shift_field(tmp_path):
    from pipeline.export import _write_ortho
    ortho = {"webp": b"x", "px_m": 2.0, "size": 4, "quality": 80, "box": (-4, -4, 4, 4), "shift_m": [1.0, 2.0]}
    plain, with_field = {"files": {}}, {"files": {}}
    _write_ortho(tmp_path, plain, ortho)
    stats = aerial.ShiftField(-4, -4, 4, 4, np.zeros((2, 2)), np.ones((2, 2))).to_stats()
    _write_ortho(tmp_path, with_field, {**ortho, "shift_field": stats})
    assert "shift_field" not in plain["files"]["ortho"] and with_field["files"]["ortho"]["shift_field"] == stats


def test_sea_fill_continues_the_sea_colour_without_a_step():
    """Contract v2.53: a hole takes the colour of the sea beside it; land and a breakwater keep the photo."""
    import shapely
    ny, nx, px = 600, 800, 2.0
    img = np.empty((ny, nx, 3), np.uint8)
    img[:300], img[300:] = (20, 50, 70), (60, 90, 100)          # two flights with other sea colours
    img[:, :100] = (200, 180, 160)                              # land in the west
    img[290:300, 100:600] = (150, 146, 136)                     # a breakwater up to the hole
    nodata = np.zeros((ny, nx), bool)
    nodata[:, 500:] = True
    img[nodata] = 253
    sea = shapely.box(-600, -600, 800, 600).difference(shapely.box(-600, 0, 400, 20))
    f = aerial.sea_fill(img, nodata, px, sea, (-800.0, 600.0))
    out = aerial._blend_fill(img, f, np.arange(ny) + 0.5, np.arange(nx) + 0.5)
    assert np.array_equal(out[:, :380], img[:, :380])           # farther than the feather
    assert np.array_equal(out[290:300, :494], img[290:300, :494])      # up to the fringe (10 m) of the hole
    for row, colour in ((50, (20, 50, 70)), (550, (60, 90, 100))):
        assert np.abs(out[row, 380:520].astype(int) - colour).max() <= 6
    assert np.abs(np.diff(out[:, 500:].astype(int), axis=0)).max() <= 3 and np.abs(np.diff(out[50].astype(int), axis=0))[380:].max() <= 3
    assert out[:, 500:].max() <= 105                            # no land, no rock and no white in the hole
    assert aerial.sea_fill(img, nodata, px, shapely.box(-800, -600, -700, 600), (-800.0, 600.0)) is None


def test_a_fixed_neutral_gain_gives_two_scenes_the_same_colours():
    rng = np.random.default_rng(1)
    shared = rng.integers(90, 200, (20, 20, 3), dtype=np.uint8)
    scenes = [np.concatenate([shared, np.full((40, 20, 3), v, np.uint8)]) for v in (110, 230)]      # the same strip beside different ground
    own = [aerial.grade_neutral(s, np.ones(s.shape[:2], bool))[0][:20] for s in scenes]
    fixed = [aerial.grade_neutral(s, np.ones(s.shape[:2], bool), [1.2, 1.1, 1.3])[0][:20] for s in scenes]
    assert not np.array_equal(own[0], own[1])
    assert np.array_equal(fixed[0], fixed[1])


def test_a_landmark_edit_moves_neither_the_shift_nor_other_roofs():
    """Project audit 2026-12-24, item 5: the fit, the field, the ranks and the votes use the buildings before the replacement."""
    o, polys, e0, n0 = _drift_image(lambda x: 1.0 if x < 40 else 3.0)

    def run(replaced):
        stable = [Building(fid=k, osm=f"way/{k}", poly=p, height_m=9.0) for k, p in enumerate(polys, start=1)]
        hall = Building(fid=replaced[0] + 1, osm="way/hall", poly=box(-60, -60, 40, 40), kind="landmark", model=object())
        finished = [b for i, b in enumerate(stable) if i not in replaced] + [hall]
        stats = aerial.apply_roof_colour(finished, e0, n0, "t-stable", ortho=o, stable=stable)
        assert hall.aerial is None and stats["buildings"] == len(finished) - 1
        return stats, {b.osm: (b.aerial.method, b.aerial.family, b.aerial.rank) for b in finished if b.aerial}

    s1, roofs1 = run(range(0, 1))
    s2, roofs2 = run(range(20, 60))
    assert s1.get("shift_field") and (s1["shift_m"], s1["fit"], s1["shift_field"]) == (s2["shift_m"], s2["fit"], s2["shift_field"])
    common = roofs1.keys() & roofs2.keys()
    assert len(common) > 90 and all(roofs1[k] == roofs2[k] for k in common)


def test_ground_photo_refuses_a_pixel_that_is_no_multiple_of_the_source(monkeypatch):
    """Brief 148: 0.625 m from a 0.5 m source was rounded to 0.5 m, so Buzău showed 1600 m of photo over 2000 m."""
    from types import SimpleNamespace

    import numpy as np
    import pytest
    from pipeline import aerial
    fake = SimpleNamespace(rgb=np.zeros((200, 200, 3), np.uint8), px=0.5, xmin=0.0, ymax=100.0, files=[], date="d")
    monkeypatch.setattr(aerial, "Ortho", lambda town_id: fake)
    for bad in (0.625, 0.25, 0.75):
        with pytest.raises(ValueError, match="no multiple of the source pixel"):
            aerial.ground_photo("t", 50.0, 50.0, 60.0, px_m=bad, grade_mode="none")
    assert aerial.ground_photo("t", 50.0, 50.0, 60.0, px_m=1.0, grade_mode="none")["size"] == 60


def test_another_provider_has_its_own_folder_pins_grid_and_credit(tmp_path, monkeypatch):
    """Contract v2.71: `aerial.source: <provider>/<town>`; the MApN names and URL stay as they were."""
    import json
    from pipeline import fetch
    _isolate(monkeypatch, tmp_path)
    y = tmp_path / "yy.yaml"
    y.write_text("id: yy\ncentre: {lon: 110.369, lat: -7.7922}\nsize_m: [1000, 2000]\nbuffer_m: 0\ncrs: 'EPSG:32749'\naerial: {source: big-ctsrt-2015/yy}\n")
    index = aerial.fetch_town(y)
    assert len(index) == 6 and all(p["w"] <= 2048 and p["h"] <= 2048 for p in index)
    folder = aerial.source_dir("big-ctsrt-2015/yy")
    assert folder.parent.name == "big-ctsrt-2015" and json.loads((folder / "index.json").read_text())["crs"] == "EPSG:32749"
    pins = fetch._read(fetch.SOURCES / "SOURCES.json")
    pin = pins["big-ctsrt-2015-yy-p0_0.png"]
    assert "imageSR=32749" in pin["url"] and "exportImage" in pin["url"] and "none stated" in pin["licence"]
    ortho = aerial.Ortho("big-ctsrt-2015/yy")
    assert ortho.xmin < 430428 < ortho.xmax and ortho.rgb.shape == (4200, 2200, 3)
    entry = aerial.credit_entry({"dataset": aerial.BIG.dataset, "image_date": "2013-2015", "fetched": "x", "pinned": ["a"], "ground_photo": {"px_m": 2}})
    assert "Badan Informasi Geospasial" in entry["credit"] and "CC BY" not in entry["licence"] and "MApN" not in str(entry)
    assert aerial.source_dir("brasov").parent.name == "mapn-rgbs42s70" and aerial.pin_name("brasov", "p0_0.png") == "mapn-rgbs42s70-brasov-p0_0.png"
    assert aerial._piece_url((1, 2, 3, 4), 5, 6) == aerial.SERVICE + "/export?bbox=1.00,2.00,3.00,4.00&bboxSR=3844&imageSR=3844&size=5,6&format=png24&f=image"


def test_an_unknown_provider_and_a_foreign_grid_without_a_provider_are_refused(tmp_path):
    with pytest.raises(ValueError, match="unknown orthophoto provider"):
        aerial.provider("nobody/yy")
    y = tmp_path / "yy.yaml"
    y.write_text("id: yy\ncentre: {lon: 110.369, lat: -7.7922}\nsize_m: 1000\nbuffer_m: 0\ncrs: 'EPSG:32749'\n")
    with pytest.raises(ValueError, match="<provider>/<town>"):
        aerial.fetch_town(y)


def test_haze_is_an_offset_before_the_gain_and_needs_a_gain():
    """Contract v2.71, `aerial.grade.haze`."""
    px = np.array([[[107, 103, 118], [40, 34, 58], [255, 255, 255]]], np.uint8)
    out = aerial._dehaze(px, ([40, 34, 58], None), [1.642, 1.594, 1.833])
    assert out[0, 0].tolist() == [110, 110, 110] and out[0, 1].tolist() == [0, 0, 0] and out[0, 2].tolist() == [255, 255, 255]
    aerial.set_grade("hz", {"haze": [1, 2, 3], "gain": [1, 1, 1]})
    assert aerial.HAZE["hz"] == ([1, 2, 3], None)
    aerial.set_grade("hz", None)
    assert "hz" not in aerial.HAZE and "hz" not in aerial.GRADE
    with pytest.raises(ValueError, match="needs aerial.grade.gain"):
        aerial.set_grade("hz", {"haze": [1, 2, 3]})


def test_a_given_field_moves_the_roof_samples():
    """Contract v2.71, `aerial.roof_shift: field`: the red roof lies 14 m east of its outline, on grey ground."""
    ortho = FakeOrtho(np.full((400, 400, 3), 128, np.uint8))
    paint(ortho.rgb, ortho, box(94, 80, 106, 92), (190, 95, 70))
    fam = {}
    for name, f in (("field", aerial.ShiftField(0, 0, 200, 200, [[14.0]], [[0.0]])), ("none", None)):
        b = SimpleNamespace(fid=1, poly=box(80, 80, 92, 92), height_m=6.0, kind="building", model=None, aerial=None)
        aerial.apply_roof_colour([b], 0.0, 0.0, "ff", ortho=ortho, field=f)
        fam[name] = b.aerial.family
    assert fam == {"field": "red", "none": "grey"}


def test_the_haze_map_changes_slowly_and_a_window_reads_the_same_pixels_as_the_whole():
    """Contract v2.71, `aerial.grade.haze_map`."""
    rgb = np.random.default_rng(2).integers(0, 256, (600, 400, 3), dtype=np.uint8)
    grid = np.zeros((3, 2, 3), np.float32)
    flat = ([40, 34, 58], None)
    assert np.abs(aerial._dehaze(rgb, (flat[0], grid), [1.6, 1.6, 1.8], size=(400, 600)).astype(int) - aerial._dehaze(rgb, flat, [1.6, 1.6, 1.8])).max() <= 1
    grid[:, 1, 2] = 10          # the east half has more blue haze
    whole = aerial._dehaze(rgb, (flat[0], grid), [1.6, 1.6, 1.8], size=(400, 600))
    part = aerial._dehaze(rgb[130:560, 90:350], (flat[0], grid), [1.6, 1.6, 1.8], 90, 130, (400, 600))
    assert (part == whole[130:560, 90:350]).all()
    grey = np.full((600, 400, 3), 120, np.uint8)
    out = aerial._dehaze(grey, (flat[0], grid), [1.6, 1.6, 1.8], size=(400, 600)).astype(int)
    assert out[300, 0, 2] - out[300, 399, 2] == 18 and out[300, 0, 0] == out[300, 399, 0]


def test_violet_clay_is_brown_only_with_clay_a():
    """Contract v2.71, `aerial.clay_a`."""
    s = {"clean": 200, "rgb": [1, 1, 1], "veg": 0.0, "shadow": 0.0, "lum_iqr": 10.0, "lab_lit": [55, 7, -2], "lab_hi": [52.0, 7.0, -2.0]}
    assert aerial.judge(s)[0] == "grey" and aerial.judge(s, 6)[0] == "brown"
    assert aerial.judge({**s, "lab_hi": [55.0, 2.0, 0.0]}, 6)[0] == "grey"          # real grey
    assert aerial.judge({**s, "lab_hi": [55.0, 7.0, -8.0]}, 6)[0] != "brown"        # blue metal
