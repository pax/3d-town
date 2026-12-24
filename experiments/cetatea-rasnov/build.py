"""Cetatea Râșnov: build.py -> parts (kit). Metres, x east, y north from (195, 40) of the Râșnov town scene; z = 0 is the ground of the ruined lower chapel.
Plan: OSM (osm.json, extract.py), roofs that OSM lacks traced on a vertical photo. Heights: fit.py + measure.py (five views of a photogrammetry model, one photo).
M = measured (+-1.5 m), E = read by eye, A = assumed."""
import json, os, sys, numpy as np, shapely
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "monument_kit"))
import kit
from kit import *
HERE = os.path.dirname(os.path.abspath(__file__)); O = np.array([195., 40.]); DATUM = 73.      # DATUM: height of z = 0 above the origin of the town scene (GEDTM30 74.7, GLO-30 70.4 at the chapel)
W = json.load(open(HERE + "/osm.json"))["ways"]; 
# OSM draws the west and the north side 2 to 4 m too far in, the same in all views: points of the plan and where fit.py puts them
SHIFT = np.array([(145, 49, 1.9, 3.), (142, 46, 1.8, 2.2), (133, 35, 2.3, 2.6), (129, 29, 1.5, 3.6), (164.5, 58, 2., 2.4), (176.5, 60, 2., 1.6), (143.5, 9.4, 2., 2.3), (134, 13, 3., 2.8), (128, 6, 2.5, 2.5), (171, 27, 0, 0), (200.5, 33.8, .7, -.5), (187, 32, 0, 0), (228, 16, .5, 0), (249.5, 11, 3., -.8), (255.5, 43.7, 3.6, 0), (249, 74, 1.5, 3.), (240, 73, 1.5, 2.5), (214, 69, 2., 2.), (196, 59.5, 3.5, .8), (262, 6, 1.5, 0), (265, -20, -2, -1), (300, 0, 0, 0), (330, 40, 0, 0), (300, 84, 0, 0), (374, 40, 0, 0)])
# second step, from the scan (plan.py): places of the first model and where the scan has them, in pixels of plan.py (0.1 m, x from -85, y down from 50)
PX = np.array([(1435, 427, 1437, 430), (1545, 460, 1541, 458), (1440, 512, 1438, 508), (1410, 790, 1396, 788), (1465, 745, 1456, 752), (1545, 765, 1532, 770), (1575, 830, 1562, 822), (1505, 920, 1500, 905), (1445, 845, 1440, 835), (550, 650, 553, 622), (622, 662, 628, 645), (680, 595, 680, 575), (768, 588, 785, 562), (850, 630, 865, 605), (960, 685, 960, 680), (1180, 745, 1180, 735), (1360, 812, 1365, 800),
               (290, 855, 290, 845), (160, 670, 180, 660), (155, 740, 185, 730), (195, 800, 215, 780), (285, 850, 270, 828), (305, 750, 310, 745), (460, 712, 458, 702), (255, 523, 272, 503), (208, 573, 238, 547), (235, 597, 262, 590), (212, 665, 232, 663), (340, 410, 345, 405), (385, 375, 390, 362), (470, 328, 475, 338), (585, 270, 585, 265), (680, 262, 690, 262), (680, 220, 690, 215), (745, 220, 765, 210),
               (920, 238, 930, 262), (1060, 190, 1055, 200), (1180, 137, 1170, 163), (1255, 133, 1245, 160), (1285, 95, 1290, 115), (1340, 93, 1365, 110), (1405, 140, 1400, 150), (1350, 195, 1350, 200), (1395, 290, 1395, 295), (935, 290, 910, 297), (555, 455, 545, 455), (607, 378, 592, 375), (1025, 410, 1025, 410), (1100, 480, 1100, 480), (900, 480, 900, 480), (1200, 600, 1200, 600), (720, 470, 720, 470), (420, 580, 425, 580), (1650, 400, 1650, 400), (1700, 900, 1700, 900), (1650, 50, 1650, 50), (2400, 500, 2400, 500)], float)
def move(q): d = np.c_[PX[:, 0] / 10 - 85, 50 - PX[:, 1] / 10]; w = 1 / (((q[:, None] - d[None]) ** 2).sum(-1) + .6) ** 1.6; return (w[..., None] * (PX[None, :, 2:] - PX[None, :, :2]) * [.1, -.1]).sum(1) / w.sum(1)[:, None]
def L(p):
    p = np.array(p, float); q = p.reshape(-1, 2); w = 1 / (((q[:, None] - SHIFT[None, :, :2]) ** 2).sum(-1) + 9) ** 1.5; return (q + (w[..., None] * SHIFT[None, :, 2:]).sum(1) / w.sum(1)[:, None] - O + move(q + (w[..., None] * SHIFT[None, :, 2:]).sum(1) / w.sum(1)[:, None] - O)).reshape(p.shape)
way = lambda i, h=None: L(W[i if "/" in str(i) else f"way/{i}"]["geom"][0]["pts"]); T = np.load(HERE + "/terrain.npz")
for c, k in {"#cbbfa6": 5, "#b9ad97": 5, "#e9dfcb": 12, "#e3cfa6": 12, "#d9b98c": 12, "#efeae0": 12}.items(): KIND.setdefault(c, k)
RUBBLE, RUBBLE2, LIME, CREAM, SAND = "#b9ad97", "#cbbfa6", "#e9dfcb", "#e3cfa6", "#d9b98c"


from scipy.ndimage import map_coordinates
SCAN = {k: v for k, v in np.load(HERE + "/from-scan.npz").items()}
PLANE = json.load(open(HERE + "/scan-fit.json")) if os.path.exists(HERE + "/scan-fit.json") else [0, 0, 0]
def lift(x, y):
    """The photos alone gave heights that lean 1.3 degrees; the scan (fit_scan.py) gives this plane. It fades out over 24 m outside the walls."""
    x, y = np.asarray(x, float), np.asarray(y, float); f = 1 - np.clip(shapely.distance(RP, shapely.points(x, y)) / 24, 0, 1); f = f * f * (3 - 2 * f); r = (PLANE[0] + PLANE[1] * x + PLANE[2] * y) * f; return r if r.shape else float(r)


def town(x, y):
    """The terrain of the town scene (GEDTM30, 10 m cells), as heights above z = 0."""
    g = (np.asarray(x, float) + O[0] - T["x0"]) / T["cell"], (np.asarray(y, float) + O[1] - T["y0"]) / T["cell"]; h = T["h"]; i = np.clip(np.floor(g[0]).astype(int), 0, h.shape[1] - 2); j = np.clip(np.floor(g[1]).astype(int), 0, h.shape[0] - 2); fx, fy = g[0] - i, g[1] - j
    a, b, c, d = h[j, i], h[j, i + 1], h[j + 1, i + 1], h[j + 1, i]; return np.where(fx + fy <= 1, a + fx * (b - a) + fy * (d - a), c + (1 - fx) * (d - c) + (1 - fy) * (b - c)) - DATUM


RING = L([(136, 2), (144, 10), (151, 16), (155, 19), (160, 22), (165, 25), (172, 24), (177, 30), (182, 30), (187, 32), (197, 27), (207, 21), (214, 19), (228, 16), (246, 9), (252, 6), (259, -2), (264, 2), (266, 7), (264, 12), (258, 15), (254, 16), (251, 39), (256, 40), (261, 44), (256, 48), (250, 47), (248, 57), (246, 63), (243, 68),
          (249, 73), (242, 78), (237, 78), (234, 74), (226, 74), (214, 69), (208, 66), (198, 65), (182, 64), (182, 66), (176, 66), (176, 62), (163, 60), (155, 55), (147, 48), (145, 49), (142, 46), (144, 44), (135, 33), (133, 35), (129, 29), (132, 27), (129, 20), (124, 20), (123, 13), (126, 8), (129, 6)])
RP = Polygon(RING); LOWER = Polygon(L([(259, -2), (266, -22), (330, 0), (376, 27), (378, 45), (356, 78), (277, 87), (249, 74)]))
# ground inside: x, y, z (M unless noted)
IN = [(140, 24, 21.4), (149, 40, 23.5), (153, 36, 24), (166, 54, 25), (177, 57, 25.6), (168, 29, 22.2), (152, 22, 19.5), (147, 20, 18), (136, 20, 19), (160, 34, 23), (166, 40, 24), (176, 33, 25.5), (180, 35, 27), (188, 38, 28.5), (178, 50, 27.5), (190, 50, 29.5), (193, 45, 29.8), (194, 56, 32.3), (187, 59, 28), (200, 34, 28.5),
      (190, 33, 26), (199, 28, 25), (207, 23, 24), (215, 21, 23), (228, 18, 22.5), (247, 14, 21.5), (240, 16, 22), (248, 25, 26), (247, 33, 30), (246, 44, 34), (243, 58, 34), (240, 67, 33.5), (228, 70, 33.5), (215, 66, 33), (205, 62, 32.5), (222, 48, 39.6), (229, 50, 40.3), (234, 50, 38.5), (222, 37, 35.5), (214, 48, 37), (212, 34, 29.5), (228, 27, 27), (238, 27, 27),
      (232, 40, 36), (225, 58, 35.5), (206, 46, 33), (125.5, 14, 15), (128, 8, 15), (133, 5, 14.5), (261, 6, 14.5), (257, 44, 24)]
# foot of the walls outside (M; the north-west ones +-3)
OUT = [(146, 9, 13.5), (155, 15, 15), (163, 21, 17), (173, 22, 17.5), (187, 30, 22), (207, 18, 20), (228, 13, 19.5), (246, 6, 17.5), (257, -4, 13), (268, 7, 13.5), (264, 15, 14), (256, 20, 17), (254, 35, 18), (263, 44, 22), (252, 52, 21), (249, 66, 23), (250, 75, 22), (240, 80, 24), (232, 77, 29), (216, 72, 28), (203, 68, 26), (188, 67, 20), (175, 69, 16), (160, 61, 14.5),
       (148, 52, 13), (141, 48, 10), (134, 38, 9.5), (127, 30, 9), (122, 22, 10), (120, 14, 11), (127, 3, 11), (137, 0, 12)]


def idw(P, x, y, p=3.): t = np.array(P, float); t[:, :2] = L(t[:, :2]); d = np.hypot(np.ravel(x)[:, None] - t[:, 0], np.ravel(y)[:, None] - t[:, 1]); w = 1 / (d + .5) ** p; return (w * t[:, 2]).sum(1) / w.sum(1)


# the slope in front of the sign (M: the short legs of its frame stand about 2 m under the letters)
for _x, _y, _z in ((144, 63, 9.4), (142, 65, 8.6), (136, 54, 9.), (130, 44, 8.8), (132, 42, 9.4), (139, 61, 7.), (127, 48, 7.)): OUT.append((_x, _y, _z + .72 * float(shapely.distance(RP, Point(*L([(_x, _y)])[0])))))


def ground(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); s = x.shape; q = shapely.points(x.ravel(), y.ravel()); d = shapely.distance(RP, q); t = town(x.ravel(), y.ravel()); r = t.copy(); k = d <= 0
    if k.any():          # inside: the ground of the scan (roofs and walls opened away), less the plane that build() adds to all heights
        a, b = np.clip((x.ravel()[k] - SCAN["x0"]) / SCAN["s"], 0, SCAN["z"].shape[1] - 1.01), np.clip((SCAN["y0"] - y.ravel()[k]) / SCAN["s"], 0, SCAN["z"].shape[0] - 1.01); r[k] = map_coordinates(SCAN["z"].astype(float), [b, a], order=1) - (PLANE[0] + PLANE[1] * x.ravel()[k] + PLANE[2] * y.ravel()[k])
    k = (d > 0) & (d < 45)
    if k.any(): o = idw(OUT, x.ravel()[k], y.ravel()[k], 4.) - .72 * d[k]; f = np.clip((d[k] - 4) / 16, 0, 1); r[k] = np.maximum(o, t[k] * f + np.minimum(o, t[k]) * (1 - f))
    return r.reshape(s) if s else float(r[0])


kit.ground = ground; prism0 = kit.prism


def seq(p, *zs, step=3.): return dense(p, *zs, step=step)


def wall(N, pts, top, color=RUBBLE, t=1., cap_c=TILE, cap_h=.55, over=.22, ragged=0., sink=.8, seed=0, zmin=None):
    """A wall on a polyline: the foot follows the ground on both sides; a small tile roof, or a broken top."""
    p, z = seq(pts, top, step=1.6 if ragged else 3.); n = len(p); e = np.gradient(p, axis=0); e /= np.linalg.norm(e, axis=1)[:, None]; m = np.c_[e[:, 1], -e[:, 0]]; a, b = p + m * t / 2, p - m * t / 2; rs = np.random.default_rng(seed)
    if ragged: z = z + rs.uniform(-ragged, ragged * .5, n)
    fa, fb = ground(*(a + m * .8).T) - sink, ground(*(b - m * .8).T) - sink; f = np.minimum(np.minimum(fa, fb), z - .5); f = f if zmin is None else np.minimum(f, zmin)
    A0, A1, B0, B1 = np.c_[a, f], np.c_[a, z], np.c_[b, f], np.c_[b, z]; out = []
    for i in range(n - 1): out += [[A0[i], A0[i + 1], A1[i + 1]], [A0[i], A1[i + 1], A1[i]], [B0[i + 1], B0[i], B1[i]], [B0[i + 1], B1[i], B1[i + 1]], [A1[i], A1[i + 1], B1[i + 1]], [A1[i], B1[i + 1], B1[i]]]
    out += [[B0[0], A0[0], A1[0]], [B0[0], A1[0], B1[0]], [A0[-1], B0[-1], B1[-1]], [A0[-1], B1[-1], A1[-1]]]; add(N, out, color)
    if cap_c and not ragged:
        c, d, r = np.c_[a + m * over, z - .05], np.c_[b - m * over, z - .05], np.c_[p, z + cap_h]; add(N, [q for i in range(n - 1) for q in ([c[i], c[i + 1], r[i + 1]], [c[i], r[i + 1], r[i]], [d[i + 1], d[i], r[i]], [d[i + 1], r[i], r[i + 1]])] + [[d[0], c[0], r[0]], [c[-1], d[-1], r[-1]]], cap_c)


def wing(N, outer, inner, eo, ei, zr, wall_o=LIME, wall_i=CREAM, roof=TILE, over=.4, ends=(True, True), win_o=2, zf=None, split=.5):
    """A curved range between two lines of equal length: outer wall, inner wall, a ridge between them."""
    o, i = L(outer), L(inner); m = len(o); eo, ei, zr = (np.broadcast_to(np.asarray(v, float), m) for v in (eo, ei, zr)); r = o * (1 - split) + i * split; w = i - o; w = w / np.linalg.norm(w, axis=1)[:, None]
    fo = np.minimum(ground(*(o - w * 1.).T), ground(*o.T)) - 2.4; fi = ground(*(i + w * .8).T) - 2.2; 
    for f, c in ((fo, o - w * .5), (fi, i + w * .5)):           # between two points of the plan the ground can be lower: take the lowest of both neighbouring stretches
        g = [min(float(ground(*(c[k] + (c[k + 1] - c[k]) * s))) for s in np.linspace(0, 1, 9)) - 1. for k in range(m - 1)]; f[:-1] = np.minimum(f[:-1], g); f[1:] = np.minimum(f[1:], g)
    for k in (0, -1): e = min(float(ground(*(o[k] + (i[k] - o[k]) * s))) for s in np.linspace(-.1, 1.1, 9)) - 1.; fo[k], fi[k] = min(fo[k], e), min(fi[k], e)
    fo = np.minimum(fo, eo - 1); fi = np.minimum(fi, ei - 1); q = lambda A, B, C, D: [[A, B, C], [A, C, D]]
    P = lambda p, z: np.c_[p, z]; so = (zr - eo) / np.linalg.norm(r - o, axis=1); si = (zr - ei) / np.linalg.norm(i - r, axis=1); a, b = P(o - w * over, eo - so * over), P(i + w * over, ei - si * over); R = P(r, zr); fl = []; O0, O1, I0, I1 = P(o, fo), P(o, eo), P(i, fi), P(i, ei)
    sgn = np.sign((o[1] - o[0]) @ np.array([[0, 1], [-1, 0]]) @ (i[0] - o[0])); F = lambda t: t if sgn > 0 else [x[::-1] for x in t]
    for k in range(m - 1):
        add(N, F(q(O0[k], O0[k + 1], O1[k + 1], O1[k])), wall_o); add(N, F(q(I0[k + 1], I0[k], I1[k], I1[k + 1])), wall_i); t = F(q(a[k], a[k + 1], R[k + 1], R[k]) + q(b[k + 1], b[k], R[k], R[k + 1])); add(N, t, roof); add(N, [(np.array(x) - [0, 0, .12])[::-1] for x in t], WOOD); ridge(N, R[k], R[k + 1], TILE2, .15)
        d = o[k + 1] - o[k]; ln = np.linalg.norm(d); n = np.array([d[1], -d[0]]) / ln * sgn; c = max(1, int(ln / 4.5))
        for j in range(c):
            for h in range(win_o):
                s = (j + .5 + .22 * (h % 2)) / c; z = eo[k] - 1.5 - 3.1 * h
                if z > fo[k] + 2.5: x = o[k] + d * s; panel(N, x, n, .95, z - .45, z + .25, FRAME, .04); panel(N, x, n, .7, z - .35, z + .15, DARK, .07)
        d = i[k + 1] - i[k]; ln = np.linalg.norm(d); n = np.array([-d[1], d[0]]) / ln * sgn; c = max(1, int(ln / 3.6))
        for j in range(c):
            x = i[k] + d * (j + .5) / c; g = float(ground(*(x + n))); h = ei[k] - g
            if h > 2.2: panel(N, x, n, 1.0, g - .1 if j % 2 else g + .9, g + min(2.1, h - .3), WOOD if j % 2 else DARK, .06)
    for k, s in ((0, -1), (m - 1, 1)):
        if ends[0 if k == 0 else 1]: t = q(O0[k], I0[k], I1[k], O1[k]) + [[O1[k], I1[k], P(r, zr)[k] - [0, 0, .05]]]; add(N, t if (s > 0) == (sgn > 0) else [x[::-1] for x in t], wall_o)


def tower(N, p, eave, apex, color=LIME, roof=TILE, over=.35, k=.55, kz=.33, slit=(), zf=None):
    p = ccw(L(p)); zf = foot(p, .8) if zf is None else zf; prism(N, p, zf, eave, color); prism(N, grow(p, .12), eave - .3, eave, FRAME); bellcast(N, grow(p, over), eave, apex, roof, k, kz, False)
    for a, b, n in edges(p):
        for z in slit: panel(N, (a + b) / 2, n, .8, z - .1, z + 1.1, FRAME, .04); panel(N, (a + b) / 2, n, .5, z, z + 1., DARK, .07)
    return p


def west():
    # M: eaves 23.5-24.5, ridges 27.3-28.4; the outer foot from the photo
    wing("north_range", [(129, 11), (128, 16), (129, 20), (132, 27), (135, 33), (144, 44), (146, 47), (155, 55), (163, 60)], [(135, 16), (135, 18), (135, 20.5), (137, 24.5), (140, 30.5), (147.5, 41), (150, 43.5), (158, 51), (166, 56)], [23.8, 23.8, 23.8, 23.8, 23.6, 23.8, 24, 24.6, 25.2], [23.5, 23.5, 23.5, 23.5, 23.8, 24.5, 24.8, 25.5, 26.4], [27.2, 27.2, 27.2, 27.2, 27.2, 27.4, 27.6, 28.6, 29.4])
    for N, p, e, s in (("tower_n1", [(145.2, 50), (141.2, 46.2), (143.9, 43.6), (147.6, 47.6)], 23.2, 12.5), ("tower_n2", [(132.8, 36), (128.4, 29.4), (131.8, 26.8), (135.4, 33)], 23.4, 11.)):          # two wall towers under one roof slope with the range (M: outer eave)
        q = ccw(L(p)); zf = min(foot(q), s); mid = q.mean(0); inn = L([(150, 37)])[0] - mid; inn /= np.linalg.norm(inn); h = lambda x: e + .8 * np.maximum(((x - q) @ inn).max(1) * 0 + ((x - mid) @ inn) + 2.2, 0)
        prism(N, q, zf, e, LIME); g = grow(q, .35); z = e - .1 + .95 * ((g - mid) @ inn + 2.6); z = np.clip(z, e - .4, 27.3); add(N, [[[*g[0], z[0]], [*g[1], z[1]], [*g[2], z[2]]], [[*g[0], z[0]], [*g[2], z[2]], [*g[3], z[3]]]], TILE)
        for a, b, n in edges(q):
            up = e + np.clip(.95 * ((np.array([a, b]) - mid) @ inn + 2.6) - .25, 0, 9); add(N, [[[*a, e], [*b, e], [*b, up[1]]], [[*a, e], [*b, up[1]], [*a, up[0]]]], LIME)
            for z in (e - 2, e - 6): panel(N, (a + b) / 2, n, 1.1, z - .1, z + .9, FRAME, .04); panel(N, (a + b) / 2, n, .8, z, z + .8, DARK, .07)
        if N == "tower_n2":
            for a, b, n in edges(q):
                if n @ inn < -.5: c = (a + b) / 2; t = (b - a) / 2; add(N, [[[*(c - t + n * .02), e - 3.3], [*(c - t + n * .7), e - 4], [*(c + t + n * .7), e - 4]], [[*(c - t + n * .02), e - 3.3], [*(c + t + n * .7), e - 4], [*(c + t + n * .02), e - 3.3]]], TILE)
    wing("ne_range", [(163, 60), (170, 61.2), (176.4, 62.2)], [(166, 56), (171, 57), (177.2, 58)], [25.2, 26.6, 28.], [26.4, 27.6, 28.4], [29.6, 30.2, 30.6])
    house("west_tower", L([(133, 9), (143.6, 9.4), (143.2, 16.2), (133, 16)]), 24, 28.4, LIME, TILE, hipk=.75, win=False, chim=1, zf=11.5); slits("west_tower", L([(133, 9), (143.6, 9.4), (143.2, 16.2), (133, 16)]), (17., 21.2), w=.8, h=.9)
    wing("south_range", [(143.4, 13.6), (151, 16), (155, 19), (160, 22)], [(141, 19), (149.8, 21.2), (153.6, 23.4), (157.6, 26)], [23.6, 23.4, 23.4, 24.2], [22.8, 22.8, 23., 23.6], [26.6, 26.6, 26.8, 26.8], RUBBLE2, CREAM)
    house("gable_house", L([(155.2, 20), (159.4, 22.8), (157.4, 26), (153.2, 23.2)]), 25.4, 28.6, CREAM, TILE, win=False, chim=0)
    q = ccw(L([(165, 25), (172, 23.6), (177.4, 30.2), (169, 28.6)])); prism("tri_tower", q, 16.2, 27.4, LIME); prism("tri_tower", grow(q, .1), 23.6, 23.95, "#b8654a", top=True); g = grow(q, .45); ap = [*L([(170.6, 27.4)])[0], 32.6]        # M: eave 27.4, top 32.6
    add("tri_tower", [[[*a, 27.3], [*b, 27.3], ap] for a, b in zip(g, np.roll(g, -1, 0))], TILE); add("tri_tower", cap(g, 27.3, False), WOOD); [ridge("tri_tower", [*a, 27.3], ap) for a in g]
    for a, b, n in edges(q):
        for s in (.35, .65): panel("tri_tower", a + (b - a) * s, n, .7, 25., 26.1, DARK, .06)
    c = L([(173.2, 29.5)])[0]; panel("tri_tower", c, (-.18, 1), 1.2, float(ground(*(c + [0, 1]))) - .1, 24.9, DARK, .07, .5)
    # west bastion: round, open, on the rock (M: top 20-21, foot 11-13)
    wall("west_bastion", L([(137.6, 7.6), (136.4, 2.4), (132, 4), (129, 6), (126, 8), (124.6, 10), (123.4, 13), (123.4, 17), (124.4, 20), (129, 20)]), [20.6, 20.6, 20.4, 20.2, 20, 20, 20, 20, 20.4, 21], RUBBLE2, 1.1, None, seed=2)
    house("small_bastion", L([(133.2, 3.2), (136.6, 2.2), (138.4, 9), (135.2, 9)]), 20.4, 22.2, LIME, TILE, win=False, chim=0, zf=11.)


def houses():
    S = json.load(open(HERE + "/houses.json")); K = {"house_b": LIME, "house_e": SAND, "bell_house": LIME}                 # roofs traced on the scan (from_scan.py), heights from the scan
    dz = lambda p: float(lift(*np.mean(p, 0)))
    for s, (n, h) in enumerate(S.items()):
        if n.startswith("house") or n == "bell_house": p = grow(np.array(h["p"]), -.3); house(n, p, h["eave"] - dz(p) + .15, max(h["ridge"], h["eave"] + 1.2) - dz(p), K.get(n, CREAM), TILE, over=.3, chim=int(s in (0, 3)), seed=s, frame=FRAME)
    house("north_house", L(way(1510389180) + O), 36., 38.9, RUBBLE2, TILE, over=.4, chim=0, seed=11, frame=FRAME)
    for n in ("barn_s", "barn_n"):             # two open barns against the rock: roof on posts
        p = np.array(S[n]["p"]); e, r = S[n]["eave"] - dz(p), S[n]["ridge"] - dz(p)
        q = quadify(grow(p, -.4)); q = np.roll(q, -1, 0) if np.linalg.norm(q[1] - q[0]) < np.linalg.norm(q[2] - q[1]) else q; u = (q[1] - q[0]); v = q[2] - q[1]; w = v / np.linalg.norm(v); l = u / np.linalg.norm(u); r0, r1 = (q[0] + q[3]) / 2 - l * .5, (q[1] + q[2]) / 2 + l * .5; Q = [q[0] - w * .5 - l * .5, q[1] - w * .5 + l * .5, q[2] + w * .5 + l * .5, q[3] + w * .5 - l * .5]
        f = [[[*Q[0], e - .4], [*Q[1], e - .4], [*r1, r]], [[*Q[0], e - .4], [*r1, r], [*r0, r]], [[*Q[2], e - .4], [*Q[3], e - .4], [*r0, r]], [[*Q[2], e - .4], [*r0, r], [*r1, r]]]; add(n, f, TILE); add(n, [np.array(t)[::-1] - [0, 0, .12] for t in f], WOOD); ridge(n, [*r0, r], [*r1, r])
        for s in (0, .33, .67, 1):
            for c in (q[0] + u * s, q[3] + u * s): prism(n, rect(c, .28, .28, 0), float(ground(*c)) - .8, e, WOOD, top=False)
    q = ccw(L([(204.4, 34.6), (210.2, 31.6), (208, 27.6), (202.4, 30.4)])); prism("shed", q, foot(q), 31.2, RUBBLE2, top=False); add("shed", cap(grow(q, .4), 31.3), SHINGLE); add("shed", cap(grow(q, .4), 31.2, False), WOOD)
    k = L([(156.8, 45.6)])[0]; g = float(ground(*k)); bellcast("kiosk", rect(k, 4.2, 4.2, 30), g + 2.6, g + 4.2, TILE, .5, .5, False); [prism("kiosk", rect(c, .18, .18, 0), g - .8, g + 2.7, WOOD, top=False) for c in rect(k, 3.4, 3.4, 30)]


def ruins():
    seen = 0
    for i, v in W.items():
        n = int(i.split("/")[1]); g = v["geom"][0]
        if not (1510513172 <= n <= 1510513266 or n in (1510389179, 270533058, 1330349322, 1510389177, 1510389178) or i in ("relation/20659880",)) or n in range(1510513221, 1510513235) or n in (1510513235, 1510513239, 1510513240, 1510513241, 1510513186, 1510513189, 1510513187) or ("building" not in v["tags"] and n != 270533058): continue
        p = L(g["pts"]); a = Polygon(p) if len(p) > 3 else None
        if a is None or not a.is_valid: a = shapely.make_valid(Polygon(p)) if len(p) > 3 else None
        if a is None: continue
        a = big(a) if a.geom_type != "Polygon" else a; seen += 1; low = n in (270533058, 1330349322); rs = np.random.default_rng(n % 1000); h = 1.0 if low else 2.4
        if 2 * a.area / a.length < 1.3 and not low:                                    # OSM draws the wall itself
            c = np.array(a.exterior.coords)[:-1]; z = ground(*c.T); c = ccw(c); z = ground(*c.T); top = z.max() * .35 + z * .65 + h * rs.uniform(.6, 1.15, len(c)); add("ruins", loft([at(c, z - .8), at(c, top)]), RUBBLE2); add("ruins", [[[*x, top[np.hypot(*(c - x).T).argmin()]] for x in np.array(t.exterior.coords)[:3][::1 if t.exterior.is_ccw else -1]] for t in shapely.constrained_delaunay_triangles(Polygon(c)).geoms], RUBBLE2)
        else: c = np.array(a.exterior.coords); wall("ruins", c, ground(*c.T) + h, RUBBLE2, .6, None, ragged=.15 if low else .7, seed=n % 1000)
    print("ruins", seen)


def ring():
    wall("south_wall", L([(177, 30.2), (182, 30), (185, 31), (187, 32), (197, 27.4), (207, 21), (214, 19), (228, 16), (246, 9.6)]), [28.2, 28.8, 29.1, 29.3, 29.4, 29.2, 28.4, 26.6, 25.6], RUBBLE2, 1.3)                                        # M
    c = L([(219.5, 17.8)])[0]; panel("south_wall", c, (-.21, -.98), 1.5, 24.2, 26.2, "#7a3b2c", .75)
    q = tower("arms_tower", [(245.6, 8.6), (251, 6.8), (253.4, 13), (247.4, 15.4)], 31.2, 35.5, LIME, slit=(24.4, 28.2), zf=15.5); c = (q[2] + q[3]) / 2; panel("arms_tower", c, c - q.mean(0), 2.2, 21., 24., DARK, .08, .5)                       # M
    wall("great_barbican", L([(255, 5), (259, -2), (262, 0), (264, 2), (266, 5), (266, 9), (264.6, 11.6), (262, 13.6), (258, 15), (254, 15.4)]), [23, 22.8, 22.6, 22.4, 22.2, 22.4, 22.8, 23.2, 23.6, 24], LIME, 1.4, TILE, .4)                  # M: top 22-23, foot 13.5
    q = ccw(L([(252, 6), (255.4, 5), (257.4, 11), (258, 15), (254.6, 15.4), (253, 10.4)])); prism("gate_house", q, foot(q), 25.6, LIME); g = grow(q, .35); add("gate_house", [[[*a, 25.5], [*b, 25.5], [*L([(254.4, 10)])[0], 28.8]] for a, b in zip(g, np.roll(g, -1, 0))], TILE); add("gate_house", cap(g, 25.5, False), WOOD)
    # east wall: the southern half has a covered timber walk inside (M: roof 29.4 to 32.5)
    p, zt = seq(L([(254.6, 15.6), (252.9, 27), (251.2, 39)]), [29, 30, 31.6], step=2.4); wall("east_wall", p, zt - .3, LIME, 1.2, None); e = p[-1] - p[0]; e /= np.linalg.norm(e); n = np.array([e[1], -e[0]]); a, b = p + n * .9, p - n * 2.; f = []
    for i in range(len(p) - 1): f += [[[*a[i], zt[i] + .1], [*a[i + 1], zt[i + 1] + .1], [*b[i + 1], zt[i + 1] - .5]], [[*a[i], zt[i] + .1], [*b[i + 1], zt[i + 1] - .5], [*b[i], zt[i] - .5]]]
    m = np.c_[(a * .35 + b * .65), zt + .95]; f = [t for i in range(len(p) - 1) for t in ([[*a[i], zt[i] - .1], [*a[i + 1], zt[i + 1] - .1], m[i + 1]], [[*a[i], zt[i] - .1], m[i + 1], m[i]], [[*b[i + 1], zt[i + 1] + .1], [*b[i], zt[i] + .1], m[i]], [[*b[i + 1], zt[i + 1] + .1], m[i], m[i + 1]])]; add("east_wall", f, TILE); add("east_wall", [np.array(t)[::-1] - [0, 0, .1] for t in f], WOOD)
    w0, w1 = p - n * .6, p - n * 1.9
    for i in range(len(p) - 1): z0, z1 = zt[i] - 2.4, zt[i + 1] - 2.4; t = [[[*w0[i], z0], [*w0[i + 1], z1], [*w1[i + 1], z1]], [[*w0[i], z0], [*w1[i + 1], z1], [*w1[i], z0]]]; add("east_wall", [x[::-1] for x in t] + [(np.array(x) - [0, 0, .15]).tolist() for x in t], LIGHTWOOD)
    for i in range(len(p)): prism("east_wall", rect(w1[i], .16, .16, 0), zt[i] - 2.6, zt[i], WOOD, top=False); add("east_wall", [[[*w0[i], zt[i] - 4], [*(w0[i] + e * .15), zt[i] - 4], [*w1[i], zt[i] - 2.4]], [[*w1[i], zt[i] - 2.4], [*(w0[i] + e * .15), zt[i] - 4], [*w0[i], zt[i] - 4]]], WOOD)
    wall("east_wall", L([(250, 47), (248, 57), (246, 63), (244, 66), (242.6, 69)]), [38.4, 38, 37.6, 37.4, 37], RUBBLE, 1.4, TILE, .3)
    q = ccw(L([(249.6, 47.6), (250.8, 38.6), (256.4, 39.4), (261.4, 44), (256.2, 48.6)])); prism("pent_tower", q, 15.5, 37.6, LIME); prism("pent_tower", grow(q, .12), 33.2, 33.5, FRAME); g = grow(q, .45); ap = [*L([(256.2, 43.4)])[0], 43.9]                     # M: band 33, eave 37.6, top 43.9
    add("pent_tower", [[[*a, 37.5], [*b, 37.5], ap] for a, b in zip(g, np.roll(g, -1, 0))], TILE); add("pent_tower", cap(g, 37.5, False), WOOD); [ridge("pent_tower", [*a, 37.5], ap) for a in g]
    for a, b, n in edges(q): panel("pent_tower", (a + b) / 2, n, .8, 34.8, 35.8, DARK, .06)
    c = (q[np.argmin(q[:, 0])] + q[np.argsort(q[:, 0])[1]]) / 2; panel("pent_tower", c, (-1, -.1), 1.3, 34., 36.2, "#7a3b2c", .1)
    wall("north_wall", L([(198, 64.6), (208, 66), (214, 69), (219, 71), (226, 73.6), (234, 73.8), (238, 72)]), [35.4, 35.8, 36.4, 36.8, 37.2, 37, 36.6], RUBBLE2, 1.2, None, ragged=.5, seed=5)                                                     # M
    for p in ([(214.8, 70), (216.4, 72.2)], [(222, 73), (225.6, 74.4)]): c = L([np.mean(p, 0)])[0]; panel("north_wall", c, (-.38, .92), 3., 33.6, 34.4, TILE, .5)
    wall("north_ruin", L([(176.4, 58), (176.2, 66), (182, 66), (182, 63.4), (190, 64), (198, 64.6)]), [29, 28.6, 27.4, 28.6, 31.6, 33.6], "#bda58c", 1.1, None, ragged=1.1, seed=8)
    g = L([(238.4, 72), (242, 69.4), (248.6, 73.2), (242, 78), (241, 76), (238.4, 72)]); wall("gothic_tower", g, [33, 31, 30, 34, 33, 33], RUBBLE2, 1.3, None, ragged=1.6, seed=3)
    for c, h in ((L([(248.4, 73.4)])[0], 39.6), (L([(242, 77.4)])[0], 36.8)): q = rect(c, 2.6, 1.8, 35); z = foot(q); add("gothic_tower", loft([at(q, z), at(scale(q, .8), z + (h - z) * .6), at(scale(q, .22), h)]) + cap(scale(q, .22), h), RUBBLE2)
    wall("hall_ruin", L([(234.2, 74), (236, 78.8), (240.6, 76.4)]), 33.5, RUBBLE2, .9, None, ragged=1., seed=4)


def lower():
    gz = lambda p, h: ground(*(L(p)).T) + h
    p = [(259.6, -2.4), (262, -10), (264.8, -17)]; wall("lower_wall", L(p), np.maximum(gz(p, 3.4), [15.2, 9.6, 6.6]), LIME, .9)                                  # M at three points
    p = [(265.2, -20.4), (266, -23), (287, -18.4), (305, -12.4), (327, 2.4), (349, 14.5), (373.6, 27), (375, 32)]; wall("lower_wall", L(p), gz(p, 4.2), RUBBLE2, .9)             # E: height
    q = ccw(L([(264.2, -16.6), (265.6, -16.8), (266.4, -20.8), (264.8, -20.6)])); z = float(ground(*q.mean(0))); prism("sally_gate", q, z - 1, z + 4, LIME); c = q.mean(0); n = np.array([-1, -.12]); panel("sally_gate", c + n * .8, n, 2.4, z - .2, z + 2.9, WOOD, .1, .5); add("sally_gate", cap(grow(q, .3), z + 4.05), TILE)
    p = [(375, 41), (374, 50), (368, 64), (360, 74), (354, 79), (338, 83), (301, 84), (277, 87), (264, 90), (257, 79), (249, 73.4)]; wall("lower_north_wall", L(p), gz(p, 2.6), RUBBLE2, .9, None, ragged=.35, seed=6)            # E
    q = ccw(way(340191743)); z = float(ground(*q.T).min()); tower("bathory_tower", q + O, z + 8.4, z + 13.6, LIME, slit=(z + 5.6,)); c = q.mean(0)                                                                               # A: height
    for s in (-1, 1): panel("bathory_tower", c + np.array([s * 5.02, 0]), (s, 0), 3., z - .2, z + 3.6, DARK, .12, .5)


def surface():
    """Fine ground of the citadel: rock, grass, paths; it ends inside the terrain of the town."""
    area = RP.buffer(26); x0, y0, x1, y1 = area.bounds; s = 1.6; X, Y = np.meshgrid(np.arange(x0, x1 + s, s), np.arange(y0, y1 + s, s)); Zt = town(X, Y); d = shapely.distance(RP, shapely.points(X, Y)); Z = ground(X, Y); rs = np.random.default_rng(4); nz = rs.uniform(-1, 1, X.shape)
    rk = shapely.distance(Polygon(L([(214, 38), (224, 34), (236, 36), (238, 52), (228, 60), (216, 58), (210, 48)])), shapely.points(X, Y)); Z = Z + np.where(rk < 3, nz * .45, 0) + np.where((d > 2) & (d < 16), nz * .35, 0)
    keep = d < 26; Z = np.where(d > 1, np.where(Z - Zt < .15, Zt - .6, Z), Z); path = shapely.unary_union([LineString(way(int(i.split("/")[1]))).buffer(1.3) for i, v in W.items() if v["tags"].get("highway") in ("footway", "steps", "path") and i.startswith("way") and len(v["geom"][0]["pts"]) > 1 and Polygon(RP).buffer(3).intersects(LineString(way(int(i.split("/")[1]))))]); court = Polygon(L([(139, 25), (148, 41), (160, 48), (166, 46), (168, 40), (180, 34.5), (188, 36), (188, 33), (177, 31), (166, 29), (158, 27)])); lawn = Polygon(L([(143.5, 24.5), (152, 36.5), (158, 31), (156.5, 28)]))
    A, B, C, D = (slice(None, -1), slice(None, -1)), (slice(None, -1), slice(1, None)), (slice(1, None), slice(1, None)), (slice(1, None), slice(None, -1)); P = np.stack([X, Y, Z], -1); ok = keep[A] & keep[B] & keep[C] & keep[D]
    t = np.concatenate([np.stack([P[A][ok], P[B][ok], P[C][ok]], 1), np.stack([P[A][ok], P[C][ok], P[D][ok]], 1)]); ins = shapely.contains_xy(RP, t[..., 0], t[..., 1]); mix = ins.any(1) & ~ins.all(1); extra = []
    for tri, s in zip(t[mix], ins[mix]):        # a triangle across the wall: one piece at each level, both end under the wall
        for side in (s, ~s):
            c = tri.copy(); zz = tri[side, 2].mean()
            for v in np.nonzero(~side)[0]: g = RP.exterior.interpolate(RP.exterior.project(Point(tri[v, :2]))); c[v] = [g.x, g.y, zz]
            extra.append(c)
    t = np.concatenate([t[~mix], np.array(extra)]); t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-3]; m = t.mean(1); q = shapely.points(m[:, 0], m[:, 1]); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; rk = shapely.distance(Polygon(L([(214, 38), (224, 34), (236, 36), (238, 52), (228, 60), (216, 58), (210, 48)])), q)
    e = .8; Gx, Gy = (ground(m[:, 0] + e, m[:, 1]) - ground(m[:, 0] - e, m[:, 1])) / (2 * e), (ground(m[:, 0], m[:, 1] + e) - ground(m[:, 0], m[:, 1] - e)) / (2 * e); slope = np.hypot(Gx, Gy)
    slow = sum(np.sin(m[:, 0] * a + p) * np.sin(m[:, 1] * b + p * 2) for a, b, p in ((.31, .27, 1), (.17, .43, 2), (.61, .53, 4))) / 3; k = np.full(len(t), 0); edge = np.abs(shapely.distance(RP.exterior, shapely.points(m[:, 0], m[:, 1]))) < 1.7; k[(slope + .5 * slow > 1.05) & ~edge] = 1; k[(rk < 2) & (slope + .8 * slow > .25)] = 1; k[shapely.contains(court, q) | shapely.contains(path, q)] = 2; k[shapely.contains(lawn, q)] = 3
    for i, c in enumerate(("#7d8f52", "#b7afa0", "#cdbf9f", "#6d9149")): add("surface", t[k == i], c)


def sign():
    """The letters RÂȘNOV on the north-west slope, on a steel frame (M: corners from B4 and B10 together, gaps 0.3 to 2 m: 22.5 m long, 4.5 m high, foot at 10.5). The circumflex and the comma are detached; a short strut holds each one."""
    a, b = np.array([142.4, 63.5]) - O, np.array([129.9, 44.6]) - O; K = float(np.linalg.norm(b - a)); u = (b - a) / K; n = np.array([-u[1], u[0]]); n = n if n @ [-1, .8] > 0 else -n; h = 4.5; q = K / 6 + .12; w = q * .8; g0 = 10.6; S = w * .27
    G = {"R": [[(0, 0), (S, 0), (S, h), (0, h)], [(0, h - S), (w, h - S), (w, h), (0, h)], [(w - S, h * .45), (w, h * .45), (w, h), (w - S, h)], [(0, h * .45), (w, h * .45), (w, h * .45 + S), (0, h * .45 + S)], [(w * .35, h * .45), (w - S * 1.1, 0), (w, 0), (w * .35 + S * 1.1, h * .45)]],
         "A": [[(0, 0), (S * 1.1, 0), (w / 2 + S * .5, h), (w / 2 - S * .5, h)], [(w - S * 1.1, 0), (w, 0), (w / 2 + S * .5, h), (w / 2 - S * .5, h)], [(w * .2, h * .22), (w * .8, h * .22), (w * .74, h * .22 + S * .8), (w * .26, h * .22 + S * .8)]],
         "S": [[(0, 0), (w, 0), (w, S), (0, S)], [(0, h - S), (w, h - S), (w, h), (0, h)], [(0, h / 2 - S / 2), (w, h / 2 - S / 2), (w, h / 2 + S / 2), (0, h / 2 + S / 2)], [(0, h / 2), (S, h / 2), (S, h), (0, h)], [(w - S, 0), (w, 0), (w, h / 2), (w - S, h / 2)]],
         "N": [[(0, 0), (S, 0), (S, h), (0, h)], [(w - S, 0), (w, 0), (w, h), (w - S, h)], [(0, h), (w - S * 1.2, 0), (w, 0), (S * 1.2, h)]], "O": [[(0, 0), (w, 0), (w, S), (0, S)], [(0, h - S), (w, h - S), (w, h), (0, h)], [(0, 0), (S, 0), (S, h), (0, h)], [(w - S, 0), (w, 0), (w, h), (w - S, h)]], "V": [[(0, h), (S * 1.1, h), (w / 2 + S * .5, 0), (w / 2 - S * .5, 0)], [(w, h), (w - S * 1.1, h), (w / 2 - S * .5, 0), (w / 2 + S * .5, 0)]]}
    c, top = w / 2, h + .25      # Â: a chevron above the A. Ș: a comma below the S.
    G["Â"] = G["A"] + [[(c - .34 * w, top), (c - .34 * w + .7 * S, top), (c, top + .45), (c, top + 1.)], [(c + .34 * w - .7 * S, top), (c + .34 * w, top), (c, top + 1.), (c, top + .45)]]
    G["Ș"] = G["S"] + [[(c - .45 * S, -.8), (c + .45 * S, -.8), (c + .45 * S, -.27), (c - .45 * S, -.27)], [(c - .7 * S, -1.37), (c - .3 * S, -1.37), (c + .45 * S, -.8), (c - .1 * S, -.8)]]
    P3 = lambda x, z, d: [*(a + u * x + n * d), g0 + z]
    for i, ch in enumerate("RÂȘNOV"):
        for s in G[ch]:
            x = np.array(s, float); x = x if Polygon(x).exterior.is_ccw else x[::-1]; f, r = [P3(i * q + p, z, .25) for p, z in x], [P3(i * q + p, z, 0) for p, z in x]; fl = np.dot(np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[:2], n) > 0
            t = [[f[0], f[1], f[2]], [f[0], f[2], f[3]], [r[0], r[2], r[1]], [r[0], r[3], r[2]]] + [q for k in range(4) for q in ([r[k], r[(k + 1) % 4], f[(k + 1) % 4]], [r[k], f[(k + 1) % 4], f[k]])]; add("sign", t if fl else [q[::-1] for q in t], "#f4f3ef")
    for i in range(13): c = a + u * (i * K / 12) - n * .2; prism("sign", rect(c, .16, .16, 0), min(float(ground(*c)) - .8, g0), g0 + h, "#8a8f93", top=False); d = c - n * 2.4; zg = float(ground(*d)); add("sign", [[[*c, g0 + h * .7], [*(c + u * .14), g0 + h * .7], [*d, zg - .4]], [[*d, zg - .4], [*(c + u * .14), g0 + h * .7], [*c, g0 + h * .7]]], "#8a8f93")
    for x, z0, z1 in ((q + w / 2, g0 + h, g0 + top + .75), (2 * q + w / 2, g0 - .6, g0)): prism("sign", rect(a + u * x - n * .2, .14, .14, 0), z0, z1, "#8a8f93")      # struts of the circumflex and of the comma
    for z in (0, .33, .66, 1): m = [a - u * .2 - n * .2, a + u * (K + .2) - n * .2]; prism("sign", ccw([m[0], m[1], m[1] - n * .12, m[0] - n * .12]), g0 + h * z - .06, g0 + h * z + .06, "#8a8f93")


def build():
    west(); houses(); ruins(); ring(); lower(); surface(); sign()
    for k in parts: parts[k] = [(np.concatenate([t[..., :2], t[..., 2:] + lift(t[..., 0], t[..., 1])[..., None]], -1), c) for t, c in parts[k]]
    kit.ground = lambda x, y: ground(x, y) + lift(x, y); return parts


def shell(x, y):
    """The surface under trees and roads around the citadel: terrain, or the fine ground where it is higher."""
    x, y = np.asarray(x, float), np.asarray(y, float); d = shapely.distance(RP, shapely.points(x, y)); t = kit.TOWN(x, y); return np.where(d < 24, np.where(d < 1, np.minimum(t, ground(x, y) - 1.5), np.maximum(t, ground(x, y) - .4)), t)


def for_town(path):
    """The model for the town scene: mesh, outline of the site, and a relief that stays under the ground of the model (docs/specs/mesh-landmarks.md)."""
    sys.path.insert(0, HERE + "/../../pipeline"); from pipeline.meshes import write_mesh; from scipy.ndimage import minimum_filter
    site = RP.buffer(6).union(LOWER).union(Polygon(np.array([(146, 64), (131, 41), (110, 50), (126, 78)]) - O)).buffer(1).buffer(-1).simplify(.3); assert site.geom_type == "Polygon"
    wood = shapely.unary_union([Polygon(p[0], p[1:]).buffer(0) for p in json.load(open(HERE + "/around.json"))["wood"]]); new = []         # outside the walls the slope takes the ground colours of the town scene
    for tri, c in parts["surface"]:
        m = tri.mean(1); q = shapely.points(m[:, 0], m[:, 1]); far = (shapely.distance(RP, q) > .5) & (c == "#7d8f52"); w = shapely.contains(wood, q); new += [(tri[~far], c), (tri[far & w], "#56784c"), (tri[far & ~w], "#9ea286")]
    parts["surface"] = [(a, c) for a, c in new if len(a)]
    s = 2.5; x0, y0, x1, y1 = RP.buffer(45).bounds; X, Y = np.meshgrid(np.arange(x0, x1, s), np.arange(y0, y1, s)); d = shapely.distance(RP, shapely.points(X, Y)); t, z = town(X, Y), ground(X, Y); z = np.where((d > 1) & (z - t < .15), t - .6, z)
    n = int(np.ceil(14.2 / s)); disc = np.hypot(*np.mgrid[-n:n + 1, -n:n + 1]) <= 14.2 / s; low = minimum_filter(z, footprint=disc, mode="nearest") - .4; write_mesh(path, parts, np.array(site.exterior.coords)[:-1], (x0, y0, s, np.where(d < 13, low, np.nan)))


OPEN = ("surface", "barn_s", "barn_n", "kiosk")      # a roof on posts: the hollow under it is wanted
if __name__ == "__main__":
    from around import surroundings
    build(); lw = LOWER
    if "--town" in sys.argv: for_town(HERE + "/../../towns/rasnov/overrides/cetatea-rasnov.npz"); sys.exit(print(sum(len(t) for p in parts.values() for t, _ in p), "triangles for the town"))
    kit.shell = shell
    skip = [i for i, v in W.items() if "building" in v["tags"] and Polygon(RP).union(lw).buffer(4).contains(Point(way(i).mean(0)))]
    surroundings(kit, HERE + "/around", town, 655.47 + DATUM, RP.buffer(5).union(lw).union(Polygon(L([(147, 60), (131, 38), (104, 50), (122, 84)]))), skip, trees_out=HERE + "/site/trees.json"); export(HERE + "/site/cetatea-rasnov.glb")
    print(sum(len(t) for p in parts.values() for t, _ in p), "triangles"); 
    if "--proof" in sys.argv:
        for n in ("sign", "pent_tower", "north_range"): parts[n] = [(t + [0, 0, 12 if n != "sign" else 4], c) for t, c in parts[n]]
    print("in the air:", {k: v for k, v in floating().items() if k not in OPEN} or "nothing")
