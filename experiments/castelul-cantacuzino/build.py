"""build.py <out.npz>: the light model of Castelul Cantacuzino for an area scene (brief 158, docs/specs/mesh-landmarks.md).

All measures are read by hand on the scan "Cantacuzino Castle (Nevermore, Wednesday)" by Dok11 (CC BY 4.0), as experiments/scans/monument.py
turns, scales and places it (top view, height map and four elevations; about +-0.5 m for each read value). Left out: the banner, the glass tent,
the umbrellas and tables, the cars and the trees.

Frame: u, v are the metres of the scan, turned so that the walls lie on the axes (u: from the front towards the hill, v: about north).
z is the height of the scan file; the model has z = 0 at Z0, the ground of the court. The output is in EPSG:3844 metres from REF."""
import math, os, sys
import numpy as np, shapely, pyproj
from shapely.geometry import Polygon, LineString

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE + "/../monument_kit", HERE + "/../../pipeline"]
import kit
from kit import add, cap, ngon, panel
from pipeline.meshes import write_mesh

REF = (25.54287, 45.41398)      # lon, lat of the origin of the scan (monument.py)
TURN = math.radians(15.8)       # the walls against east and north (OSM way/245590656)
Z0 = 10.0                       # the ground of the court in the scan
ORIGIN = pyproj.Transformer.from_crs(4326, 3844, always_xy=True).transform(*REF)

WALL, TRIM, PLINTH = "#b3ab9a", "#d8d0bd", "#989182"
TILE, TILE2, TOWERTILE = "#a9563c", "#98644a", "#9d4f42"
DARK, TIMBER, STONE, PAVE, WATER = "#3a332f", "#5b4636", "#aaa294", "#b9b09e", "#5f8496"
BASE = 3.0                      # walls go down to here: under the terrain of each side

# ---- blocks: walls under a hip roof. name: (u0, u1, v0, v1) of the roof edge, eave z, apex z, ridge axis, hip run (None: half the width), roof colour
OVER = 0.75
BLOCKS = {
    # the wings round the court
    "nw_pavilion": ((-11.9, -1.6, 20.2, 29.6), 19.3, 23.8, "u", None, TILE),
    "west_wing": ((-11.0, -0.4, 1.0, 22.0), 19.0, 22.6, "v", 0., TILE2),
    "gate": ((-11.3, -0.3, -6.6, 2.1), 19.8, 24.1, "u", None, TILE),
    "north_link": ((-3.0, 7.5, 21.3, 28.8), 19.0, 21.8, "u", 0., TILE2),
    "north_pavilion": ((6.0, 20.0, 20.0, 30.2), 20.4, 25.0, "u", None, TILE),
    "ne_link": ((19.0, 29.5, 21.6, 28.8), 17.2, 19.6, "u", 0., TILE2),
    "east_range": ((27.7, 35.4, -6.4, 29.0), 17.0, 19.8, "v", None, TILE),
    # the main house
    "main": ((-23.8, 3.3, -38.6, -12.6), 23.2, 31.6, "v", 10.5, TILE),
    "main_north": ((-17.2, 2.9, -20.5, -7.0), 23.3, 28.6, "u", None, TILE),
    "main_east": ((-5.0, 9.9, -27.6, -10.8), 23.4, 28.4, "u", None, TILE2),
    "front": ((-27.2, -14.6, -32.9, -19.4), 23.2, 27.6, "u", None, TILE),
    "main_south": ((-23.0, 3.4, -39.8, -28.2), 23.0, 28.4, "u", None, TILE2),
}


def rect(u0, u1, v0, v1): return np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], float)


def box(name, r, z0, z1, color, top=True):
    p = rect(*r)
    for a, b in zip(p, np.roll(p, -1, 0)):
        add(name, [[[*a, z0], [*b, z0], [*b, z1]], [[*a, z0], [*b, z1], [*a, z1]]], color)
    if top: add(name, cap(p, z1), color)


def walls_of(n):
    (u0, u1, v0, v1), ze = BLOCKS[n][:2]
    return (u0 + OVER, u1 - OVER, v0 + OVER, v1 - OVER), ze


def hip(name, r, ze, za, axis, run, color, wall=None):
    """A hip roof over the rectangle r; run = 0: two gable ends (drawn in the wall colour)."""
    u0, u1, v0, v1 = r
    if axis == "v":      # build along u, then swap the axes (and the winding)
        s = lambda t: [p[[1, 0, 2]] for p in np.asarray(t, float)][::-1]
        a0, a1, b0, b1 = v0, v1, u0, u1
    else:
        s = lambda t: np.asarray(t, float)
        a0, a1, b0, b1 = u0, u1, v0, v1
    m = (b0 + b1) / 2
    run = min((b1 - b0) / 2 if run is None else run, (a1 - a0) / 2)
    A, B, C, D = (a0, b0, ze), (a1, b0, ze), (a1, b1, ze), (a0, b1, ze)
    R, S = (a0 + run, m, za), (a1 - run, m, za)

    def put(tris, c):
        for t in tris:
            t = np.array(t, float)
            if axis == "v": t = t[::-1, [1, 0, 2]]
            add(name, t, c)
    put([[A, B, S], [A, S, R], [C, D, R], [C, R, S]], color)
    put([[B, C, S], [D, A, R]], color if run else WALL)
    q = rect(*r)
    add(name, cap(q, ze - .35, up=False), TIMBER)
    box(name, r, ze - .35, ze, TIMBER, top=False)


def solid(u, v, z, skip):
    """Is the point inside the walls of a block other than `skip`? Then no window there."""
    for n in BLOCKS:
        if n != skip:
            (u0, u1, v0, v1), ze = walls_of(n)
            if u0 < u < u1 and v0 < v < v1 and z < ze: return True
    return False


NORMAL = {"w": (-1, 0), "e": (1, 0), "s": (0, -1), "n": (0, 1)}


def openings(block, face, at, z0, z1, w, arch=.5, frame=True, r=None):
    """Windows on one wall of a block; `at` = positions along the wall (v for w and e, u for s and n)."""
    u0, u1, v0, v1 = r or walls_of(block)[0]
    n = NORMAL[face]
    for a in at:
        c = (u0 if face == "w" else u1, a) if face in "we" else (a, v0 if face == "s" else v1)
        if solid(c[0] + n[0] * .3, c[1] + n[1] * .3, (z0 + z1) / 2, block): continue
        if frame: panel("windows", c, n, w + .4, z0 - .2, z1 + .25, TRIM, .06, arch)
        panel("windows", c, n, w, z0, z1, DARK, .12, arch)


def span(a, b, step):
    k = max(1, int((b - a) // step))
    return [a + (b - a) * (i + .5) / k for i in range(k)]


def chimney(u, v, top, base):
    box("chimneys", (u - .45, u + .45, v - .6, v + .6), base, top - .5, TRIM)
    box("chimneys", (u - .6, u + .6, v - .75, v + .75), top - .5, top - .3, PLINTH)
    hip("chimneys", (u - .55, u + .55, v - .7, v + .7), top - .3, top + .15, "v", None, TILE)


def main_tower():
    r = (-14.6, -7.4, -41.4, -34.3)
    box("tower", r, BASE, 30.1, WALL)
    box("tower", (-14.9, -7.1, -41.7, -34.0), 29.7, 30.3, TRIM)
    box("tower", r, 30.3, 33.6, WALL)
    for face, at in (("s", (-12.9, -11.0, -9.1)), ("n", (-12.9, -11.0, -9.1)), ("w", (-39.7, -37.85, -36.0)), ("e", (-39.7, -37.85, -36.0))):
        openings("tower", face, at, 30.5, 33.0, 1.35, r=r)
    openings("tower", "s", (-11.9, -10.1), 21.6, 24.2, .9, r=r)
    openings("tower", "w", (-38.8, -36.9), 21.6, 24.2, .9, r=r)
    openings("tower", "s", (-11.0,), 26.2, 27.4, .7, r=r)
    hip("tower", (-16.0, -6.4, -42.8, -33.0), 33.7, 38.3, "u", None, TOWERTILE)
    box("tower", (-11.3, -10.9, -38.1, -37.7), 38.0, 39.0, PLINTH)
    # the porch roof on the south face
    hip("tower", (-13.6, -8.4, -43.0, -40.8), 15.9, 17.1, "u", 1.2, TILE)
    openings("tower", "s", (-11.0,), 10.0, 15.0, 2.4, r=r)


def east_tower():
    box("east_tower", (30.2, 35.2, -12.6, -6.4), BASE, 20.4, WALL)
    box("east_tower", (29.9, 35.5, -12.9, -6.1), 20.4, 21.0, TRIM)
    box("east_tower", (30.0, 35.4, -12.8, -6.2), 21.0, 24.0, TIMBER)
    r = (30.0, 35.4, -12.8, -6.2)
    for face, at in (("w", (-11.2, -9.5, -7.8)), ("s", (31.4, 32.7, 34.0)), ("e", (-11.2, -9.5, -7.8)), ("n", (31.4, 32.7, 34.0))):
        openings("east_tower", face, at, 21.6, 23.4, .8, frame=False, r=r)
    openings("east_tower", "w", (-9.5,), 17.2, 19.0, .9, r=(30.2, 35.2, -12.6, -6.4))
    openings("east_tower", "s", (32.7,), 17.2, 19.0, .9, r=(30.2, 35.2, -12.6, -6.4))
    hip("east_tower", (29.3, 36.2, -13.6, -5.4), 24.1, 28.3, "v", None, TOWERTILE)


def windows():
    # front of the main house (west): the loggia, the attic arcade, the two big arched windows, the doors
    f = walls_of("front")[0]
    panel("loggia", (f[0], -26.15), NORMAL["w"], 10.8, 13.4, 22.5, TRIM, .03)      # the light stone front of the loggia
    for z in (13.6, 19.3):
        box("loggia", (f[0] - .4, f[0], -31.55, -20.75), z, z + .35, TRIM)
    openings("front", "w", [-29.9, -27.4, -24.9, -22.4], 14.3, 18.9, 1.85, r=f)
    openings("front", "w", span(-31.6, -20.8, 1.2), 20.4, 21.9, .65, r=f)
    openings("front", "w", [-29.4, -26.2, -23.0], 9.0, 12.2, 1.9, r=f)
    for n, at in (("main_north", [-17.4]), ("main_south", [-35.6])):
        openings(n, "w", at, 14.2, 17.3, 2.8)
        openings(n, "w", [at[0] - .9, at[0] + .9], 20.2, 21.8, .9)
        openings(n, "w", [at[0] - 1.3, at[0] + 1.3], 10.4, 12.1, .9, arch=0)
    openings("main", "w", [-17.2, -14.8], 20.2, 21.8, .9)
    openings("main", "w", [-16.0], 14.4, 17.2, 1.1)
    openings("main", "w", [-16.0], 10.4, 12.1, .9, arch=0)
    openings("main_north", "w", [-11.0, -9.4], 20.2, 21.8, .9)
    openings("main_north", "w", [-10.2], 14.4, 17.2, 1.0)
    # south, east and north of the main house
    for n, face, at in (("main_south", "s", [-20.0, -16.8, -4.6, -1.0, 1.4]), ("main_east", "s", [5.0, 7.8]), ("main_east", "e", span(-27, -11.5, 3.4)),
                        ("main_south", "e", span(-39, -29, 3.2)), ("main_north", "n", span(-16, 2, 3.4)), ("main", "w", [-10.5]), ("main", "e", span(-38, -13, 3.6)),
                        ("main_north", "e", span(-19.5, -8, 3.4))):
        openings(n, face, at, 20.3, 22.0, .9)
        openings(n, face, at, 15.0, 17.6, 1.1, arch=0)
        openings(n, face, at, 11.6, 13.0, .9, arch=0)
    # the wings: two rows outside and to the court
    openings("gate", "w", [-4.6, -2.3, 0.0], 15.9, 18.3, 1.0)
    openings("gate", "w", [-2.3], 9.0, 13.0, 3.0)
    openings("gate", "e", [-2.3], 9.5, 13.2, 3.0)
    openings("nw_pavilion", "w", [22.8, 26.4], 15.4, 17.4, .9)
    openings("nw_pavilion", "w", [22.8, 26.4], 12.0, 13.6, .9, arch=0)
    for n, face, at in (("nw_pavilion", "n", span(-11, -2.5, 3)), ("west_wing", "w", span(2.5, 20, 3.2)), ("west_wing", "e", span(2.5, 20, 3.2)),
                        ("north_link", "n", span(-1, 6, 3)), ("north_link", "s", span(-1, 6, 3)), ("north_pavilion", "n", span(7, 19, 3)),
                        ("north_pavilion", "s", span(7, 19, 2.6)), ("ne_link", "n", span(20, 28, 3)), ("ne_link", "s", span(20, 28, 3)),
                        ("east_range", "w", span(-5, 21, 3.3)), ("east_range", "e", span(-5, 28, 3.6)), ("east_range", "n", [31.5])):
        high = BLOCKS[n][1] > 18
        openings(n, face, at, 12.0, 13.8, 1.0, arch=0 if face in "wn" else .5)
        openings(n, face, at, 15.4 if high else 14.6, 17.2 if high else 16.0, .9)


def terraces():
    # front terrace (west): the retaining wall with its parapet, the paved floor
    edge = [(-31.6, 7.6), (-37.0, 7.6), (-38.6, 5.3), (-41.4, 1.7), (-41.4, -9.7), (-43.6, -11.2), (-46.0, -14.7), (-46.0, -41.0), (-45.0, -42.2),
            (-41.6, -43.0), (-39.6, -45.4), (-39.3, -49.6), (-31.6, -47.0)]
    floor = Polygon(edge)
    ring = np.array(shapely.geometry.polygon.orient(floor, 1.0).exterior.coords)[:-1]
    add("terrace_floor", cap(ring, 7.7), PAVE)
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        add("terrace_wall", [[[*a, -3.0], [*b, -3.0], [*b, 7.7]], [[*a, -3.0], [*b, 7.7], [*a, 7.7]]], STONE)
    outer = LineString(edge)
    parapet = outer.buffer(.3, cap_style="flat", join_style="mitre")
    wall_prism("terrace_wall", parapet, 7.7, 8.8, STONE)
    wall_prism("terrace_wall", outer.buffer(.45, cap_style="flat", join_style="mitre"), 8.8, 9.0, TRIM)
    for s in np.arange(2.0, outer.length, 3.2):
        p = outer.interpolate(s)
        box("terrace_wall", (p.x - .4, p.x + .4, p.y - .4, p.y + .4), 7.7, 9.5, TRIM)
    # hill terrace (east): the walk on its wall, the posts of the balustrade
    box("hill_terrace", (29.4, 37.2, -52.0, -13.0), 6.0, 15.2, STONE, top=False)
    add("hill_terrace", cap(rect(29.4, 37.2, -52.0, -13.0), 15.2), PAVE)
    box("hill_terrace", (29.1, 29.8, -52.0, -13.0), 15.0, 15.5, TRIM)
    box("hill_terrace", (29.2, 29.6, -52.0, -13.0), 16.0, 16.25, TRIM)
    for v in np.arange(-49.0, -15.0, 4.1):
        box("hill_terrace", (29.0, 29.9, v - .35, v + .35), 15.5, 17.0, TRIM)
        hip("hill_terrace", (28.9, 30.0, v - .45, v + .45), 17.0, 17.5, "v", None, STONE)


def wall_prism(name, g, z0, z1, color):
    g = shapely.geometry.polygon.orient(g, 1.0)
    for ring in (g.exterior, *g.interiors):
        c = np.array(ring.coords)
        for a, b in zip(c, c[1:]):
            add(name, [[[*a, z0], [*b, z0], [*b, z1]], [[*a, z0], [*b, z1], [*a, z1]]], color)
    add(name, cap(g, z1), color)


def build():
    kit.parts.clear()
    for n, (r, ze, za, axis, run, color) in BLOCKS.items():
        w = walls_of(n)[0]
        box(n, w, BASE, ze - .2, WALL, top=False)
        box(n, (w[0] - .12, w[1] + .12, w[2] - .12, w[3] + .12), BASE, 10.6 if n != "east_range" else 11.6, PLINTH)
        box(n, (w[0] - .2, w[1] + .2, w[2] - .2, w[3] + .2), ze - .9, ze - .35, TRIM, top=False)
        hip(n, r, ze, za, axis, run, color)
    # string course of the main house under its top windows
    for n in ("main", "main_north", "main_east", "front", "main_south"):
        u0, u1, v0, v1 = walls_of(n)[0]
        box(n, (u0 - .15, u1 + .15, v0 - .15, v1 + .15), 19.3, 19.65, TRIM, top=False)
    main_tower()
    east_tower()
    windows()
    terraces()
    for u, v, top, base in ((-9.6, -13.6, 31.0, 26), (-9.6, -16.8, 32.2, 26), (-9.0, -19.6, 32.6, 27), (-0.6, -19.5, 31.4, 25), (-17.8, -20.7, 30.2, 25),
                            (-19.4, -30.8, 29.6, 24), (-4.9, 27.3, 24.6, 20), (-4.9, 18.0, 24.0, 20), (-4.6, 9.0, 24.0, 20), (-6.7, 4.4, 24.3, 20),
                            (1.0, 27.6, 23.8, 19), (4.0, 27.6, 23.8, 19), (13.0, 28.4, 26.0, 21)):
        chimney(u, v, top, base)
    # the fountain of the court
    for r, z, c in ((2.0, 10.7, TRIM), (1.6, 10.75, WATER), (.3, 11.9, TRIM)):
        p = ngon((13.3, 5.6), r, 8)
        wall_prism("fountain", Polygon(p), 9.0, z, c)
    return kit.parts


def east_north(uv):
    """(n, 2) of the model frame -> EPSG:3844 metres from ORIGIN."""
    uv = np.asarray(uv, float)
    x = uv[:, 0] * math.cos(TURN) + uv[:, 1] * math.sin(TURN)
    y = -uv[:, 0] * math.sin(TURN) + uv[:, 1] * math.cos(TURN)
    lon = REF[0] + x / (111320 * math.cos(math.radians(REF[1])))
    lat = REF[1] + y / 111200
    e, n = pyproj.Transformer.from_crs(4326, 3844, always_xy=True).transform(lon, lat)
    return np.c_[e - ORIGIN[0], n - ORIGIN[1]]


def placed(t):
    t = np.asarray(t, float).reshape(-1, 3)
    return np.c_[east_north(t[:, :2]), t[:, 2] - Z0].reshape(-1, 3, 3)


# ---- the ground of the scan round the castle: (u, v, z), for the terrain nodes of the town (cells of 20 m)
GROUND = [(-70, -70, -1.0), (-70, -25, .5), (-70, 20, 1.5), (-70, 60, 2.0), (-48, -50, .5), (-48, -25, .7), (-44, 12, 3.4), (-38, 35, 4.5),
          (-32, 10, 7.0), (-30, -25, 7.8), (-30, -48, 7.5), (-20, -46, 8.6), (-14, 10, 8.6), (-14, 35, 8.0), (-18, 60, 6.5), (5, 34, 9.3), (25, 34, 10.6),
          (10, 8, 10.0), (20, 14, 10.3), (2, -43, 10.4), (16, -34, 11.2), (25, -35, 11.6), (31, -60, 11.5), (31, -30, 11.8), (38, -30, 14.0), (38, 0, 12.0),
          (38, 30, 12.0), (60, -40, 17.0), (60, 30, 15.0), (10, 60, 9.0), (50, 60, 13.0), (-20, -70, 7.0), (25, -70, 11.0), (60, -70, 15.0)]


def site():
    g = shapely.unary_union([Polygon(rect(*BLOCKS[n][0])) for n in BLOCKS] + [
        Polygon([(-31.6, 7.6), (-41.4, 1.7), (-46, -14.7), (-46, -41), (-39.3, -49.6), (-31.6, -47)]), Polygon(rect(-32, -22, -47, 7)),
        Polygon(rect(29, 37.4, -52, -5)), Polygon(rect(-1, 29, -8, 22)), Polygon(rect(-16, -6, -43.5, -33)), Polygon(rect(3, 31, -30, -5))])
    g = g.buffer(2.5, join_style="mitre").buffer(-1.5, join_style="mitre")
    return Polygon(max(getattr(g, "geoms", [g]), key=lambda p: p.area).exterior).simplify(.5)


def relief(hull):
    from scipy.interpolate import LinearNDInterpolator
    P = east_north([g[:2] for g in GROUND])
    f = LinearNDInterpolator(P, [g[2] - Z0 for g in GROUND])
    x0, y0, x1, y1 = hull.buffer(45).bounds
    step = 2.5
    X, Y = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step))
    near = shapely.distance(hull, shapely.points(X, Y)) < 35
    return x0, y0, step, np.where(near, f(X, Y), np.nan)


def main(out):
    parts = build()
    mesh = {n: [(placed(t), c) for t, c in v] for n, v in parts.items()}
    s = site()
    hull = Polygon(east_north(s.exterior.coords))
    write_mesh(out, mesh, np.array(hull.exterior.coords)[:-1], relief(hull))
    tri = np.concatenate([t for v in mesh.values() for t, _ in v])
    print(out, len(tri), "triangles; z", tri[..., 2].min().round(2), "to", tri[..., 2].max().round(2), "; origin EPSG:3844", [round(o, 2) for o in ORIGIN])


if __name__ == "__main__": main(sys.argv[1])
