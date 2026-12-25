"""build.py [--proof]: the clean model of Castelul Bran -> site/castelul-bran.glb and site/trees.json.
Plan: plan.py. Heights, ground and rock: from-scan.npz (from the CC BY-SA 4.0 scan, see LICENSE.md). Windows: windows.py. Map: osm.json (ODbL). Terrain: terrain.npz (GEDTM30, CC BY 4.0).
Metres from O (osm.json), x east, y north, z = 0 at the floor of the inner court (DATUM above sea level)."""
import json, os, sys
import numpy as np, shapely
from shapely import Polygon, LineString, Point
from shapely.ops import unary_union
from scipy.ndimage import map_coordinates, distance_transform_edt, minimum_filter
from scipy.spatial import Delaunay

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/../monument_kit")
import kit
from kit import add, prism, ngon, rect, panel, loft, at, cap, ridge, ccw
import plan, windows

DATUM = 792.          # the court, metres above sea level: median of GEDTM30 less the scan on the grass round the rock
S = np.load(HERE + "/from-scan.npz")
PL = json.loads(str(S["planes"]))
OSM = json.load(open(HERE + "/osm.json"))["ways"]
DEM = np.load(HERE + "/terrain.npz")

PLASTER, DONJON, RUSTIC, WHITE, TIMBER, DARK, ROCKSTONE = "#d9d2c4", "#d2ccc0", "#ab9d86", "#e4ddcd", "#4a3a2f", "#332d2a", "#a49f94"
TRIM, COBBLE, DOORWOOD, SHAFT, WATER, LOG, SHINGLE = "#c4bbaa", "#9d958a", "#5b4636", "#cfc6b6", "#5f8496", "#54402f", "#77726a"
kit.KIND.update({PLASTER: 12, DONJON: 12, WHITE: 12, SHAFT: 12, TRIM: 12, RUSTIC: 5, COBBLE: 5, DOORWOOD: 3, LOG: 3, SHINGLE: 2})
WALL = dict(plaster=PLASTER, donjon=DONJON, rustic=RUSTIC, white=WHITE, timber=WHITE)
ROCKC = ["#989286", "#a59f93", "#b2ac9f", "#63713f", "#6d7b45", "#77854b"]

COURT, WELL = Polygon(plan.COURT), Polygon(plan.WELL)
TOP, (TX0, TY0, TST) = S["top"].astype(float), S["top_grid"]


def top_at(x, y):
    i, j = int((y - TY0) / TST), int((x - TX0) / TST)
    return TOP[i, j] if 0 <= i < TOP.shape[0] and 0 <= j < TOP.shape[1] else -99.


# ---- the ground: GEDTM30 away from the castle, the lowest surface of the scan near it
def dem(x, y):
    g = DEM["g"]
    return map_coordinates(DEM["h"], [(np.asarray(y, float) - g[0]) / 10, (np.asarray(x, float) - g[0]) / 10], order=1, mode="nearest") - DATUM


BLOCKFEET = unary_union([Polygon(q) for _, faces in plan.BLOCKS.values() for q in faces.values()] + [Polygon(plan.BASTION), COURT, WELL]).buffer(.4).buffer(-.4)
lo, (GX0, GY0, GST) = S["ground"].astype(float), S["ground_grid"]
GN = lo.shape[0]
XX, YY = np.meshgrid(GX0 + GST * (np.arange(GN) + .5), GY0 + GST * (np.arange(GN) + .5))
lo = np.where(shapely.contains_xy(BLOCKFEET.buffer(1.5), XX, YY), np.nan, lo)
bad = ~np.isfinite(lo)
near_i = distance_transform_edt(bad, return_indices=True)[1]
filled = lo[tuple(near_i)]
filled = minimum_filter(filled, 3) - .7
covered = np.isfinite(S["ground"].astype(float))
dist_out, idx_out = distance_transform_edt(~covered, return_indices=True)
FIELD = np.where(covered, filled, filled[tuple(idx_out)])


def terrain(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    one = x.ndim == 0
    x, y = np.atleast_1d(x), np.atleast_1d(y)
    c = [(y - GY0) / GST - .5, (x - GX0) / GST - .5]
    near = map_coordinates(FIELD, c, order=1, mode="nearest")
    d = map_coordinates(dist_out * GST, c, order=1, mode="nearest")
    out = np.maximum(np.maximum(np.maximum(GX0 - x, x - (GX0 + GN * GST)), np.maximum(GY0 - y, y - (GY0 + GN * GST))), 0)
    f = np.clip((d + out) / 35, 0, 1)
    f = f * f * (3 - 2 * f)
    r = near * (1 - f) + dem(x, y) * f
    return r[0] if one else r


# ---- the support under the model, for the floating test: the terrain, or the rock of the scan (it goes on under the walls)
def support():
    T = S["rock"].astype(float)
    st, x0, y0, n = .5, -55., -30., 190
    Z = np.full((n, n), -99.)
    r = np.random.default_rng(0).random((len(T), 120, 2))
    r[r.sum(2) > 1] = 1 - r[r.sum(2) > 1]
    p = T[:, None, 0] + r[..., :1] * (T[:, None, 1] - T[:, None, 0]) + r[..., 1:] * (T[:, None, 2] - T[:, None, 0])
    p = p.reshape(-1, 3)
    i, j = ((p[:, 1] - y0) / st).astype(int), ((p[:, 0] - x0) / st).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < n) & (j < n)
    np.maximum.at(Z, (i[ok], j[ok]), p[ok, 2])
    Z = Z[tuple(distance_transform_edt(Z < -90, return_indices=True)[1])]

    def G(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        if x.ndim == 0:
            return G(x[None], y[None])[0]
        c = [(y - y0) / st - .5, (x - x0) / st - .5]
        inside = (x > x0) & (x < x0 + n * st) & (y > y0) & (y < y0 + n * st)
        return np.where(inside, np.maximum(map_coordinates(Z, c, order=1, mode="nearest"), terrain(x, y)), terrain(x, y))
    return G


SUPPORT = support()


# ---- the faces of the roofs
def zplane(key, x, y):
    a, b, c = PL[key]
    return a * np.asarray(x) + b * np.asarray(y) + c


def faces_of(name):
    """[(polygon, {vertex: z})] with one height at a vertex that faces share."""
    faces = plan.BLOCKS[name][1]
    pool = {}
    for f, q in faces.items():
        for p in q:
            pool.setdefault((round(float(p[0]), 1), round(float(p[1]), 1)), []).append(float(zplane(name + "." + f, *p)))
    out = []
    for f, q in faces.items():
        z = []
        for p in q:
            v = pool[(round(float(p[0]), 1), round(float(p[1]), 1))]
            # the three fitted planes of the west wing disagree by 2 m at one corner: take the middle one there
            z.append(np.median(v) if name == "west_wing" else np.mean(v) if np.ptp(v) < 1.2 else float(zplane(name + "." + f, *p)))
        out.append((name + "." + f, np.asarray(q, float), np.array(z)))
    return out


def roof(name):
    fs = faces_of(name)
    edges = {}
    for key, q, z in fs:
        P = np.c_[q, z]
        tris = shapely.constrained_delaunay_triangles(Polygon(q))
        for tri in tris.geoms:
            c = np.array(tri.exterior.coords)[:3]
            if not tri.exterior.is_ccw:
                c = c[::-1]
            idx = [int(np.argmin(np.linalg.norm(q - p, axis=1))) for p in c]
            t = P[idx]
            add(name, [t], kit.TILE)
            add(name, [t[::-1] - [0, 0, .14]], TIMBER)
        for a, b in zip(P, np.roll(P, -1, 0)):
            ka, kb = tuple(np.round(a[:2], 1)), tuple(np.round(b[:2], 1))
            edges.setdefault(tuple(sorted([ka, kb])), []).append((a, b, key))
    for e in edges.values():
        if len(e) == 2:
            a, b, _ = e[0]
            mid = (a + b) / 2
            other = [zplane(k, *mid[:2]) for _, _, k in e]
            if np.linalg.norm(a - b) > 1 and abs(other[0] - other[1]) < 1.:
                ridge(name, a, b, kit.TILE2, .13)
            c, d, _ = e[1]
            if np.linalg.norm(c[:2] - a[:2]) > np.linalg.norm(d[:2] - a[:2]):
                c, d = d, c
            if max(abs(c[2] - a[2]), abs(d[2] - b[2])) > .05:      # the two fitted planes do not meet: close the step
                q = np.array([a, b, d, c])
                add(name, [q[[0, 1, 2]], q[[0, 2, 3]], q[[2, 1, 0]], q[[3, 2, 0]]], WALL[plan.BLOCKS[name][0]])


def roof_z(name):
    fs = faces_of(name)
    polys = [Polygon(q) for _, q, _ in fs]

    def z(p):
        d = [g.distance(Point(p)) for g in polys]
        i = min(range(len(d)), key=lambda i: (round(d[i], 2), zplane(fs[i][0], *p)))
        return float(zplane(fs[i][0], *p))
    return z


WALLS = []            # (block, a, b, za0, za1, zb0, zb1): the wall quads, for the openings


def dormer(name, c, n, z, w, roofc):
    """A small house on a roof slope: white cheeks and front, one window, a little roof."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    t = np.array([-n[1], n[0]])
    w = min(w, 1.8)
    box = [c - t * w / 2 - n * 1.2, c + t * w / 2 - n * 1.2, c + t * w / 2 + n * .2, c - t * w / 2 + n * .2]
    prism(name, box, z - .7, z + .7, WHITE)
    panel(name, c + n * .2, n, .6, z - .15, z + .45, DARK, .05)
    kit._bell(name, [c - t * (w / 2 + .25) - n * 1.5, c + t * (w / 2 + .25) - n * 1.5, c + t * (w / 2 + .25) + n * .45, c - t * (w / 2 + .25) + n * .45], z + .65, z + 1.6, roofc, k=.5, kz=.4, orb=False)


def wall(name, a, b, a0, a1, b0, b1, color):
    A0, A1, B0, B1 = [*a, a0], [*a, a1], [*b, b0], [*b, b1]
    add(name, [[A0, B0, B1], [A0, B1, A1]], color)
    WALLS.append((name, np.array(a), np.array(b), a0, a1, b0, b1))


def base_of(p, n):
    """The foot of a wall: 1 m below the rock or the terrain at the wall and just outside it."""
    return min(float(SUPPORT(*(p + n * d))) for d in (-.5, 0., .8, 1.6)) - 2.


FEET = {}


def block(name):
    color = WALL[plan.BLOCKS[name][0]]
    roof(name)
    z = roof_z(name)
    foot = unary_union([Polygon(q) for q in plan.BLOCKS[name][1].values()]).buffer(-.3, join_style="mitre")
    foot = foot.difference(WELL) if name == "middle" else foot.difference(COURT).difference(WELL)
    for g in getattr(foot, "geoms", [foot]):
        if g.area < 2:
            continue
        g = shapely.geometry.polygon.orient(g.simplify(.15))
        FEET.setdefault(name, []).append(g)
        for ring in [g.exterior, *g.interiors]:
            p = np.array(ring.segmentize(.9).coords)
            for a, b in zip(p, p[1:]):
                d = (b - a) / np.linalg.norm(b - a)
                n = np.array([d[1], -d[0]])
                za, zb = z(a) - .12, z(b) - .12
                fa, fb = base_of(a, n), base_of(b, n)
                wall(name, a, b, min(fa, za - .4), za, min(fb, zb - .4), zb, color)


def cast(p, n, z, name=None):
    """The first wall that a ray from p (moving against n) meets at height z: (distance, point, normal, block)."""
    best = None
    d = -np.asarray(n, float)
    for nm, a, b, a0, a1, b0, b1 in WALLS:
        e = b - a
        den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-9:
            continue
        s = ((a[0] - p[0]) * e[1] - (a[1] - p[1]) * e[0]) / den
        u = ((a[0] - p[0]) * d[1] - (a[1] - p[1]) * d[0]) / den
        if s > 0 and 0 <= u <= 1 and a0 + u * (b0 - a0) <= z <= a1 + u * (b1 - a1) and (best is None or s < best[0]):
            q = p + d * s
            m = np.array([e[1], -e[0]]) / np.linalg.norm(e)
            if m @ np.asarray(n) < 0:
                m = -m
            best = (s, q, m, nm)
    return best


def openings():
    missed = 0
    for key, (p0, p1, ztop) in windows.ELEVATIONS.items():
        p0, p1 = np.array(p0), np.array(p1)
        u = (p1 - p0) / np.linalg.norm(p1 - p0)
        n = np.array([u[1], -u[0]])
        for px, py, pw, ph in windows.WINDOWS[key]:
            w, h = pw / 30, ph / 30
            z1 = ztop - py / 30
            start = p0 + u * ((px + pw / 2) / 30) + n * 30
            hit = cast(start, n, z1 - h / 2)
            if hit is None:
                missed += 1
                continue
            _, q, m, name = hit
            arch = .5 if 1 < w < 1.6 and h > 1.5 or w < 1 and h > 1.2 else 0.
            if w > 3:                                                       # the band of the gate roof: a row of small panes
                for i in range(5):
                    c = q + np.array([-m[1], m[0]]) * (i - 2) * w / 5
                    panel(name, c, m, w / 6.5, z1 - h, z1, DARK, .14)
                continue
            panel(name, q, m, w + .24, z1 - h - .12, z1 + .14, TRIM, .08, arch)
            panel(name, q, m, w, z1 - h, z1, DARK, .12, arch)
            if w > .75:
                panel(name, q, m, .08, z1 - h, z1, TRIM, .15)
                panel(name, q, m, w, z1 - h * .45, z1 - h * .45 + .08, TRIM, .15)
    print("openings without a wall:", missed)


def court_sides():
    """The sides of the inner court: white walls on the outline of the court, arches below, a timber gallery above, a lean-to roof."""
    P = np.array(plan.COURT, float)
    for k, (a0, b0) in enumerate(zip(P, np.roll(P, -1, 0))):
        eave = plan.COURT_EAVES[k]
        L = np.linalg.norm(b0 - a0)
        t = (b0 - a0) / L
        n = np.array([-t[1], t[0]])
        if not COURT.contains(Point((a0 + b0) / 2 + n * .5)):
            n = -n
        bays = max(1, int(round(L / 3.2)))
        for i in range(bays):
            a, b = a0 + (b0 - a0) * i / bays, a0 + (b0 - a0) * (i + 1) / bays
            mid, w = (a + b) / 2, L / bays
            wall("court", a, b, base_of(a, -n), eave, base_of(b, -n), eave, WHITE)
            if k == len(P) - 1:                                   # the west side is a plain white house, not a gallery
                continue
            sill = 3.3
            panel("court", mid, n, w * .72, 0, sill - .7, DARK, .05, .5)
            panel("court", mid, n, w, sill - .15, sill + .15, TIMBER, .09)
            top = min(eave, 6.8)
            panel("court", mid, n, w, top - .3, top - .05, TIMBER, .09)
            panel("court", mid, n, w, sill + 1.0, sill + 1.14, TIMBER, .11)
            panel("court", mid, n, w * .82, sill + 1.14, top - .3, DARK, .05)
            for p in (a, mid, b):
                panel("court", p, n, .18, sill, top - .05, TIMBER, .12)
            for c, d in ((a, mid), (b, mid)):
                u = c + (d - c) * .1
                q = [[*(u + n * .1), sill + .15], [*(u + (d - c) * .09 + n * .1), sill + .15], [*(d + n * .1), sill + 1.0], [*(d - (d - c) * .09 + n * .1), sill + 1.0]]
                add("court", [[q[0], q[1], q[2]], [q[0], q[2], q[3]]], TIMBER)
            if eave > 10:                                         # the high side: a loggia of round arches and a second gallery
                panel("court", mid, n, w * .7, 7.8, 10.2, DARK, .06, .5, 7)
                panel("court", mid, n, w, 7.6, 7.8, TRIM, .09)
                panel("court", mid, n, w, 11.2, 11.4, TIMBER, .09)
                panel("court", mid, n, w * .8, 11.6, 12.8, DARK, .06)
                for s in (-.4, -.13, .13, .4):
                    panel("court", mid + t * s * w, n, .14, 11.4, 13.1, TIMBER, .1)
        if k == len(P) - 1:
            continue
        # the roof over the gallery: it hangs 0.7 m into the court
        q = [a0 + n * .7, b0 + n * .7, b0 - n * .9, a0 - n * .9]
        f = [[*q[0], eave - .15], [*q[1], eave - .15], [*q[2], eave + 1.0], [*q[3], eave + 1.0]]
        f = np.array(f)
        if np.cross(f[1] - f[0], f[2] - f[0])[2] < 0:
            f = f[[1, 0, 3, 2]]
        add("court", [f[[0, 1, 2]], f[[0, 2, 3]]], kit.TILE)
        add("court", [f[[2, 1, 0]] - [0, 0, .12], f[[3, 2, 0]] - [0, 0, .12]], TIMBER)


def west_house():
    """The white house under the round tower, read on photo ph9: two round-arched windows and a small gabled bay at the eave."""
    a, b = np.array(plan.COURT[-1], float), np.array(plan.COURT[0], float)
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([t[1], -t[0]])
    if not COURT.contains(Point((a + b) / 2 + n * .5)):
        n = -n
    at_y = lambda y: a + (b - a) * (y - a[1]) / (b[1] - a[1])
    for y in (15.05, 15.95):
        panel("court", at_y(y), n, .72, 4.85, 6.05, TRIM, .06, .5)
        panel("court", at_y(y), n, .52, 4.95, 5.95, DARK, .1, .5)
    c = at_y(16.3)
    box = [c - t * .75 - n * .5, c + t * .75 - n * .5, c + t * .75 + n * .45, c - t * .75 + n * .45]
    prism("court", box, 6.4, 9.3, WHITE)
    panel("court", c + n * .45, n, .7, 7.75, 8.65, DARK, .05)
    kit._bell("court", [c - t * 1.0 - n * .7, c + t * 1.0 - n * .7, c + t * 1.0 + n * .7, c - t * 1.0 + n * .7], 9.25, 10.7, kit.TILE, k=.5, kz=.4, orb=False)


def porch_posts():
    """The two low lean-to roofs in the court stand on timber posts and a back wall."""
    for name in ("east_gallery", "east_gallery_low"):
        for key, q, z in faces_of(name):
            for i, p in enumerate(q):
                inner = p + (q.mean(0) - p) / np.linalg.norm(q.mean(0) - p) * .25
                prism(name, rect(inner, .2, .2, -42), float(SUPPORT(*inner)) - .5, float(zplane(key, *inner)) - .1, TIMBER, top=False)
            for a, c in zip(q, np.roll(q, -1, 0)):
                m = (a + c) / 2
                if not COURT.buffer(-.8).contains(Point(m)):
                    wall_n = q.mean(0) - m
                    wall_n /= np.linalg.norm(wall_n)
                    a2, c2 = a + wall_n * .2, c + wall_n * .2
                    add(name, [[[*a2, -.5], [*c2, -.5], [*c2, float(zplane(key, *c2)) - .15]], [[*a2, -.5], [*c2, float(zplane(key, *c2)) - .15], [*a2, float(zplane(key, *a2)) - .15]]], WHITE)


def court_tree():
    c = np.array((-11.3, 19.3))
    prism("court", ngon(c, .18, 6), 0, 1.6, TIMBER, top=False)
    for (dx, dy, z, r), col in zip(((0, 0, 2.6, 1.5), (.9, -.7, 1.9, 1.1), (-.8, .6, 3.3, 1.0), (.4, .3, 3.9, .8)), ("#56703a", "#4f6834", "#617b40", "#688246")):
        add("court", kit.trimesh.creation.icosphere(1, r).triangles + [*(c + (dx, dy)), z], col)


def merlons(name, a, b, z, n, color=DONJON, w=.95, h=1.0):
    """A parapet with swallow-tail merlons along a -> b (outward normal n)."""
    a, b, n = np.array(a, float), np.array(b, float), np.array(n, float)
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    k = int(round(L / 1.35))
    step = L / k
    for i in range(k):
        c = a + t * step * (i + .5) - n * .25
        q = [c - t * w / 2 - n * .25, c + t * w / 2 - n * .25, c + t * w / 2 + n * .25, c - t * w / 2 + n * .25]
        prism(name, q, z - .05, z + h * .55, color)
        for s in (-1, 1):                                        # the two points of a merlon
            r = [c + t * s * w / 2 - n * .25, c + t * s * w / 2 + n * .25, c + t * s * .08 + n * .25, c + t * s * .08 - n * .25]
            prism(name, r, z + h * .55, z + h * .8, color)
            r = [c + t * s * w / 2 - n * .25, c + t * s * w / 2 + n * .25, c + t * s * .24 + n * .25, c + t * s * .24 - n * .25]
            prism(name, r, z + h * .8, z + h, color)


def frieze(name, a, b, z0, z1, n, k):
    """A cornice, a row of k round arches under it and small corbels."""
    a, b, n = np.array(a, float), np.array(b, float), np.array(n, float)
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    panel(name, (a + b) / 2, n, L, z1 - .22, z1, TRIM, .16)
    step = L / k
    for i in range(k):
        c = a + t * step * (i + .5)
        panel(name, c, n, step * .68, z0 + .25, z1 - .35, "#8f877a", .05, .5)
        panel(name, a + t * step * i, n, .18, z0 + .15, z1 - .75, TRIM, .11)
    panel(name, b, n, .18, z0 + .15, z1 - .75, TRIM, .11)


def crenellated_front(name, a, b, bands, ztop, ret):
    """The high front of a tower above its skillion roof: a wall up to ztop with merlons, friezes on its face."""
    a, b = np.array(a, float), np.array(b, float)
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([-t[1], t[0]])
    if n @ np.array([.65, .75]) < 0:
        n = -n
    z = roof_z(name)
    for p, q in ((a, b),):
        low = min(z(p), z(q)) - 2.
        quad = [p, q, q - n * .55, p - n * .55]
        prism(name, quad, low, ztop, DONJON)
    merlons(name, a, b, ztop, n)
    for p in (a, b):                                                        # short returns down the sides
        q = p - n * ret
        prism(name, [p - t * .25, p + t * .25, q + t * .25, q - t * .25], z(q) - 1.5, ztop - .5, DONJON)
        side = -t if p is a else t
        merlons(name, p - n * .5, q, ztop - .5, side, h=.8)
    for z0, z1, k in bands:
        frieze(name, a + n * .02, b + n * .02, z0, z1, n, k)


def donjon_extra():
    crenellated_front("donjon", (-1.15, 27.45), (5.35, 21.6), [(22., 24., 7), (24.1, 26.2, 7)], 26.8, 1.6)
    c = np.array((1.25, 23.9))
    prism("donjon", rect(c, 1.3, 1.3, -42), 22., 29.4, "#2b2523", top=False)
    kit._bell("donjon", rect(c, 3.3, 3.3, -42), 29.2, 32.1, kit.TILE, k=.45, kz=.3, orb=False)
    kit.spike("donjon", c, 32.1, .9)
    crenellated_front("nw_tower", (-8.15, 30.85), (-3.95, 25.55), [(8.6, 10.6, 6), (10.8, 12.9, 6)], 13.4, 1.4)


def round_parts():
    c = np.array(plan.ROUND_TOWER["c"])
    r = plan.ROUND_TOWER["r_drum"]
    eave, apex = 12.3, float(S["round_apex"])
    prism("round_tower", ngon(c, r, 16, 0), -6., eave, WHITE, top=False)
    prism("round_tower", ngon(c, r + .16, 16, 0), eave - .7, eave - .45, TRIM)
    R = ngon(c, plan.ROUND_TOWER["r_roof"], 16, 0)
    kit._bell("round_tower", R, eave - .2, apex, kit.TILE, k=.72, kz=.22, orb=False)
    m = kit.scale(R, .72)
    for p, q in zip(R, m):
        zq = eave - .2 + .22 * (apex - eave + .2)
        ridge("round_tower", [*p, eave - .2], [*q, zq], kit.TILE2, .07)
        ridge("round_tower", [*q, zq], [*c, apex], kit.TILE2, .06)
    kit.spike("round_tower", c, apex, 1.3)
    for az in (108, 200, 290):
        nn = np.array([np.sin(np.radians(az)), np.cos(np.radians(az))])
        panel("round_tower", c + nn * r, nn, .55, 10.2, 11.1, DARK, .05, .5)
    for d, h, (name, eave, sides) in zip(plan.TURRETS, S["turrets"], (("gatehouse", 6.4, 10), ("central", 11.3, 10))):
        c = np.array(d["c"])
        r = d["r"]
        apex = 11.7 if name == "gatehouse" else float(h)
        foot = -9. if name == "gatehouse" else float(SUPPORT(*c)) - 2.
        prism(name, ngon(c, r, sides), foot, eave, WHITE, top=False)
        prism(name, ngon(c, r + .12, sides), eave - .35, eave - .1, TRIM)
        kit.bellcast(name, ngon(c, r + .3, sides), eave - .1, apex, kit.TILE, k=.6, kz=.28, orb=True)


def bastion():
    name = "bastion"
    P = ccw(plan.BASTION)
    c = np.array(plan.ROUND_TOWER["c"])
    eave, apex = 6.8, 12.2
    inner = Polygon(P).buffer(-.35, join_style="mitre").difference(COURT)
    g = shapely.geometry.polygon.orient(max(getattr(inner, "geoms", [inner]), key=lambda g: g.area))
    FEET[name] = [g]
    p = np.array(g.exterior.segmentize(1.1).coords)
    for a, b in zip(p, p[1:]):
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([d[1], -d[0]])
        wall(name, a, b, base_of(a, n), eave - .05, base_of(b, n), eave - .05, PLASTER)
    E = np.array(Polygon(P).segmentize(1.6).exterior.coords)[:-1]
    A = [*c, apex]
    for i, (a, b) in enumerate(zip(E, np.roll(E, -1, 0))):
        za = zb = eave
        add(name, [[[*a, za], [*b, zb], A]], kit.TILE)
        add(name, [[A, [*b, zb - .14], [*a, za - .14]]], TIMBER)
    for i in (2, 7, 12, 17, 22):
        if i < len(E):
            ridge(name, [*E[i], eave], A, kit.TILE2, .11)
    dormer(name, np.array((-28.6, 19.)), (-1., -.05), 8.1, 2.4, kit.TILE)


def extras():
    for (_, x, y), top in zip(plan.CHIMNEYS, S["chimneys"]):
        p = Point(x, y)
        name = min(FEET, key=lambda k: min(g.distance(p) for g in FEET[k]))
        z = roof_z(name)((x, y)) if name != "bastion" else 8.5
        z1 = max(float(top), z + 1.1)
        prism(name, rect((x, y), .7, .7, -42), z - .8, z1, SHAFT)
        prism(name, rect((x, y), .95, .95, -42), z1, z1 + .14, TRIM)
        kit._bell(name, rect((x, y), .95, .95, -42), z1 + .14, z1 + .7, kit.TILE, orb=False)
    # the balcony of the north-east front
    p0, p1 = np.array((18., 8.)), np.array((2., 27.))
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    n = np.array([u[1], -u[0]])
    hit = cast(p0 + u * 6.55 + n * 30, n, 9.)
    _, q, m, name = hit
    t = np.array([-m[1], m[0]])
    prism(name, [q - t * 2.3, q + t * 2.3, q + t * 2.3 + m * .9, q - t * 2.3 + m * .9], 8.2, 8.45, TRIM)
    prism(name, [q - t * 2.3 + m * .72, q + t * 2.3 + m * .72, q + t * 2.3 + m * .9, q - t * 2.3 + m * .9], 8.45, 9.6, PLASTER)
    for s in (-1.9, -.65, .65, 1.9):
        prism(name, [q + t * (s - .15), q + t * (s + .15), q + t * (s + .15) + m * .7, q + t * (s - .15) + m * .7], 7.5, 8.2, TRIM)
    # the half-timbered storey of the north-east front, and the brackets under the eave
    for i in range(22):
        u0 = 10.4 + i * .36
        hit = cast(p0 + u * u0 + n * 30, n, 12.6)
        if hit is None:
            continue
        _, q, m, name = hit
        t = np.array([-m[1], m[0]])
        panel(name, q, m, .38, 12.0, 12.2, TIMBER, .1)
        panel(name, q, m, .38, 14.1, 14.3, TIMBER, .1)
        if i % 3 == 0:
            panel(name, q, m, .17, 12.0, 14.3, TIMBER, .12)
        else:
            d = .3 if i % 6 < 3 else -.3
            f = [[*(q + t * (-d - .07) + m * .11), 12.2], [*(q + t * (-d + .07) + m * .11), 12.2], [*(q + t * (d + .07) + m * .11), 14.1], [*(q + t * (d - .07) + m * .11), 14.1]]
            add(name, [[f[0], f[1], f[2]], [f[0], f[2], f[3]]], TIMBER)
    for i in range(9):
        hit = cast(p0 + u * (2.7 + i * .9) + n * 30, n, 11.7)
        if hit:
            _, q, m, name = hit
            panel(name, q, m, .2, 11.1, 12.1, TIMBER, .1)
    # the oriel of the south curtain
    p0, p1 = np.array((-26., 12.)), np.array((2., -7.))
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    n = np.array([u[1], -u[0]])
    hit = cast(p0 + u * 2.8 + n * 30, n, 5.)
    if hit:
        _, q, m, name = hit
        t = np.array([-m[1], m[0]])
        box = [q - t * 1.2, q + t * 1.2, q + t * 1.2 + m * .9, q - t * 1.2 + m * .9]
        prism(name, box, 6.2, 8.1, WHITE)
        for s in (-1.15, -.4, .4, 1.15):
            panel(name, q + t * s + m * .9, m, .14, 6.2, 8.1, TIMBER, .02)
        panel(name, q + m * .9, m, 2.4, 6.9, 7.05, TIMBER, .03)
        kit._bell(name, [q - t * 1.45, q + t * 1.45, q + t * 1.45 + m * 1.15, q - t * 1.45 + m * 1.15], 8.1, 9.4, kit.TILE, k=.35, kz=.6, orb=False)
        for s in (-1., 0, 1.):
            prism(name, [q + t * (s - .12), q + t * (s + .12), q + t * (s + .12) + m * .7, q + t * (s - .12) + m * .7], 5.3, 6.2, TIMBER)
    # the two hoods on the south-east face of the great tower, and its cornice
    p0, p1 = np.array((5., -2.)), np.array((18.5, 8.))
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    n = np.array([u[1], -u[0]])
    for up in (6.33, 11.87):
        hit = cast(p0 + u * up + n * 30, n, 14.)
        if hit:
            _, q, m, name = hit
            t = np.array([-m[1], m[0]])
            prism(name, [q - t * .65, q + t * .65, q + t * .65 + m * .55, q - t * .65 + m * .55], 13.6, 15.1, RUSTIC)
            kit._bell(name, [q - t * .8, q + t * .8, q + t * .8 + m * .7, q - t * .8 + m * .7], 15.1, 15.8, kit.TILE, k=.5, kz=.5, orb=False)
            panel(name, q + m * .55, m, .6, 13.7, 14.4, DARK, .03)
    for nm, a, b, a0, a1, b0, b1 in list(WALLS):
        if nm == "east_tower" and a1 > 13.5 > a0:
            e = b - a
            m = np.array([e[1], -e[0]]) / np.linalg.norm(e)
            panel(nm, (a + b) / 2, m, np.linalg.norm(e) + .05, 12.7, 12.95, TRIM, .09)
    # the arched blind wall at the foot of the north curtain
    p0, p1 = np.array((-6., 31.5)), np.array((-26., 23.))
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    n = np.array([u[1], -u[0]])
    hit = cast(p0 + u * 12.3 + n * 30, n, -3.8)
    if hit:
        _, q, m, name = hit
        panel(name, q, m, 5.6, -7.0, -3.4, "#8a5a45", .06, .5, 9)
        panel(name, q, m, 4.9, -7.0, -3.75, ROCKSTONE, .09, .5, 9)


def details():
    """Parts that are not on a flat wall of a block: the round bay of the great tower, openings of the small turret, two dormers."""
    c = np.array((-3.7, 19.75))
    R = ngon(c, 3.0, 16, 0)
    prism("donjon", R, float(min(SUPPORT(*p) for p in R)) - 2, 12.2, PLASTER, top=False)
    prism("donjon", ngon(c, 3.15, 16, 0), 11.6, 11.85, TRIM)
    kit._bell("donjon", ngon(c, 3.35, 16, 0), 12.1, 14.0, kit.TILE, k=.55, kz=.4, orb=False)
    c = np.array((-11.0, 2.75))
    south = np.array((-.56, -.83))
    for du, z0, z1, w in ((-1.0, 2.9, 4.1, .85), (1.3, 2.9, 4.1, .8), (.95, -1.0, .1, .75), (.95, -4.0, -2.9, .7)):
        a = np.arctan2(south[1], south[0]) + np.arcsin(np.clip(du / 2.05, -.95, .95))
        n = np.array([np.cos(a), np.sin(a)])
        panel("gatehouse", c + n * 1.93, n, w + .2, z0 - .1, z1 + .12, TRIM, .14, .5)
        panel("gatehouse", c + n * 1.93, n, w, z0, z1, DARK, .18, .5)
    dormer("gatehouse", np.array((-7.2, -2.9)), (-.43, -.9), 10.1, 4.2, kit.TILE)
    dormer("ne_wing", np.array((13.7, 11.85)), (.764, .645), 13.6, 2.4, kit.TILE)


def courts():
    for poly, z, name, color in ((COURT.buffer(1.2), 0., "court", COBBLE), (WELL, 11.6, "well", "#8a837a")):
        p = np.array(poly.buffer(.35).exterior.segmentize(.5).coords)[:-1]
        prism(name, p, float(min(SUPPORT(*v) for v in p)) - 2., z, color)
    c = np.array((-13.6, 18.9))                                                        # the stone well
    prism("court", ngon(c, 1.0, 10), 0, .9, ROCKSTONE, top=False)
    prism("court", ngon(c, .72, 10), 0, .9, DARK)
    for s in (-.85, .85):
        prism("court", rect(c + [s, 0], .14, .14, 0), 0, 2.4, TIMBER)
    prism("court", rect(c, 2.0, .16, 0), 2.3, 2.45, TIMBER)


def stair():
    """The entrance stair of OSM way 25390332: stone flights to the door between the gate tower and the great tower."""
    name = "stair"
    path = np.array([(27.6, 5.0), (14.9, -9.3), (6., -4.6), (1.9, -1.7)])
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    z_end = -3.0
    z_start = float(terrain(*path[0])) + .15
    pos = lambda d: np.array([np.interp(d, s, path[:, 0]), np.interp(d, s, path[:, 1])])
    zat = lambda d: z_start + (z_end - z_start) * np.clip(d / s[-1], 0, 1)
    n = int(s[-1] / .55)
    for i in range(n):
        d0, d1 = s[-1] * i / n, s[-1] * (i + 1) / n
        a, b = pos(d0), pos(d1)
        t = (b - a) / np.linalg.norm(b - a)
        m = np.array([-t[1], t[0]])
        q = [a + m * .85, a - m * .85, b - m * .85, b + m * .85]
        foot = min(float(terrain(*p)) for p in q) - .4
        z = max(zat(d1), float(terrain(*(a + b) / 2)) + .12)
        prism(name, q, foot, z, "#b4ac9d")
        for side in (-1, 1):
            w = [a + m * side * .85, a + m * side * 1.1, b + m * side * 1.1, b + m * side * .85]
            prism(name, w, foot, z + .45, ROCKSTONE)
    t = np.array((-4.1, 2.9)) / np.linalg.norm((-4.1, 2.9))
    nn = -t
    hit = cast(path[-1] + nn * 6, nn, z_end + 1.2)
    if hit:
        _, q, m, nm = hit
        panel(nm, q, m, 2.3, z_end - .1, z_end + 2.9, TRIM, .09, .5, 8)
        panel(nm, q, m, 1.6, z_end, z_end + 2.5, DOORWOOD, .13, .5, 8)


def entrance_range():
    """The south side of the light well, behind the scaffold of the scan: not seen, so a plain range with rows of windows."""
    name = "entrance_range"
    q = ccw([(-.9, 1.5), (.3, 3.0), (2.1, 1.1), (5.6, -.1), (5.6, -.7), (3.2, -2.4), (.4, -.6)])
    for a, b in zip(q, np.roll(q, -1, 0)):
        d = (b - a) / np.linalg.norm(b - a)
        nn = np.array([d[1], -d[0]])
        wall(name, a, b, base_of(a, nn), 12.4, base_of(b, nn), 12.4, PLASTER)
        if np.linalg.norm(b - a) > 2.5 and nn @ [-.3, -1] > 0:
            for z in (2.2, 6.0, 9.4):
                for s in (.3, .7):
                    c = a + (b - a) * s
                    panel(name, c, nn, 1.0, z - .12, z + 1.42, TRIM, .08)
                    panel(name, c, nn, .76, z, z + 1.3, DARK, .12)
    r = q.mean(0)
    for a, b in zip(kit.grow(q, .35), np.roll(kit.grow(q, .35), -1, 0)):
        add(name, [[[*a, 12.4], [*b, 12.4], [*r, 13.6]]], kit.TILE)


def tea_house():
    """The log house with a shingle roof in the park below the castle (OSM way 890867959)."""
    p = np.array(OSM["way/890867959"]["geom"][0]["pts"])
    q = kit.quadify(p)
    zf = float(min(terrain(*v) for v in q)) - .3
    zg = float(max(terrain(*v) for v in q)) + .5
    prism("village", q, zf, zg, ROCKSTONE, top=False)
    kit.house("village", p, zg + 2.9, zg + 7.0, LOG, SHINGLE, over=.9, hipk=.5, win=True, chim=1, zf=zg, seed=4)


def rock():
    T, cls = S["rock"].astype(float), S["rock_class"]
    for i, c in enumerate(ROCKC):
        if (cls == i).any():
            add("surface", T[cls == i], c)


def build():
    for name in plan.BLOCKS:
        if name == "gate_cottage":
            continue
        block(name)
    bastion()
    round_parts()
    entrance_range()
    # the little house at the gate: its gable faces south
    q = ccw([(-18.7, 4.4), (-13.9, 1.2), (-12.1, 4.0), (-16.9, 7.2)])
    kit.house("gate_cottage", q, -4.3, -2.2, WHITE, kit.TILE, over=.3, win=False, chim=0, zf=min(float(terrain(*v)) for v in q) - .5, gablewin=False)
    FEET["gate_cottage"] = [Polygon(q)]
    for a, c in zip(q, np.roll(q, -1, 0)):
        WALLS.append(("gate_cottage", np.array(a), np.array(c), -12., -2.6, -12., -2.6))
    court_sides()
    openings()
    court_tree()
    porch_posts()
    west_house()
    details()
    donjon_extra()
    extras()
    courts()
    stair()
    tea_house()
    rock()
    return kit.parts


# ---- the surroundings
def polys(w):
    return [Polygon(g["pts"], g["holes"]).buffer(0) for g in w["geom"] if g["area"]]


def surroundings():
    wood = unary_union([g for w in OSM.values() if w["tags"].get("landuse") == "forest" or w["tags"].get("natural") == "wood" for g in polys(w)])
    water = unary_union([g for w in OSM.values() if w["tags"].get("natural") == "water" for g in polys(w)])
    park = unary_union(polys(OSM["relation/2438293"]))
    roads = []
    for w in OSM.values():
        t = w["tags"]
        for g in w["geom"]:
            if len(g["pts"]) < 2:
                continue
            if "highway" in t and t.get("highway") != "steps":
                wide = 3.2 if t["highway"] == "trunk" else 2.2 if t["highway"] in ("residential", "service", "unclassified") else 1.0
                roads.append((wide, LineString(g["pts"]), "#8f8a84" if wide > 2 else "#cdbf9b"))
            elif "waterway" in t:
                roads.append((1.2 if t["waterway"] == "stream" else 3., LineString(g["pts"]), WATER))
    near_castle = BLOCKFEET.buffer(2)
    # one mesh with no cracks: points 2.5 m apart near the castle, then wider
    rs = np.random.default_rng(1)
    pts = []
    for step, lo, hi in ((2.5, 0, 72), (7., 72, 200), (20., 200, 560), (70., 560, 1500)):
        v = np.arange(-hi, hi + .1, step)
        X, Y = np.meshgrid(v, v)
        m = np.maximum(np.abs(X), np.abs(Y))
        k = (m > lo - .1 if lo else m >= 0) & (m <= hi)
        pts.append(np.c_[X[k], Y[k]] + rs.uniform(-.2 * step, .2 * step, (k.sum(), 2)) * (m[k] < hi - step)[:, None])
    P = np.concatenate(pts)
    P = P[np.unique(np.round(P / 1.2), axis=0, return_index=True)[1]]
    tri = Delaunay(P).simplices
    Z = terrain(*P.T)
    wet = shapely.contains_xy(water, *P.T)
    Z = np.where(wet, Z - .6, Z)
    T = np.c_[P, Z][tri]
    M = T.mean(1)
    a = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    T[a[:, 2] < 0] = T[a[:, 2] < 0][:, ::-1]
    mp = shapely.points(M[:, :2])
    is_wood = shapely.contains(wood, mp)
    is_park = shapely.contains(park, mp) & ~is_wood
    add("landscape", T[is_wood], "#56693a")
    add("landscape", T[is_park], "#87984f")
    add("landscape", T[~is_wood & ~is_park], "#7d8c52")
    for g in getattr(water, "geoms", [water]):
        g = g.intersection(Point(0, 0).buffer(500))
        for gg in getattr(g, "geoms", [g]):
            if gg.is_empty or gg.area < 20:
                continue
            c = np.array(gg.exterior.coords)
            level = float(np.percentile(terrain(*c.T), 30)) - .15
            for t in shapely.constrained_delaunay_triangles(gg.simplify(1)).geoms:
                q = np.array(t.exterior.coords)[:3]
                if not t.exterior.is_ccw:
                    q = q[::-1]
                add("landscape", [np.c_[q, np.full(3, level)]], WATER)
    for wide, line, color in roads:
        line = line.intersection(Point(0, 0).buffer(520)).difference(near_castle)
        for s in getattr(line, "geoms", [line]):
            if s.is_empty or s.length < 3:
                continue
            c = np.array(s.segmentize(3 if s.distance(Point(0, 0)) < 150 else 8).coords)
            e = np.gradient(c, axis=0)
            e /= np.maximum(np.linalg.norm(e, axis=1), 1e-6)[:, None]
            nn = np.c_[-e[:, 1], e[:, 0]]
            u, v = c + nn * wide, c - nn * wide
            zc = terrain(*c.T)
            U, V = np.c_[u, np.maximum(terrain(*u.T), zc) + .3], np.c_[v, np.maximum(terrain(*v.T), zc) + .3]
            add("roads", [x for i in range(len(c) - 1) for x in ([V[i], V[i + 1], U[i + 1]], [V[i], U[i + 1], U[i]])], color)
    # houses: OSM outlines; no heights in the data, so one or two storeys by the area
    H = []
    n = 0
    for k, w in sorted(OSM.items()):
        if "building" not in w["tags"] or k in ("relation/3300200", "way/890867959") or not w["geom"][0]["area"]:
            continue
        g = polys(w)[0]
        if g.area < 30 or g.distance(Point(0, 0)) > 430 or BLOCKFEET.buffer(3).intersects(g):
            continue
        q = kit.ccw(np.array(g.minimum_rotated_rectangle.exterior.coords)[:4])
        if np.linalg.norm(q[1] - q[0]) < np.linalg.norm(q[2] - q[1]):
            q = np.roll(q, -1, 0)
        z = float(terrain(*q.T).min())
        eave = z + (3.2 if g.area < 140 else 5.6)
        col = ["#e3cfa6", "#e9dfcb", "#d9b98c", "#efeae0"][n % 4]
        n += 1
        H.append(g.buffer(2.5))
        if g.distance(Point(0, 0)) < 130:
            kit.house("village", q, eave, eave + 2.6, col, kit.TILE, win=True, storeys=2 if g.area >= 140 else 1, zf=z, seed=n)
            continue
        u = (q[1] - q[0]) / np.linalg.norm(q[1] - q[0]) * .3
        v = (q[2] - q[1]) / np.linalg.norm(q[2] - q[1]) * .3
        h = eave + min(.3 * np.linalg.norm(q[2] - q[1]), 3.)
        r0, r1 = (q[0] + q[3]) / 2, (q[1] + q[2]) / 2
        Q = [q[0] - u - v, q[1] + u - v, q[2] + u + v, q[3] - u + v]
        prism("village", q, z - 1., eave, col, top=False)
        add("village", [[[*q[1], eave], [*q[2], eave], [*r1, h]], [[*q[3], eave], [*q[0], eave], [*r0, h]]], col)
        add("village", [[[*Q[0], eave], [*Q[1], eave], [*r1, h]], [[*Q[0], eave], [*r1, h], [*r0, h]], [[*Q[2], eave], [*Q[3], eave], [*r0, h]], [[*Q[2], eave], [*r0, h], [*r1, h]]], kit.TILE)
    # trees: the woods, then single trees of the park (their places are not from data)
    lines = unary_union([l.buffer(w + 1) for w, l, _ in roads])
    no = unary_union([BLOCKFEET.buffer(7), lines, water.buffer(3), *H, Polygon([(-5, 25), (45, 25), (45, 75), (-5, 75)])])
    out = []
    rs = np.random.default_rng(7)
    for r0, r1, count in ((0, 130, 900), (130, 450, 2300), (450, 1400, 2300)):
        X, Y = rs.uniform(-r1, r1, 60000), rs.uniform(-r1, r1, 60000)
        d = np.hypot(X, Y)
        k = shapely.contains_xy(wood, X, Y) & ~shapely.contains_xy(no, X, Y) & (d >= r0) & (d < r1)
        out += [(x, y, rs.uniform(9, 15), int(rs.random() < .35)) for x, y in zip(X[k][:count], Y[k][:count])]
    X, Y = rs.uniform(-60, 140, 6000), rs.uniform(-40, 180, 6000)
    k = shapely.contains_xy(park, X, Y) & ~shapely.contains_xy(no, X, Y) & (terrain(X, Y) < -12)
    out += [(x, y, rs.uniform(7, 13), 0) for x, y in zip(X[k][:110], Y[k][:110])]
    z = terrain(np.array([t[0] for t in out]), np.array([t[1] for t in out]))
    os.makedirs(HERE + "/site", exist_ok=True)
    json.dump([[round(float(x), 1), round(float(y), 1), round(float(c) - .3, 1), round(float(h), 1), k] for (x, y, h, k), c in zip(out, z)], open(HERE + "/site/trees.json", "w"), separators=(",", ":"))
    print("houses", n, "trees", len(out))


def for_town(path):
    """The model for a town or area scene: the castle and its rock, the outline of the site, and a relief that stays under it (docs/specs/mesh-landmarks.md).
    No surroundings. The relief is for terrain cells of 20 m: the lowest ground of the model within 14 m, less 0.4 m, up to 20 m from the site."""
    sys.path.insert(0, HERE + "/../../pipeline")
    from pipeline.meshes import write_mesh
    rk = unary_union([Polygon(t[:, :2]) for t in S["rock"].astype(float) if Polygon(t[:, :2]).area > .05])
    site = unary_union([BLOCKFEET.buffer(2), rk.buffer(1)]).buffer(2).buffer(-2)
    site = max(getattr(site, "geoms", [site]), key=lambda g: g.area)
    site = Polygon(site.exterior).simplify(.5)
    s = 2.5
    x0, y0, x1, y1 = site.buffer(30).bounds
    X, Y = np.meshgrid(np.arange(x0, x1, s), np.arange(y0, y1, s))
    n = int(np.ceil(14 / s))
    disc = np.hypot(*np.mgrid[-n:n + 1, -n:n + 1]) <= 14 / s
    low = minimum_filter(terrain(X.ravel(), Y.ravel()).reshape(X.shape), footprint=disc, mode="nearest") - .4
    write_mesh(path, {k: v for k, v in kit.parts.items() if k != "village"}, np.array(site.exterior.coords)[:-1], (x0, y0, s, np.where(shapely.distance(site, shapely.points(X, Y)) < 20, low, np.nan)))


if __name__ == "__main__":
    build()
    if "--town" in sys.argv:      # brief 134: python build.py --town <out.npz>
        for_town(sys.argv[sys.argv.index("--town") + 1])
        sys.exit(print(sum(len(t) for k, p in kit.parts.items() if k != "village" for t, _ in p), "triangles for the town"))
    surroundings()
    kit.ground = SUPPORT
    kit.export(HERE + "/site/castelul-bran.glb")
    print("monument triangles:", sum(len(t) for k, p in kit.parts.items() if k not in ("landscape", "roads", "village", "surface") for t, _ in p),
          "rock:", sum(len(t) for t, _ in kit.parts["surface"]))
    if "--proof" in sys.argv:
        kit.parts["round_tower"] = [(t + [0, 0, 20], c) for t, c in kit.parts["round_tower"]]
    kit.parts.pop("surface")
    print("in the air:", kit.floating() or "nothing")
