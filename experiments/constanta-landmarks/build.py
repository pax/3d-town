"""Seven landmarks of central Constanța for the town scenes: build.py -> landmarks() = {key: dict(parts, o, name, osm, replaces, height, foot)}.
Each model has its own frame: x to the right as seen from the front, y from the front into the building, z up, 0 = ground at the front.
Plans: OSM (ODbL). M = published or measured on OSM, E = read by eye on the photos (scale from the OSM width), A = assumed."""
import os, sys, numpy as np, shapely
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "monument_kit"))
import kit
from kit import add, cap, loft, at, rect, ccw, prism, panel, ngon, Polygon

DEEP = -4.0      # the walls go this far under the ground: the terrain of the two scenes differs and slopes
BRONZE, BRONZE2, GLASS, TILE, TILE2, GREY = "#3a4142", "#4b5354", "#35414a", "#a8492f", "#b85a3c", "#b7b2a6"
S, B, F, R = (0, -1), (0, 1), (-1, 0), (1, 0)      # outward normals: front, back, left, right


def box(N, x0, x1, y0, y1, z0, z1, c, top=None):
    p = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float); prism(N, p, z0, z1, c, top=False); add(N, cap(p, z1), top or c)


def hip(N, x0, x1, y0, y1, z0, a, b, z1, c, under="#6d6558"):
    """Roof from an eave rectangle to the ridge a-b (plan points)."""
    e = at([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], z0); a, b = np.array([*a, z1], float), np.array([*b, z1], float)
    if abs(b[1] - a[1]) >= abs(b[0] - a[0]): t = [[e[0], e[1], a], [e[1], e[2], b], [e[1], b, a], [e[2], e[3], b], [e[3], e[0], a], [e[3], a, b]]
    else: t = [[e[0], e[1], b], [e[0], b, a], [e[1], e[2], b], [e[2], e[3], a], [e[2], a, b], [e[3], e[0], a]]
    add(N, t, c); add(N, cap(e[:, :2], z0, up=False), under)


def rev(N, c, prof, col, n=20, off=0., bottom=False):
    """A round body: prof = [(r, z), ...] from the foot up."""
    rings = [at(ngon(c, max(r, .004), n, off), z) for r, z in prof]; add(N, loft(rings), col)
    if prof[-1][0] > .02: add(N, cap(ngon(c, prof[-1][0], n, off), prof[-1][1]), col)
    if bottom: add(N, cap(ngon(c, prof[0][0], n, off), prof[0][1], up=False), col)


def tube(N, pts, rad, col, k=8):
    """A limb: rings across a 3D path; rad = radius or (across, along) for each point."""
    P = np.asarray(pts, float); rings = []
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.cross(d, [0, 1., 0] if abs(d[1]) < .8 else [1., 0, 0]); u /= np.linalg.norm(u); v = np.cross(d, u)
        a, b = rad[i] if np.ndim(rad[i]) else (rad[i], rad[i]); t = np.arange(k) * 2 * np.pi / k; rings.append(p + np.outer(np.cos(t) * a, u) + np.outer(np.sin(t) * b, v))
    t = loft(rings); ends = [[rings[0][0], rings[0][j + 1], rings[0][j]] for j in range(1, k - 1)] + [[rings[-1][0], rings[-1][j], rings[-1][j + 1]] for j in range(1, k - 1)]
    add(N, t + ends, col)


def body(N, c, rings, col, k=12):
    """A standing figure: rings = [(z, half width x, half depth y, dx, dy), ...]."""
    a = np.arange(k) * 2 * np.pi / k; r = [np.c_[c[0] + dx + w * np.cos(a), c[1] + dy + d * np.sin(a), np.full(k, z)] for z, w, d, dx, dy in rings]
    add(N, loft(r), col); add(N, [[r[-1][0], r[-1][j], r[-1][j + 1]] for j in range(1, k - 1)], col)


def extrude_x(N, prof, x0, x1, col):
    """A profile (y, z) swept along x."""
    p = ccw(np.array(prof, float)); a, b = (np.c_[np.full(len(p), x), p] for x in (x0, x1)); t = []
    for i in range(len(p)): j = (i + 1) % len(p); t += [[a[i], b[i], b[j]], [a[i], b[j], a[j]]]
    f = lambda q, x: [np.c_[[x] * 3, k] for k in (np.array(g.exterior.coords)[:3] if g.exterior.is_ccw else np.array(g.exterior.coords)[:3][::-1] for g in shapely.constrained_delaunay_triangles(Polygon(q)).geoms)]
    t = [np.array(k)[::-1] for k in t]; add(N, t, col); add(N, f(p, x1), col); add(N, [k[::-1] for k in f(p, x0)], col)


def barrel(N, c, axis, r, z, half, col, face, n=12):
    """A barrel vault on the axis x (0) or y (1) through c, from -half to half, with its two round end walls."""
    a = np.linspace(0, np.pi, n + 1); U = np.array([[1., 0], [0, 1.]])[axis]; V = np.array([-U[1], U[0]]); ring = lambda s: np.array([[*(np.add(c, U * s) + V * r * np.cos(k)), z + r * np.sin(k)] for k in a]); A, D = ring(-half), ring(half)
    add(N, [t for i in range(n) for t in ([A[i], D[i], D[i + 1]], [A[i], D[i + 1], A[i + 1]])], col); add(N, [[D[0], D[i], D[i + 1]] for i in range(1, n)], face); add(N, [[A[0], A[i + 1], A[i]] for i in range(1, n)], face)


def disc(N, c, n, z, r, col, off=.08, k=12):
    n = np.array(n, float); t = np.array([-n[1], n[0]]); p = np.array([[*(np.asarray(c) + n * off + t * r * np.cos(a)), z + r * np.sin(a)] for a in np.arange(k) * 2 * np.pi / k]); add(N, [[p[0], p[i], p[i + 1]] for i in range(1, k - 1)], col)


def moon(N, c, z, r, axis=0):
    """A crescent on a rod."""
    a = np.radians(np.linspace(-240, 60, 11)); tube(N, [[c[0] + r * np.cos(t) * (axis == 0), c[1] + r * np.cos(t) * (axis == 1), z + r + r * np.sin(t)] for t in a], [.03 + .12 * np.sin(np.pi * i / 10) for i in range(11)], "#5f7f73", 5); tube(N, [[*c, z - 1.], [*c, z + .1]], [.09, .07], "#5f7f73", 5)


def mosque():
    """Moscheea Carol I, 1910-1913. Front = the gate to the north-west; the prayer hall is the south-east 17.4 m. Minaret 47 m, inner dome 8 m wide (M, Wikipedia)."""
    W, W2, SH, CAP = "#cdc5b1", "#d9d2c0", "#b9b19d", "#8f8570"; hx, y0, y1, yc = 8.7, 11.3, 28.7, 20.
    N = "court"
    for a, b, c, d in ((-hx, hx, 0, .8), (-hx, -hx + .8, 0, y0), (hx - .8, hx, 0, y0)): box(N, a, b, c, d, DEEP, 5.4, W)
    for s in (-1, 1): box(N, *sorted((s * 4.9, s * hx)), 0, 5.2, DEEP, 6.2, W); box(N, *sorted((s * 4.7, s * (hx + .2))), -.2, 5.4, 6.2, 6.5, SH, W2)
    box(N, -1.9, 1.9, -.25, .9, DEEP, 6.6, W2); panel(N, (0, -.25), S, 2.2, 0, 4.7, "#2e2c28", .05, .9); panel(N, (0, -.25), S, 3., 3.2, 5.9, SH, .03, .8)
    for x in (-2.7, 2.7): box(N, x - .6, x + .6, -.3, .9, DEEP, 7., W); rev(N, (x, .3), [(1., 7.), (.55, 7.5), (.2, 8.1), (.01, 8.5)], TILE, 8, 22.5, True)
    hip(N, -4.9, 4.9, .8, 4.6, 5.0, (-4.9, .8), (4.9, .8), 5.9, TILE2)
    N = "hall"; h = 8.2
    box(N, -h, h, yc - h, yc + h, DEEP, 11., W); box(N, -h - .2, h + .2, yc - h - .2, yc + h + .2, 11., 11.4, SH, W2); box(N, -h - .35, h + .35, yc - h - .35, yc + h + .35, DEEP, .8, SH)
    for ax in (0, 1):
        barrel(N, (0, yc), ax, 5.9, 10.4, h + .45, SH, W2); barrel(N, (0, yc), ax, 5.95, 10.42, h - .8, TILE, TILE)
    for n, side in ((S, 0), (B, 0), (F, 1), (R, 1)):
        n = np.array(n, float); t = np.array([-n[1], n[0]]); c = np.array([0, yc]) + n * (h + .45); q = c - n * .4; panel(N, q, n, 11.6, 0, 10.5, W2, .4); panel(N, c, n, 9., .9, 15., W, .04, .5)
        if side:
            for s in (-.75, .75): panel(N, c + t * s, n, .95, 7.2, 11.2, GLASS, .1, .9)
            disc(N, c, n, 12.6, .55, GLASS, .1)
        else:
            for a, z in ((-1.05, 11.), (1.05, 11.), (0, 12.8)): disc(N, c + t * a, n, z, .62, GLASS, .1)
        for s in (-1, 1):
            if n[1] == -1: continue      # the court side has the porch
            k = c + t * s * 5.1; p = np.array([k + t * a * .8 + n * b for a, b in ((-1, -.6), (1, -.6), (1, 1.3), (-1, 1.3))]); far = ((p - k) @ n) > 0; o = p if Polygon(p).exterior.is_ccw else p[::-1]; far = ((o - k) @ n) > 0
            add(N, loft([at(o, DEEP), at(o, np.where(far, 6.6, 8.6))]), W); r = at(o + np.where(far[:, None], n * .15, 0), np.where(far, 6.6, 8.75)); add(N, [[r[0], r[1], r[2]], [r[0], r[2], r[3]]], TILE)
            panel(N, np.array([0, yc]) + n * h + t * s * 7.3, n, .7, 7.6, 9.9, GLASS, .06, .5)
    N = "porch"; box(N, -2.5, 2.5, 8.2, y0 + .6, DEEP, 7.4, W2); hip(N, -2.9, 2.9, 7.8, y0 + .6, 7.4, (0, 9.8), (0, 9.81), 8.8, TILE); panel(N, (0, 8.2), S, 2., 0, 5.2, "#2e2c28", .05, .9); rev(N, (0, 9.8), [(.55, 8.5), (.55, 9.3), (.01, 10.)], W2, 8)
    N = "dome"; box(N, -5.2, 5.2, yc - 5.2, yc + 5.2, 11.2, 16.2, W)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * 5., yc + sy * 5.); box(N, c[0] - 1.5, c[0] + 1.5, c[1] - 1.5, c[1] + 1.5, 11., 15.4, W); hip(N, c[0] - 1.7, c[0] + 1.7, c[1] - 1.7, c[1] + 1.7, 15.4, c, (c[0], c[1] + .01), 16.6, TILE)
            d = (sx * 3.7, yc + sy * 3.7); box(N, d[0] - 1., d[0] + 1., d[1] - 1., d[1] + 1., 15., 17.4, W); hip(N, d[0] - 1.2, d[0] + 1.2, d[1] - 1.2, d[1] + 1.2, 17.4, d, (d[0], d[1] + .01), 18.2, TILE)
    rev(N, (0, yc), [(5.05, 15.), (5.05, 19.), (5.3, 19.1), (5.3, 19.5), (5.05, 19.6), (5.0, 21.6)], W2, 32)
    a = np.radians(np.linspace(6, 90, 10)); rev(N, (0, yc), [(5.12, 21.6)] + [(5.1 * np.cos(t), 21.5 + 5.6 * np.sin(t)) for t in a], CAP, 32)
    for k in range(16): t = 2 * np.pi * (k + .5) / 16; n = np.array([np.cos(t), np.sin(t)]); panel(N, np.array([0, yc]) + n * 4.98, n, 1.25, 19.7, 22.3, W2, .16, .5); panel(N, np.array([0, yc]) + n * 4.98, n, .72, 19.9, 21.9, GLASS, .22, .6)
    moon(N, (0, yc), 28., .6)
    N = "minaret"; c = np.array([6.6, 9.6]); box(N, c[0] - 2.5, c[0] + 2.5, c[1] - 2.5, c[1] + 2.5, DEEP, 7.6, W)
    rev(N, c, [(2.65, 7.6), (2.35, 8.3), (2.08, 24.6), (2.3, 24.7), (2.3, 25.1), (2.1, 25.2), (2.3, 26.2), (3.15, 28.), (3.25, 28.2), (3.25, 29.6)], W2, 24); rev(N, c, [(1.45, 29.6), (1.45, 32.4)], W, 16)
    for k in range(16): t = 2 * np.pi * k / 16; n = np.array([np.cos(t), np.sin(t)]); r0, r1 = 2.2, 3.12; w = np.array([-n[1], n[0]]) * .25; add(N, [[[*(c + n * r0 - w), 25.8], [*(c + n * r0 + w), 25.8], [*(c + n * r1 + w), 27.8]], [[*(c + n * r0 - w), 25.8], [*(c + n * r1 + w), 27.8], [*(c + n * r1 - w), 27.8]]], "#4d4940")
    for k in range(8): t = 2 * np.pi * (k + .5) / 8; tube(N, [[c[0] + 2.95 * np.cos(t), c[1] + 2.95 * np.sin(t), z] for z in (29.5, 32.3)], [.13, .13], W, 6)
    rev(N, c, [(4.6, 32.2), (4.6, 32.4), (1.7, 34.), (1.6, 34.2)], "#8a7f6c", 8, 22.5, True); rev(N, c, [(1.6, 34.), (1.5, 36.9), (1.95, 37.3), (1.95, 37.9)], W2, 20); rev(N, c, [(1.7, 37.9), (.9, 41.6), (.05, 45.7)], CAP, 20); moon(N, c, 46., .42)
    for z in (11, 15, 19, 23):
        for n in (S, F, R, B): panel(N, c + np.array(n) * (2.36 - (z - 8) * .0165), n, .32, z, z + 1.5, "#3a372f", .04)
    return dict(name="Moscheea Carol I", osm="way/272825919", replaces=["way/272825919"], o=(91.31, -73.23), n=(-.6766, .7364), height=47., eave=11.)


def museum():
    """Palatul Comunal, now the Museum of National History and Archaeology. Plan 36.5 x 48.5 m (M); heights E, from the width of the front."""
    W, ST, ST2 = "#e6dfcd", GREY, "#9f9a8d"; X, Y = 18.25, 48.5
    for i, (y0, y1) in enumerate(((0, 11), (37.5, Y))):
        for s in (-1, 1):
            N = "pavilions"; a, b = sorted((s * 7.9, s * X)); box(N, a, b, y0, y1, DEEP, 18.4, W); box(N, a - .15, b + .15, y0 - .15, y1 + .15, DEEP, 4.4, ST); box(N, a - .1, b + .1, y0 - .1, y1 + .1, 17.4, 18.4, ST2)
            xm = (a + b) / 2; hip(N, a - 1.3, b + 1.3, y0 - 1.3, y1 + 1.3, 18.2, (xm, (y0 + y1) / 2 - .6), (xm, (y0 + y1) / 2 + .6), 23.2, TILE); rev(N, (xm, (y0 + y1) / 2), [(.35, 23.), (.5, 23.7), (.15, 24.2), (.01, 24.5)], ST2, 8)
            for n, c in ((S if i == 0 else B, (xm, y0 if i == 0 else y1)), ((s, 0), (s * X, (y0 + y1) / 2))):
                n = np.array(n, float); c = np.array(c); t = np.array([-n[1], n[0]]); panel(N, c, n, 3.8, 1.2, 7.2, ST2, .17, .5); panel(N, c, n, 2.7, 1.9, 6.6, GLASS, .22, .5); panel(N, c, n, 4.9, 8.7, 13.8, "#f3eee0", .06)
                for k in (-1.45, 0, 1.45): panel(N, c + t * k, n, 1.05, 9.2, 11.9, GLASS, .1); panel(N, c + t * k, n, 1.05, 12.4, 13.4, GLASS, .1); panel(N, c + t * k, n, 1.05, 15., 17.4, GLASS, .13, .5)
            y = y0 - .35 if i == 0 else y1 + .35; q = np.sort([y, y + (.9 if i == 0 else -.9)]); box(N, xm - 1.9, xm + 1.9, q[0], q[1], 19.4, 20.5, GLASS, TILE2)
    N = "centre"; C = 7.9; box(N, -C, C, 1.4, 15., DEEP, 20.6, ST); box(N, -C, C, 1.2, 1.5, DEEP, 3.4, ST2); box(N, -C, C, 1.0, 1.5, 19.9, 20.6, ST2)
    r = [[-C, .4, 20.4], [C, .4, 20.4], [C, 8.2, 26.], [-C, 8.2, 26.], [C, 16., 20.4], [-C, 16., 20.4]]; r = np.array(r); add(N, [r[[0, 1, 2]], r[[0, 2, 3]], r[[3, 2, 4]], r[[3, 4, 5]]], TILE); add(N, cap([[-C, .4], [C, .4], [C, 16.], [-C, 16.]], 20.4, up=False), "#6d6558")
    for s in (-1, 1):
        a, b = sorted((s * (C - .5), s * (C + .5))); prof = [(.7, 18), (15.7, 18), (15.7, 21.4), (14.2, 21.4), (14.2, 22.6), (9.6, 26.), (9.6, 27.4), (6.8, 27.4), (6.8, 26.), (2.2, 22.6), (2.2, 21.4), (.7, 21.4)]; extrude_x(N, prof, a, b, W)
        x = s * C; box(N, x - .75, x + .75, 7.3, 9.1, 26.8, 28.4, ST); hip(N, x - .9, x + .9, 7.1, 9.3, 28.4, (x, 8.2), (x, 8.21), 29.9, ST2); box(N, x - .9, x + .9, .8, 2., 20.6, 23.4, ST); hip(N, x - 1.1, x + 1.1, .6, 2.2, 23.4, (x, 1.4), (x, 1.41), 24.3, TILE)
        prof = [(.2, 0), (1.6, 0), (1.6, 20.6), (.2, 20.6)]
    for z, y, xs in ((21.2, 1.3, (-4.4, 0, 4.4)), (23.6, 4.6, (-3.2, 3.2))):
        for x in xs: box(N, x - 1.1, x + 1.1, y, y + 1.5, z - .6, z + .9, GLASS, TILE2); add(N, [[[x - 1.4, y - .4, z + .8], [x + 1.4, y - .4, z + .8], [x + 1.4, y + 2.6, z + 1.7]], [[x - 1.4, y - .4, z + .8], [x + 1.4, y + 2.6, z + 1.7], [x - 1.4, y + 2.6, z + 1.7]]], TILE2)
    f = (0, 1.4)
    for k, z in ((3, 0.35), (2, .7), (1, 1.05)): box("steps", -4. - .3 * k, 4. + .3 * k, 1.2 - .5 * k - .8, 1.4, DEEP, z, "#cfcabd")
    panel(N, f, S, 7.8, 1., 7.2, ST2, .22, .5); panel(N, f, S, 5.8, 1., 6.1, "#3a2a22", .28, .5); panel(N, f, S, 11.6, 17.7, 19.3, "#ded8c8", .12)
    for x in (-4.3, 0, 4.3): panel(N, (x, 1.4), S, 3.7, 7.7, 16.4, W, .1, .5); panel(N, (x, 1.4), S, 2.7, 8.3, 15.6, GLASS, .16, .5)
    for x in (-2.15, 2.15): rev(N, (x, 1.0), [(.42, 8.), (.32, 8.5), (.3, 12.6), (.55, 13.3)], W, 10)
    N = "tower"; c = (0, 8.2); box(N, -1.9, 1.9, 6.3, 10.1, 20., 28.4, ST); box(N, -2.15, 2.15, 6.05, 10.35, 28.2, 28.7, ST2)
    for n in (S, B, F, R): q = np.array(c) + np.array(n) * 1.9; panel(N, q, n, 1.7, 25.6, 27.3, "#7a3b32", .06); disc(N, q, n, 26.45, .7, "#eeeae0", .1)
    rev(N, c, [(1.9, 28.7), (1.95, 29.8)], ST, 8, 22.5); rev(N, c, [(1.0, 29.8), (1.0, 32.)], "#4a463f", 8, 22.5)
    for k in range(8): t = np.radians(45 * k + 22.5); tube(N, [[1.75 * np.cos(t), 8.2 + 1.75 * np.sin(t), z] for z in (29.6, 32.2)], [.2, .2], W, 6)
    rev(N, c, [(1.85, 31.7), (2.1, 32.3)], ST, 8, 22.5, True); rev(N, c, [(2.95, 32.2), (1.5, 33.7), (.4, 35.)], "#9c5a40", 8, 22.5, True); rev(N, c, [(.4, 34.8), (.65, 35.5), (.2, 36.1), (.02, 36.5)], ST2, 8); tube(N, [[0, 8.2, 36.], [0, 8.2, 40.]], [.06, .04], BRONZE, 4)
    N = "wing"; b = 14.25; box(N, -b, b, 11, 37.6, DEEP, 17.6, W); box(N, -b - .1, b + .1, 11, 37.6, 16.8, 17.6, ST2); hip(N, -b - 1.2, b + 1.2, 11, 41., 17.5, (0, 14.), (0, 41.), 23.2, TILE); box(N, -7.9, 7.9, 37.5, Y - .8, DEEP, 18.4, W); hip(N, -9.2, 9.2, 30., Y + .3, 18.3, (0, 34.), (0, 43.), 23.6, TILE)
    for k in (-5, 0, 5): panel(N, (k, Y - .8), B, 2.4, 8., 14.6, GLASS, .08, .5); panel(N, (k, Y - .8), B, 2.4, 1.5, 5., GLASS, .08, .5)
    for s in (-1, 1):
        n = (s, 0)
        for y in np.arange(13, 37, 2.9): panel(N, (s * b, y), n, 1.5, 8.4, 11.3, GLASS, .06); panel(N, (s * b, y), n, 1.5, 12.6, 15.8, GLASS, .06, .3)
        for y in (17., 24.3, 31.6): x = s * (b - 2.2); box(N, x - 1.2, x + 1.2, y - 2, y + 2, 18.3, 20.1, GLASS, TILE2)
        a, e = sorted((s * (b - .2), s * X)); box("portico", a, e, 11, 37.5, DEEP, 6.4, ST); box("portico", a, e, 11, 37.5, 6.4, 6.6, ST2, "#cdc7b8"); q = np.sort([s * X, s * (X - .3)]); box("portico", q[0], q[1], 11, 37.5, 6.6, 7.4, ST2)
        for y in np.linspace(13.2, 35.3, 7): panel("portico", (s * X, y), n, 2.6, .6, 5.5, "#4b463d", .05, .5)
    return dict(name="Muzeul de Istorie Națională și Arheologie", osm="way/24786295", replaces=["way/24786295"], o=(-21.91, -22.73), n=(.4713, .8820), height=36.5, eave=18.4)


def person(N, c, z, h, col, turn=0., lean=0.):
    """A standing figure of height h with a long coat."""
    k = h / 1.8; body(N, c, [(z, .24 * k, .2 * k, 0, 0), (z + .5 * k, .24 * k, .19 * k, 0, 0), (z + .95 * k, .23 * k, .17 * k, lean * .4, 0), (z + 1.4 * k, .28 * k, .17 * k, lean, 0), (z + 1.5 * k, .12 * k, .1 * k, lean, 0), (z + 1.56 * k, .07 * k, .07 * k, lean, 0)], col, 10)
    body(N, (c[0] + lean, c[1]), [(z + 1.54 * k, .06 * k, .07 * k, 0, 0), (z + 1.6 * k, .1 * k, .11 * k, 0, 0), (z + 1.72 * k, .1 * k, .12 * k, 0, 0), (z + 1.8 * k, .05 * k, .06 * k, 0, 0)], col, 8)


def ovid():
    """Statue by Ettore Ferrari, 1887. It looks away from the museum. Heights E, with the bronze figure at 2.6 m (A)."""
    ST, N = "#cfc8b6", "pedestal"
    for w, z in ((2.5, .3), (2.05, .62), (1.6, .95)): box(N, -w, w, -w, w, -1., z, ST)
    for w, a, b in ((1.05, .95, 2.1), (.98, 2.1, 2.2)): box(N, -w, w, -w, w, a, b, ST)
    add(N, loft([at(rect((0, 0), 1.8, 1.8, 0), 2.2), at(rect((0, 0), 1.6, 1.6, 0), 4.1)]), "#d9d3c4"); add(N, loft([at(rect((0, 0), 1.6, 1.6, 0), 4.1), at(rect((0, 0), 2.2, 2.2, 0), 4.35)]), ST); box(N, -1.1, 1.1, -1.1, 1.1, 4.35, 4.65, ST); box(N, -.55, .55, -.5, .5, 4.65, 4.8, BRONZE)
    panel(N, (0, -.87), S, 1.1, 2.7, 3.7, "#eae6dc", .06); N = "ovid"; z = 4.8
    body(N, (0, 0), [(z, .36, .32, 0, 0), (z + .5, .37, .3, 0, 0), (z + 1.1, .36, .28, .02, 0), (z + 1.6, .4, .28, .03, 0), (z + 2., .42, .25, .03, 0), (z + 2.15, .25, .18, .03, 0), (z + 2.22, .1, .1, .03, -.03)], BRONZE)
    body(N, (.03, -.06), [(z + 2.18, .09, .1, 0, 0), (z + 2.28, .13, .15, 0, 0), (z + 2.46, .14, .17, 0, 0), (z + 2.6, .07, .08, 0, 0)], BRONZE)
    tube(N, [[-.38, 0, z + 1.95], [-.42, -.2, z + 1.5], [.1, -.38, z + 1.45]], [.13, .12, .08], BRONZE); tube(N, [[.42, 0, z + 1.95], [.44, -.22, z + 1.6], [.12, -.34, z + 2.08]], [.13, .11, .07], BRONZE); tube(N, [[-.3, -.2, z + 1.9], [.1, -.33, z + 1.2], [.32, -.2, z + .3]], [.1, .12, .06], BRONZE2)
    return dict(name="Statuia lui Ovidiu", osm="node/2722959639", replaces=[], o=(-2.71, 3.14), n=(.4713, .8820), height=7.4)


def lupa():
    """Lupa Capitolina on two columns, Bulevardul Tomis. Steps 4.3 x 4.9 m (M, OSM); heights E."""
    ST, N = "#d8c7a0", "pedestal"
    for w, d, z in ((2.42, 2.14, .45), (1.95, 1.7, .9), (1.5, 1.25, 1.3)): box(N, -w, w, -d, d, -1.2, z, ST)
    box(N, -1.0, 1.0, -.62, .62, 1.3, 2.35, ST); box(N, -1.15, 1.15, -.77, .77, 2.35, 2.65, ST); panel(N, (0, -.62), S, 1.3, 1.55, 2.15, "#8d8470", .04)
    for x in (-.55, .55): rev(N, (x, 0), [(.27, 2.65), (.24, 2.8), (.21, 4.45), (.33, 4.65)], ST, 14)
    box(N, -1.05, 1.05, -.42, .42, 4.65, 4.92, ST); N = "lupa"; z = 4.92
    tube(N, [[-.62, 0, z + .82], [-.3, 0, z + .78], [.2, 0, z + .74], [.62, 0, z + .74], [.8, 0, z + .66]], [(.2, .17), (.25, .2), (.2, .16), (.21, .17), (.08, .08)], BRONZE); tube(N, [[-.55, 0, z + .86], [-.78, 0, z + 1.02], [-.88, -.04, z + 1.08]], [.17, .13, .14], BRONZE); tube(N, [[-.84, -.03, z + 1.08], [-1.02, -.12, z + 1.02], [-1.12, -.17, z + .99]], [.13, .08, .05], BRONZE)
    for s in (-1, 1): tube(N, [[-.82, s * .07, z + 1.15], [-.8, s * .1, z + 1.3]], [.05, .015], BRONZE, 5)
    for x, y, f in ((-.66, -.13, -.08), (-.5, .13, .06), (.6, -.13, .02), (.74, .13, .1)): tube(N, [[x, y, z + .72], [x + .04, y, z + .38], [x + f, y, z + .04], [x + f - .08, y, z + .03]], [.1, .06, .05, .04], BRONZE, 6)
    tube(N, [[.78, 0, z + .74], [.92, 0, z + .5], [.93, 0, z + .16]], [.05, .05, .03], BRONZE, 6)
    for x, s in ((-.12, -1), (.24, 1)): body(N, (x, 0), [(z, .12, .1, 0, 0), (z + .2, .09, .08, 0, 0), (z + .34, .1, .08, 0, 0), (z + .38, .04, .04, 0, 0), (z + .44, .07, .07, 0, 0), (z + .52, .03, .03, 0, 0)], BRONZE2, 8)
    return dict(name="Lupa Capitolina", osm="way/303926008", replaces=[], o=(-369.72, 219.89), n=(-.777, -.629), height=6.2)


def victory():
    """Monumentul Victoriei by Boris Caragea, 1968. Place and axis from the plaza in OSM; the size is assumed: no source gives a height. The woman is 7 m tall here (A), the whole 17 m."""
    ST, N = "#cfc0a2", "plinth"
    for w, a, b, z in ((8., -13., 13., .35), (7.3, -12.2, 12.4, .7), (6.6, -11.4, 11.8, 1.05)): box(N, -w, w, a, b, -2., z, "#d6cfc0")
    p, q = (np.array([[-w, a], [w, a], [w, b], [-w, b]]) for w, a, b in ((2.5, -6.9, 6.9), (2.1, -6.4, 6.5))); add(N, loft([at(p, 1.05), at(q, 3.3)]), ST); add(N, cap(q, 3.3), ST)
    N = "victory"; f = lambda w, a, b: np.array([[-w, a], [w, a], [w, b], [-w, b]]); add(N, loft([at(f(w, a, b), z) for w, a, b, z in ((1.5, -5.9, -2.2, 3.3), (1.5, -5.9, -2.2, 3.9), (1.3, -5.6, -2.2, 4.), (1.3, -5.6, -2.2, 4.7), (1.5, -6., -2.2, 4.8), (1.7, -6.4, -2.2, 6.9))]), BRONZE); add(N, cap(f(1.7, -6.4, -2.2), 6.9), BRONZE)
    z = 6.9; c = (0, -4.6)
    body(N, c, [(z, .75, .75, 0, .1), (z + 1.4, .68, .66, 0, .05), (z + 2.9, .8, .72, 0, 0), (z + 3.6, .78, .68, 0, -.02), (z + 4.4, .5, .44, 0, -.05), (z + 5.2, .72, .56, 0, -.1), (z + 5.75, .8, .44, 0, -.08), (z + 6.05, .3, .26, 0, -.08), (z + 6.3, .2, .2, 0, -.1)], BRONZE, 14)
    body(N, (0, -4.75), [(z + 6.2, .18, .2, 0, 0), (z + 6.45, .3, .36, 0, 0), (z + 6.8, .32, .42, 0, .03), (z + 7.1, .16, .24, 0, .08)], BRONZE); tube(N, [[0, -4.5, z + 6.75], [0, -3.9, z + 6.7], [0, -3.2, z + 6.35]], [(.34, .3), (.36, .2), (.12, .06)], BRONZE)
    tube(N, [[.65, -4.7, z + 5.6], [.9, -4.85, z + 6.9], [.85, -5., z + 8.3], [.85, -5.05, z + 8.8]], [.34, .27, .17, .2], BRONZE); tube(N, [[.85, -5.05, z + 8.7], [.85, -5.05, z + 9.1], [.85, -5.05, z + 9.6], [.85, -5.05, z + 10.2]], [.08, .36, .42, .05], BRONZE2, 6)
    tube(N, [[-.62, -4.6, z + 5.55], [-.95, -3.7, z + 4.7], [-1., -2.7, z + 4.2], [-.95, -2.2, z + 4.05]], [(.34, .4), (.3, .5), (.2, .26), (.12, .14)], BRONZE); tube(N, [[0, -4.15, z + 5.5], [0, -3.5, z + 3.2], [0, -3.2, z + .9], [0, -3.1, z + .1]], [(.35, .6), (.4, .6), (.35, .55), (.2, .5)], BRONZE)
    out = [(-3.0, 9.9), (-1.8, 9.9), (-.2, 9.75), (1.4, 9.2), (2.9, 8.2), (3.9, 7.4), (5.2, 6.9), (6.1, 6.1), (6.3, 3.3)]; inn = [(-2.2, 3.3), (-2.2, 6.9), (-1.6, 7.2), (.2, 7.5), (1.4, 7.4)]      # the flag stands free above the front figures
    extrude_x(N, out + [(3.4, 3.3), (3.4, 6.4), (2.2, 7.4), (1.2, 8.), (-.2, 8.2), (-1.4, 7.9), (-2.3, 7.1)], -.75, .75, BRONZE); extrude_x(N, [(-2.4, 3.3), (4., 3.3), (4., 6.6), (-2.4, 6.6)], -.55, .55, BRONZE2)
    for s in (-1, 1):
        for i, y in enumerate((-1.75, -.7, .3, 1.3, 2.3, 3.3, 4.25, 5.2)): person(N, (s * (1.05 if i else 1.2), y), 3.3, 3.75 - .06 * i - .12 * (i % 2), BRONZE2 if i % 2 else BRONZE)
        tube(N, [[s * 1.2, -1.75, 6.1], [s * 1.35, -.9, 6.35], [s * 1.35, .1, 6.45]], [.22, .17, .1], BRONZE)
    return dict(name="Monumentul Victoriei", osm="node/1238334368", replaces=[], o=(-654.01, 208.74), n=(.5782, -.8159), height=17.1)


def hall():
    """Palatul Administrativ (the City Hall), 1960: three floors behind concrete fins, a glazed attic, a wide roof slab, a courtyard. Plan M; heights E from three floors of 3.8 m (A)."""
    W, N = "#eceae4", "hall"; o = np.array([-531.9, 274.6]); P = ccw(np.array([[-579.13, 282.96], [-535.12, 226.82], [-484.63, 266.27], [-528.65, 322.25]]) - o); H = ccw(np.array([[-548.4, 281.08], [-530.82, 294.67], [-510.06, 268.], [-527.64, 254.41]]) - o); g = lambda d, e=0: Polygon(np.array(Polygon(P).buffer(d, join_style="mitre").exterior.coords), [np.array(Polygon(H).buffer(-e, join_style="mitre").exterior.coords)])
    def ring(N, q, a, b, c, top=None, under=None):
        q = shapely.geometry.polygon.orient(q); add(N, loft([at(np.array(q.exterior.coords)[:-1], a), at(np.array(q.exterior.coords)[:-1], b)]), c); add(N, loft([at(np.array(q.interiors[0].coords)[:-1], a), at(np.array(q.interiors[0].coords)[:-1], b)]), c); add(N, cap(q, b), top or c)
        if under: add(N, cap(q, a, up=False), under)
    ring(N, g(0), DEEP, 12.2, W); ring(N, g(-1.3), 12.2, 13.6, GLASS); ring("roof", g(1.7, 0), 13.6, 14.7, "#f3f2ee", "#77787a", "#c9c7c0")
    for q, sg, fins in ((P, 1, True), (H, -1, False)):
        for a, b in zip(q, np.roll(q, -1, 0)):
            d = b - a; L = np.linalg.norm(d); d /= L; n = np.array([d[1], -d[0]]) * sg; m = int(round((L - 14) / 3.7)) if fins else int(L // 3.4); s0 = (L - m * 3.7) / 2 if fins else (L - m * 3.4) / 2; st = 3.7 if fins else 3.4
            for k in range(m + 1):
                if fins: c = a + d * (s0 + k * st) + n * .45; r = np.array([c + d * i * .26 + n * j * .5 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); prism("fins", r, DEEP, 12., "#d8d5cc")
                if k < m:
                    c = a + d * (s0 + (k + .5) * st)
                    for z0, z1, w in ((.7, 3., 2.2), (4.9, 6.9, 1.7), (8.7, 10.6, 1.7)): panel(N, c, n, w, z0, z1, GLASS, .06)
            if fins:
                for s in (2.2, 5., L - 5., L - 2.2):
                    for z0 in (1., 4.9, 8.7): panel(N, a + d * s, n, 1.2, z0, z0 + 1.7, GLASS, .06)
    w, e, s = (np.array(k) - o for k in ((-548.4, 281.08), (-530.82, 294.67), (-527.64, 254.41))); u, v = (s - w) / np.linalg.norm(s - w), (e - w) / np.linalg.norm(e - w); low = np.array([w, w + u * 24, w + u * 24 + v * 9.5, w + v * 9.5]); prism("low", ccw(low), DEEP, 8.6, W, top=False); add("low", cap(ccw(low), 8.6), "#85868a")
    red = np.array([w + u * 1. + v * 1., w + u * 9 + v * 1., w + u * 9 + v * 5.5, w + u * 1. + v * 5.5]); prism("low", ccw(red), 8.6, 9.3, "#b9656a")
    return dict(name="Palatul Administrativ (Primăria Constanța)", osm="relation/9099992", replaces=["relation/9099992"], o=tuple(o), n=(0, -1), height=14.7, eave=13.6)


def tomis():
    """Grădina Tomis, an open-air theatre. OSM draws the whole site as one building. The orthophoto (MApN AIGA) shows a tall narrow building along the north-east edge
    (41 x 6.5 m, M) and an open sand floor. Height of the building: EUBUCCO, 16.7 m for the whole outline (estimated). The low wall round the floor is assumed."""
    N = "theatre"; o = np.array([-718.9, 252.4]); P = ccw(np.array([[-751.88, 252.39], [-749.97, 244.71], [-742.8, 233.94], [-728.74, 222.38], [-726.63, 228.28], [-687.07, 244.19], [-686.47, 251.42], [-712.26, 283.12], [-717.53, 280.12], [-719., 282.45], [-724.65, 278.47], [-744.37, 251.52]]) - o)
    P = ccw(np.array(Polygon(P).intersection(shapely.box(-748.6 - o[0], -99, 99, 99)).exterior.coords)[:-1])      # the scene `constanta` ends at x = -750, and a mesh site (0.3 m wider) must lie 1 m inside
    a, b = np.array([-686.47, 251.42]) - o, np.array([-712.26, 283.12]) - o; d = (b - a) / np.linalg.norm(b - a); v = np.array([-d[1], d[0]]) * 6.5; block = ccw(np.array([a, b, b + v, a + v])); prism(N, block, DEEP, 16.4, "#d9d2c2", top=False); add(N, cap(block, 16.4), "#a5a39c")
    q = Polygon(P).buffer(-.35, join_style="mitre").difference(Polygon(block)); q = max(getattr(q, "geoms", [q]), key=lambda g: g.area); add(N, cap(q, .3), "#d8cba6")
    w = Polygon(P).difference(q).difference(Polygon(block))
    for g in getattr(w, "geoms", [w]):
        if g.geom_type != "Polygon" or g.area < .05: continue
        g = shapely.geometry.polygon.orient(g)
        for c in (g.exterior, *g.interiors): c = np.array(c.coords)[:-1]; add(N, loft([at(c, DEEP), at(c, 2.2)]), "#cfc8b8")
        add(N, cap(g, 2.2), "#bdb6a6")
    return dict(name="Grădina Tomis", osm="way/107807981", replaces=["way/107807981"], o=tuple(o), n=(0, -1), height=16.4)


def landmarks():
    out = {}
    for key, f in (("moscheea-carol-i", mosque), ("muzeul-de-istorie", museum), ("statuia-lui-ovidiu", ovid), ("lupa-capitolina", lupa), ("monumentul-victoriei", victory), ("palatul-administrativ", hall), ("gradina-tomis", tomis)):
        kit.parts.clear(); r = f(); n = np.array(r["n"], float); n /= np.linalg.norm(n); y = -n; x = np.array([y[1], -y[0]]); M = np.array([[*x, 0], [*y, 0], [0, 0, 1.]])
        out[key] = dict(r, parts={k: [(t @ M, c) for t, c in v] for k, v in kit.parts.items()})
    kit.parts.clear(); return out
