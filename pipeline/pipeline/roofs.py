"""Roof generation (v1). One entry function: build_roof().

Heights are measured from the building base. `height_m` is the total height (ridge).
The roof always fits inside it: eave_m + rise = height_m for a pitched roof.
A later brief can replace this module as long as build_roof() keeps its result type.
"""
from dataclasses import dataclass
import math

import numpy as np
from shapely import Polygon, MultiPolygon, LineString, Point
from shapely.geometry import box as _box
from shapely.geometry.polygon import orient
from shapely.ops import polylabel, unary_union
import trimesh

PITCHED = {"gabled", "hipped", "pyramidal"}
TAG_MAP = {"gabled": "gabled", "gable": "gabled", "hipped": "hipped", "half-hipped": "hipped",
           "pyramidal": "pyramidal", "flat": "flat"}
MAX_FLAT_AUTO_AREA = 1500.0   # m2: larger footprints without a tag stay flat
MIN_EAVE = 3.0                # m: the wall never gets lower than this
MAX_RISE = 5.5                # m
PITCH = math.tan(math.radians(30))
RECT_RATIO = 0.85             # polygon area / minimum rotated rectangle area


@dataclass
class Roof:
    shape: str
    eave_m: float
    height_m: float
    triangles: np.ndarray      # (M, 3, 3): x, y (north), z above base
    cuts: list                 # LineStrings where the wall top changes slope (for noding)
    top_z: object              # callable (x, y) -> z of the roof surface at a boundary point

    def wall_ring(self, coords):
        """Return the ring points (x, y, z_top), with extra points where the roof slope changes."""
        pts = [tuple(c) for c in coords]
        out = []
        for p, q in zip(pts[:-1], pts[1:]):
            out.append(p)
            if self.cuts:
                seg = LineString([p, q])
                if seg.length > 1e-6:
                    extra = []
                    for cut in self.cuts:
                        hit = seg.intersection(cut)
                        for g in getattr(hit, "geoms", [hit]):
                            if g.geom_type == "Point":
                                t = seg.project(g)
                                if 1e-3 < t < seg.length - 1e-3:
                                    extra.append((t, (g.x, g.y)))
                    out.extend(pt for _, pt in sorted(set(extra)))
        out.append(pts[-1])
        xy = np.array(out)
        z = self.top_z(xy[:, 0], xy[:, 1])
        return np.column_stack([xy, z])


def parse_shape_tag(tag):
    return TAG_MAP.get((tag or "").strip().lower())


def _frame(poly):
    """Minimum rotated rectangle: centre, long axis a, short axis n, half length l, half width w."""
    mrr = poly.minimum_rotated_rectangle
    c = np.array(mrr.exterior.coords)[:4]
    e1, e2 = c[1] - c[0], c[2] - c[1]
    if np.linalg.norm(e1) >= np.linalg.norm(e2):
        long_v, short_v = e1, e2
    else:
        long_v, short_v = e2, e1
    l, w = np.linalg.norm(long_v) / 2, np.linalg.norm(short_v) / 2
    a = long_v / (2 * l)
    n = np.array([-a[1], a[0]])
    return mrr, c.mean(axis=0), a, n, l, w


def _star_apex(poly):
    """Return an apex point that sees the whole boundary (star-shaped), else None."""
    for p in (poly.centroid, polylabel(poly, 0.5), poly.representative_point()):
        if not poly.contains(p):
            continue
        tris = []
        total = 0.0
        ok = True
        for p0, p1 in zip(poly.exterior.coords[:-1], poly.exterior.coords[1:]):
            area = 0.5 * ((p0[0] - p.x) * (p1[1] - p.y) - (p1[0] - p.x) * (p0[1] - p.y))
            if area <= 1e-9:
                ok = False
                break
            total += area
            tris.append((p0, p1))
        if ok and abs(total - poly.area) < 0.005 * poly.area:
            return p
    return None


def pick_shape(poly, tag=None):
    """Roof shape for a footprint: the tag if usable, else the v1 rule."""
    tagged = parse_shape_tag(tag)
    if tagged:
        return tagged
    area = poly.area
    if area > MAX_FLAT_AUTO_AREA or area < 15:
        return "flat"
    if not poly.interiors:
        ratio = area / poly.minimum_rotated_rectangle.area
        if ratio >= RECT_RATIO:
            _, _, _, _, l, w = _frame(poly)
            return "gabled" if l / max(w, 0.1) >= 1.25 else "hipped"
        if _star_apex(poly) is not None:
            return "pyramidal"
    return "flat"


def _tri_pieces(geom):
    """Triangulate a (multi)polygon: list of (3,2) arrays."""
    out = []
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type != "Polygon" or g.area < 1e-4:
            continue
        v, f = trimesh.creation.triangulate_polygon(g, engine="earcut")
        out.extend(v[tri] for tri in f)
    return out


def _flat(poly, height_m):
    tris = [np.column_stack([t, np.full(3, height_m)]) for t in _tri_pieces(poly)]
    return Roof("flat", height_m, height_m, np.array(tris).reshape(-1, 3, 3), [],
                lambda x, y: np.full(np.shape(x), height_m))


def _fit(height_m, eave_hint, run):
    """Return (eave, rise). Without a hint, the total height is the budget. With a hint, the wall
    height is fixed and the roof adds its own rise."""
    if eave_hint is not None:
        return eave_hint, min(run * PITCH, MAX_RISE)
    rise = min(run * PITCH, MAX_RISE, 0.45 * height_m, height_m - MIN_EAVE)
    return height_m - rise, rise


def build_roof(poly, height_m, shape, eave_hint=None):
    """Build the roof of one footprint. `shape` is one of flat, gabled, hipped, pyramidal.

    `height_m` is the total height. `eave_hint` (wall height, from floor counts) makes the roof
    add its rise on top of it. The result may be flat when the footprint does not allow the shape
    or the height is too low.
    """
    poly = orient(poly, 1.0)
    if eave_hint is not None:
        height_m = eave_hint        # the flat fallback uses the wall height
    if shape == "flat" or poly.is_empty or (eave_hint is None and height_m < MIN_EAVE + 0.8):
        return _flat(poly, height_m)

    if shape == "pyramidal" and not poly.interiors:
        apex = _star_apex(poly)
        if apex is None:
            shape = "hipped"       # fall through to the rectangle frame
        else:
            r = poly.exterior.distance(apex)
            eave, rise = _fit(height_m, eave_hint, r)
            if rise < 0.6:
                return _flat(poly, height_m)
            height_m = eave + rise
            tris = [[(*p0, eave), (*p1, eave), (apex.x, apex.y, height_m)]
                    for p0, p1 in zip(poly.exterior.coords[:-1], poly.exterior.coords[1:])]
            return Roof("pyramidal", eave, height_m, np.array(tris), [],
                        lambda x, y: np.full(np.shape(x), eave))
    if shape == "pyramidal":
        shape = "hipped"

    mrr, c, a, n, l, w = _frame(poly)
    if w < 1.0:
        return _flat(poly, height_m)
    eave, rise = _fit(height_m, eave_hint, w)
    if rise < 0.6:
        return _flat(poly, height_m)
    height_m = eave + rise

    def uv(x, y):
        d = np.stack([np.asarray(x) - c[0], np.asarray(y) - c[1]], axis=-1)
        return d @ n, d @ a

    if shape == "hipped" and l - w > 0.3:
        top = lambda x, y: (lambda u, v: eave + rise * np.clip(
            np.minimum(1 - np.abs(u) / w, (l - np.abs(v)) / w), 0, 1))(*uv(x, y))
        r0, r1 = c - a * (l - w), c + a * (l - w)
        k = [c + a * l + n * w, c + a * l - n * w, c - a * l - n * w, c - a * l + n * w]
        # the facets above are ordered: +n side, +a end, -n side, -a end
        facets = [Polygon([k[3], k[0], r1, r0]), Polygon([k[0], k[1], r1]),
                  Polygon([k[1], k[2], r0, r1]), Polygon([k[2], k[3], r0])]
        cuts = [LineString([r0, r1]), LineString([k[0], r1]), LineString([k[1], r1]),
                LineString([k[2], r0]), LineString([k[3], r0])]
        name = "hipped"
    elif shape == "hipped":
        # near-square: a pyramid on the rectangle frame
        apex = c
        top = lambda x, y: (lambda u, v: eave + rise * np.clip(
            1 - np.maximum(np.abs(u) / w, np.abs(v) / max(l, w)), 0, 1))(*uv(x, y))
        k = [c + a * l + n * w, c + a * l - n * w, c - a * l - n * w, c - a * l + n * w]
        facets = [Polygon([k[i], k[(i + 1) % 4], apex]) for i in range(4)]
        cuts = [LineString([k[i], apex]) for i in range(4)]
        name = "hipped"
    else:  # gabled
        top = lambda x, y: eave + rise * np.clip(1 - np.abs(uv(x, y)[0]) / w, 0, 1)
        k = [c + a * l + n * w, c + a * l - n * w, c - a * l - n * w, c - a * l + n * w]
        facets = [Polygon([k[3], k[0], c + a * l, c - a * l]), Polygon([k[1], k[2], c - a * l, c + a * l])]
        cuts = [LineString([c - a * l, c + a * l])]
        name = "gabled"

    tris = []
    for fct in facets:
        piece = poly.intersection(fct)
        for t in _tri_pieces(piece):
            z = top(t[:, 0], t[:, 1])
            tris.append(np.column_stack([t, z]))
    if not tris:
        return _flat(poly, height_m)
    return Roof(name, eave, height_m, np.array(tris), cuts, top)
