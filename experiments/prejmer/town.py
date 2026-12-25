"""The fortified church of Prejmer as a ready mesh of the town `prejmer` (docs/specs/mesh-landmarks.md): town.py -> towns/prejmer/overrides/.

Measures: sections of the scan by the Institutul Național al Patrimoniului (CC BY 4.0, plan.py). Colours, the granary galleries and the
tower stages: two Wikimedia Commons photos (for measuring only). The model is redrawn; no triangle of the scan is in it.
Model metres before the turn: x, y of the scan, z above the ground."""
import os, sys, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "monument_kit"), os.path.join(HERE, "..", "..", "pipeline")]
import kit, plan
from kit import add, prism, loft, at, ccw, grow, ngon, rect, panel, edges, spike, bellcast, ridge, cap
from pipeline.meshes import write_mesh
from pipeline.terrain import load_terrain, Terrain

S = "/Volumes/geana/NAS-devbox/3d-cities/sources/"
CENTRE = (25.77243, 45.72235)                    # towns/prejmer/town.yaml
EAST, NORTH, YAW = 560344.90, 469428.57, -12.6   # the crossing tower: fit of the scan outline to the orthophoto (560342.76, 469428.88), less the shift of the photo to OSM in the build (-2.14, +0.31)
OUT = os.path.join(HERE, "../../towns/prejmer/overrides")
WALL, TILE, TILE2, WOOD, DARK, STONE, FRAME = "#e8e3d6", "#a9563c", "#b8654a", "#4a3a2f", "#2f2a28", "#a89a84", "#cfc6b3"
CROSS = np.array(plan.CROSS)


def quad(name, a, b, c, d, color):
    add(name, [[a, b, c], [a, c, d]], color)


def ray(poly, a):
    """The distance from the centre of the ring to its outline in direction a."""
    hit = LineString([CROSS, CROSS + 200 * np.array([np.cos(a), np.sin(a)])]).intersection(Polygon(poly).exterior)
    return max(np.linalg.norm(np.array(p.coords[0]) - CROSS) for p in getattr(hit, "geoms", [hit]))


def ring():
    """The wall with the granaries: an outer wall, a short roof slope to the ridge, a long lean-to to the courtyard, and the galleries."""
    N = 112; A = np.linspace(0, 2 * np.pi, N + 1)
    ro = np.array([ray(plan.OUTER, a) for a in A[:-1]]); ri = np.array([ray(plan.INNER, a) for a in A[:-1]]); ro, ri = np.r_[ro, ro[:1]], np.r_[ri, ri[:1]]
    heave = np.interp(A, [0, np.pi / 2, np.pi, 1.5 * np.pi, 2 * np.pi], [7.6, 8.4, 6.8, 6.6, 7.6])       # inner eave: east, north, west, south
    P = lambda i, r, z: np.array([CROSS[0] + r * np.cos(A[i]), CROSS[1] + r * np.sin(A[i]), z])
    for i in range(N):
        j = i + 1
        quad("ring_wall", P(i, ro[i], 0), P(j, ro[j], 0), P(j, ro[j], 11), P(i, ro[i], 11), WALL)
        rr = (ro[i] - 3, ro[j] - 3)
        quad("ring_roof", P(i, ro[i] + .35, 10.85), P(j, ro[j] + .35, 10.85), P(j, rr[1], 13.5), P(i, rr[0], 13.5), TILE if i % 9 else TILE2)
        quad("ring_roof", P(i, rr[0], 13.5), P(j, rr[1], 13.5), P(j, ri[j], heave[j]), P(i, ri[i], heave[i]), TILE if i % 9 else TILE2)
        w = (ri[i] + .9, ri[j] + .9)                                                                     # the granary front, behind the eave
        quad("granaries", P(j, w[1], 0), P(i, w[0], 0), P(i, w[0], heave[i] + .7), P(j, w[1], heave[j] + .7), WALL)
        quad("ring_cornice", P(i, ro[i] + .05, 9.3), P(j, ro[j] + .05, 9.3), P(j, ro[j] + .2, 9.6), P(i, ro[i] + .2, 9.6), TILE2)
        for z in (2.45, 4.75):                                                                           # two timber galleries with a rail
            quad("galleries", P(i, ri[i] - .35, z), P(j, ri[j] - .35, z), P(j, w[1], z), P(i, w[0], z), WOOD)
            quad("galleries", P(i, ri[i] - .35, z - .22), P(j, ri[j] - .35, z - .22), P(j, ri[j] - .35, z), P(i, ri[i] - .35, z), WOOD)
            quad("galleries", P(i, ri[i] - .35, z + .95), P(j, ri[j] - .35, z + .95), P(j, ri[j] - .35, z + 1.08), P(i, ri[i] - .35, z + 1.08), WOOD)
    steps = np.cumsum(np.r_[0, np.hypot(np.diff(ri * np.cos(A)), np.diff(ri * np.sin(A)))]); total = steps[-1]
    for k, s in enumerate(np.arange(1.2, total - 1, 2.35)):                                              # posts and doors along the courtyard
        a, r, h = np.interp(s, steps, A), np.interp(s, steps, ri), np.interp(s, steps, heave)
        u = np.array([np.cos(a), np.sin(a)]); c = CROSS + u * (r + .9)
        for z0, z1 in ((.05, 2.0), (2.5, 4.3), (4.8, 6.4)):
            panel("granaries", c, -u, 1.0 if k % 3 else .7, z0, min(z1, h - .1), DARK, .06)
        prism("galleries", rect(CROSS + u * (r - .3), .18, .18, np.degrees(a)), 0, h + .05, WOOD, top=False)
    for k, a in enumerate(np.linspace(0, 2 * np.pi, 75)[:-1]):                                           # loopholes and the niches of the outer face
        u = np.array([np.cos(a), np.sin(a)]); c = CROSS + u * (ray(plan.OUTER, a) + .03)
        panel("ring_wall", c, u, .35, 7.6, 8.4, DARK, .06)
        if k % 2 == 0: panel("ring_wall", c, u, .9, 3.2, 5.4, FRAME, .05, .5); panel("ring_wall", c, u, .35, 3.6, 4.6, DARK, .09)
    for c, r in plan.TOWERS:
        p = ngon(c, r, 12, 15); prism("ring_towers", p, 0, 13.2, WALL, top=False); prism("ring_towers", ngon(c, r + .15, 12, 15), 12.7, 13.2, FRAME)
        bellcast("ring_towers", ngon(c, r + .55, 12, 15), 13.2, 18.0, TILE, .6, .25, False); spike("ring_towers", c, 18.0, 1.0)
        for a in range(0, 360, 60):
            u = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]); panel("ring_towers", np.array(c) + u * r * .98, u, .35, 9.6, 10.6, DARK, .08)


def gable(name, q, zw, zr, color=WALL, roof=TILE, over=.35, z0=0.0, hips=(False, False)):
    """A house on a quadrangle q (4 corners, counter-clockwise, the ridge parallel to the longer pair): walls, two roof slopes, gables."""
    q = ccw(q)
    if np.linalg.norm(q[1] - q[0]) < np.linalg.norm(q[2] - q[1]): q = np.roll(q, -1, 0)
    prism(name, q, z0, zw, color, top=False)
    m0, m1 = (q[0] + q[3]) / 2, (q[1] + q[2]) / 2; u = (m1 - m0) / np.linalg.norm(m1 - m0); w = np.linalg.norm(q[3] - q[0]) / 2
    r0 = np.r_[m0 + u * (w * .8 if hips[0] else -over), zr]; r1 = np.r_[m1 - u * (w * .8 if hips[1] else -over), zr]
    e = [np.r_[p + (p - m) / np.linalg.norm(p - m) * over + s * u * over, zw - over * (zr - zw) / w] for p, m, s in ((q[0], m0, -1), (q[1], m1, 1), (q[2], m1, 1), (q[3], m0, -1))]
    quad(name, e[0], e[1], r1, r0, roof); quad(name, e[2], e[3], r0, r1, roof); ridge(name, r0, r1, roof, .16)
    for hip, a, b, r, m in ((hips[0], 3, 0, r0, m0), (hips[1], 1, 2, r1, m1)):
        if hip: add(name, [[e[a], e[b], r]], roof)
        else: add(name, [[np.r_[q[a], zw], np.r_[q[b], zw], np.r_[m, zr - .08]]], color)


def apse(name, base, out, zw, zr, depth=3.5):
    """The polygonal end of an arm: `base` = its two corners, counter-clockwise, `out` = the outward direction."""
    a, b = np.array(base[0], float), np.array(base[1], float); n = np.array(out, float); t = b - a
    p = [a, a + n * depth * .65 + t * .12, a + n * depth + t * .32, a + n * depth + t * .68, a + n * depth * .65 + t * .88, b]
    add(name, loft([at(p, 0), at(p, zw)]), WALL)
    top = np.r_[(a + b) / 2, zr]
    for x, y in zip(p, p[1:]): add(name, [[np.r_[x, zw], np.r_[y, zw], top]], TILE2)
    for x, y in zip(p, p[1:]):
        d = y - x; d /= np.linalg.norm(d); o = np.array([d[1], -d[0]]); m = (x + y) / 2
        if np.linalg.norm(y - x) > 1.6: kit._win(name, m, o, .9, 3.2, 8.6, .9)
        for v in (x,): prism(name, rect(v + o * .25, .5, .9, np.degrees(np.arctan2(o[0], -o[1]))), 0, 7.6, STONE)


def church():
    N = "church"; E, R = 11.2, 16.0
    x0, y0, x1, y1 = plan.ARMS["nave"]; gable(N, [(x0, y0), (x1 + 1, y0), (x1 + 1, y1), (x0, y1)], E, R)
    x0, y0, x1, y1 = plan.ARMS["choir"]; gable(N, [(x0 - .5, y0), (x1, y0), (x1, y1), (x0 - .5, y1)], E, R); apse(N, [(x1, y0), (x1, y1)], (1, 0), E, R, 3.2)
    x0, y0, x1, y1 = plan.ARMS["north"]; gable(N, [(x0, y0 - .5), (x1, y0 - .5), (x1, y1), (x0, y1)], E, R); apse(N, [(x1, y1), (x0, y1)], (0, 1), E, R, 4.0)
    x0, y0, x1, y1 = plan.ARMS["south"]; gable(N, [(x0, y0), (x1, y0), (x1, y1 + .5), (x0, y1 + .5)], E, R); apse(N, [(x0, y0), (x1, y0)], (0, -1), E, R, 3.6)
    for (x0, y0, x1, y1), side in (((11, 36, 19, 41), 1), ((11, 21, 19, 26.6), -1), ((-6, 36.3, 3.8, 41.5), 1), ((-6, 22.5, 3.2, 27.8), -1)):   # the low rooms between the arms
        inner, outer = (y0, y1) if side > 0 else (y1, y0); q = ccw([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        prism(N, q, 0, 6.3, WALL, top=False); o = outer + side * .4
        quad(N, np.r_[x0 - .2, o, 6.1], np.r_[x1 + .2, o, 6.1], np.r_[x1 + .2, inner, 8.6], np.r_[x0 - .2, inner, 8.6], TILE)
        for x in (x0, x1): add(N, [[np.r_[x, inner, 6.3], np.r_[x, outer, 6.3], np.r_[x, inner, 8.5]]], WALL)
        for f in (.3, .7): panel(N, (x0 + f * (x1 - x0), outer), (0, side), .8, 2.4, 4.6, DARK, .08, .8)
    # windows and the round tracery of the arms
    for c, n in (((-11, 27.8), (0, -1)), ((-11, 36.3), (0, 1)), ((-8, 27.8), (0, -1)), ((-8, 36.3), (0, 1)), ((3.8, 45), (-1, 0)), ((11.2, 45), (1, 0)), ((-13.5, 32), (-1, 0))):
        if c[1] < 44: kit._win(N, c, n, 1.1, 3.6, 8.8, .9)
    for c, n in (((15.2, 26.6), (0, -1)), ((15.2, 36), (0, 1)), ((3.2, 23.5), (-1, 0)), ((11.2, 23.5), (1, 0)), ((3.8, 40), (-1, 0)), ((11.2, 40), (1, 0))):
        d = ngon((0, 0), 1.0, 12, 0); t = np.array([-n[1], n[0]]); C = np.array([*(np.array(c) + np.array(n) * .12), 9.5])
        ring_ = [C + [*(t * p[0]), p[1]] for p in d]; add(N, [[C, ring_[i], ring_[(i + 1) % 12]] for i in range(12)], FRAME)
        inner_ = [C + [*(t * p[0] * .55 + np.array(n) * .05), p[1] * .55] for p in d]; add(N, [[C + [*(np.array(n) * .05), 0], inner_[i], inner_[(i + 1) % 12]] for i in range(12)], DARK)
    prism(N, ngon((-14.8, 36.8), 1.4), 0, 12.5, WALL, top=False); bellcast(N, ngon((-14.8, 36.8), 1.75), 12.5, 15.5, TILE, .6, .2, False)    # the stair turret of the west end
    # the crossing tower: white shaft, a second stage with the clock, the timber gallery, the red spire
    T = "tower"; c = plan.CROSS
    oct_ = lambda r: ngon(c, r / np.cos(np.pi / 8))
    prism(T, oct_(3.95), 0, 21.0, WALL); prism(T, oct_(4.25), 20.6, 21.0, FRAME)
    prism(T, oct_(4.2), 21.0, 25.0, WALL); prism(T, oct_(4.6), 25.0, 25.6, FRAME)
    prism(T, oct_(3.7), 25.6, 28.3, DARK, top=False)
    for v in oct_(4.2): prism(T, rect(v, .3, .3, 0), 25.6, 28.3, WOOD, top=False)
    for a, b, n in edges(oct_(4.2)):
        for f in (.33, .67): prism(T, rect(a + (b - a) * f - n * .1, .18, .18, 0), 25.6, 28.3, WOOD, top=False)
        quad(T, np.r_[a, 26.5], np.r_[b, 26.5], np.r_[b, 26.72], np.r_[a, 26.72], WOOD)
    bellcast(T, oct_(4.75), 28.3, 41.0, TILE, .52, .2, False); spike(T, np.array(c), 41.0, 2.2)
    add(T, cap(oct_(4.75), 28.3, up=False), WOOD)
    for a, b, n in edges(oct_(3.95)):
        if max(abs(n[0]), abs(n[1])) > .95: panel(T, (a + b) / 2, n, .8, 14.0, 16.6, DARK, .06, .5)
    for a, b, n in edges(oct_(4.2)):
        if max(abs(n[0]), abs(n[1])) > .95:
            m = (a + b) / 2; t = np.array([-n[1], n[0]])
            for r, o, col_ in ((1.25, .08, DARK), (1.1, .11, "#f4f1e8")):
                C = np.r_[m + n * o, 23.0]; d = [C + [*(t * r * np.cos(x)), r * np.sin(x)] for x in np.linspace(0, 2 * np.pi, 17)]; add(T, [[C, d[i], d[i + 1]] for i in range(16)], col_)
            for dx, dz in ((0, .85), (.55, -.15)): add(T, [[np.r_[m + n * .14 - t * .07, 23.0], np.r_[m + n * .14 + t * .07, 23.0], np.r_[m + n * .14 + t * dx, 23.0 + dz]]], DARK)


def lean(name, outer, court, zo, zr, zi):
    """A wall walk around a small yard: outer wall, a ridge 2 m inside, a lean-to down to the yard."""
    o, c = Polygon(outer), Polygon(court); po = ccw(outer)
    N = 48; L = LineString([*po, po[0]]); P = np.array([L.interpolate(i / N, normalized=True).coords[0] for i in range(N)])
    near = np.array([c.exterior.interpolate(c.exterior.project(Point(p))).coords[0] for p in P])
    mid = P + (near - P) * np.minimum(.45, 2.5 / np.linalg.norm(near - P, axis=1))[:, None]
    for i in range(N):
        j = (i + 1) % N
        quad(name, np.r_[P[i], 0], np.r_[P[j], 0], np.r_[P[j], zo], np.r_[P[i], zo], WALL)
        quad(name, np.r_[P[i], zo - .1], np.r_[P[j], zo - .1], np.r_[mid[j], zr], np.r_[mid[i], zr], TILE)
        quad(name, np.r_[mid[i], zr], np.r_[mid[j], zr], np.r_[near[j], zi], np.r_[near[i], zi], TILE2)
        quad(name, np.r_[near[j], 0], np.r_[near[i], 0], np.r_[near[i], zi], np.r_[near[j], zi], WALL)
    for i in range(0, N, 2):
        d = P[(i + 1) % N] - P[i]; n = np.array([d[1], -d[0]]) / np.linalg.norm(d); m = P[i] + d / 2
        panel(name, m, n, .35, 6.0, 6.9, DARK, .06); panel(name, m, n, 1.1, 8.0, 10.0, FRAME, .05, .5)


def entrance():
    gable("gate_house", plan.GATE, 10.0, 16.2, roof=TILE, over=.3)
    panel("gate_house", (11.05, -18), (1, 0), 2.6, 0, 3.6, DARK, .1, .5)
    for y in (-24, -19, -14, -9): panel("gate_house", (11.05 if y < -10 else 10.9, y), (1, 0), .7, 6.2, 7.4, DARK, .12); panel("gate_house", (.2, y), (-1, 0), .7, 6.2, 7.4, DARK, .12)
    gable("west_corridor", plan.WEST, 6.4, 9.4)
    w = ccw(plan.WEST)
    for a, b, n in edges(w):
        L = np.linalg.norm(b - a)
        for s in np.arange(2, L - 1, 3.4): panel("west_corridor", a + (b - a) * s / L, n, .6, 3.6, 4.6, DARK, .08)
    lean("barbican", plan.BARBICAN, plan.COURT, 10.5, 12.8, 7.6)
    panel("barbican", (-5, -41.6), (.55, .83), 2.6, 0, 3.4, DARK, .08, .5)
    gable("link_house", plan.LINK, 6.0, 8.6); gable("entry", plan.ENTRY, 4.6, 7.8)
    q = ccw(plan.ENTRY); a, b, n = min(edges(q), key=lambda e: (e[0] + e[1])[1])
    panel("entry", (a + b) / 2, n, 2.6, 0, 3.6, DARK, .06, .5)


def turn(t):
    a = np.radians(YAW); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    out = t.copy(); out[..., :2] = (t[..., :2] - CROSS) @ R.T
    return out


def main():
    from pyproj import Transformer
    ring(); church(); entrance()
    parts = {k: [(turn(t), c) for t, c in v] for k, v in kit.parts.items()}
    site = shapely.union_all([plan.roofs().buffer(3), Polygon(plan.OUTER).buffer(4), Point(-33, 6).buffer(8)]).buffer(2).buffer(-2)
    site = Polygon(turn(np.array(Polygon(site.exterior).simplify(.5).exterior.coords)))
    e0, n0 = Transformer.from_crs(4326, 3844, always_xy=True).transform(*CENTRE)
    t = Terrain(770., 10., load_terrain("gedtm30", S + "gedtm30_prejmer_window.tif", S + "Copernicus_DSM_COG_10_N45_00_E025_00_DEM.tif", e0, n0, 770., 10.), 0.)
    height = lambda x, y: t.height(x + EAST - e0, y + NORTH - n0)
    s = 2.5; x0, y0, x1, y1 = site.buffer(20).bounds; X, Y = np.meshgrid(np.arange(x0, x1 + s, s), np.arange(y0, y1 + s, s))
    inside = shapely.contains_xy(site.buffer(1), X, Y); h = height(X[inside], Y[inside]); elev = round(float(np.median(h)), 2)
    print("terrain under the site (min, median, max):", round(float(h.min()), 2), elev, round(float(h.max()), 2))
    z = np.where(shapely.contains_xy(site.buffer(13), X, Y), 0.0, np.nan)            # the citadel stands on level ground, as in reality
    write_mesh(os.path.join(OUT, "cetatea-prejmer.npz"), parts, np.array(site.exterior.coords)[:-1], (x0, y0, s, z))
    open(os.path.join(OUT, "meshes.yaml"), "w").write(f"""# Ready meshes of this town (docs/specs/mesh-landmarks.md). Written by: python experiments/prejmer/town.py
cetatea-prejmer:
  name: Biserica fortificată din Prejmer
  mesh: cetatea-prejmer.npz
  osm: way/266834556
  east: {EAST}             # EPSG:3844 of the crossing tower (fit of the scan outline to the orthophoto)
  north: {NORTH}
  elevation_m: {elev}       # height above sea level of the ground of the citadel (median of the town terrain under the site)
  height_m: 43             # the cross of the crossing tower
  eave_m: 28
  credits:
    - name: Scanare 3D a bisericii fortificate din Prejmer (Sketchfab)
      release: "d5ac918d893c4e308ef05654bbca26dc"
      licence: CC BY 4.0
      licence_url: https://creativecommons.org/licenses/by/4.0/
      credit: "„Biserica fortificata de la Prejmer” — Institutul Național al Patrimoniului, CC BY 4.0"
      url: https://sketchfab.com/3d-models/d5ac918d893c4e308ef05654bbca26dc
      changes: Planul și înălțimile măsurate pe scanare; modelul este redesenat
""")
    print(sum(len(t) for v in parts.values() for t, _ in v), "triangles")


if __name__ == "__main__":
    main()
