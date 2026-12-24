"""Tâmpa, Brașov: the BRAȘOV sign, the Panoramic restaurant with the cable-car station and the mast. build.py -> parts (kit). Metres, x east, y north from (500, -760) of the
Brașov town scene; z = 0 is the ground in front of the terrace, 345 m above the origin of the town scene.
Plan: OSM and the orthophoto of MApN (CC BY 4.0). Heights: proportions in photos, scale from the 13 m circle of the mast (OSM) and the lean of the mast on the orthophoto (22 m at 0.33 per metre = 66 m).
M = measured, E = read by eye, A = assumed. The architect's renders are a proposal: only the shape of the station roof was compared with them."""
import json, os, sys, numpy as np, shapely
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + "/../monument_kit", HERE + "/../../pipeline"]
import kit
from kit import *
from pipeline.landmarks import _letter_shapes, _chamfer_ring, slab
O = np.array([500., -760.]); DATUM = 345.; T = np.load(HERE + "/terrain.npz"); P0 = np.array([625.78, -697.04]) - O; U = np.array([.7765, .6302]); V = np.array([.6302, -.7765])        # u along the front from SW to NE, v into the building (OSM)
WALL, ROOF, METAL, RED, STEEL, GLASS, WARM, CONC = "#e8e5dd", "#7b7a77", "#666c72", "#c42a20", "#eceae4", "#33414a", "#dba550", "#cfcbc2"
KIND.update({WALL: 13, METAL: 9})
W = lambda u, v: P0 + np.multiply.outer(np.asarray(u, float), U) + np.multiply.outer(np.asarray(v, float), V)
UV = lambda x, y: ((np.asarray(x) - P0[0]) * U[0] + (np.asarray(y) - P0[1]) * U[1], (np.asarray(x) - P0[0]) * V[0] + (np.asarray(y) - P0[1]) * V[1])


def town(x, y):
    g = (np.asarray(x, float) + O[0] - T["x0"]) / T["cell"], (np.asarray(y, float) + O[1] - T["y0"]) / T["cell"]; h = T["h"].astype(float); i = np.clip(np.floor(g[0]).astype(int), 0, h.shape[1] - 2); j = np.clip(np.floor(g[1]).astype(int), 0, h.shape[0] - 2); fx, fy = g[0] - i, g[1] - j
    a, b, c, d = h[j, i], h[j, i + 1], h[j + 1, i + 1], h[j + 1, i]; return np.where(fx + fy <= 1, a + fx * (b - a) + fy * (d - a), c + (1 - fx) * (d - c) + (1 - fy) * (b - c)) - DATUM


def ground(x, y):
    """Terrain; on the entrance side it is cut to the level that the photos show: 3 m at the station, -1.5 m at the far end of the terrace (E)."""
    x, y = np.asarray(x, float), np.asarray(y, float); t = town(x, y); u, v = UV(x, y); top = np.interp(u, [-14, -3, 12, 30], [3.7, 3.2, .3, -1.5]); d = np.hypot(np.maximum(np.maximum(-16 - u, u - 40), 0), np.maximum(np.maximum(2 - v, v - 37), 0)); f = np.clip(d / 14, 0, 1); r = np.minimum(t, top) * (1 - f) + t * f; return r if r.shape else float(r)


kit.ground = ground


def box(N, u0, u1, v0, v1, z0, z1, c, top=True):
    q = ccw(W([u0, u1, u1, u0], [v0, v0, v1, v1])); prism(N, q, foot(q, 1.) if z0 is None else z0, z1, c, top=top)
    if z0 is not None: add(N, cap(q, z0, False), c)


def bar(N, a, b, w, c):
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); s = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); s /= np.linalg.norm(s); t = np.cross(d, s); o = [(s * i + t * j) * w / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    add(N, [x for i in range(4) for j in ((i + 1) % 4,) for x in ([a + o[i], a + o[j], b + o[j]], [a + o[i], b + o[j], b + o[i]])], c)


def band(face, a0, a1, z0, z1, at_, step=1.65):
    """A row of windows with mullions. face: 'nw', 'ne', 'se'."""
    n = {"nw": -V, "ne": U, "se": V}[face]; P = (lambda s: W(s, at_)) if face != "ne" else (lambda s: W(at_, s)); m = max(1, round((a1 - a0) / step)); c = P((a0 + a1) / 2); panel("panoramic", c, n, a1 - a0, z0, z1, GLASS, .02)
    for i in range(m):
        s = a0 + (a1 - a0) * (i + .5) / m; panel("panoramic", P(s), n, (a1 - a0) / m * .8, z0 + .15, z0 + (z1 - z0) * (.5 if i % 3 else .8), WARM if i % 2 else "#8b6a3c", .05)
    for i in range(m + 1): panel("panoramic", P(a0 + (a1 - a0) * i / m), n, .13, z0, z1, FRAME, .12)


ROWS = {"r": "###/#../#../#../#..", "e": "###/#.#/###/#../###", "s": "###/#../###/..#/###", "t": "#../###/#../#../###", "a": "###/..#/###/#.#/###", "u": "#.#/#.#/#.#/#.#/###", "n": "###/#.#/#.#/#.#/#.#"}
def shapes(ch, w, t):
    k = 1.25 * t; B = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]
    if ch == "P": return [B(0, t, 0, 1), _chamfer_ring(0, w, .42, 1, t, .9 * t)]
    if ch == "N": return [B(0, t, 0, 1), B(w - t, w, 0, 1), [(0, 1), (w - k, 0), (w, 0), (k, 1)]]
    if ch == "M": return [B(0, t, 0, 1), B(w - t, w, 0, 1), [(0, 1), (w / 2 - k / 2, .25), (w / 2 + k / 2, .25), (k, 1)], [(w, 1), (w - k, 1), (w / 2 - k / 2, .25), (w / 2 + k / 2, .25)]]
    if ch == "I": return [B(0, t, 0, 1)]
    if ch == "C": g = _chamfer_ring(0, w, 0, 1, t, .3 * w); return [g.difference(shapely.box(w * .55, .3, w * 2, .7))]
    if ch == "Ș":      # S with a detached comma below: 0.04 h under the letter, 0.18 h high
        c = w / 2; return _letter_shapes("S", w, t) + [[(c - .45 * t, -.04), (c + .45 * t, -.04), (c + .45 * t, -.13), (c - .35 * t, -.22), (c - .75 * t, -.22), (c - .1 * t, -.13), (c - .45 * t, -.13)]]
    return _letter_shapes(ch, w, t)


def text(N, s, start, along, n, h, w, gap, t, depth, color, z, side=None, slope=0.):
    """Letters: the first one at `start`, the reader's right is `along`; n points to the reader."""
    x = 0.; a = -np.asarray(along); fix = 1 if np.cross([*a, 0], [*n, 0])[2] > 0 else -1; assert fix > 0
    for ch in s:
        ww = t if ch == "I" else w * (1.15 if ch == "M" else 1.)
        for p in shapes(ch, ww / h, t / h):
            p = Polygon(p) if not isinstance(p, Polygon) else p; f = lambda r: [(-(x + q[0] * h), q[1] * h) for q in r.coords]
            for (d0, d1, c) in (((0, depth, color),) if side is None else ((0, depth, side), (depth, depth + .05, color))):
                m = slab(Polygon(f(p.exterior), [f(r) for r in p.interiors]), d0, d1); xy = start + m[..., :1] * a + m[..., 1:2] * n; add(N, np.concatenate([xy, z + m[..., 2:] - slope * m[..., :1]], -1), c)
        x += ww + gap
    return x - gap


def panoramic():
    N = "panoramic"
    # body: main floor z = 4 (M: photos), roof 8.6, edge 9.0
    box(N, 4.5, 35.3, .4, 20.6, 3., 8.6, WALL, False); box(N, 4.5, 35.5, 3., 20.6, None, 3., WALL, False); q = ccw(W([-1.5, 35.4, 35.4, -1.5], [.2, .2, 20.8, 20.8])); add(N, cap(q, 8.62), ROOF)
    for z0, z1 in ((3., 4.9), (7.3, 9.05)): box(N, 4.5, 35.7, 0, .5, z0, z1, WALL); box(N, 35.1, 35.7, 0, 20.8, z0, z1, WALL)
    box(N, 9.5, 35.7, 20.3, 20.8, 7.3, 9.05, WALL); band("nw", 4.6, 35.2, 4.9, 7.3, .4); band("ne", .4, 20.4, 4.9, 7.3, 35.3); band("se", 10., 34.8, 4.4, 7.3, 20.6, 2.4)
    # lower gallery on brackets, stone base below (M: C1, C8)
    box(N, 4.5, 35.7, 1.8, 3., None, -.3, STONE); box("gallery", 4.5, 35.7, -1.2, 3., -.6, -.1, WALL); band("nw", 7., 35., .1, 2.7, 3., 2.6)
    for z0, z1 in ((-.1, .35), (.55, 1.05)): box("gallery", 5.5, 35.7, -1.2, -.95, z0, z1, WALL)
    box("gallery", 5.5, 35.7, -1.25, -.9, 1.05, 1.13, WOOD)
    for u in np.linspace(7.2, 34.8, 6):
        a = np.array([[-.55, 2.1], [0, 1.9], [0, 4.4], [-.2, 4.4]]); m = slab(Polygon(a), -.35, .35); add(N, np.concatenate([W(u + m[..., 1], m[..., 0]), m[..., 2:]], -1), WALL)                          # tapered bracket
        box(N, u - .42, u + .42, -.9, .1, None, -.6, WALL); box("gallery", u - .3, u + .3, -1.45, -1.2, -.9, .8, WALL)
    box(N, 34.6, 35.7, -.2, 3., None, 3., WALL); box(N, 31, 35.7, 3., 20.6, None, 3.2, WALL)
    # corner tower (E: 6.5 m wide; it ends just below the roof edge)
    box(N, -2., 4.7, -.8, 7., None, 8.9, WALL); n = -V
    for s, z in ((1.2, 1.2), (3.3, 5.6)): panel(N, W(s, -.8), n, .9, z, z + 2, DARK, .05)
    for v, z in ((1., 1.2), (3.6, 1.2), (3.6, 5.)): panel(N, W(-2., v), -U, .6, z, z + 1.9, DARK, .05)
    for z in (3.7, 6.5): box(N, -2.06, 4.76, -.86, 7., z, z + .06, CONC)
    # technical block at the mast (E: 12.6), terrace on the entrance side, outer wall, stair
    box(N, -1.5, 9.6, 6., 21., None, 12.4, WALL, False); add(N, cap(ccw(W([-1.5, 9.6, 9.6, -1.5], [6, 6, 21, 21])), 12.05), ROOF)
    for a in ((-1.5, 9.6, 6., 6.3), (-1.5, 9.6, 20.7, 21.), (-1.5, -1.2, 6., 21.), (9.3, 9.6, 6., 21.)): box(N, *a, 11.9, 12.7, WALL)
    for u in (.6, 3., 5.4, 7.8): panel(N, W(u, 21.), V, .9, 9.4, 10.5, DARK, .05); panel(N, W(u, 21.), V, 1.5, 4.9, 7.1, WARM if u < 6 else DARK, .05)
    for v in (9., 13., 17.): panel(N, W(9.6, v), U, .9, 9.6, 10.7, DARK, .05)
    box(N, -1.5, 31., 20.8, 28., None, 4., WALL); add(N, cap(ccw(W([-1.4, 30.9, 30.9, -1.4], [20.9, 20.9, 27.9, 27.9])), 4.02), "#a08d74")
    for a in ((-1.5, 24.6, 27.7, 28.), (26.8, 31., 27.7, 28.), (-1.5, -1.2, 21., 28.), (30.7, 31., 21., 28.)): box(N, *a, 4., 5.1, WALL)
    for u in (10.6, 13., 19.): panel(N, W(u, 28.), V, 1.7, 1., 3., DARK, .05); panel(N, W(u, 28.), V, .1, 1., 3., FRAME, .08)
    for i in range(15): box("stair", 25. + i * .42 - 6.3, 25.45 + i * .42 - 6.3, 28., 29.5, None, 4. - (14 - i) * .33, CONC)
    box("stair", 24.6, 26.8, 28., 29.5, None, 4., CONC); [bar("stair", [*W(18.7 + i * 2.1, 29.45), .5 + i * 1.65 - 1.2], [*W(18.7 + i * 2.1, 29.45), .5 + i * 1.65], .07, STEEL) for i in range(4)]; bar("stair", [*W(18.7, 29.45), .5], [*W(25, 29.45), 5.45], .08, STEEL)
    # plant on the roof (C2: E)
    rs = np.random.default_rng(3)
    for u, v, a, b, h in ((14, 6, 3, 2.2, 1.5), (18.5, 9, 4.5, 2, 1.8), (24, 7.5, 2.4, 2.4, 1.3), (29, 11, 3.4, 2, 1.6), (15, 14, 2.4, 3.2, 2.), (21, 15, 5, 1.6, 1.4), (28, 16.5, 2.4, 2.4, 1.2), (32, 6, 1.6, 2.6, 1.1)): box(N, u, u + a, v, v + b, 8.5, 8.6 + h, "#c9ccca")
    for u in (13., 26.): box(N, u, u + 8, 12.2, 12.8, 9., 9.5, "#b7bbbb"); box(N, u, u + .3, 12.2, 12.8, 8.5, 9., "#b7bbbb"); box(N, u + 7.7, u + 8, 12.2, 12.8, 8.5, 9., "#b7bbbb")
    # letters on the roof edge (M: 14 m by 2.4 m; white faces, red sides) and on the wall
    text("letters", "PANORAMIC", W(33.6, .75), -U, -V, 2.4, 1.33, .28, .36, .45, "#f3f0ea", 9.35, RED); box("letters", 19.2, 33.8, .5, .7, 8.9, 9.4, "#8a8f93")
    for i in range(8): bar("letters", [*W(33.4 - i * 2, .75), 11.], [*W(33.4 - i * 2, 2.6), 8.6], .08, "#8a8f93")
    x = 16.8
    for ch in "restaurant":
        for j, r in enumerate(ROWS[ch].split("/")):
            for i, c in enumerate(r):
                if c == "#": box("letters", x - (i + 1) * .26, x - i * .26, -.16, .05, 8.55 - (j + 1) * .2, 8.55 - j * .2, RED)
        x -= 1.04


def ring_rail(N, c, r, z):
    p = ngon(c, r, 28, 0); [bar(N, [*a, z + .15], [*a, z + 1.1], .06, RED) for a in p]
    for h in (.62, 1.1): [bar(N, [*a, z + h], [*b, z + h], .07, RED) for a, b in zip(p, np.roll(p, -1, 0))]


def dish(N, c, az, z, r, color="#efeee9"):
    d = np.array([np.sin(az), np.cos(az), 0.]); s = np.array([d[1], -d[0], 0.]); p = np.array([*c, z]) + d * .4; k = np.radians(np.arange(12) * 30); f = [p + d * .25 + r * (np.cos(a) * s + np.sin(a) * np.array([0, 0, 1.])) for a in k]; b = p - d * .15; bar(N, np.array([*c, z]) - d * .6, b, .15, "#8a8f93")
    for i in range(12): add(N, [[f[i], f[(i + 1) % 12], p + d * .12], [f[(i + 1) % 12], f[i], b]], color); add(N, [[f[(i + 1) % 12], f[i], p + d * .12]], color)


def lattice(N, c, h0, h1, z0, z1, bays, col):
    k = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) @ np.array([U, V]); L = lambda i, s: [*(c + k[i % 4] * (h0 + (h1 - h0) * s)), z0 + (z1 - z0) * s]
    for b in range(bays):
        s, e = b / bays, (b + 1) / bays; q = col(z0 + (z1 - z0) * (s + e) / 2)
        for i in range(4): bar(N, L(i, s), L(i, e), .2 + .1 * (h0 > 2), q); bar(N, L(i, e), L(i + 1, e), .11, q); bar(N, L(i, s), L(i + 1, e), .1, q); bar(N, L(i + 1, s), L(i, e), .1, q)


def mast():
    N = "mast"; c = np.array([639.0, -706.0]) - O; prism(N, ngon(c, 3.45, 28, 0), foot(ngon(c, 3.4, 8), 1), 27.3, "#d9d6cf")                 # M: circle 13 m (OSM), platforms at 15.6, 21.6, 27.5, square platform 41.5, top 65.8
    N = "platforms"
    for z in (15.6, 21.6, 27.5):
        p, q, r = ngon(c, 6.5, 28, 0), ngon(c, 6.35, 28, 0), ngon(c, 3.44, 28, 0); loft_ = lambda A, a, B, b, col: add(N, [t for i in range(28) for j in ((i + 1) % 28,) for t in ([[*A[i], a], [*A[j], a], [*B[j], b]], [[*A[i], a], [*B[j], b], [*B[i], b]])], col)
        loft_(r, z - 1.5, q, z - .55, "#bdbab3"); loft_(q, z - .55, p, z - .5, WALL); loft_(p, z - .5, p, z, "#e1ded7"); add(N, cap(ccw(p), z), "#a9a6a0"); ring_rail(N, c, 6.35, z)
        for a in np.radians(np.arange(0, 360, 45)): d = np.array([np.cos(a), np.sin(a)]); bar(N, [*(c + d * 3.3), z - 1.7], [*(c + d * 6.2), z - .55], .4, "#d9d6cf")
    rs = np.random.default_rng(11)
    for z, zs in ((15.6, 2.), (21.6, 2.2)):
        for i in range(9): a = i * 2 * np.pi / 9 + rs.uniform(-.2, .2); r = (1.5 if i % 4 == 0 else rs.uniform(.45, .95)); d = np.array([np.sin(a), np.cos(a)]); dish(N, c + d * 4.6, a, z + zs + rs.uniform(-.4, .5), r, "#7f97a6" if i == 5 else "#efeee9")
    N = "mast"
    white = "#efece5"; lattice(N, c, 2.7, 2.2, 27.3, 41.5, 6, lambda z: white if z < 33 else RED); q = lambda h: ccw(c + np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) @ np.array([U, V]) * h); prism("platforms", q(4.1), 41.2, 41.6, RED); add("platforms", cap(q(4.1), 41.2, False), RED)
    for i in range(4): a, b = q(4.)[i], q(4.)[(i + 1) % 4]; [bar("platforms", [*a, z], [*b, z], .07, RED) for z in (42.1, 42.6)]; bar("platforms", [*a, 41.5], [*a, 42.6], .08, RED)
    lattice(N, c, 1.35, .95, 41.5, 62., 12, lambda z: white if z < 49 else RED); prism(N, ngon(c, .8, 12), 61.5, 63.9, white); prism(N, ngon(c, .8, 12), 63.9, 65.8, RED)
    for i, (z, a) in enumerate(((30., .5), (34., 2.6), (37., 4.4), (45., 1.2), (52., 3.6))): d = np.array([np.sin(a), np.cos(a)]); dish("platforms", c + d * (3. if z < 41 else 1.6), a, z, .8)
    for i, a in enumerate((.3, 1.7, 3.2, 4.9)): d = np.array([np.sin(a), np.cos(a)]); bar("platforms", [*(c + d * 6.3), 27.5], [*(c + d * 6.3), 27.5 + 4 + i], .09, white)


def station():
    """Upper station of the cable car: a steep grey roof (M: ridge 14.2, eave 7 from C6), open to the valley (E)."""
    N = "station"; box(N, -13., -2.1, 1.6, 12., None, 4., WALL); box(N, -13., -11.7, -.6, 12., None, 7.6, WALL); box(N, -3.4, -2., -.4, 12., None, 8., WALL); box(N, -13., -2., 11.6, 12., None, 7.6, WALL); box(N, -11.7, -3.4, .9, 1.6, 2.2, 4.1, CONC)
    e = [(-1.4, 7.), (6.4, 14.2), (12.9, 7.4)]; u0, u1 = -14., -1.6
    for (a, za), (b, zb) in zip(e, e[1:]):
        t = [[[*W(u0, a), za], [*W(u1, a), za], [*W(u1, b), zb]], [[*W(u0, a), za], [*W(u1, b), zb], [*W(u0, b), zb]]]; fl = np.cross(np.subtract(t[0][1], t[0][0]), np.subtract(t[0][2], t[0][0]))[2] < 0; t = [x[::-1] for x in t] if fl else t; add("station_roof", t, METAL); add("station_roof", [(np.array(x) - [0, 0, .3])[::-1] for x in t], CONC)
        for u in (u0, u1): bar("station_roof", [*W(u, a), za - .15], [*W(u, b), zb - .15], .34, "#4f5458")
    for u, s, c in ((-12.9, -1, GLASS), (-2.1, 1, WALL)):
        t = np.array([[*W(u, -.4), 7.4], [*W(u, 11.9), 7.6], [*W(u, 6.4), 13.7]]); nn = np.cross(t[1] - t[0], t[2] - t[0])[:2] @ (U * s); add(N, [t if nn > 0 else t[::-1], t[::-1] if nn > 0 else t], c)
    for z in (7.6, 9.1, 10.6, 12.1): a, b = -.4 + (z - 7.4) / 6.3 * 6.8, 11.9 - (z - 7.6) / 6.1 * 5.5; bar(N, [*W(-13., a), z], [*W(-13., b), z], .12, FRAME)
    for v in (2.6, 4.5, 6.4, 8.3, 10.2): zt = 7.4 + (v + .4) / 6.8 * 6.3 if v < 6.4 else 7.6 + (11.9 - v) / 5.5 * 6.1; bar(N, [*W(-13., v), 4.2], [*W(-13., v), zt], .12, FRAME)
    panel(N, W(-13., 7.2), -U, 6., 4.5, 7.2, GLASS, .04); panel(N, W(-7.5, 12.), V, 2.4, 4., 6.6, DARK, .05)
    [bar(N, [*W(u, 1.), 4.1], [*W(u, 1.), 5.2], .06, STEEL) for u in np.arange(-11.5, -3.4, .8)]; bar(N, [*W(-11.6, 1.), 5.2], [*W(-3.4, 1.), 5.2], .08, STEEL)
    # cabin and the ropes to the lower station (OSM way 37576367)
    c = lambda u, v, z: [*W(u, v), z]
    for u0, u1, v0, v1, z0, z1, k in ((-9.4, -6.6, -4.6, -1.2, 3., 3.9, RED), (-9.3, -6.7, -4.5, -1.3, 3.9, 5., GLASS), (-9.4, -6.6, -4.6, -1.2, 5., 5.35, RED)): box("cabin", u0, u1, v0, v1, z0, z1, k)
    bar("cabin", c(-8, -2.9, 5.3), c(-8, -2.9, 8.), .22, "#d9d6cf"); box("cabin", -8.3, -7.7, -4., -1.8, 7.8, 8.1, "#d9d6cf"); end = np.array([334.3, -341.37]) - O
    for d in (-.45, .45): a = np.array(c(-8 + d, 3., 8.1)); b = np.array([*(end + U * d), float(town(*end)) + 7]); s = np.linspace(0, 1, 13); p = a + (b - a) * s[:, None]; p[:, 2] -= 28 * 4 * s * (1 - s) / 4; [bar("ctx_rope", p[i], p[i + 1], .1, "#3a3a3a") for i in range(12)]


def flag():
    c = np.array([585.44, -753.01]) - O; z = float(ground(*c)); bar("flag", [*c, z - 1], [*c, z + 14], .16, STEEL); [bar("flag", [*(c + np.array([np.cos(a), np.sin(a)]) * 2.4), z - .8], [*c, z + 6], .1, STEEL) for a in (0., 2.1, 4.2)]
    for i, k in enumerate(("#24408e", "#f3c51d", "#c42a20")): p = [c + np.array([-.8, .6]) * s for s in (i * 1.1, i * 1.1 + 1.1)]; t = [[[*p[0], z + 11.6], [*p[1], z + 11.6], [*p[1], z + 13.8]], [[*p[0], z + 11.6], [*p[1], z + 13.8], [*p[0], z + 13.8]]]; add("flag", t + [x[::-1] for x in t], k)


B_, V_ = np.array([371., -811.]) - O, np.array([332., -825.]) - O; SL = float(np.linalg.norm(V_ - B_)); SA = (V_ - B_) / SL; SN = np.array([SA[1], -SA[0]])      # SA: from the B to the V, the reading direction; SN: to the reader
def sign():
    """BRAȘOV (M: 41 m long on the orthophoto, 4.2 letter heights long in the photos: 9.8 m letters; the line climbs with the slope, 7 m to the V)."""
    n = SN if SN @ [-.3, 1] > 0 else -SN; h = 9.75; s = np.linspace(0, SL, 15); g = np.array([float(ground(*(B_ + SA * x))) for x in s]); k, z0 = np.polyfit(s, g, 1); z0 += max((g - (z0 + k * s)).max(), 0) + 2.4; w, gap = 5.95, 1.15; got = text("sign_letters", "BRAȘOV", B_, SA, n, h, w, gap, 1.7, .5, "#f6f5f1", z0, None, k); assert abs(got - SL) < 1.2, got
    for x in np.linspace(.6, SL - .6, 13):
        c = B_ + SA * x - n * .25; z = z0 + k * x; bar("sign_frame", [*c, float(ground(*c)) - 1], [*c, z + h - .3], .3, "#8a8f93"); d = c - n * 3.5; zg = float(ground(*d)); bar("sign_frame", [*c, z + h * .72], [*d, zg - .6], .22, "#8a8f93")
    x = 3 * (w + gap) + w / 2; c = B_ + SA * x - n * .15; bar("sign_frame", [*c, z0 + k * x - .6], [*c, z0 + k * x + .3], .25, "#8a8f93")      # holds the comma of the S
    for f in (.02, .34, .66, .98): bar("sign_frame", [*(B_ - n * .15), z0 + h * f], [*(V_ - n * .15), z0 + k * SL + h * f], .2, "#8a8f93")


def shell(x, y): x, y = np.asarray(x, float), np.asarray(y, float); u, v = UV(x, y); near = (u > -31) & (u < 55) & (v > -13) & (v < 52); return np.where(near, np.minimum(ground(x, y), kit.TOWN(x, y)), kit.TOWN(x, y))
SITE = Polygon(W([-15, 38, 38, 28, -15], [-4, -4, 30, 33, 33])); SIGN = lambda up, down: Polygon([B_ - SA * 4 - SN_ * up, V_ + SA * 4 - SN_ * up, V_ + SA * 4 + SN_ * down, B_ - SA * 4 + SN_ * down]); SN_ = SN if SN @ [-.3, 1] > 0 else -SN
def build(): panoramic(); mast(); station(); flag(); sign(); return parts
OPEN = ("gallery", "platforms", "station_roof", "cabin", "ctx_rope",      # they rest on their neighbours: columns, the shaft, two walls, the rope
         "landscape", "roads", "village")


def hanging():
    """kit.floating covers 220 m around its origin: one run at the restaurant, one at the sign."""
    keep = dict(parts); test = {k: list(v) for k, v in keep.items() if k not in OPEN}; test["panoramic"] += test.pop("letters"); test["sign"] = test.pop("sign_letters") + test["sign_frame"]; out = {}; g0 = kit.ground
    for c in (np.array([148., 60.]), np.array([-148., -58.]), np.array([85., 7.])):
        kit.ground = lambda x, y: g0(np.asarray(x) + c[0], np.asarray(y) + c[1]); parts.clear(); parts.update({k: [(t - [*c, 0], q) for t, q in v if len(t)] for k, v in test.items()}); out.update({k: v for k, v in floating().items()})
    kit.ground = g0; parts.clear(); parts.update(keep); return out


def for_town():
    from pipeline.meshes import write_mesh; from scipy.ndimage import minimum_filter
    d = HERE + "/../../towns/brasov/overrides/"; P = dict(parts); P.pop("ctx_rope"); s = 2.5; q = W([-32, 56, 56, -32], [-14, -14, 53, 53]); X, Y = np.meshgrid(np.arange(q[:, 0].min(), q[:, 0].max(), s), np.arange(q[:, 1].min(), q[:, 1].max(), s)); z = ground(X, Y); n = 6; low = minimum_filter(z, footprint=np.hypot(*np.mgrid[-n:n + 1, -n:n + 1]) <= 4.2, mode="nearest"); ch = town(X, Y) - z > .3
    write_mesh(d + "tampa-panoramic.npz", {k: v for k, v in P.items() if not k.startswith("sign") and k != "flag"}, np.array(SITE.exterior.coords)[:-1], (X[0, 0], Y[0, 0], s, np.where(ch & shapely.contains_xy(SITE.buffer(8), X, Y), low, np.nan))); write_mesh(d + "tampa-sign.npz", {k: v for k, v in P.items() if k.startswith("sign")}, np.array(SIGN(7, 15).exterior.coords)[:-1])


if __name__ == "__main__":
    build(); print({k: sum(len(t) for t, _ in v) for k, v in parts.items()}, "top", max(t[..., 2].max() for t, _ in parts["mast"]))
    if "--town" in sys.argv: sys.exit(for_town())
    if "--proof" in sys.argv: parts["mast"] = [(t + [0, 0, 40], c) for t, c in parts["mast"]]; parts["sign_frame"] = [(t + [0, 0, 9], c) for t, c in parts["sign_frame"]]
    from around import surroundings
    kit.shell = shell; surroundings(kit, HERE + "/around", town, 587.52 + DATUM, SITE.union(SIGN(6, 17)).union(Polygon(W([-18, 38, 34, -14], [0, 0, -17, -30]))), ("way/243966775", "way/243966777", "way/854939274"), trees_out=HERE + "/site/trees.json"); print("in the air:", hanging() or "nothing")
    if "--proof" not in sys.argv: export(HERE + "/site/tampa.glb")
