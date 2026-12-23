"""Cazinoul Constanța: build.py -> parts (kit) and site/cazino-constanta.glb. Metres, x east, y north from O; z = 0 is the square at the west pier of the arcade.
The building is written in its own frame (x along the front to the north-east, y out of the front to the north-west), turned by ROT, the frame of fit.py.
Numbers come from the solved photos (fit.py, measure.py): M = measured (+-0.3 m), E = read by eye on a rectified photo, A = assumed."""
import os, sys, numpy as np, shapely, shapely.affinity
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "monument_kit"))
import kit
from kit import parts, add, cap, loft, at, rect, ccw, prism, KIND, Polygon, LineString, unary_union
HERE = os.path.dirname(os.path.abspath(__file__)); O = np.array([410., -386.]); DATUM = -11.4      # DATUM: height of z = 0 above the origin of the town scene; GEDTM30 gives 5.5 to 6.2 m at the square, the solved sea level 5.2 to 5.6 m below it
ROT = np.radians(31.5); EU, EV = np.array([np.cos(ROT), np.sin(ROT)]), np.array([-np.sin(ROT), np.cos(ROT)]); REPLACES = ["way/24786437"]; SEA = -5.6
WALL, TRIM, SHADE, ZINC, SLATE, GLASS, STEEL, WOODF, DOOR, FLOOR, PLINTH = "#f2f2f0", "#fafaf8", "#e0dfda", "#8b969d", "#68737b", "#35454e", "#262d33", "#6b3327", "#4c2a22", "#cfc7b8", "#cdc5b5"
XC, YC, ZF, ZT = 1.9, -2.3, .56, 6.35      # axis of the hall, axis of pavilion and restaurant (M), floor and roof terrace of the arcade
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)


class Flat:
    """An upright wall: a runs along the axis of the frame (x or y), z up, d outwards."""
    def __init__(s, n, v): s.n = np.array(n, float); s.ax = 1 if s.n[0] else 0; s.v = v; s.f = {(0, 1): -1, (0, -1): 1, (1, 0): 1, (-1, 0): -1}[tuple(int(k) for k in n)]; s.cuts = []
    def __call__(s, a, z, d=0.):
        a, z, d = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float), np.asarray(d, float)); p = np.zeros(a.shape + (3,)); w = s.v + d * s.n[1 - s.ax]; p[..., s.ax] = a; p[..., 1 - s.ax] = w; p[..., 2] = z; return p


class Arc:
    """A round wall: a is the angle in degrees, counter-clockwise."""
    def __init__(s, c, r, a0, a1, step=7.5): s.c, s.r, s.f = np.array(c, float), r, 1; s.cuts = list(np.arange(a0, a1 + .1, step))
    def __call__(s, a, z, d=0.): a, z, d = np.broadcast_arrays(np.radians(np.asarray(a, float)), np.asarray(z, float), np.asarray(d, float)); r = s.r + d; return np.stack([s.c[0] + r * np.cos(a), s.c[1] + r * np.sin(a), z], -1)
    def deg(s, w): return np.degrees(w / s.r)


def pieces(F, g):
    if not F.cuts: return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-6]
    x0, z0, x1, z1 = g.bounds; c = [x0] + [k for k in F.cuts if x0 + .01 < k < x1 - .01] + [x1]; return [q for a, b in zip(c, c[1:]) for h in [g.intersection(shapely.box(a, z0 - 1, b, z1 + 1))] for q in getattr(h, "geoms", [h]) if q.geom_type == "Polygon" and q.area > 1e-6]


def face(N, F, g, d, color, back=False):
    t = []
    for q in pieces(F, g):
        for k in shapely.constrained_delaunay_triangles(q).geoms:
            c = np.array(k.exterior.coords)[:3]; c = c if k.exterior.is_ccw else c[::-1]; t.append(F(c[:, 0], c[:, 1], d)[::(-1 if (F.f < 0) != back else 1)])
    if t: add(N, t, color)


def rim(N, F, ring, d0, d1, color, hole=False):
    """The band between depth d0 (back) and d1 (front) along a ring."""
    c = np.array(ring.coords); c = c if Polygon(c).exterior.is_ccw else c[::-1]; out = []
    for a, b in zip(c, c[1:]):
        k = sorted({0., 1., *[(x - a[0]) / (b[0] - a[0]) for x in F.cuts if min(a[0], b[0]) < x < max(a[0], b[0])]}) if F.cuts and abs(a[0] - b[0]) > 1e-9 else [0., 1.]; p = [a + (b - a) * q for q in k]; out += list(zip(p, p[1:]))
    t = []
    for a, b in out: A0, B0, B1, A1 = F(*a, d0), F(*b, d0), F(*b, d1), F(*a, d1); q = [[A0, B0, B1], [A0, B1, A1]]; t += [k[::-1] for k in q] if (F.f < 0) != hole else q
    add(N, t, color)


def slab(N, F, g, d0, d1, color, side=None, back=False, edge=True):
    for q in getattr(g, "geoms", [g]):
        if q.geom_type != "Polygon" or q.is_empty: continue
        face(N, F, q, d1, color); side = side or color
        if edge: rim(N, F, q.exterior, d0, d1, side)
        for h in q.interiors: rim(N, F, h, d0, d1, side, True)
        if back: face(N, F, q, d0, color, True)


def box2(a0, a1, z0, z1): return shapely.box(min(a0, a1), z0, max(a0, a1), z1)
def arch(c, w, z0, zs, h, k=12):
    """Opening: width w, foot z0, springing zs, rise h (half an ellipse)."""
    t = np.linspace(0, np.pi, k + 1); return Polygon([(c - w / 2, z0), (c + w / 2, z0), *zip(c + w / 2 * np.cos(t), zs + h * np.sin(t))])
def ell(c, z, rx, rz, k=40): t = np.linspace(0, 2 * np.pi, k, endpoint=False); return Polygon(np.c_[c + rx * np.cos(t), z + rz * np.sin(t)])
def ringband(c, w, zs, h, t, z0=None, k=12):
    """The moulding around an arch; z0: it runs down to there, otherwise it ends at the springing."""
    z0 = zs if z0 is None else z0; return arch(c, w + 2 * t, z0, zs, h + t, k).difference(arch(c, w, z0 - 1, zs, h, k))


def window(N, F, g, d=-.32, vs=3, hs=(.66,), frame=WOODF, w=.09, fan=False):
    """Glass, border and glazing bars behind an opening g; vs: panes across, hs: transoms as part of the height."""
    m = F.deg if isinstance(F, Arc) else (lambda v: v); x0, z0, x1, z1 = g.bounds; face(N, F, g, d, GLASS); k = m(1.) ; sc = lambda q, t: shapely.affinity.scale(shapely.affinity.scale(q, 1 / k, 1, origin=(0, 0)).buffer(t), k, 1, origin=(0, 0))
    b = [g.difference(sc(g, -w * 1.1))] + [g.intersection(box2(x0 + (x1 - x0) * i / vs - m(w / 2), x0 + (x1 - x0) * i / vs + m(w / 2), z0, z1)) for i in range(1, vs)] + [g.intersection(box2(x0, x1, z0 + (z1 - z0) * h - w * .6, z0 + (z1 - z0) * h + w * .6)) for h in hs]
    for q in b: face(N, F, q, d + .05, frame)


def sweep(N, path, prof, colors, closed=False, dz=0.):
    """A moulding: the profile (d outwards, z) runs along a plan path; outwards is to the right of the path (counter-clockwise outline)."""
    p = np.array(path, float); n = len(p); dz = np.broadcast_to(dz, n); m = []
    for i in range(n):
        e = []
        if i > 0 or closed: e.append(unit(p[i] - p[i - 1]))
        if i < n - 1 or closed: e.append(unit(p[(i + 1) % n] - p[i]))
        r = [np.array([q[1], -q[0]]) for q in e]; s = unit(sum(r)); m.append(s / max(s @ r[0], .3))
    R = [np.array([[*(p[i] + m[i] * d), z + dz[i]] for d, z in prof]) for i in range(n)]
    for i in range(n if closed else n - 1):
        a, b = R[i], R[(i + 1) % n]
        for j in range(len(prof) - 1): add(N, [[a[j], b[j], b[j + 1]], [a[j], b[j + 1], a[j + 1]]], colors[j] if isinstance(colors, list) else colors)
    if not closed:
        for q, s in ((R[0], -1), (R[-1], 1)): add(N, [[q[0], q[j], q[j + 1]][::-s] for j in range(1, len(q) - 1)], TRIM)


def along(path, step, skip=0.):
    """Points and outward normals on a path, evenly spaced in each stretch."""
    p = np.array(path, float); out = []
    for a, b in zip(p, p[1:]):
        L = np.linalg.norm(b - a); e = (b - a) / L; k = max(1, int(round((L - 2 * skip) / step)))
        if L > step * .8: out += [(a + e * (skip + (L - 2 * skip) * (i + .5) / k), np.array([e[1], -e[0]])) for i in range(k)]
    return out


def block(N, c, n, w, d0, d1, z0, z1, color, top=True):
    """A box on a wall: width w, from d0 to d1 outwards."""
    n = np.asarray(n, float); t = np.array([-n[1], n[0]]); c = np.asarray(c, float); prism(N, [c - t * w / 2 + n * d0, c + t * w / 2 + n * d0, c + t * w / 2 + n * d1, c - t * w / 2 + n * d1], z0, z1, color, top)
    if z0 > 1: add(N, cap(ccw([c - t * w / 2 + n * d0, c + t * w / 2 + n * d0, c + t * w / 2 + n * d1, c - t * w / 2 + n * d1]), z0, up=False), color)


def core(N, p, z):
    """Hidden walls under a roof, down to the ground, so that each part stands alone (floating test, town scene)."""
    p = ccw(p); add(N, loft([at(p, -.8), at(p, z)]), SHADE)


def dentils(N, path, z0, z1, d, step=.75, w=.26, dz=None):
    for c, n in along(path, step): h = 0 if dz is None else dz(c); block(N, c, n, w, -.05, d, z0 + h, z1 + h, SHADE, top=False)


def cornice(N, path, z, out=.9, h=.55, closed=False, roof=ZINC, dz=0., dent=True):
    """The eave of this building: a cove, a fascia and a narrow metal roof that rises back to the wall; z = the metal edge."""
    sweep(N, path, [(0, z - h), (.12, z - h), (out * .55, z - .3), (out * .62, z - .2), (out, z - .16), (out, z), (0, z + .22)], [TRIM, SHADE, TRIM, SHADE, TRIM, roof], closed, dz)
    if dent and np.ndim(dz) == 0: dentils(N, [*path, path[0]] if closed else path, z - h - .28, z - h + .06, out * .5)


def revolve(N, c, prof, color, n=12, off=0., sx=1., sy=1.):
    a = np.radians(np.arange(n) * 360 / n + off); add(N, loft([np.c_[c[0] + r * sx * np.cos(a), c[1] + r * sy * np.sin(a), np.full(n, z)] for r, z in prof]), color)


def ball(N, c, r, color, k=1, s=(1, 1, 1)): import trimesh; b = trimesh.creation.icosphere(k, 1.); add(N, b.triangles * r * np.array(s) + np.asarray(c, float), color)


def column(N, c, z0, z1, r=.4): revolve(N, c, [(r * 1.3, z0), (r * 1.3, z0 + .22), (r * 1.04, z0 + .36), (r, z1 - .45), (r * 1.3, z1 - .2), (r * 1.3, z1)], TRIM, 10)


def rail(N, path, z0, z1, pier=2.2, bal=.44, w=.26, tall=.12):
    """Balustrade: piers, two rails and balusters."""
    p = np.array(path, float); h = z1 - z0
    for a, b in zip(p, p[1:]):
        L = np.linalg.norm(b - a); e = (b - a) / L; n = np.array([e[1], -e[0]]); q = lambda s0, s1, u: [a + e * s0 - n * u, a + e * s0 + n * u, a + e * s1 + n * u, a + e * s1 - n * u]
        prism(N, q(0, L, w / 2), z0, z0 + .14, TRIM); prism(N, q(0, L, w / 2 + .03), z1 - .16, z1, TRIM); add(N, cap(ccw(q(0, L, w / 2 + .03)), z1 - .16, up=False), TRIM); k = max(1, int(round(L / pier)))
        for i in range(k + 1): s = L * i / k; prism(N, q(max(s - .24, 0), min(s + .24, L), w / 2 + .07), z0, z1 + tall, TRIM)
        for i in range(k):
            s0, s1 = L * i / k + .3, L * (i + 1) / k - .3; m = int((s1 - s0) / bal)
            for j in range(m): s = s0 + (s1 - s0) * (j + .5) / m; prism(N, q(s - .075, s + .075, .075), z0 + .1, z1 - .12, TRIM, top=False)


def ornament(N, F, g, step=.42, h=.13, seed=1, color=TRIM):
    """Relief of leaves, as small pyramids spread over a region of a wall. E: only the outline of the region is from the photos."""
    rs = np.random.default_rng(seed); m = F.deg(1.) if isinstance(F, Arc) else 1.; x0, z0, x1, z1 = g.bounds
    for x in np.arange(x0, x1, step * m):
        for z in np.arange(z0, z1, step):
            c = (x + rs.uniform(0, step) * m, z + rs.uniform(0, step)); r = rs.uniform(.6, .95) * step; o = rs.uniform(0, 1.5)
            if not shapely.contains_xy(g, *c): continue
            q = [(c[0] + r * m * np.cos(o + k * np.pi / 2) * (1 if k % 2 else .55), c[1] + r * np.sin(o + k * np.pi / 2) * (1 if k % 2 else .55)) for k in range(4)]; P = [F(*k, 0.) for k in q]; T = F(*c, h * rs.uniform(.7, 1.3)); add(N, [[P[k], P[(k + 1) % 4], T][::F.f] for k in range(4)], color)


def shell(N, F, c, z, w, h, d=.5):
    """The scallop shell with a scroll above it (turrets) and a drop of leaves below."""
    t = np.linspace(-.15 * np.pi, 1.15 * np.pi, 11); r = [(c + w / 2 * np.cos(a) * (1 if i % 2 else .9), z + h / 2 * np.sin(a) * (1 if i % 2 else .9)) for i, a in enumerate(t)]; q = [F(*k, 0.) for k in r]; T = F(c, z - h * .28, d); M = [F(c + (k[0] - c) * .8, z + (k[1] - z) * .8, d * .95) for k in r]
    add(N, [k[::F.f] for i in range(10) for k in ([q[i], q[i + 1], M[i + 1]], [q[i], M[i + 1], M[i]], [M[i], M[i + 1], T])], TRIM); add(N, [[q[-1], q[0], T][::F.f]], TRIM)


FR, BK, SW, NE = (0, 1), (0, -1), (-1, 0), (1, 0)
RN, RR = np.array([25.2, 7.3]), 4.6                                       # round bay in the north corner (OSM, M)
RE, RQ = np.array([24.6, -13.6]), 4.2                                     # round bay in the east corner (OSM)
arcpts = lambda c, r, a0, a1, n=20: [(c[0] + r * np.cos(np.radians(a)), c[1] + r * np.sin(np.radians(a))) for a in np.linspace(a0, a1, n)]
Y1, X0, XR, YR0, YR1 = 11., -18.1, 30.15, 4.4, -9.4                       # arcade front, its south-west end; the restaurant wall and its two corners (M, OSM)


def veranda():
    """The arcade with the roof terrace: five small arches between two large ones (M: pitch 4.1, axes +-16)."""
    N = "veranda"; F = Flat(FR, Y1); xa = RN[0] - np.sqrt(RR ** 2 - (Y1 - RN[1]) ** 2); a0 = np.degrees(np.arctan2(Y1 - RN[1], xa - RN[0])); a1 = -np.degrees(np.arcsin((RN[1] - YR0) / RR))
    A = [arch(XC + (i - 2) * 4.1, 3.3, 3.8, 3.85, 1.15) for i in range(5)] + [box2(XC - 10.25, XC + 10.25, ZF, 3.85)] + [k for s in (-16, 16) for k in (arch(XC + s, 4.1, 3.8, 3.85, 1.1), box2(XC + s - 2.5, XC + s + 2.5, ZF, 3.85))]
    g = box2(X0, xa, ZF, 5.7).difference(unary_union(A).buffer(0)); slab(N, F, g, -.75, 0, WALL, back=True); face(N, F, box2(X0, xa, -.8, ZF), .05, PLINTH)
    for i in range(6): column(N, (XC + (i - 2.5) * 4.1, Y1 - .36), ZF, 3.9, .38)
    for s in (-16, 16):
        for t in (-2.28, 2.28): column(N, (XC + s + t, Y1 - .36), ZF, 3.9, .3)
    for i in range(5): slab(N, F, ringband(XC + (i - 2) * 4.1, 3.62, 3.95, 1.12, .24), 0, .1, TRIM)
    for i in (0, 1, 3, 4): block(N, (XC + (i - 2) * 4.1, Y1 - .36), FR, 3.2, -.22, .3, ZF, 1.35, TRIM); block(N, (XC + (i - 2) * 4.1, Y1 - .36), FR, 3.2, -.27, .36, 1.35, 1.5, TRIM)
    for x in (XC - 12.2, XC + 12.2, XC - 19.2, XC + 18.9): slab(N, F, arch(x, .5, 1.2, 3.75, .25, 8).buffer(.08), 0, .05, TRIM)
    S = Flat(SW, X0); c = 8.25; g = box2(4.9, Y1, ZF, 5.7).difference(arch(c, 4.1, ZF, 4., .8)); slab(N, S, g, -.7, 0, WALL, back=True); face(N, S, box2(4.9, Y1, -.8, ZF), .05, PLINTH); block(N, (X0 - .3, c), SW, 4., -.25, .25, ZF, 1.35, TRIM); block(N, (X0 - .3, c), SW, 4.1, -.3, .32, 1.35, 1.5, TRIM)
    for a in (Y1 - .42, 5.6): slab(N, S, Polygon([(a - .22, 4.9), (a + .22, 4.9), (a + .45, 5.75), (a - .45, 5.75)]), 0, .25, TRIM)
    slab(N, F, Polygon([(X0 + .2, 4.9), (X0 + .64, 4.9), (X0 + .87, 5.75), (X0, 5.75)]), 0, .25, TRIM)
    R = Arc(RN, RR, a1, a0); m = 60.; ws = [(m - 34, 2.35), (m, 1.65), (m + 34, 2.35)]; op = [arch(c, R.deg(w), 1.5, 3.7, 1.0) for c, w in ws]       # the three windows of the bay (M, v20)
    slab(N, R, box2(a1, a0, ZF, 5.7).difference(unary_union(op)), -.35, 0, WALL, edge=False); slab(N, R, box2(a1 - 2, a0 + 1, -.8, .75), 0, .22, TRIM)
    for (c, w), g in zip(ws, op): window(N, R, g, vs=4 if w > 2.5 else 3, hs=(.36, .72)); slab(N, R, arch(c, R.deg(w + .9), 3.95, 3.95, 1.3).difference(arch(c, R.deg(w + .5), 3.9, 3.95, 1.1)), 0, .1, TRIM); slab(N, R, box2(c - R.deg(w / 2 - .2), c + R.deg(w / 2 - .2), .75, 1.42), 0, .3, TRIM)
    for a in (m - 15.5, m + 15.5, m - 53, m + 53): column(N, RN + (RR + .06) * np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]), .75, 3.95, .3)
    path = [(X0, 4.9), (X0, Y1), (xa, Y1), *arcpts(RN, RR, a0, a1)[1:]][::-1]; cornice(N, path, 6.15, .75, .6); inner = ccw([(X0, 4.9), (X0, Y1), (xa, Y1), *arcpts(RN, RR, a0, a1)[1:], (21, YR0)])
    add(N, cap(inner, ZT), "#ddd6c8"); add(N, cap(inner, 5.7, up=False), SHADE); add(N, cap(ccw([(X0, 5), (X0, Y1), (xa + .5, Y1), (xa + .5, 5)]), ZF), FLOOR); q = [(X0 - .02, 5.4), (X0 - .02, Y1 + .02), (xa, Y1 + .02), *arcpts(RN, RR + .02, a0, a1 + 4, 10)[1:]][::-1]; rail(N, q, ZT, 7.4)
    B = Flat(FR, 6.05); dr = [(XC, 2.1, ZF, 4.6)] + [(XC + s, 1.5, 1.5 if abs(s) != 16 else ZF, 4.1) for s in (-16, -10, -7, -4, 4, 7, 10, 16)]; op = [arch(c, w, a, b - .5, .5, 12) for c, w, a, b in dr]; slab(N, B, box2(X0, 22.3, -.8, 5.7).difference(unary_union(op)), -.3, 0, WALL, edge=False)      # wall behind the arches: E, in shadow on all photos
    for g in op: window(N, B, g, -.25, 2, (.62,))
    core(N, [(X0 + .75, 4.95), (28.8, 4.95), (28.8, 4.8), (X0 + .75, 4.8)], 5.6); core(N, [tuple(RN), *arcpts(RN, 3.9, a0, a1, 12)], 5.6)
    N = "veranda_steps"                                                  # two long steps and three flights (v10)
    for i, (d, z) in enumerate(((2.0, .11), (1.6, .22))): prism(N, [(-17.4, Y1 - .1), (21., Y1 - .1), (21. + .1, Y1 + d + .4), (-17.4 - .1, Y1 + d + .4)], -.5, z, "#d9d1c1")
    for c, w in ((XC - 16, 6.4), (XC, 12.6), (XC + 16, 5.6)):
        for d, z in ((1.5, .33), (1.05, .45), (.55, ZF)): prism(N, rect((c, Y1 + d / 2 - .05), w + d * .5, d + .1, 0), -.5, z, "#ded7c9")


def hall():
    N = "hall"; x0, x1, y0, y1 = -9.7, 13.5, -10.4, 5.7; F = Flat(FR, y1); W = (10.35, 5.3, 3.85)      # the great window: centre height, half width, rise (M, four views)
    bow = ell(XC, W[0], W[1], W[2], 48).intersection(box2(-9, 13, 9.0, 16)); g = bow.union(box2(XC - 2.9, XC + 2.9, ZT, 9.8)); slab(N, F, box2(x0, x1, 5.7, 18.2).difference(g), -.75, 0, WALL, edge=False); face(N, F, box2(x0, x1, -.8, 5.7), 0, WALL)
    face(N, F, g, -.72, GLASS); eye = lambda t: arch(XC, 7.6 + 2 * t, 9.0, 9.05, 1.05 + t, 24)
    for a in np.linspace(12, 168, 8 + 1): c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); q = np.array([(XC + 2.7 * c, 9.2 + .9 * s), (XC + 5.35 * c, W[0] - .6 + 4.6 * s)]); e = unit(q[1] - q[0]); n = np.array([-e[1], e[0]]) * .17; face(N, F, Polygon([q[0] - n, q[0] + n, q[1] + n, q[1] - n]).intersection(bow), -.5, STEEL)       # ribs of the shell (E)
    for k in (.62, .82): face(N, F, ell(XC, 9.6, W[1] * k + .05, (W[2] + .7) * k + .05).difference(ell(XC, 9.6, W[1] * k - .05, (W[2] + .7) * k - .05)).intersection(bow).difference(eye(.3)), -.6, STEEL)
    face(N, F, bow.difference(bow.buffer(-.16)), -.48, STEEL); slab(N, F, eye(.28).difference(eye(-.28)).difference(box2(-9, 13, 8, 9.06)), -.7, -.3, TRIM); dw = arch(XC, 5.8, ZT, 9.0, .75, 16)
    for i in range(7): face(N, F, dw.intersection(box2(XC - 2.9 + i * 5.8 / 6 - .08, XC - 2.9 + i * 5.8 / 6 + .08, ZT, 10)), -.6, STEEL)
    face(N, F, box2(XC - 2.9, XC + 2.9, 8.5, 8.68), -.58, STEEL); face(N, F, box2(XC - 2.9, XC + 2.9, ZT, 6.9), -.6, STEEL)
    out = ell(XC, W[0], W[1] + .75, W[2] + .72, 48).intersection(box2(-9, 13, 8.75, 16)); slab(N, F, out.difference(ell(XC, W[0], W[1] + .35, W[2] + .33, 48)).difference(box2(XC - 4.6, XC + 4.6, 8, 9.3)), 0, .16, TRIM)
    for s in (-1, 1): slab(N, F, ell(XC + s * 4.7, 8.75, .62, .6, 16), 0, .22, TRIM); ornament(N, F, ell(XC + s * 5.1, 8.2, .9, .8, 14), .4, .2, 5)
    for s in (-1, 1):                                                    # leaves in the corners above the window
        r = Polygon([(XC + s * a, z) for a, z in ((8.1, 15.7), (3.2, 15.7), (3.9, 15.1), (5.6, 14.7), (6.6, 13.6), (7.2, 12.4), (7.4, 11.2), (8., 11.2))]); ornament(N, F, r.buffer(0), .42, .15, 3 + s)
    for q in ((x0, XC - 8.4), (XC + 8.4, x1)): slab(N, F, box2(*q, ZT, 17.3), 0, .28, WALL)
    P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for n, v, a, b in ((BK, y0, x0, x1), (SW, x0, y0, y1), (NE, x1, y0, y1)): face(N, Flat(n, v), box2(a, b, -.8, 18.2), 0, WALL)
    cornice(N, P, 18.35, 1.0, .5, True, dent=False)
    for a, b, k in ((P[2], P[3], 15), (P[0], P[1], 15), (P[1], P[2], 9), (P[3], P[0], 9)):       # the row of consoles
        a, b = np.array(a), np.array(b); e = unit(b - a); n = np.array([e[1], -e[0]])
        for i in range(k): c = a + (b - a) * (i + .5) / k; t = e * .42; Q = lambda s, d, z: [*(c + t * s + n * d), z]; f = [Q(-1, 0, 16.5), Q(1, 0, 16.5), Q(1, .72, 17.85), Q(-1, .72, 17.85), Q(-1, 0, 17.85), Q(1, 0, 17.85)]; add(N, [[f[0], f[1], f[2]], [f[0], f[2], f[3]], [f[0], f[3], f[4]], [f[1], f[5], f[2]]], SHADE)
    at_ = [(x0 + .55, y0 + .55), (x1 - .55, y0 + .55), (x1 - .55, y1 - .55), (x0 + .55, y1 - .55)]; add(N, loft([at(at_, 18.3), at(at_, 19.75)]), WALL); add(N, cap(at_, 19.75), TRIM); sweep(N, at_, [(0, 19.5), (.14, 19.55), (.14, 19.75), (0, 19.78)], TRIM, True)
    for c, n in along([*at_, at_[0]], 2.15, 2.4): block(N, c, n, 1.25, 0, .07, 18.75, 19.35, SHADE); block(N, c, n, .6, .05, .13, 18.9, 19.2, TRIM)
    M = lambda o: [(x0 + 1.15 + o, y0 + 1.15 + o), (x1 - 1.15 - o, y0 + 1.15 + o), (x1 - 1.15 - o, y1 - 1.15 - o), (x0 + 1.15 + o, y1 - 1.15 - o)]       # the mansard: concave, with two mouldings (v06)
    pr = [(0, 19.76), (.42, 20.4), (.8, 21.1), (1.08, 21.9), (.92, 21.95), (.95, 22.25), (1.42, 22.4), (1.6, 22.75), (1.65, 23.2), (1.45, 23.62), (1.4, 23.68), (1.4, 23.84)]; add(N, loft([at(M(o), z) for o, z in pr[:4]]), SLATE); add(N, loft([at(M(o), z) for o, z in pr[3:]]), ZINC); E = at(M(1.4), 23.84); r0, r1 = [XC - 4.3, -2.35, 25.95], [XC + 4.3, -2.35, 25.95]
    add(N, [[E[0], E[1], r1], [E[0], r1, r0], [E[1], E[2], r1], [E[2], E[3], r0], [E[2], r0, r1], [E[3], E[0], r0]], ZINC); seams(N, [(E[0], E[1], r1, r0), (E[2], E[3], r0, r1), (E[1], E[2], r1, r1), (E[3], E[0], r0, r0)]); kit.ridge(N, r0, r1, ZINC, .1)
    for p, r in ((E[0], r0), (E[3], r0), (E[1], r1), (E[2], r1)): kit.ridge(N, p, r, ZINC, .08)
    prism(N, rect((3., -2.35), .08, .08, 0), 25.8, 29.2, STEEL)


def seams(N, quads, step=1.15, h=.07, color="#7d888f"):
    """Standing seams on a metal roof: thin upright strips from the eave a-b up to the ridge d-c, square to the eave."""
    for a, b, c, d in quads:
        a, b, c, d = (np.array(k, float) for k in (a, b, c, d)); e = b - a; L = np.linalg.norm(e[:2]); e = e / L; g = Polygon([(0, 0), (L, 0), *[((k - a)[:2] @ e[:2], np.linalg.norm((k - a) - e * ((k - a)[:2] @ e[:2]))) for k in ((c, d) if np.linalg.norm(c - d) > .01 else (c,))]]); f = c - a - e * ((c - a)[:2] @ e[:2]); f = f / np.linalg.norm(f); u = unit(np.cross(e, f)); u = u if u[2] > 0 else -u
        for s in np.arange(step * .5, L, step):
            q = LineString([(s, 0), (s, 60)]).intersection(g.buffer(1e-6))
            if q.length < .4: continue
            p0, p1 = a + e * s, a + e * s + f * q.length; w = e * .035; t = u * h; add(N, [[p0 - w, p1 - w, p1 + t], [p0 - w, p1 + t, p0 + t], [p0 + w, p0 + t, p1 + t], [p0 + w, p1 + t, p1 + w]], color)


def turrets():
    for N, x, y in (("turret_west", XC - 10.65, 4.2), ("turret_north", XC + 10.65, 4.2), ("turret_east", XC + 10.65, -8.95), ("turret_south", XC - 10.65, -8.95)):
        sq = lambda h, c=0: [(x + a, y + b) for a, b in ((-h, -h + c), (-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c))]
        add(N, loft([at(sq(h, c), z) for h, c, z in ((1.75, .25, -.8), (1.75, .25, 18.3), (1.85, .3, 18.7), (2.3, .3, 19.6), (2.55, .3, 19.65), (2.55, .3, 20.0), (1.85, .3, 20.15), (1.85, .3, 21.1), (2.35, .7, 21.3), (2.4, .7, 21.55), (1.9, .7, 21.7), (1.75, .7, 22.5), (1.35, .55, 23.2), (1.0, .4, 23.55), (1.0, .4, 23.95))]), WALL)
        revolve(N, (x, y), [(1.1, 23.9), (1.1, 24.05), (.92, 24.15), (.92, 24.9), (1.02, 24.95), (1.02, 25.05), (.93, 25.1), (.8, 25.45), (.5, 25.72), (.02, 25.82)], TRIM, 14)
        for n in (FR, BK, SW, NE):
            F = Flat(n, (x if n[0] else y) + 1.75 * (n[0] + n[1])); c = y if n[0] else x; m = np.array(n, float); p = np.array([x, y])
            ball(N, [*(p + m * 1.62), 22.35], .95, TRIM, 1, (1 - .25 * abs(m[0]), 1 - .25 * abs(m[1]), .92)); block(N, p + m * 1.62, n, .42, .1, .68, 21.7, 22.75, SHADE)      # big shells with a band
            a = np.linspace(0, 2 * np.pi, 11); t = np.array([-n[1], n[0]]); G = lambda r, d: [np.array([*(p + m * d + t * r * np.cos(k)), 24.55 + r * 1.25 * np.sin(k)]) for k in a[:-1]]; A, B, C = G(.5, .85), G(.5, 1.28), G(.36, 1.3)       # medallions of the lantern
            add(N, [q for i in range(10) for q in ([A[i], A[(i + 1) % 10], B[(i + 1) % 10]], [A[i], B[(i + 1) % 10], B[i]], [B[i], B[(i + 1) % 10], C[(i + 1) % 10]], [B[i], C[(i + 1) % 10], C[i]])], TRIM); add(N, [[C[0], C[i], C[i + 1]] for i in range(1, 9)], SHADE)
            shell(N, F, c, 18.55, 2.1, 1.9, .62); slab(N, F, arch(c, 1.0, 19.3, 20.6, .35, 8), 0, .75, TRIM); ornament(N, F, box2(c - .8, c + .8, 16.2, 17.6), .36, .3, 7)
            for s in (-1, 1): slab(N, F, box2(c + s * 1.55 - .16, c + s * 1.55 + .16, 14.2, 18.4), 0, .1, TRIM)
        for s in ((-1, -1), (1, -1), (1, 1), (-1, 1)): ball(N, [x + s[0] * 1.45, y + s[1] * 1.45, 22.05], .52, TRIM, 1)


def crest(c, w, z0, h):
    """The curved gable over a side bay (v22, v10)."""
    q = [(1, 0), (1, .28), (.8, .3), (.62, .42), (.48, .72), (.3, .9), (.12, 1.), (0, 1.12)]; return Polygon([(c - w / 2 * a, z0 + h * b) for a, b in q] + [(c + w / 2 * a, z0 + h * b) for a, b in q[::-1][1:]])


def bays():
    for N, c, s in (("bay_west", XC - 16.1, -1), ("bay_north", XC + 16.1, 1)):
        F = Flat(FR, 5.4); a, b = sorted((XC + s * 11.8, XC + s * 20.1)); z = [(arch(c, 1.7, ZT + .1, 9.55, .35), 2, (.72,)), (box2(c - .32, c + .32, 10.75, 12.05), 1, ()), (box2(c - 2.45, c - 1.85, 7.2, 8.6), 1, ()), (box2(c + 1.85, c + 2.45, 7.2, 8.6), 1, ())] + [(arch(c, 2.1, 10.75, 11.3, .8).intersection(box2(c + t * .52, c + t * 1.05, 10, 13)), 1, ()) for t in (-1, 1)]
        if s > 0: z[0] = (box2(c - .3, c + .3, 7.3, 10.6), 1, (.5,))      # the north bay has a tall slit instead of the door (v20)
        slab(N, F, box2(a, b, 5.7, 14.2).difference(unary_union([k[0] for k in z])), -.28, 0, WALL, edge=False); face(N, F, box2(a, b, -.8, 5.7), -.12, WALL)
        for g, v, h in z: window(N, F, g, -.24, v, h, w=.07)
        slab(N, F, ringband(c, 2.5, 11.1, 1.3, .42, 7.2), 0, .14, TRIM); ornament(N, F, ringband(c, 2.55, 11.1, 1.3, .36, 7.2), .34, .22, 11); slab(N, F, arch(c, 5.6, 12.85, 12.9, .85).difference(arch(c, 5.2, 12, 12.7, .68)), 0, .55, TRIM); slab(N, F, box2(c - 1.2, c + 1.2, 10.25, 10.5), 0, .25, TRIM)
        for t in (-1, 1): ornament(N, F, ell(c + t * 2.15, 9.6, .55, 1.3, 14), .4, .3, 4)
        e0, e1 = sorted((XC + s * 13.4, XC + s * (19.4 if s > 0 else 19.9))); cornice(N, [(e1, 5.4), (e0, 5.4)], 14.45, .75, .4, dent=False); slab(N, F, crest(c, 6.2, 14.6, 1.95), -.4, .02, TRIM, back=True); ornament(N, F, ell(c, 16.55, .75, .5, 14), .34, .35, 9)
        x = XC + s * 19.6; prism(N, rect((x, 4.95), 1., 1., 0), 14.3, 15.9, WALL); prism(N, rect((x, 4.95), 1.25, 1.25, 0), 15.9, 16.15, TRIM); x = XC + s * 12.4; prism(N, rect((x, 5.1), .8, .7, 0), 14.4, 15.6, TRIM)
        core(N, [(a + .3, 2.05), (b - .1, 2.05), (b - .1, 5.05), (a + .3, 5.05)], 14.2)
        if s < 0: S = Flat(SW, a); face(N, S, box2(-6.9, 5.4, -.8, 14.6), 0, WALL); add(N, [[[a, 5.1, 14.5], [a, 2, 15.2], [b, 2, 15.6]], [[a, 5.1, 14.5], [b, 2, 15.6], [b, 5.1, 14.5]]], ZINC)
        else: face(N, Flat(NE, b), box2(3.9, 5.4, 5.7, 14.6), 0, WALL)


def pavilion():
    N = "pavilion"; X = -24.2; F = Flat(SW, X); c = -2.15; h = [(5.1, 15.0), (5.15, 15.9), (5.42, 16.45), (5.2, 16.72), (4.75, 16.7), (4.35, 16.3), (3.95, 15.75), (3.5, 15.45)]; top = [(3.5 * np.cos(t), 15.35 + .7 * np.sin(t)) for t in np.linspace(.15, np.pi - .15, 13)]; fin = [(7.35, -.8), (7.35, 2.5), (6.95, 2.55), (6.3, 3.0), (5.75, 3.65), (5.35, 4.5), (5.15, 5.5), (5.1, 6.6)]
    out = Polygon([(c + a, z) for a, z in fin + h + top] + [(c - a, z) for a, z in (h[::-1] + fin[::-1])]); win = arch(c, 4.8, 6.4, 9.5, 2.4, 24); sd = [arch(c + s * 2.05, .84, 4.5, 5.75, .14, 12) for s in (-1, 1)]; dr = arch(c, 1.66, 4.05, 6.55, .83, 16)
    doors = [arch(c + s * 6.15, 1.25, -.8, 1.15, .3, 12) for s in (-1, 1)]; ped = arch(c, 3.3, 6.35, 7.1, 1.65, 20).union(box2(c - 1.45, c + 1.45, 4.05, 6.5)).union(box2(c - 2.0, c + 2.0, 6.3, 6.75)); o = win.difference(ped); slab(N, F, out.difference(unary_union([o, *sd, dr, *doors])), -.95, 0, WALL, back=True)
    face(N, F, win, -.55, GLASS)
    for i in range(1, 12): x = c - 2.4 + i * .4; face(N, F, o.intersection(box2(x - .035, x + .035, 6, 12)), -.5, STEEL)
    face(N, F, o.difference(o.buffer(-.12)), -.48, STEEL); window(N, F, dr, -.5, 3, (.35, .62), STEEL)
    for q in sd: window(N, F, q, -.4, 2, (), STEEL)
    for q in doors: window(N, F, q, -.35, 2, (.62,), DOOR, .16)
    slab(N, F, ringband(c, 5.5, 9.5, 2.75, .36, 4.2, 24), 0, .16, TRIM); slab(N, F, ringband(c, 1.95, 6.55, .98, .5, 4.1, 16), 0, .14, TRIM); slab(N, F, Polygon([(c - .5, 7.75), (c + .5, 7.75), (c + .68, 9.15), (c - .68, 9.15)]), 0, .4, TRIM); ornament(N, F, ell(c, 8.4, .5, .55, 12), .3, .5, 8); ornament(N, F, ell(c, 12.45, .85, .35, 14), .3, .3, 6)
    for s in (-1, 1): slab(N, F, arch(c + s * 2.05, 1.15, 5.95, 6., .16, 10), 0, .2, TRIM); slab(N, F, Polygon([(c + s * 1.9, 3.35), (c + s * 3.1, 4.05), (c + s * 3.1, 4.3), (c + s * 1.9, 3.65)]).buffer(0), 0, .16, TRIM); slab(N, F, box2(c + s * 2.1, c + s * 4.15, 1.8, 2.02), 0, .22, TRIM); slab(N, F, box2(c + s * 3.1, c + s * 3.95, .05, .38), 0, .02, STEEL)
    for s in (-1, 1):
        for z in np.arange(4.9, 9.8, .95): slab(N, F, ell(c + s * 2.93, z, .16, .2, 8), .1, .26, TRIM)
    P = [(X, c + 3.95), (X, c - 3.95)]; sweep(N, P, [(0, 13.95), (.2, 14.0), (.75, 14.3), (.75, 14.42), (1.05, 14.45), (1.05, 14.62), (0, 14.85)], [SHADE, TRIM, SHADE, TRIM, TRIM, ZINC])
    for k in np.arange(-3.3, 3.31, .3): block(N, (X, c + k), SW, .15, 0, .6, 13.75, 14.12, SHADE, top=False)
    for s in (-1, 1): slab(N, F, Polygon([(c + s * 3.75, 12.7), (c + s * 3.4, 12.7), (c + s * 3.4, 14.1), (c + s * 3.75, 14.1)]).buffer(0), 0, .55, TRIM)
    lun = box2(c - 2.6, c + 2.6, 12.75, 13.6).difference(arch(c, 5.2, 11, 12.7, .75, 16)); slab(N, F, lun, 0, .06, TRIM); ornament(N, F, lun, .3, .12, 2)
    b = 1.95; sl = [(X + .1, c + b), (X - 1.05, c + b), (X - 1.05, c - b), (X + .1, c - b)][::-1]; prism(N, sl, 2.95, 3.2, TRIM); add(N, cap(ccw(sl), 2.95, up=False), TRIM); rail(N, [(X, c + b - .12), (X - .93, c + b - .12), (X - .93, c - b + .12), (X, c - b + .12)][::-1], 3.2, 4.1, 3.9, .3, .2, .05)      # balcony on a flared foot
    G = Flat(SW, X - .9); q = Polygon([(c - 1.2, -.8), (c + 1.2, -.8), (c + 1.25, 1.2), (c + 1.75, 2.95), (c - 1.75, 2.95), (c - 1.25, 1.2)]).difference(arch(c, 1., .45, 1.6, .5, 12)); slab(N, G, q, -.9, 0, TRIM); face(N, F, arch(c, 1., .45, 1.6, .5, 12), .02, "#cbbd9f")
    for s in (-1, 1):
        y = c + s * 7.35; ball(N, [X + .45, y - s * .2, 2.8], .42, TRIM, 1); face(N, Flat(FR if s > 0 else BK, c + s * 4.65), box2(X + .5, -9.6, -.8, 14.4), 0, WALL); prism(N, rect((X + 1.0, c + s * 6.0), 1.6, 2.6, 0), -.8, 2.35, WALL)
        p = [(X + .9, c + s * 4.65), (-9.7, c + s * 4.65)]; cornice(N, p[::-1] if s > 0 else p, 14.75, .85, .5); 
        prism(N, rect((-18.6, c + s * 4.75), .8, .8, 0), 14.2, 15.75, WALL); prism(N, rect((-18.6, c + s * 4.75), 1.05, 1.05, 0), 15.75, 15.95, TRIM)
    core(N, [(X + .9, c - 4.6), (-9.75, c - 4.6), (-9.75, c + 4.6), (X + .9, c + 4.6)], 14.4)
    e = [[X + .6, c - 4.6, 14.95], [-9.7, c - 4.6, 14.95], [-9.7, c + 4.6, 14.95], [X + .6, c + 4.6, 14.95]]; r0, r1 = [-19.4, c, 17.1], [-9.7, c, 17.1]; add(N, [[e[0], e[1], r1], [e[0], r1, r0], [e[2], e[3], r0], [e[2], r0, r1], [e[3], e[0], r0]], ZINC); seams(N, [(e[0], e[1], r1, r0), (e[2], e[3], r0, r1), (e[3], e[0], r0, r0)]); kit.ridge(N, r0, r1, ZINC, .09)
    for k in (e[0], e[3]): kit.ridge(N, k, r0, ZINC, .08)
    prism(N, rect((-14.8, -1.2), 1.9, 1.5, 0), 15.5, 18.0, "#9aa6ac")      # plant box, only after the restoration (v06, v10)


def annexes():
    """The two low stair blocks beside the pavilion. The front one is on five photos, the sea one on two."""
    for N, s in (("annex_west", 1), ("annex_south", -1)):
        ya, yb = YC + .15 + s * 4.6, YC + .15 + s * (7.6 if s > 0 else 7.35); x0, x1 = -22.8, -18.1; F = Flat(FR if s > 0 else BK, yb); c = -20.65; op = [box2(c - .55, c + .55, 7.25, 9.1), arch(c, 1.1, 2.15, 4.55, .12, 12)]; slab(N, F, box2(x0, x1, -.8, 10.6).difference(unary_union(op)), -.25, 0, WALL, edge=False)
        for q in op: window(N, F, q, -.22, 2, (.62,))
        slab(N, F, ringband(c, 3.0, 9.55, .85, .25), 0, .12, TRIM); slab(N, F, box2(c - .8, c + .8, 1.8, 2.0), 0, .2, TRIM); slab(N, F, box2(c - .85, c + .85, 5.95, 6.1), 0, .28, TRIM); slab(N, F, arch(c, 1.1, -.8, .25, .45, 12), 0, .02, GLASS); face(N, F, box2(x0, x1, -.8, .75), .05, PLINTH)
        for t in (-1, 1): slab(N, F, box2(c + t * .6 - .1, c + t * .6 + .1, 5.1, 5.95), 0, .16, TRIM)
        core(N, [(x0 + .3, ya), (x1, ya), (x1, yb - s * .3), (x0 + .3, yb - s * .3)], 10.6); S = Flat(SW, x0); a, b = sorted((ya, yb)); face(N, S, box2(a, b, -.8, 10.6), 0, WALL); m = (a + b) / 2 + s * .25; slab(N, S, ringband(m, 1.1, 9.3, .2, .18), 0, .14, TRIM); slab(N, S, box2(m - .35, m + .35, 7.4, 9.1), 0, .16, TRIM); ornament(N, S, box2(m - .5, m + .5, 6.9, 9.3), .33, .28, 13)
        P = [(x1, yb), (x0, yb), (x0, ya)]; P = P if s > 0 else P[::-1]; cornice(N, P, 10.95, .6, .4); prism(N, ccw([(x0 + .1, ya), (x0 + .1, yb - s * .1), (x1, yb - s * .1), (x1, ya)]), 10.6, 11.25, WALL); 
        for q, w, d in (((x0 + .75, yb - s * .3), 1.4, .5), ((x0 + .3, yb - s * .75), .5, 1.4), ((x1 - .5, yb - s * .3), .9, .5)): prism(N, rect(q, w, d, 0), 11., 11.65, TRIM)
        R = [[x0 + .3, yb - s * .3, 11.27], [x1, yb - s * .3, 11.27], [x1, ya, 12.5], [x0 + 1.7, ya, 12.7], [x0 + .3, ya, 11.27]]; f = [[R[0], R[1], R[2]], [R[0], R[2], R[3]], [R[0], R[3], R[4]]]; add(N, f if s < 0 else [k[::-1] for k in f], SLATE)


def bump(x, c, w=2.35, h=.72):
    """Rise of the curved eave over a window: 0 outside, h in the middle, with the soft S of the photos."""
    t = np.clip(np.abs(np.asarray(x, float) - c) / w, 0, 1); return h * (.5 + .5 * np.cos(np.pi * t))


def portal(N, F, c, w, z0, z1): slab(N, F, ringband(c, w, z1 - w / 2, w / 2, .2, z0, 12), -.2, .12, TRIM); slab(N, F, box2(c - .16, c + .16, z1 + .1, z1 + .5), -.2, .16, TRIM)


def sea_wing():
    """Two storeys towards the sea. The north-east half is the mirror of the south-west half (v05 shows both in part)."""
    N = "sea_wing"; m = lambda x: 2 * XC - x; xa, xb, xc, xd = -18.7, -10.35, m(-10.35), m(-18.7); ya, yb, yc = -9.4, -15.85, -20.9; zc, ze = 6.05, 12.95
    def walls(F, a, b, ops, dz=None):
        k = np.linspace(a, b, 25); top = [(a, ze - .5), (b, ze - .5)] if dz is None else [(x, ze - .5 + bump(x, dz)) for x in k]; g = Polygon([(b, -.8), *top[::-1], (a, -.8)]).buffer(0); slab(N, F, g.difference(unary_union([o[0] for o in ops])) if ops else g, -.35, 0, WALL, edge=False)
        for o, v, h in ops: window(N, F, o, -.33, v, h)
    up = lambda c, w, z0=7.3, z1=10.95: (arch(c, w, z0, z1 - w / 2 * .95, w / 2 * .95), 4, (.3, .62)); lo = lambda c, w, z0, z1, r: (arch(c, w, z0, z1 - r, r), 4, (.36, .7))
    S = Flat(BK, yc); cs = [XC + (i - 2) * 4.35 for i in range(5)]; walls(S, xb, xc, [up(c, 2.8) for c in cs] + [lo(c, 2.85, .5, 5.15, 1.35) for c in cs])
    for c in cs:
        slab(N, S, ringband(c, 3.05, 9.6, 1.45, .28, 7.0), 0, .1, TRIM); slab(N, S, box2(c - 1.55, c + 1.55, 7.05, 7.25), 0, .22, TRIM); portal(N, S, c, 1.15, .45, 2.45); slab(N, S, box2(c - 1.75, c + 1.75, .5, .68), -.1, .5, TRIM)
        for t in (-.75, .75): slab(N, S, box2(c + t - .55, c + t + .55, 6.5, 6.95), 0, .06, SHADE)
    for c, F in ((-14.75, Flat(BK, yb)), (m(-14.75), Flat(BK, yb))):
        a, b = (xa, xb) if c < 0 else (xc, xd); walls(F, a, b, [up(c, 3.1, 7.45, 11.2), lo(c, 3.8, .45, 4.8, 1.2)] if c < 0 else [(arch(c + k - .25, .55, 10.7, 11.85, .25, 8), 1, ()) for k in (-1.05, 0, 1.05)], c)
        if c < 0:
            slab(N, F, ringband(c, 3.4, 9.7, 1.7, .3, 7.4), 0, .1, TRIM); balc(N, F, c, 3.2); portal(N, F, c + .1, 1.2, .3, 2.65)
            for t in (-2.6, 2.6): slab(N, F, arch(c + t, .42, .8, 3.6, .22, 8), 0, .02, SHADE); column(N, (c + t * .84, yb - .1), .2, 3.7, .2)
    for F, c, w in ((Flat(SW, xa), -12.8, 3.0), (Flat(SW, xb), -18.05, 2.7), (Flat(NE, xc), -18.05, 2.7)):
        a, b = (yb, ya) if F.v == xa else (yc, yb); walls(F, a, b, [up(c, w, 7.45, 11.05)] + [lo(c, 3.0, 1.3, 4.6, .8) if F.v == xa else lo(c, 2.8, .5, 5.3, 1.35)]); slab(N, F, ringband(c, w + .3, 9.75, w / 2 + .05, .28, 7.4), 0, .1, TRIM); balc(N, F, c, w)
        if F.v != xa: portal(N, F, c, 1.15, .45, 2.5)
    face(N, Flat(NE, xd), box2(yb, ya, -.8, ze), 0, WALL)
    cv = lambda c, a, b: [(x, yb) for x in np.linspace(a, b, 17)]; P = [(xa, ya), (xa, yb), *cv(0, xa + 1.4, xb - 1.6), (xb, yb), (xb, yc), (xc, yc), (xc, yb), *cv(0, xc + 1.6, xd - 1.4), (xd, yb), (xd, ya)]; dz = np.array([bump(x, -14.75) + bump(x, m(-14.75)) if y == yb else 0. for x, y in P])
    cornice(N, P, ze, .5, .5, dz=dz); dentils(N, P, ze - .8, ze - .45, .3, .8, .24, lambda c: float(bump(c[0], -14.75) + bump(c[0], m(-14.75))) if abs(c[1] - yb) < .01 else 0.)
    mid = [(xa, ya), (xa, yb), (xb, yb), (xb, yc), (xc, yc), (xc, -17.)]; cornice(N, mid, zc - .1, .5, .5)
    sweep(N, P, [(-.45, ze), (-.1, ze), (-.1, ze + 1.0), (.02, ze + 1.02), (.02, ze + 1.15), (-.5, ze + 1.15), (-.5, ze)], [WALL, WALL, TRIM, TRIM, TRIM, WALL], dz=dz * 1.35)       # parapet
    for x, y in [(xa, yb), (xb, yb), (xb, yc), (xc, yc), (xc, yb), (xd, yb)] + [((a + b) / 2, yc) for a, b in zip(cs, cs[1:])] + [(-17.6, yb), (-12.1, yb), (m(-17.6), yb), (m(-12.1), yb)]: prism(N, rect((x + (.3 if x == xa or x == xc and y == yc else 0), y + .28), .75, .7, 0), ze + .1, ze + 1.4, TRIM); prism(N, rect((x, y + .28), 1., .95, 0), ze + 1.4, ze + 1.55, TRIM)
    for a, b in [(xb, xc)]:
        for i in range(10): x = a + (b - a) * (i + .5) / 10; slab(N, S, box2(x - .75, x + .75, ze + .4, ze + .75), .1, .13, GLASS)
    z0, z1 = ze + .45, 16.0; r0, r1 = [-6.2, -10.4, z1], [m(-6.2), -10.4, z1]; q = lambda x, y: [x, y, z0]; L = [q(xa + .3, ya), q(xa + .3, yb + .4), q(xb + .3, yb + .4), q(xb + .3, yc + .4)]; Rr = [q(m(k[0]), k[1]) for k in L[::-1]]; add(N, [[a, b, r0] for a, b in zip(L, L[1:])] + [[L[-1], Rr[0], r1], [L[-1], r1, r0]] + [[a, b, r1] for a, b in zip(Rr, Rr[1:])], ZINC); seams(N, [(L[-1], Rr[0], r1, r0)])
    for c in (-3., 2.5, 5.4): prism(N, rect((c, -15.), .8, .8, 0), 14., 15.6, WALL); prism(N, rect((c, -15.), 1., 1., 0), 15.6, 15.72, ZINC)
    core(N, [(xa + .4, ya), (xa + .4, yb + .4), (xb + .4, yb + .4), (xb + .4, yc + .4), (xc - .4, yc + .4), (xc - .4, yb + .4), (xd - .4, yb + .4), (xd - .4, ya), (xc, -10.3), (xb, -10.3)], ze - .6)
    N = "sea_box"; x0, x1, y0 = 16.4, 22.05, -20.05; F = Flat(BK, y0); c = 18.2; op = [(arch(c, 2.75, .4, 2.55, 1.2), 4, (.4, .7))] + [(box2(c + .27 + t - .27, c + .27 + t + .27, 6.5, 8.1), 1, ()) for t in (-1.08, 0, 1.08)]; slab(N, F, box2(x0, x1, -.8, 10.9).difference(unary_union([o[0] for o in op])), -.3, 0, WALL, edge=False)
    for g, v, h in op: window(N, F, g, -.28, v, h)
    slab(N, F, ringband(c, 2.95, 2.6, 1.25, .2, .4), 0, .08, TRIM); face(N, Flat(SW, x0), box2(y0, yb, -.8, 10.9), 0, WALL); G = Flat(NE, x1); op = [arch(-18.4, .7, 1.4, 4.2, .35, 12), arch(-18.4, .8, 7.4, 8.9, .4, 12)]; slab(N, G, box2(y0, yb, -.8, 10.9).difference(unary_union(op)), -.25, 0, WALL, edge=False)
    for g in op: window(N, G, g, -.22, 2, (.6,)); slab(N, G, ringband(-18.4, g.bounds[2] - g.bounds[0] + .1, g.bounds[3] - .4, .42, .18), 0, .1, TRIM)
    B = [(x0, yb), (x0, y0), (x1, y0), (x1, yb)]; core(N, [(x0 + .4, y0 + .4), (x1 - .4, y0 + .4), (x1 - .4, yb), (x0 + .4, yb)], 10.4); add(N, cap(B, 10.55), ZINC); cornice(N, B, zc + .1, .55, .5); sweep(N, B, [(0, 8.35), (.16, 8.4), (.16, 8.55), (0, 8.6)], TRIM); sweep(N, B, [(0, 10.0), (.3, 10.1), (.3, 10.3), (0, 10.35)], TRIM); sweep(N, B, [(0, 10.75), (.1, 10.78), (.1, 10.92), (-.25, 10.92), (-.25, 10.5)], TRIM)


def balc(N, F, c, w):
    """The low balustrade under an upper window."""
    slab(N, F, box2(c - w / 2 - .2, c + w / 2 + .2, 7.2, 7.38), 0, .32, TRIM); slab(N, F, box2(c - w / 2 - .1, c + w / 2 + .1, 6.45, 6.6), 0, .28, TRIM); slab(N, F, box2(c - .12, c + .12, 6.6, 7.2), 0, .26, TRIM)
    for i in range(10):
        x = c - w / 2 + w * (i + .5) / 10; slab(N, F, box2(x - .06, x + .06, 6.6, 7.2), .08, .2, TRIM)


def restaurant():
    """The north-east end: three large windows, a curved upper front, the glass dome and the great gable behind it."""
    N = "restaurant"; F = Flat(NE, XR); c0 = -2.25; cs = [c0 + k for k in (-4.1, 0, 4.1)]; op = [arch(c, 3.25, 1.45, 3.7, 1.0) for c in cs]; slab(N, F, box2(YR1, YR0, -.8, 5.7).difference(unary_union(op)), -.35, 0, WALL, edge=False)
    for g in op: window(N, F, g, -.3, 6, (.34, .7))
    for c in cs: slab(N, F, arch(c, 4.1, 3.8, 3.85, 1.25).difference(arch(c, 3.6, 3.7, 3.85, 1.05)), 0, .1, TRIM); slab(N, F, box2(c - 1.55, c + 1.55, .3, 1.35), 0, .2, TRIM); slab(N, F, box2(c - 1.65, c + 1.65, 1.35, 1.45), 0, .28, TRIM)
    for y in (cs[0] - 2.05, cs[0] + 2.05, cs[1] + 2.05, cs[2] + 2.05): column(N, (XR + .02, y), -.1, 3.85, .3)
    for n, v, x0 in ((FR, YR0, 28.2), (BK, YR1, 24.8)): W = Flat(n, v); g = arch(29.35, .95 if n == FR else 1.7, 1.5, 3.9, .45, 12) if n == FR else arch(28.6, 1.9, 1.5, 3.7, .9); slab(N, W, box2(x0, XR, -.8, 5.7).difference(g), -.3, 0, WALL, edge=False); window(N, W, g, -.28, 2, (.7,))
    cornice(N, [(25.2, YR1), (XR, YR1), (XR, YR0), (28.6, YR0)], 6.15, .75, .6); X, c0 = 27.6, -1.9; a, b = c0 - 6.95, c0 + 6.95; add(N, [[[XR, YR1, 6.36], [XR, YR0, 6.36], [X, YR0, 6.6]], [[XR, YR1, 6.36], [X, YR0, 6.6], [X, YR1, 6.6]]], ZINC)
    G = Flat(NE, X); y = np.linspace(a, b, 25); top = lambda y: 10.45 + 1.2 * np.sqrt(np.clip(1 - ((np.asarray(y) - c0) / 6.95) ** 2, 0, 1)); w6 = [(c0 + (i - 2.5) * 2.05, z) for i, z in enumerate((9.65, 10.0, 10.12, 10.12, 10.0, 9.65))]; op = [arch(c, 1.36, 7.45, z - .5, .5, 14) for c, z in w6]
    slab(N, G, Polygon([(b, 5.7), *zip(y[::-1], top(y[::-1])), (a, 5.7)]).difference(unary_union(op)), -.45, 0, WALL, edge=False)
    for g in op: window(N, G, g, -.4, 3, (.33, .72))
    for c, z in w6: slab(N, G, arch(c, 1.75, z - .6, z - .5, .72).difference(arch(c, 1.4, z - .8, z - .5, .54)), 0, .08, TRIM)
    for i in range(7): c = c0 + (i - 3) * 2.05; slab(N, G, box2(c - .32, c + .32, 6.5, 7.45), 0, .3, TRIM); slab(N, G, arch(c, .62, 7.4, 9.3 if 0 < i < 6 else 8.9, .2, 12), 0, .06, TRIM)
    for i in range(6):
        c = c0 + (i - 2.5) * 2.05; slab(N, G, box2(c - .75, c + .75, 7.25, 7.42), 0, .22, TRIM)
        for k in (-.4, -.13, .13, .4): slab(N, G, box2(c + k - .05, c + k + .05, 6.65, 7.25), 0, .14, TRIM)
    p = [(X, k) for k in y]; sweep(N, p, [(0, -.42), (.12, -.4), (.18, -.12), (.42, -.08), (.42, .06), (-.5, .16)], [TRIM, SHADE, TRIM, TRIM, ZINC], dz=top(y))
    for s in (-1, 1): prism(N, rect((X - .1, c0 + s * 7.25), .8, .7, 0), 6.4, 10.5, TRIM); ball(N, [X - .1, c0 + s * 7.25, 10.85], .46, TRIM, 1)
    XG = 21.9; T = np.linspace(X - .4, XG, 5); Zr = [np.c_[np.full(25, x), y, top(y) * (1 - t) + (11.75 - .0 * y) * t] for x, t in zip(T, np.linspace(0, 1, 5))]; add(N, [k for A, B in zip(Zr, Zr[1:]) for i in range(24) for k in ([A[i], A[i + 1], B[i + 1]], [A[i], B[i + 1], B[i]])], ZINC)
    u = np.radians(np.linspace(-90, 90, 19)); dome = lambda q, k=1.: np.c_[XG + 5.0 * k * np.cos(q) * np.cos(u), YC + 5.6 * k * np.cos(q) * np.sin(u), np.full(19, 11.7 + 2.95 * k * np.sin(q))]; D = [dome(q) for q in np.radians([0, 12, 25, 38, 52, 66, 80, 89.9])]; add(N, [k for A, B in zip(D, D[1:]) for i in range(18) for k in ([A[i], A[i + 1], B[i + 1]], [A[i], B[i + 1], B[i]])], "#7e8d97")
    for i in range(1, 18, 2):                                             # ribs of the dome
        for A, B in zip(D[:-2], D[1:-1]): kit.ridge(N, A[i], B[i], "#a9b4ba", .05)
    U = Flat(FR, 5.05); g = Polygon([(XG, 5.7), (X, 5.7), (X, 10.3), (25.6, 10.75), (XG, 11.2)]); op = [box2(k - .33, k + .33, 7.4, 8.7) for k in (25., 22.75)]; slab(N, U, g.difference(unary_union(op)), -.3, 0, WALL, edge=False)      # upper side wall with a row of small fans (v20)
    for q in op: window(N, U, q, -.25, 1, (), WOODF, .07)
    for i in range(7): x = 22.4 + i * .75; slab(N, U, arch(x, .62, 9.55, 10.2, .5, 12), 0, .32, TRIM)
    sweep(N, [(X, 5.05), (XG, 5.05)], [(0, 9.35), (.35, 9.6), (.35, 9.72), (0, 9.74)], TRIM); add(N, [[[X, 5.05, 10.3], [25.6, 5.05, 10.75], [25.6, 4.4, 10.9]], [[25.6, 5.05, 10.75], [XG, 5.05, 11.2], [XG, 4.4, 11.75]], [[25.6, 5.05, 10.75], [XG, 4.4, 11.75], [25.6, 4.4, 10.9]]], ZINC)
    face(N, Flat(BK, YR1), box2(XG, X, 5.7, 10.6), 0, WALL)
    core(N, [(XG, -8.3), (X - .5, -8.3), (X - .5, 4.6), (XG, 4.6)], 10.4); core(N, [(X, YR1 + .4), (XR - .4, YR1 + .4), (XR - .4, YR0 - .4), (X, YR0 - .4)], 5.6)
    N = "gable"; H = Flat(NE, XG); yy = np.linspace(-7., 7., 29); cz = lambda t: 17.75 - .058 * np.asarray(t) ** 2; body = Polygon([(YC - 7., 0), (YC + 7., 0), *[(YC + t, cz(t)) for t in yy[::-1]]]); blk = Polygon([(YC - .95, 14.6), (YC + .95, 14.6), (YC + .95, 16.6), (YC + 1.1, 17.0), (YC + 1.6, 17.35), (YC + 1.65, 18.3), *[(YC + 1.65 * np.cos(t), 18.3 + .7 * np.sin(t)) for t in np.linspace(.2, np.pi - .2, 11)], (YC - 1.65, 18.3), (YC - 1.6, 17.35), (YC - 1.1, 17.0), (YC - .95, 16.6)])
    slab(N, H, box2(YC - 7.7, YC + 7.7, -.8, 11.6), -.9, 0, WALL); slab(N, H, body.intersection(box2(-20, 20, 11.6, 30)), -.9, 0, WALL, back=True); slab(N, H, blk, -1.05, .5, TRIM, back=True); slab(N, H, arch(YC, 1.2, 14.9, 17.3, .5, 12), .5, .56, SHADE)
    for t in (-1, 1): slab(N, H, Polygon([(YC + t * 1.3, 17.9), (YC + t * 2.35, 17.95), (YC + t * 2.3, 18.25), (YC + t * 1.3, 18.75)]).buffer(0), -1., .55, TRIM)
    sweep(N, [(XG, YC + t) for t in yy], [(0, -.45), (.3, -.3), (.45, -.28), (.45, .02), (.3, .1), (-1., .1), (-1., -.3)], TRIM, dz=cz(yy)); el = lambda k: Polygon([*zip(YC + 6.2 * k * np.cos(np.linspace(0, np.pi, 25)), 11.5 + 3.5 * k * np.sin(np.linspace(0, np.pi, 25)))]); band = el(1.12).difference(el(.95)); slab(N, H, band, 0, .22, TRIM); ornament(N, H, el(1.08).difference(el(.98)), .33, .32, 15)
    for t in (-1, 1):
        for k in range(7): q = t * (1.4 + k * .8); slab(N, H, box2(YC + q - .27, YC + q + .27, cz(q) - 1.75, cz(q) - 1.05), 0, .16, SHADE)
        z = 15.25 if t > 0 else 15.65; p = (XG - .45, YC + t * 7.45); prism(N, rect(p, 1.25, 1.0, 0), 10., z, WALL); prism(N, rect(p, 1.5, 1.25, 0), z, z + .25, TRIM)
    B0, B1 = [[np.array([x, YC + t, cz(t) - .3]) for t in yy] for x in (XG - .8, 13.4)]; add(N, [k for i in range(28) for k in ([B0[i], B0[i + 1], B1[i + 1]], [B0[i], B1[i + 1], B1[i]])], SLATE)      # barrel roof behind the gable (v21)
    core(N, [(13.5, YC - 7.), (XG - .95, YC - 7.), (XG - .95, YC + 7.), (13.5, YC + 7.)], 14.6)
    N = "rotunda_east"; a0, a1 = -131., 84.; R = Arc(RE, RQ, a0, a1); m = -30; ws = [(m + s * 52, w) for s, w in ((-1, 2.1), (0, 2.2), (1, 2.1))]; op = [arch(c, R.deg(w), 1.45, 3.7, 1.0) for c, w in ws]; slab(N, R, box2(a0, a1, -.8, 5.7).difference(unary_union(op)), -.35, 0, WALL, edge=False); slab(N, R, box2(a0, a1, -.8, .55), 0, .3, TRIM)
    for (c, w), g in zip(ws, op): window(N, R, g, -.32, 4, (.34, .7)); slab(N, R, arch(c, R.deg(w + .9), 3.95, 3.95, 1.3).difference(arch(c, R.deg(w + .5), 3.9, 3.95, 1.1)), 0, .1, TRIM); slab(N, R, box2(c - R.deg(w / 2 - .2), c + R.deg(w / 2 - .2), .55, 1.4), 0, .28, TRIM)
    for a in (m - 25, m + 25, m - 76, m + 76): column(N, RE + (RQ + .06) * np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]), .55, 3.95, .28)
    core(N, [tuple(RE), *arcpts(RE, 3.7, a0, a1, 12)], 5.6); cornice(N, arcpts(RE, RQ, a0, a1, 26), 6.15, .75, .6); add(N, cap(ccw([tuple(RE), *arcpts(RE, RQ, a0, a1, 26)]), 6.36), FLOOR)
    Q = Arc(RE, 3.95, a0, a1); m = -36; cs = [m + k * 30.5 for k in (-2, -1, 0, 1, 2)]; slab(N, Q, box2(a0, a1, 6.3, 10.75).difference(unary_union([arch(c, Q.deg(1.75), 7.35, 8.75, .8) for c in cs])), -.3, 0, WALL, edge=False); I = Arc(RE, 3.2, a0, a1, 15); face(N, I, box2(a0, a1, 6.3, 10.6), 0, SHADE)
    for i, c in enumerate(cs): window(N, I, arch(c, I.deg(1.0), 7.3, 8.8, .45, 12), .03, 2, (.68,)); slab(N, Q, arch(c, Q.deg(2.1), 8.75, 8.8, 1.02).difference(arch(c, Q.deg(1.8), 8.7, 8.8, .84)), 0, .1, TRIM)
    for a in [m + k * 30.5 for k in (-2.5, -1.5, -.5, .5, 1.5, 2.5)]: e = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]); revolve(N, RE + 3.95 * e, [(.24, 7.3), (.2, 7.5), (.2, 8.6), (.28, 8.8)], TRIM, 10); block(N, RE + 3.95 * e, e, .55, -.1, .35, 6.3, 7.35, TRIM)
    sweep(N, arcpts(RE, 3.95, a0, a1, 26), [(0, 9.95), (.18, 10.0), (.18, 10.15), (0, 10.2)], TRIM); sweep(N, arcpts(RE, 3.95, a0, a1, 26), [(0, 10.6), (.25, 10.7), (.25, 10.95), (-.35, 11.0), (-.35, 10.6)], TRIM); add(N, cap(ccw([tuple(RE), *arcpts(RE, 3.9, a0, a1, 26)]), 10.75), ZINC)


def turn():
    """Building frame -> site axes (x east, y north)."""
    M = np.array([[*EU, 0], [*EV, 0], [0, 0, 1]])
    for k in parts: parts[k] = [(t @ M, c) for t, c in parts[k]]


def build():
    """All parts of the building, without the surroundings, in site axes. The names stay the same between builds."""
    parts.clear(); veranda(); hall(); turrets(); bays(); pavilion(); annexes(); sea_wing(); restaurant(); turn(); return parts


if __name__ == "__main__":
    import shore; build(); n = sum(len(t) for p in parts.values() for t, _ in p); kit.ground = shore.ground; air = {k: v for k, v in kit.floating().items()}; print("building:", n, "triangles; in the air:", air or "nothing")
    shore.surroundings(kit, HERE + "/site/trees.json"); kit.export(HERE + "/site/cazino-constanta.glb")
