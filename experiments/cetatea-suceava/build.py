"""Cetatea de Scaun a Sucevei: build.py -> parts (kit), site/cetatea-suceava.glb, site/trees.json.
Metres, x east, y north from O = EPSG:3844 (595559, 683629); z = 0 the grass of the inner courtyard.
The walls are traced on the drone photo of 2019 (trace.py) and laid in space with its solved camera (fit.py, measure.py).
Numbers: M = measured on the solved views, E = read by eye, A = assumed. The model shows the state after the restoration of 2015."""
import json, os, sys, zlib, numpy as np, shapely
from shapely.geometry.polygon import orient
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "monument_kit")]
import kit, trace
from kit import parts, add, cap, loft, at, rect, ccw, prism, ngon, panel, KIND, Polygon, LineString, Point, unary_union
from measure import on_plane

LOOK = {"new": ("#c6beab", "#d8d1bf"), "old": ("#a39a89", "#b4ac98")}          # face and top of the walls (E, photo of 2019)
COL = {"gravel": "#a89e8c", "earth": "#93826a", "stone_old": "#aaa18e"}
GRASS, GRASS2, MOAT, SAND, PATH, ROAD, PAVE, WOODC, DARK, FRAME, ROOF, ROOF2, FOREST, MEADOW = "#6f8b43", "#647f3d", "#6d8341", "#a8976f", "#b3a385", "#9b978e", "#b7b2a8", "#6e5440", "#2f2a28", "#d9ceb0", "#8d8e90", "#7c7d80", "#4f6633", "#728646"
KIND.update({c: 5 for pair in LOOK.values() for c in pair}); KIND.update({"#aaa18e": 5, ROOF: 2, WOODC: 3})

# --- ground levels (M on the views, +-2 m) ---
DEM0 = 332.5          # elevation of z = 0: GEDTM30 in the courtyard
FLOOR = -7.5          # floor of the moat
EDGE = -1.2           # the top of the counterscarp

# the centre line of the outer walls (crop, x, y, height): inside it the ground is the courtyard
RING = [("q4", 1200, 668, 5.5), ("q4", 900, 720, 4), ("q4", 740, 815, 3), ("q4", 760, 990, 3.2), ("q4", 560, 1080, 3), ("q4", 460, 940, 2.6), ("q4", 60, 1000, 2.5),
        ("q3", 1390, 1170, 2.4), ("q3", 1130, 1190, 2.4), ("q3", 960, 830, 2), ("q3", 640, 480, 2.2), ("q3", 500, 540, 1.8), ("q3", 390, 180, 2),
        ("q1", 220, 1040, 3.3), ("q1", 80, 960, 3.5), ("q1", 265, 690, 3.4), ("q1", 460, 440, 3.6), ("q1", 840, 230, 3.4), ("q1", 1155, 100, 4.6), ("q1", 1390, 195, 2.2),
        ("q2", 200, 100, 2.2), ("q2", 520, 65, 5.5), ("q2", 700, 340, 4.4), ("q2", 1050, 560, 4.6), ("q2", 1250, 735, 5.3), ("q2", 1420, 890, 5.2),
        ("q4", 1235, 30, 6), ("q4", 1550, 300, 6), ("q4", 1500, 460, 5.2), ("q4", 1412, 525, 5.5)]
# the outer edge of the moat (the counterscarp): traced on the east and south, assumed in the south-west and north
MOAT_EDGE = [(60, 52), (70, 43), (75.4, 30.7), (81.2, 18.4), (83.5, 2), (80, -18), (70, -36), (56, -52), (46, -57.4), (32.5, -63.2), (21, -68.3), (2, -71), (-20, -68), (-34, -58), (-28, -44), (0, 0), (40, 30)]
PLATEAU = [(70, 43), (75.4, 30.7), (81.2, 18.4), (83.5, 2), (80, -18), (70, -36), (56, -52), (46, -57.4), (32.5, -63.2), (21, -68.3), (2, -71), (-20, -68), (-34, -58), (-75, -150), (-100, -800), (800, -800), (800, 120), (110, 90)]


def xy(crop, x, y, z):
    """A pixel of a crop of trace.py on the plane z."""
    o, k = trace.CROPS[crop]; return on_plane("aer2019", (o[0] + x / k, o[1] + y / k), z)


def px(p, z): return on_plane("aer2019", p, z)


def crop_c(p, z): return px((100 + p[0] / 3, 100 + p[1] / 3), z)


class Ground:
    def __init__(s, A):
        s.ring = Polygon([xy(c, x, y, z) for c, x, y, z in RING]).buffer(0)
        s.moat = Polygon(MOAT_EDGE).buffer(0).difference(s.ring); s.plateau = Polygon(PLATEAU).buffer(0).difference(s.ring)
        for g in (s.ring, s.moat, s.plateau): shapely.prepare(g)
        s.x0, s.step, s.n = A["grid"]; s.dem = np.array(A["dem"]) - DEM0

    def __call__(s, x, y):
        from scipy.ndimage import map_coordinates
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); shape = x.shape; x, y = np.atleast_1d(x, y); P = shapely.points(x, y)
        t = map_coordinates(s.dem, [(y - s.x0) / s.step, (x - s.x0) / s.step], order=1, mode="nearest")
        d = shapely.distance(s.ring, P); w = np.clip((d - 8) / 45, 0, 1); w = w * w * (3 - 2 * w)
        wild = (1 - w) * np.minimum(t, FLOOR) + w * np.minimum(t, -2)                              # the wooded slopes: the west and the north
        e = shapely.distance(Point(0, 0).buffer(1), P); flat = np.clip((shapely.distance(s.moat, P)) / 60, 0, 1)
        plat = (1 - flat) * EDGE + flat * np.clip(t, -6, 6)                                        # the plateau with the car park: the east and the south
        dp = shapely.distance(s.plateau, P); k = np.clip(dp / 25, 0, 1)                            # a soft step from the plateau to the slopes
        out = np.where(shapely.contains(s.plateau, P), plat, (1 - k) * np.clip(plat, FLOOR, EDGE) + k * wild)
        out = np.where(shapely.contains(s.moat, P), FLOOR, out)
        return np.where(shapely.contains(s.ring, P), 0.0, out).reshape(shape)


def toward(N, t, d, color):
    """Triangles that look towards the direction d."""
    t = np.array(t, float).reshape(-1, 3, 3); k = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) @ np.asarray(d, float) < 0; t[k] = t[k][:, ::-1]; add(N, t, color)


def face(N, a, b, c, d, out, color): toward(N, [[a, b, c], [a, c, d]], out, color)


def wall(N, p, H, th, look="old", jag=None, batter=0.0, foot=None, step=1.7):
    """A broken wall along the centre line p (n x 2) with the heights H: short pieces, each with its own flat top.
    The two faces stand on the ground of their own side."""
    p = np.asarray(p, float); H = np.broadcast_to(H, len(p)).astype(float); color, top = LOOK[look]; jag = (.15 if look == "new" else .38) if jag is None else jag
    keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > .05]; p, H = p[keep], H[keep]
    if len(p) < 2: return
    closed = np.linalg.norm(p[0] - p[-1]) < .3
    Q, h = kit.dense(p, H, step=step); n = len(Q)
    t = np.diff(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; m = np.c_[-t[:, 1], t[:, 0]]
    off = []
    for i in range(n):
        a = m[i - 1] if i > 0 else (m[-1] if closed else m[0]); b = m[i] if i < n - 1 else (m[0] if closed else m[-1]); v = a + b; v /= max(np.linalg.norm(v), 1e-6); off.append(v / max(np.dot(v, b), .6))
    off = np.array(off); rs = np.random.default_rng(zlib.crc32(np.round(Q, 1).tobytes()))
    zt = (h[:-1] + h[1:]) / 2 + rs.uniform(-jag, jag, n - 1) - np.where(rs.random(n - 1) < .08, jag * 1.6, 0)
    L, R = Q + off * th / 2, Q - off * th / 2
    if foot is None:                                                          # the lowest ground across the wall: it can stand on the step
        zf = np.min([kit.ground(*(Q + off * d).T) for d in (-th / 2 - .25, -th / 4, 0, th / 4, th / 2 + .25)], axis=0) - .6
    else: zf = np.full(n, float(foot))
    zl = zr = zf
    Lf = Q + off * (th / 2 + batter * (zl < -2)[:, None]); Rf = Q - off * (th / 2 + batter * (zr < -2)[:, None])
    for i in range(n - 1):
        j = i + 1; z = zt[i]; mi = np.r_[m[i], 0]
        for S, F, zf, sg in ((L, Lf, zl, 1), (R, Rf, zr, -1)):
            mid = [min(z - .3, max(zf[i], 0.0) if zf[i] < -2 else zf[i]) , min(z - .3, max(zf[j], 0.0) if zf[j] < -2 else zf[j])]
            if zf[i] < -2 or zf[j] < -2:
                face(N, [*F[i], zf[i]], [*F[j], zf[j]], [*S[j], mid[1]], [*S[i], mid[0]], mi * sg, color)
                face(N, [*S[i], mid[0]], [*S[j], mid[1]], [*S[j], z], [*S[i], z], mi * sg, color)
            else: face(N, [*S[i], zf[i]], [*S[j], zf[j]], [*S[j], z], [*S[i], z], mi * sg, color)
        face(N, [*L[i], z], [*L[j], z], [*R[j], z], [*R[i], z], (0, 0, 1), top)
        if i and abs(zt[i] - zt[i - 1]) > .02:
            lo, hi = sorted((zt[i - 1], zt[i])); face(N, [*L[i], lo], [*R[i], lo], [*R[i], hi], [*L[i], hi], np.r_[t[i] * (1 if zt[i - 1] > zt[i] else -1), 0], color)
    if not closed:
        for i, z, d in ((0, zt[0], -t[0]), (n - 1, zt[-1], t[-1])): face(N, [*L[i], min(zl[i], zr[i])], [*R[i], min(zl[i], zr[i])], [*R[i], z], [*L[i], z], np.r_[d, 0], color)


def floor(N, poly, z, color):
    """A filled cell: a flat top on sides that go down to the ground."""
    g = Polygon(poly).buffer(0)
    for q in getattr(g, "geoms", [g]):
        if q.area > .5: prism(N, np.array(q.exterior.coords), kit.foot(np.array(q.exterior.coords), .6, .2), z, LOOK["old"][0], top=False); add(N, cap(q, z), color)


def outer_normal(a, b, ring):
    t = (b - a) / np.linalg.norm(b - a); m = np.array([-t[1], t[0]]); return -m if ring.contains(Point(*((a + b) / 2 + m * 2.5))) else m


def openings(N, pts, z, th, every, w, h, ring, arch=.5, inner=False):
    """Loopholes or niches along a traced wall, on the outer or the inner face."""
    Q, = kit.dense(np.asarray(pts, float), step=every)[:1]
    for a, b in zip(Q, Q[1:]):
        m = outer_normal(a, b, ring) * (-1 if inner else 1); panel(N, (a + b) / 2, m, w, z, z + h, DARK, th / 2 + .12, arch, 3)


# ---------------------------------------------------------------- the walls, the floors and the blocks of the traces
def fortress(G):
    ring = G.ring
    for k, (N, look, th, c, pts) in enumerate(trace.WALLS):
        p = np.array([xy(c, *q) for q in pts]); H = np.array([q[2] for q in pts]); outer = N.startswith(("wall_east", "wall_south", "wall_west", "bastion")) and N != "wall_west_inner"
        wall(N, p, H, th, look, batter=.7 if outer and th >= 1.5 else 0, jag=.9 if N == "inner_tall" else None)
    for N, key, c, z, pts in trace.FLOORS: floor(N, [xy(c, x, y, z) for x, y in pts], z, COL[key])
    for N, c, z, pts in trace.BLOCKS:
        q = ccw([px(p, z) for p in pts] if c == "f" else [xy(c, *p, z) for p in pts]); prism(N, q, -.6, z, LOOK["new"][0], top=False); floor(N, q, z, LOOK["new"][1])
        wall(N, np.r_[q, q[:1]], z + .5, .5, "new", jag=.12, foot=z - .1)

    # loopholes and niches (E, photos of 2019 and 2024)
    line = lambda name, i: ([xy(c, *q) for q in [w for w in trace.WALLS if w[0] == name][i][4]] for c in [[w for w in trace.WALLS if w[0] == name][i][3]])
    def of(name, i=0): return next(iter(line(name, i)))
    openings("bastion_north_east", of("bastion_north_east")[:8], .6, 1.3, 4.0, .6, .9, ring); openings("bastion_north_east", of("bastion_north_east")[:8], -4.0, 2.4, 5.5, .5, .7, ring)
    openings("wall_west", of("wall_west"), .5, 1.7, 5.5, 1.1, 1.3, ring, inner=True)
    openings("wall_south", of("wall_south"), -1.8, 3.0, 6.0, .5, .7, ring)
    openings("bastion_south", of("bastion_south"), -2.6, 2.5, 4.0, .5, .7, ring); openings("bastion_south_east", of("bastion_south_east"), -2.0, 2.4, 4.5, .5, .7, ring)

    # the south-east tower of the inner fort: a row of windows on its two front faces
    q = [px(p, 6.2) for p in trace.BLOCKS[0][3]]
    for a, b in ((q[4], q[3]), (q[3], q[2])):
        m = outer_normal(a, b, Polygon(ccw(q)))
        for f in (.25, .55, .8): panel("inner_south_east_tower", a + (b - a) * f, m, .8, 3.0, 4.6, DARK, .08, .5)

    # the gate with the pointed stone arch in the front wall (M on view 2019; the form is from the older photos)
    c, x, y = trace.ARCH; a, b = xy(c, 860, 180, 5), xy(c, 1030, 85, 5); p = xy(c, x, y, 4.6); t = (b - a) / np.linalg.norm(b - a); p = a + t * np.dot(p - a, t); m = np.array([t[1], -t[0]])
    if np.dot(m, p) < 0: m = -m
    for s in (1, -1): panel("gate_wall", p, m * s, 3.0, .0, 3.9, FRAME, .86, .55); panel("gate_wall", p, m * s, 2.1, .0, 3.35, DARK, .9, .55)


def tower():
    """The covered tower: a square shaft, a pyramid roof with a flared foot and a lower hipped wing to the west (M: apex and eaves)."""
    N = "tower_covered"; c = np.array([21.7, 15.9]); a = np.radians(16.5); u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    P = lambda i, j: c + u * i + v * j
    q = ccw([P(-3.9, -3.9), P(3.9, -3.9), P(3.9, 3.9), P(-3.9, 3.9)]); prism(N, q, -.6, 14.0, "#b3a993", top=False)
    eave = ccw([P(-4.8, -4.8), P(4.8, -4.8), P(4.8, 4.8), P(-4.8, 4.8)]); mid = c + (eave - c) * .72; apex = [*c, 19.8]
    add(N, loft([at(eave, 14.0), at(mid, 15.3), at(c + (eave - c) * .002, 19.8)]), ROOF); add(N, cap(eave, 14.0, up=False), WOODC)
    for e, m in zip(eave, mid): kit.ridge(N, [*e, 14.0], [*m, 15.3], ROOF2, .12); kit.ridge(N, [*m, 15.3], apex, ROOF2, .12)
    for d, n in ((u, u), (-v, -v), (v, v)):
        panel(N, c + d * 3.9, n, 1.3, 9.0, 11.3, FRAME, .05); panel(N, c + d * 3.9, n, .8, 9.3, 11.0, DARK, .09)
    panel(N, c + u * 3.9, u, 2.4, 11.9, 13.0, "#a0967f", .04)
    # the wing
    w = [P(-10.8, -3.4), P(-3.9, -3.4), P(-3.9, 3.4), P(-10.8, 3.4)]; prism(N, w, -.6, 11.4, "#b3a993", top=False)
    e = [P(-11.5, -4.1), P(-3.9, -4.1), P(-3.9, 4.1), P(-11.5, 4.1)]; r0, r1 = [*P(-8.2, 0), 15.2], [*P(-3.9, 0), 15.2]; E = [[*p, 11.4] for p in e]
    for tri, d in (([E[0], E[1], r1], -v), ([E[0], r1, r0], -v), ([E[2], E[3], r0], v), ([E[2], r0, r1], v), ([E[3], E[0], r0], -u)): toward(N, [tri], [*d, 1.0], ROOF)
    add(N, cap(ccw(e), 11.4, up=False), WOODC); kit.ridge(N, r0, r1, ROOF2, .15)
    # the sloped mass against the south face (photo before the restoration)
    b = [P(-2.6, -3.9), P(1.4, -3.9), P(1.4, -7.4), P(-2.6, -7.4)]; zt = [10.5, 10.5, 5.5, 5.5]; B = [[*p, z] for p, z in zip(b, zt)]; F = [[*p, -.6] for p in b]
    toward(N, [[B[0], B[1], B[2]], [B[0], B[2], B[3]]], (0, 0, 1), LOOK["old"][1])
    for i, j, d in ((1, 2, u), (2, 3, -v), (3, 0, -u)): toward(N, [[F[i], F[j], B[j]], [F[i], B[j], B[i]]], [*d, 0], LOOK["old"][0])


def bridge():
    """The timber bridge to the north-east gate, on stone piers (M: its two ends, E: the piers)."""
    N = "bridge"; a, b = np.array([50.8, 33.6]), np.array([72.5, 40.6]); t = (b - a) / np.linalg.norm(b - a); m = np.array([-t[1], t[0]]); z = lambda s: 1.0 - 2.1 * s
    s = np.linspace(0, 1, 9)
    for s0, s1 in zip(s, s[1:]):
        p, q = a + (b - a) * s0, a + (b - a) * s1
        face(N, [*(p - m * 1.6), z(s0)], [*(q - m * 1.6), z(s1)], [*(q + m * 1.6), z(s1)], [*(p + m * 1.6), z(s0)], (0, 0, 1), "#8c7257")
        face(N, [*(p - m * 1.6), z(s0) - .35], [*(q - m * 1.6), z(s1) - .35], [*(q + m * 1.6), z(s1) - .35], [*(p + m * 1.6), z(s0) - .35], (0, 0, -1), WOODC)
        for k in (-1, 1):
            u, v = p + m * 1.6 * k, q + m * 1.6 * k
            for z0, z1 in ((-.35, 0), (.95, 1.1)):
                for d in (k, -k): face(N, [*u, z(s0) + z0], [*v, z(s1) + z0], [*v, z(s1) + z1], [*u, z(s0) + z1], [*(m * d), 0], WOODC)
            prism(N, rect(u, .18, .18, 0), z(s0) - .3, z(s0) + 1.1, WOODC)
    for s0 in (.3, .72):
        c = a + (b - a) * s0; prism(N, rect(c, 1.8, 3.0, np.degrees(np.arctan2(t[1], t[0]))), FLOOR - .6, z(s0) - .3, LOOK["new"][0])


# ---------------------------------------------------------------- courtyard marks, moat, ground, roads, houses, trees
def ribbon(N, pts, width, color, lift=.06, step=2.0):
    """A strip that follows the ground."""
    p, = kit.dense(np.asarray(pts, float), step=step)[:1]
    if len(p) < 2: return
    e = np.gradient(p, axis=0); e /= np.maximum(np.linalg.norm(e, axis=1), 1e-6)[:, None]; n = np.c_[-e[:, 1], e[:, 0]] * width / 2; a, b = p + n, p - n
    za, zb, zc = kit.ground(*a.T), kit.ground(*b.T), kit.ground(*p.T); za, zb = np.maximum(za, zc) + lift, np.maximum(zb, zc) + lift
    for i in range(len(p) - 1): face(N, [*b[i], zb[i]], [*b[i + 1], zb[i + 1]], [*a[i + 1], za[i + 1]], [*a[i], za[i]], (0, 0, 1), color)


def courtyard():
    for p in trace.PATHS: ribbon("courtyard", [crop_c(q, .05) for q in p], 1.3, PATH, .03)
    ribbon("courtyard", [crop_c(q, .1) for q in trace.PATHS[0]], .5, SAND, .045)
    wall("courtyard", [crop_c(q, .6) for q in trace.STRIP], .7, 1.5, "new", jag=.15)
    wall("courtyard", [crop_c(q, .9) for q in trace.STUB], .9, 1.0, "old")
    rs = np.random.default_rng(3)
    for q in ((600, 880), (625, 912), (545, 895), (575, 925), (700, 725), (715, 710), (690, 700)):
        c = crop_c(q, .3); prism("courtyard", rect(c, rs.uniform(.6, 1.6), rs.uniform(.6, 1.2), rs.uniform(0, 90)), -.3, rs.uniform(.3, .9), LOOK["old"][1])


def outworks():
    """The counterscarp walls with their buttresses, and the row of white stones on the floor of the moat."""
    for pts, top in ((trace.SCARP_SOUTH, -2.0), (trace.SCARP_EAST, -1.0)):
        p = np.array([px(q, top) for q in pts]); wall("counterscarp", p, top + .5, 1.4, "old", jag=.2, foot=FLOOR - .6)
        Q, = kit.dense(p, step=5.0)[:1]
        for a, b in zip(Q, Q[1:]):
            t = (b - a) / np.linalg.norm(b - a); m = np.array([-t[1], t[0]]); c = (a + b) / 2
            if np.dot(m, -c) < 0: m = -m
            prism("counterscarp", rect(c + m * 1.0, 1.0, 1.4, np.degrees(np.arctan2(t[1], t[0]))), FLOOR - .6, top - .6, LOOK["old"][0])
    ribbon("moat", [px((100 + x / 3, 100 + y / 3), FLOOR) for x, y in trace.MOAT_LINE], .45, "#d9d5c8", .08)
    for x, y in ((540, 1150), (415, 1030), (930, 1215), (205, 730)):
        c = px((100 + x / 3, 100 + y / 3), FLOOR + 1); add("moat", trimesh_dome(c, 1.1, FLOOR), "#8a6a48")


def trimesh_dome(c, r, z):
    a = ngon(c, r, 8); b = ngon(c, r * .75, 8); return loft([at(a, z - .2), at(b, z + r * .8), at(c + (a - c) * .02, z + r * 1.15)])


def polygons(g): return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .4]


def seam(x, y):
    """kit.ground, with no crack between two grids: on the frame of the finer grid it follows the edge of the coarser cell."""
    z = np.array(kit.ground(x, y), float)
    for half, big in ((120, 12.0), (288, 48.0)):
        for u, v, flip in ((x, y, False), (y, x, True)):
            k = (np.abs(np.abs(u) - half) < 1e-6) & (np.abs(v) <= half)
            if not k.any(): continue
            a = np.floor(v[k] / big) * big; f = (v[k] - a) / big; q = lambda t: kit.ground(t, u[k]) if flip else kit.ground(u[k], t)
            z[k] = q(a) * (1 - f) + q(a + big) * f
    return z


def surface(N, region, step, color_of):
    """The ground over a region: a grid of cells, clipped to the region. Each corner takes the height of kit.ground."""
    x0, y0, x1, y1 = region.bounds; shapely.prepare(region); tris = []
    for x in np.arange(np.floor(x0 / step) * step, x1, step):
        for y in np.arange(np.floor(y0 / step) * step, y1, step):
            cell = shapely.box(x, y, x + step, y + step)
            if region.contains(cell): c = [(x, y), (x + step, y), (x + step, y + step), (x, y + step)]; tris += [[c[0], c[1], c[2]], [c[0], c[2], c[3]]]; continue
            if not region.intersects(cell): continue
            for q in polygons(region.intersection(cell)):
                for k in shapely.constrained_delaunay_triangles(q).geoms:
                    c = np.array(k.exterior.coords)[:3]; tris.append(c if k.exterior.is_ccw else c[::-1])
    if not tris: return
    T = np.array(tris, float); inw = T + (T.mean(1, keepdims=True) - T) * .02; z = kit.ground(inw[..., 0], inw[..., 1]); edge = (np.abs(np.abs(T) - 120) < 1e-6).any(-1) | (np.abs(np.abs(T) - 288) < 1e-6).any(-1); z[edge] = seam(T[..., 0][edge], T[..., 1][edge]);   # a corner on a step takes the level of its own side
    T = np.dstack([T, z]); mid = T.mean(1)
    for color, k in color_of(mid[:, 0], mid[:, 1]): 
        if k.any(): add(N, T[k], color)


def around(): return json.load(open(os.path.join(HERE, "around.json")))


def ground_and_around(G):
    A = around(); ring = orient(G.ring, 1)
    add("ground", cap(ring, 0), GRASS)
    moat = G.moat; near = shapely.box(-120, -120, 120, 120)
    foot = G.ring.buffer(8)                                                    # grass at the foot of the walls, sand beyond (E)
    for region, color in ((moat.intersection(foot), MOAT), (moat.difference(foot), SAND)): surface("ground", region, 5.0, lambda x, y, c=color: [(c, np.ones(len(x), bool))])
    wood = unary_union([Polygon(p[0], p[1:]).buffer(0) for p in A["wood"] + A["park"]]); plaza = Polygon([on_plane("stock", p, -.5) for p in trace.PLAZA]).buffer(0).difference(Polygon(MOAT_EDGE).buffer(2))
    shapely.prepare(wood); clear = unary_union([moat, ring])
    def cover(x, y):
        P = shapely.points(x, y); f = shapely.contains(wood, P) & ~shapely.contains(G.plateau.intersection(Point(0, 0).buffer(150)), P); return [(FOREST, f), (MEADOW, ~f)]
    surface("landscape", near.difference(clear), 4.0, cover)
    surface("landscape", shapely.box(-288, -288, 288, 288).difference(near), 12.0, cover)
    surface("landscape", shapely.box(-672, -672, 672, 672).difference(shapely.box(-288, -288, 288, 288)), 48.0, cover)
    # the retaining face under the courtyard: it closes the ring where no wall stands
    Q, = kit.dense(np.array(ring.exterior.coords), step=2.5)[:1]
    for a, b in zip(Q, Q[1:]):
        m = np.array([(b - a)[1], -(b - a)[0]]); m /= np.linalg.norm(m); za, zb = kit.ground(*(a + m * .3)), kit.ground(*(b + m * .3))
        if min(za, zb) < -.1: face("ground", [*a, float(za) - .3], [*b, float(zb) - .3], [*b, 0], [*a, 0], [*m, 0], LOOK["old"][0])
    # the step between the moat and the ground round it
    edge = G.moat.exterior
    Q, = kit.dense(np.array(edge.coords), step=3.0)[:1]
    for a, b in zip(Q, Q[1:]):
        if G.ring.distance(Point(*((a + b) / 2))) < 1.0: continue
        m = np.array([-(b - a)[1], (b - a)[0]]); m /= np.linalg.norm(m)
        if G.moat.contains(Point(*((a + b) / 2 + m * .5))): m = -m
        za, zb = kit.ground(*(a + m * .2)), kit.ground(*(b + m * .2))
        face("ground", [*a, FLOOR], [*b, FLOOR], [*b, float(zb)], [*a, float(za)], np.r_[-m, 0], "#7c8454")
    # the paved place, streets and paths
    surface("roads", plaza, 6.0, lambda x, y: [(PAVE, np.ones(len(x), bool))]) if not plaza.is_empty else None
    parts["roads"] = [(t + [0, 0, .07], c) for t, c in parts.get("roads", [])]
    keep_out = unary_union([Polygon(MOAT_EDGE).buffer(1.5), ring.buffer(3)])
    lines = []
    for w, p in A["roads"]:
        ln = LineString(p).intersection(shapely.box(-600, -600, 600, 600)).difference(keep_out)
        for s in getattr(ln, "geoms", [ln]):
            if s.is_empty or s.length < 3: continue
            ribbon("roads", np.array(s.coords), w * 2, ROAD if w > 2 else PATH, .15 + .02 * w, step=4.0); lines.append(s.buffer(w + 2.5))
    # houses (OSM; a height without a tag is assumed)
    H = []; rs = np.random.default_rng(11)
    for k, (q, h) in enumerate(A["buildings"]):
        if len(q) < 3: continue
        g = Polygon(q).buffer(0); c = np.mean(q, 0)
        if g.is_empty or np.hypot(*c) > 620 or g.intersects(keep_out): continue
        h = h or float(rs.uniform(5.5, 7.5)); r = g.minimum_rotated_rectangle; H.append(g.buffer(3)); col = ["#e3cfa6", "#e9dfcb", "#d9b98c", "#efeae0"][k % 4]; roof = ["#a9563c", "#8f5240", "#7d7f84"][(k // 3) % 3]
        zf = float(np.min(kit.ground(*np.array(q).T))) - .8; z0 = float(np.mean(kit.ground(*np.array(q).T))); eave = z0 + max(min(h, 14) - 2.2, 2.6); top = z0 + min(h, 16)
        if r.geom_type == "Polygon" and g.area / r.area > .8 and r.area < 500 and top > eave + .6:
            q4 = ccw(np.array(r.exterior.coords))
            if np.linalg.norm(q4[1] - q4[0]) < np.linalg.norm(q4[2] - q4[1]): q4 = np.roll(q4, -1, 0)
            prism("village", q4, zf, eave, col, top=False); M0, M1 = (q4[0] + q4[3]) / 2, (q4[1] + q4[2]) / 2; u = (M1 - M0) / np.linalg.norm(M1 - M0); d = min(np.linalg.norm(q4[2] - q4[1]) / 2, np.linalg.norm(M1 - M0) * .4) * .7
            r0, r1 = [*(M0 + u * d), top], [*(M1 - u * d), top]; E = [[*p, eave] for p in q4]
            for t in ([E[0], E[1], r1], [E[0], r1, r0], [E[2], E[3], r0], [E[2], r0, r1], [E[1], E[2], r1], [E[3], E[0], r0]): toward("village", [t], (0, 0, 1), roof)
        else: prism("village", ccw(np.array(q)), zf, top, col, top=False); add("village", cap(ccw(np.array(q)), top), roof)
    # trees: the row on the promenade, the tree of the courtyard, the wood
    T = []
    for p in trace.ROW:
        c = px(p, 0); T.append([round(float(c[0]), 1), round(float(c[1]), 1), round(float(kit.ground(*c)), 1), round(float(rs.uniform(7.5, 9)), 1), 0])
    c = xy("q2", 380, 330, 8); T.append([round(float(c[0]), 1), round(float(c[1]), 1), 0, 12.5, 0])
    no = unary_union([Polygon(MOAT_EDGE).buffer(3), ring.buffer(11), plaza.buffer(3), *H, *lines]); shapely.prepare(no)
    def scatter(n, rad, lo, mask, hs):
        X, Y = rs.uniform(-rad, rad, 60000), rs.uniform(-rad, rad, 60000); k = (np.hypot(X, Y) > lo) & (np.hypot(X, Y) < rad) & ~shapely.contains_xy(no, X, Y) & mask(X, Y); X, Y = X[k][:n], Y[k][:n]
        for x, y, z in zip(X, Y, kit.ground(X, Y)): T.append([round(float(x), 1), round(float(y), 1), round(float(z), 1), round(float(rs.uniform(*hs)), 1), int(rs.random() < .08)])
    slope = lambda X, Y: ~shapely.contains_xy(G.plateau.intersection(Point(0, 0).buffer(150)), X, Y)
    scatter(1500, 150, 0, slope, (7, 12)); scatter(900, 330, 150, lambda X, Y: shapely.contains_xy(wood, X, Y), (8, 13)); scatter(700, 640, 330, lambda X, Y: shapely.contains_xy(wood, X, Y), (9, 14))
    scatter(110, 200, 60, lambda X, Y: ~slope(X, Y), (6, 9))
    return T


def build():
    parts.clear(); A = around(); G = Ground(A); kit.ground = G
    fortress(G); tower(); bridge(); courtyard(); outworks()
    return G


def floating():
    """kit.floating() for the parts of the monument. The bridge has a deck in the air by design."""
    return {k: v for k, v in kit.floating().items() if k not in ("bridge", "ground", "landscape", "roads", "village", "moat")}


if __name__ == "__main__":
    G = build()
    T = ground_and_around(G)
    for k, v in floating().items(): print("FLOATING", k, v)
    os.makedirs(os.path.join(HERE, "site"), exist_ok=True)
    json.dump(T, open(os.path.join(HERE, "site/trees.json"), "w"), separators=(",", ":"))
    kit.export(os.path.join(HERE, "site/cetatea-suceava.glb"))
    mon = sum(len(t) for k, v in parts.items() if k not in ("ground", "landscape", "roads", "village") for t, _ in v); print("monument", mon, "trees", len(T))
