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

from .features import parse_levels, parse_number

log = logging.getLogger("pipeline")

DEFAULTS = {
    "extension_m": 20.0,        # party-wall extension E
    "pitch_deg": 50.0,
    "solver_timeout_s": 10.0,
    "streets": None,            # shapely geometry of roads and squares, for the street-facing rule
    "stats": None,              # dict that build() fills in
}
WALL_DROP_M = 0.3               # walls start this far below z_base
PARAPET_H, PARAPET_W = 0.3, 0.25
MIN_RAD = 0.05                  # ring cleaning: vertices closer than this are merged
MIN_TURN_DEG = 1.0              # ring cleaning: vertices that turn less than this are dropped
DEGENERATE_M2 = 1e-6            # the spec says 1e-4: removing larger slivers opens seams (R5), see the report
FLAT_BUILDINGS = {"garage", "garages", "carport", "roof", "industrial", "warehouse", "service"}
TOWER_CASTLE = {"tower", "defensive"}
GABLE_TAG_ONLY = {"gabled", "gable"}
LAST_STATS = {}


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


# --------------------------------------------------------------------------------------------
# classification (section 5.1)

def is_flat(poly, tags, kind="building"):
    """True when the classification table gives a flat roof (rows 3 and 5). Used by the height chain."""
    return _classify(poly, tags, kind)["type"] == "flat"


def _classify(poly, tags, kind):
    tags = tags or {}
    shape = (tags.get("roof:shape") or "").strip().lower()
    levels = parse_levels(tags.get("building:levels"))
    b = tags.get("building", "yes")
    area = poly.area
    angle = parse_number(tags.get("roof:angle"))
    out = {"type": "row", "theta": None, "tag": None, "theta_min": 35.0}
    if shape == "flat":
        out["type"] = "flat"
        return out
    if shape and shape != "no":
        out.update(type="tag", tag=shape, theta=angle)
        if shape in GABLE_TAG_ONLY:
            out["tag"] = "gabled"
        out["theta_min"] = 25.0 if area < 40 else 35.0
        return out
    if b in FLAT_BUILDINGS or (levels is not None and levels >= 5) or area > 1500.0:
        out["type"] = "flat"
        return out
    name = tags.get("name") or ""
    if b == "tower" or tags.get("man_made") == "tower" or tags.get("castle_type") in TOWER_CASTLE or \
            (name.startswith("Turnul ") and area < 200.0):
        out.update(type="tower", theta=60.0)
        return out
    if b in ("church", "chapel"):
        out["theta"] = 55.0
    elif area < 40.0:
        out.update(theta=30.0, theta_min=25.0)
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


def _half_plane(plane, d0, side, big=3000.0):
    """Polygon of the points with d >= d0 (side=+1) or d <= d0 (side=-1)."""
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
    for plane, side, sign in ((up, _half_plane((n[0], n[1], -mid), 0.0, +1), 1), (dn, _half_plane((n[0], n[1], -mid), 0.0, -1), -1)):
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


def _fit(pieces, h, theta, theta_min, roof_h_tag=None):
    """Return (final pieces [(poly, (ax, ay, a0))], eave, roof_h, kind) with kind in
    'full', 'lowered', 'cut', 'tag'. Return None when no pitched roof fits."""
    d_max = _d_max(pieces)
    r_max = min(0.5 * h, h - 2.5)
    if d_max < 0.3 or r_max < 0.5:
        return None
    tan = math.tan(math.radians(theta))
    kind = "full"
    d_cut = None
    if roof_h_tag is not None and 0.3 < roof_h_tag <= 0.6 * h:
        tan, roof_h, kind = roof_h_tag / d_max, roof_h_tag, "tag"
    elif d_max * tan <= r_max:
        roof_h = d_max * tan
    elif r_max / d_max >= math.tan(math.radians(theta_min)):
        tan, roof_h, kind = r_max / d_max, r_max, "lowered"
    else:
        tan = math.tan(math.radians(theta_min))
        roof_h, kind, d_cut = r_max, "cut", r_max / tan
    eave = h - roof_h
    out = []
    for p, plane in pieces:
        nx, ny, c = plane
        if d_cut is None:
            out.append((p, (tan * nx, tan * ny, eave + tan * c)))
            continue
        for part in _parts(p.intersection(_half_plane(plane, d_cut, -1))):
            out.append((part, (tan * nx, tan * ny, eave + tan * c)))
        for part in _parts(p.intersection(_half_plane(plane, d_cut, +1))):
            out.append((part, (0.0, 0.0, eave + r_max)))
    return out, eave, roof_h, kind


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


def _wall_strip(p, q, profile, z0):
    """Vertical wall on the edge p -> q. `profile`: [(x, y, z_top)] sorted along the edge."""
    verts = []
    for x, y, zt in profile:
        verts += [(x, y, z0), (x, y, zt)]
    faces = []
    for i in range(len(profile) - 1):
        b0, t0, b1, t1 = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        faces += [(b0, b1, t1), (b0, t1, t0)]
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


def _walls(poly, roof_meshes):
    roof_xyz = np.concatenate([v for v, _ in roof_meshes]) if roof_meshes else np.zeros((0, 3))
    out = []
    for ring in [poly.exterior, *poly.interiors]:
        c = list(ring.coords)
        for p, q in zip(c[:-1], c[1:]):
            if np.hypot(q[0] - p[0], q[1] - p[1]) < 0.02:
                continue
            out.append(_wall_strip(p, q, _edge_profile(p, q, roof_xyz), -WALL_DROP_M))
    return out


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


def _result(b, poly, shape, fitted, level, reason, flat=None):
    """Assemble the RoofResult of one building from fitted pieces, or from a flat roof."""
    if flat is not None:
        roofs, extra_walls, eave = flat
        res = RoofResult(b.fid, "flat", eave, float(b.height_m), poly, roofs, [], level, reason)
        res.walls = _walls(poly, roofs) + extra_walls
        res.plan_ratio = _plan_ratio(roofs, poly)
        return res
    pieces, eave, roof_h, kind = fitted
    roofs, degenerate = [], 0
    for p, plane in pieces:
        v, f, n = _mesh_piece(p, plane)
        degenerate += n
        if len(f):
            roofs.append((v, f))
    res = RoofResult(b.fid, shape, eave, float(b.height_m), poly, roofs, [], level, reason, degenerate)
    res.walls = _walls(poly, roofs)
    res.plan_ratio = _plan_ratio(roofs, poly)
    return res


def build(buildings, terrain=None, cfg=None):
    """Roofs and walls of all buildings. `buildings` carry fid, osm, poly, tags, kind, height_m.
    `terrain` is not used: heights are relative to z_base. Return a list of RoofResult."""
    cfg = {**DEFAULTS, **(cfg or {})}
    t0 = time.time()
    stats = {"solver_calls": 0, "solver_errors": 0, "timeouts": 0, "crashes": 0, "restarts": 0,
             "fallback1": 0, "fallback2": 0, "fallback3": 0, "degenerate": 0, "party_edges": 0,
             "fit": {}, "r4_violations": [], "seconds": 0.0}
    cleaned = [clean_polygon(b.poly) for b in buildings]
    tree = STRtree(cleaned)
    pool = SolverPool(cfg["solver_timeout_s"])

    def solve(b, variant, poly):
        stats["solver_calls"] += 1
        status, payload = pool.solve((b.fid, variant), poly)
        if status == "ok":
            return payload, ""
        stats[{"error": "solver_errors", "timeout": "timeouts", "crash": "crashes"}[status]] += 1
        log.debug("fid %s (%s): solver %s on %s polygon: %s", b.fid, b.osm, status, variant, payload)
        return None, f"{status}: {payload}"

    results = []
    try:
        for i, (b, poly) in enumerate(zip(buildings, cleaned)):
            edges = party_edges(poly, tree, cleaned, i)
            stats["party_edges"] += len(edges)
            res = _one(b, poly, edges, solve, cfg, stats)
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


def _one(b, poly, edges, solve, cfg, stats):
    h = float(b.height_m)
    tags = b.tags or {}
    plan = {"type": "context"} if b.kind == "context" else _classify(poly, tags, b.kind)
    kind = plan["type"]
    if kind == "context":
        return _result(b, poly, "flat", None, 0, "context", flat=_flat_meshes(poly, h, False))
    if kind == "flat":
        return _result(b, poly, "flat", None, 0, "flat rule", flat=_flat_meshes(poly, h, True))
    theta, theta_min = plan["theta"] or cfg["pitch_deg"], plan["theta_min"]
    roof_h_tag = parse_number(tags.get("roof:height")) if kind == "tag" else None
    streets = cfg["streets"]
    why = []

    def fit(pieces, shape, level, note):
        fitted = _fit(pieces, h, theta, theta_min, roof_h_tag) if pieces else None
        if fitted is None:
            why.append(f"{note}: no pitched roof fits")
            return None
        if fitted[3] == "cut" and shape == "skeleton":
            shape = "skeleton_cut"
        stats["fit"][fitted[3]] = stats["fit"].get(fitted[3], 0) + 1
        res = _result(b, poly, shape, fitted, level, "; ".join(why))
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
        if kind == "row":
            if edges:
                res = skeleton("ext", extend_polygon(poly, edges, cfg["extension_m"]), "skeleton", 0)
                if res is None:
                    res = skeleton("plain", sanitise_holes(poly), "skeleton_single", 1)
                    stats["fallback1"] += res is not None
            else:
                res = skeleton("plain", sanitise_holes(poly), "skeleton", 0)
                if res is None:
                    res = skeleton("plain", sanitise_holes(poly), "skeleton_single", 1)
        elif kind == "tower":
            res = skeleton("plain", sanitise_holes(poly), "skeleton_single", 0)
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
    if res is None:
        stats["fallback3"] += 1
        res = _result(b, poly, "flat", None, 3, "; ".join(why), flat=_flat_meshes(poly, h, True))
    if res.level or why:
        log.debug("fid %s (%s): level %d, shape %s: %s", b.fid, b.osm, res.level, res.shape, "; ".join(why) or "-")
    return res
