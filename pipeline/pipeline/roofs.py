"""Roofs v2 (docs/specs/roofs.md): row-aware straight skeleton, solved by CGAL in a worker process.

Entry function: `build(buildings, terrain, cfg) -> list[RoofResult]`.
All coordinates are local metres (x east, y north, z up, right-handed). `z` is measured from
`z_base`, the lowest terrain point of the outline. Roof triangles and wall triangles are wound so
that the face normal points out of the building. Scene code maps (x, y, z) to (x, z, -y).

Each roof is a list of planar pieces. A piece is a polygon with the plane z = ax*x + ay*y + a0.
Pieces never cross a crease, so a piece can be flat-shaded with one normal.
"""
from dataclasses import dataclass, field
import logging
import math
import multiprocessing as mp
import queue
import time

import numpy as np
import shapely
from shapely import LineString, MultiPolygon, Point, Polygon, STRtree
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union

from . import industry
from .features import parse_levels, parse_number

log = logging.getLogger("pipeline")

DEFAULTS = {
    "extension_m": 20.0,        # party-wall extension E
    "pitch_deg": 50.0,
    "solver_timeout_s": 10.0,
    "streets": None,            # shapely geometry of roads and squares, for the street-facing rule
    "extra_outlines": (),       # outlines that are not built here (landmarks) but count as neighbours
    "stats": None,              # dict that build() fills in
}
WALL_DROP_M = 0.3               # walls start this far below the lowest outline sample
PLINTH_BAND_MIN_M = 1.0         # a lower plinth gets no band of its own: the wall bottom only goes lower (file size)
PARAPET_H, PARAPET_W = 0.3, 0.25
RUN_TURN_DEG, RUN_DRIFT_DEG = 15.0, 30.0    # outline edges that bend less than this join into one wall run for the window layout (brief 39)
PARTY_PROBE_M, PARTY_STEP_M = 0.5, 1.5      # a wall edge is a party wall when this share of probes 0.5 m outside lie in another outline
MIN_RAD = 0.05                  # ring cleaning: vertices closer than this are merged
MIN_TURN_DEG = 1.0              # ring cleaning: vertices that turn less than this are dropped
DEGENERATE_M2 = 1e-6            # the spec says 1e-4: removing larger slivers opens seams (R5), see the report
TILE_FAMILIES = ("red", "brown")     # brief 44: the aerial families of fired clay
FLAT_BUILDINGS = {"garage", "garages", "carport", "roof", "industrial", "warehouse", "service"}
TOWER_CASTLE = {"tower", "defensive"}
GABLE_TAG_ONLY = {"gabled", "gable"}
WORSHIP = {"church", "cathedral", "chapel", "monastery", "synagogue", "mosque", "temple"}     # exempt from the large-area flat rule and from the rise cap
# Roof cap (brief 27, review M2): a tall block without roof or level tags is flat; every other pitched roof of a non-worship, non-tower building has a capped rise.
TALL_BLOCK_MIN_H = 18.0         # total height from which an untagged residential or commercial building gets a flat roof (measured: 15 m flattens the old centres of Brasov and Sibiu)
TALL_BLOCK_TYPES = {"apartments", "residential", "yes", "commercial", "office", "retail", "hotel", "industrial"}
RISE_CAP_M = 6.0                # roof rise at most min(0.5 h, h - 2.5, RISE_CAP_M); it binds only above 12 m total height
HERITAGE_KEYS = {"historic", "heritage", "wikidata", "wikipedia", "ref:RO:LMI", "ref:RO:lmi"}     # a mapped heritage building keeps the old rules
# Round outline (brief 27): isoperimetric ratio 4 pi A / P^2 of at least ROUND_ISO and at least ROUND_MIN_VERTICES vertices
ROUND_ISO, ROUND_MIN_VERTICES, ROUND_CONE_MAX_M2 = 0.85, 8, 200.0
LAST_STATS = {}
LAST_NOTES = []                 # one dict per building that a rule of brief 27 touched (for the measurement scripts and debug logs)


@dataclass
class RoofResult:
    fid: int
    shape: str                  # contract value of roof_shape
    eave_m: float
    height_m: float
    poly: Polygon               # cleaned outline: the walls use the same rings
    roofs: list = field(default_factory=list)    # [(verts (N,3), faces (M,3))], one entry per planar piece
    walls: list = field(default_factory=list)    # same format; z from -WALL_DROP_M
    level: int = 0              # 0 chosen rule, 1 plain skeleton, 2 directional gable, 3 flat
    reason: str = ""
    degenerate: int = 0         # triangles removed because their area was below DEGENERATE_M2
    plan_ratio: float = 1.0     # projected roof area / outline area (check R4)
    pitch_deg: float | None = None   # pitch after the height fit (None for flat roofs)
    aerial_tile: str = ""       # brief 44: the rule that made the building flat before the tile colour, "area" | "levels" | "tall_block"; "" when not used
    z_low: float = 0.0          # floor rule (terrain.md section 10): scene Y of the lowest outline sample
    z_floor: float = 0.0        # scene Y of the floor; heights and the roof are measured from it
    z_high: float = 0.0         # scene Y of the highest outline sample
    wall_meta: list = field(default_factory=list)    # one entry per entry of `walls`: (p, q, run offset, run length, party) of the outline edge, or None (parapet wall); see facades.py


# --------------------------------------------------------------------------------------------
# classification (section 5.1)

def is_flat(poly, tags, kind="building"):
    """True when the classification table gives a flat roof (rows 3 and 5). Used by the height chain."""
    return _classify(poly, tags, kind)["type"] == "flat"


def _classify(poly, tags, kind, tile_hint=False):
    """`tile_hint` (brief 44): the aerial stage trusts a tile red or brown colour. Then the levels rule and the area rule of row 5
    do not make the building flat. The flat types and `roof:shape` rows stay."""
    tags = tags or {}
    shape = (tags.get("roof:shape") or "").strip().lower()
    levels = parse_levels(tags.get("building:levels"))
    area = poly.area
    angle = parse_number(tags.get("roof:angle"))
    out = {"type": "row", "theta": None, "tag": None, "theta_min": 35.0}
    b = tags.get("building", "yes")
    by_type = 55.0 if b in ("church", "chapel") else (30.0 if area < 40.0 else None)    # pitch by type, section 5.1
    if shape == "flat":
        out["type"] = "flat"
        return out
    if shape and shape != "no":
        out.update(type="tag", tag=shape, theta=angle or by_type)
        if shape in GABLE_TAG_ONLY:
            out["tag"] = "gabled"
        out["theta_min"] = 25.0 if area < 40 else 35.0
        return out
    if b in FLAT_BUILDINGS:
        out["type"] = "flat"
        return out
    if not tile_hint and ((levels is not None and levels >= 5) or (area > 1500.0 and b not in WORSHIP)):
        out["type"] = "flat"
        out["row"] = "levels" if levels is not None and levels >= 5 else "area"
        return out
    name = tags.get("name") or ""
    if b == "tower" or tags.get("man_made") in ("tower", "lighthouse", "chimney") or tags.get("tower:type") or tags.get("castle_type") in TOWER_CASTLE or \
            (name.startswith("Turnul ") and area < 200.0):
        out.update(type="tower", theta=60.0)
        return out
    if by_type:
        out["theta"] = by_type
    if b not in ("church", "chapel") and area < 40.0:
        out["theta_min"] = 25.0
    return out


# --------------------------------------------------------------------------------------------
# polygon preparation (section 5.2)

def _clean_ring(coords):
    """Drop vertices closer than MIN_RAD to the previous one and vertices that turn less than
    MIN_TURN_DEG. `coords` is a closed ring. Return a closed ring."""
    pts = [np.array(c, float) for c in coords[:-1]]
    changed = True
    while changed and len(pts) > 3:
        changed = False
        out = [pts[0]]
        for p in pts[1:]:
            if np.hypot(*(p - out[-1])) >= MIN_RAD:
                out.append(p)
        if len(out) > 1 and np.hypot(*(out[0] - out[-1])) < MIN_RAD:
            out.pop()
        pts = out
        for k in range(len(pts)):
            a, b, c = pts[k - 1], pts[k], pts[(k + 1) % len(pts)]
            u, v = b - a, c - b
            lu, lv = np.hypot(*u), np.hypot(*v)
            if lu < 1e-12 or lv < 1e-12:
                continue
            turn = math.degrees(math.atan2(abs(u[0] * v[1] - u[1] * v[0]), u @ v))
            if turn < MIN_TURN_DEG:
                pts.pop(k)
                changed = True
                break
        if len(pts) <= 3:
            break
    ring = [tuple(p) for p in pts]
    return ring + [ring[0]]


def clean_polygon(poly):
    """Cleaned and oriented copy of `poly`. Falls back to the input when the result is not valid."""
    try:
        ext = _clean_ring(list(poly.exterior.coords))
        holes = [_clean_ring(list(r.coords)) for r in poly.interiors]
        holes = [h for h in holes if len(h) >= 4]
        cleaned = Polygon(ext, holes)
        if len(ext) >= 4 and cleaned.is_valid and not cleaned.is_empty and abs(cleaned.area - poly.area) < 0.02 * poly.area:
            return orient(cleaned, 1.0)
    except Exception:       # a degenerate ring: keep the input
        pass
    return orient(poly, 1.0)


def party_edges(poly, tree, others, idx):
    """Outer edges (a, b, outward normal) with length >= 1 m whose point 0.5 m outside lies inside
    another outline. `others[idx]` is the outline of the building itself."""
    out = []
    c = np.array(poly.exterior.coords)
    for a, b in zip(c[:-1], c[1:]):
        d = b - a
        length = np.hypot(*d)
        if length < 1.0:
            continue
        n = np.array([d[1], -d[0]]) / length          # right side of a CCW ring: outward
        probe = Point(*((a + b) / 2 + 0.5 * n))
        for j in tree.query(probe, predicate="intersects"):
            if j != idx and others[j].contains(probe):
                out.append((a, b, n))
                break
    return out


DEEP_ELONG, DEEP_FILL, DEEP_ANGLE_DEG, DEEP_MIN_EDGE_M, DEEP_MIN_LONG_M = 2.0, 0.85, 20.0, 3.0, 20.0    # brief 61: a deep plot keeps its long party edges unextended
DEEP_MODE = "both"      # "both": party edges on both long sides (a terrace plot); "any": one long-side party edge is enough (tested, not used)


def deep_plot_edges(poly, edges):
    """Brief 61. A deep plot (elongation of the minimum rotated rectangle >= DEEP_ELONG, long side >= DEEP_MIN_LONG_M, fill >= DEEP_FILL, no hole)
    with party edges on both long sides: the extension of these edges turns the ridge across the plot (the roof gets two ramps and a flat top).
    The real ridge runs along the plot, the long party walls are eaves. Return `edges` without the long-side party edges (>= DEEP_MIN_EDGE_M,
    within DEEP_ANGLE_DEG of the long axis). The party edges at the ends stay and still give gables. Return `edges` unchanged for any other outline."""
    if not edges or poly.interiors:
        return edges
    rect = poly.minimum_rotated_rectangle
    if rect.geom_type != "Polygon" or poly.area < DEEP_FILL * rect.area:
        return edges
    c = np.array(rect.exterior.coords)[:4]
    e1, e2 = c[1] - c[0], c[2] - c[1]
    l1, l2 = math.hypot(*e1), math.hypot(*e2)
    if max(l1, l2) < DEEP_ELONG * max(min(l1, l2), 1e-6) or max(l1, l2) < DEEP_MIN_LONG_M:
        return edges
    u = (e1 if l1 >= l2 else e2) / max(l1, l2)
    along = []
    for k, (a, b, n) in enumerate(edges):
        d = np.asarray(b, float) - np.asarray(a, float)
        ln = float(np.hypot(*d))
        if ln >= DEEP_MIN_EDGE_M and abs(float(d @ u)) / ln >= math.cos(math.radians(DEEP_ANGLE_DEG)):
            along.append(k)
    if not along or (DEEP_MODE == "both" and len({float(np.sign(np.asarray(edges[k][2]) @ np.array([-u[1], u[0]]))) for k in along}) < 2):
        return edges
    return [e for k, e in enumerate(edges) if k not in along]


def sanitise_holes(poly):
    """Spec 4.2: drop holes under 4 m2, shrink holes that come within 0.10 m of another ring by
    0.10 m. CGAL crashes on holes that touch."""
    holes = [Polygon(r) for r in poly.interiors if Polygon(r).area >= 4.0]
    ext = Polygon(poly.exterior)
    kept = []
    for i, h in enumerate(holes):
        near = h.distance(ext.exterior) < 0.10 or any(h.distance(o) < 0.10 for j, o in enumerate(holes) if j != i)
        if near:
            h = h.buffer(-0.10, join_style="mitre")
            if h.is_empty:
                continue
            h = max(shapely.get_parts(h), key=lambda g: g.area)
        kept.append(h)
    res = Polygon(poly.exterior, [h.exterior for h in kept])
    if not res.is_valid:
        res = res.buffer(0)
        if res.geom_type == "MultiPolygon":
            res = max(res.geoms, key=lambda g: g.area)
    return orient(res, 1.0)


def extend_polygon(poly, edges, e_m):
    """Union of the outline and a quad of depth `e_m` on each party-wall edge."""
    quads = [Polygon([a, b, b + e_m * n, a + e_m * n]) for a, b, n in edges]
    merged = unary_union([poly] + quads)
    if merged.geom_type == "MultiPolygon":
        merged = max(merged.geoms, key=lambda g: g.intersection(poly).area)
    return sanitise_holes(merged)


# --------------------------------------------------------------------------------------------
# solver (section 5.3) and the worker process (section 6)

def _cells_of(poly):
    """Run CGAL on `poly` and rebuild one cell per contour edge. Return [(ax, ay, bx, by, cell)].
    Raise ValueError when the result fails the checks of section 5.3."""
    from compas_cgal.straight_skeleton_2 import interior_straight_skeleton, interior_straight_skeleton_with_holes
    poly = orient(poly, 1.0)
    ring3 = lambda r: [[x, y, 0.0] for x, y in list(r.coords)[:-1]]
    if poly.interiors:
        pts, ids, edges, _ = interior_straight_skeleton_with_holes(ring3(poly.exterior), [ring3(r) for r in poly.interiors], as_graph=False)
    else:
        pts, ids, edges, _ = interior_straight_skeleton(ring3(poly.exterior), as_graph=False)
    pos = {int(i): p[:2] for i, p in zip(np.asarray(ids).ravel(), np.asarray(pts))}
    lines = [LineString([pos[int(a)], pos[int(b)]]) for a, b in np.asarray(edges)]
    # polygonize can return zero-area slivers where skeleton nodes nearly coincide: drop them
    inside = [c for c in polygonize(unary_union(lines)) if c.area > 1e-4 and poly.contains(c.representative_point())]
    contour = []
    for ring in [poly.exterior, *poly.interiors]:
        c = list(ring.coords)
        contour += list(zip(c[:-1], c[1:]))
    if len(inside) != len(contour):
        raise ValueError(f"{len(inside)} cells for {len(contour)} contour edges")
    out, used = [], set()
    for cell in inside:
        bnd = cell.exterior
        hit = [k for k, (a, b) in enumerate(contour)
               if bnd.distance(Point(a)) < 1e-6 and bnd.distance(Point(b)) < 1e-6
               and bnd.distance(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) < 1e-6]
        if len(hit) != 1 or hit[0] in used:
            raise ValueError(f"a cell holds {len(hit)} contour edges")
        used.add(hit[0])
        (ax, ay), (bx, by) = contour[hit[0]]
        out.append((ax, ay, bx, by, cell))
    total = sum(c[4].area for c in out)
    if abs(total - poly.area) > 0.005 * poly.area:
        raise ValueError(f"cell areas {total:.2f} differ from polygon area {poly.area:.2f}")
    return out


def _worker(inq, outq):
    while True:
        job = inq.get()
        if job is None:
            return
        key, poly = job
        try:
            outq.put((key, "ok", _cells_of(poly)))
        except Exception as e:     # a Python error; a segfault never reaches this line
            outq.put((key, "error", f"{type(e).__name__}: {e}"))


class SolverPool:
    """One long-lived spawned worker. A crash or a timeout loses the job, not the process.
    A script that calls build() needs an `if __name__ == "__main__":` guard: the spawned worker
    imports the main module again."""

    def __init__(self, timeout_s=10.0):
        self.timeout_s = timeout_s
        self.ctx = mp.get_context("spawn")
        self.proc = None
        self.restarts = 0

    def _start(self):
        self.inq, self.outq = self.ctx.Queue(), self.ctx.Queue()
        self.proc = self.ctx.Process(target=_worker, args=(self.inq, self.outq), daemon=True)
        self.proc.start()

    def _kill(self):
        if self.proc is not None:
            self.proc.kill()
            self.proc.join(5)
            self.proc = None

    def solve(self, key, poly):
        """Return (status, payload) with status 'ok', 'error', 'timeout' or 'crash'."""
        if self.proc is None or not self.proc.is_alive():
            self._kill()
            self._start()
        self.inq.put((key, poly))
        t0 = time.time()
        while True:
            try:
                k, status, payload = self.outq.get(timeout=0.2)
                return status, payload
            except queue.Empty:
                pass
            if not self.proc.is_alive():
                code = self.proc.exitcode
                self._kill()
                self.restarts += 1
                return "crash", f"worker died (exit code {code})"
            if time.time() - t0 > self.timeout_s:
                self._kill()
                self.restarts += 1
                return "timeout", f"no answer in {self.timeout_s:g} s"

    def close(self):
        if self.proc is not None and self.proc.is_alive():
            try:
                self.inq.put(None)
                self.proc.join(3)
            except Exception:
                pass
        self._kill()


# --------------------------------------------------------------------------------------------
# pieces: polygon + plane. Plane = (nx, ny, c): distance d(p) = nx*x + ny*y + c from a roof line.

def _edge_plane(a, b):
    d = np.array(b, float) - np.array(a, float)
    n = np.array([-d[1], d[0]]) / np.hypot(*d)          # left of the edge: towards the material
    return n[0], n[1], -float(n @ np.array(a, float))


def _parts(g):
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 1e-6]


def _clip(piece_poly, outline):
    return _parts(piece_poly.intersection(outline))


def _skeleton_pieces(cells, outline):
    pieces = []
    for ax, ay, bx, by, cell in cells:
        plane = _edge_plane((ax, ay), (bx, by))
        for p in _clip(cell, outline):
            pieces.append((p, plane))
    return pieces


def _reach(poly):
    """Half size of a half-plane that covers `poly`. The half-plane starts at the foot of the scene origin, so it must reach as far as the
    building stands from the origin. 3 km stays the value of the small scenes: their bytes do not change."""
    x0, y0, x1, y1 = poly.bounds
    return max(3000.0, math.hypot(max(abs(x0), abs(x1)), max(abs(y0), abs(y1))) + 1000.0)


def _half_plane(plane, d0, side, big):
    """Polygon of the points with d >= d0 (side=+1) or d <= d0 (side=-1), out to `big` metres (`_reach`)."""
    n, c = np.array(plane[:2]), plane[2]
    t = np.array([-n[1], n[0]])
    o = n * (d0 - c)
    s = side * n * big
    return Polygon([o + t * big, o - t * big, o - t * big + s, o + t * big + s])


def _gable_pieces(poly, axis):
    """Directional gable (section 5.8). `axis` = unit vector of the ridge."""
    a = np.array(axis, float)
    n = np.array([-a[1], a[0]])
    xy = np.array(poly.exterior.coords)
    s = xy @ n
    lo, hi = float(s.min()), float(s.max())
    mid = (lo + hi) / 2
    half = (hi - lo) / 2
    # side s >= mid: d = half - (s - mid)  = (-n).p + (half + mid)
    up = (-n[0], -n[1], half + mid)
    dn = (n[0], n[1], half - mid)
    pieces = []
    for plane, side, sign in ((up, _half_plane((n[0], n[1], -mid), 0.0, +1, _reach(poly)), 1), (dn, _half_plane((n[0], n[1], -mid), 0.0, -1, _reach(poly)), -1)):
        for p in _clip(side, poly):
            pieces.append((p, plane))
    return pieces


def _long_axis(poly):
    c = np.array(poly.minimum_rotated_rectangle.exterior.coords)[:4]
    e1, e2 = c[1] - c[0], c[2] - c[1]
    v = e1 if np.hypot(*e1) >= np.hypot(*e2) else e2
    return v / np.hypot(*v)


def street_edges(poly, streets):
    """Outer edges >= 3 m whose 15 m outward ray crosses a street, longest first: [(a, b)]."""
    if streets is None or streets.is_empty:
        return []
    out = []
    c = np.array(poly.exterior.coords)
    for a, b in zip(c[:-1], c[1:]):
        d = b - a
        length = np.hypot(*d)
        if length < 3.0:
            continue
        n = np.array([d[1], -d[0]]) / length
        m = (a + b) / 2
        if LineString([m + 0.05 * n, m + 15.0 * n]).intersects(streets):
            out.append((length, a, b))
    out.sort(key=lambda t: -t[0])
    return [(a, b) for _, a, b in out]


def _skillion_pieces(poly, streets):
    edges = street_edges(poly, streets)
    if edges:
        a, b = edges[0]
    else:
        c = np.array(poly.exterior.coords)
        a, b = max(zip(c[:-1], c[1:]), key=lambda e: np.hypot(*(e[1] - e[0])))
    return [(poly, _edge_plane(a, b))]


# --------------------------------------------------------------------------------------------
# height fit (section 5.5)

def _d_max(pieces):
    best = 0.0
    for p, (nx, ny, c) in pieces:
        xy = shapely.get_coordinates(p)
        best = max(best, float((xy[:, 0] * nx + xy[:, 1] * ny + c).max()))
    return best


def tall_block(tags, h, eave_hint):
    """Brief 27 rule 1: a building without a roof tag, a level tag or a heritage tag, of a residential or commercial type,
    with a total height of TALL_BLOCK_MIN_H or more. Such a building is flat: the EUBUCCO ridge height of a block of flats
    is mostly a flat roof with a lift shaft, not a hip roof of half the height."""
    if eave_hint is not None or h < TALL_BLOCK_MIN_H or tags.get("building", "yes") not in TALL_BLOCK_TYPES or HERITAGE_KEYS & set(tags):
        return False
    return not tags.get("building:levels") and not any(k.startswith("roof:") for k in tags)


def rise_cap(plan_type, tags):
    """Brief 27 rule 2: the largest roof rise for a pitched roof, or None when the old limit holds (worship buildings,
    towers and heritage buildings)."""
    if plan_type == "tower" or tags.get("building") in WORSHIP or tags.get("amenity") == "place_of_worship" or HERITAGE_KEYS & set(tags):
        return None
    return RISE_CAP_M


def round_outline(poly):
    """True for a near-circular outline: no hole, at least ROUND_MIN_VERTICES vertices, isoperimetric ratio of at least ROUND_ISO."""
    return (not poly.interiors and len(poly.exterior.coords) - 1 >= ROUND_MIN_VERTICES
            and 4.0 * math.pi * poly.area / poly.exterior.length ** 2 >= ROUND_ISO)


def _cone_pieces(poly):
    """Triangles from the centroid to each edge, with their (unit-slope) apex distance. Return None when the outline is
    not star-shaped round the centroid (the triangles must tile the outline)."""
    c = poly.centroid
    if not poly.contains(c):
        return None
    ring = list(poly.exterior.coords)
    tris = [Polygon([a, b, (c.x, c.y)]) for a, b in zip(ring[:-1], ring[1:])]
    if abs(sum(t.area for t in tris) - poly.area) > 0.005 * poly.area or any(not t.is_valid for t in tris):
        return None
    return c, tris


def _cone_fit(poly, h, theta, eave_hint, cap):
    """A cone on a round outline: one apex at the centroid, one planar facet per edge. Same budget as `_fit` (r_max); the
    roof has the pitch `theta` on the mean radius and is lowered when the budget is smaller. Return the `_fit` tuple, or None."""
    cone = _cone_pieces(poly)
    if cone is None:
        return None
    c, tris = cone
    r_max = min(0.5 * h, h - 2.5) if eave_hint is None else h - eave_hint
    if cap is not None:
        r_max = min(r_max, cap)
    radius = math.sqrt(poly.area / math.pi)
    if r_max < 0.5:
        return None
    roof_h = min(radius * math.tan(math.radians(theta)), r_max)
    eave = h - roof_h if eave_hint is None else eave_hint
    pieces = []
    for t in tris:
        (ax, ay), (bx, by) = list(t.exterior.coords)[0], list(t.exterior.coords)[1]
        # plane through the edge at z = eave and the apex at z = eave + roof_h
        n = np.array([-(by - ay), bx - ax]) / math.hypot(bx - ax, by - ay)       # left of the edge: towards the centroid
        d = float(n @ (np.array([c.x, c.y]) - np.array([ax, ay])))
        if d < 1e-6:
            return None
        g = roof_h / d
        pieces.append((t, (g * n[0], g * n[1], eave - g * float(n @ np.array([ax, ay])))))
    return pieces, eave, roof_h, "full" if roof_h < r_max - 1e-9 else "lowered", roof_h / radius


def _fit(pieces, h, theta, theta_min, roof_h_tag=None, eave_hint=None, cap=None):
    """Return (final pieces [(poly, (ax, ay, a0))], eave, roof_h, kind, tan) with kind in
    'full', 'lowered', 'cut', 'tag'. Return None when no pitched roof fits.
    With `eave_hint` (floor count, reviewed eave) the wall keeps that height and the roof rises
    only in the rest of `h`: eave = eave_hint, r_max = h - eave_hint (spec 5.5, step 1)."""
    d_max = _d_max(pieces)
    r_max = min(0.5 * h, h - 2.5) if eave_hint is None else h - eave_hint
    r_old = r_max
    if cap is not None:
        r_max = min(r_max, cap)
    if d_max < 0.3 or r_max < 0.5:
        return None
    tan = math.tan(math.radians(theta))
    kind = "full"
    d_cut = None
    if roof_h_tag is not None and 0.3 < roof_h_tag <= (0.6 * h if eave_hint is None else r_old):      # a mapped roof height keeps the old limit
        tan, roof_h, kind = roof_h_tag / d_max, roof_h_tag, "tag"
    elif d_max * tan <= r_max:
        roof_h = d_max * tan
    elif r_max / d_max >= math.tan(math.radians(theta_min)):
        tan, roof_h, kind = r_max / d_max, r_max, "lowered"
    else:
        tan = math.tan(math.radians(theta_min))
        roof_h, kind, d_cut = r_max, "cut", r_max / tan
    eave = h - roof_h if eave_hint is None else eave_hint
    out = []
    for p, plane in pieces:
        nx, ny, c = plane
        if d_cut is None:
            out.append((p, (tan * nx, tan * ny, eave + tan * c)))
            continue
        for part in _parts(p.intersection(_half_plane(plane, d_cut, -1, _reach(p)))):
            out.append((part, (tan * nx, tan * ny, eave + tan * c)))
        for part in _parts(p.intersection(_half_plane(plane, d_cut, +1, _reach(p)))):
            out.append((part, (0.0, 0.0, eave + r_max)))
    return out, eave, roof_h, kind, tan


# --------------------------------------------------------------------------------------------
# meshes (section 5.6)

def _mesh_piece(poly, plane):
    """Triangles of one planar piece, up-facing. Return (verts, faces, n_degenerate)."""
    ax, ay, a0 = plane
    tris = shapely.get_parts(shapely.constrained_delaunay_triangles(poly))
    xy = np.array([shapely.get_coordinates(t)[:3] for t in tris]).reshape(-1, 3, 2) if len(tris) else np.zeros((0, 3, 2))
    a, b, c = xy[:, 0], xy[:, 1], xy[:, 2]
    cross = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    keep = np.abs(cross) / 2 >= DEGENERATE_M2
    xy, cross = xy[keep], cross[keep]
    xy[cross < 0] = xy[cross < 0][:, ::-1]
    if len(xy) == 0:
        return np.zeros((0, 3)), np.zeros((0, 3), int), int((~keep).sum())
    flat = xy.reshape(-1, 2)
    key = np.round(flat, 6)
    _, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
    uv = flat[first]
    z = ax * uv[:, 0] + ay * uv[:, 1] + a0
    return np.column_stack([uv, z]), inverse.reshape(-1, 3), int((~keep).sum())


def _wall_strip(p, q, profile, z0, plinth=0.0, band=True):
    """Vertical wall on the edge p -> q. `profile`: [(x, y, z_top)] sorted along the edge.
    The bottom lies `plinth` lower. From PLINTH_BAND_MIN_M on, a separate band, bottom to z = 0, forms the
    plinth: it has its own vertices, so that the scene can colour it apart (all its vertices have z <= 0)."""
    verts, faces = [], []
    band = band and plinth >= PLINTH_BAND_MIN_M
    k = 4 if band else 2
    for x, y, zt in profile:
        verts += [(x, y, z0 - plinth), (x, y, 0.0), (x, y, 0.0), (x, y, zt)] if band else [(x, y, z0 - plinth), (x, y, zt)]
    for i in range(len(profile) - 1):
        a, b = k * i, k * (i + 1)
        if band:
            faces += [(a, b, b + 1), (a, b + 1, a + 1), (a + 2, b + 2, b + 3), (a + 2, b + 3, a + 3)]
        else:
            faces += [(a, b, b + 1), (a, b + 1, a + 1)]
    return np.array(verts, float), np.array(faces, int)


def _edge_profile(p, q, roof_xyz):
    """Roof vertices on the edge p -> q, sorted along it. Return [(x, y, z)]."""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    length = np.hypot(*d)
    u = d / length
    rel = roof_xyz[:, :2] - p
    t = rel @ u
    perp = np.abs(rel[:, 0] * u[1] - rel[:, 1] * u[0])
    sel = (perp < 1e-3) & (t > -1e-3) & (t < length + 1e-3)
    pts = sorted(((float(t[i]), roof_xyz[i]) for i in np.nonzero(sel)[0]), key=lambda s: s[0])
    prof = []
    for ti, v in pts:
        if prof and ti - prof[-1][0] < 1e-3:
            if v[2] > prof[-1][1][2]:
                prof[-1] = (prof[-1][0], v)
            continue
        prof.append((ti, v))
    if not prof or prof[0][0] > 1e-3 or prof[-1][0] < length - 1e-3:
        # an end point without a roof vertex: take the height of the nearest roof vertex
        for end, ti in ((p, 0.0), (q, length)):
            if not prof or (ti == 0.0 and prof[0][0] > 1e-3) or (ti == length and prof[-1][0] < length - 1e-3):
                near = roof_xyz[np.argmin(np.hypot(*(roof_xyz[:, :2] - end).T))]
                prof.append((ti, np.array([end[0], end[1], near[2]])))
        prof.sort(key=lambda s: s[0])
    out = [(float(v[0]), float(v[1]), float(v[2])) for _, v in prof]
    out[0] = (float(p[0]), float(p[1]), out[0][2])
    out[-1] = (float(q[0]), float(q[1]), out[-1][2])
    return out


def _edge_runs(edges):
    """Join consecutive outline edges that bend by less than RUN_TURN_DEG (and drift less than RUN_DRIFT_DEG from the first
    edge of the run) into runs. Return [(offset of the edge start along its run, run length)] for each edge of the closed ring."""
    m = len(edges)
    if m == 0:
        return []
    ang = [math.atan2(q[1] - p[1], q[0] - p[0]) for p, q in edges]
    ln = [math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in edges]

    def turn(a, b):
        return abs((b - a + math.pi) % (2 * math.pi) - math.pi)

    lim, drift = math.radians(RUN_TURN_DEG), math.radians(RUN_DRIFT_DEG)
    joined = [turn(ang[i - 1], ang[i]) < lim for i in range(m)]
    start = joined.index(False) if not all(joined) else 0
    runs, cur = [], []
    for k in range(m):
        i = (start + k) % m
        if cur and joined[i] and turn(ang[cur[0]], ang[i]) < drift:
            cur.append(i)
        else:
            if cur:
                runs.append(cur)
            cur = [i]
    runs.append(cur)
    out = [None] * m
    for run in runs:
        total, u = sum(ln[i] for i in run), 0.0
        for i in run:
            out[i] = (u, total)
            u += ln[i]
    return out


def _walls(poly, roof_meshes, plinth=0.0, band=True, metas=None):
    """Wall strips of the outline, one for each edge. `metas` (a list) receives (p, q, offset, run length) of each strip."""
    roof_xyz = np.concatenate([v for v, _ in roof_meshes]) if roof_meshes else np.zeros((0, 3))
    out = []
    for ring in [poly.exterior, *poly.interiors]:
        c = list(ring.coords)
        edges = [(p, q) for p, q in zip(c[:-1], c[1:]) if np.hypot(q[0] - p[0], q[1] - p[1]) >= 0.02]
        for (p, q), (u0, total) in zip(edges, _edge_runs(edges)):
            out.append(_wall_strip(p, q, _edge_profile(p, q, roof_xyz), -WALL_DROP_M, plinth, band))
            if metas is not None:
                metas.append((p, q, u0, total))
    return out


def edge_party_flags(poly, metas, tree, others, idx):
    """For each wall strip `metas[k]` = (p, q, ...): True when at least half of the probe points 0.5 m outside the edge lie
    inside another outline (a shared wall). `others[idx]` is the building itself."""
    probes, owner = [], []
    for k, (p, q, *_r) in enumerate(metas):
        p, q = np.asarray(p, float), np.asarray(q, float)
        d = q - p
        length = float(np.hypot(*d))
        n = np.array([d[1], -d[0]]) / length        # right side of the edge: outward on a CCW exterior, into the hole on a CW hole
        cnt = max(2, int(math.ceil(length / PARTY_STEP_M)))
        for s in range(cnt):
            probes.append(p + d * ((s + 0.5) / cnt) + PARTY_PROBE_M * n)
            owner.append(k)
    flags = [False] * len(metas)
    if not probes:
        return flags
    pts = shapely.points(np.array(probes))
    hit = np.zeros(len(probes), bool)
    qi, ti = tree.query(pts, predicate="intersects")
    for a, b in zip(qi, ti):
        if b != idx and not hit[a] and others[b].contains(pts[a]):
            hit[a] = True
    owner = np.array(owner)
    for k in range(len(metas)):
        sel = owner == k
        flags[k] = bool(hit[sel].mean() >= 0.5)
    return flags


def _flat_meshes(poly, h, parapet):
    """Flat roof at height h. With a parapet the deck lies 0.3 m lower (decision: the ridge stays
    at h, see the report). Return (roofs, extra walls, eave)."""
    inner = poly.buffer(-PARAPET_W, join_style="mitre") if parapet else None
    if inner is None or inner.is_empty or inner.area < 1.0 or inner.geom_type != "Polygon":
        v, f, _ = _mesh_piece(poly, (0, 0, h))
        return [(v, f)], [], h
    ring = poly.difference(inner)
    deck = h - PARAPET_H
    top_v, top_f, _ = _mesh_piece(ring, (0, 0, h)) if ring.geom_type == "Polygon" else (np.zeros((0, 3)), np.zeros((0, 3), int), 0)
    roofs = [(top_v, top_f)]
    for part in _parts(ring) if ring.geom_type != "Polygon" else []:
        roofs.append(_mesh_piece(part, (0, 0, h))[:2])
    roofs.append(_mesh_piece(orient(inner, 1.0), (0, 0, deck))[:2])
    inner = orient(inner, 1.0)
    faces = []
    for r in [inner.exterior, *inner.interiors]:
        c = list(r.coords)[::-1]         # reversed: the wall faces into the deck
        for p, q in zip(c[:-1], c[1:]):
            if np.hypot(q[0] - p[0], q[1] - p[1]) >= 0.02:
                faces.append(_wall_strip(p, q, [(p[0], p[1], h), (q[0], q[1], h)], deck))
    return roofs, faces, deck


# --------------------------------------------------------------------------------------------
# entry function

def _plan_ratio(roofs, poly):
    area = 0.0
    for v, f in roofs:
        a, b, c = (v[f[:, k], :2] for k in range(3))
        area += float((0.5 * ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]))).sum())
    return area / poly.area


def _result(b, poly, shape, fitted, level, reason, flat=None, floor=None):
    """Assemble the RoofResult of one building from fitted pieces, or from a flat roof.
    `floor` = (z_low, z_floor, z_high) from Terrain.floor_levels, or None (no terrain: flat ground)."""
    low, fl, high = floor if floor is not None else (0.0, 0.0, 0.0)
    plinth = fl - low
    band = b.kind != "context"     # grey context volumes get the lower floor but no band (file size)
    if flat is not None:
        roofs, extra_walls, eave = flat
        res = RoofResult(b.fid, "flat", eave, float(b.height_m), poly, roofs, [], level, reason,
                         z_low=low, z_floor=fl, z_high=high)
        metas = []
        res.walls = _walls(poly, roofs, plinth, band, metas) + extra_walls
        res.wall_meta = metas + [None] * len(extra_walls)
        res.plan_ratio = _plan_ratio(roofs, poly)
        return res
    pieces, eave, roof_h, kind, tan = fitted
    roofs, degenerate = [], 0
    for p, plane in pieces:
        v, f, n = _mesh_piece(p, plane)
        degenerate += n
        if len(f):
            roofs.append((v, f))
    # height_m follows the roof: the ridge stands roof_h above the eave (equal to b.height_m unless an eave hint
    # leaves the roof lower than its allowance)
    res = RoofResult(b.fid, shape, eave, eave + roof_h, poly, roofs, [], level, reason, degenerate,
                     pitch_deg=round(math.degrees(math.atan(tan)), 1), z_low=low, z_floor=fl, z_high=high)
    metas = []
    res.walls = _walls(poly, roofs, plinth, band, metas)
    res.wall_meta = metas
    res.plan_ratio = _plan_ratio(roofs, poly)
    return res


def build(buildings, terrain=None, cfg=None):
    """Roofs and walls of all buildings. `buildings` carry fid, osm, poly, tags, kind, height_m.
    `terrain` gives the floor level of each building (terrain.md section 10); without it the floor
    is the base. `cfg["extra_outlines"]`: outlines (landmarks) that count as neighbours for the
    party-wall test only. Return a list of RoofResult."""
    cfg = {**DEFAULTS, **(cfg or {})}
    t0 = time.time()
    stats = {"solver_calls": 0, "solver_errors": 0, "timeouts": 0, "crashes": 0, "restarts": 0,
             "fallback1": 0, "fallback2": 0, "fallback3": 0, "degenerate": 0, "party_edges": 0,
             "fit": {}, "r4_violations": [], "seconds": 0.0}
    LAST_NOTES.clear()
    cleaned = [clean_polygon(b.poly) for b in buildings]
    others = cleaned + list(cfg["extra_outlines"])      # the party-wall test sees the landmarks too (spec 5.2 step 4)
    tree = STRtree(others)
    pool = SolverPool(cfg["solver_timeout_s"])

    def solve(b, variant, poly):
        stats["solver_calls"] += 1
        status, payload = pool.solve((b.fid, variant), poly)
        if status == "timeout":
            # A busy machine can exceed the wall-clock limit on a polygon that solves (seen in Ploiești: two builds, different bytes).
            # One retry with six times the limit keeps the build deterministic; a polygon that really hangs still times out.
            log.warning("fid %s (%s): solver timeout on %s polygon, one retry", b.fid, b.osm, variant)
            pool.timeout_s, short = 6 * pool.timeout_s, pool.timeout_s
            try:
                status, payload = pool.solve((b.fid, variant), poly)
            finally:
                pool.timeout_s = short
        if status == "ok":
            return payload, ""
        stats[{"error": "solver_errors", "timeout": "timeouts", "crash": "crashes"}[status]] += 1
        log.debug("fid %s (%s): solver %s on %s polygon: %s", b.fid, b.osm, status, variant, payload)
        return None, f"{status}: {payload}"

    results = []
    try:
        for i, (b, poly) in enumerate(zip(buildings, cleaned)):
            edges = party_edges(poly, tree, others, i)
            stats["party_edges"] += len(edges)
            floor = terrain.floor_levels(poly) if terrain is not None else None
            res = _one(b, poly, edges, solve, cfg, stats, floor)
            real = [m for m in res.wall_meta if m is not None]
            flags = iter(edge_party_flags(res.poly, real, tree, others, i))
            res.wall_meta = [None if m is None else (*m, next(flags)) for m in res.wall_meta]
            stats["degenerate"] += res.degenerate
            if not 0.995 <= res.plan_ratio <= 1.005:
                stats["r4_violations"].append(b.fid)
            results.append(res)
        stats["restarts"] = pool.restarts
    finally:
        pool.close()
    stats["seconds"] = round(time.time() - t0, 2)
    LAST_STATS.clear()
    LAST_STATS.update(stats)
    if cfg["stats"] is not None:
        cfg["stats"].update(stats)
    log.info("roofs: %d buildings, %d solver calls, %d errors, %d timeouts, %d crashes, fallbacks 1/2/3: %d/%d/%d, %.1f s",
             len(buildings), stats["solver_calls"], stats["solver_errors"], stats["timeouts"], stats["crashes"],
             stats["fallback1"], stats["fallback2"], stats["fallback3"], stats["seconds"])
    return results


def _one(b, poly, edges, solve, cfg, stats, floor=None):
    h = float(b.height_m)
    hint = getattr(b, "eave_hint", None)
    tags = b.tags or {}
    aer = getattr(b, "aerial", None)
    tile = aer is not None and aer.method == "trusted" and aer.family in TILE_FAMILIES
    plan = {"type": "context"} if b.kind == "context" else _classify(poly, tags, b.kind, tile)
    kind = plan["type"]
    hinted = ""
    if tile and b.kind != "context" and kind != "flat":
        was = _classify(poly, tags, b.kind)
        hinted = was.get("row", "") if was["type"] == "flat" else ""
    if kind == "context":
        return _result(b, poly, "flat", None, 0, "context", flat=_flat_meshes(poly, h, False), floor=floor)
    ov = getattr(b, "roof_ov", None) or {}      # brief 78: reviewed roof keys (roofs.md section 11)
    if getattr(b, "tank", False) and not ov.get("roof_shape"):      # brief 116: a low cone, or a flat top on a wide tank
        if 2 * math.sqrt(poly.area / math.pi) < industry.TANK_FLAT_M:
            fitted = _cone_fit(poly, h, industry.TANK_CONE_DEG, None, industry.TANK_RISE_M)
            if fitted is not None:
                stats["fit"][fitted[3]] = stats["fit"].get(fitted[3], 0) + 1
                return _result(b, poly, "cone", fitted, 0, "tank", floor=floor)
        return _result(b, poly, "flat", None, 0, "tank", flat=_flat_meshes(poly, h, True), floor=floor)
    if ov.get("roof_shape") == "flat":
        return _result(b, poly, "flat", None, 0, "override", flat=_flat_meshes(poly, h, True), floor=floor)
    pitched = ov.get("roof_shape") in ("cone", "pyramid", "hip", "gable")      # brief 150: a reviewed pitched shape wins over every flat rule
    if kind == "flat" and not pitched:
        return _result(b, poly, "flat", None, 0, "flat rule", flat=_flat_meshes(poly, h, True), floor=floor)
    if tags.get("building") in WORSHIP and poly.area > 1500.0:
        LAST_NOTES.append({"rule": "worship_large", "fid": b.fid, "osm": b.osm, "h": h, "area": round(poly.area), "building": tags["building"], "name": tags.get("name")})
    theta, theta_min = plan["theta"] or cfg["pitch_deg"], plan["theta_min"]
    if "roof_pitch_max_deg" in ov:      # brief 78: the roof takes the pitch its height budget needs, up to this cap
        theta = ov["roof_pitch_max_deg"]
    roof_h_tag = parse_number(tags.get("roof:height")) if kind == "tag" else None
    streets = cfg["streets"]
    why = []
    # no flat block where the town says so (old core, listed id), and none from a default height: a default is no evidence
    # of a tall building (Oradea: 46 of 65 "tall blocks" had the type median as their height)
    exempt = getattr(b, "keep_pitched", False) or getattr(b, "height_method", None) == "default"
    tall = kind == "row" and not exempt and not pitched and tall_block(tags, h, hint)
    if tall and tile:
        hinted, tall = hinted or "tall_block", False      # a tile red or brown roof is no tall block: row 5a does not apply
    if tall:
        LAST_NOTES.append({"rule": "tall_block", "fid": b.fid, "osm": b.osm, "h": h, "building": tags.get("building", "yes"), "method": getattr(b, "height_method", None),
                           "area": round(poly.area, 1)})
        log.debug("fid %s (%s): tall block, %.1f m, flat roof", b.fid, b.osm, h)
        return _result(b, poly, "flat", None, 0, "tall block without roof or level tag", flat=_flat_meshes(poly, h, True), floor=floor)
    cap = rise_cap(kind, tags)
    if hint is not None and ("roof_shape" in ov or "roof_pitch_max_deg" in ov):
        cap = None          # a reviewed eave and apex with a reviewed roof are not lowered by the rise cap (roofs.md section 11)
    if ov.get("roof_shape") in ("cone", "pyramid"):
        fitted = _cone_fit(poly, h, theta, hint, cap)
        if fitted is not None:
            LAST_NOTES.append({"rule": "override_roof", "fid": b.fid, "osm": b.osm, "shape": ov["roof_shape"], "h": h})
            stats["fit"][fitted[3]] = stats["fit"].get(fitted[3], 0) + 1
            return _result(b, poly, "cone" if ov["roof_shape"] == "cone" else "pyramidal", fitted, 0, "override", floor=floor)
        why.append("override roof_shape: no cone fits, the rule table decides")
    if kind in ("row", "tower") and round_outline(poly):
        note = {"rule": "round", "fid": b.fid, "osm": b.osm, "h": h, "area": round(poly.area, 1), "building": tags.get("building", "yes"), "kind": kind}
        large = poly.area > ROUND_CONE_MAX_M2
        # a large round heritage building (a bastion, a rotunda) keeps a roof: a low cone, rise at most RISE_CAP_M
        keep_roof = large and (HERITAGE_KEYS & set(tags) or (tags.get("name") or "").startswith("Bastionul "))
        if large and not keep_roof and not pitched:
            LAST_NOTES.append({**note, "result": "flat"})
            return _result(b, poly, "flat", None, 0, "large round outline", flat=_flat_meshes(poly, h, True), floor=floor)
        fitted = _cone_fit(poly, h, min(theta, 30.0) if large else theta, hint, RISE_CAP_M if large else cap)
        if fitted is not None:
            LAST_NOTES.append({**note, "result": "cone"})
            log.debug("fid %s (%s): round outline, cone", b.fid, b.osm)
            stats["fit"][fitted[3]] = stats["fit"].get(fitted[3], 0) + 1
            return _result(b, poly, "cone", fitted, 0, "round outline", floor=floor)

    def fit(pieces, shape, level, note):
        fitted = _fit(pieces, h, theta, theta_min, roof_h_tag, hint, cap) if pieces else None
        if fitted is None:
            why.append(f"{note}: no pitched roof fits")
            return None
        if cap is not None and hint is None and min(0.5 * h, h - 2.5) > cap:
            old = _fit(pieces, h, theta, theta_min, roof_h_tag, hint)
            if old is not None and old[2] > fitted[2] + 0.01:
                LAST_NOTES.append({"rule": "rise_cap", "fid": b.fid, "osm": b.osm, "h": h, "building": tags.get("building", "yes"),
                                   "method": getattr(b, "height_method", None), "old_rise": round(old[2], 2), "new_rise": round(fitted[2], 2), "shape": shape})
        if fitted[3] == "cut" and shape == "skeleton":
            shape = "skeleton_cut"
        stats["fit"][fitted[3]] = stats["fit"].get(fitted[3], 0) + 1
        res = _result(b, poly, shape, fitted, level, "; ".join(why), floor=floor)
        return res if res.roofs else None

    def skeleton(variant, polygon, shape, level):
        cells, err = solve(b, variant, polygon)
        if cells is None:
            why.append(f"{variant} skeleton: {err}")
            return None
        pieces = _skeleton_pieces(cells, poly)
        area = sum(p.area for p, _ in pieces)
        if abs(area - poly.area) > 0.005 * poly.area:
            why.append(f"{variant} skeleton: clipped area {area:.2f} vs outline {poly.area:.2f}")
            return None
        return fit(pieces, shape, level, f"{variant} skeleton")

    res = None
    try:
        if ov.get("roof_shape") == "hip" and kind not in ("row", "tower"):      # a row or a tower roof is a skeleton roof already: only the label changes
            res = skeleton("plain", sanitise_holes(poly), "hipped", 0)
        elif ov.get("roof_shape") == "gable":
            res = fit(_gable_pieces(poly, _long_axis(poly)), "gabled", 0, "override gable")
        if res is not None:
            pass
        elif kind == "flat":        # the reviewed shape does not fit: the flat rule holds (brief 150)
            return _result(b, poly, "flat", None, 0, "; ".join(why + ["flat rule"]), flat=_flat_meshes(poly, h, True), floor=floor)
        elif kind == "row":
            edges = deep_plot_edges(poly, edges)
            if edges:
                res = skeleton("ext", extend_polygon(poly, edges, cfg["extension_m"]), "skeleton", 0)
                if res is None:
                    res = skeleton("plain", sanitise_holes(poly), "skeleton_single", 1)
                    stats["fallback1"] += res is not None
            else:
                res = skeleton("plain", sanitise_holes(poly), "skeleton", 0)
                # no retry: a second plain call would repeat the first one (review F8)
        elif kind == "tower":
            res = skeleton("plain", sanitise_holes(poly), "tower", 0)
        elif plan["tag"] == "gabled":
            axis = _long_axis(poly)
            if (tags.get("roof:orientation") or "").lower() == "across":
                axis = np.array([-axis[1], axis[0]])
            res = fit(_gable_pieces(poly, axis), "gabled", 0, "gabled tag")
        elif plan["tag"] == "skillion":
            res = fit(_skillion_pieces(poly, streets), "skillion", 0, "skillion tag")
        else:       # hipped, half-hipped, pyramidal, mansard and unknown values
            res = skeleton("plain", sanitise_holes(poly), plan["tag"], 0)
        if res is None:
            e = street_edges(poly, streets)
            if e:
                axis = np.array(e[0][1], float) - np.array(e[0][0], float)
                axis = axis / np.hypot(*axis)
            else:
                axis = _long_axis(poly)
            res = fit(_gable_pieces(poly, axis), "gabled_fallback", 2, "directional gable")
            if res is not None:
                stats["fallback2"] += 1
    except Exception as e:      # an unexpected geometry error must not stop the build
        why.append(f"{type(e).__name__}: {e}")
        res = None
    if ov.get("roof_shape") == "hip" and res is not None and res.shape in ("skeleton", "skeleton_cut", "skeleton_single", "tower"):
        res.shape = "hipped"
    if res is None:
        stats["fallback3"] += 1
        res = _result(b, poly, "flat", None, 3, "; ".join(why), flat=_flat_meshes(poly, h, True), floor=floor)
    if hinted and res.shape != "flat":
        res.aerial_tile = hinted
        LAST_NOTES.append({"rule": "aerial_tile", "row": hinted, "fid": b.fid, "osm": b.osm, "name": tags.get("name"), "area": round(poly.area), "levels": tags.get("building:levels"),
                           "h": h, "building": tags.get("building", "yes"), "family": aer.family, "shape": res.shape})
    if res.level or why:
        log.debug("fid %s (%s): level %d, shape %s: %s", b.fid, b.osm, res.level, res.shape, "; ".join(why) or "-")
    return res
