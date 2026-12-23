"""Shared helpers for the monument models: shapes, roofs, openings, houses, the floating test and the GLB writer.
A monument script imports them with `from kit import *`, sets `kit.ground` to its own terrain function, fills `parts` and calls `export`.
They come from experiments/biertan/build2.py. That script must keep the bytes of biertan-2.glb after a change here."""
import json, os
import numpy as np, shapely, trimesh
from shapely import Polygon, LineString, Point, MultiPolygon
from shapely.ops import unary_union


def ground(x, y): raise RuntimeError("set kit.ground first")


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


LIGHTWOOD, SLATE, OCHRE2, PINK, BLUE = "#c49a6c", "#b3b0aa", "#e8b06a", "#e9c0a4", "#3f86ad"


big = lambda g: max(getattr(g, "geoms", [g]), key=lambda a: a.area)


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


def quoins(N, p, z0, z1, color=FRAME):
    for a, b, n in edges(p):
        t = (b - a) / np.linalg.norm(b - a)
        for i, z in enumerate(np.arange(z0, z1 - .4, .55)): w = .55 if i % 2 else .3; panel(N, a + t * w / 2, n, w, z, z + .42, color, .03); panel(N, b - t * (.85 - w) / 2, n, .85 - w, z, z + .42, color, .03)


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


def export(path):
    sc = trimesh.Scene(); n = 0
    for name, ps in parts.items():
        v = np.concatenate([t.reshape(-1, 3) for t, _ in ps]); c = np.concatenate([np.tile(col(h), (len(t) * 3, 1)) if isinstance(h, str) else np.c_[h.reshape(-1, 3), np.full(len(h) * 3, 255 - 20 * 6)] for t, h in ps]).astype(np.uint8)
        if name == "context": c[:, 3] = np.concatenate([np.full(len(t) * 3, 255 - 20 * (8 if h in (TILE, TILE2) else 7)) for t, h in ps])   # the drawn page fades these
        v = np.c_[v[:, 0], v[:, 2], -v[:, 1]].astype(np.float32)
        raw = np.c_[np.round(v, 3).view(np.uint32).reshape(-1, 3), c.view(np.uint32).reshape(-1, 1)]; _, i, inv = np.unique(raw, axis=0, return_index=True, return_inverse=True)
        m = trimesh.Trimesh(v[i], inv.reshape(-1, 3), vertex_colors=c[i], process=False); n += len(m.faces); sc.add_geometry(m, node_name=name, geom_name=name); print("%-18s %6d triangles" % (name, len(m.faces)))
    sc.export(path); print(n, os.path.getsize(path))
