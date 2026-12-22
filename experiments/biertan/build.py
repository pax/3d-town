"""Biertan fortified church: a hand-specified model on OSM footprints. Writes biertan.glb (z-up metres turned to glTF y-up).

Heights are metres above the churchyard. Source of each number: P = solved from the Schemmel photo, E = Oltean's elevation with its 1.39 vertical
stretch taken out, B = Oltean's bird's-eye view (read by eye), A = assumed.
"""
import json, os
import numpy as np, shapely, trimesh
from shapely import Polygon, LineString, Point, MultiPolygon
from shapely.ops import unary_union
H = os.path.dirname(os.path.abspath(__file__))
WAYS = {w["id"][-4:]: w for w in json.load(open(H + "/osm.json"))["ways"]}
W = lambda k: np.array(WAYS[k]["pts"], float)
TILE, TILE2, WOOD, SHINGLE, OCHRE, WHITE, STONE = "#a9563c", "#b8654a", "#4a3a2f", "#8d877e", "#dcc48a", "#e6ddcb", "#a89a84"
DARK, FRAME, GRASS, PATH, CTX, CTXR = "#2f2a28", "#f1ead9", "#7d9150", "#cdbf9b", "#d8d0c0", "#b98a74"
# The surface kind travels in the vertex alpha (255 - 20 * kind) for drawing.html; the plain viewer ignores it.
KIND = {TILE: 1, TILE2: 1, SHINGLE: 2, WOOD: 3, "#5b4636": 3, "#6b6157": 3, OCHRE: 4, WHITE: 4, "#e0b963": 4, STONE: 5, CTX: 7, CTXR: 8}
parts = {}


def col(h):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)   # glTF colours are linear
    return [*np.round(c * 255).astype(int), 255 - 20 * KIND.get(h, 0)]


def add(name, tris, color):
    t = np.asarray(tris, float).reshape(-1, 3, 3)
    n = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    parts.setdefault(name, []).append((t[n > 1e-6], color))


def ccw(p):
    p = np.asarray(p, float)[:, :2]
    if np.allclose(p[0], p[-1]): p = p[:-1]
    return p if Polygon(p).exterior.is_ccw else p[::-1]


def cap(p, z, up=True):
    out = []
    for g in shapely.constrained_delaunay_triangles(p if isinstance(p, (Polygon, MultiPolygon)) else Polygon(p)).geoms:
        c = np.array(g.exterior.coords)[:3]
        if Polygon(c).exterior.is_ccw != up: c = c[::-1]
        out.append(np.c_[c, [z, z, z]])
    return out


def loft(rings, close_top=False):
    """Side faces between rings of equal length, counter-clockwise from above, bottom first."""
    out = []
    for a, b in zip(rings, rings[1:]):
        n = len(a)
        for i in range(n):
            j = (i + 1) % n
            out += [[a[i], a[j], b[j]], [a[i], b[j], b[i]]]
    return out


def at(p, z): return np.c_[np.asarray(p, float)[:, :2], np.broadcast_to(z, len(p))]


def prism(name, p, z0, z1, color, top=True):
    p = ccw(p); add(name, loft([at(p, z0), at(p, z1)]), color)
    if top: add(name, cap(p, z1), color)


def scale(p, k, c=None):
    p = ccw(p); c = p.mean(0) if c is None else np.asarray(c); return c + (p - c) * k


def grow(p, d): return ccw(np.array(Polygon(ccw(p)).buffer(d, join_style="mitre", mitre_limit=8).exterior.coords))


def rect(c, w, d, deg):
    a = np.radians(deg); u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    return np.array([np.add(c, s * w / 2 * u + t * d / 2 * v) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def quadify(p):
    q = ccw(np.array(Polygon(ccw(p)).minimum_rotated_rectangle.exterior.coords)); return q


def ngon(c, r, n=8, off=22.5): a = np.radians(np.arange(n) * 360 / n + off); return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]


def bellcast(name, p, z0, z1, color, k=.62, kz=.2, orb=True):
    """Pyramid roof with the flared foot that every Biertan tower has."""
    c = ccw(p).mean(0)
    add(name, loft([at(p, z0), at(scale(p, k), z0 + kz * (z1 - z0)), at(scale(p, .001), z1)]), color)
    add(name, cap(p, z0, up=False), WOOD)
    if orb: prism(name, ngon(c, .07, 4), z1 - .4, z1 + 1.5, DARK); b = trimesh.creation.icosphere(1, .3); add(name, b.triangles + [*c, z1 + 1.3], DARK)


def panel(name, c, n, w, z0, z1, color, off=.05, arch=0., k=5):
    """An upright painted opening at c, on a wall with outward normal n; arch: 0 flat, .5 round, more = pointed."""
    n = np.asarray(n, float) / np.linalg.norm(n); t = np.array([-n[1], n[0]]); pts = [(-w / 2, z0), (w / 2, z0)]
    if arch:
        zs = z1 - arch * w
        a = np.linspace(0, np.pi / 2, k)
        pts += [(w / 2 * np.cos(x) ** (1 if arch <= .5 else .8), zs + arch * w * np.sin(x)) for x in a] + [(-w / 2 * np.cos(x) ** (1 if arch <= .5 else .8), zs + arch * w * np.sin(x)) for x in a[::-1][1:]]
    else: pts += [(w / 2, z1), (-w / 2, z1)]
    q = np.array([[*(np.asarray(c) + n * off + t * s), z] for s, z in pts])
    add(name, [[q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1)], color)


def window(name, c, n, w, z0, z1, arch=.9):
    panel(name, c, n, w + .7, z0 - .3, z1 + .45, FRAME, .06, arch); panel(name, c, n, w, z0, z1, DARK, .1, arch)
    panel(name, c, n, .12, z0, z1 - w * .5, FRAME, .13)


def edges(p): p = ccw(p); return [(a, b, np.array([(b - a)[1], -(b - a)[0]]) / np.linalg.norm(b - a)) for a, b in zip(p, np.roll(p, -1, 0))]


def buttress(name, c, n, zf, zt, color, w=1.1, d=2.3):
    """Two steps with tiled, sloping tops."""
    n = np.asarray(n, float) / np.linalg.norm(n); t = np.array([-n[1], n[0]]); zm = zf + .62 * (zt - zf)
    def block(d0, z0, z1, s):
        o = [np.asarray(c) + t * a * w / 2 + n * b for a, b in ((-1, -.3), (-1, d0), (1, d0), (1, -.3))]
        o = ccw(o); far = ((o - c) @ n) > .1
        add(name, loft([at(o, z0), at(o, np.where(far, z1 - s, z1))]), color)
        r = at(o + np.where(far[:, None], n * .12, 0), np.where(far, z1 - s + .06, z1 + .06)); add(name, [[r[0], r[1], r[2]], [r[0], r[2], r[3]]], TILE)
    block(d, zf, zm, 1.1); block(d * .62, zm - 1.2, zt, 1.2)


def gallery(name, p, zf, ze, over=.55):
    """Timber wall-walk: boarded parapet, a dark gap with posts, then the eave."""
    q = grow(p, over); zp = zf + .62 * (ze - zf)
    add(name, cap(q, zf, up=False), WOOD); prism(name, q, zf, zp, WOOD); prism(name, scale(q, .93), zp, ze, "#1d1917")
    for a, b, n in edges(q):
        m = max(3, int(np.linalg.norm(b - a) / 1.3))
        for i in range(m + 1): prism(name, rect(a + (b - a) * i / m - n * .1, .16, .16, 0), zp, ze, WOOD, top=False)
        for i in range(1, 2 * m): panel(name, a + (b - a) * i / (2 * m), n, .16, zf - .45, zf, WOOD, -.1)


def slits(name, p, rows, color=DARK, w=.28, h=1.0, per=2):
    for a, b, n in edges(p):
        for z in rows:
            for i in range(per): panel(name, a + (b - a) * (i + 1) / (per + 1), n, w, z, z + h, color)


# ---------------------------------------------------------------- walls: lines from OSM
def line(*ks):
    out = []
    for k, rev in ks: p = W(k); out += list(p[::-1] if rev else p)
    return np.array(out)

wl = {k: W(k) for k in WAYS}
INNER = [wl["5785"], wl["5798"], wl["5822"], wl["5801"], wl["5790"], wl["5829"]]
MID_W, MID_SW, MID_NE = wl["5816"], wl["5824"], wl["5773"]
CH = Polygon(ccw(W("5811")))
def filled(*g): u = unary_union([x.buffer(1.8) for x in g]); u = max(u.geoms, key=lambda a: a.area) if hasattr(u, "geoms") else u; return Polygon(u.exterior).buffer(-1.8)
hull_in = filled(*[LineString(x) for x in INNER], *[Polygon(ccw(W(k))) for k in ("5782", "5827", "5800", "5779", "5810", "5811")])
hull_in = hull_in.difference(unary_union([Polygon(ccw(W(k))) for k in ("5782", "5827", "5800", "5779", "5810")]).buffer(1.6)).buffer(-.6)      # no churchyard level under the towers: the grass would spike out
mid = [wl[k] for k in ("5816", "5824", "5773", "5770")]
T6 = ccw(W("5812"))
mid_poly = filled(*[LineString(x) for x in mid], *[Polygon(ccw(W(k))) for k in ("5812", "5813", "5774")])
mid_poly = mid_poly.difference(Polygon(ccw(W("5774"))).buffer(2)); mid_poly = max(getattr(mid_poly, "geoms", [mid_poly]), key=lambda a: a.area)      # the hill level stops before the lower house
outer = [wl[k] for k in ("5831", "5804", "5806", "5795", "5793")]
out_poly = filled(*[LineString(x) for x in outer], *[Polygon(ccw(W(k))) for k in ("5820", "5817", "5776")], mid_poly)
Z_STREET, Z_BAILEY, Z_MID, Z_IN = -19.5, -17., -10.8, -4.5     # A / E / P / P


def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); P = shapely.points(x, y)
    di, dm = shapely.distance(P, hull_in), shapely.distance(P, mid_poly.exterior)
    t = di / np.maximum(di + dm, 1e-6); s = np.where(t < .8, t / .8, 1.)
    z = np.where(shapely.contains(hull_in, P), 0., Z_IN + (Z_MID - Z_IN) * (1.25 * s - .25 * s * s))
    z = np.where(shapely.contains(mid_poly, P), z, Z_BAILEY)
    do = shapely.distance(P, out_poly); return np.where((do > 0) & ~shapely.contains(mid_poly, P), Z_STREET - np.minimum(do / 60, 1), z)


def wall(name, pts, top, foot, color=STONE, t=1.1, butt=0, bh=.75, side=None, tile=TILE):
    """A wall along a line with a two-sided tile cap; top/foot may be numbers or lists per vertex. butt: spacing of the buttresses."""
    p = np.asarray(pts, float); top, foot = np.broadcast_to(top, len(p)).astype(float), np.broadcast_to(foot, len(p)).astype(float)
    cx = np.array(mid_poly.centroid.coords[0])
    seg = np.diff(p, axis=0); nn = np.c_[seg[:, 1], -seg[:, 0]] / np.linalg.norm(seg, axis=1)[:, None]
    vn = np.array([nn[max(i - 1, 0)] + nn[min(i, len(nn) - 1)] for i in range(len(p))]); vn /= (np.linalg.norm(vn, axis=1) ** 2 / 2)[:, None]
    L, R = p - vn * t / 2, p + vn * t / 2; Lo, Ro = p - vn * (t / 2 + .3), p + vn * (t / 2 + .3)
    for i in range(len(seg)):
        j = i + 1; v = lambda q, k, z: [*q[k], z[k]]
        for a, b, q in ((i, j, R), (j, i, L)): add(name, [[v(q, a, foot), v(q, b, foot), v(q, b, top)], [v(q, a, foot), v(q, b, top), v(q, a, top)]], color)
        rz, ez = top + .55, top - .08
        for a, b, q in ((i, j, Ro), (j, i, Lo)): add(name, [[v(q, a, ez), v(q, b, ez), v(p, b, rz)], [v(q, a, ez), v(p, b, rz), v(p, a, rz)]], tile)
        for q, k in ((R, i), (L, j)):
            a, b = (L, i) if k == i else (R, j), None
        for k in (i, j) if len(seg) == 1 else ([i] if i == 0 else []) + ([j] if j == len(p) - 1 else []):
            q4 = [v(L, k, foot), v(R, k, foot), v(R, k, top), v(L, k, top)]; f = [[q4[0], q4[1], q4[2]], [q4[0], q4[2], q4[3]]]
            add(name, f if k == i else [x[::-1] for x in f], color)
        ln = np.linalg.norm(seg[i])
        if butt and ln > 2:
            n = nn[i] if nn[i] @ (p[i] - cx) > 0 else -nn[i]; m = max(1, int(ln / butt))
            for g in range(m):
                f = (g + .5) / m; zt, zf = top[i] + f * (top[j] - top[i]), foot[i] + f * (foot[j] - foot[i])
                buttress(name, p[i] + seg[i] * f + n * t / 2, n, zf, zf + bh * (zt - zf), color, .9, 1.5)


# ---------------------------------------------------------------- the church
def church():
    N = "church"; E = 15.0; R, RC, EC = 33.5, 25.4, 14.7                               # P eave, ridge nave, ridge choir
    nave = np.array([(-17.7, -13.7), (10.6, -11.4), (9.0, 12.9), (-19.7, 10.7)]); choir = np.array([(9.6, -6.4), (20.8, -5.6), (25.3, -.8), (24.6, 5.6), (19.6, 8.7), (8.9, 7.9)])
    prism(N, nave, -.5, E, OCHRE); prism(N, choir, -.5, EC, OCHRE)
    ax = lambda x, z: np.array([x, -1.5 + .094 * (x + 18.7), z])
    q = grow(nave, .55); a, b, c, d = at(sorted(q.tolist(), key=lambda v: ((v[0] > 0) * 2 + (v[1] > 0))), E - .1)       # SW NW SE NE
    w, e = ax(-12.4, R), ax(5.4, R)
    add(N, [[a, c, e], [a, e, w], [d, b, w], [d, w, e]], TILE); add(N, [[b, a, w]], TILE); add(N, [[c, d, e]], TILE2)
    add(N, cap(q, E - .1, up=False), WOOD)
    q = at(grow(choir, .5), EC - .1); q = q[np.argsort([np.arctan2(v[1] - 1.5, v[0] - 14) % (2 * np.pi) for v in q])]
    r0, r1 = ax(4.8, RC), ax(18.8, RC); o = [min(q, key=lambda v: np.hypot(*(v[:2] - x))) for x in choir]
    o[0], o[5] = o[0] - [4, .4, 0], o[5] - [4, .4, 0]
    add(N, [[o[0], o[1], r1], [o[0], r1, r0], [o[1], o[2], r1], [o[2], o[3], r1], [o[3], o[4], r1], [o[4], o[5], r0], [o[4], r0, r1]], TILE)
    # choir: white blind band under the eave (P), two-light windows and stepped buttresses at each corner
    for a, b, n in edges(choir)[:5]:
        L = np.linalg.norm(b - a); m = (a + b) / 2
        panel(N, m, n, L - .1, 12.6, 12.75, FRAME)
        for f in ((.28, .72) if L > 8 else (.5,)):
            c = a + (b - a) * f
            window(N, c, n, 1.5 if L < 8 else 1.3, 4.5, 10.6); panel(N, c, n, .5, 13.2, 14., DARK, .05, .5)
    for i in range(1, 5):
        a, b = choir[i - 1], choir[(i + 1) % 6]; n = choir[i] - (a + b) / 2; buttress(N, choir[i], n, -.5, 11.8, OCHRE, 1.0, 3.0)
    S = edges(nave); 
    for a, b, n in S:
        if n[0] > .7: 
            window(N, a + (b - a) * .1, n, 1.2, 8.8, 13.); continue
        west = n[0] < -.7
        for f in ((.04, .36, .73, .97) if west else (.03, .2, .38, .56, .76, .97)): buttress(N, a + (b - a) * f, n, -.5, 12.6, OCHRE)
        for f in ((.18, .82) if west else (.29, .47, .66, .87)):
            window(N, a + (b - a) * f, n, 1.4, 6.0 if west else 5.0, 11.8 if west else 12.)
    # west porch between two buttresses (B)
    a, b, n = [s for s in S if s[2][0] < -.7][0]; u = (b - a) / np.linalg.norm(b - a); c = a + (b - a) * .545
    box = ccw([c - u * 3.9, c + u * 3.9, c + u * 3.9 + n * 2.6, c - u * 3.9 + n * 2.6]); far = ((box - c) @ n) > 1; prism(N, box, -.5, 3.4, OCHRE, top=False)
    r = at(box + np.where(far[:, None], n * .35, 0), np.where(far, 3.3, 5.6)); add(N, [[r[0], r[1], r[2]], [r[0], r[2], r[3]]], TILE)
    side = box[far]; panel(N, side.mean(0), n, 2.0, -.2, 2.7, DARK, .06, .5)
    for s in (-1, 1): w0 = c + u * 3.9 * s; f = [[*w0, 3.3], [*(w0 + n * 2.6), 3.3], [*w0, 5.6]]; add(N, [f if s < 0 else f[::-1]], OCHRE)
    # two octagonal stair turrets, at the bumps of the OSM outline; timber top (P)
    for c in ((-11.4, -14.6), (-13.3, 12.6)):
        prism(N, ngon(c, 1.9), -.5, 15.6, OCHRE); prism(N, ngon(c, 2.2), 15.6, 17.0, WOOD); prism(N, ngon(c, 1.8), 17., 17.9, "#1d1917"); bellcast(N, ngon(c, 2.75), 17.9, 23., TILE)
    c = (8.0, 1.0); prism(N, ngon(c, 1.35), 21.5, 26.4, SHINGLE); prism(N, ngon(c, 1.1), 26.4, 27.3, "#1d1917"); bellcast(N, ngon(c, 1.75), 27.3, 35.4, SHINGLE, .55, .1)
    # small sacristy on the north side of the choir (B: white cut walls in the drawing)
    s = [(10.2, 8.1), (17.6, 8.6), (17.2, 12.6), (9.8, 12.2)]; prism(N, s, -.5, 4.2, OCHRE)
    q = grow(s, .35); far = q[:, 1] > 10; q = at(q, np.where(far, 4.1, 7.4)); add(N, [[q[0], q[1], q[2]], [q[0], q[2], q[3]]], TILE)
    for a, b, n in edges(s)[1::2]: m = [[*a, 4.2], [*b, 4.2], [*(b if n[0] < 0 else a), 7.2]]; add(N, [m], OCHRE)


# ---------------------------------------------------------------- towers
def towers():
    c4 = ccw(W("5800")); N = "catholics_tower"; prism(N, c4, -5, 10.8, WHITE); gallery(N, c4, 10.8, 13.0); bellcast(N, grow(c4, .75), 13., 26.1, TILE); slits(N, c4, (3.6, 7.6))
    for a, b, n in edges(c4):
        if n[0] > .7: window(N, a + (b - a) * .45, n, 1.0, .4, 3.4, 0)
        if n[1] < 0 or n[0] < -.7: buttress(N, a + (b - a) * .2, n, -6, 1.5, STONE, 1.2, 2); buttress(N, a + (b - a) * .85, n, -6, 1.5, STONE, 1.2, 2)
    c2 = ccw(np.array(Polygon(W("5827")).minimum_rotated_rectangle.exterior.coords)); N = "mausoleum_tower"
    prism(N, c2, -5, 9.9, OCHRE); gallery(N, c2, 9.9, 12.4); bellcast(N, grow(c2, .75), 12.4, 21.5, TILE); slits(N, c2, (6.0,), per=3); slits(N, c2, (-.6, 2.4))
    k = c2[np.argmax(c2 @ [-.5, -1])]; prism(N, ngon(k, 1.15), 1.6, 5.8, OCHRE); bellcast(N, ngon(k, 1.55), 5.8, 9.4, TILE, orb=False)      # P round corner turret
    add(N, loft([at(ngon(k, .1), -.2), at(ngon(k, 1.15), 1.6)]), OCHRE)
    c1 = ccw(W("5782")); N = "clock_tower"; prism(N, c1, -6, 11.6, WHITE); gallery(N, c1, 11.6, 14.1); top = grow(c1, .75); c = c1.mean(0); slits(N, c1, (3., 7.))
    q = scale(top, .3); add(N, loft([at(top, 14.1), at(scale(top, .66), 16.0), at(q, 21.2)]), TILE); add(N, cap(top, 14.1, False), WOOD)
    prism(N, q, 21.2, 23.4, "#5d6a70")
    for a, b, n in edges(q):
        m = (a + b) / 2; t = np.array([-n[1], n[0]]); d = [np.array([*(m + n * .08 + t * .85 * np.cos(x)), 22.3 + .85 * np.sin(x)]) for x in np.linspace(0, 2 * np.pi, 17)]
        add(N, [[[*(m + n * .08), 22.3], d[i], d[i + 1]] for i in range(16)], "#f4f1e8")
        for x, r in ((1.0, .6), (2.4, .45)): e = np.array([*(m + n * .12 + t * r * np.cos(x)), 22.3 + r * np.sin(x)]); s = np.array([*(t * .06), .0]); o = np.array([*(m + n * .12), 22.3]); add(N, [[o - s, o + s, e]], DARK)
    bellcast(N, grow(q, .45), 23.4, 28.9, TILE, .6, .15)
    a, b, n = max(edges(c1), key=lambda s: s[2] @ [-.9, -.3]); panel(N, a + (b - a) * .5, n, 3.2, -4.6, 0, DARK, .06, .5)                     # gate passage (B)
    N = "belfry"; c = (19.0, 36.8); body = rect(c, 6.4, 6.4, 8)          # P + orthophoto; the OSM belfry node lies 6 m to the south-west
    prism(N, rect(c, 8.2, 8.2, 8), -4.5, 1.4, "#5b4636"); add(N, loft([at(rect(c, 9.8, 9.8, 8), 1.3), at(body, 2.9)]), SHINGLE); add(N, cap(rect(c, 9.8, 9.8, 8), 1.3, False), WOOD)
    prism(N, body, 1.4, 7.0, WOOD); gallery(N, body, 7.0, 9.3, .35); e = rect(c, 8.2, 8.2, 8); m = rect(c, 3.0, 3.0, 8)
    add(N, loft([at(e, 9.3), at(rect(c, 6.2, 6.2, 8), 10.9), at(m, 12.7)]), SHINGLE); add(N, cap(e, 9.3, False), WOOD); prism(N, m, 12.7, 14.1, "#6b6157"); bellcast(N, rect(c, 4.0, 4.0, 8), 14.1, 20.2, SHINGLE)
    N = "lard_tower"; prism(N, T6, -18, .6, WHITE); bellcast(N, grow(T6, .45), .6, 10.1, TILE, .66, .16); slits(N, T6, (-1.2,), w=.5, h=.7, per=3); slits(N, T6, (-6., -11.), per=2)
    g = quadify(W("5817")); N = "gate_tower"; prism(N, g, -21, -13.6, OCHRE); bellcast(N, grow(g, .6), -13.6, -9.0, TILE, .7, .15)
    for a, b, n in edges(g):
        if abs(n[1]) > .7: panel(N, (a + b) / 2, n, 3., -21, -16.4, DARK, .06, .5)
        panel(N, (a + b) / 2, n, .8, -15.6, -14.5, DARK, .06)
    N = "weavers_tower"; q = ccw([(-59, -10.7), (-58.9, -16.6), (-49.3, -18.4), (-48.7, -8.8), (-54.6, -8.4)][1:] + [(-58.8, -9.6)]); q = quadify(q); shed(N, q, -21, -10.3, -7.4, WHITE)
    for a, b, n in edges(q):
        for f in (.3, .7): panel(N, a + (b - a) * f, n, .7, -13., -11.8, DARK); panel(N, a + (b - a) * f, n, .7, -16.4, -15.4, DARK)
    N = "old_town_hall"; q = quadify(W("5813")); shed(N, q, -19, 2.4, 5.6, WHITE)
    a, b, n = max(edges(q), key=lambda s: -s[2][0])
    for z in (-1., -4.2, -7.4):
        for f in (.2, .5, .8): panel(N, a + (b - a) * f, n, .8, z, z + 1.1, DARK)
    for f in (.06, .5, .94): buttress(N, a + (b - a) * f, n, -19, -7, WHITE, 1.4, 3.4)


def shed(N, q, z0, ze, zr, color):
    """One-sided roof that falls to the west (the outer side)."""
    q = ccw(q); hi = q[:, 0] > q[:, 0].mean(); add(N, loft([at(q, z0), at(q, np.where(hi, zr, ze))]), color)
    r = at(grow(q, .5), 0); hi = r[:, 0] > r[:, 0].mean(); r[:, 2] = np.where(hi, zr + .25, ze + .1); add(N, [[r[0], r[1], r[2]], [r[0], r[2], r[3]]], TILE)
    b = r - [0, 0, .2]; add(N, loft([b, r]), WOOD); add(N, [[b[2], b[1], b[0]], [b[3], b[2], b[0]]], WOOD)


def hip(N, q, z0, ze, zr, color, roof, over=.5):
    q = quadify(q); prism(N, q, z0, ze, color); q = quadify(grow(q, over))
    if np.linalg.norm(q[1] - q[0]) < np.linalg.norm(q[2] - q[1]): q = np.roll(q, -1, 0)
    a, b = (q[0] + q[3]) / 2, (q[1] + q[2]) / 2; L, w = np.linalg.norm(b - a), np.linalg.norm(q[2] - q[1]); k = min(.45, .5 * w / L * .75)
    r0, r1 = np.array([*(a + (b - a) * k), zr]), np.array([*(b + (a - b) * k), zr]); q = at(q, ze); add(N, [[q[0], q[1], r1], [q[0], r1, r0], [q[2], q[3], r0], [q[2], r0, r1], [q[1], q[2], r1], [q[3], q[0], r0]], roof); add(N, [[q[2], q[1], q[0]], [q[3], q[2], q[0]]], WOOD)
    return q


def enclosure():
    N = "inner_wall"
    for k in INNER:
        if k is wl["5798"]: wall(N, k[:4], 1.5, -6.5, STONE, 1.2, 4.6, .8); wall(N, k[3:], 1.5, -6.5, STONE, 1.2)
        else: wall(N, k, 1.5, -6.5, STONE, 1.2, 0 if k is wl["5822"] else 4.6, .8)
    for k in (wl["5822"], wl["5798"][3:]):                                 # blind arches on the south side (P)
        for a, b in zip(k, k[1:]):
            n = np.array([(b - a)[1], -(b - a)[0]]) / np.linalg.norm(b - a); n = n if n @ (a - np.array([0, 0])) > 0 else -n; m = max(1, int(np.linalg.norm(b - a) / 4.4))
            for i in range(m): buttress(N, a + (b - a) * i / m + n * .6, n, -6.5, -.1, STONE, .8, 1.3)
            for i in range(m): panel(N, a + (b - a) * (i + .5) / m + n * .62, n, min(2.8, np.linalg.norm(b - a) / m - 1.1), -5, .2, "#3d362f", .03, .5)
    q = quadify(W("5779")); N = "east_bastion"; hip(N, q, -7, 2.6, 6.0, OCHRE, TILE)
    a, b, n = max(edges(q), key=lambda s: s[2] @ [.85, -.5])
    for f in (.27, .73): panel(N, a + (b - a) * f, n, 3.6, -6.6, -1.0, DARK, .06, .5); panel(N, a + (b - a) * f, n, .7, .6, 1.9, DARK)
    N = "covered_stairway"; p = ccw(W("5778")); c = np.array([(-14.8, 64.6), (-7.5, 57.2), (1.6, 49.0), (5.6, 39.6)]); z = np.array([-11.5, -8.0, -3.2, 1.2]); wall(N, c, z + 2.7, z - 4, WOOD, 2.6, tile=TILE2)
    N = "middle_wall"
    wall(N, wl["5816"], [-7.2] * len(wl["5816"]), -18, WHITE, 1.4, 5, .6); wall(N, wl["5824"], -7.6, -18, WHITE, 1.4, 5, .6)
    wall(N, wl["5773"], np.linspace(-8.4, -9.3, len(wl["5773"])), -18, STONE, 1.4, 5, .8); wall(N, wl["5770"], -9.4, -18, STONE, 1.4, 5, .8)
    N = "outer_wall"
    for k in ("5831", "5804", "5806", "5795", "5793"): wall(N, wl[k], -14.6, -21, STONE, .9, 9, .7)
    N = "long_house"; q = hip(N, W("5776"), -21, -14.6, -10.2, "#e0b963", TILE)
    for a, b, n in edges(quadify(W("5776"))):
        L = np.linalg.norm(b - a); m = 8 if L > 20 else 2
        for i in range(m): c = a + (b - a) * (i + .5) / m; panel(N, c, n, 1.7, -18.2, -15.4, FRAME, .05); panel(N, c, n, 1.1, -17.9, -15.8, DARK, .09)
    hip("lower_houses", W("5774"), -21, -13.2, -8.8, "#e0b963", TILE); hip("lower_houses", W("5775"), -21, -13.0, -7.6, WHITE, TILE)


def context():
    done = {"5776", "5774", "5775", "5811", "5812", "5813", "5817", "5820", "5782", "5800", "5827", "0832", "5810", "5779", "5778"}
    for k, w in WAYS.items():
        if "building" not in w["tags"] or k in done: continue
        p = Polygon(ccw(w["pts"])); 
        if p.area < 20 or p.distance(Point(0, 0)) > 100: continue
        hip("context", w["pts"], -22, -15.2, -15.2 + min(4.2, .45 * np.sqrt(quad_w(w["pts"]) * 12)), CTX, CTXR)


def quad_w(p): q = quadify(p); return min(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[1]))


def terrain():
    s, R = 1.4, 104.; g = np.arange(-108, 108.1, s); X, Y = np.meshgrid(g, g); r = np.hypot(X, Y); k = np.where(r > R, R / np.maximum(r, 1), 1.); X, Y = X * k, Y * k
    Z = ground(X.ravel(), Y.ravel()).reshape(X.shape); P = np.dstack([X, Y, Z])
    roads = unary_union([LineString(w["pts"]).buffer(2.6 if w["tags"]["highway"] in ("residential", "secondary", "tertiary", "unclassified") else .5) for w in WAYS.values() if "highway" in w["tags"]])
    f = np.clip(1 - shapely.distance(shapely.points(X, Y), roads) / 1.2, 0, 1)[..., None]; K = np.array(col(GRASS)[:3]) * (1 - f) + np.array(col(PATH)[:3]) * f
    q = lambda A: np.concatenate([np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([A[:-1, :-1], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 3, 3)])
    t, c = q(P), q(K); ok = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-3; parts["ground"] = [(t[ok], c[ok])]


church(); towers(); enclosure(); context(); terrain()
sc = trimesh.Scene(); n = 0
for name, ps in parts.items():
    v = np.concatenate([t.reshape(-1, 3) for t, _ in ps]); c = np.concatenate([np.tile(col(h), (len(t) * 3, 1)) if isinstance(h, str) else np.c_[h.reshape(-1, 3), np.full(len(h) * 3, 255 - 20 * 6)] for t, h in ps]).astype(np.uint8)
    v = np.c_[v[:, 0], v[:, 2], -v[:, 1]].astype(np.float32); m = trimesh.Trimesh(v, np.arange(len(v)).reshape(-1, 3), vertex_colors=c, process=False); n += len(m.faces); sc.add_geometry(m, node_name=name, geom_name=name)
    print("%-18s %6d triangles" % (name, len(m.faces)))
sc.export(H + "/site/biertan.glb"); print(n, os.path.getsize(H + "/site/biertan.glb"))
