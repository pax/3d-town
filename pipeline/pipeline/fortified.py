"""The fortified-church model (docs/specs/landmarks-viscri.md, brief 73): a hall church, a keep, a ring wall with a lean-to
band of rooms, wall towers, a gate tower and low outer walls, all in one landmark record.

One entry of `landmarks.yaml` names the parts. The frame is the church outline (spec landmarks.md 1.1). Every part takes its
own base from the terrain under its footprint. A height `h` of the mesh is above the lowest terrain under the church outline
(`z_base` of the model), so a part on higher ground starts at a positive `h`. The hall roof comes from the straight skeleton,
solved in the worker process of `roofs.py`, never in the main process.
"""
import logging

import numpy as np
import shapely
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from . import landmarks as L
from . import roofs
from .scene import building_base

log = logging.getLogger("pipeline")
SLOPE_TOL = 0.05       # a lean-to triangle that rises towards the courtyard by more than this (rise per metre) is repaired
DEBUG = False          # True: log the numbers of every part (the relief, the repairs of the band roof)


def _largest(g):
    return max(shapely.get_parts(g), key=lambda p: p.area)


class Frame:
    """Church frame: `u` along the church (east), `v` left of it (north). Scene metres <-> frame metres, terrain in the frame."""

    def __init__(self, church, ang, terrain):
        c = church.centroid
        self.cx, self.cy, self.ang, self.terrain = c.x, c.y, ang, terrain
        self.ca, self.sa = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        self.low = building_base(church, terrain)[0]

    def to_uv(self, poly):
        return Polygon([((x - self.cx) * self.ca + (y - self.cy) * self.sa, -(x - self.cx) * self.sa + (y - self.cy) * self.ca)
                        for x, y in poly.exterior.coords])

    def to_xy(self, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        return self.cx + u * self.ca - v * self.sa, self.cy + u * self.sa + v * self.ca

    def ground(self, u, v):
        """Terrain at frame points, above the model base."""
        return self.terrain.height(*self.to_xy(u, v)) - self.low

    def base(self, poly_uv):
        """Lowest terrain on the outline (a sample every 2 m), above the model base."""
        xy = Polygon(np.column_stack(self.to_xy(*np.array(poly_uv.exterior.coords).T)))
        return float(self.terrain.height(*terrain_samples(self.terrain, xy).T).min() - self.low)

    def relief(self, poly_uv):
        """Lowest and highest terrain under a footprint, relative to the model base."""
        xy = Polygon(np.column_stack(self.to_xy(*np.array(poly_uv.exterior.coords).T)))
        lo, hi = building_base(xy, self.terrain)
        return lo - self.low, hi - self.low


def terrain_samples(terrain, poly):
    return terrain.outline_samples(poly)


# ---------------------------------------------------------------- primitives

def _quads(a, b, h0a, h1a, h0b, h1b):
    """A vertical quad on the edge a -> b from the foot heights to the top heights. The normal points to the right of a -> b."""
    return [((*a, h0a), (*b, h0b), (*b, h1b)), ((*a, h0a), (*b, h1b), (*a, h1a))]


def band_surface(poly, zfun):
    """Triangles of a polygon with a height for each vertex: `zfun((x, y))`. Normals up."""
    tris = []
    for t in L._cap(poly, 0.0, True):
        tris.append([(x, y, zfun((x, y))) for x, y, _ in t])
    return tris


def rect_poly(c, size, rot_deg):
    """A rectangle `size` = (along, across) at the centre `c`, turned by `rot_deg` from +u."""
    r = sbox(-size[0] / 2, -size[1] / 2, size[0] / 2, size[1] / 2)
    return translate(rotate(r, rot_deg, origin=(0, 0)), c[0], c[1])


def solid_on_polygon(poly, h0, h1):
    return L.prism(poly, h0, h1)


def pyramid(poly, h0, apex_h, apex=None):
    ring = L._ring(orient(poly, 1.0).exterior.coords)
    a = apex if apex is not None else (poly.centroid.x, poly.centroid.y)
    return L.cone(ring, h0, a, apex_h)


def finial(c, h0, h1, w=0.3):
    """A thin pyramid on the apex of a roof."""
    return L.cone(np.array([(c[0] - w / 2, c[1] - w / 2), (c[0] + w / 2, c[1] - w / 2), (c[0] + w / 2, c[1] + w / 2), (c[0] - w / 2, c[1] + w / 2)]),
                  h0, c, h1)


def tower(parts, name, poly, base, T, colors):
    """A wall tower on a footprint polygon: walls, a timber gallery that overhangs, and pyramid roofs (T["roofs"] of them side by side),
    or a hip roof (`kind: hip`). Heights come from T, above `base`. `poly`: the footprint of the walls."""
    foot = T["foot"]
    parts.add(f"{name}.walls", solid_on_polygon(poly, base - foot, base + T["wall_h"]), colors["wall"])
    if T.get("kind") == "hip":
        # a hip roof of 45 degrees on the minimum rectangle: the ridge stands half the short side above the eave
        rr = poly.minimum_rotated_rectangle
        cs = np.array(rr.exterior.coords)[:4]
        e0, e1 = cs[1] - cs[0], cs[2] - cs[1]
        long_e = e0 if np.hypot(*e0) >= np.hypot(*e1) else e1
        short = min(np.hypot(*e0), np.hypot(*e1))
        ang = np.degrees(np.arctan2(long_e[1], long_e[0]))
        c = rr.centroid
        local = rotate(rr, -ang, origin=(c.x, c.y))
        u0, v0, u1, v1 = local.bounds
        eave = base + T["wall_h"]
        m = L.hip_roof((u0 - c.x - T.get("eave_over", 0.3), u1 - c.x + T.get("eave_over", 0.3),
                        v0 - c.y - T.get("eave_over", 0.3), v1 - c.y + T.get("eave_over", 0.3)), eave, eave + short / 2 + T.get("eave_over", 0.3))
        parts.add(f"{name}.roof", L.place(m, c.x, c.y, np.cos(np.radians(ang)), np.sin(np.radians(ang))), colors["roof"])
        return
    g0, g1 = base + T["wall_h"], base + T["gallery_top"]
    gal = poly.buffer(T["overhang"], join_style="mitre")
    parts.add(f"{name}.gallery", solid_on_polygon(gal, g0, g1), colors["timber"])
    n = T.get("roofs", 1)
    top = base + T["roof_top"]
    if n == 1:
        # roof_base "hull" (brief 79): the roof stands on the convex hull of the gallery, so a notched outline gets one apex
        rb = gal.convex_hull if T.get("roof_base") == "hull" else gal
        c = rb.centroid
        if T.get("spire_side_m"):
            # a flared skirt from the minimum rectangle of the roof base up to a square, then a spire on the square (Corvin gate tower)
            rr = rb.minimum_rotated_rectangle
            cs = np.array(rr.exterior.coords)[:4]
            e0, e1 = cs[1] - cs[0], cs[2] - cs[1]
            ang = float(np.degrees(np.arctan2(e0[1], e0[0])))
            c = rr.centroid
            side, k = T["spire_side_m"], g1 + T.get("skirt_h", 1.0)
            low = rect_poly((c.x, c.y), (float(np.hypot(*e0)), float(np.hypot(*e1))), ang)
            sq = rect_poly((c.x, c.y), (side, side), ang)
            parts.add(f"{name}.skirt", L.frustum(np.array(low.exterior.coords)[:4], g1, np.array(sq.exterior.coords)[:4], k), colors["roof"])
            parts.add(f"{name}.roof", pyramid(sq, k, top), colors["roof"])
        else:
            parts.add(f"{name}.roof", pyramid(rb, g1, top), colors["roof"])
        if T.get("finial"):
            parts.add(f"{name}.finial", finial((c.x, c.y), top, top + T["finial"]), colors["finial"])
    else:
        # two (or n) pyramids side by side along the long side of the gallery
        rr = gal.minimum_rotated_rectangle
        cs = np.array(rr.exterior.coords)[:4]
        e0, e1 = cs[1] - cs[0], cs[2] - cs[1]
        long_e = e0 if np.hypot(*e0) >= np.hypot(*e1) else e1
        ang = np.degrees(np.arctan2(long_e[1], long_e[0]))
        c = rr.centroid
        local = rotate(rr, -ang, origin=(c.x, c.y))
        u0, v0, u1, v1 = local.bounds
        step = (u1 - u0) / n
        for i in range(n):
            sq = sbox(u0 + i * step, v0, u0 + (i + 1) * step, v1)
            sq = rotate(sq, ang, origin=(c.x, c.y))
            parts.add(f"{name}.roof{i}", pyramid(sq, g1, top), colors["roof"])


# ---------------------------------------------------------------- the ring band

def _chains(band, courtyard, enclosure):
    """Sort the boundary edges of the band polygons: 'inner' (they face the courtyard), 'outer' (they face the outside)
    or 'cut' (they touch a tower or the gate)."""
    out = {"inner": [], "outer": [], "cut": []}
    inner_zone = courtyard.buffer(0.05)
    for p in band:
        p = orient(p, 1.0)
        c = list(p.exterior.coords)
        for a, b in zip(c[:-1], c[1:]):
            d = np.array(b) - np.array(a)
            ln = np.hypot(*d)
            if ln < 1e-6:
                continue
            n = np.array([d[1], -d[0]]) / ln
            pt = Point((a[0] + b[0]) / 2 + 0.3 * n[0], (a[1] + b[1]) / 2 + 0.3 * n[1])
            kind = "inner" if inner_zone.contains(pt) else ("outer" if not enclosure.contains(pt) else "cut")
            out[kind].append((a, b))
    return out


def ring_band(parts, F, ring_uv, others_uv, R, colors, foot):
    """The ring wall and its lean-to band. `others_uv`: footprints (towers, gate) that are cut out of the band.
    Outer vertices stand at `wall_h` over their own terrain, inner vertices at `eave_h`; the height inside the band is linear
    between them. A triangle that would slope outward is repaired by raising its outer vertices. Return a dict of numbers."""
    cut = unary_union([o.buffer(R.get("cut_grow", 0.25), join_style="mitre") for o in others_uv])
    full = unary_union([ring_uv, cut])
    filled = Polygon(_largest(full).exterior)
    holes = [Polygon(r) for p in shapely.get_parts(full) for r in p.interiors]
    courtyard = unary_union(holes) if holes else Polygon()
    if courtyard.is_empty:
        raise L.LandmarkError("ring: the ring, the towers and the gate do not close round a courtyard")
    band = [p for p in shapely.get_parts(ring_uv.difference(cut)) if p.area >= R.get("min_piece_m2", 1.0)]
    chains = _chains(band, courtyard, filled)
    outer = unary_union([LineString(e) for e in chains["outer"]])
    inner = unary_union([LineString(e) for e in chains["inner"]])
    wall_h, eave_h = R["wall_h"], R["eave_h"]
    zc = {}

    def z_of(pt):
        key = (round(pt[0], 4), round(pt[1], 4))
        if key not in zc:
            p = Point(pt)
            do, di = p.distance(outer), p.distance(inner)
            t = 0.0 if do + di < 1e-9 else di / (do + di)
            zc[key] = float(F.ground(*pt)) + eave_h + (wall_h - eave_h) * t
        return zc[key]

    tris = [t for p in band for t in band_surface(orient(p, 1.0), z_of)]
    # repair: the roof must descend towards the courtyard
    raised = 0
    for _ in range(400):
        bad = []
        for t in tris:
            a, b, c = (np.array(v, float) for v in t)
            nrm = np.cross(b - a, c - a)
            if abs(nrm[2]) < 1e-9:
                continue
            gz = np.array([-nrm[0] / nrm[2], -nrm[1] / nrm[2]])          # gradient of the height (rise per metre)
            cen = (a + b + c) / 3
            q = inner.interpolate(inner.project(Point(cen[0], cen[1])))
            to_in = np.array([q.x - cen[0], q.y - cen[1]])
            if np.linalg.norm(to_in) < 1e-6 or np.linalg.norm(gz) < 1e-9:
                continue
            if gz @ (to_in / np.linalg.norm(to_in)) > SLOPE_TOL:           # it rises towards the courtyard: it slopes outward
                bad.append((t, cen))
        if not bad:
            break
        for t, cen in bad:
            # raise the vertex of this triangle that lies farthest from the courtyard (the most outward one)
            v = max(t, key=lambda v: Point(v[0], v[1]).distance(inner))
            key = (round(v[0], 4), round(v[1], 4))
            zc[key] += 0.25
            raised += 1
        tris = [t for p in band for t in band_surface(orient(p, 1.0), z_of)]
    else:
        raise L.LandmarkError("ring: the lean-to roof still slopes outward after 400 repairs")
    parts.add("ring.roof", np.array(tris, float), colors["roof"])
    outer_w, inner_w = [], []
    for kind, acc in (("outer", outer_w), ("inner", inner_w)):
        for a, b in chains[kind]:
            za, zb = z_of(a), z_of(b)
            acc += _quads(a, b, float(F.ground(*a)) - foot, za, float(F.ground(*b)) - foot, zb)
    parts.add("ring.wall", np.array(outer_w, float), colors["wall"])
    parts.add("ring.inner", np.array(inner_w, float), colors["wall"])
    return {"raised": raised, "outer_m": round(sum(LineString(e).length for e in chains["outer"]), 1),
            "inner_m": round(sum(LineString(e).length for e in chains["inner"]), 1), "pieces": len(band),
            "outer_h": (min(zc[k] - float(F.ground(*k)) for k in zc), max(zc[k] - float(F.ground(*k)) for k in zc))}


# ---------------------------------------------------------------- low walls

def low_wall(parts, F, pts_uv, W, color, cap_color, foot):
    """A wall along a polyline: height `h` over the terrain, thickness `t`, a cap of 0.15 m that is a little wider. Closed solid
    per segment (two sides, a top, the end caps at the free ends); the terrain under each vertex sets its foot."""
    h, t, cap = W["h"], W["t"], W["cap"]
    pts = np.array(pts_uv, float)
    # a vertex every `step` m, so that the wall follows the terrain
    line = LineString(pts)
    n = max(int(np.ceil(line.length / W.get("step_m", 6.0))), 1)
    pts = np.array([line.interpolate(line.length * i / n).coords[0] for i in range(n + 1)])
    d = np.gradient(pts, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    nrm = np.column_stack([-d[:, 1], d[:, 0]])
    g = np.array([float(F.ground(*p)) for p in pts])
    body, top = [], []
    for half, hh0, hh1, out in ((t / 2, g - foot, g + h - cap, body), (t / 2 + 0.05, g + h - cap, g + h, top)):
        left, right = pts + nrm * half, pts - nrm * half
        for i in range(len(pts) - 1):
            j = i + 1
            # the right side (normal to the right of the direction), the left side, the top
            out += _quads(right[i], right[j], hh0[i], hh1[i], hh0[j], hh1[j])
            out += _quads(left[j], left[i], hh0[j], hh1[j], hh0[i], hh1[i])
            out += [((*left[i], hh1[i]), (*right[i], hh1[i]), (*right[j], hh1[j])), ((*left[i], hh1[i]), (*right[j], hh1[j]), (*left[j], hh1[j]))]
        for k, s in ((0, -1), (len(pts) - 1, 1)):
            a, b = (right[k], left[k]) if s == 1 else (left[k], right[k])
            out += _quads(a, b, hh0[k], hh1[k], hh0[k], hh1[k])
    parts.add("lowwall.body", np.array(body, float), color)
    parts.add("lowwall.cap", np.array(top, float), cap_color)


# ---------------------------------------------------------------- the model

def build_fortified(key, cfg, polys, church, terrain, walls=None):
    """Build the fortified church of the YAML entry `key`. `polys`: {osm id: polygon in scene metres}. Return
    (Model, suppression zone in scene metres, numbers for the log). `walls`: {osm id: LineString} of the `barrier=wall` ways."""
    P = cfg[key]
    ang = L.check_guard(P["name"], church, church, P["expect"], cfg["guard"])
    F = Frame(church, ang, terrain)
    foot = cfg["foot_m"]
    col = {k: v for k, v in P["colors"].items()}
    parts = L.Parts()
    info = {}
    chu = F.to_uv(church)
    ring_xy, gate_xy = polys[P["ring"]["outline"]], polys[P["gate"]["outline"]]
    for nm, g, ex in (("ring", ring_xy, P["ring"]), ("gate", gate_xy, P["gate"])):
        if abs(g.area / ex["expect_area_m2"] - 1) > cfg["guard"]["area_tol"]:
            raise L.LandmarkError(f"{P['name']}: {nm} outline {ex['outline']} has {g.area:.1f} m2, spec {ex['expect_area_m2']} m2")
    ring_uv, gate_uv = F.to_uv(ring_xy), F.to_uv(gate_xy)

    # keep and hall
    K, H = P["keep"], P["hall"]
    u0 = chu.bounds[0]
    keep_poly = _largest(chu.intersection(sbox(u0 - 1.0, chu.bounds[1] - 1.0, u0 + K["length"], chu.bounds[3] + 1.0)))
    hall_poly = _largest(chu.difference(keep_poly.buffer(0.001, join_style="mitre")))
    kb, hb = F.base(keep_poly), F.base(hall_poly)
    ku0, kv0, ku1, kv1 = keep_poly.bounds
    parts.add("keep.walls", L.prism(keep_poly, kb - foot, kb + K["wall_h"]), col["keep"])
    parts.add("keep.gallery", L.box(ku0 - K["overhang"], ku1 + K["overhang"], kv0 - K["overhang"], kv1 + K["overhang"], kb + K["wall_h"], kb + K["gallery_top"]), col["timber"])
    gal = (ku0 - K["overhang"], ku1 + K["overhang"], kv0 - K["overhang"], kv1 + K["overhang"])
    kc = ((ku0 + ku1) / 2, (kv0 + kv1) / 2)
    parts.add("keep.roof", L.cone(L._rect_ring(gal), kb + K["gallery_top"], kc, kb + K["roof_top"]), col["keep_roof"])
    parts.add("keep.finial", finial(kc, kb + K["roof_top"], kb + K["roof_top"] + K["finial"]), col["finial"])
    top_h = K["roof_top"] + K["finial"]
    parts.add("hall.walls", L.prism(hall_poly, hb - foot, hb + H["eave_h"]), col["wall"])
    info["keep_m"] = (round(ku1 - ku0, 2), round(kv1 - kv0, 2))
    # hall roof: straight skeleton in the worker
    hc = roofs.clean_polygon(orient(hall_poly, 1.0))
    pool = roofs.SolverPool(10.0)
    try:
        status, payload = pool.solve(("hall", 0), hc)
        if status == "timeout":         # the first call also starts the worker: one retry with six times the limit, as roofs.build does
            pool.timeout_s *= 6
            status, payload = pool.solve(("hall", 1), hc)
    finally:
        pool.close()
    th = np.tan(np.radians(H["pitch_deg"]))
    roof = []
    if status == "ok":
        for pp, (nx, ny, c) in roofs._skeleton_pieces(payload, hc):
            verts, faces, _ = roofs._mesh_piece(pp, (th * nx, th * ny, hb + H["eave_h"] + th * c))
            if len(faces):
                roof += list(verts[faces])
        info["hall_ridge_m"] = round(float(np.max(np.array(roof)[..., 2]) - (hb + H["eave_h"])), 2)
    else:
        log.warning("%s: the straight skeleton of the hall failed (%s): a gable roof on the bounding rectangle instead", P["name"], payload)
        u0h, v0h, u1h, v1h = hall_poly.bounds
        gable = L.gable_roof((u0h, u1h, v0h, v1h), hb + H["eave_h"], hb + H["eave_h"] + th * (v1h - v0h) / 2)
        roof = [t for t in gable]
        info["hall_ridge_m"] = None
    parts.add("hall.roof", np.array(roof, float), col["roof"])
    # buttresses on the choir: n points at equal spacing along the outline east of `choir_from_u`
    ring_ccw = orient(chu, 1.0)
    choir = ring_ccw.exterior.intersection(sbox(H["choir_from_u"], -50, 50, 50))
    choir = max(shapely.get_parts(choir), key=lambda g: g.length) if choir.geom_type != "LineString" else choir
    if choir.geom_type == "MultiLineString":
        from shapely.ops import linemerge
        choir = linemerge(choir)
    bw, bd = H["buttress"]["size"]
    for i in range(H["buttress"]["n"]):
        s = choir.length * (i + 0.5) / H["buttress"]["n"]
        p, q = choir.interpolate(max(s - 0.5, 0)), choir.interpolate(min(s + 0.5, choir.length))
        t = np.array([q.x - p.x, q.y - p.y])
        t /= np.linalg.norm(t)
        m = choir.interpolate(s)
        mesh = L.box(-0.25, bd, -bw / 2, bw / 2, hb - foot, hb + H["buttress"]["h"])
        parts.add(f"hall.buttress{i}", L.place(mesh, m.x, m.y, t[1], -t[0]), col["wall"])

    # towers: rectangles from the OSM bulges of the ring (spec 3: OSM wins over the plan)
    colors = {"wall": col["wall"], "timber": col["timber"], "roof": col["roof"], "finial": col["finial"]}
    cuts, rep = [], {}
    for tid, T in P["towers"].items():
        poly = rect_poly(T["c"], T["size"], T["rot"])
        base = F.base(poly)
        T = {**T, "foot": foot}
        tower(parts, f"tower{tid}", poly, base, T, colors)
        cuts.append(poly)
        rep[tid] = {"base": round(base, 2), "relief": tuple(round(x, 2) for x in F.relief(poly))}
    # the gate tower: the OSM outline
    G = P["gate"]
    gb = F.base(gate_uv)
    tower(parts, "gate", gate_uv, gb, {**G, "foot": foot}, colors)
    cuts.append(gate_uv)
    rep["gate"] = {"base": round(gb, 2), "relief": tuple(round(x, 2) for x in F.relief(gate_uv))}
    gate_openings(parts, F, gate_uv, church_c=(0.0, 0.0), G=G, base=gb, color=col["opening"])

    # the ring
    info["ring"] = ring_band(parts, F, ring_uv, cuts, P["ring"], {"roof": col["roof"], "wall": col["wall"]}, foot)
    info["parts"] = rep
    info["relief"] = {"church": tuple(round(x, 2) for x in F.relief(chu)), "keep": tuple(round(x, 2) for x in F.relief(keep_poly)),
                      "ring": tuple(round(x, 2) for x in F.relief(ring_uv)),
                      "hall_base": round(hb, 2), "keep_base": round(kb, 2)}

    # low walls: the OSM `barrier=wall` lines (open or closed) within `max_m` of the ring outline
    W = P.get("low_wall")
    if W:
        zone = Polygon(ring_uv.exterior).buffer(W["max_m"])
        n_w = 0
        for wid, w in sorted((walls or {}).items()):
            ln = _line_uv(F, list(w.coords))
            for seg in shapely.get_parts(ln.intersection(zone)):
                if seg.geom_type == "LineString" and seg.length > 3.0:
                    low_wall(parts, F, np.array(seg.coords), W, col["low_wall"], col["low_wall_cap"], foot)
                    n_w += 1
        info["low_wall_pieces"] = n_w

    model = L.Model(parts, (F.cx, F.cy, ang), F.low, 0.0)
    # the highest point is the finial of the keep: its height over its own base
    if abs(top_h - P["height_m"]) > 0.01:
        raise L.LandmarkError(f"{P['name']}: highest point {top_h:.2f} m over the keep, spec {P['height_m']} m")
    zone = unary_union([Polygon(ring_xy.exterior)]).convex_hull.buffer(P["suppress_hull_m"], join_style="mitre")
    log.info("landmark %s: %d triangles, frame (%.2f, %.2f) a=%.2f, base %.2f m; %s", key, model.triangles, F.cx, F.cy, ang, F.low, info)
    return model, zone, info


def _line_uv(F, xy):
    pts = np.array(xy, float)
    dx, dy = pts[:, 0] - F.cx, pts[:, 1] - F.cy
    return LineString(np.column_stack([dx * F.ca + dy * F.sa, -dx * F.sa + dy * F.ca]))


def gate_openings(parts, F, gate_uv, church_c, G, base, color):
    """The painted arch of the gate on the outer face (the face farthest from the church), and a few loopholes above it."""
    c = list(gate_uv.exterior.coords)
    edges = list(zip(c[:-1], c[1:]))
    a, b = max(edges, key=lambda e: np.hypot((e[0][0] + e[1][0]) / 2 - church_c[0], (e[0][1] + e[1][1]) / 2 - church_c[1]))
    ln = float(np.hypot(b[0] - a[0], b[1] - a[1]))
    gc = gate_uv.centroid
    face = ("seg", a[0], a[1], b[0], b[1], gc.x, gc.y)
    ar = G["arch"]
    tris = [L.wallpoly(face, L._opening_outline(ln / 2, ar["w"], base, base + ar["h"], "round", 5), 0.05)]
    parts.add("gate.arch", np.concatenate(tris), color)
    slits = [L.wallpoly(face, L._opening_outline(ln * f, 0.3, base + G["slit"][0], base + G["slit"][1], "flat"), 0.05) for f in (0.2, 0.8)]
    parts.add("gate.slits", np.concatenate(slits), color)


# ---------------------------------------------------------------- castle towers (brief 79, docs/specs/landmarks-hunedoara.md)

def build_castle_tower(key, cfg, polys, terrain):
    """One tower of Corvin Castle on its OSM outline (`model: castle_tower`). The frame is the scene (no rotation). Heights are above
    the lowest terrain under the outline. Return (Model, None, info)."""
    P = cfg[key]
    poly = polys[P["outline"]]
    if abs(poly.area / P["expect_area_m2"] - 1) > cfg["guard"]["area_tol"]:
        raise L.LandmarkError(f"{P['name']}: outline {P['outline']} has {poly.area:.1f} m2, spec {P['expect_area_m2']} m2")
    base = float(building_base(poly, terrain)[0])
    parts = L.Parts()
    T = {k: P[k] for k in ("wall_h", "gallery_top", "overhang", "roof_top", "finial", "roof_base", "spire_side_m", "skirt_h") if k in P}
    tower(parts, "tower", poly, 0.0, {**T, "foot": cfg["foot_m"]}, P["colors"])
    model = L.Model(parts, (0.0, 0.0, 0.0), base, 0.0)
    top_h = P["roof_top"] + P.get("finial", 0.0)
    if abs(model.max_h - top_h) > 0.01:
        raise L.LandmarkError(f"{P['name']}: highest point {model.max_h:.2f} m, spec {top_h} m")
    log.info("landmark %s: %d triangles, base %.2f m, area %.1f m2", key, model.triangles, base, poly.area)
    return model, None, {"base": round(base, 2), "area": round(poly.area, 1)}
