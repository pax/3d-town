"""Refinery objects (brief 116): the tank look, the open basins and a few skyline models.

Three independent switches, each off by default:
- town.yaml `industry: {tanks: true}`: a round outline with `man_made=storage_tank|silo|gasometer` gets the tank look (light
  wall, low cone or flat top, no tile colour). It stays a building.
- `overrides/basins.yaml`: reviewed OSM outlines that are open basins. They leave the buildings and become a low rim.
- `overrides/industry.yaml`: reviewed chimneys, flares, cooling towers, spheres and vessels (upright or horizontal). Not buildings.

Model frame: (east, north, up) in metres from the base point; `mesh` turns it into scene axes (x east, y up, z -north)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml

from . import cranes as cranes_mod

TANK_TAGS = ("storage_tank", "silo", "gasometer")
ROUND_ISO = 0.90        # isoperimetric ratio: a square has 0.79, a hexagon 0.91
ROUND_RADII = 0.85      # shortest over longest distance from the centroid to a vertex
TANK_TONES = [((232, 232, 228), (222, 222, 218)), ((212, 214, 212), (200, 202, 202)), ((196, 198, 196), (182, 184, 184))]   # (wall, roof)
TANK_FLAT_M = 40.0      # a wider tank has a flat top (floating roof); a narrower one a low cone
TANK_CONE_DEG, TANK_RISE_M = 12.0, 2.0

KINDS = ("chimney", "flare", "cooling_tower", "sphere", "vessel")
COLOURS = {"white": (228, 228, 222), "grey": (164, 164, 158), "silver": (196, 200, 202), "concrete": (188, 182, 170),
           "dark": (96, 92, 88), "red": (172, 66, 50), "rust": (150, 98, 68),
           "tan": (188, 154, 108)}
MOUTH = (46, 44, 42)
BAND_WHITE, BAND_RED = (230, 228, 222), (178, 58, 46)
OVERVIEW_MIN_HEIGHT_M = 30.0
FOOT_M = 1.0                        # every model reaches this far into the ground
RIM_UP_M, RIM_DOWN_M, RIM_WIDTH_M = 1.2, 0.8, 1.5
RIM_RGB = (186, 180, 168)
KEYS = {"kind", "at", "height_m", "diameter_m", "colour", "bands", "bearing", "length_m", "osm", "source", "assumed"}


def is_round(poly):
    """True for a near-circular outline without holes: the shape decides, not the tag alone."""
    if poly.geom_type != "Polygon" or poly.interiors or len(poly.exterior.coords) - 1 < 8:
        return False
    if 4 * np.pi * poly.area / poly.exterior.length ** 2 < ROUND_ISO:
        return False
    c = poly.centroid
    r = np.hypot(*(np.array(poly.exterior.coords)[:-1] - (c.x, c.y)).T)
    return bool(r.min() >= ROUND_RADII * r.max())


def is_tank(tags, poly):
    return (tags or {}).get("man_made") in TANK_TAGS and is_round(poly)


def tank_colours(fid, seed):
    """(wall, roof) of a tank: one of three light tones."""
    return TANK_TONES[int(np.random.default_rng([seed, fid, 116]).integers(len(TANK_TONES)))]


# ---- reviewed lists ------------------------------------------------------------------------------------------------

def _records(path, key):
    path = Path(path)
    if not path.exists():
        return path, []
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    records = doc.get(key) if isinstance(doc, dict) else None
    if not isinstance(records, list):
        raise ValueError(f"{path}: the file needs a list `{key}:`")
    return path, records


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(v)


def load_industry(path, half=None):
    """The records of `industry.yaml`, checked. An absent file gives []. A bad record raises ValueError with the file, the
    record number and the reason. `half`: (half width, half depth) of the scene; `at` must lie in it."""
    path, records = _records(path, "objects")
    for n, r in enumerate(records, 1):
        def bad(reason):
            raise ValueError(f"{path}: object {n}: {reason}")
        if not isinstance(r, dict):
            bad("the record is not a mapping")
        if set(r) - KEYS:
            bad(f"unknown key {sorted(set(r) - KEYS)}")
        kind = r.get("kind")
        if kind not in KINDS:
            bad(f"kind must be one of {', '.join(KINDS)}, not {kind!r}")
        at = r.get("at")
        if not (isinstance(at, list) and len(at) == 2 and all(_number(v) for v in at)):
            bad(f"at must be [x, y] in local metres, not {at!r}")
        if half is not None and (abs(at[0]) > half[0] or abs(at[1]) > half[1]):
            bad(f"at {at} lies outside the scene")
        for key in ("height_m", "diameter_m"):
            if not (_number(r.get(key)) and r[key] > 0):
                bad(f"{key} must be a positive number, not {r.get(key)!r}")
        if r.get("colour") not in COLOURS:
            bad(f"colour must be one of {', '.join(COLOURS)}, not {r.get('colour')!r}")
        if not r.get("source"):
            bad("source is missing")
        if "bands" in r and (kind not in ("chimney", "flare") or not (isinstance(r["bands"], int) and 2 <= r["bands"] <= 7)):
            bad("bands is a count from 2 to 7, for a chimney or a flare only")
        if kind == "vessel" and ("bearing" in r or "length_m" in r):       # horizontal; without both keys the vessel stands upright
            if not (_number(r.get("bearing")) and 0 <= r["bearing"] < 360):
                bad(f"a horizontal vessel needs a bearing from 0 to 359, not {r.get('bearing')!r}")
            if not (_number(r.get("length_m")) and r["length_m"] > 0):
                bad(f"a horizontal vessel needs a positive length_m, not {r.get('length_m')!r}")
        elif kind != "vessel" and ("bearing" in r or "length_m" in r):
            bad("bearing and length_m are for the kind vessel only")
        if (kind == "sphere" or "length_m" in r) and r["height_m"] < r["diameter_m"]:
            bad("height_m is the top above the ground: it must be at least diameter_m")
    return records


def load_basins(path):
    """{OSM id: water (bool)} of `basins.yaml`. An absent file gives {}."""
    path, records = _records(path, "basins")
    out = {}
    for n, r in enumerate(records, 1):
        def bad(reason):
            raise ValueError(f"{path}: basin {n}: {reason}")
        if not isinstance(r, dict) or set(r) - {"osm", "water", "why"}:
            bad("a record is a mapping with the keys osm, water, why")
        if not str(r.get("osm", "")).startswith(("way/", "relation/")):
            bad(f"osm must be way/<id> or relation/<id>, not {r.get('osm')!r}")
        if not isinstance(r.get("water"), bool) or not r.get("why"):
            bad("water must be true or false, and why must say what the photo shows")
        if r["osm"] in out:
            bad(f"{r['osm']} is listed twice")
        out[r["osm"]] = r["water"]
    return out


def take_out(items, basins, objects):
    """Remove the basins and the outlines that an object of `industry.yaml` replaces (`osm: way/…`) from the building items.
    Return (items, [(polygon, water)] of the basins). An id that matches nothing raises."""
    replaced = {r["osm"] for r in objects if str(r.get("osm", "")).startswith(("way/", "relation/"))}
    found = {it["osm"] for it in items}
    missing = (set(basins) | replaced) - found
    if missing:
        raise ValueError(f"basins.yaml / industry.yaml: OSM ids not in the scene: {sorted(missing)}")
    rims = [(it["poly"], basins[it["osm"]]) for it in items if it["osm"] in basins]
    return [it for it in items if it["osm"] not in basins and it["osm"] not in replaced], rims


def rim_inner(poly):
    """The outline moved RIM_WIDTH_M towards its centroid, with the same vertex count (basins are circles and squares)."""
    c = np.array(poly.centroid.coords[0])
    p = np.array(poly.exterior.coords)[:-1] - c
    r = np.hypot(*p.T)
    return c + p * np.maximum(1 - RIM_WIDTH_M / r, 0.5)[:, None]


def rim_mesh(poly, terrain):
    """A low wall round one basin: outer face, top and inner face. Scene axes; each face has its own vertices."""
    from shapely.geometry.polygon import orient
    poly = orient(poly, 1.0)
    out_xy, in_xy = np.array(poly.exterior.coords)[:-1], rim_inner(poly)
    g = terrain.height(out_xy[:, 0], out_xy[:, 1])
    top, low = g + RIM_UP_M, g - RIM_DOWN_M
    pt = lambda xy, h, k: (xy[k, 0], h[k], -xy[k, 1])
    verts, faces = [], []
    for k in range(len(out_xy)):
        j = (k + 1) % len(out_xy)
        for quad in ((pt(out_xy, low, k), pt(out_xy, low, j), pt(out_xy, top, j), pt(out_xy, top, k)),
                     (pt(out_xy, top, k), pt(out_xy, top, j), pt(in_xy, top, j), pt(in_xy, top, k)),
                     (pt(in_xy, top, k), pt(in_xy, top, j), pt(in_xy, low, j), pt(in_xy, low, k))):
            n = len(verts)
            verts += quad
            faces += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    return np.array(verts, float), np.array(faces), np.tile(np.array(RIM_RGB, np.uint8), (len(verts), 1))


# ---- models --------------------------------------------------------------------------------------------------------

class _Mesh:
    def __init__(self):
        self.v, self.f, self.c, self.n = [], [], [], 0

    def add(self, verts, faces, rgb):
        verts = np.asarray(verts, float)
        self.v.append(verts)
        self.f.append(np.asarray(faces, int) + self.n)
        self.c.append(np.tile(np.array(rgb, np.uint8), (len(verts), 1)))
        self.n += len(verts)


def _ring(n, r, h):
    a = 2 * np.pi * np.arange(n) / n
    return np.column_stack([r * np.cos(a), r * np.sin(a), np.full(n, float(h))])


def _revolve(m, n, profile, colours, inward=False):
    """Bands of a surface of revolution round the up axis. `profile`: [(radius, height)], `colours`: one for each band.
    Neighbour bands of one colour share a ring (smooth shading); a colour change and a radius of 0 are handled."""
    rings, rgb = [], None
    for (r0, h0), (r1, h1), c in zip(profile[:-1], profile[1:], colours):
        if c != rgb:
            if rings:
                _flush(m, n, rings, rgb, inward)
            rings, rgb = [(r0, h0)], c
        rings.append((r1, h1))
    _flush(m, n, rings, rgb, inward)


def _flush(m, n, rings, rgb, inward):
    verts = np.concatenate([_ring(n, r, h) for r, h in rings])
    faces = []
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            c, d = a + n, b + n
            if rings[i][0] > 1e-9:
                faces.append((a, b, d))
            if rings[i + 1][0] > 1e-9:
                faces.append((a, d, c))
    faces = np.array(faces)
    m.add(verts, faces[:, ::-1] if inward else faces, rgb)


def _disc(m, n, r, h, rgb):
    """A flat cap that looks up."""
    m.add(_ring(n, r, h), [(0, k, k + 1) for k in range(1, n - 1)], rgb)


def _beam(m, a, b, w, rgb):
    """A square beam between two points (east, north, up)."""
    p = cranes_mod._corners(a, b, w, w)
    q = cranes_mod._FACES
    if np.dot(np.cross(p[1] - p[0], p[5] - p[0]), p[0] + p[5] - 2 * p.mean(0)) < 0:
        q = q[:, ::-1]
    xyz = p[q.ravel()]
    quads = np.arange(24).reshape(6, 4)
    m.add(xyz, np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]]), rgb)


def _stack(m, rec, n, top_ratio):
    """A tapered stack: plain, or `bands` stripes of equal height, red at the top and then white in turn."""
    H, r = float(rec["height_m"]), rec["diameter_m"] / 2
    count = rec.get("bands", 1)
    hs = [-FOOT_M] + [H * k / count for k in range(1, count + 1)]
    profile = [(r * (1 - (1 - top_ratio) * max(h, 0) / H), h) for h in hs]
    colours = [COLOURS[rec["colour"]]] if count == 1 else [BAND_RED if (count - 1 - k) % 2 == 0 else BAND_WHITE for k in range(count)]
    _revolve(m, n, profile, colours)
    _disc(m, n, r * top_ratio, H, MOUTH)


def _model(rec):
    kind, H, d = rec["kind"], float(rec["height_m"]), float(rec["diameter_m"])
    r, rgb = d / 2, COLOURS[rec["colour"]]
    m = _Mesh()
    if kind == "chimney":
        _stack(m, rec, 8, 0.7)
    elif kind == "flare":
        _stack(m, rec, 6, 1.0)
        _revolve(m, 6, [(r, H - 0.5), (r * 1.8, H), (r * 1.8, H + 2.5)], [COLOURS["dark"]] * 2)     # the burner tip
        _disc(m, 6, r * 1.8, H + 2.5, MOUTH)
        for k in range(3):                                                                         # three guy legs
            a = 2 * np.pi * k / 3
            _beam(m, (0.3 * H * np.cos(a), 0.3 * H * np.sin(a), -FOOT_M), (r * np.cos(a), r * np.sin(a), 0.75 * H), 0.4, COLOURS["dark"])
    elif kind == "cooling_tower":       # a hyperboloid shell, open at the top
        profile = [(r * k, H * h) for k, h in ((1.0, 0.0), (0.84, 0.2), (0.70, 0.45), (0.64, 0.72), (0.66, 0.88), (0.70, 1.0))]
        profile[0] = (r, -FOOT_M)
        _revolve(m, 20, profile, [rgb] * 5)
        _revolve(m, 20, [(r * 0.66, H * 0.8), (r * 0.70, H)], [COLOURS["dark"]], inward=True)
        _disc(m, 20, r * 0.66, H * 0.8, MOUTH)
    elif kind == "sphere":
        mid = H - r
        lat = np.linspace(-np.pi / 2, np.pi / 2, 9)
        profile = [(0.0 if k in (0, 8) else r * np.cos(a), mid + r * np.sin(a)) for k, a in enumerate(lat)]
        _revolve(m, 12, profile, [rgb] * 8)
        for k in range(6):
            a = 2 * np.pi * (k + 0.5) / 6
            _beam(m, (r * np.cos(a), r * np.sin(a), -FOOT_M), (r * np.cos(a), r * np.sin(a), mid), max(0.4, d / 18), COLOURS["grey"])
    elif "length_m" not in rec:      # upright vessel or small tank: a cylinder with a low cone on top
        rise = min(0.15 * d, 0.25 * H)
        _revolve(m, 10, [(r, -FOOT_M), (r, H - rise), (0.0, H)], [rgb] * 2)
    else:       # vessel: a horizontal cylinder with domed ends on two saddles
        L, n = float(rec["length_m"]), 10
        half, dome = L / 2, min(0.45 * r, L / 6)
        profile = [(0.0, -half), (0.75 * r, -half + 0.35 * dome), (r, -half + dome), (r, half - dome),
                   (0.75 * r, half - 0.35 * dome), (0.0, half)]
        side = _Mesh()
        _revolve(side, n, profile, [rgb] * 5)
        b = np.radians(float(rec["bearing"]))
        axis = np.array((np.sin(b), np.cos(b), 0.0))
        frame = np.array([(-np.cos(b), np.sin(b), 0.0), (0.0, 0.0, 1.0), axis])     # rows: images of the revolve axes
        for v, f, c in zip(side.v, side.f, side.c):
            m.add(v @ frame + (0, 0, H - r), f, tuple(c[0]))
        for t in (-0.3 * L, 0.3 * L):
            p = axis * t
            _beam(m, (p[0], p[1], -FOOT_M), (p[0], p[1], H - 1.6 * r), 0.7 * d, COLOURS["grey"])
    return m


def mesh(rec, base_y):
    """One object: scene vertices, faces and colours."""
    m = _model(rec)
    x0, n0 = rec["at"]
    p = np.concatenate(m.v)
    xyz = np.column_stack([x0 + p[:, 0], base_y + p[:, 2], -(n0 + p[:, 1])])
    return xyz, np.concatenate(m.f), np.concatenate(m.c)


def add_to(objects, terrain, tiling, layer_of, far=False):
    """Draw each object into the layer `layer_of(tile_id)` of the tile of its base point. `far`: the overview, the tall
    objects only. Return the number drawn."""
    n = 0
    for rec in objects:
        if far and rec["height_m"] <= OVERVIEW_MIN_HEIGHT_M:
            continue
        layer_of(tiling.id(*tiling.index(*rec["at"]))).add(*mesh(rec, float(terrain.height(*rec["at"]))))
        n += 1
    return n
