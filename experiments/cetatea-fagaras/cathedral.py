"""Catedrala Sf. Ioan Botezătorul, Făgăraș (OSM way 403871217). build(lod) -> parts "cathedral_*" in the frame of build.py.
Local frame: u along the nave to the east (the apse), v north, z up; O is the middle of the OSM outline.
Heights and widths: four pictures solved together (fit_cathedral.py). Vertical scale: the published height of 50 m, with the cross
(bunaziuafagaras.ro, adevarul.ro, 2015). The pictures fit 50 to 58 m equally well. Details are read by eye.
lod: "page" (the monument page), "town" (the mesh of the town), "over" (the overview of the town)."""
import numpy as np
import kit
from kit import parts, add, cap, loft, at, rect, ccw, prism, ngon, panel, KIND, Polygon, unary_union

PLACE, TURN = np.array([-78.7, -162.7]), np.radians(-2.4)      # OSM: the middle of the outline in the frame of build.py, its bearing
CREAM, BAND, PLINTH, GOLD, GOLD2, TRIM, GLASS, NICHE, WOODD = "#e4d5b6", "#9c6152", "#8a544b", "#c9a23e", "#a27d2a", "#eeeae0", "#3a455c", "#925649", "#5d3b2c"
D = 0.4                                                          # the dome axis, on u
ARM = dict(e=14.6, w=-14.2, n=15.4, s=-15.4)                     # the ends of the four arms
AW, EAVE, GABLE = 9.3, 16.0, 21.7                                # half width of an arm, foot and top of its round gable
BAY, BAYZ = 12.9, 14.0                                           # the corner bays: reach from the axis, eave
N = "cathedral"


def P(u, v): return np.array([u, v], float)


def quadz(n, q, color):
    """q: four 3D points, counter-clockwise for the viewer."""
    add(n, [[q[0], q[1], q[2]], [q[0], q[2], q[3]]], color)


def up(n, tris, color):
    t = np.array(tris, float); k = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2] < 0; t[k] = t[k][:, ::-1]; add(n, t, color)


def wall_edges(p):
    p = ccw(p); return [(a, b, np.array([(b - a)[1], -(b - a)[0]]) / np.linalg.norm(b - a)) for a, b in zip(p, np.roll(p, -1, 0))]


def stripes(n, p, zs, h=.34, skip=()):
    """The red-brown courses on the outer faces of a footprint."""
    for a, b, m in wall_edges(p):
        if np.linalg.norm(b - a) < .8 or any(np.dot(m, s) > .9 for s in skip): continue
        for z in zs: quadz(n, [[*(a + m * .03), z], [*(b + m * .03), z], [*(b + m * .03), z + h], [*(a + m * .03), z + h]], BAND)


def profile(n, c, rings, sides, color, off=0., ribs=0, rib=GOLD2, a0=0., a1=360., open_=False):
    """A round body from (radius, height) pairs; a0..a1: the part of the circle (degrees)."""
    full = a1 - a0 >= 360; k = sides + (0 if full else 1); ang = np.radians(a0 + np.arange(k) * (a1 - a0) / sides + off)
    R_ = [np.c_[c[0] + r * np.cos(ang), c[1] + r * np.sin(ang), np.full(k, z)] for r, z in rings]
    for A, B in zip(R_, R_[1:]):
        for i in range(sides):
            j = (i + 1) % k; add(n, [[A[i], A[j], B[j]], [A[i], B[j], B[i]]], color)
    if ribs:
        for q in range(ribs if full else ribs + 1):
            t = np.radians(a0 + q * (a1 - a0) / ribs + off); d = np.array([np.cos(t), np.sin(t)])
            for (r0, z0), (r1, z1) in zip(rings, rings[1:]): kit.ridge(n, [*(c + d * r0), z0], [*(c + d * r1), z1], rib, .11 if r0 > 3 else .06)


def cross(n, c, z, h, color=GOLD, along=(0, 1)):
    """A gilded cross on a knob; its bars run north-south (the fronts look east and west)."""
    a = np.degrees(np.arctan2(along[1], along[0])); t = h / 24
    prism(n, ngon(c, t * 1.6, 6), z - t * 2, z + t * 2, GOLD)
    prism(n, rect(c, t * 1.6, t * 1.6, a), z, z + h, color)
    for f, w in ((.68, .52), (.84, .26)): prism(n, rect(c, h * w, t * 1.5, a), z + h * f - t * .7, z + h * f + t * .7, color)


def arch_z(s, half=AW, z0=EAVE, z1=GABLE):
    """Height of the round gable at the offset s from its middle."""
    return z0 + (z1 - z0) * np.sqrt(max(0., 1 - (s / half) ** 2)) ** .85


def vault(n, axis, end, back, half, z0, z1, k, face=True, rim=True):
    """A round gable on the arm that runs along `axis` from the offset `back` to the face at `end`: gable wall, gilded vault, red rim."""
    axis = np.array(axis, float); t = np.array([-axis[1], axis[0]]); c = P(D, 0)
    s = half * np.sin(np.linspace(-np.pi / 2, np.pi / 2, k + 1)); z = [arch_z(x, half, z0, z1) for x in s]
    F = [c + axis * end + t * x for x in s]; B = [c + axis * back + t * x for x in s]
    for i in range(k):
        up(n, [[[*F[i], z[i]], [*F[i + 1], z[i + 1]], [*B[i + 1], z[i + 1]]], [[*F[i], z[i]], [*B[i + 1], z[i + 1]], [*B[i], z[i]]]], GOLD)
        if face:
            a, b = F[i], F[i + 1]; q = [[*a, z0], [*b, z0], [*b, z[i + 1]], [*a, z[i]]]
            tri = np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]], float); bad = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])[:, :2] @ axis < 0; tri[bad] = tri[bad][:, ::-1]; add(n, tri, CREAM)
        if rim: kit.ridge(n, [*(F[i] + axis * .15), z[i]], [*(F[i + 1] + axis * .15), z[i + 1]], BAND, .3)


def body(lod):
    full = lod == "page"; c = P(D, 0)
    arms = [Polygon([(ARM["w"], -AW), (ARM["e"], -AW), (ARM["e"], AW), (ARM["w"], AW)]), Polygon([(D - AW, ARM["s"]), (D + AW, ARM["s"]), (D + AW, ARM["n"]), (D - AW, ARM["n"])])]
    bays = [Polygon([tuple(c + P(sx * x, sy * y)) for x, y in ((AW - .5, AW - .5), (BAY, AW - .5), (BAY, BAY - 2), (BAY - 2, BAY), (AW - .5, BAY))]) for sx in (-1, 1) for sy in (-1, 1)]
    low = ccw(np.array(unary_union(arms + bays).simplify(.01).exterior.coords))
    prism(N, low, 0, BAYZ, CREAM, top=False); prism(N, kit.grow(low, .18), 0, 1.9, PLINTH)
    stripes(N, low, np.arange(2.7, 13.2, 1.3 if full else 2.6), skip=())
    if lod != "over": prism(N, kit.grow(low, .25), 13.35, 13.75, TRIM, top=False)
    for b in bays:                                               # the gilded roofs of the corner bays
        q = ccw(np.array(b.exterior.coords)); m = q.mean(0); r = kit.grow(q, .3)
        add(N, loft([at(r, BAYZ), at(m + (r - m) * .02, BAYZ + 2.8)]), GOLD)
    for axis, end in (((1, 0), ARM["e"] - D), ((-1, 0), D - ARM["w"]), ((0, 1), ARM["n"]), ((0, -1), -ARM["s"])):
        a = np.array(axis, float); t = np.array([-a[1], a[0]]); f = c + a * end
        q = [f - t * AW, f + t * AW, c + t * AW, c - t * AW]; prism(N, q, BAYZ, EAVE, CREAM, top=False)
        if lod != "over": prism(N, kit.grow(q, .25), EAVE - .4, EAVE, TRIM, top=False)
        vault(N, axis, end, 0, AW, EAVE, GABLE, 14 if full else (8 if lod == "town" else 5), rim=lod != "over")
        if full:
            for z in (14.3, 15.0): quadz(N, [[*(f - t * AW + a * .03), z], [*(f + t * AW + a * .03), z], [*(f + t * AW + a * .03), z + .25], [*(f - t * AW + a * .03), z + .25]], BAND)
            for z in (17.2, 18.6, 20.0): w = AW * np.sqrt(1 - ((z + .3 - EAVE) / (GABLE - EAVE)) ** 2.35) - .5; quadz(N, [[*(f - t * w + a * .03), z], [*(f + t * w + a * .03), z], [*(f + t * w + a * .03), z + .25], [*(f - t * w + a * .03), z + .25]], BAND)
        if lod != "over": cross(N, f - a * .2, GABLE, 1.1, along=t)
    # the second tier and its smaller round gables
    H = 8.2; q = [c + P(sx * H, sy * H) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    prism(N, q, EAVE, 23.6, CREAM)
    if lod != "over": stripes(N, q, (21.0, 22.3) if full else (22.0,), .3)
    for axis in ((1, 0), (-1, 0), (0, 1), (0, -1)): vault(N, axis, H + .35, 2., 6.0, 22.0, 26.0, 10 if full else (6 if lod == "town" else 4), rim=lod != "over")


DRUM = 5.95                                                      # the radius of the drum (M)


def drum(lod):
    full = lod == "page"; c = P(D, 0); sides = 16 if lod != "over" else 8; off = 11.25
    prism(N, ngon(c, DRUM + .95, 8, 22.5), 23.6, 27.6, CREAM)
    if lod != "over": prism(N, ngon(c, DRUM + 1.2, 8, 22.5), 27.6, 28.0, GOLD2)
    if full:
        for a, b, m in wall_edges(ngon(c, DRUM + .95, 8, 22.5)):
            for k in (-1.8, -.6, .6, 1.8): panel(N, (a + b) / 2 + (b - a) / np.linalg.norm(b - a) * k, m, .75, 25.3, 26.6, NICHE, .05, .5)
    w = ngon(c, DRUM, sides, off); prism(N, w, 28.0, 38.0, CREAM, top=False)
    if lod != "over":
        stripes(N, w, np.arange(28.8, 37.5, 1.2 if full else 3.0), .28)
        for a, b, m in wall_edges(w):
            q = (a + b) / 2
            if full:
                panel(N, q, m, 1.25, 36.0, 37.9, BAND, .07, .5)
                for z0, z1, ar in ((28.9, 32.2, 0.), (33.0, 37.3, .5)): panel(N, q, m, .8, z0, z1, GLASS, .1, ar)
                prism(N, ngon(a + (a - c) * .03, .28, 6), 28.0, 37.6, CREAM, top=False)
            else: panel(N, q, m, .85, 29.2, 37.0, GLASS, .1)
    r = [(6.95, 37.9), (7.1, 39.0), (6.65, 40.5), (5.4, 41.9), (3.6, 43.0), (1.9, 43.9), (.9, 44.7), (.25, 45.8)] if lod != "over" else [(7.0, 37.9), (7.2, 40.0), (4.6, 43.2), (.25, 45.8)]
    profile(N, c, [(x * DRUM / 6.55, z) for x, z in r], 24 if full else (12 if lod == "town" else 8), GOLD, ribs=24 if full else 0)
    if full:
        for a, b, m in wall_edges(ngon(c, DRUM + .4, 16, off)):                                  # the small arches round the foot of the dome
            t = (b - a) / 2
            for x0, x1, z0, z1 in ((-1, -.5, 37.5, 38.35), (-.5, .5, 38.35, 38.35), (.5, 1, 38.35, 37.5)): kit.ridge(N, [*((a + b) / 2 + t * x0 + m * .2), z0], [*((a + b) / 2 + t * x1 + m * .2), z1], GOLD, .2)
    if lod == "over": prism(N, rect(c, .45, .45, 0), 45.6, 50.0, GOLD); prism(N, rect(c, .4, 2.4, 0), 48.4, 48.9, GOLD)
    else: cross(N, c, 45.6, 4.4)


def turrets(lod):
    full = lod == "page"
    for su in (-1, 1):
        for sv in (-1, 1):
            c = P(D + su * 7.8, sv * 7.8); q = rect(c, 4.0, 4.0, 0); prism(N, q, 16.0, 24.6, CREAM)
            if lod != "over": stripes(N, q, (20.2, 21.6, 23.0) if full else (22.0,), .28); prism(N, rect(c, 4.35, 4.35, 0), 24.6, 25.0, GOLD2)
            s = 8; w = ngon(c, 1.65, s, 22.5); prism(N, w, 24.6, 30.0, CREAM, top=False)
            if lod != "over":
                if full: stripes(N, w, (26.2, 27.4, 28.6), .25)
                for i, (a, b, m) in enumerate(wall_edges(w)):
                    if full or i % 2 == 0: panel(N, (a + b) / 2, m, .45, 25.8, 29.4, GLASS, .08, .5 if full else 0)
                prism(N, ngon(c, 1.85, s, 22.5), 29.7, 30.15, BAND)
            profile(N, c, [(1.75, 30.1), (1.95, 31.0), (1.6, 32.1), (.8, 32.8), (.15, 33.4)] if lod != "over" else [(1.8, 30.0), (1.8, 31.4), (.15, 33.4)], 12 if full else (8 if lod == "town" else 4), GOLD, ribs=8 if full else 0)
            if lod != "over": cross(N, c, 33.2, 2.0)


def apse(lod):
    full = lod == "page"; c = P(ARM["e"], 0); k = 10 if full else (6 if lod == "town" else 4)
    profile(N, c, [(5.5, 0), (5.5, 15.2)], k, CREAM, a0=-90, a1=90)
    profile(N, c, [(5.7, 0), (5.7, 1.9), (5.5, 1.9)], k, PLINTH, a0=-90, a1=90)
    profile(N, c, [(5.9, 14.9), (5.9, 15.4), (5.0, 16.4), (3.4, 17.3), (1.5, 17.9), (.2, 18.5)], k, GOLD, ribs=8 if full else 0, a0=-90, a1=90)
    if lod == "over": return
    for z in ([2.9, 4.6, 13.6] if not full else [2.7, 4.0, 5.3, 12.9, 14.1]): profile(N, c, [(5.54, z), (5.54, z + .3)], k, BAND, a0=-90, a1=90)
    for a in (-42, 0, 42):
        m = P(np.cos(np.radians(a)), np.sin(np.radians(a))); panel(N, c + m * 5.45, m, 2.4, 5.8, 12.4, TRIM, .08, .5); panel(N, c + m * 5.45, m, 1.8, 6.1, 12.0, NICHE, .14, .5)
        if full: panel(N, c + m * 5.45, m, .8, 3.0, 3.8, GLASS, .1)
    cross(N, c + P(.1, 0), 18.3, 1.4)
    for v in (-3.0, 0, 3.0):                                     # the three round crosses over the apse
        if full: f = P(ARM["e"], v); disc(N, f, P(1, 0), 19.0, 1.0, NICHE, .08); panel(N, f, P(1, 0), .22, 18.3, 19.7, TRIM, .12); panel(N, f, P(1, 0), 1.1, 19.05, 19.3, TRIM, .12)


def disc(n, c, m, z, r, color, off, k=12):
    t = np.array([-m[1], m[0]]); a = np.linspace(0, 2 * np.pi, k, endpoint=False); q = [[*(np.asarray(c) + m * off + t * r * np.cos(x)), z + r * np.sin(x)] for x in a]
    add(n, [[q[0], q[i], q[i + 1]] for i in range(1, k - 1)], color)


def fronts(lod):
    full = lod == "page"; over = lod == "over"
    if over: return
    W = P(ARM["w"], 0); m = P(-1, 0)
    panel(N, W, m, 11.0, 9.9, 18.9, TRIM, .12, .5, 9 if full else 5)                                # the white arched field with three round windows
    for v in (-3.4, 0, 3.4):
        if full: disc(N, W + P(0, v), m, 13.6, 1.55, BAND, .16); disc(N, W + P(0, v), m, 13.6, 1.25, GLASS, .2); panel(N, W + P(0, v), m, .12, 12.4, 14.8, TRIM, .23); panel(N, W + P(0, v), m, 2.4, 13.54, 13.66, TRIM, .23); panel(N, W + P(0, v), m, 2.3, 10.4, 11.8, "#c9b27a", .17)
        else: disc(N, W + P(0, v), m, 13.6, 1.3, GLASS, .2, 8)
    for v in (np.arange(-4.5, 5, 1.5) if full else (-3.0, 0, 3.0)): panel(N, W + P(0, v), m, .8, 8.6, 9.5, GLASS, .1)
    # the porch with three arches, and the wide stair
    q = [P(ARM["w"] - 3.8, -7.8), P(ARM["w"], -7.8), P(ARM["w"], 7.8), P(ARM["w"] - 3.8, 7.8)]
    prism(N, q, 0, 2.0, PLINTH); prism(N, q, 5.9, 7.3, TRIM); add(N, cap(q, 5.9, up=False), CREAM)
    for v in (-7.4, -5.2, -1.75, 1.75, 5.2, 7.4):
        p = P(ARM["w"] - 3.4, v); prism(N, ngon(p, .42, 8 if full else 4), 2.0, 5.9, TRIM, top=False)
    for v in (-3.5, 0, 3.5):
        panel(N, W + P(0, v), m, 2.4, 2.0, 5.3, WOODD, .1, .5)
        if full: f = P(ARM["w"] - 3.8, v); [kit.ridge(N, [*(f + P(0, x0)), z0], [*(f + P(0, x1)), z1], TRIM, .22) for x0, x1, z0, z1 in ((-1.75, -1.0, 4.6, 5.6), (-1.0, 0, 5.6, 5.95), (0, 1.0, 5.95, 5.6), (1.0, 1.75, 5.6, 4.6))]
    steps = 8 if full else 3
    for i in range(steps): h = 2.0 * (steps - i) / (steps + 1); x = ARM["w"] - 3.8 - (i + 1) * 3.4 / steps; prism(N, rect(P(x + 1.7 / steps, 0), 3.4 / steps, 18.0, 0), 0, h, "#9a7a70")
    # the side fronts: a white arched field with three tall windows, and a small stair
    for sv in (-1, 1):
        f = P(D, ARM["n"] * sv); m = P(0, sv)
        panel(N, f, m, 9.0, 8.6, 18.6, TRIM, .12, .5, 9 if full else 5)
        for x in (-2.6, 0, 2.6):
            panel(N, f + P(x, 0), m, 1.6, 10.0, 15.6 if x else 16.6, GLASS, .18, .5)
            if full: panel(N, f + P(x, 0), m, .14, 10.0, 15.0, TRIM, .21)
        if full:
            for x in (-6.0, -4.5, 4.5, 6.0): panel(N, f + P(x, 0), m, .7, 3.6, 4.6, GLASS, .1); panel(N, f + P(x, 0), m, .6, 14.4, 15.6, NICHE, .1, .5)
            for i in range(5): prism(N, rect(f + P(6.6, sv * (.35 + .42 * i)), 2.6, .42, 0), 0, 1.9 - .36 * i, "#9a7a70")
    for axis, end in (((1, 0), ARM["e"]), ((-1, 0), ARM["w"])):                                     # pairs of small arched windows beside the gables
        a = np.array(axis, float); f = P(end, 0); t = np.array([-a[1], a[0]])
        for v in (-7.6, -6.6, 6.6, 7.6): panel(N, f + t * v, a, .55, 14.2 if axis[0] > 0 else 14.3, 15.7, NICHE, .09, .5)
    if full:
        for a, b, m in wall_edges([P(D + sx * x, sy * y) for sx, sy, x, y in ((1, 1, BAY, BAY - 2), (1, 1, BAY - 2, BAY), (-1, 1, BAY - 2, BAY), (-1, 1, BAY, BAY - 2), (-1, -1, BAY, BAY - 2), (-1, -1, BAY - 2, BAY), (1, -1, BAY - 2, BAY), (1, -1, BAY, BAY - 2))]):
            if np.linalg.norm(b - a) < 5:                        # the slanting faces of the corner bays
                for z in (3.6, 7.0, 10.4): panel(N, (a + b) / 2, m, .7, z, z + .9, GLASS, .1)


def kiosks(lod):
    full = lod == "page"
    for sv in (-1, 1):
        c = P(-24.3, sv * 12.4); q = rect(c, 5.0, 5.0, 0); prism(N, q, 0, 3.4, CREAM)
        if lod == "over": add(N, loft([at(q, 3.4), at(c + (ccw(q) - c) * .05, 8.6)]), GOLD); continue
        stripes(N, q, (1.0, 2.2) if full else (1.6,), .3); prism(N, rect(c, 5.5, 5.5, 0), 3.4, 3.75, GOLD2)
        for a, b, m in wall_edges(q): panel(N, (a + b) / 2, m, 1.3, .1, 2.8, WOODD, .1, .5)
        add(N, loft([at(ccw(q), 3.75), at(c + (ccw(q) - c) * .45, 5.6)]), GOLD)
        w = ngon(c, 1.45, 8); prism(N, w, 4.8, 7.2, CREAM, top=False)
        for i, (a, b, m) in enumerate(wall_edges(w)):
            if full or i % 2 == 0: panel(N, (a + b) / 2, m, .55, 5.6, 7.0, GLASS, .06, .5 if full else 0)
        profile(N, c, [(1.6, 7.2), (1.8, 7.9), (1.3, 8.7), (.4, 9.1), (.1, 9.5)], 12 if full else 6, GOLD, ribs=8 if full else 0)
        cross(N, c, 9.4, 1.2)


def build(lod="page", place=True):
    """Add the parts; place=False leaves them in the local frame (for the floating test and the camera overlays)."""
    before = {k: len(v) for k, v in parts.items()}
    body(lod); drum(lod); turrets(lod); apse(lod); fronts(lod); kiosks(lod)
    if place:
        R = np.array([[np.cos(TURN), -np.sin(TURN)], [np.sin(TURN), np.cos(TURN)]]); k = before.get(N, 0)
        parts[N] = parts[N][:k] + [(np.concatenate([t[..., :2] @ R.T + PLACE, t[..., 2:]], -1), col) for t, col in parts[N][k:]]
    return parts


def outline():
    """The footprint in the frame of build.py: the walls, the porch with its stair and the two kiosks, as one ring."""
    R = np.array([[np.cos(TURN), -np.sin(TURN)], [np.sin(TURN), np.cos(TURN)]])
    q = [(-27.2, -15.3), (-15, -16), (14.6, -16), (21, -6), (21, 6), (14.6, 16), (-15, 16), (-27.2, 15.3)]
    return np.array(q, float) @ R.T + PLACE
