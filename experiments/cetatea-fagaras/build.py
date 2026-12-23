"""Cetatea Făgăraș and the cathedral (cathedral.py): build.py -> parts (kit), site/cetatea-fagaras.glb, site/trees.json.
Metres, x east, y north from O = EPSG:3844 (498092, 482829); z = 0 the grass of the island at the foot of the outer walls.
Plan: OSM, and traces on reference view 05 (top view of a photogrammetry model), put on a plane through the solved camera (fit.py).
Numbers: M = measured on the solved views (measure.py), E = read by eye, A = assumed.
The model shows the restored state of the newest drone photos: new tile roofs, footpaths, two wooden bridges, no car park."""
import json, os, sys, numpy as np, shapely
from shapely.geometry.polygon import orient
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "monument_kit")]
import kit, cathedral
from kit import parts, add, cap, loft, at, rect, ccw, prism, ngon, KIND, Polygon, LineString, Point, unary_union
from measure import on_plane

# --- colours (E, from the newest photos) ---
ROOF, ROOF2, OLD, GREYROOF = "#b4583b", "#a44f36", "#8f5240", "#94867c"
STONE, PLASTER, WHITE, COPING, PAVE, FLOOR, WOODC, DARK, FRAME, GRASS, GRASS2, BANK, WATER, ROAD = "#b0a08a", "#d8ccb0", "#e9e4d6", "#c3b79e", "#d8d3c6", "#bdb7aa", "#6e5440", "#2f2a28", "#ded3bb", "#76914a", "#6a8743", "#66703f", "#48604f", "#a8a49a"
# the outer walls: weathered stone and old brick, pale with a light pink tone (E, from sunlit and shaded patches of views 34 and 02)
OUTER = {"wall_north": "#b5a294", "wall_west": "#b2a092", "wall_south": "#b8a393", "gate_wing_north": "#b4a294"}
BASTION = "#b3a092"
KIND.update({ROOF: 1, ROOF2: 1, OLD: 1, GREYROOF: 2, STONE: 5, BASTION: 5, **{c: 5 for c in OUTER.values()}, PLASTER: 4, WHITE: 4, WOODC: 3, COPING: 5})

# --- heights (M: measure.py, +-1 m) ---
EAVE, RIDGE, RIDGE_S = 16.5, 23.0, 24.0                       # wings of the castle
WALL_N, WALL_W, WALL_SW, WALL_IN = 9.5, 9.0, 8.0, 4.5         # outer walls; the inner walls are E
TH = 2.2                                                     # thickness of the outer wall (M on view 05, +-0.5)


LOD = "page"      # build(lod): "town" drops frames, small trim and slits; "over" also drops every opening under 2 m


def ridge(*a):
    if LOD != "over": kit.ridge(*a)


def spike(*a):
    if LOD == "page": kit.spike(*a)


def dormer(*a):
    if LOD != "over": kit.dormer(*a)


def panel(N, c, n, w, z0, z1, color, off=.05, arch=0., k=5):
    if LOD != "page" and color == FRAME or LOD == "over" and w < 2: return
    kit.panel(N, c, n, w, z0, z1, color, off, arch, k if LOD == "page" else 2)


def P(x, y, z):
    """A pixel of view 05 (996 x 1000) on the plane z."""
    return on_plane("05", (x, y), z)


def C(x, y, z):
    """A pixel of the 2.8 x crop of view 05 round the castle (origin 250, 280) on the plane z."""
    return P(250 + x / 2.8, 280 + y / 2.8, z)


def p3(px, z, crop=True): return [*(C if crop else P)(*px, z), z]


def quad(N, a, b, c, d, color): add(N, [[a, b, c], [a, c, d]], color)


def wall(N, a, b, z0, z1, color, m):
    """An upright face from a to b that looks towards m: the pages draw one side only."""
    if (b - a)[1] * m[0] - (b - a)[0] * m[1] < 0: a, b = b, a
    quad(N, [*a, z0], [*b, z0], [*b, z1], [*a, z1], color)


def toward(N, t, d, color):
    """Triangles that look towards the direction d."""
    t = np.array(t, float); k = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) @ d < 0; t[k] = t[k][:, ::-1]; add(N, t, color)


def outward(p):
    """Edges of a footprint with their outward normals."""
    p = ccw(p); return [(a, b, np.array([(b - a)[1], -(b - a)[0]]) / np.linalg.norm(b - a)) for a, b in zip(p, np.roll(p, -1, 0))]


def openings(N, a, b, n, z, w, h, step, color=DARK, frame=FRAME, arch=0., margin=1.2, ped=False):
    """A row of windows on the wall a-b."""
    L = np.linalg.norm(b - a); m = int((L - 2 * margin) // step)
    for i in range(m):
        c = a + (b - a) * (margin + (L - 2 * margin) * (i + .5) / m) / L
        if frame: panel(N, c, n, w + .4, z - .2, z + h + .2, frame, .05, arch)
        panel(N, c, n, w, z, z + h, color, .09, arch)
        if ped: t = (b - a) / L; q = c + n * .12; add(N, [[[*(q - t * (w * .75)), z + h + .25], [*(q + t * (w * .75)), z + h + .25], [*q, z + h + .75]]], frame)


# ---------------------------------------------------------------- the castle: four wings round the courtyard
# stations round the ring: (outer eave, ridge, inner eave) as pixels of the crop; ridge height
ST = [((215, 252), (240, 322), (318, 425), RIDGE),          # north-east corner, at the big tower
      ((712, 392), (690, 440), (668, 524), RIDGE),          # middle of the east wing (gate side)
      ((1050, 510), (912, 575), (785, 545), RIDGE_S),       # south-east corner
      ((886, 1197), (795, 1092), (672, 992), RIDGE_S),      # south-west corner, at the slim tower
      ((267, 1000), (325, 1000), (395, 935), RIDGE),         # north-west corner
      ((216, 645), (262, 640), (350, 645), RIDGE)]          # middle of the north wing


# windows of the four outer facades: (centre height, width, height, pediment, distances from the left end as seen from outside).
# Counted on views 08 and 15 (gate side), 06 and 34 (south and west), 09 and 16 (north). Station segment -> rows.
OUTSIDE = {0: [(10.8, 1.5, 2.1, False, (2.3, 11.4, 22.8, 30.6))],
           1: [(10.8, 1.5, 2.1, False, (9.0, 14.9, 21.9))],
           2: [(11.4, 1.4, 2.2, True, (15.0, 23.0, 30.0, 36.3, 43.4)), (5.4, 1.8, 2.1, False, (11.4, 15.2, 22.0, 28.9, 37.9, 43.8))],
           3: [(10.8, 1.6, 2.3, True, (6.9, 17.2, 28.3, 33.3, 37.9)), (5.2, 1.7, 2.1, False, (37.7,))],
           5: [(10.9, 1.3, 2.3, False, (8.4, 15.8))]}
HOLES = {0: (5.0, (8.0, 25.0)), 1: (4.5, (13.5, 21.0)), 2: (1.6, (18.0, 27.5, 38.0)), 3: (6.0, (13.0, 22.5)), 5: (5.0, (11.0, 20.0))}


def ends(a, b, m):
    """a, b in the order left, right for a viewer who looks at the face that looks towards m."""
    return (b, a) if (b - a)[0] * -m[1] + (b - a)[1] * m[0] < 0 else (a, b)


def window(N, c, m, w, z, h, ped=False, arch=0.):
    """A framed window with a cross of glazing bars; z is its foot."""
    panel(N, c, m, w + .45, z - .22, z + h + .22, FRAME, .05, arch); panel(N, c, m, w, z, z + h, DARK, .09, arch)
    panel(N, c, m, .12, z, z + h, FRAME, .11); panel(N, c, m, w, z + h * .6, z + h * .6 + .12, FRAME, .11)
    if ped and LOD == "page": t = np.array([-m[1], m[0]]); q = c + m * .12; toward(N, [[[*(q - t * w * .75), z + h + .3], [*(q + t * w * .75), z + h + .3], [*q, z + h + .85]]], np.r_[m, 0], FRAME)


def courtyard(faces):
    """faces: station segment -> (a, b, inward normal). Counts per facade on views 10, 11, 17 and 18; even spacing on the two long faces is assumed."""
    rows = ((10.6, 1.1, 1.9), (5.8, 1.2, 1.6), (1.5, .9, 1.0))       # top, middle, ground
    for segs, counts in (((0, 1), (6, 7, 7)), ((4, 5), (6, 8, 8))):   # the gate side and the north side, each in two straight parts
        L = [np.linalg.norm(faces[i][1] - faces[i][0]) for i in segs]
        for (z, w, h), k in zip(rows, counts):
            for q in range(k):
                u = 1.2 + (sum(L) - 2.4) * (q + .5) / k; i = 0 if u < L[0] else 1; u -= i * L[0]
                a, b, m = faces[segs[i]]; a, b = ends(a, b, m); window("castle", a + (b - a) * u / L[i], m, w, z, h)
    a, b, m = faces[3]; a, b = ends(a, b, m); t = (b - a) / np.linalg.norm(b - a)
    for (z, w, h), us in zip(rows, ((4.4, 9.0, 13.3), (3.6, 10.9, 15.2))):
        for u in us: window("castle", a + t * u, m, w, z, h)
    panel("castle", a + t * 16.6, m, 1.4, 0, 2.4, DARK, .1, .5); panel("castle", a + t * 9.0, m, 2.0, 9.9, 10.4, FRAME, .5)        # the door and the small balcony
    a, b, m = faces[0]; t = (b - a) / np.linalg.norm(b - a); p = np.array([20.5, 10.4]); c = a + t * np.clip(np.dot(p - a, t), 2.5, np.linalg.norm(b - a) - 2.5)
    panel("castle", c, m, 3.6, 0, 4.4, FRAME, .12, .5); panel("castle", c, m, 3.0, 0, 4.0, DARK, .16, .5)                          # the arch of the passage (OSM)
    a, b, m = faces[5]; panel("castle", (a + b) / 2, m, 1.9, 0, 3.0, FRAME, .12, .5); panel("castle", (a + b) / 2, m, 1.5, 0, 2.7, WOODC, .16, .5)


def castle():
    O = np.array([p3(s[0], EAVE) for s in ST]); R = np.array([p3(s[1], s[3]) for s in ST]); I = np.array([p3(s[2], EAVE) for s in ST]); n = len(ST)
    for i in range(n):
        j = (i + 1) % n
        for a, b in ((O, R), (R, I)):
            t = np.array([[a[i], a[j], b[j]], [a[i], b[j], b[i]]]); up = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]; t[up < 0] = t[up < 0][:, ::-1]; add("castle", t, ROOF)
        ridge("castle", R[i], R[j], ROOF2, .22)
    oc, ic = O[:, :2].mean(0), I[:, :2].mean(0)
    faces = {}
    for ring, sign, low, high in ((O, 1, STONE, PLASTER), (I, -1, WHITE, WHITE)):
        for i in range(n):
            a, b = ring[i, :2], ring[(i + 1) % n, :2]; t = (b - a) / np.linalg.norm(b - a); m = np.array([t[1], -t[0]]); m = m if np.dot(m, (a + b) / 2 - ic) * sign > 0 else -m
            a2, b2 = a - m * .1, b - m * .1
            wall("castle", a2, b2, 0, 9.5, low, m); wall("castle", a2, b2, 9.5, EAVE, high, m)
            wall("castle", a2 + m * .12, b2 + m * .12, EAVE - .45, EAVE, FRAME, m)          # cornice
            if sign > 0:
                left, right = ends(a2, b2, m); v = (right - left) / np.linalg.norm(right - left)
                for z, w, h, ped, us in OUTSIDE.get(i, ()):
                    for u in us: window("castle", left + v * u, m, w, z - h / 2, h, ped)
                z, us = HOLES.get(i, (0, ()))
                for u in us: panel("castle", left + v * u, m, .8, z, z + .5, DARK, .09, .5)
                if i == 0: panel("castle", left + v * 19.3, m, 3.6, 0, 4.8, FRAME, .08, .5); panel("castle", left + v * 19.3, m, 3.0, 0, 4.4, DARK, .12, .5)   # the door on the gate side
            elif i == 2: loggia(a2, b2, m)
            else: faces[i] = (a2, b2, m)
    courtyard(faces)
    # the stair bay in the south-east corner of the courtyard
    q = [C(*p, 17.5) for p in ((690, 522), (732, 528), (815, 578), (822, 605), (765, 630), (676, 600))]; prism("castle", q, 0, 17.5, WHITE, top=False)
    r0, r1 = np.r_[C(730, 570, 20.3), 20.3], np.r_[C(800, 592, 20.3), 20.3]; q3 = [np.r_[p, 17.5] for p in q]
    add("castle", [[q3[0], q3[1], r0], [q3[1], q3[2], r1], [q3[1], r1, r0], [q3[2], q3[3], r1], [q3[3], q3[4], r1], [q3[4], r0, r1], [q3[4], q3[5], r0], [q3[5], q3[0], r0]], ROOF)
    for a, b, m in outward(q): openings("castle", a, b, m, 12.0, .7, 1.4, 2.2, margin=.4)
    # eyebrow dormers in the big roof
    for px, z, d in (((300, 400), 19.5, None), ((905, 700), 20.0, None), ((870, 850), 20.0, None), ((560, 410), 19.5, None), ((500, 1035), 19.5, None), ((240, 500), 19.5, None)):
        c = C(*px, z); e = c - oc; e = e / np.linalg.norm(e); dormer("castle", c, e, z - .3, 1.8, ROOF2)
    prism("courtyard", [q[:2] for q in I], -.3, .25, FLOOR)
    for i in range(3):
        for j in range(4): c = I[:, :2].mean(0) + np.array([3.2 * (i - 1), 3.6 * (j - 1.5)]); prism("courtyard", ngon(c, .35, 6), .25, 1.1, GRASS2)


def loggia(a, b, m):
    """Two arcaded storeys over a plain ground floor, on the courtyard face of the south wing (M: seven arches, views 09 and 10; heights E)."""
    L = np.linalg.norm(b - a); t = (b - a) / L; k = 7; w = (L - 1.6) / k
    for z0 in (5.6, 10.6):
        for i in range(k): c = a + t * (.8 + w * (i + .5)); panel("castle", c, m, w - .9, z0, z0 + 3.7, DARK, .06, .5, 7)
        for i in range(k + 1 if LOD != "over" else 0): c = a + t * (.8 + w * i) + m * .25; prism("castle", ngon(c, .3, 8 if LOD == "page" else 3), z0 - .2, z0 + 2.2, WHITE)
        q = [a + t * .5, b - t * .5, b - t * .5 + m * .55, a + t * .5 + m * .55]; prism("castle", q, z0 - .5, z0 - .1, FRAME); prism("castle", q, z0 + .9, z0 + 1.05, FRAME)
    for i in range(k + 1): c = a + t * (.8 + w * i) + m * .3; prism("castle", ngon(c, .5, 8), 0, 5.2, WHITE)      # the ground floor is a plain wall with pillars and one door (view 09)
    panel("castle", a + t * (.8 + w * (k - .5)), m, 1.7, .1, 2.9, DARK, .06, .5)


# ---------------------------------------------------------------- towers
def roof_cone(N, c, r, n, off, ze, za, color=ROOF):
    """A faceted pyramid with a slightly flared foot."""
    p = ccw(ngon(c, r, n, off)); add(N, loft([at(p, ze), at(c + (p - c) * .78, ze + .17 * (za - ze)), at(c + (p - c) * .001, za)]), color); add(N, cap(p, ze, up=False), WOODC)
    for v in p: m = c + (v - c) * .78; zm = ze + .17 * (za - ze); ridge(N, [*v, ze], [*m, zm], ROOF2, .13); ridge(N, [*m, zm], [*c, za], ROOF2, .13)
    prism(N, ngon(c, .12, 4), za - .5, za + 1.3, DARK); spike(N, c, za + .6, 1.1)


def tower(N, apex, vertex, n, ze, za, bands):
    """apex, vertex: crop pixels of the roof apex and of one corner of the eave; bands: (z0, z1, colour, radius factor, sides)."""
    c = C(*apex, za); v = C(*vertex, ze); r = float(np.linalg.norm(v - c)); off = float(np.degrees(np.arctan2(*(v - c)[::-1]))); rw = r - .45
    for z0, z1, col, k, sides in bands: prism(N, ngon(c, rw * k, sides, off), z0, z1, col, top=False)
    prism(N, ngon(c, rw + .25, n, off), ze - .55, ze, FRAME, top=False)
    roof_cone(N, c, r, n, off, ze, za)
    return c, rw, off


def facets(N, c, r, n, off, z, w, h, color=DARK, frame=FRAME, arch=0., every=1):
    p = ccw(ngon(c, r, n, off))
    for i, (a, b, m) in enumerate(outward(p)):
        if i % every: continue
        q = (a + b) / 2
        if frame: panel(N, q, m, w + .35, z - .18, z + h + .18, frame, .04, arch)
        panel(N, q, m, w, z, z + h, color, .08, arch)


def towers():
    out = {}
    # the two big artillery towers: 12 and 8 sides (M: roof ridges on view 05)
    for name, apex, vert, n, ze, za in (("tower_north_east", (160, 172), (190, 57), 12, 19.0, 26.8), ("tower_south_east", (1075, 498), (1063, 372), 8, 19.0, 26.0)):
        c, r, off = tower(name, apex, vert, n, ze, za, [(0, 12.5, STONE, 1.0, n), (12.5, 19.0, PLASTER if name.endswith("north_east") else STONE, 1.0, n)])
        prism(name, ngon(c, r + .15, n, off), 12.3, 12.6, COPING, top=False)
        facets(name, c, r, n, off, 15.6, .8, .9, arch=.5); facets(name, c, r, n, off, 9.0, .7, .7, frame=None); facets(name, c, r, n, off, 3.6, .9, .5, frame=None, arch=.5, every=2)
        out[name] = (c, r)
    c, r, off = tower("tower_north_west", (305, 1055), (405, 1078), 8, 19.0, 26.0, [(0, 13.5, STONE, 1.0, 8), (13.5, 19.0, PLASTER, 1.0, 8)])
    facets("tower_north_west", c, r, 8, off, 15.0, .9, 1.5); facets("tower_north_west", c, r, 8, off, 8.0, .7, .9, every=2); out["tower_north_west"] = (c, r)
    # the slim tower: round foot, string course at 15 m, two rows of windows in the eight-sided top, a corbelled cornice and a corner turret (photo 31, cetatea-fagaras4)
    N = "tower_west"; c, r, off = tower(N, (872, 1178), (955, 1195), 8, 23.0, 30.8, [(0, 15.0, STONE, 1.06, 20), (15.0, 23.0, PLASTER, .98, 8)])
    add(N, loft([at(ngon(c, r * 1.06, 20, off), 14.6), at(ngon(c, r * 1.16, 20, off), 15.0)]), ROOF2); add(N, cap(ngon(c, r * 1.16, 20, off), 15.0), ROOF2)
    facets(N, c, r * .98, 8, off, 16.2, 1.0, 1.6); facets(N, c, r * .98, 8, off, 19.6, 1.2, 1.9, arch=.5)
    for a, b, m in outward(ngon(c, r + .2, 8, off)):
        for k in (.2, .4, .6, .8) if LOD == "page" else (): prism(N, rect(a + (b - a) * k - m * .1, .3, .5, np.degrees(np.arctan2(m[1], m[0]))), 21.9, 22.5, FRAME)
    facets(N, c, r * 1.06, 20, off, 10.0, .7, .8, frame=None, every=4); facets(N, c, r * 1.06, 20, off, 4.0, .9, .5, frame=None, arch=.5, every=4)
    t = C(898, 1112, 29.0); prism(N, ngon(t, 1.05, 8, off), 23.5, 27.6, PLASTER); facets(N, t, 1.05, 8, off, 25.7, .3, .9, frame=None, arch=.5); roof_cone(N, t, 1.35, 8, off, 27.6, 30.2)
    out[N] = (c, r)
    # the middle tower of the north side: a hip roof on a polygonal end (M: view 05)
    N = "tower_north"; ze, zr = 19.0, 25.0
    q = [C(*p, ze) for p in ((225, 552), (82, 556), (48, 612), (52, 668), (95, 725), (232, 712), (275, 665), (262, 590))]
    w = ccw(np.array(Polygon(ccw(q)).buffer(-.45, join_style="mitre").exterior.coords)); prism(N, w, 0, 13.5, STONE, top=False); prism(N, w, 13.5, ze, PLASTER, top=False)
    r0, r1 = np.r_[C(90, 640, zr), zr], np.r_[C(262, 628, zr), zr]; Q = [np.r_[p, ze] for p in q]
    f = [[Q[0], Q[1], r0], [Q[1], Q[2], r0], [Q[2], Q[3], r0], [Q[3], Q[4], r0], [Q[4], Q[5], r0], [Q[5], r1, r0], [Q[5], Q[6], r1], [Q[6], Q[7], r1], [Q[7], Q[0], r1], [Q[0], r0, r1]]
    for t in f:
        if np.cross(t[1] - t[0], t[2] - t[0])[2] < 0: t.reverse()
    add(N, f, ROOF); add(N, cap([p[:2] for p in Q], ze, up=False), WOODC); ridge(N, r0, r1, ROOF2, .2); spike(N, r0[:2], zr, 1.2)
    for a, b, m in outward(w):
        if np.linalg.norm(b - a) > 2.5:
            for z, h in ((15.0, 1.2), (10.0, .8)): openings(N, a, b, m, z, .8, h, 2.6, arch=.5 if z > 12 else 0, margin=.5)
    out[N] = (np.mean(w, 0), 6.0)
    return out


# ---------------------------------------------------------------- the gate side: gate tower, the long roof south of it, the older wing north of it
def hip_roof(N, q, r0, r1, ze, color, ridge_colour=ROOF2, ridges=True):
    """q: four eave corners ccw, q[0]-q[1] a long side with r0 nearer q[0]; r0, r1: ridge ends."""
    Q = [np.r_[p, ze] for p in q]; f = [[Q[0], Q[1], r1], [Q[0], r1, r0], [Q[2], Q[3], r0], [Q[2], r0, r1], [Q[1], Q[2], r1], [Q[3], Q[0], r0]]
    for t in f:
        if np.cross(t[1] - t[0], t[2] - t[0])[2] < 0: t.reverse()
    add(N, f, color)
    if not ridges: return
    add(N, cap(q, ze - .05, up=False), WOODC); ridge(N, r0, r1, ridge_colour, .2)
    for p, r in ((Q[0], r0), (Q[3], r0), (Q[1], r1), (Q[2], r1)): ridge(N, p, r, ridge_colour, .14)


def walls_of(N, q, z1, color, inset=.6):
    w = ccw(np.array(Polygon(ccw(q)).buffer(-inset, join_style="mitre").exterior.coords)); prism(N, w, 0, z1, color, top=False); return w


def gate():
    N = "gate_tower"; ze, za = 13.5, 22.0
    q = ccw([P(*p, ze) for p in ((412, 226), (492, 247), (478, 312), (398, 292))]); c = q.mean(0)
    w = walls_of(N, q, ze, STONE); prism(N, kit.grow(w, .2), ze - .5, ze, FRAME, top=False)
    u = (q[1] - q[0]) / np.linalg.norm(q[1] - q[0]); u = u if np.linalg.norm(q[1] - q[0]) > np.linalg.norm(q[2] - q[1]) else (q[2] - q[1]) / np.linalg.norm(q[2] - q[1])
    r0, r1 = np.r_[c - u * 1.3, za], np.r_[c + u * 1.3, za]; Q = [np.r_[p, ze] for p in q]; f = []
    for i in range(4):
        a, b = Q[i], Q[(i + 1) % 4]; m = (a + b)[:2] / 2 - c; s = np.dot(m, u)
        if abs(s) > .6 * np.linalg.norm(m): f.append([a, b, r1 if s > 0 else r0])
        else: ra, rb = (r1, r0) if np.dot(a[:2] - c, u) > 0 else (r0, r1); f += [[a, b, rb], [a, rb, ra]]
    for t in f:
        if np.cross(t[1] - t[0], t[2] - t[0])[2] < 0: t.reverse()
    add(N, f, ROOF); add(N, cap(q, ze, up=False), WOODC); ridge(N, r0, r1, ROOF2, .2)
    for v in Q: ridge(N, v, r0 if np.dot(v[:2] - c, u) < 0 else r1, ROOF2, .15)
    spike(N, r0[:2], za, 1.2)
    out = np.array([46., 1.]) - np.array([30., -12.]); out /= np.linalg.norm(out); out = np.array([.83, .56])
    for a, b, m in outward(w):
        mid = (a + b) / 2
        if np.dot(m, out) > .7:                                      # the gate, the coat of arms and the windows over it
            panel(N, mid, m, 4.0, 0, 5.0, FRAME, .05, .5); panel(N, mid, m, 3.3, 0, 4.6, DARK, .1, .5); panel(N, mid, m, 1.5, 6.0, 8.0, "#8b97a8", .08); openings(N, a, b, m, 10.0, .8, 1.3, 3.0, arch=.5, margin=1.5)
        else: openings(N, a, b, m, 9.5, .8, 1.3, 3.2, arch=.5, margin=1.2)

    N = "gate_wing_south"; ze, zr = 8.0, 13.5
    q = ccw([P(*p, ze) for p in ((497, 266), (690, 318), (668, 401), (459, 345))])
    if np.linalg.norm(q[1] - q[0]) < np.linalg.norm(q[2] - q[1]): q = np.roll(q, -1, 0)
    w = walls_of(N, q, ze, STONE, .6); L = np.linalg.norm(q[1] - q[0]); u = (q[1] - q[0]) / L
    M0, M1 = (q[0] + q[3]) / 2, (q[1] + q[2]) / 2
    if np.linalg.norm(M0 - c) > np.linalg.norm(M1 - c): q = np.roll(q, 2, 0); M0, M1 = M1, M0; u = -u
    r0, r1 = np.r_[M0, zr], np.r_[M1 - u * 6.5, zr]; hip_roof(N, q, r0, r1, ze, ROOF)
    for a, b, m in outward(w):
        if np.linalg.norm(b - a) > 25:
            inner = np.dot(m, out) < 0
            for z, h, s, ww in ((1.0, 3.0, 4.6, 2.4), (5.0, 2.0, 4.6, 1.6)) if inner else ((4.5, 1.1, 4.0, .8),): openings(N, a, b, m, z, ww, h, s, frame=None, arch=.5)
            for k in range(1, 7):
                p = M0 + (M1 - M0) * (k / 7.3); e = (a + b) / 2 - w.mean(0); e -= u * np.dot(e, u); e /= np.linalg.norm(e); d = p + e * np.linalg.norm(q[3] - q[0]) * .27; dormer(N, d, e, ze + (zr - ze) * .42, 1.7, ROOF2)
        else: openings(N, a, b, m, 1.0, 1.6, 2.6, 4.0, frame=None, arch=.5)

    N = "gate_wing_north"
    o = [P(228, 184, 9.5), P(405, 240, 9.5)]; r = [P(215, 205, 12.0), P(398, 272, 12.0)]; i = [P(208, 227, 10.0), P(397, 302, 10.0)]
    O3, R3, I3 = [np.r_[p, 9.5] for p in o], [np.r_[p, 12.0] for p in r], [np.r_[p, 10.0] for p in i]
    for a, b, col in ((O3, R3, GREYROOF), (R3, I3, OLD)):
        t = np.array([[a[0], a[1], b[1]], [a[0], b[1], b[0]]]); up = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]; t[up < 0] = t[up < 0][:, ::-1]; add(N, t, col)
    ridge(N, R3[0], R3[1], OLD, .18)
    mo, mi = (o[0] + o[1]) / 2, (i[0] + i[1]) / 2; d = (mi - mo) / np.linalg.norm(mi - mo)
    for k, (line, z, col, m) in enumerate(((o, 9.5, OUTER[N], -d), (i, 10.0, STONE, d))):
        a, b = line[0] - m * .5, line[1] - m * .5; wall(N, a, b, 0, z - .05, col, m); openings(N, a, b, m, 5.0, .7, .9, 4.0, frame=None, arch=.5)
    for e in (0, 1):
        a, b, top = o[e], i[e], r[e]; out_ = np.r_[((a + b) - (o[0] + o[1] + i[0] + i[1]) / 2) / 2, 0]; toward(N, [[[*a, 0], [*b, 0], [*b, 10]], [[*a, 0], [*b, 10], [*a, 9.5]], [[*a, 9.5], [*b, 10], [*top, 12]]], out_, STONE)


# ---------------------------------------------------------------- the outer walls, the bastions and the lower inner walls
def run(N, pts, h, thick, color=None, merlons=False, loops=True):
    """A wall along traced pixels of view 05; the trace is the outer face, at the top of the wall. h: one height, or one for each point."""
    p = np.array([P(*q, z) for q, z in zip(pts, np.broadcast_to(h, len(pts)))]); H = np.broadcast_to(h, len(pts)).astype(float)
    return run_xy(N, p, H, thick, color or OUTER[N], merlons, loops)


def run_xy(N, p, H, thick, color=BASTION, merlons=False, loops=True, side=None):
    cen = np.array([3., 0.])
    for k in range(len(p) - 1):
        a, b, z = p[k], p[k + 1], (H[k] + H[k + 1]) / 2; L = np.linalg.norm(b - a)
        if L < .3: continue
        t = (b - a) / L; m = np.array([t[1], -t[0]]) if side is None else np.array([t[1], -t[0]]) * side
        if side is None and np.dot(m, (a + b) / 2 - cen) < 0: m = -m
        q = [a - t * .25, b + t * .25, b + t * .25 - m * thick, a - t * .25 - m * thick]
        out = [a - t * .25 + m * .45, b + t * .25 + m * .45, b + t * .25 - m * thick, a - t * .25 - m * thick]      # a battered foot
        add(N, loft([at(ccw(out), 0), at(ccw(q), min(2.6, z - 1))]), color)
        prism(N, q, min(2.6, z - 1), z - .35, color, top=False); prism(N, kit.grow(q, .12), z - .35, z, COPING)
        if merlons and LOD != "over":
            for i in range(int(L // 3.6)):
                c = a + t * (L - (int(L // 3.6) - 1) * 3.6) / 2 + t * 3.6 * i - m * .45; prism(N, rect(c, 2.4, .9, np.degrees(np.arctan2(t[1], t[0]))), z, z + .8, COPING)
        if loops and LOD != "over" and L > 5 and z > 6:
            for i in range(int(L // 4.5)): c = a + t * (2.5 + i * 4.5); panel(N, c, m, .5, z - 2.6, z - 2.0, DARK, .08, .5)
    return p


# outlines traced on view 05 (pixels), each at the top of the wall
BASTIONS = {
    "bastion_north_east": (9.5, 7.5, GRASS2, [(105, 96), (237, 153), (229, 188), (222, 232), (170, 228), (138, 227), (130, 186), (118, 143)]),
    "bastion_north_west": (9.8, 7.8, GRASS2, [(196, 735), (252, 722), (300, 722), (352, 728), (345, 782), (318, 780), (317, 808), (342, 806), (346, 822), (308, 836), (200, 843)]),
    "bastion_south_west": (8.0, 6.0, GRASS2, [(612, 824), (600, 845), (563, 846), (567, 861), (683, 896), (696, 812), (696, 763), (668, 803), (650, 803), (624, 798)]),
    "bastion_south_east": (7.5, 2.5, GRASS2, [(752, 408), (772, 450), (790, 441), (801, 400), (826, 340), (839, 302), (770, 294), (700, 280), (686, 306), (721, 337), (735, 395)])}


def walls():
    for name, (h, floor, col, px) in BASTIONS.items():
        p = np.array([P(*q, h) for q in px]); g = Polygon(p).buffer(0); p = ccw(np.array(g.exterior.coords))
        inner = g.buffer(-1.6, join_style="mitre")
        for q in getattr(inner, "geoms", [inner]):
            if q.area > 4: prism(name, ccw(np.array(q.exterior.coords)), 0, floor, col)
        q = np.r_[p, p[:1]]
        for k in range(len(p)): run_xy(name, q[k:k + 2], np.array([h, h]), 1.7, BASTION, merlons=name.endswith(("north_east", "south_west")), loops=True, side=1 if Polygon(p).exterior.is_ccw else -1)
    for a, b, h in (((721, 337), (735, 395), 5.0), ((760, 300), (752, 345), 4.0), ((795, 305), (788, 350), 4.0)): run_xy("bastion_south_east", np.array([P(*a, h), P(*b, h)]), np.array([h, h]), 1.0, STONE, loops=False)
    # curtains: north (image left), west (image bottom), south (image right)
    run("wall_north", [(171, 229), (190, 370), (214, 560), (245, 718)], WALL_N, TH)
    run("wall_west", [(349, 783), (480, 800), (612, 824)], WALL_W, TH)
    run("wall_south", [(650, 800), (686, 662), (718, 540), (752, 410)], WALL_SW, TH)
    # lower inner walls (the second line of walls)
    run("wall_inner_north", [(228, 232), (244, 370), (268, 560), (276, 720)], WALL_IN, 1.1, STONE, loops=False)
    run("wall_inner_west", [(354, 730), (480, 755), (600, 797)], WALL_IN, 1.1, STONE, loops=False)
    run("wall_inner_south", [(628, 776), (668, 650), (681, 610)], WALL_IN, 1.1, STONE, loops=False)
    run("wall_inner_south", [(690, 570), (712, 480), (731, 400)], WALL_IN, 1.1, STONE, loops=False)
    # the small shed with a board roof on the north wall
    q = ccw([P(*p, 11.0) for p in ((186, 318), (217, 316), (222, 366), (192, 369))]); prism("wall_shed", kit.grow(q, -.3), 0, 10.2, STONE, top=False)
    M = [(q[0] + q[1]) / 2, (q[2] + q[3]) / 2]; r = [np.r_[M[0], 11.6], np.r_[M[1], 11.6]]; Q = [np.r_[p, 10.2] for p in q]
    for t in ([Q[1], Q[2], r[1]], [Q[1], r[1], r[0]], [Q[3], Q[0], r[0]], [Q[3], r[0], r[1]], [Q[0], Q[1], r[0]], [Q[2], Q[3], r[1]]):
        if np.cross(t[1] - t[0], t[2] - t[0])[2] < 0: t = t[::-1]
        add("wall_shed", [t], "#6d665c")
    c = P(302, 419, .5); prism("yard", ngon(c, 2.8, 16), -.1, .6, STONE); prism("yard", ngon(c, 1.6, 12), .6, .75, WOODC)      # the round well platform (E)


# ---------------------------------------------------------------- ground, moat, bridges, paths, houses, trees
def osm(): return json.load(open(os.path.join(HERE, "around.json")))


def polys(g): return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .5]


def flat(N, g, z, color):
    for p in polys(g):
        for k in shapely.constrained_delaunay_triangles(p).geoms:
            c = np.array(k.exterior.coords)[:3]; c = c if k.exterior.is_ccw else c[::-1]; add(N, np.c_[c, [z] * 3], color)


SQUARE = [(-126, -181), (-99, -181), (-99, -144), (-126, -144)]    # the forecourt west of the cathedral, between the kiosks and the street (E, views 27 and 36)
WL = -1.1      # water level under the grass of the island (A)
# footpaths of the restored island, traced on the newest drone photos (views 34 and 02, cameras solved on the model; M, +-2 m).
# PATHS is the loop round the island and two inner lines; the part round the south-west bastion (LOOP_ASSUMED) shows in no picture.
LOOP_SEEN = [(-68, -43.5), (-46.5, -58), (-18, -75), (13.5, -96), (19.5, -87.5), (37, -61), (38, -40), (55, -17), (62, -5), (73, 12), (93, 19), (111, 50), (112, 57), (101, 62), (67.5, 66), (49.5, 64),
             (27, 72), (3.5, 76), (-14, 81.5), (-50, 86), (-60, 86), (-64.5, 78.5), (-72.5, 55.5), (-77.5, 38), (-83, 21), (-81, 14)]
LOOP_ASSUMED = [(-81, 14), (-99, -8), (-100, -20), (-90, -30), (-68, -43.5)]
PATHS = [LOOP_SEEN, LOOP_ASSUMED,
         [(-71.5, 54), (-62.5, 30), (-65.5, 21.5), (-81, 14)], [(-71, 29), (-63.5, 26.5)],          # the triangle west of the island (view 34)
         [(-12.5, 80.6), (-6, 70), (46, 63), (49.5, 64)], [(0, 72.5), (3.5, 78)]]                   # the inner line north of the island
ESPLANADE = [(-6, 70), (-1, 61), (46, 56), (50, 62), (46, 63)]                                        # the paved square by the north bridge (view 02)
BRANCHES = [[(49.5, 64)], [(57, -15), (52.5, -8.5)]]      # from the inner end of the north bridge to the loop, and of the gate bridge to the gate


def footpaths(A):
    """The footpaths of the island and the two bridges of OSM, each as its two ends over the moat."""
    island, water = orient(Polygon(A["island"]), 1), orient(Polygon(A["water"]), 1); moat = water.difference(island)
    fort = unary_union([Polygon([P(*q, h) for q in px]).buffer(0) for h, _, _, px in BASTIONS.values()] + [Polygon(A["walls"]).buffer(0)])
    walk = unary_union([LineString(p).buffer(1.1, 2, join_style="mitre") for p in PATHS] + [Polygon(ESPLANADE)]).intersection(island.buffer(-1.0))
    bridges = []
    for line in A["bridges"]:
        g = LineString(line).intersection(moat.buffer(1.5))
        for s in getattr(g, "geoms", [g]):
            if s.length > 12: bridges.append(np.array([s.coords[0], s.coords[-1]]))
    ends_ = np.concatenate(bridges)
    paths = unary_union([walk] + [LineString([ends_[np.argmin(np.linalg.norm(ends_ - p[0], axis=1))], *p]).buffer(1.6, 2) for p in BRANCHES]).intersection(island).difference(fort)
    return paths, bridges


def ground_and_around():
    A = osm(); island = orient(Polygon(A["island"]), 1); water = orient(Polygon(A["water"]), 1); moat = water.difference(island)
    far = Point(0, 0).buffer(520, 24)
    flat("landscape", island, 0, GRASS); flat("landscape", far.difference(water), 0, GRASS2); flat("water", moat, WL, WATER)
    for ring, poly, s in ((island.exterior, island, 1), (water.exterior, water, -1)):          # banks
        c = np.array(ring.coords); g = poly.buffer(2.2 * s); g = max(polys(g), key=lambda p: p.area); e = shapely.LineString(g.exterior.coords)
        for a, b in zip(c, c[1:]):
            a2, b2 = np.array(e.interpolate(e.project(Point(a))).coords[0]), np.array(e.interpolate(e.project(Point(b))).coords[0])
            for t in ([[*a, 0], [*b, 0], [*b2, WL - .5]], [[*a, 0], [*b2, WL - .5], [*a2, WL - .5]]):
                t = np.array(t, float)
                if np.cross(t[1] - t[0], t[2] - t[0])[2] < 0: t = t[::-1]
                add("landscape", t, BANK)
    paths, bridges = footpaths(A)
    flat("roads", paths, .06, PAVE)
    for b in bridges:
        a, c = b; t = (c - a) / np.linalg.norm(c - a); m = np.array([-t[1], t[0]]); L = np.linalg.norm(c - a); z = lambda s: .25 + 1.0 * np.sin(np.pi * s)
        s = np.linspace(0, 1, 13)
        for s0, s1 in zip(s, s[1:]):
            p, q = a + (c - a) * s0, a + (c - a) * s1; A_, B_, C_, D_ = [*(p - m * 2), z(s0)], [*(q - m * 2), z(s1)], [*(q + m * 2), z(s1)], [*(p + m * 2), z(s0)]
            add("bridges", [[A_, B_, C_], [A_, C_, D_]], "#8a6e52")
            for sg in (-1, 1):
                u, v = p + m * 2 * sg, q + m * 2 * sg; quad("bridges", [*u, z(s0) - .5], [*v, z(s1) - .5], [*v, z(s1)], [*u, z(s0)], WOODC); quad("bridges", [*u, z(s0) + .85], [*v, z(s1) + .85], [*v, z(s1) + 1.0], [*u, z(s0) + 1.0], WOODC); prism("bridges", rect(u, .2, .2, 0), z(s0) - .3, z(s0) + 1.0, WOODC)
        for s0 in np.arange(.12, .95, .19):
            for sg in (-1, 1): prism("bridges", rect(a + (c - a) * s0 + m * 1.6 * sg, .45, .45, 0), WL - 1.2, z(s0) - .1, WOODC)
    # streets and houses (OSM; heights of the town release)
    near = Point(0, 0).buffer(440, 16)
    for w, line in A["roads"]: flat("roads", LineString(line).simplify(.6).buffer(w, 2).intersection(near).difference(water), .05 + .001 * w, ROAD)
    church = Polygon(cathedral.outline()); square = unary_union([church.buffer(5), Polygon(SQUARE)]).difference(water.buffer(3))
    flat("roads", square, .07, PAVE)
    H = []
    for k, (q, eave, h) in enumerate(A["buildings"]):
        q = ccw(np.array(Polygon(q).simplify(.8).exterior.coords))
        if len(q) < 3 or Polygon(q).intersects(church.buffer(6)) or np.hypot(*q.mean(0)) > 420 or water.intersects(Point(q.mean(0))): continue
        col = ["#e3cfa6", "#e9dfcb", "#d9b98c", "#efeae0"][k % 4]; g = Polygon(q); r = g.minimum_rotated_rectangle; H.append(g.buffer(3))
        eave = max(eave, 2.8)
        if g.area / r.area > .82 and r.area < 900 and h > eave + .6:
            q = ccw(np.array(r.exterior.coords))
            if np.linalg.norm(q[1] - q[0]) < np.linalg.norm(q[2] - q[1]): q = np.roll(q, -1, 0)
            M0, M1 = (q[0] + q[3]) / 2, (q[1] + q[2]) / 2; u = (M1 - M0) / np.linalg.norm(M1 - M0); d = min(np.linalg.norm(q[2] - q[1]) / 2, np.linalg.norm(M1 - M0) * .4)
            prism("village", q, 0, eave, col, top=False); hip_roof("village", q, np.r_[M0 + u * d * .7, h], np.r_[M1 - u * d * .7, h], eave, "#a9563c", ridges=False)
        else: prism("village", q, 0, h, col, top=False); add("village", cap(q, h), "#9a8f86" if h > 9 else "#a9563c")
    rs = np.random.default_rng(5); keep = unary_union([LineString(p).buffer(w + 1.5) for w, p in A["roads"]] + [LineString(b).buffer(14) for b in bridges] + H + [water.buffer(2), church.buffer(14), square.buffer(3)])
    zone = water.buffer(26).difference(keep); T = []
    while len(T) < 330:
        x, y = rs.uniform(-190, 210), rs.uniform(-170, 190)
        if zone.contains(Point(x, y)): T.append([round(x, 1), round(y, 1), 0, round(float(rs.uniform(6, 11)), 1), 0])
    zone = Point(0, 0).buffer(400).difference(water.buffer(30)).difference(keep)
    while len(T) < 1400:
        x, y = rs.uniform(-400, 400), rs.uniform(-400, 400)
        if zone.contains(Point(x, y)): T.append([round(x, 1), round(y, 1), 0, round(float(rs.uniform(5, 10)), 1), 0])
    return T


def build(lod="page"):
    global LOD
    LOD = lod; parts.clear(); kit.ground = lambda x, y: np.zeros(np.broadcast(x, y).shape)
    castle(); towers(); gate(); walls()
    return parts


if __name__ == "__main__":
    build()
    T = ground_and_around()
    for k, v in kit.floating().items():
        if k not in ("water", "bridges", "courtyard"): print("FLOATING", k, v)
    cathedral.build("page")
    os.makedirs(os.path.join(HERE, "site"), exist_ok=True)
    json.dump(T, open(os.path.join(HERE, "site/trees.json"), "w"), separators=(",", ":"))
    kit.export(os.path.join(HERE, "site/cetatea-fagaras.glb"))
