"""Parametric landmarks (docs/specs/landmarks.md): eight models of Brasov (Part 1 and Part 2).

Every part is a closed triangle soup with outward normals, in a local frame (u, v, h) in metres.
All numbers come from towns/<id>/overrides/landmarks.yaml. The frame is tied to the live OSM outline.
A mesh is an array (M, 3, 3) of triangles; each vertex is its own (flat shading).
"""
import logging
from pathlib import Path

import mapbox_earcut
import numpy as np
from shapely.geometry import Polygon, box as shapely_box
from shapely.geometry.polygon import orient
import yaml
import shapely.affinity

from .scene import Building, building_base

log = logging.getLogger("pipeline")
NO_MESH = np.zeros((0, 3, 3))


class LandmarkError(RuntimeError):
    """The live OSM data does not match the numbers of the spec."""


# ---------------------------------------------------------------- primitives (section 1.3)

def _poly(p):
    return orient(p if hasattr(p, "exterior") else Polygon(p), 1.0)


def _ring(coords):
    """(n, 2) array without the closing point and without repeated points."""
    r = np.asarray(coords, float)
    if len(r) > 1 and np.allclose(r[0], r[-1]):
        r = r[:-1]
    keep = [i for i in range(len(r)) if not np.allclose(r[i], r[i - 1])]
    return r[keep]


def _xyz(pts, h):
    pts = np.asarray(pts, float)
    return np.column_stack([pts, np.full(len(pts), h)])


def _quad(a, b, c, d):
    return [(a, b, c), (a, c, d)]


def _cap(poly, h, up):
    """Triangles that fill a polygon (holes allowed) at height h. Normal up or down."""
    poly = _poly(poly)
    rings = [_ring(r.coords) for r in (poly.exterior, *poly.interiors)]
    pts = np.concatenate(rings)
    ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
    idx = mapbox_earcut.triangulate_float64(pts, ends).reshape(-1, 3)
    out = []
    for i, j, k in idx:
        a, b, c = pts[i], pts[j], pts[k]
        ccw = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0
        t = [a, b, c] if ccw == up else [a, c, b]
        out.append([(x, y, h) for x, y in t])
    return out


def _fix(tris):
    """Drop zero-area triangles. Flip all faces when the signed volume is negative."""
    t = np.asarray(tris, float).reshape(-1, 3, 3)
    a2 = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    t = t[a2 > 1e-9]
    vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
    return t[:, ::-1] if vol < 0 else t


def prism(poly, h0, h1):
    """Vertical extrusion of a polygon (holes allowed) between h0 and h1."""
    poly = _poly(poly)
    out = []
    for r in (poly.exterior, *poly.interiors):
        r = _ring(r.coords)
        for p, q in zip(r, np.roll(r, -1, axis=0)):
            out += _quad((*p, h0), (*q, h0), (*q, h1), (*p, h1))
    out += _cap(poly, h1, True) + _cap(poly, h0, False)
    return _fix(out)


def box(u0, u1, v0, v1, h0, h1):
    return prism([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], h0, h1)


def frustum(poly_bottom, h0, poly_top, h1):
    """Two rings with the same vertex count. Repeated vertices are allowed (they make triangles)."""
    b, t = np.asarray(poly_bottom, float), np.asarray(poly_top, float)
    assert len(b) == len(t)
    if _area(b) < 0:
        b, t = b[::-1], t[::-1]
    out = []
    n = len(b)
    for i in range(n):
        j = (i + 1) % n
        out += _quad((*b[i], h0), (*b[j], h0), (*t[j], h1), (*t[i], h1))
    for ring, h, up in ((t, h1, True), (b, h0, False)):
        if len(_ring(ring)) >= 3 and abs(_area(_ring(ring))) > 1e-9:        # a collapsed ring (a wedge edge) has no cap
            out += _cap(_dedupe(ring), h, up)
    return _fix(out)


def _dedupe(r):
    return Polygon(_ring(r))


def _area(r):
    x, y = np.asarray(r).T
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def _swap(mesh):
    return _fix(mesh[..., [1, 0, 2]])             # a swap mirrors the mesh: _fix turns the faces back


def hip_roof(rect, h_eave, h_ridge):
    """rect = (u0, u1, v0, v1). The ridge runs along the long side. Equal pitch on all four faces."""
    u0, u1, v0, v1 = rect
    if (u1 - u0) < (v1 - v0):
        return _swap(hip_roof((v0, v1, u0, u1), h_eave, h_ridge))
    s, vm = (v1 - v0) / 2, (v0 + v1) / 2
    c0, c1, c2, c3 = (u0, v0, h_eave), (u1, v0, h_eave), (u1, v1, h_eave), (u0, v1, h_eave)
    ra, rb = (u0 + s, vm, h_ridge), (u1 - s, vm, h_ridge)
    out = _quad(c0, c1, rb, ra) + [(c1, c2, rb)] + _quad(c2, c3, ra, rb) + [(c3, c0, ra)]
    out += _quad(c0, c3, c2, c1)
    return _fix(out)


def gable_roof(rect, h_eave, h_ridge, ridge_axis="u"):
    """Two slopes and two vertical gable triangles. The ridge runs along `ridge_axis`, centred."""
    u0, u1, v0, v1 = rect
    if ridge_axis == "v":
        return _swap(gable_roof((v0, v1, u0, u1), h_eave, h_ridge, "u"))
    vm = (v0 + v1) / 2
    c0, c1, c2, c3 = (u0, v0, h_eave), (u1, v0, h_eave), (u1, v1, h_eave), (u0, v1, h_eave)
    r0, r1 = (u0, vm, h_ridge), (u1, vm, h_ridge)
    out = _quad(c0, c1, r1, r0) + _quad(c2, c3, r0, r1) + [(c1, c2, r1), (c3, c0, r0)]
    out += _quad(c0, c3, c2, c1)
    return _fix(out)


def cone(poly_base, h0, apex_uv, h_apex):
    """Pyramid on a polygon (a half-pyramid when the polygon is an open arc closed by a chord)."""
    b = np.asarray(poly_base, float)
    if _area(b) < 0:
        b = b[::-1]
    apex = (*apex_uv, h_apex)
    out = [((*p, h0), (*q, h0), apex) for p, q in zip(b, np.roll(b, -1, axis=0))]
    out += _cap(_dedupe(b), h0, False)
    return _fix(out)


def loft(rings):
    """Tube through K >= 3 rings [(poly_uv, h)]: same vertex count and order, quads between consecutive rings and
    from the last back to the first, no caps (the courtyard stays open). Spec 7.4. `h` is a number or a list with
    one height for each vertex of the ring (spec 17.1)."""
    out = []
    for (pa, ha), (pb, hb) in zip(rings, rings[1:] + rings[:1]):
        pa, pb = np.asarray(pa, float), np.asarray(pb, float)
        assert len(pa) == len(pb)
        ha, hb = (np.broadcast_to(np.asarray(h, float), (len(pa),)) for h in (ha, hb))
        for i in range(len(pa)):
            j = (i + 1) % len(pa)
            out += _quad((*pa[i], ha[i]), (*pa[j], ha[j]), (*pb[j], hb[j]), (*pb[i], hb[i]))
    return _fix(out)


def octagon(cu, cv, r):
    """Regular octagon with circumradius r and one vertex at 22.5 degrees."""
    a = np.radians(22.5 + 45 * np.arange(8))
    return np.column_stack([cu + r * np.cos(a), cv + r * np.sin(a)])


def ngon(cu, cv, r, n, start_deg=0.0):
    """Regular polygon with n vertices and circumradius r. Vertex k lies at start_deg + k * 360 / n degrees, counter-clockwise
    from +u. `octagon(cu, cv, r)` is the case n = 8, start_deg = 22.5 (same numbers, bit for bit). Spec landmarks-new-towns.md 5.3."""
    a = np.radians(start_deg + 360.0 * np.arange(n) / n)
    return np.column_stack([cu + r * np.cos(a), cv + r * np.sin(a)])


def slab(poly_uh, v0, v1):
    """A vertical polygon in the (u, h) plane, extruded along v from v0 to v1."""
    m = prism(poly_uh, v0, v1)            # coordinates (u, h, v)
    return _fix(m[..., [0, 2, 1]])


def panel(face, rect, offset=0.0, thickness=0.05, sink=0.02):
    """A thin box in front of a wall face. face = (axis, coord, sign): the wall plane `axis = coord`
    with its outside towards `sign`. rect = (a0, a1, h0, h1) along the other horizontal axis.
    The box starts `sink` inside the wall, so that no gap shows."""
    axis, coord, sign = face
    a0, a1, h0, h1 = rect
    d = sorted([coord - sign * sink, coord + sign * (offset + thickness)])
    return box(a0, a1, *d, h0, h1) if axis == "v" else box(*d, a0, a1, h0, h1)


def place(mesh, pu, pv, nu, nv):
    """Move a mesh made in (d, s, h) to the frame: d runs along n = (nu, nv) from (pu, pv)."""
    d, s, h = mesh[..., 0], mesh[..., 1], mesh[..., 2]
    return np.stack([pu + d * nu - s * nv, pv + d * nv + s * nu, h], axis=-1)


def arch(parts, name, face, a0, a1, h_spring, dark, wall, h0=0.0, top=None, offset=0.0, segments=8,
         thickness=0.05, foot=0.0):
    """Round-headed opening (spec 7.4): a dark panel up to the crown and a spandrel `slab` above the arc.
    `parts` collects the result. `dark` None: no dark panel (an arcade panel exists already).
    `foot`: the height at which a panel with h0 = 0 starts (the wall foot)."""
    axis, coord, sign = face
    r, ac = (a1 - a0) / 2, (a0 + a1) / 2
    h_c = h_spring + r
    top = h_c + 0.3 if top is None else top
    if dark:
        parts.add(f"{name}.dark", panel(face, (a0, a1, foot if h0 == 0 else h0, h_c), offset, thickness), dark)
    th = np.radians(180 - np.arange(1, segments) * 180 / segments)
    pts = [(a0, top), (a0, h_spring)] + [(ac + r * np.cos(t), h_spring + r * np.sin(t)) for t in th] \
        + [(a1, h_spring), (a1, top)]
    d = sorted([coord - sign * 0.02, coord + sign * (offset + 0.10)])
    m = slab(pts, *d)
    parts.add(f"{name}.spandrel", m if axis == "v" else _swap(m), wall)


def wallpoly(face, pts_ah, offset=0.05):
    """Brief 52: a flat polygon on a wall face, two triangles for a rectangle. `pts_ah`: convex polygon in (along, h).
    The polygon stands `offset` m in front of the wall, with its normal pointing out. No thickness: a painted opening.
    face = (axis, coord, sign) for a wall on `axis` = coord, or ("seg", u0, v0, u1, v1, cu, cv) for an oblique wall from
    (u0, v0) to (u1, v1); `along` is the distance from (u0, v0), and the outside is the side away from the point (cu, cv)."""
    if face[0] == "seg":
        _, u0, v0, u1, v1, cu, cv = face
        d = np.array([u1 - u0, v1 - v0], float)
        d /= np.linalg.norm(d)
        n = np.array([d[1], -d[0]])
        if n @ np.array([(u0 + u1) / 2 - cu, (v0 + v1) / 2 - cv]) < 0:
            n = -n
        p = np.array([(u0 + a * d[0] + offset * n[0], v0 + a * d[1] + offset * n[1], h) for a, h in pts_ah], float)
        out = np.array([n[0], n[1], 0.0])
    else:
        axis, coord, sign = face
        c = coord + sign * offset
        p = np.array([(a, c, h) if axis == "v" else (c, a, h) for a, h in pts_ah], float)
        out = np.array([0.0, sign, 0.0]) if axis == "v" else np.array([sign, 0.0, 0.0])
    tris = np.array([(p[0], p[i], p[i + 1]) for i in range(1, len(p) - 1)])
    nrm = np.cross(tris[0, 1] - tris[0, 0], tris[0, 2] - tris[0, 0])
    return tris if nrm @ out > 0 else tris[:, ::-1]


def _opening_outline(c, w, h0, h1, head, arc=None):
    """Outline of one opening centred at `c` (along), width `w`, foot h0, top h1 (the crown for an arched head)."""
    if head == "flat":
        return [(c - w / 2, h0), (c + w / 2, h0), (c + w / 2, h1), (c - w / 2, h1)]
    if head == "round":
        hs, r = h1 - w / 2, w / 2
        arc = [(c + r * np.cos(t), hs + r * np.sin(t)) for t in np.radians(np.linspace(0, 180, arc or 3))]
        return [(c - r, h0), (c + r, h0)] + arc
    if head == "lancet":                  # two arcs of radius w: the apex rises 0.87 w
        hs = h1 - 0.866 * w
        t = np.radians(np.linspace(0, 60, arc or 2))
        right = [(c - w / 2 + w * np.cos(a), hs + w * np.sin(a)) for a in t]
        left = [(c + w / 2 - w * np.cos(a), hs + w * np.sin(a)) for a in t[::-1]]
        return [(c - w / 2, h0), (c + w / 2, h0)] + right[:-1] + left
    raise LandmarkError(f"unknown opening head {head!r}")


def openings(parts, P):
    """Brief 52: painted openings and clock discs from the YAML keys `openings` and `clocks` of a landmark.
    Opening entry: face [axis, coord, sign]; bays `along` [a0, a1] and `n` (one opening centred in each bay), or `at` (centres);
    `skip` (bay indices); `w`; `h` [foot, top]; `head` flat | round | lancet; `arc` (points on the head curve; default 3 round, 2 lancet); `color`; `offset`. One part for each entry.
    Clock entry: face; `along`; `h` (centre); `r`; `color`; `rim` (colour of the ring, 0.15 m wide)."""
    base = P.get("openings_color", "#3A322B")
    for k, e in enumerate(P.get("openings") or []):
        face = tuple(e["face"])
        if "at" in e:
            seg_len = float(np.hypot(face[3] - face[1], face[4] - face[2])) if face[0] == "seg" else 0.0
            cs = [seg_len / 2 if c == "mid" else c for c in e["at"]]
        else:
            a0, a1 = e["along"]
            bay = (a1 - a0) / e["n"]
            cs = [a0 + bay * (i + 0.5) for i in range(e["n"]) if i not in e.get("skip", [])]
        tris = []
        for c in cs:
            tris.append(wallpoly(face, _opening_outline(c, e["w"], e["h"][0], e["h"][1], e.get("head", "flat"), e.get("arc")), e.get("offset", 0.05)))
        parts.add(f"OP.{e.get('id', k)}", np.concatenate(tris), e.get("color", base))
    for k, e in enumerate(P.get("clocks") or []):
        face, c, h, r = tuple(e["face"]), e["along"], e["h"], e["r"]
        ring = lambda rr: [(c + rr * np.cos(a), h + rr * np.sin(a)) for a in np.radians(np.arange(8) * 45.0)]
        if e.get("rim"):            # a rim costs 10 more triangles: only where the YAML asks for it
            parts.add(f"CK.{k}.rim", wallpoly(face, ring(r), 0.06), e["rim"])
        parts.add(f"CK.{k}.disc", wallpoly(face, ring(r - 0.15 if e.get("rim") else r), 0.08), e["color"])


# ---------------------------------------------------------------- frame and guard (section 1.1)

def frame_angle(poly):
    """Angle of the long side of the minimum rotated rectangle, folded into (-90, 90] degrees."""
    r = np.array(poly.minimum_rotated_rectangle.exterior.coords)
    e = np.diff(r, axis=0)[:2]
    d = e[np.argmax(np.linalg.norm(e, axis=1))]
    a = np.degrees(np.arctan2(d[1], d[0]))
    if a <= -90:
        a += 180
    elif a > 90:
        a -= 180
    return float(a)


def _wrap180(a):
    return (a + 180) % 360 - 180


def check_guard(name, outline, frame_part, expect, guard, origin=(0.0, 0.0)):
    """Stop when OSM changed: area off by more than 2 percent, or the frame angle off by more than 1 degree.
    `expect.axis_fold` (spec 7.2): for an almost square outline, take the angle a_raw + k * fold nearest to the
    expected one, so that a swap of the long side does not stop the build. Return the frame angle.
    `origin` (brief 131, town.yaml `detail`): the centre of the town in a wider scene. GEOS gives another rectangle for an almost
    square outline far from (0, 0) (measured: 1.8 degrees at 4.1 km), so the angle is taken about this point."""
    if origin != (0.0, 0.0):
        frame_part = shapely.affinity.translate(frame_part, -origin[0], -origin[1])
    area, ang = outline.area, frame_angle(frame_part)
    fold = expect.get("axis_fold")
    if fold:
        ang = min((ang + k * fold for k in range(-2, 3)), key=lambda c: abs(_wrap180(c - expect["angle_deg"])))
        d_ang = _wrap180(ang - expect["angle_deg"])
    else:
        d_ang = (ang - expect["angle_deg"] + 90) % 180 - 90
    err = []
    if abs(area / expect["area_m2"] - 1) > guard["area_tol"]:
        err.append(f"outline area {area:.1f} m2, spec {expect['area_m2']} m2")
    if abs(d_ang) > expect.get("angle_tol_deg", guard["angle_tol_deg"]):       # a small, almost square tower may carry its own tolerance
        err.append(f"frame angle {ang:.2f} deg, spec {expect['angle_deg']} deg")
    if err:
        raise LandmarkError(f"{name}: OSM changed, review docs/specs/landmarks.md section 1.1 ({'; '.join(err)})")
    return ang


# ---------------------------------------------------------------- models

def rgb(hexcolor):
    h = hexcolor.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Parts:
    """Collects named parts: (name, mesh, colour)."""

    def __init__(self):
        self.items = []

    def add(self, name, mesh, color):
        if len(mesh):
            self.items.append((name, mesh, rgb(color)))


def _grow(rect, g):
    u0, u1, v0, v1 = rect
    return u0 - g, u1 + g, v0 - g, v1 + g


def _rect_ring(rect):
    u0, u1, v0, v1 = rect
    return np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def _rect_to_octagon(rect, c, r):
    """Bottom ring (8 vertices: every corner twice) and the octagon above it, for a squinch roof."""
    u0, u1, v0, v1 = rect
    corners = [(u1, v1), (u0, v1), (u0, v0), (u1, v0)]       # CCW from the +u +v corner
    return np.array([p for p in corners for _ in range(2)]), octagon(c[0], c[1], r)


def _dormers(P, parts):
    """C4: gabled dormers on the four slopes of C2. Positions are symmetric about each face centre."""
    c1, c2, c5, t1 = P["C1"], P["C2"], P["C5"], P["T1"]
    d = P["C4"]
    u0, u1 = c1["u"]
    v0, v1 = c1["v"]
    x_front = (d["sill"] - c2["h"][0]) / np.tan(np.radians(d["slope_deg"]))     # front face, inwards from the wall
    half = d["width"] / 2
    # (outward normal, wall point of the face centre, length of the face, zones along the face to skip)
    faces = [((0, -1), (0.0, v0), u1 - u0, [tuple(c5["u"])]),
             ((0, 1), (0.0, v1), u1 - u0, [tuple(t1["u"])]),
             ((-1, 0), (u0, (v0 + v1) / 2), v1 - v0, []),
             ((1, 0), (u1, (v0 + v1) / 2), v1 - v0, [])]
    count = 0
    for (ou, ov), (pu, pv), length, skips in faces:
        k_max = int((length / 2 - d["edge_margin"]) // d["pitch"])
        for k in range(-k_max, k_max + 1):
            s = k * d["pitch"]
            along = pu + s if ov else pv + s
            if any(a - d["skip"] - half < along < b + d["skip"] + half for a, b in skips):
                continue
            h_wall = d["sill"] + d["wall_height"]
            rect = (x_front, x_front + d["depth"], -half, half)
            w = box(*rect, d["sill"], h_wall)
            r = gable_roof(rect, h_wall, d["sill"] + d["height"], "u")
            # (d, s, h) -> frame: d runs inwards, from the wall point of the dormer centre
            base_u, base_v = (along, pv) if ov else (pu, along)
            args = (base_u, base_v, -ou, -ov)
            parts.add(f"C4.{count}.wall", place(w, *args), d["wall_color"])
            parts.add(f"C4.{count}.roof", place(r, *args), d["roof_color"])
            count += 1


def casa_sfatului(P, outline_uv):
    """Section 2.2. Returns the parts in the local frame."""
    parts = Parts()
    foot = -P["foot"]
    g0 = lambda h: foot if h == 0 else h            # a wall that starts at 0 goes down to the foot
    th = P["panel_thickness"]
    c1 = P["C1"]
    rect1 = (*c1["u"], *c1["v"])
    parts.add("C1", box(*rect1, g0(c1["h"][0]), c1["h"][1]), c1["color"])
    c2 = P["C2"]
    inset = _grow(rect1, -c2["inset"])
    parts.add("C2", frustum(_rect_ring(rect1), c2["h"][0], _rect_ring(inset), c2["h"][1]), c2["color"])
    c3 = P["C3"]
    parts.add("C3", hip_roof((*c3["u"], *c3["v"]), c3["eave"], c3["ridge"]), c3["color"])
    if P["C4"]["enabled"]:
        _dormers(P, parts)
    c5, c6, c7, c8 = P["C5"], P["C6"], P["C7"], P["C8"]
    rect5 = (*c5["u"], *c5["v"])
    parts.add("C5", box(*rect5, g0(c5["h"][0]), c5["h"][1]), c5["color"])
    parts.add("C6", gable_roof(rect5, c6["eave"], c6["ridge"], c6["ridge_axis"]), c6["color"])
    cu = c7["centre_u"]
    half = [(cu + x, h) for x, h in c7["half"]]
    outline = half + [(2 * cu - x, h) for x, h in reversed(half[:-1])]
    wall_v = c7["v"][0]
    parts.add("C7", slab(outline, wall_v - c7["front_extra"], c7["v"][1]), c7["color"])
    face = ("v", wall_v, -1)
    parts.add("C8.arcade", panel(face, (*c8["u"], *c8["h"]), 0.0, th), c8["color"])
    for i, du in enumerate(c8["pier_u"]):
        x = cu + du
        pw = c8["pier_width"] / 2
        parts.add(f"C8.pier{i}", panel(face, (x - pw, x + pw, *c8["h"]), 0.0, c8["pier_offset"] + th), c8["pier_color"])
    ar = c8["arches"]       # spec 8.1: round heads above the dark panel, flush with the piers
    for i, (a0, a1) in enumerate(ar["u"]):
        arch(parts, f"C8.arch{i}", face, a0, a1, ar["h_spring"], None, c8["pier_color"], top=ar["top"],
             offset=ar["offset"], thickness=th)
    # tower
    t1 = P["T1"]
    rect_t = (*t1["u"], *t1["v"])
    cu_t, cv_t = np.mean(t1["u"]), np.mean(t1["v"])
    parts.add("T1", box(*rect_t, g0(t1["h"][0]), t1["h"][1]), t1["color"])
    t2 = P["T2"]
    rect_c = _grow(rect_t, t2["grow"])
    parts.add("T2", box(*rect_c, *t2["h"]), t2["color"])
    t3 = P["T3"]
    s = t3["square"] / 2
    top = _rect_ring((cu_t - s, cu_t + s, cv_t - s, cv_t + s))
    parts.add("T3", frustum(_rect_ring(rect_c), t3["h"][0], top, t3["h"][1]), t3["color"])
    t4 = P["T4"]
    if t4["enabled"]:
        b = t4["base"]
        for i, (cu_, cv_) in enumerate([(rect_c[0], rect_c[2]), (rect_c[1], rect_c[2]),
                                        (rect_c[1], rect_c[3]), (rect_c[0], rect_c[3])]):
            # the pinnacle stands on the cornice: its base lies inside the corner
            su, sv = (1 if cu_ < cu_t else -1), (1 if cv_ < cv_t else -1)
            q = [(cu_ + su * x, cv_ + sv * y) for x, y in [(0, 0), (b, 0), (b, b), (0, b)]]
            parts.add(f"T4.{i}", cone(q, t4["h"][0], (cu_ + su * b / 2, cv_ + sv * b / 2), t4["h"][1]), t4["color"])
    t5 = P["T5"]
    s = t5["size"] / 2
    parts.add("T5", box(cu_t - s, cu_t + s, cv_t - s, cv_t + s, *t5["h"]), t5["color"])
    stack = P["T6"]["stack"]
    for i, ((r0, h0), (r1, h1)) in enumerate(zip(stack[:-1], stack[1:])):
        parts.add(f"T6.{i}", frustum(octagon(cu_t, cv_t, r0), h0, octagon(cu_t, cv_t, r1), h1), P["T6"]["color"])
    t7 = P["T7"]
    s = t7["size"] / 2
    parts.add("T7.spike", box(cu_t - s, cu_t + s, cv_t - s, cv_t + s, *t7["h"]), t7["color"])
    parts.add("T7.ball", prism(octagon(cu_t, cv_t, t7["ball_r"]), *t7["ball_h"]), t7["color"])
    t8 = P["T8"]
    s = t8["size"] / 2
    hh = (t8["centre_h"] - s, t8["centre_h"] + s)
    for i, f in enumerate([("v", rect_t[2], -1), ("v", rect_t[3], 1), ("u", rect_t[0], -1), ("u", rect_t[1], 1)]):
        if P.get("clocks"):
            break
        c = cu_t if f[0] == "v" else cv_t
        parts.add(f"T8.{i}", panel(f, (c - s, c + s, *hh), 0.0, th), t8["color"])
    return parts


def biserica_neagra(P, outline_uv):
    """Section 3.2. `outline_uv`: the live outline polygon in the local frame."""
    parts = Parts()
    foot = -P["foot"]
    g0 = lambda h: foot if h == 0 else h
    th = P["panel_thickness"]
    b1 = P["B1"]
    parts.add("B1", prism(outline_uv, g0(b1["h"][0]), b1["h"][1]), b1["color"])
    b2 = P["B2"]
    ring = outline_uv.buffer(b2["grow"], join_style="mitre").difference(outline_uv)
    parts.add("B2", prism(ring, *b2["h"]), b2["color"])
    b3, b4, b5 = P["B3"], P["B4"], P["B5"]
    parts.add("B3", hip_roof((*b3["u"], *b3["v"]), b3["eave"], b3["ridge"]), b3["color"])
    parts.add("B4", gable_roof((*b4["u"], *b4["v"]), b4["eave"], b4["ridge"], b4["ridge_axis"]), b4["color"])
    parts.add("B5", cone(b5["base"], b5["eave"], b5["apex"], b5["apex_h"]), b5["color"])

    def buttress(name, pu, pv, nu, nv, width, depth, top_h, pinnacle, color):
        e = P["B6"]["embed"]
        profile = [(-e, foot), (depth, foot), (depth, top_h - depth), (0.0, top_h), (-e, top_h)]
        parts.add(name, place(slab(profile, -width / 2, width / 2), pu, pv, nu, nv), color)
        if pinnacle:
            b7 = P["B7"]
            s = b7["base"] / 2
            d0 = 0.5                                           # pinnacle centre, from the wall
            sq = [(d0 - s, -s), (d0 + s, -s), (d0 + s, s), (d0 - s, s)]
            shaft = prism(sq, b7["shaft_from"], b7["h"][0])
            apex = (d0, 0.0)
            cn = cone(sq, b7["h"][0], apex, b7["h"][1])
            for sub, m in (("shaft", shaft), ("cone", cn)):
                parts.add(f"{name}.{sub}", place(m, pu, pv, nu, nv), b7["color"])

    b6 = P["B6"]
    apex = np.array(b5["apex"])
    for i, p in enumerate(b6["apse_points"]):
        n = np.array(p) - apex
        n /= np.linalg.norm(n)
        buttress(f"B6.apse{i}", p[0], p[1], n[0], n[1], b6["width"], b6["depth"], b6["top_h"], True, b6["color"])
    for i, u in enumerate(b6["south_wall"]["u"]):
        buttress(f"B6.s{i}", u, b6["south_wall"]["v"], 0, -1, b6["width"], b6["depth"], b6["top_h"], True, b6["color"])
    for i, u in enumerate(b6["north_wall"]["u"]):
        buttress(f"B6.n{i}", u, b6["north_wall"]["v"], 0, 1, b6["width"], b6["depth"], b6["top_h"], True, b6["color"])
    b8 = P["B8"]
    for i, u in enumerate(b8["u"]):
        buttress(f"B8.s{i}", u, b8["south_v"], 0, -1, b8["width"], b8["depth"], b8["top_h"], False, b8["color"])
        buttress(f"B8.n{i}", u, b8["north_v"], 0, 1, b8["width"], b8["depth"], b8["top_h"], False, b8["color"])
    # tower
    w1, w2, w3, w4, w5, w6, w7, w8 = (P[k] for k in ("W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8"))
    rect_w = (*w1["u"], *w1["v"])
    cu, cv = P["tower_centre"]
    parts.add("W1", box(*rect_w, g0(w1["h"][0]), w1["h"][1]), w1["color"])
    parts.add("W2", box(*_grow(rect_w, w2["grow"]), *w2["h"]), w2["color"])
    bottom, top = _rect_to_octagon(_grow(rect_w, w3["grow"]), (cu, cv), w3["r"])
    parts.add("W3", frustum(bottom, w3["h0"], top, w3["h1"]), w3["color"])
    parts.add("W4", prism(octagon(cu, cv, w4["r"]), *w4["h"]), w4["color"])
    parts.add("W5", frustum(octagon(cu, cv, w5["r0"]), w5["h0"], octagon(cu, cv, w5["r1"]), w5["h1"]), w5["color"])
    parts.add("W6", cone(octagon(cu, cv, w6["r"]), w6["h0"], (cu, cv), w6["apex_h"]), w6["color"])
    s, bl = w7["size"] / 2, w7["bar_len"] / 2
    parts.add("W7.post", box(cu - s, cu + s, cv - s, cv + s, *w7["h"]), w7["color"])
    parts.add("W7.bar", box(cu - s, cu + s, cv - bl, cv + bl, w7["bar_h"] - s, w7["bar_h"] + s), w7["color"])
    s = w8["size"] / 2
    hh = (w8["centre_h"] - s, w8["centre_h"] + s)
    for i, f in enumerate(w8["faces"]):
        if P.get("clocks"):
            break
        parts.add(f"W8.{i}", panel((f["axis"], f["coord"], f["sign"]), (f["along"] - s, f["along"] + s, *hh), 0.0, th), w8["color"])
    return parts


def _turret(parts, name, T, c):
    """Turret at the centre c: optional corbel, body, cone roof and optional spike (keys: see landmarks.yaml)."""
    if "corbel" in T:
        (r0, h0), (r1, h1) = T["corbel"]
        parts.add(f"{name}.corbel", frustum(octagon(*c, r0), h0, octagon(*c, r1), h1), T["body_color"])
    parts.add(f"{name}.body", prism(octagon(*c, T["r"]), *T["h"]), T["body_color"])
    parts.add(f"{name}.roof", cone(octagon(*c, T["roof_r"]), T["h"][1], c, T["apex_h"]), T["roof_color"])
    if "spike" in T:
        sp = T["spike"]
        s = sp["size"] / 2
        parts.add(f"{name}.spike", box(c[0] - s, c[0] + s, c[1] - s, c[1] + s, T["apex_h"], sp["top"]), sp["color"])


def _finial(parts, name, c, T, color):
    """Ball, cross post and cross bar on a spire (NI6, NI10)."""
    parts.add(f"{name}.ball", prism(octagon(*c, T["ball_r"]), *T["ball_h"]), color)
    s, bl = T["post"] / 2, T["bar_len"] / 2
    parts.add(f"{name}.post", box(c[0] - s, c[0] + s, c[1] - s, c[1] + s, *T["post_h"]), color)
    parts.add(f"{name}.bar", box(c[0] - s, c[0] + s, c[1] - bl, c[1] + bl, T["bar_h"] - s, T["bar_h"] + s), color)


def _unit(n):
    n = np.array(n, float)
    return n / np.linalg.norm(n)


def turnul_alb(P, outline_uv):
    """Section 9.2. Bartizans are boxes placed on the wall with place(): anchor and outward normal."""
    parts = Parts()
    al1, al2, al3 = P["AL1"], P["AL2"], P["AL3"]
    parts.add("AL1", prism(outline_uv, -P["foot"] if al1["h"][0] == 0 else al1["h"][0], al1["h"][1]), al1["color"])
    parts.add("AL2", prism(Polygon(outline_uv.exterior, [P["inset_ring"]]), *al2["h"]), al2["color"])
    parts.add("AL3", prism(P["inset_ring"], *al3["h"]), al3["color"])
    for key in ("AL4", "AL5"):
        for k, b in enumerate(P[key]["anchors"]):
            rect = (*P[key]["d"], *P[key]["s"])
            args = (*b["at"], *_unit(b["n"]))
            parts.add(f"{key}.{k}.wall", place(box(*rect, *P[key]["h"]), *args), P[key]["wall_color"])
            parts.add(f"{key}.{k}.roof", place(gable_roof(rect, P[key]["eave"], P[key]["ridge"], "u"), *args),
                      P[key]["roof_color"])
    return parts


def turnul_negru(P, outline_uv):
    """Section 10.2. The bottom ring is the measured ring of the spec, in the vertex order of the top ring."""
    parts = Parts()
    ng1, ng2, ng3 = P["NG1"], P["NG2"], P["NG3"]
    parts.add("NG1", frustum(P["ring"], -P["foot"], ng1["top_ring"], ng1["h"]), ng1["color"])
    parts.add("NG2", prism(ng1["top_ring"], *ng2["h"]), ng2["color"])
    parts.add("NG3", cone(ng3["base"], ng3["h"], ng3["apex"], ng3["apex_h"]), ng3["color"])
    return parts


def poarta_ecaterinei(P, outline_uv):
    """Section 11.2."""
    parts = Parts()
    foot = -P["foot"]
    th = P["panel_thickness"]
    ec1, ec2, ec3, ec4 = P["EC1"], P["EC2"], P["EC3"], P["EC4"]
    rect1 = (*ec1["u"], *ec1["v"])
    parts.add("EC1", box(*rect1, foot, ec1["h"][1]), ec1["color"])
    west, east = ("v", ec1["v"][0], -1), ("v", ec1["v"][1], 1)
    parts.add("EC2", panel(west, (*ec2["u"], foot, ec2["h"][1]), ec2["offset"], th), ec2["color"])
    arch(parts, "EC3", west, *ec3["u"], ec3["h_spring"], ec3["dark"], ec2["color"], top=ec3["top"],
         offset=ec3["offset"], thickness=th, foot=foot)
    arch(parts, "EC4", east, *ec4["u"], ec4["h_spring"], ec4["dark"], ec1["color"], top=ec4["top"],
         thickness=th, foot=foot)
    ec5, ec6, ec7 = P["EC5"], P["EC6"], P["EC7"]
    cu, cv = ec5["centre"]
    s = ec5["square"] / 2
    sq = _rect_ring((cu - s, cu + s, cv - s, cv + s))
    if "base" in ec5:      # spec 17 (L10): a square between the turrets, so that the turret bodies stand free
        b = ec5["base"] / 2
        bottom = _rect_ring((cu - b, cu + b, cv - b, cv + b))
    else:
        bottom = _rect_ring(_grow(rect1, ec5["grow"]))
    parts.add("EC5", frustum(bottom, ec5["h"][0], sq, ec5["h"][1]), ec5["color"])
    parts.add("EC6", cone(sq, ec5["h"][1], (cu, cv), ec6["apex_h"]), ec6["color"])
    s = ec7["size"] / 2
    parts.add("EC7.spike", box(cu - s, cu + s, cv - s, cv + s, ec6["apex_h"], ec7["top"]), ec7["color"])
    parts.add("EC7.ball", prism(octagon(cu, cv, ec7["ball_r"]), *ec7["ball_h"]), ec7["color"])
    for i, c in enumerate(P["EC8"]["centres"]):
        _turret(parts, f"EC8.{i}", P["EC8"], c)
    return parts


def bastionul_tesatorilor(P, outline_uv):
    """Section 12.3. The rings S, M, C77, C have 11 vertices in the same order. The towers are plain YAML corners."""
    parts = Parts()
    foot = -P["foot"]
    S, M, C77, C = (P["rings"][k] for k in ("S", "M", "C77", "C"))
    ts1, ts2, ts3, ts4, ts5 = (P[k] for k in ("TS1", "TS2", "TS3", "TS4", "TS5"))
    if P["open_courtyard"]:
        # decision (brief 12): the prism of S and the frustum S -> M of the spec are solid and close the courtyard
        # at 7.0 and 8.2 m, in tile colour. TS1 gets the hole C77 (the gallery ring TS4 fills it up to C; a hole C would
        # put the TS1 wall in the plane of the TS4 wall) and TS2 is a loft (a tube, no caps).
        parts.add("TS1", prism(Polygon(S, [C77]), foot, ts1["h"][1]), ts1["color"])
        parts.add("TS2", loft([(S, ts2["h"][0]), (M, ts2["h"][1]), (M, ts2["h"][0])]), ts2["color"])
    else:
        parts.add("TS1", prism(S, foot, ts1["h"][1]), ts1["color"])
        parts.add("TS2", frustum(S, ts2["h"][0], M, ts2["h"][1]), ts2["color"])
    # spec 17.1: an eave level for each vertex. rise[i] lifts vertex i of M, C77, C and the ridge ring alike.
    rise = np.asarray(P.get("rise") or np.zeros(len(M)), float)
    assert len(rise) == len(M), "rise needs one value for each vertex of the ring"
    top = ts3["h"][1] + rise
    parts.add("TS3", loft([(M, foot), (M, top), (C77, top), (C77, foot)]), ts3["color"])
    top4 = ts4["h"][1] + rise
    parts.add("TS4", loft([(C77, foot), (C77, top4), (C, top4), (C, foot)]), ts4["color"])
    # spec 17 (L11): the ring roof has an outer slope. Wall top (M) -> ridge ring R, `ridge_t` of the way to C -> courtyard
    # edge C; the underside lies flat on TS3 and TS4. With ridge_t 0 the roof is the spec 12.3 loft with its vertical band.
    t = ts5.get("ridge_t", 0.0)
    if t > 0:
        R = np.asarray(M, float) + t * (np.asarray(C, float) - np.asarray(M, float))
        parts.add("TS5", loft([(M, top), (R, ts5["h_outer"] + rise), (C, top)]), ts5["color"])
    else:
        parts.add("TS5", loft([(M, ts5["h_outer"] + rise), (C, top), (M, top)]), ts5["color"])
    for name, T in P["towers"].items():
        rect = (*T["d"], *T["s"])
        args = (*T["corner"], *_unit(T["n"]))
        parts.add(f"TS.{name}.wall", place(box(*rect, foot, T["h"]), *args), T["wall_color"])
        c = ((rect[0] + rect[1]) / 2, (rect[2] + rect[3]) / 2)
        parts.add(f"TS.{name}.roof", place(cone(_rect_ring(_grow(rect, T["grow"])), T["h"], c, T["apex_h"]), *args),
                  T["roof_color"])
    return parts


def biserica_sf_nicolae(P, outline_uv):
    """Section 13.2."""
    parts = Parts()
    foot = -P["foot"]
    th = P["panel_thickness"]
    ni1, ni2, ni3 = P["NI1"], P["NI2"], P["NI3"]
    parts.add("NI1", prism(outline_uv, foot, ni1["h"][1]), ni1["color"])
    parts.add("NI2", gable_roof((*ni2["u"], *ni2["v"]), ni2["eave"], ni2["ridge"], "u"), ni2["color"])
    parts.add("NI3", cone(ni3["base"], ni3["eave"], ni3["apex"], ni3["apex_h"]), ni3["color"])
    for i, r in enumerate(P["NI4"]["roofs"]):
        parts.add(f"NI4.{i}", hip_roof((*r["u"], *r["v"]), r["eave"], r["ridge"]), P["NI4"]["color"])
    ni5, ni6 = P["NI5"], P["NI6"]                       # clock tower
    rect5 = (*ni5["u"], *ni5["v"])
    parts.add("NI5", box(*rect5, foot, ni5["h"][1]), ni5["color"])
    c6 = ni6["centre"]
    bottom, top = _rect_to_octagon(_grow(rect5, ni6["grow"]), c6, ni6["r"])
    parts.add("NI6.squinch", frustum(bottom, ni5["h"][1], top, ni6["h1"]), ni6["color"])
    parts.add("NI6.cone", cone(octagon(*c6, ni6["r"]), ni6["h1"], c6, ni6["apex_h"]), ni6["color"])
    _finial(parts, "NI6", c6, ni6, ni6["color_gold"])
    s = P["NI7"]["size"] / 2
    hh = (P["NI7"]["centre_h"] - s, P["NI7"]["centre_h"] + s)
    for i, f in enumerate(P["NI7"]["faces"]):
        parts.add(f"NI7.{i}", panel((f["axis"], f["coord"], f["sign"]), (f["along"] - s, f["along"] + s, *hh), 0.0, th),
                  P["NI7"]["color"])
    for i, c in enumerate(P["NI8"]["centres"]):
        _turret(parts, f"NI8.{i}", {**P["NI8"], "h": [foot, P["NI8"]["h"][1]]}, c)
    ni9, ni10 = P["NI9"], P["NI10"]                     # main tower
    rect9 = (*ni9["u"], *ni9["v"])
    parts.add("NI9", box(*rect9, foot, ni9["h"][1]), ni9["color"])
    rect_c = _grow(rect9, ni9["grow"])
    parts.add("NI9.cornice", box(*rect_c, *ni9["cornice_h"]), ni9["cornice_color"])
    c10 = ni10["centre"]
    bottom, top = _rect_to_octagon(rect_c, c10, ni10["r0"])
    parts.add("NI10.squinch", frustum(bottom, ni9["cornice_h"][1], top, ni10["h0"]), ni10["color"])
    parts.add("NI10.taper", frustum(octagon(*c10, ni10["r0"]), ni10["h0"], octagon(*c10, ni10["r1"]), ni10["h1"]),
              ni10["color"])
    parts.add("NI10.cone", cone(octagon(*c10, ni10["r1"]), ni10["h1"], c10, ni10["apex_h"]), ni10["color"])
    _finial(parts, "NI10", c10, ni10, ni10["color_gold"])
    for key in ("NI11", "NI12"):
        for i, c in enumerate(P[key]["centres"]):
            _turret(parts, f"{key}.{i}", P[key], c)
    _turret(parts, "NI13", P["NI13"], P["NI13"]["centre"])
    return parts


def poarta_schei(P, outline_uv):
    """Section 14.2."""
    parts = Parts()
    foot = -P["foot"]
    sc1, sc2, sc3, sc4 = P["SC1"], P["SC2"], P["SC3"], P["SC4"]
    rect1 = (*sc1["u"], *sc1["v"])
    parts.add("SC1", box(*rect1, foot, sc1["h"][1]), sc1["color"])
    parts.add("SC2", frustum(_rect_ring(rect1), sc2["h"][0], _rect_ring(_grow(rect1, -sc2["inset"])), sc2["h"][1]),
              sc2["color"])
    parts.add("SC3", box(*sc3["u"], *sc3["v"], *sc3["h"]), sc3["color"])
    for fi, face in enumerate((("v", sc1["v"][0], -1), ("v", sc1["v"][1], 1))):
        for i, (a0, a1, hs) in enumerate(sc4["arches"]):
            arch(parts, f"SC4.{fi}.{i}", face, a0, a1, hs, sc4["dark"], sc1["color"], thickness=P["panel_thickness"],
                 foot=foot)
    return parts


def _wedge(rect, h0, h1, side):
    """A lean-to wedge on a rectangle: it rises from h0 at the far edge to h1 over the edge `side` ("+u", "-u", "+v", "-v"),
    where it ends in a vertical wall. A `frustum` whose top ring has repeated vertices (spec 19.2 PP7)."""
    u0, u1, v0, v1 = rect
    bottom = np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    a, b = {"-v": (0, 1), "+u": (1, 2), "+v": (2, 3), "-u": (3, 0)}[side]
    top = bottom.copy()
    top[(a - 1) % 4], top[(b + 1) % 4] = bottom[a], bottom[b]
    return frustum(bottom, h0, top, h1)


def biserica_petru_pavel(P, outline_uv):
    """Part 3 section 19.2."""
    parts = Parts()
    foot = -P["foot"]
    pp1, pp2, pp3 = P["PP1"], P["PP2"], P["PP3"]
    parts.add("PP1", prism(outline_uv, foot, pp1["h"][1]), pp1["color"])
    parts.add("PP2", box(*pp2["u"], *pp2["v"], *pp2["h"]), pp2["color"])
    parts.add("PP3", prism(pp3["ring"], *pp3["h"]), pp3["color"])
    pp4, pp5, pp6 = P["PP4"], P["PP5"], P["PP6"]
    parts.add("PP4", gable_roof((*pp4["u"], *pp4["v"]), pp4["eave"], pp4["ridge"], "u"), pp4["color"])
    parts.add("PP5", gable_roof((*pp5["u"], *pp5["v"]), pp5["eave"], pp5["ridge"], "u"), pp5["color"])
    parts.add("PP6", cone(pp6["base"], pp6["eave"], pp6["apex"], pp6["apex_h"]), pp6["color"])
    for key in ("PP7", "PP8"):
        w = P[key]
        parts.add(key, _wedge((*w["u"], *w["v"]), w["h"][0], w["h"][1], w["high_side"]), w["color"])
    pp9, pp10, pp11, pp12 = P["PP9"], P["PP10"], P["PP11"], P["PP12"]
    rect9 = (*pp9["u"], *pp9["v"])
    parts.add("PP9", box(*rect9, foot, pp9["h"][1]), pp9["color"])
    parts.add("PP10", box(*_grow(rect9, pp10["grow"]), *pp10["h"]), pp10["color"])
    c = pp11["centre"]
    bottom, top = _rect_to_octagon(_grow(rect9, pp11["grow"]), c, pp11["r"])
    parts.add("PP11.squinch", frustum(bottom, pp10["h"][1], top, pp11["neck_h"][0]), pp11["color"])
    n0, n1 = pp11["neck_h"]
    parts.add("PP11.neck", prism(octagon(*c, pp11["r"]), n0, n1), pp11["color"])
    stack = pp11["stack"]                              # (radius, h) from the neck top to the cone base
    for i, ((r0, h0), (r1, h1)) in enumerate(zip(stack[:-1], stack[1:])):
        parts.add(f"PP11.{i}", frustum(octagon(*c, r0), h0, octagon(*c, r1), h1), pp11["color"])
    parts.add("PP11.cone", cone(octagon(*c, stack[-1][0]), stack[-1][1], c, pp11["apex_h"]), pp11["color"])
    _finial(parts, "PP12", c, pp12, pp12["color"])
    for i, r in enumerate(P["PP13"]["boxes"]):
        parts.add(f"PP13.{i}", box(*r["u"], *r["v"], *P["PP13"]["h"]), P["PP13"]["color"])
    return parts


def biserica_adormirea(P, outline_uv):
    """Part 3 section 20.2."""
    parts = Parts()
    foot = -P["foot"]
    ad1, ad2, ad3, ad4 = P["AD1"], P["AD2"], P["AD3"], P["AD4"]
    parts.add("AD1", prism(outline_uv, foot, ad1["h"][1]), ad1["color"])
    parts.add("AD2", gable_roof((*ad2["u"], *ad2["v"]), ad2["eave"], ad2["ridge"], "u"), ad2["color"])
    parts.add("AD3", cone(ad3["base"], ad3["eave"], ad3["apex"], ad3["apex_h"]), ad3["color"])
    parts.add("AD4", hip_roof((*ad4["u"], *ad4["v"]), ad4["eave"], ad4["ridge"]), ad4["color"])
    ad5, ad6, ad7, ad8, ad9, ad10 = (P[k] for k in ("AD5", "AD6", "AD7", "AD8", "AD9", "AD10"))
    rect5 = (*ad5["u"], *ad5["v"])
    c = P["tower_centre"]
    parts.add("AD5", box(*rect5, foot, ad5["h"][1]), ad5["color"])
    rect6 = _grow(rect5, ad6["grow"])
    parts.add("AD6", box(*rect6, *ad6["h"]), ad6["color"])
    bottom, top = _rect_to_octagon(rect6, c, ad7["r"])
    parts.add("AD7", frustum(bottom, ad6["h"][1], top, ad7["h"]), ad7["color"])
    parts.add("AD8.belfry", prism(octagon(*c, ad8["r"]), *ad8["h"]), ad8["color"])
    parts.add("AD8.cornice", prism(octagon(*c, ad8["cornice_r"]), *ad8["cornice_h"]), ad8["cornice_color"])
    stack = ad9["stack"]
    for i, ((r0, h0), (r1, h1)) in enumerate(zip(stack[:-1], stack[1:])):
        parts.add(f"AD9.{i}", frustum(octagon(*c, r0), h0, octagon(*c, r1), h1), ad9["color"])
    parts.add("AD9.cone", cone(octagon(*c, stack[-1][0]), stack[-1][1], c, ad9["apex_h"]), ad9["color"])
    _finial(parts, "AD10", c, ad10, ad10["color"])
    return parts


def _stack(parts, name, c, stack, color):
    """Frustums of octagons on the axis `c`: `stack` is a list of (radius, h) pairs from bottom to top."""
    for i, ((r0, h0), (r1, h1)) in enumerate(zip(stack[:-1], stack[1:])):
        parts.add(f"{name}.{i}", frustum(octagon(*c, r0), h0, octagon(*c, r1), h1), color)


def _ngon_stack(parts, name, c, n, rings, color, start_deg=0.0):
    """Frustums of n-gons on the axis `c`: `rings` is a list of (radius, h) pairs from bottom to top. A last radius of 0 makes
    a cone for the last step (spec landmarks-new-towns.md 5.3)."""
    for i, ((r0, h0), (r1, h1)) in enumerate(zip(rings[:-1], rings[1:])):
        if r1 == 0:
            parts.add(f"{name}.{i}", cone(ngon(*c, r0, n, start_deg), h0, c, h1), color)
        else:
            parts.add(f"{name}.{i}", frustum(ngon(*c, r0, n, start_deg), h0, ngon(*c, r1, n, start_deg), h1), color)


def turnul_cu_ceas(P, outline_uv):
    """Sighisoara spec 3.2. The tower box stands on a level floor (`floor_m`); the gate buildings are the outline minus the box."""
    parts = Parts()
    foot = -P["foot"]
    g0 = lambda h: foot if h == 0 else h
    th = P["panel_thickness"]
    ct1 = P["CT1"]
    rect = (*ct1["u"], *ct1["v"])
    c = P["tower_centre"]
    parts.add("CT1", box(*rect, g0(ct1["h"][0]), ct1["h"][1]), ct1["color"])
    parts.add("CT2", box(*rect, *P["CT2"]["h"]), P["CT2"]["color"])
    parts.add("CT3", box(*rect, *P["CT3"]["h"]), P["CT3"]["color"])
    ct4 = P["CT4"]
    s = ct4["size"] / 2
    hh = (ct4["centre_h"] - s, ct4["centre_h"] + s)
    for i, f in enumerate(ct4["faces"]):
        if P.get("clocks"):
            break
        parts.add(f"CT4.{i}", panel((f["axis"], f["coord"], f["sign"]), (ct4["along"] - s, ct4["along"] + s, *hh), 0.0, th), ct4["color"])
    parts.add("CT5", box(*rect, *P["CT5"]["h"]), P["CT5"]["color"])
    ct6 = P["CT6"]
    parts.add("CT6", box(*_grow(rect, -ct6["inset"]), *ct6["h"]), ct6["color"])
    ct7, ct8 = P["CT7"], P["CT8"]
    parts.add("CT7", frustum(_rect_ring(rect), ct7["h"][0], _rect_ring(ct7["top"]), ct7["h"][1]), ct7["color"])
    parts.add("CT8", frustum(_rect_ring(ct7["top"]), ct8["h"][0], _rect_ring(ct8["top"]), ct8["h"][1]), ct8["color"])
    ct9 = P["CT9"]
    parts.add("CT9", prism(octagon(*c, ct9["r"]), *ct9["h"]), ct9["color"])
    _stack(parts, "CT10", c, P["CT10"]["stack"], P["CT10"]["color"])
    ct11 = P["CT11"]
    parts.add("CT11", prism(octagon(*c, ct11["r"]), *ct11["h"]), ct11["color"])
    _stack(parts, "CT12", c, P["CT12"]["stack"], P["CT12"]["color"])
    ct13 = P["CT13"]
    parts.add("CT13.shaft", prism(octagon(*c, ct13["r"]), *ct13["h"]), ct13["color"])
    parts.add("CT13.cone", cone(octagon(*c, ct13["cone_r"]), ct13["h"][1], c, ct13["apex_h"]), ct13["color"])
    ct14 = P["CT14"]
    _finial(parts, "CT14", c, ct14, ct14["color"])
    ct15 = P["CT15"]
    for i, tc in enumerate(ct15["centres"]):
        s = ct15["base"] / 2
        t = ct15["top"] / 2
        parts.add(f"CT15.{i}.pyramid", frustum(_rect_ring((tc[0] - s, tc[0] + s, tc[1] - s, tc[1] + s)), ct15["h"][0],
                                               _rect_ring((tc[0] - t, tc[0] + t, tc[1] - t, tc[1] + t)), ct15["h"][1]), ct15["pyramid_color"])
        parts.add(f"CT15.{i}.drum", prism(octagon(*tc, ct15["r"]), *ct15["drum_h"]), ct15["metal_color"])
        parts.add(f"CT15.{i}.onion", frustum(octagon(*tc, ct15["r"]), ct15["drum_h"][1], octagon(*tc, ct15["onion_r"]), ct15["onion_h"]), ct15["metal_color"])
        parts.add(f"CT15.{i}.cone", cone(octagon(*tc, ct15["onion_r"]), ct15["onion_h"], tc, ct15["apex_h"]), ct15["pyramid_color"])
        sp = ct15["spike"] / 2
        parts.add(f"CT15.{i}.spike", box(tc[0] - sp, tc[0] + sp, tc[1] - sp, tc[1] + sp, ct15["apex_h"], ct15["spike_top"]), ct15["spike_color"])
    ct16 = P["CT16"]
    rest = outline_uv.difference(shapely_box(*rect))
    for k, piece in enumerate(getattr(rest, "geoms", [rest])):
        if piece.geom_type == "Polygon" and piece.area > 1.0:
            parts.add(f"CT16.{k}", prism(piece, foot, ct16["h"][1]), ct16["color"])
    for k, r in enumerate(P["CT17"]["roofs"]):
        parts.add(f"CT17.{k}", hip_roof((*r["u"], *r["v"]), P["CT17"]["eave"], P["CT17"]["ridge"]), P["CT17"]["color"])
    return parts


def biserica_din_deal(P, outline_uv):
    """Sighisoara spec 4.2."""
    parts = Parts()
    foot = -P["foot"]
    de1, de2, de3, de4, de5 = (P[k] for k in ("DE1", "DE2", "DE3", "DE4", "DE5"))
    parts.add("DE1", prism(outline_uv, foot, de1["h"][1]), de1["color"])
    parts.add("DE2", prism(de2["ring"], *de2["h"]), de2["color"])
    parts.add("DE3", gable_roof((*de3["u"], *de3["v"]), de3["eave"], de3["ridge"], "u"), de3["color"])
    parts.add("DE4", gable_roof((*de4["u"], *de4["v"]), de4["eave"], de4["ridge"], "u"), de4["color"])
    parts.add("DE5", cone(de5["base"], de5["eave"], de5["apex"], de5["apex_h"]), de5["color"])
    de6, de7, de8, de9, de10, de11 = (P[k] for k in ("DE6", "DE7", "DE8", "DE9", "DE10", "DE11"))
    rect6 = (*de6["u"], *de6["v"])
    c = P["tower_centre"]
    parts.add("DE6", box(*rect6, foot, de6["h"][1]), de6["color"])
    parts.add("DE7", frustum(_rect_ring(rect6), de7["h"][0], _rect_ring(de7["top"]), de7["h"][1]), de7["color"])
    parts.add("DE8", box(*de7["top"], *de8["h"]), de8["color"])
    bottom, top = _rect_to_octagon(_grow(de7["top"], de9["grow"]), c, de9["r"])
    parts.add("DE9.squinch", frustum(bottom, de8["h"][1], top, de9["h"]), de9["color"])
    parts.add("DE9.cone", cone(octagon(*c, de9["r"]), de9["h"], c, de9["apex_h"]), de9["color"])
    parts.add("DE10.ball", prism(octagon(*c, de10["ball_r"]), *de10["ball_h"]), de10["color"])
    s = de10["spike"] / 2
    parts.add("DE10.spike", box(c[0] - s, c[0] + s, c[1] - s, c[1] + s, *de10["spike_h"]), de10["color"])
    parts.add("DE11", _wedge((*de11["u"], *de11["v"]), *de11["h"], de11["high_side"]), de11["color"])
    return parts


def biserica_manastirii(P, outline_uv):
    """Sighisoara spec 5.2."""
    parts = Parts()
    foot = -P["foot"]
    ma1, ma2, ma3, ma4, ma5, ma6 = (P[k] for k in ("MA1", "MA2", "MA3", "MA4", "MA5", "MA6"))
    parts.add("MA1", prism(outline_uv, foot, ma1["h"][1]), ma1["color"])
    parts.add("MA2", gable_roof((*ma2["u"], *ma2["v"]), ma2["eave"], ma2["ridge"], "u"), ma2["color"])
    parts.add("MA3", cone(ma3["base"], ma3["eave"], ma3["apex"], ma3["apex_h"]), ma3["color"])
    parts.add("MA4", gable_roof((*ma4["u"], *ma4["v"]), ma4["eave"], ma4["ridge"], "u"), ma4["color"])
    parts.add("MA5", cone(ma5["base"], ma5["eave"], ma5["apex"], ma5["apex_h"]), ma5["color"])
    parts.add("MA6", hip_roof((*ma6["u"], *ma6["v"]), ma6["eave"], ma6["ridge"]), ma6["color"])
    ma7, ma8, ma9 = P["MA7"], P["MA8"], P["MA9"]
    rect7 = (*ma7["u"], *ma7["v"])
    c = P["tower_centre"]
    parts.add("MA7", box(*rect7, foot, ma7["h"][1]), ma7["color"])
    bottom, top = _rect_to_octagon(_grow(rect7, ma8["grow"]), c, ma8["r"])
    parts.add("MA8.squinch", frustum(bottom, ma7["h"][1], top, ma8["h"]), ma8["color"])
    parts.add("MA8.cone", cone(octagon(*c, ma8["r"]), ma8["h"], c, ma8["apex_h"]), ma8["color"])
    parts.add("MA9.ball", prism(octagon(*c, ma9["ball_r"]), *ma9["ball_h"]), ma9["color"])
    s = ma9["spike"] / 2
    parts.add("MA9.spike", box(c[0] - s, c[0] + s, c[1] - s, c[1] + s, *ma9["spike_h"]), ma9["color"])
    return parts


def _section_loft(us, sections):
    """A closed solid along `u`: `sections[k]` is a convex polygon [(v, h)] at `us[k]`, the same vertex count and order for all.
    Quads between the sections, a flat cap at each end. The triangles face outwards (brief 22)."""
    out = []
    n = len(sections[0])
    tri = lambda a, b, c, ref: (a, b, c) if np.dot(np.cross(np.subtract(b, a), np.subtract(c, a)), np.subtract(np.mean([a, b, c], 0), ref)) > 0 else (a, c, b)
    for k in range(len(us) - 1):
        pa = [(us[k], v, h) for v, h in sections[k]]
        pb = [(us[k + 1], v, h) for v, h in sections[k + 1]]
        ref = np.mean(pa + pb, axis=0)
        for i in range(n):
            j = (i + 1) % n
            out += [tri(pa[i], pa[j], pb[j], ref), tri(pa[i], pb[j], pb[i], ref)]
    for k, sgn in ((0, -1), (len(us) - 1, 1)):
        pts = [(us[k], v, h) for v, h in sections[k]]
        ref = np.mean(pts, axis=0) - np.array([sgn, 0.0, 0.0])      # a point behind the cap: the normal points away from it
        out += [tri(pts[0], pts[i], pts[i + 1], ref) for i in range(1, n - 1)]
    return np.array(out, float)


def scara_acoperita(P, outline_uv):
    """Sighisoara spec 6.3, brief 22: a covered timber gallery along a line. The frame is the line frame (`u` up the stairs).
    `profile`: the terrain above z_base at `stations` along `u` (set by build_line_model). The parts use every `step`-th station
    (the gallery is a chain of straight pieces): two low board walls (SA1), the roof (SA2, a closed gable solid) and posts
    (SA3) at each used station, both sides. Every part is a closed solid. The ends of the roof are the gable fronts."""
    parts = Parts()
    z, us = P["profile"], P["stations"]
    sa1, sa2, sa3 = P["SA1"], P["SA2"], P["SA3"]
    k = P.get("step", 2)
    idx = list(range(0, len(us), k))
    if idx[-1] != len(us) - 1:
        idx.append(len(us) - 1)
    U, Z = [us[i] for i in idx], [z[i] for i in idx]
    wx, t = sa1["half_width"], sa1["thickness"]
    for side, name in ((-1, "SA1.right"), (1, "SA1.left")):
        v0, v1 = sorted((side * (wx - t), side * wx))
        sec = [[(v0, g - sa1["foot"]), (v1, g - sa1["foot"]), (v1, g + sa1["wall_h"]), (v0, g + sa1["wall_h"])] for g in Z]
        parts.add(name, _section_loft(U, sec), sa1["color"])
    w = sa2["half_width"]
    sec = [[(-w, g + sa2["eave"]), (0.0, g + sa2["ridge"]), (w, g + sa2["eave"]), (w, g + sa2["soffit"]), (-w, g + sa2["soffit"])] for g in Z]
    parts.add("SA2", _section_loft(U, sec), sa2["color"])
    p = sa3["size"] / 2
    for i, (u, g) in enumerate(zip(U, Z)):
        for side in (-1, 1):
            c = side * (wx - t / 2)
            parts.add(f"SA3.{i}.{side}", box(u - p, u + p, c - p, c + p, g + sa1["wall_h"] - 0.2, g + sa3["top"]), sa3["color"])
    return parts


def wall_tower(P, outline_uv):
    """One shared model for the towers of the citadel wall (spec landmarks-sighisoara.md 7, brief 18). A prism of the outline
    (`body`), an optional wider top (`corbel`), a roof (`roof.kind`: hip, pyramid, cone, cone_hull, mono) or an octagonal top
    storey (`top`), optional turrets and round arches. All heights are above the floor (`floor_m`)."""
    parts = Parts()
    foot = -P["foot"]
    b = P["body"]
    parts.add("body", prism(outline_uv, foot, b["h"]), b["color"])
    u0, v0, u1, v1 = outline_uv.bounds
    rect = (u0, u1, v0, v1)
    if "corbel" in P:
        c = P["corbel"]
        parts.add("corbel", box(*_grow(rect, c["grow"]), *c["h"]), c["color"])
    r = P["roof"]
    g = r.get("grow", 0.0)
    rect = tuple(r["rect"]) if "rect" in r else rect          # an outline with a tab: the roof stands on the main block
    if "top" in P:                                           # an octagonal storey and a cone roof (Turnul Cositorarilor)
        t = P["top"]
        c = t["centre"]
        parts.add("top", prism(octagon(*c, t["r"]), *t["h"]), t["color"])
        parts.add("top.roof", cone(octagon(*c, t["roof_r"]), t["h"][1], c, r["apex_h"]), r["color"])
    elif r["kind"] == "hip":
        parts.add("roof", hip_roof(_grow(rect, g), r["eave"], r["ridge"]), r["color"])
    elif r["kind"] == "pyramid":
        parts.add("roof", cone(_rect_ring(_grow(rect, g)), r["eave"], r.get("apex", [(u0 + u1) / 2, (v0 + v1) / 2]), r["apex_h"]), r["color"])
    elif r["kind"] in ("cone", "cone_hull"):
        poly = outline_uv.convex_hull if r["kind"] == "cone_hull" else outline_uv
        poly = poly.buffer(g, join_style="mitre") if g else poly
        ring = _ring(orient(poly, 1.0).exterior.coords)
        parts.add("roof", cone(ring, r["eave"], r.get("apex", [poly.centroid.x, poly.centroid.y]), r["apex_h"]), r["color"])
    elif r["kind"] == "mono":
        parts.add("roof", _wedge(_grow(rect, g), r["eave"], r["ridge"], r["high_side"]), r["color"])
    for i, tc in enumerate(P.get("turrets", {}).get("centres", [])):
        _turret(parts, f"turret{i}", P["turrets"], tc)
    for i, a in enumerate(P.get("arches", [])):
        arch(parts, f"arch{i}", tuple(a["face"]), a["span"][0], a["span"][1], a["h_spring"], a["dark"], b["color"], top=a.get("top"),
             thickness=P.get("panel_thickness", 0.05), foot=foot)
    return parts


def casa_parohiala(P, outline_uv):
    """Brief 22: the church house on Piata Sfatului (way/314375353). A facade block on the outline, a low gable roof behind
    the facade, a cornice band on the facade (the end of the outline at the lowest `u`), and an octagonal bell tower with a
    dark belfry band, a silver dome and a cross. Heights are above the floor."""
    parts = Parts()
    foot = -P["foot"]
    b, r, c = P["body"], P["roof"], P["cornice"]
    parts.add("body", prism(outline_uv, foot, b["h"]), b["color"])
    parts.add("roof", gable_roof(tuple(r["rect"]), r["eave"], r["ridge"], "u"), r["color"])
    parts.add("cornice", box(*c["u"], *c["v"], *c["h"]), c["color"])
    t = P["tower"]
    ctr = t["centre"]
    parts.add("tower", prism(octagon(*ctr, t["r"]), *t["h"]), t["color"])
    parts.add("tower.belfry", prism(octagon(*ctr, t["r"] + 0.05), *t["belfry_h"]), t["belfry_color"])
    stack = t["dome"]
    _stack(parts, "dome", ctr, stack, t["dome_color"])
    parts.add("dome.cone", cone(octagon(*ctr, stack[-1][0]), stack[-1][1], ctr, t["apex_h"]), t["dome_color"])
    x = t["cross"]
    s = x["post"] / 2
    parts.add("cross.post", box(ctr[0] - s, ctr[0] + s, ctr[1] - s, ctr[1] + s, *x["post_h"]), x["color"])
    parts.add("cross.bar", box(ctr[0] - s, ctr[0] + s, ctr[1] - x["bar_len"] / 2, ctr[1] + x["bar_len"] / 2, x["bar_h"] - s, x["bar_h"] + s), x["color"])
    return parts


# ---------------------------------------------------------------- Cluj, Iasi, Timisoara (brief 32, docs/specs/landmarks-new-towns.md)

def _faces(rect, c):
    """The four faces of a rectangle as (axis, coord, sign, centre along the face). `c` = (u, v) of the middle of the faces."""
    u0, u1, v0, v1 = rect
    return [("u", u0, -1, c[1]), ("u", u1, 1, c[1]), ("v", v0, -1, c[0]), ("v", v1, 1, c[0])]


def _gable_face(pts_along_h, face, thick):
    """A vertical slab on a wall face, `thick` deep, its outer side flush with the face. `pts_along_h`: polygon in (along, h)."""
    axis, coord, sign = face
    m = slab(pts_along_h, *sorted([coord, coord - sign * thick]))
    return m if axis == "v" else _swap(m)


def sf_mihail(P, outline_uv):
    """Cluj, spec landmarks-new-towns.md 6.2 (SM1 ... SM14). Gothic hall church with a north tower and an octagonal spire."""
    parts = Parts()
    foot = -P["foot"]
    g0 = lambda h: foot if h == 0 else h
    sm = {k: P[k] for k in (f"SM{i}" for i in range(1, 15))}
    parts.add("SM1", prism(outline_uv, foot, sm["SM1"]["h"][1]), sm["SM1"]["color"])
    sm2, sm3 = sm["SM2"], sm["SM3"]
    r2 = (*sm2["u"], *sm2["v"])
    parts.add("SM2", box(*r2, *sm2["h"]), sm2["color"])
    parts.add("SM3", gable_roof(r2, sm3["eave"], sm3["ridge"], "u"), sm3["color"])
    sm4, sm5 = sm["SM4"], sm["SM5"]
    r4 = (*sm4["u"], *sm4["v"])
    parts.add("SM4", box(*r4, *sm4["h"]), sm4["color"])
    parts.add("SM5", gable_roof(r4, sm5["eave"], sm5["ridge"], "u"), sm5["color"])
    sm6 = sm["SM6"]
    parts.add("SM6", prism(sm6["ring"], g0(sm6["h"][0]), sm6["h"][1]), sm6["color"])
    parts.add("SM6.roof", cone(sm6["ring"], sm6["h"][1], sm6["apex"], sm6["apex_h"]), sm6["roof_color"])
    sm7 = sm["SM7"]
    t = (*sm7["u"], *sm7["v"])
    c = P["tower_centre"]
    parts.add("SM7", box(*t, g0(sm7["h"][0]), sm7["h"][1]), sm7["color"])
    sm8, sm9, th = sm["SM8"], sm["SM9"], P["panel_thickness"]
    parts.add("SM8", box(*t, *sm8["h"]), sm8["color"])
    parts.add("SM9", box(*t, *sm9["h"]), sm9["color"])
    w = sm8["width"] / 2
    d = sm9["dial"] / 2
    for i, (axis, coord, sign, along) in enumerate(_faces(t, c)):
        parts.add(f"SM8.{i}", panel((axis, coord, sign), (along - w, along + w, *sm8["open_h"]), 0.0, th), sm8["open_color"])
        parts.add(f"SM9.{i}", panel((axis, coord, sign), (along - d, along + d, sm9["dial_h"] - d, sm9["dial_h"] + d), 0.0, th), sm9["dial_color"])
    sm10 = sm["SM10"]
    hw = sm10["base_w"] / 2
    for i, (axis, coord, sign, along) in enumerate(_faces(t, c)):
        tri = [(along - hw, sm10["base_h"]), (along + hw, sm10["base_h"]), (along, sm10["apex_h"])]
        parts.add(f"SM10.{i}", _gable_face(tri, (axis, coord, sign), sm10["thick"]), sm10["color"])
    sm11 = sm["SM11"]
    k = sm11["size"] / 2
    for i, (cu, cv) in enumerate(sm11["centres"]):
        parts.add(f"SM11.{i}.box", box(cu - k, cu + k, cv - k, cv + k, *sm11["h"]), sm11["color"])
        parts.add(f"SM11.{i}.cone", cone(_rect_ring((cu - k, cu + k, cv - k, cv + k)), sm11["h"][1], (cu, cv), sm11["apex_h"]), sm11["cone_color"])
    sm12 = sm["SM12"]
    parts.add("SM12", cone(octagon(*c, sm12["r"]), sm12["h"], c, sm12["apex_h"]), sm12["color"])
    sm13 = sm["SM13"]
    tc = sm13["centre"]
    parts.add("SM13", prism(octagon(*tc, sm13["r"]), *sm13["h"]), sm13["color"])
    parts.add("SM13.roof", cone(octagon(*tc, sm13["r"]), sm13["h"][1], tc, sm13["apex_h"]), sm13["color"])
    _finial(parts, "SM14", c, sm["SM14"], sm["SM14"]["color"])
    return parts


def catedrala_ortodoxa_cluj(P, outline_uv):
    """Cluj, spec landmarks-new-towns.md 7.2 (OC1 ... OC13). Cross plan, one big dome on a drum, two small front towers."""
    parts = Parts()
    foot = -P["foot"]
    g0 = lambda h: foot if h == 0 else h
    oc = {k: P[k] for k in (f"OC{i}" for i in range(1, 14))}
    parts.add("OC1", prism(outline_uv, foot, oc["OC1"]["h"][1]), oc["OC1"]["color"])
    oc2, oc3 = oc["OC2"], oc["OC3"]
    parts.add("OC2", gable_roof((*oc2["u"], *oc2["v"]), oc2["eave"], oc2["ridge"], "u"), oc2["color"])
    parts.add("OC3", gable_roof((*oc3["u"], *oc3["v"]), oc3["eave"], oc3["ridge"], "v"), oc3["color"])
    oc4 = oc["OC4"]
    for i, (arc, apex) in enumerate(zip(oc4["arcs"], oc4["apexes"])):
        parts.add(f"OC4.{i}", cone(arc, oc4["h"], apex, oc4["apex_h"]), oc4["color"])
    oc5 = oc["OC5"]
    parts.add("OC5", box(*oc5["u"], *oc5["v"], *oc5["h"]), oc5["color"])
    oc6, oc7 = oc["OC6"], oc["OC7"]
    c = P["dome_centre"]
    parts.add("OC6", prism(ngon(*c, oc6["r"], oc6["n"]), *oc6["h"]), oc6["color"])
    parts.add("OC7", prism(ngon(*c, oc6["r"], oc6["n"]), *oc7["h"]), oc7["color"])
    oc8 = oc["OC8"]
    _ngon_stack(parts, "OC8", c, oc8["n"], oc8["rings"], oc8["color"])
    oc9 = oc["OC9"]
    parts.add("OC9", prism(octagon(*c, oc9["r"]), *oc9["h"]), oc9["color"])
    _stack(parts, "OC9.cap", c, oc9["cap"], oc9["cap_color"])
    _finial(parts, "OC10", c, oc["OC10"], oc["OC10"]["color"])
    oc11, oc12 = oc["OC11"], oc["OC12"]
    for i, sq in enumerate(oc11["squares"]):
        parts.add(f"OC11.{i}", box(*sq, g0(oc11["h"][0]), oc11["h"][1]), oc11["color"])
        tc = ((sq[0] + sq[1]) / 2, (sq[2] + sq[3]) / 2)
        parts.add(f"OC12.{i}.drum", prism(ngon(*tc, oc12["r"], oc12["n"]), *oc12["drum_h"]), oc11["color"])
        _ngon_stack(parts, f"OC12.{i}.dome", tc, oc12["n"], oc12["dome"], oc12["dome_color"])
        _finial(parts, f"OC12.{i}", tc, oc12["finial"], oc12["finial"]["color"])
    oc13 = oc["OC13"]
    parts.add("OC13", cone(oc13["ring"], oc13["h"], oc13["apex"], oc13["apex_h"]), oc13["color"])
    return parts


def sf_maria_regina(P, outline_uv):
    """Iasi, spec landmarks-new-towns.md 8.2 (MR1 ... MR8). Round church: a drum with a ring of 24 gables, a canopy, a needle."""
    parts = Parts()
    foot = -P["foot"]
    mr = {k: P[k] for k in (f"MR{i}" for i in range(1, 9))}
    o = (0.0, 0.0)
    mr1, mr2, mr3, mr4 = mr["MR1"], mr["MR2"], mr["MR3"], mr["MR4"]
    parts.add("MR1", prism(ngon(*o, mr1["r"], 24), foot, mr1["h"][1]), mr1["color"])
    for k in range(12):
        th = np.radians(mr2["phase_deg"] + mr2["step_deg"] * k)
        parts.add(f"MR2.{k}", place(box(*mr2["d"], *mr2["s"], *mr2["h"]), 0, 0, np.cos(th), np.sin(th)), mr2["color"])
    _ngon_stack(parts, "MR3", o, 24, mr3["rings"], mr3["color"])
    parts.add("MR3.rim", prism(ngon(*o, mr3["rim_r"], 24), *mr3["rim_h"]), mr3["color"])
    _ngon_stack(parts, "MR4", o, 24, mr4["rings"], mr4["color"])
    mr5 = mr["MR5"]
    rect = (*mr5["d"], *mr5["s"])
    roof = gable_roof(rect, mr5["eave"], mr5["ridge"], "u")
    face = _swap(slab(mr5["face"], *mr5["face_d"]))                # (s, d, h) -> (d, s, h)
    for k in range(24):
        th = np.radians(mr5["phase_deg"] + mr5["step_deg"] * k)
        args = (0, 0, np.cos(th), np.sin(th))
        parts.add(f"MR5.{k}.roof", place(roof, *args), mr5["roof_color"])
        parts.add(f"MR5.{k}.face", place(face, *args), mr5["face_color"])
    mr6, mr7, mr8 = mr["MR6"], mr["MR7"], mr["MR8"]
    _ngon_stack(parts, "MR6", o, 12, mr6["rings"], mr6["color"])
    parts.add("MR7", cone(ngon(*o, mr7["r"], 12), mr7["h"], o, mr7["apex_h"]), mr7["color"])
    s = mr8["post"] / 2
    parts.add("MR8.post", box(-s, s, -s, s, *mr8["post_h"]), mr8["color"])
    parts.add("MR8.bar", box(-s, s, -mr8["bar_len"] / 2, mr8["bar_len"] / 2, mr8["bar_h"] - s, mr8["bar_h"] + s), mr8["color"])
    return parts


def domul_timisoara(P, outline_uv):
    """Timisoara, spec landmarks-new-towns.md 9.2 (DO1 ... DO12). Baroque cathedral: nave, transept, apse, two towers with caps."""
    parts = Parts()
    foot = -P["foot"]
    g0 = lambda h: foot if h == 0 else h
    do = {k: P[k] for k in (f"DO{i}" for i in range(1, 13))}
    do1, do2, do3, do4 = do["DO1"], do["DO2"], do["DO3"], do["DO4"]
    r1 = (*do1["u"], *do1["v"])
    parts.add("DO1", box(*r1, g0(do1["h"][0]), do1["h"][1]), do1["color"])
    parts.add("DO1.roof", gable_roof(r1, do1["eave"], do1["ridge"], "u"), do1["roof_color"])
    r2 = (*do2["u"], *do2["v"])
    parts.add("DO2", box(*r2, g0(do2["h"][0]), do2["h"][1]), do2["color"])
    parts.add("DO2.roof", hip_roof(r2, do2["eave"], do2["ridge"]), do2["roof_color"])
    for i, (u, v) in enumerate(zip(do3["u"], do3["v"])):
        parts.add(f"DO3.{i}", box(*u, *v, g0(do3["h"][0]), do3["h"][1]), do3["color"])
        parts.add(f"DO3.{i}.roof", hip_roof((*u, *v), do3["eave"], do3["ridge"]), do3["roof_color"])
    parts.add("DO4", prism(do4["ring"], g0(do4["h"][0]), do4["h"][1]), do4["color"])
    parts.add("DO4.roof", cone(do4["ring"], do4["h"][1], do4["apex"], do4["apex_h"]), do4["roof_color"])
    do5, do6, do7, do8 = do["DO5"], do["DO6"], do["DO7"], do["DO8"]
    for i, sq in enumerate(do5["squares"]):
        parts.add(f"DO5.{i}", box(*sq, g0(do5["h"][0]), do5["h"][1]), do5["color"])
        a = do6["inset"]
        attic = _grow(sq, -a)
        parts.add(f"DO6.{i}", box(*attic, *do6["h"]), do6["color"])
        d = do6["dial"] / 2
        parts.add(f"DO6.{i}.dial", panel(("u", attic[0], -1), (do6["along"][i] - d, do6["along"][i] + d, do6["dial_h"] - d, do6["dial_h"] + d),
                                         0.0, P["panel_thickness"]), do6["dial_color"])
        c = do7["centres"][i]
        _stack(parts, f"DO7.{i}", c, do7["stack"], do7["color"])
        parts.add(f"DO7.{i}.neck", prism(octagon(*c, do7["neck_r"]), *do7["neck_h"]), do7["color"])
        _finial(parts, f"DO8.{i}", c, do8, do8["color"])
    do9, do10, do11, do12 = do["DO9"], do["DO10"], do["DO11"], do["DO12"]
    parts.add("DO9", box(*do9["u"], *do9["v"], g0(do9["h"][0]), do9["h"][1]), do9["color"])
    parts.add("DO10", _swap(slab(do10["tri"], *do10["u"])), do10["color"])
    parts.add("DO11", _swap(slab(do11["poly"], *do11["u"])), do11["color"])
    r12 = (*do12["u"], *do12["v"])
    parts.add("DO12", box(*r12, g0(do12["h"][0]), do12["h"][1]), do12["color"])
    parts.add("DO12.roof", cone(_rect_ring(r12), do12["h"][1], ((r12[0] + r12[1]) / 2, (r12[2] + r12[3]) / 2), do12["apex_h"]), do12["roof_color"])
    return parts


def _slope_marks(pts, nu, nv, size, lift=0.12):
    """Diamonds on a sloped roof face `pts` = 4 points (u, v, h): two on the eave, then two on the top edge, in order around
    the face. `nu` x `nv` cells; each diamond fills `size` of its cell and stands `lift` m above the face."""
    a, b, c, d = (np.array(p, float) for p in pts)
    n = np.cross(b - a, d - a)
    n /= np.linalg.norm(n)
    if n[2] < 0:
        n = -n
    at = lambda s, t: (a * (1 - s) + b * s) * (1 - t) + (d * (1 - s) + c * s) * t + lift * n
    tris = []
    for j in range(nv):
        t = (j + 0.5) / nv
        for i in range(nu):
            x = (i + 0.5) / nu
            q = [at(x - size / 2 / nu, t), at(x, t - size / 2 / nv), at(x + size / 2 / nu, t), at(x, t + size / 2 / nv)]
            tris += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    m = np.array(tris)
    out = np.einsum("ij,j->i", np.cross(m[:, 1] - m[:, 0], m[:, 2] - m[:, 0]), n)
    m[out < 0] = m[out < 0][:, ::-1]
    return m


def _archway(q, foot):
    """A block with a round-headed passage through it. `u`, `v`: the block; `h`: [0, top]; `open`: [a0, a1] along the face;
    `spring`: the height where the arch starts; `axis`: the direction of the passage ("u" or "v")."""
    (u0, u1), (v0, v1), top, (a0, a1) = q["u"], q["v"], q["h"][1], q["open"]
    along, depth = ((u0, u1), (v0, v1)) if q["axis"] == "v" else ((v0, v1), (u0, u1))
    r, c = (a1 - a0) / 2, (a0 + a1) / 2
    arc = [(c + r * np.cos(t), q["spring"] + r * np.sin(t)) for t in np.radians(180 - np.arange(1, 8) * 22.5)]
    pts = [(along[0], foot), (a0, foot), (a0, q["spring"])] + arc + [(a1, q["spring"]), (a1, foot), (along[1], foot),
                                                                 (along[1], top), (along[0], top)]
    m = slab(pts, *depth)
    return m if q["axis"] == "v" else _swap(m)


def composed(P, outline_uv):
    """A landmark that is a list of pieces in the YAML key `pieces` (docs/specs/landmarks-ten-places.md section 2).
    Each piece has `type`, `color` and an `id`; `at: [[du, dv], ...]` repeats it at these offsets. Heights h = 0 start at the foot."""
    parts = Parts()
    foot = -P["foot"]
    g0 = lambda h: foot if h == 0 else h
    for k, q in enumerate(P["pieces"]):
        t, name, col = q["type"], str(q.get("id", k)), q["color"]
        if "u" in q and "v" in q and t not in ("slab_u", "slab_v"):
            rect = (*q["u"], *q["v"])
            mid = ((rect[0] + rect[1]) / 2, (rect[2] + rect[3]) / 2)
        if t == "box":
            m = box(*rect, g0(q["h"][0]), q["h"][1])
        elif t == "prism":
            m = prism(q["ring"], g0(q["h"][0]), q["h"][1])
        elif t == "gable":
            m = gable_roof(rect, *q["h"], q.get("axis", "u"))
        elif t == "hip":
            m = hip_roof(rect, *q["h"])
        elif t == "mansard":             # four slopes to a smaller flat rectangle: `inset` [du, dv], or [du0, du1, dv0, dv1]
            d = q["inset"]
            du0, du1, dv0, dv1 = d if len(d) == 4 else (d[0], d[0], d[1], d[1])
            top = (rect[0] + du0, rect[1] - du1, rect[2] + dv0, rect[3] - dv1)
            m = frustum(_rect_ring(rect), q["h"][0], _rect_ring(top), q["h"][1])
        elif t == "frustum":             # brief 124: a roof on an irregular plan, from `ring` to `top` (same vertex count)
            m = frustum(q["ring"], q["h"][0], q["top"], q["h"][1])
        elif t == "spire":               # one apex above the middle of a polygon (`ring`) or of the rectangle
            ring = np.array(q["ring"], float) if "ring" in q else _rect_ring(rect)
            m = cone(ring, q["h"][0], q.get("apex", ring.mean(0) if "ring" in q else mid), q["h"][1])
        elif t == "turned":              # a body of revolution: `rings` [(r, h)] of `n`-gons around `c`; a radius 0 closes it
            sub = Parts()
            _ngon_stack(sub, name, q["c"], q["n"], q["rings"], col, q.get("start_deg", 180.0 / q["n"]))
            m = [x[1] for x in sub.items]
        elif t == "slab_u":              # a polygon [(u, h)] extruded along v
            m = slab(q["poly"], *q["v"])
        elif t == "slab_v":              # a polygon [(v, h)] extruded along u
            m = _swap(slab(q["poly"], *q["u"]))
        elif t == "archway":
            m = _archway(q, foot)
        elif t == "marks":
            m = _slope_marks(q["quad"], q["nu"], q["nv"], q.get("size", 0.6))
        else:
            raise LandmarkError(f"{P['name']}: unknown piece type {t!r}")
        for i, (du, dv) in enumerate(q.get("at", [(0.0, 0.0)])):
            for j, one in enumerate(m if isinstance(m, list) else [m]):     # `turned`: one closed solid per pair of rings
                parts.add(f"{name}.{j}.{i}", one + np.array([du, dv, 0.0]), col)
    return parts


MODELS = {"casa_sfatului": casa_sfatului, "biserica_neagra": biserica_neagra, "turnul_alb": turnul_alb,
          "turnul_negru": turnul_negru, "poarta_ecaterinei": poarta_ecaterinei,
          "bastionul_tesatorilor": bastionul_tesatorilor, "biserica_sf_nicolae": biserica_sf_nicolae,
          "poarta_schei": poarta_schei, "biserica_petru_pavel": biserica_petru_pavel,
          "biserica_adormirea": biserica_adormirea, "casa_parohiala": casa_parohiala,
          # Sighisoara (brief 18, docs/specs/landmarks-sighisoara.md)
          "turnul_cu_ceas": turnul_cu_ceas, "biserica_din_deal": biserica_din_deal, "biserica_manastirii": biserica_manastirii,
          "scara_acoperita": scara_acoperita, "wall_tower": wall_tower,
          # Cluj, Iasi, Timisoara (brief 32, docs/specs/landmarks-new-towns.md)
          "sf_mihail": sf_mihail, "catedrala_ortodoxa_cluj": catedrala_ortodoxa_cluj, "sf_maria_regina": sf_maria_regina,
          "domul_timisoara": domul_timisoara,
          # brief 118, docs/specs/landmarks-ten-places.md
          "composed": composed}


# ---------------------------------------------------------------- scene hook

def load_landmarks(path):
    path = Path(path)
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None


class Model:
    """A built landmark in scene coordinates."""

    def __init__(self, parts, frame, base_y, floor=0.0):
        """`floor`: the level floor above `base_y` (spec landmarks-sighisoara.md 2.2). Heights `h` of the parts are above the
        floor, so a part that starts at the foot has a negative `h`; `max_h` is above the floor too."""
        cx, cy, a = frame
        ca, sa = np.cos(np.radians(a)), np.sin(np.radians(a))
        self.parts, self.base_y, self.floor = [], base_y, floor
        self.overview_model = None     # a lighter Model that the overview shows instead (mesh-landmarks.md)
        self.overview_skip = None       # (area m2, edge m): the overview leaves out a triangle that is under both (mesh-landmarks.md)
        self.unlit_prefix = ()          # names of the parts that go to the unlit layer (brief 20: the letters of the sign)
        for name, m, col in parts.items:
            u, v, h = m[..., 0], m[..., 1], m[..., 2]
            east, north = cx + u * ca - v * sa, cy + u * sa + v * ca
            self.parts.append((name, np.stack([east, base_y + floor + h, -north], axis=-1), col))
        self.local = parts
        self.max_h = max(m[..., 2].max() for _, m, _ in parts.items)

    def arrays(self, unlit=None, overview=False):
        """Scene vertices (3M, 3), faces (M, 3) and colours (3M, 3), flat shaded. `unlit`: None for every part, True for
        the parts that the viewer draws without lighting (names that start with one of `unlit_prefix`), False for the rest."""
        if overview and self.overview_model is not None:
            return self.overview_model.arrays(unlit)
        parts = [p for p in self.parts if unlit is None or p[0].startswith(self.unlit_prefix) == unlit]
        if overview and self.overview_skip:
            area, edge = self.overview_skip
            keep = [(np.linalg.norm(np.cross(m[:, 1] - m[:, 0], m[:, 2] - m[:, 0]), axis=1) / 2 >= area)
                    | (np.linalg.norm(m - np.roll(m, 1, axis=1), axis=2).max(1) >= edge) for _, m, _ in parts]
            parts = [(n, m[k], c) for (n, m, c), k in zip(parts, keep) if k.any()]
        if not parts:
            return None
        v = np.concatenate([m.reshape(-1, 3) for _, m, _ in parts])
        c = np.concatenate([np.tile(col, (len(m) * 3, 1)) for _, m, col in parts]).astype(np.uint8)
        return v, np.arange(len(v)).reshape(-1, 3), c

    @property
    def has_unlit(self):
        return bool(self.unlit_prefix) and any(n.startswith(self.unlit_prefix) for n, _, _ in self.parts)

    @property
    def triangles(self):
        return sum(len(m) for _, m, _ in self.parts)


def floor_of(P, outline, terrain, low):
    """`floor_m` of a landmark (spec landmarks-sighisoara.md 2.2): a number, or "centroid" for the terrain at the outline
    centroid minus the lowest outline sample. Default 0."""
    f = P.get("floor_m", 0.0)
    if f == "centroid":
        c = outline.centroid
        f = round(max(float(terrain.height(c.x, c.y)) - low, 0.0), 1)
    return float(f)


def build_model(key, cfg, outline, frame_part, terrain, origin=(0.0, 0.0)):
    """Build one landmark. `outline`, `frame_part`: shapely polygons in scene metres (x east, y north). `key` names the
    YAML entry; `model:` in the entry names the function (several entries can share one, like `wall_tower`)."""
    P = cfg[key]
    ang = check_guard(P["name"], outline, frame_part, P["expect"], cfg["guard"], origin)
    c = outline.centroid
    ca, sa = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    uv = Polygon([((x - c.x) * ca + (y - c.y) * sa, -(x - c.x) * sa + (y - c.y) * ca) for x, y in outline.exterior.coords])
    low, high = building_base(outline, terrain)
    floor = floor_of(P, outline, terrain, low)
    # the walls go down to z_base - foot_m: above the floor that is a foot of foot_m + floor_m
    parts = MODELS[P.get("model", key)]({**P, "foot": cfg["foot_m"] + floor}, uv)
    openings(parts, P)
    model = Model(parts, (c.x, c.y, ang), low, floor)
    if abs(model.max_h - P["height_m"]) > 0.01:
        raise LandmarkError(f"{P['name']}: highest point {model.max_h:.2f} m, spec {P['height_m']} m")
    log.info("landmark %s: %d triangles, frame (%.2f, %.2f) a=%.2f, base %.2f m, floor %.1f m, terrain relief under the outline %.2f m",
             key, model.triangles, c.x, c.y, ang, low, floor, high - low)
    return model


def check_line_guard(name, line, expect, tol=0.02, angle_tol=1.0):
    """Guard of a line anchor: length (2 percent), bearing from north (1 degree, not folded) and the first node (1 m)."""
    (x0, y0), (x1, y1) = line.coords[0], line.coords[-1]
    bearing = float(np.degrees(np.arctan2(x1 - x0, y1 - y0)) % 360)
    err = []
    if abs(line.length / expect["length_m"] - 1) > tol:
        err.append(f"length {line.length:.1f} m, spec {expect['length_m']} m")
    if abs(_wrap180(bearing - expect["bearing_deg"])) > angle_tol:
        err.append(f"bearing {bearing:.2f} deg, spec {expect['bearing_deg']} deg")
    if "start" in expect and np.hypot(x0 - expect["start"][0], y0 - expect["start"][1]) > 1.0:
        err.append(f"first node ({x0:.1f}, {y0:.1f}), spec {tuple(expect['start'])}")
    if err:
        raise LandmarkError(f"{name}: OSM changed, review docs/specs/landmarks-sighisoara.md section 6.1 ({'; '.join(err)})")
    return bearing


STATIONS = 10        # the profile of a line landmark has STATIONS + 1 points (spec landmarks-sighisoara.md 6.2)


def build_line_model(key, cfg, line, terrain):
    """A landmark on a line (spec landmarks-sighisoara.md 6.1). Frame: origin at the first node, `u` towards the last node,
    `v` = `u` turned 90 degrees counter-clockwise, `z_base` = terrain at the first node. The profile is the terrain at
    STATIONS + 1 equal steps along the line, above `z_base`. The model gets `profile` and `stations` in its parameters."""
    P = cfg[key]
    bearing = check_line_guard(P["name"], line, P["expect"])
    (x0, y0), (x1, y1) = line.coords[0], line.coords[-1]
    L = line.length
    ang = 90.0 - bearing                                  # angle of `u` from east, counter-clockwise
    ca, sa = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    stations = [L * i / STATIONS for i in range(STATIONS + 1)]
    ground = np.array([float(terrain.height(x0 + u * ca, y0 + u * sa)) for u in stations])
    base = float(ground[0])
    profile = [round(float(g) - base, 2) for g in ground]
    parts = MODELS[P.get("model", key)]({**P, "foot": cfg["foot_m"], "profile": profile, "stations": stations, "length": L}, None)
    model = Model(parts, (x0, y0, ang), base)
    if abs(model.max_h - max(profile) - P["height_m"]) > 0.01:
        raise LandmarkError(f"{P['name']}: highest point {model.max_h - max(profile):.2f} m above the stairs, spec {P['height_m']} m")
    log.info("landmark %s: %d triangles, line %.1f m, bearing %.1f, base %.2f m, rise %.1f m, profile %s",
             key, model.triangles, L, bearing, base, max(profile), profile)
    return model


def apply_landmarks(path, buildings, items, terrain, lines=None, walls=None, origin=(0.0, 0.0), areas=()):
    """Replace the generated volumes of the landmarks by their models.

    `items`: list of (osm id, polygon) for outlines and parts, local metres. `lines`: {osm id: LineString} for landmarks
    with `anchor: line` (they replace nothing). `walls`: {osm id: LineString} of the `barrier=wall` ways (brief 75). Return the new building list.
    `areas`: (osm id, polygon) of every OSM area. An entry with `area_outline: true` stands on an area that is no building (brief 139).
    A town without a landmarks file builds as before.
    """
    cfg = load_landmarks(path)
    if not cfg:
        return buildings
    polys = {}
    for osm, p in items:
        if osm not in polys or p.area > polys[osm].area:
            polys[osm] = p
    out, models = list(buildings), []
    wanted = {P[k] for P in cfg.values() if isinstance(P, dict) and P.get("area_outline") for k in ("outline", "frame_part")} - set(polys)
    if wanted:
        for osm, p in areas:
            if osm in wanted:
                polys[osm] = max(getattr(p, "geoms", [p]), key=lambda q: q.area)
    keys = [k for k in cfg if isinstance(cfg[k], dict) and "outline" in cfg[k]]
    for key in keys:
        P = cfg[key]
        if P.get("anchor") == "line":
            line = (lines or {}).get(P["outline"])
            if line is None:
                continue                               # the line lies outside this scene
            model = build_line_model(key, cfg, line, terrain)
            fid = max([b.fid for b in out], default=0) + 1
            out.append(Building(
                fid=fid, osm=P["outline"], poly=line.buffer(P["footprint_m"] / 2, cap_style="flat"), kind="landmark", name=P["name"],
                height_m=P["height_m"], eave_m=P["eave_m"], roof_shape="landmark", height_method="landmark_model",
                height_source={"dataset": "docs/specs/landmarks.md", "id": key}, model=model))
            log.info("landmark %s: fid %d, a line, nothing suppressed", key, fid)
            continue
        outline = polys.get(P["outline"])
        if outline is None:
            continue                                   # the landmark lies outside this scene
        if P["frame_part"] not in polys:
            raise LandmarkError(f"{P['name']}: frame part {P['frame_part']} not found in the OSM data")
        if P.get("model") == "fortified_church":        # brief 73: several outlines in one record (docs/specs/landmarks-viscri.md)
            from .fortified import build_fortified
            model, hull, _ = build_fortified(key, cfg, polys, outline, terrain, walls=walls)
        elif P.get("model") == "castle_tower":          # brief 79: one tower of Corvin Castle (docs/specs/landmarks-hunedoara.md)
            from .fortified import build_castle_tower
            model, hull, _ = build_castle_tower(key, cfg, polys, terrain)
        else:
            model, hull = build_model(key, cfg, outline, polys[P["frame_part"]], terrain, origin), None
        zone = outline.buffer(1.0)
        gone = [b for b in out if b.osm in P["suppress"] or b.parent == P["outline"]      # brief 28: the model replaces the whole group
                or (b.tags.get("building:part") and zone.contains(b.poly.representative_point()))
                or (hull is not None and hull.contains(b.poly.representative_point()))]      # brief 73: all buildings inside the ring
        fids = [b.fid for b in gone if b.osm == P["outline"]] or [b.fid for b in gone]
        fid = min(fids) if fids else max([b.fid for b in out], default=0) + 1
        gone_ids = {id(b) for b in gone}
        out = [b for b in out if id(b) not in gone_ids]
        log.info("landmark %s: fid %d, %d generated pieces suppressed", key, fid, len(gone))
        for b in gone:
            log.info("  suppressed: fid %d, %s, kind %s, height %.1f m, area %.0f m2", b.fid, b.osm, b.kind, b.height_m or 0.0, b.poly.area)
        out.append(Building(
            fid=fid, osm=P["outline"], poly=outline, kind="landmark", name=P["name"],
            height_m=P["height_m"] if hull is not None else round(model.max_h, 2), eave_m=P["eave_m"], roof_shape="landmark",
            height_method="landmark_model", height_source={"dataset": "docs/specs/landmarks.md", "id": key},
            floor_m=round(model.floor, 2) if model.floor else None, model=model))
        out[-1].open_ground = bool(P.get("area_outline"))     # brief 139: a rampart or a walled court is no neighbour of the roofs inside it
    out.sort(key=lambda b: b.fid)
    return out


# ---------------------------------------------------------------- the BRASOV sign on Tampa (brief 16)

def _chamfer_ring(x0, x1, y0, y1, t, c):
    """A rectangular ring with chamfered corners: outer chamfer c, inner chamfer c / 2 (a rounded O, B, R and so on)."""
    def octa(a0, a1, b0, b1, k):
        return [(a0 + k, b0), (a1 - k, b0), (a1, b0 + k), (a1, b1 - k), (a1 - k, b1), (a0 + k, b1), (a0, b1 - k), (a0, b0 + k)]
    return Polygon(octa(x0, x1, y0, y1, c), [octa(x0 + t, x1 - t, y0 + t, y1 - t, c / 2)])


def _rect_poly(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _letter_shapes(ch, w, t):
    """The strokes of one letter in unit coordinates (x 0 .. w, y 0 .. 1; the cedilla goes below y 0) as polygons (a point
    list or a shapely Polygon with a hole). `t` is the stroke width. Each letter has its own shape: the bowls of B and R are
    rings, the R has a diagonal leg, the A has a pointed top and a crossbar, the S has a cedilla, the O is a rounded ring, the
    V is two slanted strokes (brief 18)."""
    k, c = 1.3 * t, 0.9 * t
    stem = _rect_poly(0, t, 0, 1)
    if ch == "B":
        return [stem, _chamfer_ring(0, w - 0.02, 0.5 - t / 2, 1, t, c), _chamfer_ring(0, w, 0, 0.5 + t / 2, t, c)]
    if ch == "R":
        return [stem, _chamfer_ring(0, w, 0.46, 1, t, c),
                [(0.3 * w, 0.5), (0.3 * w + k, 0.5), (w, 0), (w - k, 0)]]
    if ch == "A":
        return [[(0, 0), (k, 0), (w / 2 + k / 2, 1), (w / 2 - k / 2, 1)],
                [(w, 0), (w - k, 0), (w / 2 - k / 2, 1), (w / 2 + k / 2, 1)],
                _rect_poly(0.2 * w, 0.8 * w, 0.2, 0.2 + 0.8 * t)]
    if ch in ("S", "Ș"):
        out = [_rect_poly(0, w, 1 - t, 1), _rect_poly(0, w, 0.5 - t / 2, 0.5 + t / 2), _rect_poly(0, w, 0, t),
               _rect_poly(0, t, 0.5, 1), _rect_poly(w - t, w, 0, 0.5)]
        if ch == "Ș":      # the comma under the letter
            out.append([(0.42 * w, 0.0), (0.42 * w + 0.7 * t, 0.0), (0.42 * w + 0.35 * t, -0.2), (0.42 * w - 0.35 * t, -0.2)])
        return out
    if ch == "O":
        return [_chamfer_ring(0, w, 0, 1, t, 0.3 * w)]
    if ch == "V":
        return [[(0, 1), (k, 1), (w / 2 + k / 2, 0), (w / 2 - k / 2, 0)], [(w, 1), (w - k, 1), (w / 2 - k / 2, 0), (w / 2 + k / 2, 0)]]
    raise ValueError(f"no shape for the letter {ch!r}")


def sign_model(P, terrain, node_xy):
    """The letters of `P["text"]` on posts, facing the point `P["facing"]`. Return (Model, footprint polygon in scene
    metres). Local frame: u along the sign (reading to the right as seen from the town), v away from the town, h up."""
    h, depth, lift = P["letter_h"], P["letter_depth"], P["lift"]
    lean = float(np.tan(np.radians(P.get("lean_deg", 0.0))))      # the letters lean back, like a sign laid on a slope (brief 18)
    w, gap, t = P["letter_w"] * h, P["gap"] * h, P["stroke"] * h
    text = P["text"]
    fx, fy = P["facing"]
    dx, dy = node_xy[0] - fx, node_xy[1] - fy
    n = np.hypot(dx, dy)
    dx, dy = dx / n, dy / n                          # from the town to the sign: the way the reader looks
    ang = float(np.degrees(np.arctan2(-dx, dy)))     # u = (dy, -dx): to the right of the reader
    ca, sa = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    total = len(text) * w + (len(text) - 1) * gap
    u0 = -total / 2
    centres = [u0 + i * (w + gap) + w / 2 for i in range(len(text))]
    ground = np.array([float(terrain.height(node_xy[0] + u * ca, node_xy[1] + u * sa)) for u in centres])
    base_y = float(ground.min())
    h0 = float(ground.max() - base_y) + lift
    parts = Parts()
    for i, ch in enumerate(text):
        x0 = u0 + i * (w + gap)
        for k, shape in enumerate(_letter_shapes(ch, w / h, t / h)):
            if isinstance(shape, Polygon):
                shape = Polygon([(x0 + x * h, h0 + y * h) for x, y in shape.exterior.coords],
                                [[(x0 + x * h, h0 + y * h) for x, y in r.coords] for r in shape.interiors])
            else:
                shape = [(x0 + x * h, h0 + y * h) for x, y in shape]
            m = slab(shape, 0.0, depth)
            m[..., 1] += (m[..., 2] - h0) * lean        # lean back: a shear keeps the heights and the closed volume
            parts.add(f"L{i}.{ch}.{k}", m, P["colour"])
        post = P["post"]
        for j, fu in enumerate((0.2, 0.8)):
            u = x0 + fu * w
            parts.add(f"post{i}.{j}", box(u - post / 2, u + post / 2, depth * 0.3, depth * 0.3 + post,
                                          float(ground[i] - base_y) - 0.5, h0 - 0.3), P["frame_colour"])
    parts.add("beam", box(u0, -u0, depth * 0.3 - 0.05, depth * 0.3 + P["post"] + 0.05, h0 - 0.3, h0), P["frame_colour"])
    model = Model(parts, (node_xy[0], node_xy[1], ang), base_y)
    model.unlit_prefix = ("L",)          # the letters L<i>.<char>.<k>; the posts and the beam stay lit
    ring = [(node_xy[0] + u * ca - v * sa, node_xy[1] + u * sa + v * ca) for u, v in ((u0, 0.0), (-u0, 0.0), (-u0, depth), (u0, depth))]       # the footprint ignores the lean: its centroid stays on the beam
    return model, Polygon(ring)


def add_sign(path, buildings, points, terrain):
    """Add the BRASOV sign as one landmark record (the OSM node of the sign). `points`: {"node/<id>": ((x, y), tags)} from
    features.split_features. A town without a `brasov_sign` key, or without that node in its data, builds as before."""
    cfg = load_landmarks(path)
    P = (cfg or {}).get("brasov_sign")
    if not P or P["node"] not in points:
        return buildings
    (x, y), _tags = points[P["node"]]
    if abs(x) > terrain.hx - 1 or abs(y) > terrain.hy - 1:
        return buildings
    model, foot = sign_model(P, terrain, (x, y))
    fid = max((b.fid for b in buildings), default=0) + 1
    log.info("sign %s: %d triangles, highest point %.1f m, fid %d", P["node"], model.triangles, model.max_h, fid)
    return buildings + [Building(
        fid=fid, osm=P["node"], poly=foot, kind="landmark", name=P["name"], height_m=round(model.max_h, 2),
        eave_m=round(model.max_h, 2), roof_shape="landmark", height_method="landmark_model",
        height_source={"dataset": "docs/specs/landmarks.md", "id": "brasov_sign"}, model=model)]
