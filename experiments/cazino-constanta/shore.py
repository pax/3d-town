"""Surroundings of the casino: square, sea wall, rocks, breakwater, sea, streets and neighbour houses. Site axes: metres from O of build.py, z = 0 the square.
Map: OSM (osm.json, around.json); terrain: the nodes of the town scene (terrain.npz); house heights: town release. The edge of the terrace is measured on v04 and v10 and on the orthophoto (+-1.5 m)."""
import json, os, numpy as np, shapely
from shapely import Polygon, LineString, Point
from shapely.ops import unary_union
HERE = os.path.dirname(os.path.abspath(__file__)); O = np.array([410., -386.]); DATUM, SEA = -11.4, -5.6; A = json.load(open(HERE + "/around.json")); W = json.load(open(HERE + "/osm.json"))["ways"]; T = np.load(HERE + "/terrain.npz"); L = lambda p: np.array(p, float)[:, :2] - O
c = max(A["coast"], key=lambda c: sum(200 < p[0] < 700 and p[1] < -60 for p in c)); c = [p for p in c if p[1] < 60 or p[0] > 400]; i = next(k for k, p in enumerate(c) if abs(p[0] - 348) < 1.5); j = next(k for k, p in enumerate(c) if abs(p[0] - 580) < 1.5)
EDGE = [(352, -393), (366, -392.5), (374, -395), (380.5, -402), (385.5, -410), (389.5, -417), (395.5, -421.3), (404, -421.5), (414, -419), (427, -411.5), (441, -402.5), (449.5, -395.5), (452, -388.5), (450, -376), (446, -361), (447, -347), (470, -322)]
COAST = [tuple(p) for p in c[:i]] + EDGE + [tuple(p) for p in c[j:]]
ang = [p for p in COAST if p[0] > 140]; LAND = Polygon(L([*ang, (max(ang[-1][0], 560), 380), (-700, 380), (-900, ang[0][1] + 330)])).buffer(0); LAND = max(getattr(LAND, "geoms", [LAND]), key=lambda g: g.area)
DECK = Polygon(L([(356, -392.6), *EDGE[1:14], (440, -352), (412, -355), (374, -377), (352, -383)]))
TURN = np.array([[np.cos(np.radians(31.5)), np.sin(np.radians(31.5))], [-np.sin(np.radians(31.5)), np.cos(np.radians(31.5))]])       # rows: the axes of the building frame in site axes
STAIRS = [((-24.2, -9.3), (-33.6, -8.0)), ((36.6, 5.1), (29.6, 5.1))]      # top edges of the two stairs to the sea terrace, building frame (v10, v21)
UP = Polygon(np.array([(-24.2, -9.3), (-45, -6.4), (-45, -60), (60, -60), (60, 5.1), (29.6, 5.1), (0, 0)]) @ TURN).intersection(DECK).intersection(LAND)      # the sea terrace: 0.2 m above the square, 0.7 m above the pavement at the pavilion (M, solved feet)
UP = max(getattr(UP, "geoms", [UP]), key=lambda g: g.area)


def town(x, y):
    x, y = np.asarray(x, float) + O[0], np.asarray(y, float) + O[1]; h = T["h"]; g = np.clip((x - T["x0"]) / T["cell"], 0, h.shape[1] - 1.001), np.clip((y - T["y0"]) / T["cell"], 0, h.shape[0] - 1.001); i, j = np.floor(g[0]).astype(int), np.floor(g[1]).astype(int); u, v = g[0] - i, g[1] - j
    return h[j, i] * (1 - u) * (1 - v) + h[j, i + 1] * u * (1 - v) + h[j + 1, i] * (1 - u) * v + h[j + 1, i + 1] * u * v - DATUM


def ground(x, y, up=None):
    """Height of the ground. up: None = the terrace where it is, False = the pavement below it, True = the terrace."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); s = x.shape; x, y = x.ravel(), y.ravel(); q = shapely.points(x, y); sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)); f = sm(shapely.distance(DECK, q) / 22); a = np.c_[x, y] @ TURN[0]
    z = np.maximum(town(x, y), -.8) * f - (.5 * sm((-15 - a) / 8) + .4 * sm((a - 21) / 8)) * (1 - f); z = np.where(shapely.distance(UP, q) <= .05 if up is None else up, .2, z).reshape(s); return z if s else float(z)


def draped(kit, N, poly, step, lift, color, up=False):
    poly = poly.intersection(LAND)
    if poly.is_empty: return
    x0, y0, x1, y1 = poly.bounds; t = []
    for a in np.arange(np.floor(x0 / step) * step, x1, step):
        for b in np.arange(np.floor(y0 / step) * step, y1, step):
            g = poly.intersection(shapely.box(a, b, a + step, b + step))
            for q in getattr(g, "geoms", [g]):
                if q.geom_type != "Polygon" or q.area < 1e-3: continue
                for k in shapely.constrained_delaunay_triangles(q).geoms: c = np.array(k.exterior.coords)[:3]; t.append(c if k.exterior.is_ccw else c[::-1])
    if t: t = np.array(t); z = ground(t[..., 0], t[..., 1], up) + lift; kit.add(N, np.dstack([t, z]), color)


def surroundings(kit, trees):
    rs = np.random.default_rng(4); near = Point(0, 0).buffer(150); kit.KIND.setdefault("#c9c0ae", 0)
    ways = lambda k: [v for v in W.values() if k in v["tags"]]; roads = unary_union([LineString(L(g["pts"])).buffer(3.6 if v["tags"]["highway"] in ("tertiary", "residential", "unclassified", "tertiary_link") else 1.5) for v in ways("highway") for g in v["geom"] if not g["area"] and len(g["pts"]) > 1 and v["tags"]["highway"] not in ("steps", "service")]); parks = unary_union([Polygon(L(p)).buffer(0) for p in A["parks"]])
    prom = LineString(L(EDGE[:1] + [(352, -393), (300, -405), (220, -428)])).buffer(14).union(DECK).union(LineString(L([(446, -360), (470, -325), (580, -216)])).buffer(12)); ins = LAND.buffer(-.01); green = parks.difference(prom).difference(roads)
    base = ins.difference(prom)
    for z, st in ((near, 6.), (Point(0, 0).buffer(420).difference(near), 14.), (LAND.envelope.buffer(9).difference(Point(0, 0).buffer(420)), 60.)):
        draped(kit, "landscape", base.intersection(z).difference(green), st, 0, "#b9b39f"); draped(kit, "landscape", green.intersection(base).intersection(z), st, 0, "#74884f")
    draped(kit, "roads", prom.difference(UP), 6., .0, "#cfc6b5"); draped(kit, "roads", UP.intersection(LAND), 8., 0., "#d6cebe", True); draped(kit, "roads", roads.intersection(Point(0, 0).buffer(400)).difference(prom), 14., .12, "#aaa495")
    kit.prism("ctx_steps", kit.ccw(np.array(UP.exterior.coords)), -1.2, .2, "#c4b9a4", top=False)      # the edge of the terrace
    for a, b in STAIRS:
        a, b = np.array(a), np.array(b); e = (b - a) / np.linalg.norm(b - a); m = np.array([-e[1], e[0]]); m = m if m[1] > 0 else -m
        for k in range(4): kit.prism("ctx_steps", kit.ccw(np.array([a - m * .3, b - m * .3, b + m * (.05 + .36 * k), a + m * (.05 + .36 * k)]) @ TURN), -1., .205 - .17 * k, "#cfc6b5")
    N = "ctx_sea_wall"; p = np.array(LineString(L([q for q in COAST if q[0] > 140])).segmentize(4.).coords); zt = ground(*p.T); a = np.c_[p, zt + .02]; b = np.c_[p, np.full(len(p), SEA - 1.5)]; kit.add(N, [k for i in range(len(p) - 1) for k in ([b[i], b[i + 1], a[i + 1]], [b[i], a[i + 1], a[i]])], "#b3a78f")
    w = np.array(LineString(L(EDGE)).segmentize(2.4).coords); g = np.gradient(w, axis=0); n = np.c_[-g[:, 1], g[:, 0]] / np.linalg.norm(g, axis=1)[:, None]; w = w + n * .35 * np.sign([(DECK.contains(Point(q + m)) - .5) for q, m in zip(w, n)])[:, None]
    for q, r in zip(w, w[1:]):                                            # white railing of the promenade
        z0, z1 = ground(*q), ground(*r); kit.prism("ctx_railing", kit.ngon(q, .13, 6), z0 - .3, z0 + 1.15, "#f1efe9"); u = (r - q) / np.linalg.norm(r - q); m = np.array([-u[1], u[0]]) * .035
        for h in (.5, 1.0): f = [[*(q - m), z0 + h - .04], [*(q + m), z0 + h - .04], [*(q + m), z0 + h + .04], [*(q - m), z0 + h + .04]]; k = [[*(r - m), z1 + h - .04], [*(r + m), z1 + h - .04], [*(r + m), z1 + h + .04], [*(r - m), z1 + h + .04]]; kit.add("ctx_railing", [t for i in range(4) for t in ([f[i], k[i], k[(i + 1) % 4]], [f[i], k[(i + 1) % 4], f[(i + 1) % 4]])], "#f1efe9")
    bw = [Polygon(L(v["geom"][0]["pts"])) for v in ways("man_made") if v["tags"]["man_made"] == "breakwater"]; rock = LineString(L([q for q in COAST if q[0] > 180])).buffer(13).difference(LAND.buffer(.6))
    def rocks(area, n, top, seed, kind=lambda q: False):
        r = np.random.default_rng(seed); x0, y0, x1, y1 = area.bounds; k = 0
        while k < n:
            q = r.uniform((x0, y0), (x1, y1))
            if not area.contains(Point(q)): continue
            k += 1; z = top(q); s = r.uniform(1.1, 1.7); M = np.linalg.qr(r.normal(0, 1, (3, 3)))[0]; tet = kind(q); col = (["#aaa598", "#bab4a6", "#989388"] if tet else ["#a89c84", "#bdb096", "#958b78"])[k % 3]
            if tet:                                                       # a concrete tetrapod: four blunt legs
                for a in np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]) / 1.732:
                    a = a @ M; u = np.cross(a, [.3, .2, .9]); u /= np.linalg.norm(u); v = np.cross(a, u); ring = lambda d, w: [np.array([*q, z]) + a * d * s + (u * np.cos(t) + v * np.sin(t)) * w * s for t in (0, 2.094, 4.189)]; A0, B0 = ring(-.1, .5), ring(1.05, .27); kit.add("ctx_rocks", kit.loft([A0, B0]) + [B0], col)
            else:                                                         # a boulder
                v = np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]) * r.uniform(.7, 1.3, (6, 1)) * s @ M + [*q, z]; kit.add("ctx_rocks", [[v[a], v[b], v[c]] for a, b, c in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5))] if np.linalg.det(M) > 0 else [[v[b], v[a], v[c]] for a, b, c in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5))], col)
    lim = Point(0, 0).buffer(110); rocks(rock.intersection(lim), 1100, lambda q: SEA + 2.9 - .22 * LAND.distance(Point(q)), 5, lambda q: q[0] > -22 or q[1] < -36); rocks(rock.difference(lim), 900, lambda q: SEA + 1.6 - .13 * LAND.distance(Point(q)), 6)
    for g in bw: rocks(g, 420, lambda q: SEA + min(1.7, .5 * g.exterior.distance(Point(q))), 7, lambda q: True)
    foreshore = Polygon(L([(374, -395), (380.5, -402), (385.5, -410), (389.5, -417), (384, -424), (372, -417), (366, -404)])); kit.add("ctx_shore", kit.cap(foreshore, SEA + 1.6), "#cfc4a8")
    s = 2700.; q = shapely.box(-s, -s, s, s).difference(LAND.buffer(-1)); kit.add("sea", kit.cap(q, SEA), "#2c6a80")
    kit.KIND.setdefault("#d8d0c2", 12); H = A["heights"]; wl = ["#e6dcc6", "#e9e3d6", "#dccbb0", "#d8d0c2", "#e2cfb8"]; k = 0
    for i, v in W.items():
        t = v["tags"]
        if "building" not in t or i == "way/24786437": continue
        for g in v["geom"]:
            if not g["area"]: continue
            p = Polygon(L(g["pts"])).buffer(0); p = max(getattr(p, "geoms", [p]), key=lambda a: a.area)
            if p.area < 20 or p.centroid.distance(Point(0, 0)) > 310: continue
            e, h, shp = H.get(i) or [6., 7.5, "flat"]; aq = i == "way/106434440"; e, h, shp = (5., 5., "flat") if aq else (e, h, shp);      # the aquarium: one storey with a dark flat roof and a pale edge (v10)
            e, h = e or 6., h or 8.; q = kit.ccw(np.array(p.exterior.coords)); z = float(np.min(ground(*q.T))); z1 = float(np.max(ground(*q.T))); e = max(e, z1 - z + 2.5); h = max(h, e); c = wl[k % 5]; k += 1; flat = shp == "flat" or p.area > 900 or h - e < .7
            kit.prism("village", q, z - 1, z + e, c, top=False)
            if p.centroid.distance(Point(0, 0)) < 230:                    # rows of windows, only on the near houses (assumed)
                n = max(1, int(e / 3.1))
                for a, b, m in kit.edges(q):
                    w = int(np.linalg.norm(b - a) / 3.2)
                    for s in range(n):
                        for j in range(w): kit.panel("village", a + (b - a) * (j + .5) / w, m, 1.3, z + s * e / n + 1.0, z + s * e / n + 2.4, "#4a5560", .04)
            if aq: kit.prism("village", kit.ccw(np.array(p.buffer(.2, join_style="mitre").exterior.coords)), z + e - .5, z + e + .2, "#e8e3d2"); kit.add("village", kit.cap(p.buffer(-.8, join_style="mitre"), z + e + .23), "#676c70")
            elif flat: kit.add("village", kit.cap(p, z + e), "#a9a49a")
            else:
                r = p.minimum_rotated_rectangle; k0 = min(2.6, .35 * np.sqrt(r.area)); inn = p.buffer(-min(k0, .3 * np.sqrt(p.area))); kit.add("village", kit.cap(p, z + e), "#a9563c")
                if inn.is_empty or inn.geom_type != "Polygon": continue
                m = kit.ccw(np.array(inn.exterior.coords)); P = np.r_[np.c_[q, np.full(len(q), z + e)], np.c_[m, np.full(len(m), z + h)]]; kit.add("village", kit.cap(inn, z + h), "#a9563c"); lp = p.difference(inn)
                f = np.array([np.array(t.exterior.coords)[:3] if t.exterior.is_ccw else np.array(t.exterior.coords)[:3][::-1] for t in shapely.constrained_delaunay_triangles(lp).geoms]); zz = np.where(shapely.distance(inn, shapely.points(f.reshape(-1, 2))).reshape(-1, 3) < .02, z + h, z + e); kit.add("village", np.dstack([f, zz]), "#a9563c")
    for q in L([(371, -398), (383, -412), (399, -418), (427, -408), (446, -394), (445, -372), (372, -380), (392, -368), (412, -357), (340, -391), (320, -397)]):      # street lamps (v06, v10; places by eye)
        z = ground(*q); kit.prism("ctx_lamps", kit.ngon(q, .11, 6), z - .3, z + 5.2, "#27333c"); kit.prism("ctx_lamps", kit.ngon(q, .28, 6), z - .1, z + .7, "#27333c")
        for s in (-1, 1): kit.prism("ctx_lamps", kit.ngon(q + [s * .7, 0], .22, 6), z + 4.3, z + 4.75, "#e9e4d4"); kit.prism("ctx_lamps", kit.rect(q + [s * .35, 0], .7, .07, 0), z + 5.05, z + 5.13, "#27333c")
    ho = unary_union([Polygon(L(g["pts"])).buffer(2.5) for v in ways("building") for g in v["geom"] if g["area"]]); no = unary_union([ho, roads.buffer(1), DECK.buffer(-1), prom.buffer(-2)]); G = green.difference(no); out = []
    x = rs.uniform(-330, 330, 9000); y = rs.uniform(-330, 330, 9000); ok = shapely.contains_xy(G, x, y); pts = np.c_[x, y][ok]; keep = []
    for q in pts:
        if all(np.hypot(*(q - k)) > 7 for k in keep): keep.append(q)
    for q in keep[:240]: out.append([round(float(q[0]), 1), round(float(q[1]), 1), round(float(ground(*q)), 1), round(float(rs.uniform(6, 11)), 1), 0])
    json.dump(out, open(trees, "w"), separators=(",", ":")); print("houses", k, "trees", len(out))
