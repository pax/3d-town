"""Biertan, second model: every foot follows the terrain, the west and north sides are measured from photos, the village and the hills are real. Writes site/biertan-2.glb and site/trees-2.json.

The first model (build.py) stays as it is. Q = solved from the north-west photo, R = from the winter photo (fit_photos2.py); photos 1 and 2 = the aerial photos (fit_photos3.py).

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
KIND = {TILE: 1, TILE2: 1, SHINGLE: 2, WOOD: 3, "#5b4636": 3, "#6b6157": 3, OCHRE: 4, WHITE: 4, "#e0b963": 4, STONE: 5, CTX: 7, CTXR: 8, "#c49a6c": 9, "#e8b06a": 12, "#e9c0a4": 12, "#3f86ad": 12, "#efe6d2": 12, "#dcb25e": 12, "#cfd8d6": 12, "#d9a08a": 12, "#b3b0aa": 2, "#d2c6ae": 5, "#8f806b": 5, "#a3917b": 5, "#e6d6be": 12}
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


# ---------------------------------------------------------------- terrain first: everything stands on ground(x, y)
from scipy.interpolate import LinearNDInterpolator, RegularGridInterpolator
from scipy.spatial import cKDTree
LIGHTWOOD, SLATE, OCHRE2, PINK, BLUE = "#c49a6c", "#b3b0aa", "#e8b06a", "#e9c0a4", "#3f86ad"
WIDE = json.load(open(H + "/wide.json")); D = np.load(H + "/wide.npz")
_t = cKDTree(np.c_[D["x"].ravel(), D["y"].ravel()]); _z = D["z"].ravel()


def dem(x, y):
    """Smoothed GEDTM30, moved so that the street under the church hill is near -18 (Q)."""
    d, i = _t.query(np.c_[np.ravel(x), np.ravel(y)], k=9); w = 1 / (d + 9) ** 2; return ((_z[i] * w).sum(1) / w.sum(1) - 396.2).reshape(np.shape(x))


def idw(P):
    P = np.array(P, float); t = P[:, :2]
    def f(x, y): d = np.hypot(np.ravel(x)[:, None] - t[:, 0], np.ravel(y)[:, None] - t[:, 1]); w = 1 / (d + 1) ** 3; return ((w * P[:, 2]).sum(1) / w.sum(1)).reshape(np.shape(x))
    return f

wl = {k: W(k) for k in WAYS}
def bulge():
    """OSM draws the south-east side of the middle wall as one straight line; two aerial photos show it 2-3 m further out (fit_photos3.py)."""
    p = wl["5770"]; i = int(np.argmin(np.hypot(*(p - [15.8, -46.8]).T))); a, b = p[i], p[i + 1]; n = np.array([.813, -.583]); return np.concatenate([p[:i + 1], [a + (b - a) * s + n * d for s, d in ((.14, 1.2), (.32, 2.0), (.52, 2.3), (.7, 2.9), (.86, 2.8))], p[i + 1:]])
wl["5770"] = bulge()
NB = np.array([(3.15, 38.5), (5.87, 43.14), (9.15, 43.86), (14.14, 46.0), (21.6, 43.2), (24.6, 38.5), (25.0, 27.5)])      # the north bastion: OSM 5810 widened to hold the belfry (R)
INNER = [wl["5785"], wl["5798"], wl["5822"], wl["5801"], NB, wl["5829"]]
def filled(*g): u = unary_union([x.buffer(1.8) for x in g]); u = max(u.geoms, key=lambda a: a.area) if hasattr(u, "geoms") else u; return Polygon(u.exterior).buffer(-1.8)
big = lambda g: max(getattr(g, "geoms", [g]), key=lambda a: a.area)
TW = {k: Polygon(ccw(W(k))) for k in ("5782", "5827", "5800", "5779")}
hull_in = filled(*[LineString(x) for x in INNER], *TW.values(), Polygon(ccw(W("5811"))))
hull_in = big(hull_in.difference(unary_union(list(TW.values())).buffer(1.4)).buffer(-.5))
T6 = ccw(W("5812")); TH = quadify(W("5813"))
mid_poly = filled(*[LineString(wl[k]) for k in ("5816", "5824", "5773", "5770")], *[Polygon(ccw(W(k))) for k in ("5812", "5813", "5774")])
mid_poly = big(mid_poly.difference(Polygon(ccw(W("5774"))).buffer(2)))
out_poly = filled(*[LineString(wl[k]) for k in ("5831", "5804", "5806", "5795", "5793")], *[Polygon(ccw(W(k))) for k in ("5820", "5817", "5776")], mid_poly)
# the ground steps down 1.2 m inside each wall line: a 1.3 m grid cell then never shows outside the wall
yard_in, mid_in, out_in = hull_in.buffer(-.7), mid_poly.buffer(-1.2), out_poly.buffer(-1.2)
# levels in metres from the churchyard at the church
YARD = idw([(-18, -14, 0), (10, -12, 0), (25, 0, 0), (9, 10, 0), (-19, 10, -.3), (-24, 12, -1.2), (0, -24, .3), (28, 4, -.2), (24, 20, -.5), (15, 24, -.4), (19, 33, -1.0), (9, 41, -1.8), (2, 36, -3.2), (-6, 27, -3.0), (-14, 20, -1.6), (4, 26, -1.6), (-22, -8, 0)])
FOOT = idw([(-24, 0, -5.2), (-20, -20, -5), (0, -33, -5), (18, -22, -5.8), (28, -10, -6.0), (32, 6, -5.3), (32, 20, -4.9), (28, 34, -4.2), (20, 46, -4.0), (8, 47, -4.9), (-8, 36, -5.2), (-16, 25, -5.4)])
MIDG = idw([(-18, 54, -9.2), (-25, 34, -7.6), (-28, 18, -6.2), (-30, 2, -6.6), (-36, -18, -8.4), (-36, -32, -9.4), (-14, -52, -8.4), (16, -46, -8.3), (32, -30, -8.3), (42, -14, -8.3), (53, 8, -8.4), (45, 35, -8.5), (30, 54, -9.2), (0, 63, -10.0), (-14, 61, -10.4)])
BAIL = idw([(-26, 50, -16.5), (-42, 10, -16.0), (-44, -20, -17.0), (-20, -58, -18), (14, -62, -18), (45, -20, -17.4), (62, 0, -17.6), (40, 50, -17), (30, -38, -16), (57, 0, -15.2), (57, 15, -14.9), (49, 36, -15), (36, 53, -15.4), (-5, -56, -15.4), (18, -49, -15.8), (0, 70, -18)])
STRT = idw([(52, -30, -17.8), (28, -58, -18.2), (-25, 75, -18.1), (-41, 71, -18.4), (-50, 45, -17.4), (-60, 0, -17.6), (-60, -50, -18.6), (0, -80, -19.6), (40, -90, -19.8), (70, -20, -19.0), (90, 40, -18.8), (30, 85, -18.6)])


def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); P = shapely.points(x, y); di, dm = shapely.distance(P, hull_in), shapely.distance(P, mid_poly.exterior)
    t = np.clip(di / np.maximum(di + dm, 1e-6) / .88, 0, 1); z = FOOT(x, y) * (1 - t) ** 1.0 + MIDG(x, y) * t; z = np.where(shapely.contains(yard_in, P), YARD(x, y), z)
    r = np.hypot(x, y); do = shapely.distance(P, out_in); a = np.clip((r - 95) / 150, 0, 1); a = a * a * (3 - 2 * a); far = STRT(x, y) * (1 - a) + dem(x, y) * a
    low = np.where(do > 0, far, np.minimum(BAIL(x, y), far + 1.6)); return np.where(shapely.contains(mid_in, P), z, low)


_exact = ground; RINGS = 103.5 * (1640 / 103.5) ** np.linspace(0, 1, 74); ANG = np.linspace(0, 2 * np.pi, 241); _r, _a = np.meshgrid(RINGS, ANG, indexing="ij"); _far = RegularGridInterpolator((RINGS, ANG), _exact(_r * np.cos(_a), _r * np.sin(_a)), bounds_error=False, fill_value=None)
def ground(x, y):
    """Beyond 103.5 m the terrain is a coarse mesh; the houses, roads and trees stand on that mesh."""
    x, y = np.asarray(x, float), np.asarray(y, float); r = np.hypot(x, y); return np.where(r < 103.5, _exact(x, y), _far(np.stack([np.clip(r, 103.5, 1640), np.arctan2(y, x) % (2 * np.pi)], -1)).reshape(r.shape))


def foot(p, m=.7, reach=1.6):
    """Lowest ground under and around a footprint, less a margin."""
    g = Polygon(ccw(p)).buffer(reach); x0, y0, x1, y1 = g.bounds; X, Y = np.meshgrid(np.linspace(x0, x1, 9), np.linspace(y0, y1, 9)); k = shapely.contains_xy(g, X, Y); return float(ground(X[k], Y[k]).min()) - m


def dense(p, *zs, step=2.5):
    p = np.asarray(p, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.unique(np.concatenate([np.linspace(a, b, max(2, int(np.ceil((b - a) / step)) + 1)) for a, b in zip(s, s[1:])]))
    return (np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], *[np.interp(t, s, np.broadcast_to(z, len(p)).astype(float)) for z in zs])


def ridge(name, a, b, color=TILE2, r=.17):
    """A row of ridge tiles between two 3D points."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; d /= np.linalg.norm(d); s = np.cross(d, [0, 0, 1]); s /= max(np.linalg.norm(s), 1e-6); u = np.cross(s, d)
    ring = lambda c: np.array([c - s * r * 1.3 - u * .05, c + s * r * 1.3 - u * .05, c + s * r * .6 + u * r, c - s * r * .6 + u * r]); A, B = ring(a), ring(b)
    add(name, [t for i in range(4) for t in ([A[i], B[i], B[(i + 1) % 4]], [A[i], B[(i + 1) % 4], A[(i + 1) % 4]])], color); add(name, [[A[0], A[1], A[2]], [A[0], A[2], A[3]]], color); add(name, [[B[0], B[2], B[1]], [B[0], B[3], B[2]]], color)


_bell = bellcast
def bellcast(name, p, z0, z1, color, k=.62, kz=.2, orb=True):
    _bell(name, p, z0, z1, color, k, kz, orb); q = ccw(p); m = scale(q, k); c = q.mean(0)
    if len(q) == 4:
        for i in range(4): ridge(name, [*q[i], z0], [*m[i], z0 + kz * (z1 - z0)], TILE2 if color == TILE else color); ridge(name, [*m[i], z0 + kz * (z1 - z0)], [*c, z1], TILE2 if color == TILE else color)


_gal = gallery
def gallery(name, p, zf, ze, over=.55, wood=WOOD):
    _gal(name, p, zf, ze, over); q = grow(p, over); zp = zf + .62 * (ze - zf)
    for a, b, n in edges(q):                                              # diagonal braces and corbels (Q, R)
        L = np.linalg.norm(b - a); t = (b - a) / L; m = max(3, int(L / 1.3))
        for i in range(m + 1):
            c = a + (b - a) * i / m
            for s in (-1, 1):
                if 0 <= i + s <= m: e = c + t * s * .42; add(name, [[[*(c + n * .02), zp + .15], [*(c + n * .02 + t * s * .12), zp + .15], [*(e + n * .02), ze]]][:1] if s > 0 else [[[*(c + n * .02 + t * s * .12), zp + .15], [*(c + n * .02), zp + .15], [*(e + n * .02), ze]]], wood)
        for i in range(m + 1): c = a + (b - a) * i / m - n * (over * .55); prism(name, rect(c, .2, .2, 0), zf - .55, zf, wood, top=False)
        prism(name, ccw([a - n * .05, b - n * .05, b + n * .08, a + n * .08]), zp - .02, zp + .12, wood)


_win = window
def window(name, c, n, w, z0, z1, arch=.9):
    """Gothic window: frame, glass, two mullions, a transom and a small rose."""
    _win(name, c, n, w, z0, z1, arch); n = np.asarray(n, float) / np.linalg.norm(n); t = np.array([-n[1], n[0]])
    if w > 1.15 and arch:
        for s in (-1, 1): panel(name, np.asarray(c) + t * s * w * .27, n, .09, z0, z1 - w * .75, FRAME, .13)
        for z in np.arange(z0 + 1.4, z1 - w, 1.5): panel(name, c, n, w, z, z + .07, FRAME, .12)
        d = [[*(np.asarray(c) + n * .14 + t * .27 * w * np.cos(x)), z1 - w * .52 + .27 * w * np.sin(x)] for x in np.linspace(0, 2 * np.pi, 9)]; e = [[*(np.asarray(c) + n * .14 + t * .17 * w * np.cos(x)), z1 - w * .52 + .17 * w * np.sin(x)] for x in np.linspace(0, 2 * np.pi, 9)]
        add(name, [x for i in range(8) for x in ([d[i], d[i + 1], e[i + 1]], [d[i], e[i + 1], e[i]])], FRAME)
    prism(name, ccw([np.asarray(c) - t * (w / 2 + .45), np.asarray(c) + t * (w / 2 + .45), np.asarray(c) + t * (w / 2 + .45) + n * .28, np.asarray(c) - t * (w / 2 + .45) + n * .28]), z0 - .5, z0 - .3, FRAME)


def spike(name, c, z, h=1.6): prism(name, ngon(c, .06, 4), z - .3, z + h, DARK); add(name, trimesh.creation.icosphere(1, .22).triangles + [*c, z + h * .8], DARK)


def wall(name, pts, top, color=STONE, t=1.1, butt=0, bh=.75, bd=1.5, tile=TILE, inner=None, zmin=None, cap_h=.55):
    """A wall whose foot follows the terrain on both sides. `inner`: a point on the inner side; the buttresses stand on the other side."""
    p, top = dense(pts, top); seg = np.diff(p, axis=0); nn = np.c_[seg[:, 1], -seg[:, 0]] / np.linalg.norm(seg, axis=1)[:, None]
    vn = np.array([nn[max(i - 1, 0)] + nn[min(i, len(nn) - 1)] for i in range(len(p))]); vn /= np.maximum((np.linalg.norm(vn, axis=1) ** 2 / 2), .6)[:, None]
    ft = np.min([ground(*(p + vn * o).T) for o in (-2.2, -1.2, -.5, .5, 1.2, 2.2)], 0); ft = np.minimum(np.minimum(ft, np.r_[ft[1:], ft[-1]]), np.r_[ft[0], ft[:-1]]) - .8
    L, R, Lo, Ro = p - vn * t / 2, p + vn * t / 2, p - vn * (t / 2 + .3), p + vn * (t / 2 + .3); v = lambda q, k, z: [*q[k], z[k]]; rz, ez = top + cap_h, top - .08
    for i in range(len(seg)):
        j = i + 1
        for a, b, q in ((i, j, R), (j, i, L)): add(name, [[v(q, a, ft), v(q, b, ft), v(q, b, top)], [v(q, a, ft), v(q, b, top), v(q, a, top)]], color)
        for a, b, q in ((i, j, Ro), (j, i, Lo)): add(name, [[v(q, a, ez), v(q, b, ez), v(p, b, rz)], [v(q, a, ez), v(p, b, rz), v(p, a, rz)], [v(q, b, ez), v(q, a, ez), v(p, a, ez)], [v(q, b, ez), v(p, a, ez), v(p, b, ez)]], tile)
    for k, s in ((0, 1), (len(p) - 1, -1)):
        q4 = [v(L, k, ft), v(R, k, ft), v(R, k, top), v(L, k, top)]; add(name, [x[::s] for x in ([q4[0], q4[1], q4[2]], [q4[0], q4[2], q4[3]])], color); add(name, [[v(Lo, k, ez), v(Ro, k, ez), v(p, k, rz)][::s]], tile)
    if butt:
        c0 = np.array(mid_poly.centroid.coords[0]) if inner is None else np.asarray(inner); s = np.r_[0, np.cumsum(np.linalg.norm(seg, axis=1))]; m = max(1, int(s[-1] / butt))
        for g in (np.arange(m) + .5) / m * s[-1]:
            i = min(np.searchsorted(s, g, "right") - 1, len(seg) - 1); n = nn[i] if nn[i] @ (p[i] - c0) > 0 else -nn[i]; q = p[i] + seg[i] * (g - s[i]) / np.linalg.norm(seg[i]); tp = np.interp(g, s, top)
            zf = min(float(ground(*(q + n * o))) for o in (.8, 1.8, 2.8)) - .7; buttress(name, q + n * t / 2, n, zf, zf + bh * (tp - zf), color, .95, bd)
    return p, top, ft


def niches(name, pts, top, outer, step=3.0, h=2.1, drop=1.3, color="#5a4d42"):
    """The tall pointed recesses in the upper part of the west wall (Q)."""
    p, z = dense(pts, top, step=step)
    for i in range(len(p) - 1):
        d = p[i + 1] - p[i]
        if np.linalg.norm(d) < 1.4: continue
        n = np.array([d[1], -d[0]]) / np.linalg.norm(d); n = n if n @ outer > 0 else -n; c = (p[i] + p[i + 1]) / 2 + n * .56; zz = (z[i] + z[i + 1]) / 2 - drop
        if i % 3 != 2: panel(name, c, n, .85, zz - h, zz, color, .04, 1.3, 6)
        else: panel(name, c, n, .25, zz - .9, zz - .1, DARK, .04)


# ---------------------------------------------------------------- the church
def church():
    N = "church"; E, R, RC, EC = 15.0, 33.5, 25.4, 14.7
    nave = np.array([(-18.6, -13.8), (10.6, -11.4), (9.0, 12.9), (-20.4, 10.6)]); choir = np.array([(9.6, -6.4), (20.8, -5.6), (25.3, -.8), (24.6, 5.6), (19.6, 8.7), (8.9, 7.9)]); B = foot(np.r_[nave, choir])
    prism(N, nave, B, E, OCHRE); prism(N, choir, B, EC, OCHRE); prism(N, grow(nave, .22), B, .9, STONE); prism(N, grow(choir, .22), B, .9, STONE)
    prism(N, grow(nave, .2), E - .55, E - .15, FRAME); prism(N, grow(choir, .2), EC - .5, EC - .12, FRAME); prism(N, grow(choir, .1), 12.35, 12.6, FRAME)
    ax = lambda x, z: np.array([x, -1.5 + .094 * (x + 18.7), z]); q = grow(nave, .6); a, b, c, d = at(sorted(q.tolist(), key=lambda v: ((v[0] > 0) * 2 + (v[1] > 0))), E - .1); w, e = ax(-14.4, R), ax(5.4, R)
    add(N, [[a, c, e], [a, e, w], [d, b, w], [d, w, e]], TILE); add(N, [[b, a, w]], TILE); add(N, [[c, d, e]], TILE2); add(N, cap(q, E - .1, up=False), WOOD)
    for s, t in ((w, e), (a, w), (b, w), (c, e), (d, e)): ridge(N, s, t, r=.22)
    q = at(grow(choir, .55), EC - .1); r0, r1 = ax(4.8, RC), ax(18.8, RC); o = [min(q, key=lambda v: np.hypot(*(v[:2] - x))) for x in choir]; o[0], o[5] = o[0] - [4, .4, 0], o[5] - [4, .4, 0]
    add(N, [[o[0], o[1], r1], [o[0], r1, r0], [o[1], o[2], r1], [o[2], o[3], r1], [o[3], o[4], r1], [o[4], o[5], r0], [o[4], r0, r1]], TILE); add(N, cap(np.array([v[:2] for v in o]), EC - .12, up=False), WOOD); ridge(N, r0, r1, r=.2); spike(N, r1[:2], RC); spike(N, w[:2], R); spike(N, e[:2], R, 1.2)
    for s in o[1:5]: ridge(N, s, r1, r=.17)
    for a, b, n in edges(choir)[:5]:
        L = np.linalg.norm(b - a); north = n[1] > .8
        for f in ((.28, .72) if L > 8 and not north else (.5,)):
            c = a + (b - a) * f
            if not north: window(N, c, n, 1.7 if L < 8 else 1.4, 4.4, 11.3)
        for f in ((.2, .5, .8) if L > 8 else (.3, .7)): c = a + (b - a) * f; panel(N, c, n, .75, 13.05, 14.05, FRAME, .05, .5); panel(N, c, n, .42, 13.2, 13.95, DARK, .08, .5)
        for f in (.02, .5, .98) if L < 8 else (.02, .35, .65, .98): panel(N, a + (b - a) * f, n, .55, 12.6, 14.2, FRAME, .04)
    for i in range(1, 5): a, b = choir[i - 1], choir[(i + 1) % 6]; n = choir[i] - (a + b) / 2; buttress(N, choir[i], n, B, 11.8, OCHRE, 1.05, 3.0)
    for a, b, n in edges(nave):
        if n[0] > .7: window(N, a + (b - a) * .1, n, 1.2, 8.8, 13.); panel(N, a + (b - a) * .9, n, .5, 10, 11.2, DARK, .05); continue
        west = n[0] < -.7; north = n[1] > .7
        for f in ((.05, .36, .73, .97) if west else (.03, .2, .38, .56, .76, .985)): buttress(N, a + (b - a) * f, n, B, 12.6, OCHRE)
        for f in ((.19, .86) if west else (.29, .47, .66) if north else (.29, .47, .66, .87)): window(N, a + (b - a) * f, n, 1.6, 6.0 if west else 5.0, 11.8 if west else 12.)
        for f in np.linspace(.1, .9, 6): panel(N, a + (b - a) * f, n, .4, 13.2, 13.9, DARK, .05, .5)
    a, b, n = [s for s in edges(nave) if s[2][0] < -.7][0]; u = (b - a) / np.linalg.norm(b - a); c = a + (b - a) * .545; box = ccw([c - u * 3.9, c + u * 3.9, c + u * 3.9 + n * 2.6, c - u * 3.9 + n * 2.6]); far = ((box - c) @ n) > 1
    prism(N, box, B, 3.4, OCHRE, top=False); r = at(box + np.where(far[:, None], n * .35, 0), np.where(far, 3.3, 5.6)); add(N, [[r[0], r[1], r[2]], [r[0], r[2], r[3]]], TILE); add(N, [[r[2], r[1], r[0]], [r[3], r[2], r[0]]], WOOD)
    side = box[far]; panel(N, side.mean(0), n, 2.7, -.2, 3.05, FRAME, .05, .6); panel(N, side.mean(0), n, 2.0, -.2, 2.7, DARK, .09, .6)
    for s in (-1, 1): w0 = c + u * 3.9 * s; f = [[*w0, 3.3], [*(w0 + n * 2.6), 3.3], [*w0, 5.6]]; add(N, [f if s < 0 else f[::-1]], OCHRE)
    for c, rr in (((-11.4, -14.6), 1.9), ((-15.4, 12.7), 1.9)):          # stair turrets; the north one stands 2 m west of its OSM bump (Q, R)
        prism(N, ngon(c, rr), B, 15.4, OCHRE); prism(N, ngon(c, rr + .12), 15.1, 15.4, FRAME); prism(N, ngon(c, rr + .35), 15.4, 16.6, WOOD); prism(N, ngon(c, rr - .1), 16.6, 17.5, "#1d1917")
        for v in ngon(c, rr + .28): prism(N, rect(v, .16, .16, 0), 16.6, 17.5, WOOD, top=False)
        bellcast(N, ngon(c, 2.8), 17.5, 23., TILE)
        for z, k in ((3, 5), (6.5, 2 if c[1] < 0 else 1), (10, 5 if c[1] < 0 else 2), (13, 6 if c[1] < 0 else 1)): v = ngon(c, rr); m = (v[k] + v[(k + 1) % 8]) / 2; panel(N, m, m - np.array(c), .28, z, z + .9, DARK)
    c = (-18.6, 12.4); prism(N, ngon(c, 1.5), B, 1.8, OCHRE); _bell(N, ngon(c, 1.95), 1.8, 4.6, TILE, .75, .45, False)                              # small round bay in the corner (Q)
    c = (10.6, 10.2); prism(N, ngon(c, 1.75, 12), B, 8.6, OCHRE); prism(N, ngon(c, 1.9, 12), 8.3, 8.6, FRAME); _bell(N, ngon(c, 2.2, 12), 8.6, 12.4, TILE, .55, .4, False)      # stair turret north of the choir (R)
    for z in (2.5, 5.5): v = ngon(c, 1.75, 12); m = (v[0] + v[1]) / 2; panel(N, m, m - np.array(c), .3, z, z + .9, DARK)
    s = [(12.3, 8.2), (18.6, 8.7), (18.2, 12.4), (12.0, 12.1)]; prism(N, s, B, 6.2, OCHRE); q = grow(s, .35); far = q[:, 1] > 10.5; q = at(q, np.where(far, 6.1, 9.6)); add(N, [[q[0], q[1], q[2]], [q[0], q[2], q[3]]], TILE); add(N, [[q[2], q[1], q[0]], [q[3], q[2], q[0]]], WOOD)   # sacristy (B, R)
    for a, b, n in edges(s)[1::2]: add(N, [[[*a, 6.2], [*b, 6.2], [*(b if n[0] < 0 else a), 9.3]]], OCHRE)
    a, b, n = edges(s)[2]; panel(N, (a + b) / 2, n, 1.0, 2.2, 4.0, FRAME); panel(N, (a + b) / 2, n, .65, 2.4, 3.8, DARK, .08)
    c = (8.0, 1.0); prism(N, ngon(c, 1.35), 21.5, 26.2, SHINGLE)
    for v in ngon(c, 1.3): prism(N, rect(v, .13, .13, 0), 26.2, 27.3, WOOD, top=False)
    prism(N, ngon(c, .8), 26.2, 27.3, "#1d1917"); bellcast(N, ngon(c, 1.8), 27.3, 35.4, SHINGLE, .55, .1)


# ---------------------------------------------------------------- towers
def quoins(N, p, z0, z1, color=FRAME):
    for a, b, n in edges(p):
        t = (b - a) / np.linalg.norm(b - a)
        for i, z in enumerate(np.arange(z0, z1 - .4, .55)): w = .55 if i % 2 else .3; panel(N, a + t * w / 2, n, w, z, z + .42, color, .03); panel(N, b - t * (.85 - w) / 2, n, .85 - w, z, z + .42, color, .03)


def towers():
    c4 = ccw(W("5800")); N = "catholics_tower"; B = foot(c4); prism(N, c4, B, 10.8, WHITE); gallery(N, c4, 10.8, 13.0); bellcast(N, grow(c4, .75), 13., 26.1, TILE); slits(N, c4, (4.2,), w=.22, h=1.3); slits(N, c4, (7.9,), w=.22, h=1.3, per=3)
    for a, b, n in edges(c4):
        if n[0] > .7: panel(N, a + (b - a) * .45, n, 1.7, .3, 3.9, FRAME); panel(N, a + (b - a) * .45, n, 1.05, .4, 3.5, DARK, .08)
        if n[1] < 0 or n[0] < -.7:
            for f in (.2, .85): buttress(N, a + (b - a) * f, n, B, 1.5, STONE, 1.2, 2.4)
    c2 = ccw(np.array(Polygon(W("5827")).minimum_rotated_rectangle.exterior.coords)); N = "mausoleum_tower"; B = foot(c2)
    prism(N, c2, B, 9.9, OCHRE); prism(N, grow(c2, .28), B, -.4, STONE); prism(N, grow(c2, .1), 3.55, 3.8, FRAME); gallery(N, c2, 9.9, 12.4); bellcast(N, grow(c2, .75), 12.4, 21.5, TILE); slits(N, c2, (4.6,), per=3); slits(N, c2, (7.6,), per=2); slits(N, c2, (1.2,), per=2)
    k = c2[np.argmax(c2 @ [-.5, -1])]; prism(N, ngon(k, 1.15), 1.6, 5.8, OCHRE); add(N, loft([at(ngon(k, .1), -.2), at(ngon(k, 1.15), 1.6)]), OCHRE); _bell(N, ngon(k, 1.55), 5.8, 9.4, TILE, orb=False)
    c1 = ccw(W("5782")); N = "clock_tower"; B = foot(c1); prism(N, c1, B, 11.4, WHITE); gallery(N, c1, 11.4, 14.0); top = grow(c1, .75); c = c1.mean(0); q = scale(top, .3)
    for i in range(4): ridge(N, [*top[i], 14.], [*scale(top, .66)[i], 16.]); ridge(N, [*scale(top, .66)[i], 16.], [*q[i], 21.2])
    add(N, loft([at(top, 14.), at(scale(top, .66), 16.0), at(q, 21.2)]), TILE); add(N, cap(top, 14., False), WOOD); prism(N, q, 21.2, 23.4, "#5d6a70"); prism(N, grow(q, .15), 21.1, 21.35, FRAME); prism(N, grow(q, .12), 23.2, 23.4, WOOD)
    slits(N, c1, (3.6,), w=.24, h=1.2, per=2); slits(N, c1, (8.7,), w=.24, h=1.2, per=2); slits(N, c1, (-.6,), w=.24, h=1.2, per=1)
    for a, b, n in edges(q):
        m = (a + b) / 2; t = np.array([-n[1], n[0]]); C = np.array([*(m + n * .08), 22.3]); ring = lambda r, o: [np.array([*(m + n * o + t * r * np.cos(x)), 22.3 + r * np.sin(x)]) for x in np.linspace(0, 2 * np.pi, 25)]
        for r, o, col_ in ((.98, .06, DARK), (.88, .08, "#f4f1e8")): d = ring(r, o); add(N, [[C + [*(n * (o - .08)), 0], d[i], d[i + 1]] for i in range(24)], col_)
        for h in range(12): x = h * np.pi / 6; e = lambda r, dx: np.array([*(m + n * .11 + t * (r * np.cos(x) - dx * np.sin(x))), 22.3 + r * np.sin(x) + dx * np.cos(x)]); add(N, [[e(.66, -.03), e(.8, -.03), e(.8, .03)], [e(.66, -.03), e(.8, .03), e(.66, .03)]], DARK)
        for x, r in ((2.95, .62), (3.5, .42)): e = np.array([*(m + n * .12 + t * r * np.cos(x)), 22.3 + r * np.sin(x)]); s = np.array([*(t * .05 * np.sin(x)), -.05 * np.cos(x)]); o = np.array([*(m + n * .12), 22.3]); f = [o - s, o + s, e]; add(N, [f, f[::-1]], DARK)
    bellcast(N, grow(q, .45), 23.4, 28.9, TILE, .6, .15)
    a, b, n = max(edges(c1), key=lambda s: s[2] @ [-.9, -.3]); m = a + (b - a) * .5; g = float(ground(*(m + n * 1.5))); panel(N, m, n, 4.0, g - .3, g + 4.4, STONE, .05, .5); panel(N, m, n, 3.1, g - .3, g + 3.8, DARK, .09, .5)
    a, b, n = max(edges(c1), key=lambda s: s[2] @ [0, 1.]); buttress(N, b, n + [-.4, 0], foot([b + n * 3 - [1, 1], b + n * 3 + [1, -1], b + n * 3 + [0, 1]]), 1.2, WHITE, 1.3, 1.9)
    # belfry on the north bastion: light boards on the weather side (R), a skirt roof over the lower storey (Q, R)
    N = "belfry"; c = (18.4, 36.8); body = rect(c, 6.4, 6.4, 8); low = rect(c, 8.0, 8.0, 8); B = foot(low); prism(N, low, B, .6, STONE); prism(N, low, .55, 1.0, WOOD); sk = rect(c, 9.6, 9.6, 8); add(N, loft([at(sk, .3), at(body, 2.3)]), SLATE); add(N, cap(sk, .3, False), WOOD)
    for i in range(4): ridge(N, [*sk[i], .3], [*body[i], 2.3], SLATE)
    prism(N, body, .6, 6.8, WOOD)
    for a, b, n in edges(body):
        L = np.linalg.norm(b - a); m = int(L / .4); light = n @ np.array([.6, .8]) > .3 or n[0] > .5
        for i in range(m): panel(N, a + (b - a) * (i + .5) / m, n, L / m - .05, 2.0, 6.75, LIGHTWOOD if light else WOOD, .05 + .03 * (i % 2))
    gallery(N, body, 6.8, 9.0, .35); e = rect(c, 8.2, 8.2, 8); m1 = rect(c, 6.0, 6.0, 8); m = rect(c, 3.0, 3.0, 8); add(N, loft([at(e, 9.0), at(m1, 10.7), at(m, 12.7)]), SHINGLE); add(N, cap(e, 9.0, False), WOOD)
    for i in range(4): ridge(N, [*e[i], 9.], [*m1[i], 10.7], SHINGLE); ridge(N, [*m1[i], 10.7], [*m[i], 12.7], SHINGLE)
    prism(N, m, 12.7, 14.1, "#6b6157"); bellcast(N, rect(c, 4.0, 4.0, 8), 14.1, 20.2, SHINGLE); slits(N, m, (13.1,), w=.4, h=.6, per=2)
    N = "lard_tower"; B = foot(T6, reach=2.5); prism(N, T6, B, .35, WHITE); bellcast(N, grow(T6, .5), .35, 10.1, TILE, .66, .18); prism(N, grow(T6, .12), .05, .35, WOOD); slits(N, T6, (-1.5,), w=.95, h=.85, per=2); slits(N, T6, (-4.4,), w=.5, h=.3, per=1); slits(N, T6, (-7.4, -11.), w=.4, h=.9, per=2)
    g = quadify(W("5817")); N = "gate_tower"; B = foot(g); prism(N, g, B, -11.6, WHITE); prism(N, grow(g, .12), -11.95, -11.6, FRAME); bellcast(N, grow(g, .5), -11.6, -8.2, TILE, .7, .25, False)
    for a, b, n in edges(g):
        m = (a + b) / 2
        if abs(n[1]) > .7: z = float(ground(*(m + n * 2))); panel(N, m, n, 3.7, z - .5, z + 4.1, FRAME, .05, .5); panel(N, m, n, 3.0, z - .5, z + 3.6, DARK, .09, .5)
        panel(N, m, n, 1.1, -14.7, -13.2, FRAME); panel(N, m, n, .75, -14.5, -13.4, DARK, .08)
    N = "weavers_tower"; q = quadify([(-58.9, -16.6), (-49.3, -18.4), (-48.7, -8.8), (-58.8, -9.6)]); shed(N, q, -9.6, -6.6, WHITE)
    for a, b, n in edges(q):
        for f in (.3, .7):
            for z in (-12.4, -14.7): panel(N, a + (b - a) * f, n, 1.1, z - .2, z + 1.4, FRAME); panel(N, a + (b - a) * f, n, .7, z, z + 1.2, DARK, .08)
    N = "old_town_hall"; shed(N, TH, 5.9, 1.9, WHITE)                    # high on the outer side, the roof falls to the church (Q)
    a, b, n = max(edges(TH), key=lambda s: -s[2][0])
    for f in (.2, .5, .8): panel(N, a + (b - a) * f, n, 1.05, .1, 2.2, "#8b8278"); panel(N, a + (b - a) * f, n, .6, .3, 2.0, DARK, .08)
    for z in (-1.8, -4.4):
        for f in (.14, .32, .5, .68, .86): panel(N, a + (b - a) * f, n, .3, z, z + .8, DARK)
    for f in (.06, .5, .94): c = a + (b - a) * f; buttress(N, c, n, foot([c + n * 4 - 1, c + n * 4 + [1, -1], c + n * 4 + [0, 1]]), -7, WHITE, 1.4, 3.4)
    a, b, n = max(edges(TH), key=lambda s: s[2][1]); panel(N, a + (b - a) * .45, n, .35, 1.2, 2.1, DARK); panel(N, a + (b - a) * .7, n, .35, 1.4, 2.3, DARK)


def shed(N, q, zw, ze, color):
    """One-sided roof: zw on the west side, ze on the east side."""
    q = ccw(q); west = q[:, 0] < q[:, 0].mean(); z = np.where(west, zw, ze); add(N, loft([at(q, foot(q, reach=2.5)), at(q, z)]), color); r = grow(q, .5); west = r[:, 0] < r[:, 0].mean(); s = (zw - ze) * .05; r = at(r, np.where(west, zw + .15 + s, ze + .15 - s))
    add(N, [[r[0], r[1], r[2]], [r[0], r[2], r[3]]], TILE); b = r - [0, 0, .3]; add(N, loft([b, r]), WOOD); add(N, [[b[2], b[1], b[0]], [b[3], b[2], b[0]]], WOOD)


def house(N, p, eave, h, color, roof, over=.45, hipk=0., win=True, storeys=1, chim=1, frame=FRAME, zf=None, seed=0, base=None, gablewin=True):
    """A house: walls, a gable or half-hip roof along the long side, windows, chimneys. eave and h are absolute eave and ridge heights."""
    rs = np.random.default_rng(seed); q = quadify(p); zf = foot(q) if zf is None else zf
    if np.linalg.norm(q[1] - q[0]) < np.linalg.norm(q[2] - q[1]): q = np.roll(q, -1, 0)
    prism(N, q, zf, eave, color, top=False); L, w = np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[1]); u, v = (q[1] - q[0]) / L, (q[2] - q[1]) / w; M0, M1 = (q[0] + q[3]) / 2, (q[1] + q[2]) / 2; k = hipk * w / 2; zk = h if k == 0 else eave + (h - eave) * (1 - hipk)
    sl = (h - eave) / (w / 2); e = eave - over * sl; Q = [q[0] - u * over - v * over, q[1] + u * over - v * over, q[2] + u * over + v * over, q[3] - u * over + v * over]; r0, r1 = [*(M0 + u * (k - over if k == 0 else k)), h], [*(M1 - u * (k - over if k == 0 else k)), h]
    if k == 0: f = [[[*Q[0], e], [*Q[1], e], r1], [[*Q[0], e], r1, r0], [[*Q[2], e], [*Q[3], e], r0], [[*Q[2], e], r0, r1]]
    else:                                                                # half-hip: the gable stops at zk
        g = lambda M, s, t: [*(M + u * s * over + v * t * (w / 2) * hipk), zk]; a0, a3, b1, b2 = g(M0, -1, -1), g(M0, -1, 1), g(M1, 1, -1), g(M1, 1, 1)
        f = [[[*Q[0], e], [*Q[1], e], b1], [[*Q[0], e], b1, r1], [[*Q[0], e], r1, r0], [[*Q[0], e], r0, a0], [[*Q[2], e], [*Q[3], e], a3], [[*Q[2], e], a3, r0], [[*Q[2], e], r0, r1], [[*Q[2], e], r1, b2], [a3, a0, r0], [b1, b2, r1]]
    add(N, f, roof); add(N, [t[::-1] for t in (np.array(f) - [0, 0, .12]).tolist()], WOOD); ridge(N, r0, r1, roof, .14)
    for M, s, n in ((M0, -1, -u), (M1, 1, u)):
        a, b = (q[3], q[0]) if s < 0 else (q[1], q[2]); T = [[*a, eave], [*b, eave], [*M, h - .06]] if k == 0 else None
        if T: add(N, [T], color)
        else: d = (b - a) / w; c0, c1 = [*(M - d * w / 2 * hipk), zk - .06], [*(M + d * w / 2 * hipk), zk - .06]; add(N, [[[*a, eave], [*b, eave], c1], [[*a, eave], c1, c0]], color)
        if gablewin and w > 5: panel(N, M, n, .75, eave + .5, eave + 1.5, frame, .05); panel(N, M, n, .5, eave + .6, eave + 1.4, DARK, .08)
    if win:
        H1 = (eave - zf - .7) / storeys
        for a, b, n in edges(q):
            m = int((np.linalg.norm(b - a) - 1) / 2.9)
            for s in range(storeys):
                z = zf + .7 + s * H1 + .3 * H1
                for i in range(m): c = a + (b - a) * (i + .5) / m; panel(N, c, n, 1.25, z - .12, z + .5 * H1 + .12, frame, .05); panel(N, c, n, .9, z, z + .5 * H1, DARK, .08); panel(N, c, n, .07, z, z + .5 * H1, frame, .1)
    for i in range(chim): t = rs.uniform(.25, .75); c = M0 + (M1 - M0) * t + v * rs.choice([-1, 1]) * w * .1; prism(N, rect(c, .7, .7, np.degrees(np.arctan2(u[1], u[0]))), h - .25 * (h - eave) - .4, h + .9, "#c9b8a0"); prism(N, rect(c, .95, .95, np.degrees(np.arctan2(u[1], u[0]))), h + .9, h + 1.05, roof)
    if base: prism(N, grow(q, .06), zf, zf + 1.7, base)
    return q, eave, h


def dormer(N, c, n, z, w=2.2, roof=TILE):
    n = np.asarray(n, float); t = np.array([-n[1], n[0]]); a, b = c - t * w / 2, c + t * w / 2; f = [[*(a + n * .7), z + .55], [*(b + n * .7), z + .55], [*(b - n * 1.4), z + 1.35], [*(a - n * 1.4), z + 1.35]]; add(N, [[f[0], f[1], f[2]], [f[0], f[2], f[3]]], roof); panel(N, c, n, w * .8, z - .1, z + .6, DARK, .3); add(N, [[f[2], f[1], f[0]], [f[3], f[2], f[0]]], WOOD)


def enclosure():
    N = "inner_wall"; yard = (4., 8.); top = {id(INNER[0]): (-2.6, -1.2, -.4), id(INNER[4]): (-1.2, -1.0, -.9, -.6, -.1, 0., .1), id(INNER[5]): (-1.2, -2.4)}
    for k in INNER:
        z = top.get(id(k), None)
        if z is None: z = np.interp(k[:, 1], [-30, -10, 5, 25], [1.5, 1.4, .8, .4])
        elif len(z) != len(k): z = np.interp(np.linspace(0, 1, len(k)), np.linspace(0, 1, len(z)), z)
        arches = k is wl["5822"] or k is wl["5798"]
        wall(N, k[:4] if k is wl["5798"] else k, z[:4] if k is wl["5798"] else z, STONE, 1.2, 0 if k is wl["5822"] else 4.6, .8, inner=yard)
        if k is wl["5798"]: wall(N, k[3:], z[3:], STONE, 1.2, inner=yard)
        for a, b, zz in (zip(k, k[1:], z) if arches else ()):
            if k is wl["5798"] and a[1] > -18: continue
            n = np.array([(b - a)[1], -(b - a)[0]]) / np.linalg.norm(b - a); n = n if n @ (a - yard) > 0 else -n; m = max(1, int(np.linalg.norm(b - a) / 4.4))
            for i in range(m): c = a + (b - a) * i / m + n * .6; g = float(ground(*(c + n * 1.6))); buttress(N, c, n, g - .8, -.3, STONE, .8, 1.4)
            for i in range(m): c = a + (b - a) * (i + .5) / m + n * .6; g = float(ground(*(c + n))); w = min(2.8, np.linalg.norm(b - a) / m - 1.1); panel(N, c, n, w + .5, g, zz - .75, "#b0785a", .04, .5, 7); panel(N, c, n, w, g, zz - 1.0, "#3d362f", .08, .5, 7)
    q = quadify(W("5779")); N = "east_bastion"; B = foot(q); prism(N, q, B, 2.3, WHITE); e = quadify(grow(q, .45)); e = np.roll(e, -1, 0) if np.linalg.norm(e[1] - e[0]) < np.linalg.norm(e[2] - e[1]) else e; m0, m1 = (e[0] + e[3]) / 2, (e[1] + e[2]) / 2
    r0, r1 = [*m0, 5.8], [*m1, 5.8]; f = [[[*e[0], 2.2], [*e[1], 2.2], r1], [[*e[0], 2.2], r1, r0], [[*e[2], 2.2], [*e[3], 2.2], r0], [[*e[2], 2.2], r0, r1]]; add(N, f, TILE); ridge(N, r0, r1); add(N, [[[*e[3], 2.2], [*e[0], 2.2], r0], [[*e[1], 2.2], [*e[2], 2.2], r1]], OCHRE); add(N, cap(e, 2.2, False), WOOD)
    a, b, n = max(edges(q), key=lambda s: s[2] @ [.85, -.5])
    for f in (.27, .73): c = a + (b - a) * f; g = float(ground(*(c + n))); panel(N, c, n, 4.0, g, -.65, FRAME, .04, .5, 8); panel(N, c, n, 3.5, g, -.95, DARK, .08, .5, 8); panel(N, c, n, .7, .5, 1.8, DARK)
    # covered stairway: a low roof on two walls that follow the slope (Q: pale shingles)
    N = "covered_stairway"; c, = dense(np.array([(3.4, 40.2), (1.4, 47.6), (-6.5, 55.4), (-15.0, 63.6)]), step=1.5); z = ground(*c.T); z = np.array([z[max(0, i - 2):i + 3].mean() for i in range(len(z))]); s = np.gradient(c, axis=0); s /= np.linalg.norm(s, axis=1)[:, None]; n = np.c_[s[:, 1], -s[:, 0]]; hw = 1.45
    for sd in (-1, 1):
        w0, eo = c + n * sd * hw, c + n * sd * (hw + .45); g = ground(*(w0 + n * sd * .4).T) - .8; g = np.minimum(np.minimum(g, np.r_[g[1:], g[-1]]), np.r_[g[0], g[:-1]])
        for i in range(len(c) - 1):
            A, Bb = (i, i + 1) if sd > 0 else (i + 1, i); P = lambda q, k, zz: [*q[k], zz]
            add(N, [[P(w0, A, g[A]), P(w0, Bb, g[Bb]), P(w0, Bb, z[Bb] + 1.9)], [P(w0, A, g[A]), P(w0, Bb, z[Bb] + 1.9), P(w0, A, z[A] + 1.9)]], WOOD); add(N, [[P(w0, Bb, g[Bb]), P(w0, A, g[A]), P(w0, Bb, z[Bb] + 1.9)], [P(w0, A, g[A]), P(w0, A, z[A] + 1.9), P(w0, Bb, z[Bb] + 1.9)]], WOOD)
            add(N, [[P(eo, A, z[A] + 1.65), P(eo, Bb, z[Bb] + 1.65), P(c, Bb, z[Bb] + 3.1)], [P(eo, A, z[A] + 1.65), P(c, Bb, z[Bb] + 3.1), P(c, A, z[A] + 3.1)]], SLATE)
    for k, sg in ((0, 1), (len(c) - 1, -1)): L_, R_ = c[k] - n[k] * hw, c[k] + n[k] * hw; f = [[[*L_, z[k] - 1], [*R_, z[k] - 1], [*R_, z[k] + 1.9]], [[*L_, z[k] - 1], [*R_, z[k] + 1.9], [*L_, z[k] + 1.9]], [[*L_, z[k] + 1.9], [*R_, z[k] + 1.9], [*c[k], z[k] + 3.0]]]; add(N, f + [t[::-1] for t in f], WOOD); panel(N, c[k] - s[k] * sg * .05, -s[k] * sg, 1.5, z[k] - .2, z[k] + 1.9, DARK)
    N = "middle_wall"; P = wl["5816"]; q = P[2] + (P[3] - P[2]) * .30; west = np.array([-1., .2])
    wall(N, [P[0], P[1], P[2]], (-6.4, -6.4, -6.3), WHITE, 1.4, 4.5, .55); wall(N, [P[2], q], (-6.2, -6.0), WHITE, 1.4, 4.5, .55); wall(N, [q, P[3] + (P[2] - P[3]) * .02], (-5.0, -2.2), WHITE, 1.4, 4.4, .55); niches(N, [P[2], q], (-6.2, -6.0), west); niches(N, [q, P[3]], (-5.0, -2.2), west)
    wall(N, wl["5824"], np.linspace(-3.6, -7.0, 4), WHITE, 1.4, 5, .55); niches(N, wl["5824"], np.linspace(-3.6, -7.0, 4), west)
    A = wl["5773"]; za = np.interp(A[:, 1], [14, 30, 50, 66], [-8.9, -7.4, -7.0, -7.2]); wall(N, A, za, STONE, 1.4, 5, .8); E = wl["5770"]; k = int(np.argmin(np.hypot(*(E - [30, -28]).T))) + 1; PLASTER, NICHE, COPING = "#d2c6ae", "#8f806b", "#a3917b"
    wall(N, E[:k], -7.1, PLASTER, 1.4, 5, .72, 1.7, TILE2, cap_h=.28); wall(N, E[k - 1:], -7.1, PLASTER, 1.4, 5, .78, 1.7, COPING, cap_h=.3)                 # brick coping in the south, bare rubble in the east
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E[:k], axis=0), axis=1))]; m = max(1, int(s[-1] / 5)); c0 = np.array(mid_poly.centroid.coords[0])           # blind arches between the southern buttresses
    for x in np.arange(1, m) / m * s[-1]:
        at_ = lambda v: np.array([np.interp(v, s, E[:k, 0]), np.interp(v, s, E[:k, 1])]); c, d = at_(x), at_(x + 1.6) - at_(x - 1.6); n = np.array([d[1], -d[0]]) / np.linalg.norm(d); n = n if n @ (c - c0) > 0 else -n; c = (at_(x + 1.6) + at_(x - 1.6)) / 2 + n * .8; g = float(ground(*(c + n)))
        panel(N, c, n, 3.5, g - .5, -7.75, PLASTER, .03, .5, 8); panel(N, c, n, 3.0, g - .5, -8.05, NICHE, .07, .5, 8)
    # the walled passage from the Lard Tower towards the south-west: loopholes above, an arch below (photo 2)
    p = np.array([(-41.4, -37.0), (-46.3, -39.8), (-58.3, -46.0)]); wall(N, p, (-7.6, -8.2, -10.4), WHITE, 1.2, cap_h=.3)
    for a, b, za, zb, fs in ((p[0], p[1], -7.6, -8.2, (.2, .5, .8)), (p[1], p[2], -8.2, -10.4, (.2, .5, .8))):
        d = (b - a) / np.linalg.norm(b - a)
        for sg in (-1, 1):
            n = np.array([d[1], -d[0]]) * sg
            for f in fs: panel(N, a + (b - a) * f + n * .6, n, .45, za + (zb - za) * f - 1.3, za + (zb - za) * f - .75, DARK, .05)
            if b is p[1]: c = (a + b) / 2 + n * .6; g = float(ground(*(c + n))); panel(N, c, n, 3.1, g - .5, g + 3.3, FRAME, .04, .5); panel(N, c, n, 2.6, g - .5, g + 3.0, DARK, .08, .5)
    N = "outer_wall"
    for k in ("5831", "5804", "5806", "5795", "5793"): p = wl[k]; d, = dense(p); wall(N, d, ground(*d.T) * .5 + STRT(*d.T) * .5 + 3.4, STONE, .9, 9, .7)
    # houses at the foot of the hill; the two on the square are measured (Q)
    N = "long_house"; q = quadify(W("5776")); g = foot(q); house(N, W("5776"), -13.3, -8.9, "#e6d6be", TILE, hipk=.8, chim=2, seed=3)
    N = "lower_houses"; q = quadify([(-25.3, 73.2), (-13.1, 70.4), (-14.6, 63.6), (-27.2, 66.0)]); house(N, q, -11.3, -6.4, OCHRE2, TILE, hipk=.5, storeys=2, chim=1, seed=5)
    a, b, n = max(edges(q), key=lambda s: s[2][1]); c = a + (b - a) * .72; panel(N, c, n, 2.5, -18.3, -14.9, FRAME, .11, .4); panel(N, c, n, 1.9, -18.3, -15.2, DARK, .14, .4)
    # the corner house: two wings and a curved gable on the cut corner
    P1 = [(-28.3, 60.2), (-26.0, 70.8), (-35.4, 73.2), (-38.2, 62.4)]; P2 = [(-47.2, 47.2), (-37.8, 44.7), (-32.4, 65.6), (-41.6, 69.4)]
    for i, p in enumerate((P1, P2)):
        q, ev, h = house(N, p, -12.0, -8.0, PINK, TILE, win=False, chim=1, seed=i, gablewin=False, base=None)
        for a, b, n in edges(q):
            if n @ np.array([-.7, .7]) < .2: continue
            L = np.linalg.norm(b - a); m = int(L / 2.9); z = -18.4 if i == 0 else None
            for j in range(m): c = a + (b - a) * (j + .5) / m; panel(N, c, n, 1.75, -16.3, -13.0, "#efe6d2", .05); panel(N, c, n, 1.25, -16.1, -13.2, BLUE, .08); panel(N, c, n, 1.0, -15.95, -13.35, DARK, .1); panel(N, c, n, .08, -15.95, -13.35, BLUE, .12); panel(N, c, n, 1.0, -14.5, -14.4, BLUE, .12)
            Z0 = foot([a, b, b + n, a + n]); pr = ccw([a - n * .2, b - n * .2, b + n * .12, a + n * .12]); prism(N, pr, Z0, -16.7, BLUE); prism(N, ccw([a - n * .2, b - n * .2, b + n * .2, a + n * .2]), -12.6, -12.25, "#efe6d2")
        u = (q[1] - q[0]) / np.linalg.norm(q[1] - q[0]); v = np.array([-u[1], u[0]]); v = v if v @ np.array([-.7, .7]) > 0 else -v; w = np.linalg.norm(q[2] - q[1]); M0, M1 = (q[0] + q[3]) / 2, (q[1] + q[2]) / 2
        for f in ((.35, .7) if i == 0 else (.18, .38, .58, .76)): dormer(N, M0 + (M1 - M0) * f + v * w * .28, v, -10.4)
    a, b = np.array([-41.4, 69.6]), np.array([-35.2, 73.4]); n = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a); t = (b - a) / np.linalg.norm(b - a); c = (a + b) / 2 + n * .3; w = np.linalg.norm(b - a) / 2
    prof = [(-w, -19.2), (w, -19.2), (w, -11.9), (w * .82, -11.6), (w * .62, -9.9), (w * .40, -8.6), (w * .38, -7.6), (w * .2, -6.9), (-w * .2, -6.9), (-w * .38, -7.6), (-w * .40, -8.6), (-w * .62, -9.9), (-w * .82, -11.6), (-w, -11.9)]; g2 = shapely.Polygon(prof)
    for s, off, up in ((1, .25, True), (-1, -.35, False)):
        for tr in shapely.constrained_delaunay_triangles(g2).geoms: k = np.array(tr.exterior.coords)[:3]; P3 = np.array([[*(c + n * off + t * x), z] for x, z in k]); nr = np.cross(P3[1] - P3[0], P3[2] - P3[0])[:2] @ n; add(N, [P3 if (nr > 0) == up else P3[::-1]], PINK)
    for (x0, z0), (x1, z1) in zip(prof, prof[1:] + prof[:1]): F = [[*(c + n * o + t * x), z] for x, z, o in ((x0, z0, .25), (x1, z1, .25), (x1, z1, -.35), (x0, z0, -.35))]; add(N, [[F[0], F[2], F[1]], [F[0], F[3], F[2]]], "#efe6d2"); add(N, [[F[0], F[1], F[2]], [F[0], F[2], F[3]]], "#efe6d2")
    d = c + n * .25; panel(N, d, n, 3.0, -16.4, -12.6, "#efe6d2", .05, .5); panel(N, d, n, 2.4, -16.2, -12.8, BLUE, .08, .5); panel(N, d, n, 2.0, -16.0, -13.0, DARK, .1, .5); panel(N, d, n, .1, -16, -13, BLUE, .12); panel(N, d, n, 1.1, -10.9, -9.7, BLUE, .08); panel(N, d, n, .8, -10.75, -9.85, DARK, .1); panel(N, d, n, 2 * w, -19.0, -16.7, BLUE, .06); panel(N, d, n, 2 * w + .3, -12.3, -12.0, "#efe6d2", .1)


DONE = {"5776", "5774", "5775", "5811", "5812", "5813", "5817", "5820", "5782", "5800", "5827", "0832", "5810", "5779", "5778"}
BLOCK = [Polygon(ccw(W(k))) for k in WAYS if "building" in WAYS[k]["tags"]]


def wings(g, depth=0):
    """Cut an L-shaped or courtyard footprint at its inner corners, until each piece is nearly a rectangle."""
    from shapely.ops import split
    g = big(Polygon(g.exterior).simplify(.5)); f = lambda a: a.area / a.minimum_rotated_rectangle.area
    if f(g) > .84 or depth > 4: return [g]
    c = np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]; best = None
    for i in range(len(c)):
        a, b, d = c[i - 1], c[i], c[(i + 1) % len(c)]; u, v = b - a, d - b
        if u[0] * v[1] - u[1] * v[0] > -.05 * np.linalg.norm(u) * np.linalg.norm(v): continue
        for s in (u, -v):
            s = s / np.linalg.norm(s); hit = [q for q in getattr(LineString([b + s * .05, b + s * 300]).intersection(g), "geoms", [LineString([b + s * .05, b + s * 300]).intersection(g)]) if q.length > .5]
            if not hit: continue
            q = min(hit, key=lambda q: q.distance(shapely.Point(b))); e = max((np.array(x) for x in q.coords), key=lambda x: np.linalg.norm(x - b)); ps = [p for p in split(g, LineString([b - s * .02, e + s * .02])).geoms if p.area > 4]
            if len(ps) > 1: k = sum(p.minimum_rotated_rectangle.area for p in ps); best = (k, ps) if best is None or k < best[0] else best
    return [g] if best is None else [w for p in best[1] for w in wings(p, depth + 1)]


def village():
    """Every OSM building around the church: one storey, a gable or a half-hip, a size and a colour that depend on its position. Heights are assumed."""
    cols = [CTX, "#efe6d2", "#dcb25e", "#cfd8d6", "#d9a08a", "#e8b06a"]; seen = [Polygon(ccw(W(k))) for k in DONE]; tree = shapely.STRtree(seen); n = 0
    for p in WIDE["buildings"]:
        g = Polygon(p).buffer(0); r = np.hypot(*g.centroid.coords[0])
        if g.area < 14 or g.geom_type != "Polygon" or r > 1300: continue
        if any(seen[i].intersection(g).area > .3 * g.area for i in tree.query(g)): continue
        s0 = int(abs(g.centroid.x * 13 + g.centroid.y * 7)) % 997; pick = np.random.default_rng(s0); wc, rc, lift = cols[pick.choice(6, p=[.25, .25, .16, .1, .12, .12])], TILE if pick.random() < .55 else TILE2, pick.uniform(0, .7); zg = float(ground(*g.centroid.coords[0])); n += 1
        for j, g in enumerate(wings(g)): one(g, s0 + j, wc, rc, lift, zg, r)
    print("village houses", n)


def one(g, s, wc, rc, lift, zg, r):
        p = list(g.exterior.coords); rs = np.random.default_rng(s); q = quadify(p); w = min(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[1])); small = g.area < 40; ev = zg + (2.4 if small else 3.6 + lift); h = ev + min(w * .5 * rs.uniform(.9, 1.1), 6.5)
        house("context" if r < 100 else "village", p, ev, h, wc, rc, hipk=rs.choice([0, 0, .4, .5]), win=r < 300 and not small, chim=int(not small and r < 700), gablewin=r < 300, seed=s, over=.35)


def terrain():
    roads = unary_union([LineString(w["pts"]).buffer(2.6 if w["tags"]["highway"] in ("residential", "secondary", "tertiary", "unclassified") else .5) for w in WAYS.values() if "highway" in w["tags"]]); wide = unary_union([LineString(p).buffer({"secondary": 3.2, "tertiary": 3, "residential": 2.5, "unclassified": 2.5}.get(k, 1.0)) for k, p in WIDE["roads"]])
    G, RD = np.array(col(GRASS)[:3]), np.array(col(PATH)[:3])
    def mesh(name, X, Y, rd, forest=None):
        Z = ground(X.ravel(), Y.ravel()).reshape(X.shape); f = np.clip(1 - shapely.distance(shapely.points(X, Y), rd) / 1.2, 0, 1)[..., None]; K = G * (1 - f) + RD * f
        if forest is not None: K = np.where(shapely.contains_xy(forest, X, Y)[..., None], np.array(col("#4f6b35")[:3]), K); v = shapely.contains_xy(vine, X, Y)[..., None]; K = np.where(v, np.array(col("#96994f")[:3]), K)
        P = np.dstack([X, Y, Z]); q = lambda A: np.concatenate([np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([A[:-1, :-1], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 3, 3)]); t, c = q(P), q(K); w = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); d = w[:, 2] < 0; t[d], c[d] = t[d][:, ::-1], c[d][:, ::-1]; ok = np.linalg.norm(w, axis=1) > 1e-3; parts[name] = [(t[ok], c[ok])]
    s, R = 1.3, 104.; g = np.arange(-108, 108.1, s); X, Y = np.meshgrid(g, g); r = np.hypot(X, Y); k = np.where(r > R, R / np.maximum(r, 1), 1.); mesh("ground", X * k, Y * k, roads)
    for poly, inner, hi in ((mid_poly, mid_in, None), (hull_in.buffer(.5), yard_in, None)):   # a clean strip of grass up to the wall: the grid alone ends in a sawtooth there
        r0, r1 = (np.array(big(poly.buffer(-d)).exterior.segmentize(1.0).coords) for d in (.45, 1.25)); r2 = np.array(big(poly.buffer(-3.2)).exterior.segmentize(1.0).coords)
        near = lambda P, Q: Q[cKDTree(Q).query(P)[1]]; b = near(r0, r1); c = near(r0, r2); zc = ground(*c.T); inn = near(r0, np.array(big(inner.buffer(-.05)).exterior.segmentize(.5).coords)); zi = ground(*inn.T); A, C_ = np.c_[r0, zi + .03], np.c_[c, zc + .03]; M = np.c_[inn, zi + .05]
        for U, V_ in ((A, M), (M, C_)):
            t = np.concatenate([np.stack([U[:-1], U[1:], V_[1:]], 1), np.stack([U[:-1], V_[1:], V_[:-1]], 1)]); w = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); d = w[:, 2] < 0; t[d] = t[d][:, ::-1]; t = t[np.linalg.norm(w, axis=1) > 1e-3]; f = np.clip(1 - shapely.distance(shapely.points(t[..., 0], t[..., 1]), roads) / 1.2, 0, 1)[..., None]; parts["ground"].append((t, G * (1 - f) + RD * f))
    A, Rr = np.meshgrid(ANG, RINGS); vine = unary_union([Polygon(p).buffer(0) for p in WIDE["vineyard"]]); mesh("landscape", Rr * np.cos(A), Rr * np.sin(A), shapely.Point(9e4, 0), FOREST)
    from shapely.geometry import Point
    for kind, p in WIDE["roads"]:                                         # ribbons on the coarse mesh
        l = LineString(p).difference(Point(0, 0).buffer(101)); w = {"secondary": 3.0, "tertiary": 2.8, "residential": 2.3, "unclassified": 2.3}.get(kind, 1.1)
        for g in getattr(l, "geoms", [l]):
            if g.length < 3: continue
            c, = dense(np.array(g.coords), step=5.); c = c[np.hypot(*c.T) < 1600]
            if len(c) < 2: continue
            s = np.gradient(c, axis=0); s /= np.maximum(np.linalg.norm(s, axis=1), 1e-6)[:, None]; n = np.c_[s[:, 1], -s[:, 0]] * w; lift = .15 + .0009 * np.hypot(*c.T); L, R_ = np.c_[c - n, ground(*(c - n).T) + lift], np.c_[c + n, ground(*(c + n).T) + lift]
            t = np.concatenate([np.stack([L[:-1], R_[:-1], R_[1:]], 1), np.stack([L[:-1], R_[1:], L[1:]], 1)]); d = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2] < 0; t[d] = t[d][:, ::-1]; parts.setdefault("roads", []).append((t, np.broadcast_to(RD, (len(t), 3, 3)).copy()))

FOREST = unary_union([Polygon(p).buffer(0) for p in WIDE["forest"]])


def trees():
    """[x, y, z, height, kind] kind 0 broadleaf, 1 conifer. The first ones are seen in the photos; the rest are scattered in gardens and in the OSM woods."""
    rs = np.random.default_rng(7); T = []; allb = unary_union([Polygon(p).buffer(1.5) for p in WIDE["buildings"] if len(p) > 3] + [b.buffer(1.5) for b in BLOCK]); rd = unary_union([LineString(p).buffer(4) for k, p in WIDE["roads"]] + [LineString(wl[k]).buffer(2) for k in ("5816", "5824", "5773", "5770", "5831", "5804", "5806", "5795", "5793")] + [LineString(k).buffer(1.8) for k in INNER])
    for x, y, h, k in ((8.5, 24, 17, 0), (5, 29.5, 10.5, 1), (12.5, 20.5, 13, 0), (-17.5, 24.5, 9, 0), (27, 47, 17, 1), (6.5, 52, 7, 1), (31, 36, 5, 0), (35, 24, 4.5, 0), (-28, 28, 4, 0), (-41, 26, 9, 0), (-44, 8, 8, 0), (-46, -4, 7, 0), (-43, -24, 8, 0), (-38, 34, 7, 0), (3, 74, 13, 1), (7, 76, 14, 1), (22, 68, 10, 0), (-6, 98, 13, 0), (-30, 92, 6, 0), (-44, 90, 6, 0), (20, -30, 4, 0), (30, -18, 3.5, 0), (36, 8, 4, 0), (-6, -38, 4, 0), (-20, -34, 5, 0), (-28, -44, 5, 0)): T.append((x, y, h, k))
    r = 105 * (640 / 105) ** rs.random(5200) ** .8; a = rs.random(5200) * 2 * np.pi; X, Y = r * np.cos(a), r * np.sin(a); bad = shapely.intersects_xy(allb, X, Y) | shapely.intersects_xy(rd, X, Y) | shapely.intersects_xy(FOREST, X, Y); dens = np.sin(X * .021 + 2) * np.sin(Y * .027) > -.1
    for x, y in zip(X[~bad & dens][:900], Y[~bad & dens][:900]): T.append((x, y, rs.uniform(4, 10), int(rs.random() < .15)))
    x0, y0, x1, y1 = FOREST.bounds; X, Y = rs.uniform(max(x0, -1600), min(x1, 1600), 30000), rs.uniform(max(y0, -1600), min(y1, 1600), 30000); k = shapely.contains_xy(FOREST, X, Y) & (np.hypot(X, Y) < 1600)
    for x, y in zip(X[k][:5200], Y[k][:5200]): T.append((x, y, rs.uniform(11, 18), int(rs.random() < .12)))
    T = np.array(T); z = ground(T[:, 0], T[:, 1]); json.dump([[round(float(x), 1), round(float(y), 1), round(float(q), 1), round(float(h), 1), int(k)] for (x, y, h, k), q in zip(T, z)], open(H + "/site/trees-2.json", "w"), separators=(",", ":")); print("trees", len(T))


def floating():
    """Gaps between the terrain and the lowest surface, on a 0.5 m grid, for each part alone: a ring wall must not hide a tower that hangs inside it.
    Overhangs up to 1.9 m (the corner of an eave) beside a supported cell are allowed; the hollow inside the grounded walls of the same part counts as supported."""
    from scipy.ndimage import distance_transform_edt, binary_fill_holes
    s = .5; X, Y = np.meshgrid(np.arange(440) * s - 110 + s / 2, np.arange(440) * s - 110 + s / 2, indexing="ij"); G = ground(X, Y); out = {}
    for k in parts:
        if k in ("ground", "landscape", "roads", "village"): continue
        lo = np.full((440, 440), 99.)
        for t, _ in parts[k]:
            for f in t:
                m = int(np.ceil(np.linalg.norm(f - np.roll(f, 1, 0), axis=1).max() / .45)) + 1; i, j = np.mgrid[0:m + 1, 0:m + 1]; o = i + j <= m; u, v = i[o] / m, j[o] / m; p = f[0] + u[:, None] * (f[1] - f[0]) + v[:, None] * (f[2] - f[0]); c = ((p[:, :2] + 110) / s).astype(int); ok = ((c >= 0) & (c < 440)).all(1); np.minimum.at(lo, (c[ok, 0], c[ok, 1]), p[ok, 2])
        hit = lo < 90; sup = binary_fill_holes(hit & (lo - G < .05)); bad = hit & ~sup & (distance_transform_edt(~sup) * s > 1.9)
        if bad.any(): w = np.argmax(np.where(bad, lo - G, -9)); out[k] = (int(bad.sum()), "worst %.1f m at (%.0f, %.0f)" % ((lo - G).flat[w], X.flat[w], Y.flat[w]))
    return out


church(); towers(); enclosure(); village(); terrain(); trees()
sc = trimesh.Scene(); n = 0
for name, ps in parts.items():
    v = np.concatenate([t.reshape(-1, 3) for t, _ in ps]); c = np.concatenate([np.tile(col(h), (len(t) * 3, 1)) if isinstance(h, str) else np.c_[h.reshape(-1, 3), np.full(len(h) * 3, 255 - 20 * 6)] for t, h in ps]).astype(np.uint8)
    if name == "context": c[:, 3] = np.concatenate([np.full(len(t) * 3, 255 - 20 * (8 if h in (TILE, TILE2) else 7)) for t, h in ps])   # the drawn page fades these
    v = np.c_[v[:, 0], v[:, 2], -v[:, 1]].astype(np.float32)
    raw = np.c_[np.round(v, 3).view(np.uint32).reshape(-1, 3), c.view(np.uint32).reshape(-1, 1)]; _, i, inv = np.unique(raw, axis=0, return_index=True, return_inverse=True)
    m = trimesh.Trimesh(v[i], inv.reshape(-1, 3), vertex_colors=c[i], process=False); n += len(m.faces); sc.add_geometry(m, node_name=name, geom_name=name); print("%-18s %6d triangles" % (name, len(m.faces)))
sc.export(H + "/site/biertan-2.glb"); print(n, os.path.getsize(H + "/site/biertan-2.glb"))
if __name__ == "__main__": print("in the air:", floating() or "nothing")
