"""The fortified church and the clock tower of Saschiz as a ready mesh of the town `saschiz` (docs/specs/mesh-landmarks.md):
town.py -> towns/saschiz/overrides/.

Plan: the OSM outlines of the church (way/551425324), the tower (way/551425325) and two walls (ODbL). Heights, colours and details:
estimated from Wikimedia Commons photos (for measuring only). No published measure is used.
Model metres: x east, y north of the centroid of the church outline, z above the ground at the church."""
import os, sys, numpy as np, shapely
from shapely.geometry import Polygon, LineString
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "monument_kit"), os.path.join(HERE, "..", "..", "pipeline")]
import kit
from kit import add, prism, loft, at, ccw, grow, scale, ngon, rect, panel, edges, spike, ridge, cap
from pipeline.meshes import write_mesh
from pipeline.terrain import load_terrain, Terrain

S = "/Volumes/geana/NAS-devbox/3d-cities/sources/"
CENTRE = (24.96122, 46.19455)                  # towns/saschiz/town.yaml
EAST, NORTH = 497044.35, 521600.92             # centroid of the church outline, EPSG:3844
OUT = os.path.join(HERE, "../../towns/saschiz/overrides")
PLASTER, STONE, PALE, TILE, TILE2, BROWN, GREEN, METAL, WOOD, DARK = "#d9ccb0", "#b0a188", "#cfc3a8", "#a9563c", "#b8654a", "#6a4a34", "#6e8a5e", "#aab0b6", "#4a3a2f", "#2f2a28"

NAVE = [(-16.77, 12.48), (-21.45, -0.98), (12.92, -12.71), (17.47, -10.06), (18.73, -5.21), (15.44, 0.73), (7.91, 3.87)]
ANNEX = [(7.91, 3.87), (15.44, 0.73), (17.01, 7.46), (9.64, 9.96)]
TOWER = [(16.69, 32.74), (9.96, 23.21), (18.35, 17.32), (25.08, 26.85)]
WALLS = [[(-37.81, 8.64), (-36.91, 18.54), (-28.8, 32.36), (-19.97, 42.06), (-8.97, 44.03), (7.06, 38.81), (16.69, 32.74)], [(20.0, -18.43), (18.82, -21.55), (-17.29, -11.29)]]


def quad(name, a, b, c, d, color):
    add(name, [[a, b, c], [a, c, d]], color)


def church(base):
    N = "church"; E, R = 14.5, 24.5
    q = ccw(NAVE); prism(N, q, base, E, PLASTER, top=False); prism(N, grow(q, .25), base, 1.0, STONE); prism(N, grow(q, .3), E - .25, E, PALE)
    # the steep roof over the nave: each edge of the eave goes to the nearest point of the ridge
    west, east = (q[np.argsort(q[:, 0])[0]] + np.array([-16.77, 12.48])) / 2, np.array([11.5, -4.4])
    u = (east - west) / np.linalg.norm(east - west); L = np.linalg.norm(east - west)
    on = lambda p: west + u * np.clip((p - west) @ u, 0, L)
    o = grow(q, .5)
    for a, b in zip(o, np.roll(o, -1, 0)):
        A, B = np.r_[a, E - .1], np.r_[b, E - .1]; ra, rb = np.r_[on(a), R], np.r_[on(b), R]
        gable_end = np.linalg.norm(ra - rb) < .3 and (a - west) @ u < 1.0
        if np.linalg.norm(ra - rb) < .3: add(N, [[A, B, ra]], PLASTER if gable_end else TILE2)
        else: quad(N, A, B, rb, ra, TILE)
    ridge(N, np.r_[west, R], np.r_[east, R], TILE2, .2); spike(N, west, R, 1.2); spike(N, east, R, 1.2)
    # buttresses, the arches between them, the small windows of the defence storey
    for a, b, n in edges(q):
        Ln = np.linalg.norm(b - a); t = (b - a) / Ln; m = max(1, int(round(Ln / 5.0)))
        if n[1] > .5 and Ln > 20: m = 4
        for i in range(m + 1):
            c = a + (b - a) * i / m
            kit.prism(N, ccw([c - t * .55 - n * .2, c + t * .55 - n * .2, c + t * .55 + n * 1.0, c - t * .55 + n * 1.0]), base, 11.6, PALE)
        for i in range(m):
            c = a + (b - a) * (i + .5) / m; w = Ln / m - 1.2
            if w > 1.5:
                panel(N, c, n, w, 8.0, 12.1, "#b9a98a", .05, .5, 7)
                panel(N, c, n, min(1.2, w * .4), 3.0, 9.4, DARK, .09, .9)
        for i in range(max(1, int(Ln / 2.4))):
            panel(N, a + (b - a) * (i + .5) / max(1, int(Ln / 2.4)), n, .45, 12.9, 13.6, DARK, .08)
    # the fortified annex north of the choir
    r = ccw(ANNEX); prism(N, r, base, 16.0, PLASTER, top=False); c = r.mean(0); o = grow(r, .5)
    for a, b in zip(o, np.roll(o, -1, 0)): add(N, [[np.r_[a, 15.9], np.r_[b, 15.9], np.r_[c, 22.5]]], TILE)
    add(N, cap(o, 15.9, up=False), WOOD); spike(N, c, 22.5, 1.0)
    for a, b, n in edges(r):
        for f in (.3, .7): panel(N, a + (b - a) * f, n, .45, 14.2, 14.9, DARK, .08)


def onion(name, c, z0, rings, color):
    add(name, loft([at(ngon(c, r), z0 + z) for z, r in rings]), color)


def tower(base):
    T = "clock_tower"; q = ccw(TOWER); c = q.mean(0); E = 26.0
    prism(T, q, base, 19.5, STONE); prism(T, grow(q, .2), base, 1.2, "#8f8371")
    top = grow(q, .45)
    add(T, loft([at(q, 19.0), at(top, 20.0)]), PALE); prism(T, top, 20.0, E, PALE); prism(T, grow(top, .2), E - .3, E, STONE); prism(T, grow(top, .08), 22.9, 23.15, STONE)
    for a, b, n in edges(top):
        for i in range(7): panel(T, a + (b - a) * (i + .8) / 7.6, n, .5, 20.2, 22.8, DARK, .05, .5)
        for f in (.12, .3, .7, .88): panel(T, a + (b - a) * f, n, .35, 23.8, 24.5, DARK, .06)
        m = (a + b) / 2; t = np.array([-n[1], n[0]])
        for r, o, col_ in ((1.15, .07, DARK), (1.0, .1, "#e9e4d6")):
            C = np.r_[m + n * o, 24.4]; d = [C + [*(t * r * np.cos(x)), r * np.sin(x)] for x in np.linspace(0, 2 * np.pi, 17)]; add(T, [[C, d[i], d[i + 1]] for i in range(16)], col_)
        for dx, dz in ((0, .8), (.5, -.1)): add(T, [[np.r_[m + n * .13 - t * .07, 24.4], np.r_[m + n * .13 + t * .07, 24.4], np.r_[m + n * .13 + t * dx, 24.4 + dz]]], DARK)
    for a, b, n in edges(q):
        for f, z in ((.5, 7.0), (.35, 12.0), (.62, 15.5)): panel(T, a + (b - a) * f, n, .35, z, z + 1.2, DARK, .06)
    # the tiled roof with its green pattern, the dormers, the four corner turrets
    eave = grow(top, .5); mid = scale(top, .72); upper = scale(top, .34)
    add(T, loft([at(eave, E), at(mid, 28.4)]), BROWN); add(T, cap(eave, E, up=False), WOOD)
    add(T, loft([at(mid, 28.4), at(grow(mid, .06), 28.75)]), GREEN)
    add(T, loft([at(grow(mid, .06), 28.75), at(upper, 33.2)]), BROWN)
    for i in range(4):
        ridge(T, np.r_[eave[i], E], np.r_[mid[i], 28.4], GREEN, .14); ridge(T, np.r_[mid[i], 28.75], np.r_[upper[i], 33.2], GREEN, .14)
        p = c + (top[i] - c) * .86
        prism(T, rect(p, 1.1, 1.1, np.degrees(np.arctan2(*(q[1] - q[0])[::-1]))), E, 30.4, WOOD)
        add(T, loft([at(ngon(p, .95), 30.4), at(ngon(p, .35), 31.6), at(ngon(p, .02), 33.6)]), METAL); spike(T, p, 33.6, .5)
    for a, b, n in edges(top):
        for f in (.3, .5, .7):
            m = a + (b - a) * f - n * .55
            prism(T, rect(m, .9, .9, np.degrees(np.arctan2(n[1], n[0]))), 26.6, 27.6, WOOD); panel(T, m + n * .47, n, .6, 26.75, 27.45, DARK, .02)
        a1, b1 = (a - c) * .5 + c, (b - a) * .5 * .5 + (a - c) * .5 + c
        add(T, [[np.r_[c + (a - c) * .66 + n * .18, 29.3], np.r_[c + (b - c) * .66 + n * .18, 29.3], np.r_[(c + ((a + b) / 2 - c) * .46) + n * .18, 31.8]]], GREEN)
        add(T, [[np.r_[c + (a - c) * .5 + n * .42, 29.7], np.r_[c + (b - c) * .5 + n * .42, 29.7], np.r_[(c + ((a + b) / 2 - c) * .48) + n * .36, 31.2]]], BROWN)
    lantern = ngon(c, 2.3)
    prism(T, ngon(c, 2.7), 33.0, 33.5, METAL); prism(T, lantern, 33.5, 36.6, WOOD)
    for a, b, n in edges(lantern): panel(T, (a + b) / 2, n, 1.0, 34.0, 36.0, DARK, .05, .5)
    onion(T, c, 36.6, [(0, 2.8), (1.0, 1.55), (1.5, 1.35), (2.1, 1.95), (3.0, 2.0), (3.9, 1.4), (4.8, .65), (7.5, .35), (11.5, .03)], METAL)
    add(T, cap(ngon(c, 2.8), 36.6, up=False), METAL); spike(T, c, 47.9, 2.0)


def walls(ground):
    for line in WALLS:
        p, = kit.dense(line, step=2.0)
        for a, b in zip(p, p[1:]):
            d = (b - a) / np.linalg.norm(b - a); n = np.array([d[1], -d[0]]) * .3; za, zb = ground(*a), ground(*b)
            for s in (1, -1):
                f = [np.r_[a + n * s, za - .8], np.r_[b + n * s, zb - .8], np.r_[b + n * s, zb + 1.7], np.r_[a + n * s, za + 1.7]]
                quad("yard_wall", *(f if s > 0 else f[::-1]), STONE)
            quad("yard_wall", np.r_[a + n * 1.3, za + 1.7], np.r_[b + n * 1.3, zb + 1.7], np.r_[b - n * 1.3, zb + 1.85], np.r_[a - n * 1.3, za + 1.85], BROWN)
        q, = kit.dense(line, step=3.6)
        for a in q:
            z = ground(*a); prism("yard_wall", rect(a, .8, .8, 0), z - .8, z + 2.7, "#e8e3d6"); prism("yard_wall", rect(a, 1.0, 1.0, 0), z + 2.7, z + 2.9, TILE)


def main():
    from pyproj import Transformer
    e0, n0 = Transformer.from_crs(4326, 3844, always_xy=True).transform(*CENTRE)
    t = Terrain(770., 10., load_terrain("gedtm30", S + "gedtm30_saschiz_window.tif", S + "Copernicus_DSM_COG_10_N46_00_E024_00_DEM.tif", e0, n0, 770., 10.), 0.)
    height = lambda x, y: t.height(np.asarray(x, float) + EAST - e0, np.asarray(y, float) + NORTH - n0)
    site = shapely.union_all([Polygon(NAVE), Polygon(ANNEX), Polygon(TOWER)]).convex_hull.buffer(3.0).simplify(.5)
    pts = np.array(site.exterior.segmentize(2.0).coords); h = height(*pts.T); elev = round(float(np.median(h)), 2)
    print("terrain round the site (min, median, max):", round(float(h.min()), 2), elev, round(float(h.max()), 2))
    ground = lambda x, y: float(height(x, y)) - elev
    base = float(h.min()) - elev - .8
    church(base); tower(base); walls(ground)
    write_mesh(os.path.join(OUT, "biserica-saschiz.npz"), kit.parts, np.array(site.exterior.coords)[:-1])
    open(os.path.join(OUT, "meshes.yaml"), "w").write(f"""# Ready meshes of this town (docs/specs/mesh-landmarks.md). Written by: python experiments/saschiz/town.py
biserica-saschiz:
  name: Biserica fortificată din Saschiz și Turnul cu Ceas
  mesh: biserica-saschiz.npz
  osm: way/551425324
  replaces: [way/551425325]
  east: {EAST}             # EPSG:3844 of the centroid of the church outline
  north: {NORTH}
  elevation_m: {elev}       # height above sea level of z = 0: the median of the town terrain round the site
  height_m: 50             # the finial of the clock tower (estimated from photos)
  eave_m: 26
""")
    print(sum(len(t) for v in kit.parts.values() for t, _ in v), "triangles")


if __name__ == "__main__":
    main()
