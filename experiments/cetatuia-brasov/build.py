"""Cetățuia Brașovului (the citadel on Straja hill). Writes site/cetatuia-1.glb and site/trees-1.json.

Plan: read in the near-vertical photo 5 (pixels below), put on its level by the solved camera (plan.at_z). Heights: solved points (points.json, plan.py), metres above
the road at the gate. M = measured in two or more photos, E = read by eye in one photo, A = assumed. North is +y, east is +x.
"""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "..", "monument_kit")]; os.chdir(H)
import numpy as np, shapely, kit, plan
from shapely import Polygon, LineString, Point
from shapely.ops import unary_union
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import cKDTree
from kit import *
DEBUG = "--debug" in sys.argv; LIFT = next((a.split("=")[1] for a in sys.argv if a.startswith("--lift=")), None)
PLASTER, BRICK, RUBBLE, COPING, PAVE = "#d9cfba", "#a5694f", "#a89a84", "#b1795f", "#a9a49a"; KIND.update({PLASTER: 4, BRICK: 5, RUBBLE: 5, COPING: 1, "#efe9dc": 4, "#8c3f30": 4}); WALL = "#efe9dc"; KIND.update({PAVE: 0, "#b4583f": 1})
WIDE, D = json.load(open("wide.json")), np.load("wide.npz")
def p5(pts, z): return np.array([plan.at_z(u, v) for u, v in zip(pts, np.broadcast_to(z, len(pts)))])
def smooth(a): a = np.clip(a, 0, 1); return a * a * (3 - 2 * a)
def idw(P, k=3):
    P = np.array(P, float); t = P[:, :2]
    def f(x, y): d = np.hypot(np.ravel(x)[:, None] - t[:, 0], np.ravel(y)[:, None] - t[:, 1]); w = 1 / (d + 1) ** k; return ((w * P[:, 2]).sum(1) / w.sum(1)).reshape(np.shape(x))
    return f

# ---------------------------------------------------------------- outlines and terrain
BAST = dict(   # outer line of the parapet from curtain to curtain, the closing points on the court side, top of the parapet along the line (M: north-west shoulder of each, tips), floor (E)
    ne=([(1180, 545), (1171, 530), (1155, 459), (905, 428), (883, 437), (896, 510), (922, 620), (945, 715), (1037, 715)], [(1045, 686), (1125, 690)], (4.6, 4.6, 4.6, 4.3, 4.3, 4.5, 4.8, 5.1, 5.1), 3.7),
    nw=([(1055, 1352), (945, 1383), (915, 1628), (1150, 1565), (1162, 1478), (1140, 1450)], [(1137, 1400), (1070, 1372)], (4.9, 4.9, 3.7, 3.2, 3.2, 3.3), 2.4),
    sw=([(1695, 1418), (1742, 1472), (1945, 1522), (1973, 1531), (1985, 1500), (1968, 1370), (1958, 1290), (1930, 1262), (1905, 1248)], [(1800, 1209), (1735, 1262), (1700, 1310), (1709, 1400)], (2.5, 2.5, 2.8, 2.8, 2.8, 3.1, 3.3, 3.3, 3.3), 1.3),
    se=([(1886, 545), (1932, 494), (2145, 484), (2183, 484), (2183, 505), (2145, 580), (2110, 660), (2085, 712), (2045, 747), (2024, 735)], [(1935, 712), (1900, 650), (1895, 565)], (4.0, 4.0, 4.1, 4.1, 4.1, 4.0, 3.7, 3.5, 3.4, 3.4), 2.4))
BP = {k: (p5(o, t), p5(c, f)) for k, (o, c, t, f) in BAST.items()}; BPOLY = {k: Polygon(ccw(np.r_[a, b])).buffer(0) for k, (a, b) in BP.items()}
COURTP = Polygon(ccw(p5([(1172, 536), (1385, 536), (1735, 552), (1890, 552), (1905, 600), (1940, 712), (2022, 738), (1986, 945), (1965, 1024), (1903, 1243), (1800, 1212), (1712, 1300), (1708, 1410), (1552, 1430), (1290, 1446), (1140, 1446), (1125, 1380), (1062, 1366), (1043, 1225), (1047, 1107), (1040, 1084), (1040, 700), (1120, 692)], 2.))).buffer(-.5, join_style="mitre")
RW = [(1262, 806), (1248.7, 846), (1210, 916), (1203, 1012), (1201, 1146.5), (1214, 1172.6), (1229, 1220), (1307, 1270.5), (1372.6, 1279), (1489, 1279)]; RWP = p5(RW, 5.)
MOUND = Polygon(ccw(np.r_[RWP, p5([(1480, 1225), (1520, 1180), (1500, 1100), (1500, 900), (1350, 850), (1300, 800)], 5.)])).buffer(0)
YARD_Z = 5.3                                                               # inner yard: the rim of its well is at 6.3 (M)
COURT = idw([(17, -27, .15), (17, -20, 1.0), (4, -26, 1.2), (-10, -25, 1.3), (-20, -14, 1.7), (-26, 2, 2.3), (-24, 14, 2.4), (-14, 22, 2.4), (0, 26, 2.2), (14, 18, 2.0), (22, 5, 1.8), (28, -6, 1.6), (27, -16, 1.2)])
MND = idw([(-2, 18, 3.6), (-8, 17, 4.6), (-19, 10, 5.0), (-23, 5, 5.1), (-22, -3, 4.5), (-16, -8, 4.1), (-10, -8, 4.3)])
OUT = idw([(17, -30, -.1), (15.5, -34, -.35), (18, -40, -.9), (0, -35.5, -1.5), (33.6, -24, -1.8), (-14.6, -50.5, -4.9), (-1, -40.5, -3.0), (-20, -34, -4.6), (-28, -20, -3.4), (-36, -9, -2.6), (-47.5, -2, -3.5), (-61, 10.5, -5.6), (-44.5, 18.5, -4.0), (-32, 20, -4.2), (-27.5, 28, -4.6), (-14, 34, -4.7), (0, 38, -4.4), (-5, 45, -3.8), (11, 60, -2.8), (18, 42, -2.3), (25, 25, -2.0), (34, 8, -2.2), (43, -8, -2.8), (58.5, -24, -5.3), (42, -27, -2.6)])
FORT = unary_union([COURTP.buffer(1), *BPOLY.values()]).buffer(1.5).buffer(-1.5); _t = cKDTree(np.c_[D["x"], D["y"]])


def dem(x, y): d, i = _t.query(np.c_[np.ravel(x), np.ravel(y)], k=9); w = 1 / (d + 9) ** 2; return ((D["z"][i] * w).sum(1) / w.sum(1) - 646.5).reshape(np.shape(x))   # GEDTM30; the offset is the mean of five wall feet


def _out(x, y): a = smooth((shapely.distance(shapely.points(x, y), FORT) - 9) / 38); return OUT(x, y) * (1 - a) + np.minimum(dem(x, y), OUT(x, y) + 1) * a


RINGS = 103.5 * (1640 / 103.5) ** np.linspace(0, 1, 74); ANG = np.linspace(0, 2 * np.pi, 241); _r, _a = np.meshgrid(RINGS, ANG, indexing="ij"); _far = RegularGridInterpolator((RINGS, ANG), _out(_r * np.cos(_a), _r * np.sin(_a)), bounds_error=False, fill_value=None)
def outside(x, y): x, y = np.asarray(x, float), np.asarray(y, float); r = np.hypot(x, y); return np.where(r < 103.5, _out(x, y), _far(np.stack([np.clip(r, 103.5, 1640), np.arctan2(y, x) % (2 * np.pi)], -1)).reshape(r.shape))


def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); return np.where(shapely.contains_xy(MOUND, x, y), MND(x, y), np.where(shapely.contains_xy(COURTP, x, y), COURT(x, y), outside(x, y)))


kit.ground = ground
def stand(x, y):
    """For the floating test: the terrain, the bastion floors and the inner yard."""
    z = ground(x, y)
    for k in BAST: z = np.where(shapely.contains_xy(BPOLY[k], x, y), BAST[k][3], z)
    return np.where(shapely.contains_xy(Polygon(ccw(C2)), x, y), YARD_Z, z)


# ---------------------------------------------------------------- shapes of this monument
def up(F): return [f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else [f[0], f[2], f[1]] for f in F]


def roof(N, faces, color=TILE, ridges=(), t=.16):
    """Tiled surface: each face is a fan of 3D points; the underside is the same surface, a little lower."""
    F = up([[f[0], f[i], f[i + 1]] for f in faces for i in range(1, len(f) - 1)]); add(N, F, color); add(N, [[[*p[:2], p[2] - t] for p in f[::-1]] for f in F], WOOD)
    for a, b in ridges: ridge(N, a, b, r=.15)


def fascia(N, q, z, h=.18, color=WOOD): add(N, loft([at(q, z - h), at(q, z)]), color)


def hip(N, q, r, ze, zr, wall=WALL, gable=(False, False), inset=.35, zf=None, plinth=None):
    """House with walls, eave and a hip roof. q: four corners of the eave, r: two ends of the ridge; gable: the end is a wall, not a hip."""
    q = ccw(q); r = [np.asarray(v) for v in r]; m = (q + np.roll(q, -1, 0)) / 2; i = int(np.argmin([np.linalg.norm(v - r[0]) for v in m])); q = np.roll(q, -i, 0); z = np.broadcast_to(ze, 4); Q, R0, R1 = at(q, z), [*r[0], zr], [*r[1], zr]
    w = grow(q, -inset); zf = foot(w) if zf is None else zf; prism(N, w, zf, min(z) - .02, wall)
    F = [[Q[0], Q[1], R0], [Q[1], Q[2], R1, R0], [Q[2], Q[3], R1], [Q[3], Q[0], R0, R1]]; roof(N, [f for f, g in zip(F, (gable[0], False, gable[1], False)) if not g], ridges=[(R0, R1)] + [s for s, g in (((Q[0], R0), gable[0]), ((Q[1], R0), gable[0]), ((Q[2], R1), gable[1]), ((Q[3], R1), gable[1])) if not g])
    for k, g in ((0, gable[0]), (2, gable[1])):
        if g: add(N, [[Q[k], Q[k + 1], [R0, R1][k // 2]]], wall)
    fascia(N, q, min(z) + .02, .2, "#8a7a66")
    if plinth: prism(N, grow(w, .12), zf, plinth[0], plinth[1])
    return w, q


def win(N, c, n, z, w=.95, h=1.25, frame="#cfc6b4", door=False):
    panel(N, c, n, w + .3, z - .12, z + h + .15, frame, .04); panel(N, c, n, w, z, z + h, "#5a3a2c" if door else DARK, .08)
    if not door and w > .6: panel(N, c, n, .07, z, z + h, "#8a5a45", .11); c = np.asarray(c); panel(N, c, n, w, z + h * .6, z + h * .6 + .06, "#8a5a45", .11)


def row(N, a, b, n, fs, z, **k):
    for f in fs: win(N, np.asarray(a) + (np.asarray(b) - a) * f, n, z, **k)


def side(w, d): return max(edges(w), key=lambda s: s[2] @ np.asarray(d, float) / np.linalg.norm(d) + 1e-3 * np.linalg.norm(s[1] - s[0]))


def box(c, n, w, d0, d1): n = np.asarray(n, float); t = np.array([-n[1], n[0]]); return ccw([c - t * w / 2 + n * d0, c + t * w / 2 + n * d0, c + t * w / 2 + n * d1, c - t * w / 2 + n * d1])


def capstone(N, c, n, w, d0, d1, z0, z1, color=COPING):
    """Tiled slab that falls outwards: z1 at the wall (d0), z0 at the outer edge (d1)."""
    q = box(np.asarray(c), n, w, d0, d1); far = ((q - c) @ np.asarray(n)) > (d0 + d1) / 2; r = at(q, np.where(far, z0, z1)); add(N, [[r[0], r[1], r[2]], [r[0], r[2], r[3]]], color); b = r - [0, 0, .16]; add(N, loft([b, r]), color); add(N, [[b[2], b[1], b[0]], [b[3], b[2], b[0]]], color)


def chimney(N, c, n, z0, z1, w=.9, d=1.1, cap_=True):
    u = np.degrees(np.arctan2(n[1], n[0])); prism(N, rect(c, d, w, u), z0, z1, WALL)
    if cap_: q = at(rect(c, d + .35, w + .3, u), z1); a, b = (q[0] + q[3]) / 2, (q[1] + q[2]) / 2; a[2] = b[2] = z1 + .55; roof(N, [[q[0], q[1], b, a], [q[2], q[3], a, b]], TILE2); add(N, [[q[3], q[0], a], [q[1], q[2], b]], WALL); panel(N, (q[1] + q[2])[:2] / 2 - np.asarray(n) * .16, n, .3, z1 - .5, z1 - .1, DARK)


def along(p, n):
    p = np.asarray(p, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)


# ---------------------------------------------------------------- the main block round the inner yard
WC_, WL_ = p5([(1659.6, 1043)], 14.3)[0], p5([(1494, 1170)], 14.7)[0]
C0 = p5([(1357, 1050), (1351, 1000), (1357, 955), (1381, 920), (1403, 903), (1451, 892), (1494, 893), (1551, 916), (1581, 944), (1618, 979)], 14.2)
C1 = p5([(1378, 1036), (1376, 990), (1386, 951), (1416, 918), (1460, 903), (1503, 907), (1542, 929), (1573, 966), (1610, 1010)], 13.)
C2 = p5([(1398, 1023), (1398, 990), (1407, 955), (1433, 933), (1468, 926), (1503, 931), (1533, 951), (1560, 983), (1607, 1064)], 11.5)
def main_block():
    N = "main_block"; E, R = 13.3, 19.4                                    # eave and ridge (M, +- 0.4 m)
    ene, ese, esw, ew3, p1, n3, en2 = p5([(1293, 730), (1674, 768), (1675, 923), (1618, 979), (1581, 944), (1338, 933), (1277, 851)], E); rn, rs = p5([(1368, 807), (1599, 828)], R); top = 14.25
    RN, RS = [*rn, R], [*rs, R]; e = lambda p, z=E: [*p, z]; c = C0[2:8]
    roof(N, [[e(ene), e(ese), RS, RN], [e(ese), e(esw), RS], [e(esw), e(ew3), RS], [e(ew3), e(p1, 14.), RS], [e(p1, 14.), e(c[5], top), e(c[4], top), e(c[3], top), RS], [RS, e(c[3], top), RN], [RN, e(c[3], top), e(c[2], top), e(c[1], top)], [RN, e(c[1], top), e(n3)], [e(ene), e(en2), RN], [e(en2), e(n3), RN]], ridges=[(RN, RS), (e(ene), RN), (e(en2), RN), (e(n3), RN), (e(ese), RS), (e(esw), RS), (e(ew3), RS)])
    body = grow(np.array([ene, ese, esw, ew3, p1, c[4], c[2], c[1], n3, en2]), -.4); B = foot(body); prism(N, body, B, E - .02, WALL); prism(N, grow(body, .1), E - .45, E - .1, "#e2d8c4", top=False)
    # solid part of the round yard: everything between the outer wall and the yard
    out = Polygon(ccw(np.r_[C0, [WC_, WL_], p5([(1368, 1053)], 14.)])).buffer(0); yard = Polygon(ccw(np.r_[C2, p5([(1542, 1110), (1451, 994)], 12.)])).buffer(0); ring = out.difference(yard); o = ccw(np.array(out.exterior.coords)); y = ccw(np.array(yard.exterior.coords)); B = foot(o)
    add(N, loft([at(o, B), at(o, 11.)]), WALL); add(N, cap(ring, 11.), WOOD); add(N, cap(yard, YARD_Z), PAVE); g = (y[0], y[-1]); add(N, [t[::-1] for t in loft([at(y, YARD_Z), at(y, 11.)])], WALL)
    # outer wall of the ring with its white coping; the roof steps down to the yard in two strips with a white band between them (photos 8, 9, 10)
    n = 24; a, b, d = along(C0, n), along(C1, n), along(C2, n); z0, z1, z2, z3 = 14.0, 13.2, 12.1, 11.2
    for p, q, za, zb in ((a, b, z0, z1), (b, d, z2, z3)): roof(N, [[[*p[i], za], [*p[i + 1], za], [*q[i + 1], zb], [*q[i], zb]] for i in range(n - 1)], TILE2)
    strip = lambda p, za, zb, k: [t for i in range(len(p) - 1) for t in ([[*p[i], za], [*p[i + 1], za], [*p[i + 1], zb]], [[*p[i], za], [*p[i + 1], zb], [*p[i], zb]])]; both = lambda t: t + [f[::-1] for f in t]
    add(N, both(strip(b, z2 - .3, z1 + .1, 0)), WALL); add(N, both(strip(a, 10.9, 14.0, 0)), WALL); bw(N, C0, 14.0, 14.35, .55, WALL)
    g = along(C2, n) + 0; cy = yard.centroid.coords[0]; back = g + (g - cy) / np.linalg.norm(g - cy, axis=1)[:, None] * .7                       # galleries: posts and glass above, arches below (photos 4, 9)
    add(N, both(strip(back, 8.4, z3, 0)), "#3a2a22"); add(N, both(strip(g, 8.4, 9.3, 0)), "#5a3328")
    for i in range(n - 1):
        m, t = (g[i] + g[i + 1]) / 2, g[i + 1] - g[i]; k = np.array([t[1], -t[0]]) / np.linalg.norm(t); k = k if k @ (np.array(cy) - m) > 0 else -k; prism(N, rect(g[i], .16, .16, 0), 9.2, z3 - .02, WOOD, top=False); panel(N, m - k * .5, k, .8, 9.5, 10.7, "#c8c0ae", .0)
        if i % 3 == 1: panel(N, m, k, 1.3, YARD_Z, 7.9, DARK, .05, .5)
    # flat roof piece at the south corner, and the high south-west wall with stepped, tiled buttresses at both ends (M: tops 14.3 and 14.7)
    roof(N, [[[*C1[-1], 13.2], [*C0[-1], 13.9], [*WC_, 13.6], [*C2[-1], 12.6]]], TILE2); bw(N, [C0[-1], WC_], 10.9, 14.2, .8, WALL, COPING); bw(N, [WC_, WL_], 10.9, (14.3, 14.7), .9, WALL, COPING)
    u = (WL_ - WC_) / np.linalg.norm(WL_ - WC_); nn = np.array([-u[1], u[0]]); nn = nn if nn @ (WC_ - np.array(cy)) > 0 else -nn
    for c0, tops in ((WC_ + u * 1.2, (13.2, 11.1, 8.8)), (WL_ - u * 1.2, (13.5, 11.4, 9.0))):
        for d1, zt in zip((.45, .85, 1.3), tops): q = box(c0, nn, 2.4, -.2, d1); prism(N, q, foot(q), zt - .3, WALL); capstone(N, c0, nn, 2.6, -.05, d1 + .15, zt - .35, zt + .05)
    c0 = WC_ + u * 8.1; q = box(c0, nn, 3.2, -.2, 1.7); prism(N, q, foot(q), 7.6, WALL); capstone(N, c0, nn, 3.7, 0, 2.1, 7.7, 8.7); panel(N, c0 + nn * 1.7, nn, 2.0, 1.5, 5.6, DARK, .04)                                                                               # oriel on the wall (M: roof 8.2-8.5)
    for f, z in ((.2, 6.6), (.42, 9.0), (.78, 9.6)): win(N, WC_ + (WL_ - WC_) * f, nn, z, .5, .6)
    # lean-to roof over the south-west range: high on the outer side (M 15.4), 12.9 at the yard
    h0, h1, l1, l0 = p5([(1381, 1053), (1490, 1151)], 15.4).tolist() + p5([(1542, 1110), (1451, 994)], 12.9).tolist(); q = ccw([h0, h1, l1, l0]); hi = np.array([min(np.linalg.norm(v - h0), np.linalg.norm(v - h1)) < .1 for v in q]); w = q + (q.mean(0) - q) * .06; add(N, loft([at(w, 5.), at(w, np.where(hi, 15.2, 12.75))]), WALL); roof(N, [at(q, np.where(hi, 15.45, 12.9))], "#b4583f", [([*h0, 15.45], [*h1, 15.45])])
    a, b = np.array(l0) + (w.mean(0) - l0) * .06, np.array(l1) + (w.mean(0) - l1) * .06; k = np.array([(b - a)[1], -(b - a)[0]]) / np.linalg.norm(b - a); k = k if k @ (np.array(cy) - a) > 0 else -k
    for z in (6.2, 8.9, 11.2): row(N, a, b, k, (.2, .5, .8), z, h=1.1)
    # windows of the long wing: three storeys towards the east (photo 3), two in the north and the south
    for a, b, k in edges(body):
        L = np.linalg.norm(b - a)
        if k @ np.array([.87, .5]) > .9 and L > 15:
            for z, fs in ((4.0, np.linspace(.07, .93, 9)), (7.3, np.linspace(.05, .95, 11)), (10.6, np.linspace(.07, .93, 10))): row(N, a, b, k, fs, z)
        elif k[1] < -.5 and L > 4: row(N, a, b, k, (.32,) if L > 9 else (.45,), 10.7); row(N, a, b, k, (.3,), 6.9, w=.5, h=.6)
        elif k[1] > .5 or k[0] < -.5: row(N, a, b, k, (.25, .8) if L > 5 else (.55,), 10.0); row(N, a, b, k, (.3, .75) if L > 5 else (.5,), 6.6)
    a, b, k = side(body, (.87, .5)); panel(N, a + (b - a) * .45, k, 1.7, 1.6, 4.0, FRAME, .05, .5); panel(N, a + (b - a) * .45, k, 1.25, 1.6, 3.7, "#5a3a2c", .09, .5)
    for u5, zb, zt in (((1482, 842), 16.4, 19.2), ((1484, 880), 13.8, 16.2), ((1342, 853), 15.0, 19.0), ((1350, 868), 14.0, 17.6)): chimney(N, p5([u5], zt)[0], (.5, -.87), zb, zt)
    for u5 in ((1378, 768), (1459, 772)): c0 = p5([u5], 16.)[0]; k = np.array([.87, .5]); k /= np.linalg.norm(k); q = at(box(c0, k, 1.3, -1.4, .7), 16.9); q[((q[:, :2] - c0) @ k) < 0, 2] = 17.5; roof(N, [q]); panel(N, c0 + k * .55, k, 1.0, 15.6, 16.6, DARK, .02)      # shed dormers


def bw(N, pts, z0, z1, t, color, tile=None, cap_h=.3):
    """Wall of thickness t along a line, between two levels; z1 may change from the first to the last point."""
    p = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; top = np.interp(s / s[-1], np.linspace(0, 1, np.size(z1)), np.ravel(z1)); q = np.array(LineString(p).buffer(t / 2, cap_style="flat", join_style="mitre").exterior.coords)[:-1]; q = ccw(q); near = lambda v: np.interp(LineString(p).project(Point(v)) / s[-1], s / s[-1], top); zt = np.array([near(v) for v in q]); bot = np.broadcast_to(z0, len(q)) if np.isscalar(z0) else z0(q)
    add(N, loft([at(q, bot), at(q, zt)]), color)
    for f in cap(q, 0.): f = np.array(f); f[:, 2] = [near(v[:2]) for v in f]; add(N, [f], color)
    if tile:
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]; n = np.array([(b - a)[1], -(b - a)[0]]) / np.linalg.norm(b - a) * (t / 2 + .22); A, B = [*a, top[i] + cap_h], [*b, top[i + 1] + cap_h]
            for k in (n, -n): add(N, up([[[*(a + k), top[i] - .03], [*(b + k), top[i + 1] - .03], B], [[*(a + k), top[i] - .03], B, A]]), tile); add(N, [f[::-1] for f in up([[[*(a + k), top[i] - .05], [*(b + k), top[i + 1] - .05], B], [[*(a + k), top[i] - .05], B, A]])], tile)


def wall_on_ground(N, pts, top, t, color, tile=None, out=2.0, cap_h=.3):
    """Wall whose foot follows the lower ground on its two sides."""
    p, tp = dense(pts, np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, np.size(top)), np.ravel(top)), step=2.); L = LineString(p)
    def low(q): r = []; [r.append(min(float(ground(*(v + d))) for d in np.array([(0, 0), (out, 0), (-out, 0), (0, out), (0, -out), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7)])) - .6) for v in q]; return np.array(r)
    bw(N, p, low, tp, t, color, tile, cap_h)


def towers():
    N = "north_tower"; q = p5([(1293, 928), (1254, 976), (1273, 1040), (1316, 1046.5), (1346, 1005), (1346.5, 962)], 13.); q = ccw(q); c = p5([(1319, 985.6)], 16.9)[0]; w = grow(q, -.4); B = foot(w); prism(N, w, B, 12.98, WALL); roof(N, [[[*q[i], 13.], [*q[(i + 1) % 6], 13.], [*c, 16.9]] for i in range(6)], ridges=[([*v, 13.], [*c, 16.9]) for v in q]); fascia(N, q, 13.02, .2, "#8a7a66")     # M: apex 16.9, eave 13.1
    prism(N, grow(w, .1), B, 7.0, RUBBLE)                                                                     # bare rubble with a door, below (photo 9)
    for a, b, n in edges(w):
        if n[0] < .4: row(N, a, b, n, (.5,), 11.0); row(N, a, b, n, (.5,), 8.2)
    a, b, n = side(w, (-.9, .1)); g = float(ground(*((a + b) / 2 + n))); panel(N, (a + b) / 2 + n * .1, n, 1.9, g - .3, g + 2.1, "#6b3327", .05, .25)
    N = "west_tower"; E = 13.; e = p5([(1283.5, 1074.8), (1266, 1166), (1346.5, 1188), (1425, 1142), (1368, 1053), (1309.6, 1053)], E); (ra, rb), G = p5([(1320, 1118), (1390, 1080)], 17.5), 17.5; RA, RB = [*ra, G], [*rb, G]; V = [[*v, E] for v in e]          # M: ridge 17.5, eave 12.8-13.0
    roof(N, [[V[0], V[1], RA], [V[1], V[2], RA], [V[2], V[3], RB, RA], [V[4], V[5], RA, RB], [V[5], V[0], RA]], ridges=[(RA, RB), (V[0], RA), (V[1], RA), (V[2], RA), (V[5], RA)]); add(N, both_([[V[3], V[4], RB]]), WALL); w = grow(e, -.4); B = foot(w); prism(N, w, B, E - .02, WALL); fascia(N, ccw(e), E + .02, .2, "#8a7a66")
    for a, b, n in edges(w):
        L = np.linalg.norm(b - a)
        if n[0] < .3 and L > 3: row(N, a, b, n, (.55,), 10.6); row(N, a, b, n, (.55,), 7.4); panel(N, (a + b) / 2, n, L - .1, B, float(ground(*((a + b) / 2 + n))) + 1.6, RUBBLE, .06)


def both_(t): return t + [f[::-1] for f in t]


def annex():
    N = "south_annex"; q = p5([(1676, 805), (1777, 792), (1788, 878), (1676, 889)], [10.6, 4.7, 4.7, 10.8]); hi = np.array([True, False, False, True]); q = np.where(hi[:, None], q + (q.mean(0) - q) * -.03, q); z = np.where(hi, 10.75, 4.7)                                                          # M: 10.5-10.9 at the wall, 4.7 at the porch
    k = (Polygon(q).exterior.is_ccw); q, z, hi = (q, z, hi) if k else (q[::-1], z[::-1], hi[::-1]); w = q.mean(0) + (q - q.mean(0)) * .94; add(N, loft([at(w, foot(w)), at(w, z - .15)]), WALL); roof(N, [at(q, z)], "#b4583f"); fascia(N, q, z + .02 if np.isscalar(z) else z, .2, "#8a7a66")
    a, b, n = side(w, (w[~hi].mean(0) - w[hi].mean(0))); g = float(ground(*((a + b) / 2 + n))); panel(N, (a + b) / 2, n, 4.4, g - .2, 4.0, "#e2d8c4", .04, .3, 8); panel(N, (a + b) / 2, n, 3.7, g - .2, 3.7, DARK, .08, .3, 8)
    a, b, n = side(w, (-.6, -.8)); win(N, a + (b - a) * .3, n, 2.6, 1.0, 1.1) if n[0] < 0 else None


def long_house():
    N = "long_house"; I = p5([(1468, 1229), (1538, 1183.5), (1607, 1142), (1686, 1090)], 7.8); O = p5([(1505, 1298), (1560, 1286.5), (1607, 1268), (1651, 1246.5), (1675, 1227)], 7.4); K = p5([(1514, 1248.7), (1560, 1231), (1607, 1214), (1646.5, 1196.5)], 11.5); i3, o3, k3 = (lambda p, z: [[*v, z] for v in p])(I, 7.8), [[*v, 7.4] for v in O], [[*v, 11.5] for v in K]          # M: ridge 11.5, eaves 7.4 and 7.8
    roof(N, [[i3[0], o3[0], k3[0]], *[[o3[j], o3[j + 1], k3[j + 1], k3[j]] for j in range(3)], [o3[3], o3[4], k3[3]], *[[i3[j], i3[j + 1], k3[j + 1], k3[j]] for j in range(3)], [o3[4], i3[3], k3[3]]], ridges=[(k3[0], k3[1]), (k3[1], k3[2]), (k3[2], k3[3]), (i3[0], k3[0]), (o3[0], k3[0]), (o3[4], k3[3])])
    q = ccw(np.r_[O, I[::-1]]); w = grow(q, -.35); prism(N, w, foot(w), 7.35, WALL)
    for a, b, n in edges(w):
        L = np.linalg.norm(b - a)
        if n[1] < -.4 and L > 2: row(N, a, b, n, (.3, .7) if L > 3 else (.5,), 5.0, w=.8, h=1.1); row(N, a, b, n, (.4,) if L > 3 else (), 2.0, w=.9, h=1.2)
        elif n[0] < -.6 and L > 2: row(N, a, b, n, (.5,), 5.2, w=.6, h=.9)
    a, b, n = max((s for s in edges(w) if s[2][1] < -.7), key=lambda s: s[0][0] < -7); panel(N, a + (b - a) * .75, n, 1.1, 1.0, 3.4, "#5a3328", .09)
    for u5 in ((1561.7, 1192), (1624.8, 1161.7)): c = p5([u5], 11.8)[0]; chimney(N, c, (-.5, -.86), 9.6, 11.6, .8, 1.0)
    N = "stair_wing"; A, B_, Dd, E_, F_ = p5([(1688, 1062.6), (1746.5, 1066), (1725.6, 1184), (1670.4, 1214), (1650, 1190)], [8, 7, 4, 3.5, 6.5]); r1, r2 = p5([(1718, 1094)], 10.3)[0], p5([(1711.7, 1157)], 7.3)[0]; R1, R2 = [*r1, 10.3], [*r2, 7.3]; V = [[*A, 7.8], [*B_, 7.], [*Dd, 4.], [*E_, 3.6], [*F_, 7.2]]       # M: apex 10.3, corners 7.0 and 4.0; the fold 7.3 (+- 1)
    roof(N, [[V[0], V[1], R1], [V[1], V[2], R2, R1], [V[2], V[3], R2], [V[3], V[4], R2], [V[4], V[0], R1, R2]], ridges=[(V[0], R1), (V[1], R1), (R1, R2), (V[2], R2)]); q = np.array([v[:2] for v in V]); z = np.array([v[2] for v in V]); s = 1 if Polygon(q).exterior.is_ccw else -1; q, z = q[::s], z[::s]; w = q.mean(0) + (q - q.mean(0)) * .93; add(N, loft([at(w, foot(w)), at(w, z - .1)]), WALL)
    a, b, n = side(w, (.9, -.5)); f = .25; c = a + (b - a) * (1 - f if a[1] < b[1] else f); panel(N, c, n, 2.0, 3.9, 5.7, "#d8cdb8", .05, .4); panel(N, c, n, 1.5, 4.0, 5.5, DARK, .09, .4); win(N, a + (b - a) * .5, n, 2.4, .45, .5)
    a, b, n = side(w, (-.6, -.8)); g = float(ground(*((a + b) / 2 + n))); panel(N, (a + b) / 2, n, 1.5, g, g + 2.0, DARK, .06)


# ---------------------------------------------------------------- the ring: gate, houses, bastions, curtains
def ring_houses():
    N = "gate_house"; qw = p5([(1858, 996), (1967, 1024), (1911, 1251), (1796, 1209)], 6.3); rw = p5([(1874.5, 1184.5), (1929.6, 1008.7)], 10.1); qe = p5([(1935, 714.5), (2031, 723.6), (1987, 945.5), (1881, 930)], 6.35); re = p5([(1981, 752.7), (1945, 935)], 10.1)       # M: eave 6.2-6.4, ridge 10.1
    ends = []
    for q, r in ((qw, rw), (qe, re)): ends.append(hip(N, q, r, 6.3, 10.1, PLASTER, (False, True), .3)[0])
    out = np.array([.3, -.95]); out /= np.linalg.norm(out)
    for w, hi, lo, sm in ((ends[0], (.165, .47, .755), (.165, .47, .755), (.47, .755)), (ends[1], (.25, .77), (.25, .82), (.13, .28, .8))):
        a, b, n = side(w, out); a, b = (a, b) if a[0] < b[0] else (b, a); row(N, a, b, n, hi, 4.5, w=1.0, h=1.3, frame="#c9bda6"); row(N, a, b, n, lo, 2.1, w=.9, h=1.1, frame="#c9bda6"); row(N, a, b, n, sm, .1, w=.5, h=.5, frame="#c9bda6"); L = np.linalg.norm(b - a); panel(N, (a + b) / 2, n, L - .1, 3.95, 4.1, "#e6dcc6", .07)
        a, b, n = side(w, -out); row(N, a, b, n, (.12, .32, .52, .72, .9), 4.4, w=.9, h=1.2); row(N, a, b, n, (.2, .45, .8), 1.9, w=.9, h=1.2)
    a, b, n = side(ends[1], (.95, .3)); row(N, a, b, n, (.5,), 4.4)
    N = "gate_tower"; t = p5([(1976, 1012), (1993, 944)], 11.35); bk = p5([(1881, 930), (1857, 995)], 7.); q = np.r_[t, bk]; f = t.mean(0); n = np.array([(t[1] - t[0])[1], -(t[1] - t[0])[0]]); n /= np.linalg.norm(n); n = n if n @ out > 0 else -n; front = np.r_[t + n * .25, t - n * .55]; W_ = np.linalg.norm(t[1] - t[0])
    prism(N, ccw([t[0] + n * .25, t[1] + n * .25, *(bk + n * .6)]), foot(front), 6.6, PLASTER); prism(N, ccw([t[0] + n * .25, t[1] + n * .25, t[1] - n * .6, t[0] - n * .6]), 6.5, 11.35, PLASTER); prism(N, ccw([t[0] + n * .37, t[1] + n * .37, t[1] - n * .7, t[0] - n * .7]), 11.1, 11.45, "#b0a48c")                                # M: top 11.35
    z = np.array([11.0, 11.0, 6.9, 6.9]); r = np.r_[t - n * .5, bk]; roof(N, [at(r, z)], TILE); s = ccw(r); zz = np.array([11.0 if min(np.linalg.norm(v - x) for x in r[:2]) < .1 else 6.9 for v in s]); add(N, loft([at(s, 6.), at(s, zz - .12)]), PLASTER)
    c = f + n * .25; T = np.array([-n[1], n[0]]); panel(N, c, n, 3.9, -.6, 3.9, "#b9ab90", .04, .3, 8); panel(N, c, n, 3.1, -.6, 3.55, "#1f1a18", .08, .35, 8); panel(N, c, n, 1.0, 4.95, 6.2, "#c9bda6", .05); panel(N, c, n, .8, 5.05, 6.1, DARK, .09)
    for x in (-1.55, 0, 1.55): panel(N, c + T * x, n, 1.05, 7.7, 9.9, "#8f8068", .04, .5); panel(N, c + T * x, n, .75, 8.0, 9.7, "#e9e0cc", .08, .5); panel(N, c + T * x, n, .4, 8.4, 9.1, {-1.55: "#8c3f30", 0: "#4d6385", 1.55: "#8c3f30"}[x], .11)
    for i in range(12): panel(N, c + T * ((i + .5) / 12 - .5) * (W_ - .2), n, W_ / 12 * .55, 4.35, 4.65, "#8c3f30", .05)
    c = bk.mean(0) + n * .6; panel(N, c - n * .0, -n, 3.1, float(ground(*(c - n))) - .2, 4.4, "#1f1a18", .1, .4, 8)
    for x in (-1, 1): q = box(c * 0 + f + n * .25 + T * x * 2.2, n, .7, -.2, .5); prism(N, q, foot(q), .7, RUBBLE)
    N = "gate_house"; chimney(N, p5([(1852, 1123)], 10.)[0], n, 7.6, 10.3, 1.5, 1.2, False); chimney(N, p5([(1918, 1085)], 10.)[0], n, 7.8, 10.6, .9, 1.0); chimney(N, p5([(1970, 794)], 10.)[0], n, 7.8, 10.6, .8, 1.0)
    # small houses on the ring: eaves 3.3-5.4, ridges 7.4-10 (M)
    for N, q, r, ze, zr, wc in (("north_wing", [(1037, 686), (1143, 686), (1143, 1084), (1037, 1084)], [(1088, 727), (1088, 1025)], 5.4, 8.7, PLASTER), ("house_nw1", [(1040, 1225), (1138, 1218), (1141, 1355), (1062, 1370)], [(1090, 1257), (1093, 1335)], 4.9, 8.1, WALL), ("house_nw2", [(1140, 1363), (1285, 1363), (1290, 1445), (1137, 1450)], [(1167, 1410), (1255, 1408)], 3.4, 7.5, WALL), ("house_sw", [(1541, 1335), (1693, 1310), (1709, 1405), (1552, 1432)], [(1575, 1375), (1678, 1364)], 3.5, 7.4, WALL),
                             ("house_ne", [(1163, 532), (1333, 541), (1343, 627), (1200, 640)], [(1217, 579), (1302, 574)], 4.2, 7.9, WALL), ("house_e", [(1385, 533), (1650, 538), (1640, 655), (1388, 655)], [(1448, 578), (1602, 580)], 3.7, 8.6, WALL), ("house_se", [(1733, 550), (1903, 562), (1895, 648), (1722, 635)], [(1768, 580), (1880, 590)], 3.8, 7.5, WALL)):
        w, e = hip(N, p5(q, ze), p5(r, zr), ze, zr, wc)
        for a, b, n in edges(w):
            m = (a + b) / 2; L = np.linalg.norm(b - a)
            if shapely.contains_xy(COURTP, *(m + n * 2.2)) and L > 5 and n @ (np.array(COURTP.centroid.coords[0]) - m) > 0:
                g = float(ground(*(m + n * 1.2))); k = max(2, int(L / 2.8))
                for i in range(k): f = a + (b - a) * (i + .5) / k; win(N, f, n, g + .05, 1.0, 2.0, door=True) if i == k // 2 or (N in ("house_e", "north_wing") and i % 3 == 1) else win(N, f, n, g + .95, .8, .9)
            elif n[0] < -.5 and N == "north_wing": row(N, a, b, n, (.1, .35, .6), 1.5, w=.4, h=.7)
        if N in ("house_e", "house_ne", "house_se", "house_nw2"):
            c = (e.mean(0) + w.mean(0)) / 2; a, b, n = min(((a, b, n) for a, b, n in edges(e) if np.linalg.norm(b - a) > 9), key=lambda s: np.linalg.norm((s[0] + s[1]) / 2)); d = (b - a) / np.linalg.norm(b - a)
            for x in ((-2.6, 2.6) if N == "house_e" else (0,)): m = (a + b) / 2 + d * x - n * 1.6; q = at(box(m, n, 1.3, -1.5, .5), ze + 2.2); q[((q[:, :2] - m) @ n) < 0, 2] = ze + 2.55; roof(N, [q]); panel(N, m + n * .35, n, 1.0, ze + 1.2, ze + 2.05, DARK, .02)
    N = "watch_tower"; q = ccw(p5([(953.6, 991), (1071.8, 993.6), (1071.8, 1107), (953.6, 1105.5)], 8.4)); c = p5([(1008, 1047)], 11.8)[0]; w = grow(q, -.35); B = foot(w); prism(N, w, B, 8.38, PLASTER); roof(N, [[[*q[i], 8.4], [*q[(i + 1) % 4], 8.4], [*c, 11.8]] for i in range(4)], ridges=[([*v, 8.4], [*c, 11.8]) for v in q]); fascia(N, q, 8.42, .2, "#8a7a66")              # M: eave 8.4, apex 11.8
    prism(N, grow(w, .15), B, -1.6, RUBBLE)
    for a, b, n in edges(w):
        if n @ (c / np.linalg.norm(c)) > .3: row(N, a, b, n, (.35,), 5.4, w=.6, h=.9); row(N, a, b, n, (.6,), 1.6, w=.5, h=.8)
    a, b, n = side(w, (-.6, -.8)); g = float(ground(*(a + (b - a) * .3 + n))); panel(N, a + (b - a) * .3, n, 1.3, g - .1, g + 2.0, "#4a2f25", .2)
    N = "curtain_walls"
    for p, top, t, c, tile in (([(1290, 1438), (1420, 1431), (1556, 1420)], (3.2, 3.3), 2.0, RUBBLE, None), ([(1044, 1104), (1044, 1165), (1049, 1230)], (4.4, 4.5), 1.1, PLASTER, COPING), ([(1328, 538), (1390, 538)], (3.9, 3.9), 1.0, WALL, COPING), ([(1645, 545), (1740, 556)], (3.9, 3.9), 1.0, WALL, COPING)): wall_on_ground(N, p5(p, 3.5), top, t, c, tile)
    a, b = p5([(1290, 1449), (1556, 1431)], 2.); n = np.array([(b - a)[1], -(b - a)[0]]) / np.linalg.norm(b - a); n = n if n @ a > 0 else -n
    for f in np.linspace(.12, .88, 5): m = a + (b - a) * f + n * .02; panel(N, m, n, .8, 1.2, 1.9, "#4a3a30", .1)


def bastion(k):
    N = "bastion_" + k; (o, c), (_, _, top, fl) = BP[k], BAST[k]; top = np.array(top); full = np.r_[o, c]; T = np.r_[top - .75, np.full(len(c), fl)]; s = 1 if Polygon(full).exterior.is_ccw else -1; P, T = full[::s], T[::s]; G = grow(P, .9); G = np.array([G[np.argmin(np.hypot(*(G - v).T))] for v in P]); lo = np.array([foot([v - 1, v + 1, v + [1, -1], v + [-1, 1]]) for v in G]); lo = np.minimum(np.minimum(lo, np.roll(lo, 1)), np.roll(lo, -1))
    f = lambda t: P * t + G * (1 - t); m = .72; mid = at(f(m), lo + (T - lo) * m); add(N, loft([at(G, lo), mid]), BRICK); add(N, loft([mid, at(P, T)]), BRICK); add(N, cap(Polygon(P).buffer(0), fl), PAVE if k != "ne" else "#8f8a72")                          # the walls lean inwards (photos 1, 4, 10)
    d, z = dense(o, top, step=1.2); outer = Polygon(P); poly = lambda a, b: np.stack([a, b])
    for i in range(len(o) - 1):
        a, b, za, zb = o[i], o[i + 1], top[i], top[i + 1]; L = np.linalg.norm(b - a); t = (b - a) / L; n = np.array([t[1], -t[0]]); n = n if not outer.contains(Point((a + b) / 2 + n * .3)) else -n; zl = lambda x: za + (zb - za) * x / L
        q = ccw([a, b, b - n * 1.25, a - n * 1.25]); add(N, loft([at(q, fl - .1), at(q, min(za, zb) - .7)]), BRICK); add(N, cap(q, min(za, zb) - .7), COPING)
        add(N, loft([at(ccw([a + n * .12, b + n * .12, b - n * .1, a - n * .1]), min(za, zb) - 1.75), at(ccw([a + n * .12, b + n * .12, b - n * .1, a - n * .1]), min(za, zb) - 1.5)]), "#8c5a45")                                                                 # string course
        m = max(1, int(round(L / 5.2))); gap = .8
        for j in range(m):                                                 # merlons with tiled tops that fall outwards
            x0, x1 = L * j / m + (gap / 2 if j else 0), L * (j + 1) / m - (gap / 2 if j < m - 1 else 0); e0, e1 = a + t * x0, a + t * x1; h = min(zl(x0), zl(x1)); q = ccw([e0, e1, e1 - n * 1.15, e0 - n * 1.15]); prism(N, q, h - .75, h - .2, BRICK); capstone(N, (e0 + e1) / 2 - n * 1.2, n, x1 - x0 + .1, -.05, 1.35, h - .2, h + .2)
    c, za = {"ne": ((901, 444), 6.3), "nw": ((934, 1607), 6.4), "sw": ((1962, 1514), 5.7), "se": ((2170, 493), 6.6)}[k]; c = p5([c], za)[0]; b = za - 1.0                                                                                                # sentry box, M: apex
    prism(N, ngon(c, 1.0, 10), b - 1.9, b, WALL); add(N, loft([at(ngon(c, .25, 10), b - 3.1), at(ngon(c, 1.0, 10), b - 1.9)]), BRICK); r = ngon(c, 1.3, 10); roof(N, [[[*r[i], b - .05], [*r[(i + 1) % 10], b - .05], [*c, za]] for i in range(10)]); add(N, trimesh.creation.icosphere(1, .13).triangles + [*c, za + .05], DARK)
    out = c - np.array(outer.centroid.coords[0]); out /= np.linalg.norm(out)
    for g in (-55, 0, 55): r = np.radians(g); n = np.array([out[0] * np.cos(r) - out[1] * np.sin(r), out[0] * np.sin(r) + out[1] * np.cos(r)]); panel(N, c + n * .97, n, .28, b - 1.0, b - .4, DARK, .03)


def terraces():
    N = "retaining_wall"; wall_on_ground(N, RWP, (4.3, 5.6, 6.0, 5.9, 5.8, 5.2, 4.8, 4.6), .8, RUBBLE, None)                                       # M: 6.1, 6.0, 4.7 at three places
    N = "terrace"; fl = BAST["sw"][3]                                      # hedges in stone borders on the south-west bastion (photo 5)
    for l in ([(1782, 1330), (1840, 1282), (1880, 1300), (1884, 1318)], [(1828, 1380), (1842, 1340), (1890, 1352), (1884, 1376)], [(1838, 1430), (1853, 1386), (1896, 1396), (1892, 1412)], [(1858, 1430), (1898, 1440)], [(1738, 1332), (1745, 1368), (1772, 1402)]): p = p5(l, fl); bw(N, p, fl - .1, fl + .5, .55, "#cfc4ae"); bw(N, p, fl + .4, fl + .75, .32, "#5f7a35")
    f2 = BAST["nw"][3]; p = p5([(1062, 1400), (1030, 1405), (1010, 1425), (1005, 1480), (1003, 1515), (1030, 1527), (1060, 1518), (1085, 1495), (1098, 1455), (1110, 1420)], f2); bw(N, p, f2 - .1, f2 + .45, .45, "#cfc4ae")
    c = p5([(1768, 1264)], 3.5)[0]; q = rect(c, 2.6, 4.6, np.degrees(np.arctan2(*(np.array([-.35, .94])[::-1])))); z = float(ground(*c)); prism(N, q, z - .5, z + 2.2, WOOD); prism(N, grow(q, .2), z + 2.2, z + 2.35, SLATE)
    N = "well"; c = p5([(1508, 1005)], 6.)[0]; prism(N, ngon(c, 1.15, 16), YARD_Z - .3, YARD_Z + .9, RUBBLE); add(N, cap(ngon(c, .85, 16), YARD_Z + .92), DARK)
    N = "flag"; c = p5([(1695, 1485)], -3.)[0]; g = float(ground(*c)); base = rect(c, 1.2, 1.2, 20); top = 16.5; H_ = top - g + .6                                         # lattice mast (E: height from photo 10)
    legs = [np.r_[v, g - .6] for v in base]; tip = [np.r_[c + (v - c) * .18, top] for v in base]; lerp = lambda a, b, t: a + (b - a) * t
    for i in range(4): bar(N, legs[i], tip[i], .06); [bar(N, lerp(legs[i], tip[i], k / 12), lerp(legs[(i + 1) % 4], tip[(i + 1) % 4], (k + 1) / 12), .03) for k in range(12)]
    f = np.array([.62, -.78]); [add(N, both_([[[*(c + f * (s * 1.05 + .1)), top - .2 - s * .25], [*(c + f * ((s + 1) * 1.05 + .1)), top - .2 - (s + 1) * .25], [*(c + f * ((s + 1) * 1.05 + .1)), top - 2.3 - (s + 1) * .25]], [[*(c + f * (s * 1.05 + .1)), top - .2 - s * .25], [*(c + f * ((s + 1) * 1.05 + .1)), top - 2.3 - (s + 1) * .25], [*(c + f * (s * 1.05 + .1)), top - 2.3 - s * .25]]]), col_) for N in ("flag_cloth",) for s, col_ in enumerate(("#23479b", "#f2c230", "#c4302b"))]


def bar(N, a, b, r): d = b - a; d = d / np.linalg.norm(d); s = np.cross(d, [0, 0, 1.]); s = s / max(np.linalg.norm(s), 1e-6) if np.linalg.norm(s) > 1e-3 else np.array([1., 0, 0]); u = np.cross(s, d); A, B = [[p + r * (s * x + u * y) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, b)]; add(N, [t for i in range(4) for t in ([A[i], B[(i + 1) % 4], B[i]], [A[i], A[(i + 1) % 4], B[(i + 1) % 4]])], DARK)


# ---------------------------------------------------------------- town, ground, trees
K5 = 3115 / 1400                                                           # paths are read in photo 5 at 1400 px width
PATHS = [([(300, 155), (312, 330), (335, 420), (345, 520), (338, 620), (330, 700)], 1.8), ([(330, 160), (385, 330), (412, 420), (400, 560), (345, 700)], 1.7), ([(360, 812), (560, 812), (740, 745), (880, 697), (935, 660), (955, 590), (1000, 535), (1060, 495)], 2.0), ([(405, 772), (520, 755), (640, 712), (700, 702), (745, 722)], 1.4), ([(745, 718), (757, 665)], 1.0)]
AREAS = [[(375, 100), (640, 118), (800, 128), (878, 62), (975, 140), (1125, 152), (1130, 200), (1108, 246), (1080, 258), (1040, 268), (1030, 235), (990, 210), (880, 212), (750, 190), (490, 172), (345, 160), (370, 148)], [(335, 690), (355, 700), (420, 800), (410, 822), (310, 822), (305, 790)], [(888, 445), (940, 444), (1005, 415), (1028, 375), (1040, 290), (1036, 262), (1108, 246), (1050, 335), (1040, 390), (1085, 480), (1010, 535), (955, 600), (925, 645), (965, 520), (945, 470), (888, 459)]]
def paved(): f = lambda p: p5(np.array(p) * K5, -3.); return unary_union([LineString(f(p)).buffer(w) for p, w in PATHS] + [Polygon(f(a)).buffer(0) for a in AREAS])
RW_ = {"primary": 5, "secondary": 4, "tertiary": 3.6, "residential": 3, "unclassified": 3, "service": 2.2}
CLEAR = unary_union([FORT.buffer(13), paved().buffer(4)]); FOREST = unary_union([Polygon(p[0], p[1:]).buffer(0) for p in WIDE["forest"]]).difference(CLEAR)


def light(N, p, zf, ev, h, wc, rc):
    """A far house: walls and a hip roof, 14 triangles."""
    q = quadify(p); q = np.roll(q, -1, 0) if np.linalg.norm(q[1] - q[0]) < np.linalg.norm(q[2] - q[1]) else q; prism(N, q, zf, ev, wc, top=False); u = (q[1] - q[0]) / np.linalg.norm(q[1] - q[0]); w = np.linalg.norm(q[2] - q[1]); L = np.linalg.norm(q[1] - q[0]); r0, r1 = [*((q[0] + q[3]) / 2 + u * min(w * .42, L * .48)), h], [*((q[1] + q[2]) / 2 - u * min(w * .42, L * .48)), h]; Q = at(q + (q - q.mean(0)) * (.5 / max(w, 2)), ev - .1)
    add(N, [[Q[0], Q[1], r1], [Q[0], r1, r0], [Q[1], Q[2], r1], [Q[2], Q[3], r0], [Q[2], r0, r1], [Q[3], Q[0], r0]], rc)


def town():
    cols = [CTX, "#efe6d2", "#dcb25e", "#cfd8d6", "#d9a08a", "#e8b06a"]; n = m = 0
    for p, ev, ht, shape, rcol in WIDE["buildings"]:
        g = Polygon(p).buffer(0); r = np.hypot(*g.centroid.coords[0])
        if g.area < 14 or g.geom_type != "Polygon" or r > 1250 or g.intersects(FORT): continue
        s = int(abs(g.centroid.x * 13 + g.centroid.y * 7)) % 997; rs = np.random.default_rng(s); wc = cols[rs.choice(6, p=[.3, .28, .1, .14, .1, .08])]; z0 = float(ground(*g.centroid.coords[0])); known = ev is not None; m += known
        ev, ht = (ev, ht) if known else ((2.6, 4.2) if g.area < 40 else (5.6 + rs.uniform(0, 1), 9.6) if g.area < 420 else (10.5, 10.8)); red = True
        if rcol: c = [int(rcol[i:i + 2], 16) for i in (1, 3, 5)]; red = c[0] > 1.25 * c[1]
        rc = (TILE if rs.random() < .55 else TILE2) if red else SLATE; n += 1; N = "town"
        if ht - ev < 1.2 or shape == "flat": q = np.array(g.simplify(.4).exterior.coords)[:-1]; prism(N, q, foot(q, reach=.5), z0 + ev, wc, top=False); add(N, cap(ccw(q), z0 + ev), SLATE); continue
        for j, w in enumerate(wings(g)):
            q = list(w.exterior.coords)
            if r < 260 and w.area > 40: house(N, q, z0 + ev, z0 + min(ht, ev + 6), wc, rc, hipk=float(rs.choice([0, .4, .5, .9])), storeys=max(1, int(ev / 3)), chim=1, seed=s + j, over=.35)
            else: light(N, q, foot(q, reach=.5), z0 + ev, z0 + min(ht, ev + 6.5), wc, rc)
    print("town buildings", n, "with a height of the release", m)


def terrain():
    pv = paved(); wide = unary_union([LineString(p).buffer(RW_.get(k, 1.0)) for k, p in WIDE["roads"]]); G, PV, EARTH = (np.array(col(h)[:3]) for h in (GRASS, PAVE, "#a89b78"))
    def shade(x, y, near): f = np.clip(1 - shapely.distance(shapely.points(x, y), pv if near else wide) / .7, 0, 1)[..., None]; w = np.clip(np.sin(x * .13 + 1) * np.sin(y * .11 + 2) - .55, 0, .4)[..., None]; return (G * (1 - w) + EARTH * w) * (1 - f) + PV * f
    def mesh(name, X, Y, near):
        Z = outside(X.ravel(), Y.ravel()).reshape(X.shape); K = shade(X, Y, near)
        if not near: K = np.where(shapely.contains_xy(FOREST, X, Y)[..., None], np.array(col("#4f6b35")[:3]), K)
        P = np.dstack([X, Y, Z]); q = lambda A: np.concatenate([np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([A[:-1, :-1], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 3, 3)]); put(name, q(P), q(K))
    def put(name, t, c): w = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); d = w[:, 2] < 0; t[d], c[d] = t[d][:, ::-1], c[d][:, ::-1]; ok = np.linalg.norm(w, axis=1) > 1e-3; parts.setdefault(name, []).append((t[ok], c[ok]))
    g = np.arange(-108, 108.1, 1.0); X, Y = np.meshgrid(g, g); r = np.hypot(X, Y); k = np.where(r > 104, 104 / np.maximum(r, 1), 1.); mesh("ground", X * k, Y * k, True)
    for poly, z, c in ((COURTP.difference(MOUND), COURT, None), (MOUND, MND, "g")):               # court and mound: exact outlines, cut into 2 m cells
        x0, y0, x1, y1 = poly.bounds; T = [np.array(t.exterior.coords)[:3] for x in np.arange(x0, x1, 2) for y in np.arange(y0, y1, 2) for h in [poly.intersection(shapely.box(x, y, x + 2, y + 2))] if h.area > 1e-3 for h in getattr(h, "geoms", [h]) if h.geom_type == "Polygon" for t in shapely.constrained_delaunay_triangles(h).geoms]
        T = np.array(T); t = np.dstack([T, z(T[..., 0], T[..., 1])[..., None]]); grass = np.clip((np.sin(T[..., 0] * .35) * np.sin(T[..., 1] * .3 + 1) - .25) * .9, 0, .55)[..., None]; put("ground", t, G * np.ones_like(grass) if c else PV * (1 - grass) + G * grass)
    A, Rr = np.meshgrid(ANG, RINGS); mesh("landscape", Rr * np.cos(A), Rr * np.sin(A), False)
    for kind, p in WIDE["roads"]:
        l = LineString(p).difference(Point(0, 0).buffer(101)); w = RW_.get(kind, 1.0)
        if kind in ("footway", "steps", "path") and np.hypot(*np.mean(p, 0)) > 500: continue
        for s in getattr(l, "geoms", [l]):
            if s.length < 3: continue
            c, = dense(np.array(s.coords), step=6.); c = c[np.hypot(*c.T) < 1500]
            if len(c) < 2: continue
            t = np.gradient(c, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-6)[:, None]; n = np.c_[t[:, 1], -t[:, 0]] * w; h = .15 + .0009 * np.hypot(*c.T); L, R_ = np.c_[c - n, ground(*(c - n).T) + h], np.c_[c + n, ground(*(c + n).T) + h]; f = np.concatenate([np.stack([L[:-1], R_[:-1], R_[1:]], 1), np.stack([L[:-1], R_[1:], L[1:]], 1)]); put("roads", f, np.broadcast_to(PV, (len(f), 3, 3)).copy())


def trees(path="site/trees-1.json", first=None):
    """[x, y, z, height, kind]; kind 1 is a conifer. The first ones are seen in the photos; the woods are scattered inside the OSM outline."""
    rs = np.random.default_rng(7); T = []
    for u, v, h, k in ((1185, 775, 11, 0), (1655, 650, 13, 0), (1160, 1332, 7, 1), (1150, 1345, 7.5, 1), (1172, 1345, 6.5, 1), (1220, 1360, 5, 0), (1350, 1372, 5.5, 0), (1410, 1368, 6, 0), (1475, 1372, 5, 0), (1330, 1235, 3.5, 0), (1390, 1235, 4, 0), (1440, 1225, 3.5, 0), (1300, 1205, 3, 0), (2130, 790, 6, 0), (2075, 790, 3, 0), (2150, 910, 2.4, 1), (2200, 908, 2.6, 1), (2165, 875, 2.2, 0), (2050, 640, 5, 0), (1930, 580, 5, 0), (1795, 1520, 2, 0)): T.append((*p5([(u, v)], 2.)[0], h, k))
    if first: T = list(first)
    n0 = len(T)
    allb = shapely.STRtree([Polygon(b[0]).buffer(1.5) for b in WIDE["buildings"] if len(b[0]) > 3]); rd = unary_union([LineString(p).buffer(RW_.get(k, 1) + 2) for k, p in WIDE["roads"]] + [CLEAR]); X, Y = rs.uniform(-1300, 1300, 60000), rs.uniform(-1300, 1300, 60000); R = np.hypot(X, Y); free = ~shapely.intersects_xy(rd, X, Y); hit = np.zeros(len(X), bool); hit[allb.query(shapely.points(X, Y), "intersects")[0]] = True; free &= ~hit; wood = shapely.contains_xy(FOREST, X, Y)
    near = (R < 330) & wood & free; T += [(x, y, h, int(c < .08)) for x, y, h, c in zip(X[near], Y[near], rs.uniform(9, 16, near.sum()), rs.random(near.sum()))]
    a = rs.uniform(0, 2 * np.pi, 9000); r = 60 + 190 * np.sqrt(rs.random(9000)); x, y = r * np.cos(a), r * np.sin(a); k = shapely.contains_xy(FOREST, x, y) & ~shapely.intersects_xy(rd, x, y); T += [(p, q, h, 0) for p, q, h in zip(x[k][:1500], y[k][:1500], rs.uniform(8, 15, 1500))]
    k = np.flatnonzero((R > 330) & wood & free)[:5200]; T += [(X[i], Y[i], rs.uniform(11, 18), int(rs.random() < .15)) for i in k]; k = np.flatnonzero((R > 110) & ~wood & free & (np.sin(X * .021 + 2) * np.sin(Y * .027) > -.2))[:1900]; T += [(X[i], Y[i], rs.uniform(4, 10), int(rs.random() < .15)) for i in k]
    T = np.array(T); d = shapely.distance(shapely.points(T[n0:, 0], T[n0:, 1]), FORT); T[n0:, 2] *= np.clip(.42 + (d - 13) / 90, .42, 1); z = ground(T[:, 0], T[:, 1]); z[[18, 19]] = z[[18, 19]] if first else BAST["se"][3]                 # scrub near the walls (photo 10), high trees further down
    json.dump([[round(float(v), 1) for v in (x, y, q, h)] + [int(k)] for (x, y, h, k), q in zip(T, z)], open(path, "w"), separators=(",", ":")); print("trees", len(T))


if __name__ == "__main__":
    main_block(); towers(); annex(); long_house(); ring_houses(); [bastion(k) for k in BAST]; terraces(); town(); terrain(); trees()
    if LIFT: parts[LIFT] = [(t + [0, 0, 3.], c) for t, c in parts[LIFT]]
    if not LIFT: export("site/cetatuia-1.glb")
    kit.parts["village"] = kit.parts.pop("town"); kit.parts.pop("flag_cloth"); kit.ground = stand; print("in the air:", floating() or "nothing")
