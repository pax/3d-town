"""The fortress as a ready mesh of the town `suceava` (docs/specs/mesh-landmarks.md): town.py -> towns/suceava/overrides/.

The walls come from build.py with longer pieces and without the small details, for the limit of 8,000 triangles.
Ground: the town terrain has cells of 10 m and it has no moat. The mesh brings its own ground (courtyard, moat, the slope round it)
and a relief under it. At the outer edge of the site the ground goes 0.6 m under the town terrain."""
import os, sys, numpy as np, shapely
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "monument_kit"), os.path.join(REPO, "pipeline")]
import build, kit, trace
from kit import add, cap
from pipeline.meshes import write_mesh
from pipeline.terrain import load_terrain
from pipeline import fetch
from pipeline.features import to_local_transformer

E0, N0, ELEV = 595559.0, 683629.0, build.DEM0          # origin of the model, EPSG:3844; height of its z = 0
EDGE_M = 22.0          # the moat stays this far inside the site: further than the diagonal of a terrain cell (14.2 m)
BLEND = 16.0           # width of the band where the ground of the model meets the town terrain
wall0, openings0 = build.wall, build.openings


def town_terrain():
    """z of the town terrain in model metres, from the pinned windows of the scene (the same call as the build)."""
    lon, lat = 26.2605, 47.6450; _, e0, n0 = to_local_transformer(lon, lat); S = fetch.SOURCES
    z = load_terrain("gedtm30", S / "gedtm30_suceava_window.tif", S / "Copernicus_DSM_COG_10_N47_00_E026_00_DEM.tif", e0, n0, 1000, 10.0)
    from scipy.ndimage import map_coordinates

    def at(x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); X, Y = np.atleast_1d(x, y)
        return (map_coordinates(z, [(Y + N0 - n0 + 1000) / 10, (X + E0 - e0 + 1000) / 10], order=1, mode="nearest") - ELEV).reshape(x.shape)
    return at


def walls(step, jag_k=1.0):
    def f(N, p, H, th, look="old", jag=None, batter=0.0, foot=None, step_=step):
        p = np.asarray(p, float); H = np.broadcast_to(H, len(p)).astype(float)
        keep = shapely.get_coordinates(shapely.LineString(np.c_[p, H]).simplify(.45), include_z=True) if len(p) > 3 else np.c_[p, H]
        keep = np.array([np.r_[q[:2], q[2]] for q in keep])
        wall0(N, keep[:, :2], keep[:, 2], th, look, jag, batter, foot, step=step_)
    return f


def monument(lod):
    """The walls, the covered tower and the bridge, without the courtyard marks, the paths and the moat stones."""
    near = lod == "town"; kit.parts.clear(); A = build.around(); kit.ground = G = build.Ground(A)
    build.wall = walls(4.0 if near else 14.0)
    build.openings = openings0 if near else (lambda *a, **k: None)
    build.fortress(G); build.tower(); build.bridge()
    for pts, top in ((trace.SCARP_SOUTH, -2.0), (trace.SCARP_EAST, -1.0)):
        p = np.array([build.px(q, top) for q in pts]); build.wall("counterscarp", p, top + .5, 1.4, "old", jag=.2, foot=build.FLOOR - .6)
    build.wall, build.openings = wall0, openings0
    return G


def site(G):
    hull = unary_union([G.moat.buffer(EDGE_M), G.ring.buffer(EDGE_M)]).buffer(6).buffer(-6).simplify(1.5)
    return Polygon(hull.exterior)


def ground(G, hull, T, step):
    edge = hull.exterior; ring = orient(G.ring, 1)

    def z(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        w = np.clip(1 - shapely.distance(edge, shapely.points(x, y)) / BLEND, 0, 1); w = w * w * (3 - 2 * w)
        return (1 - w) * G(x, y) + w * (T(x, y) - .6)

    add("ground", cap(ring, 0), build.GRASS)
    moat = G.moat.intersection(hull); foot = G.ring.buffer(8)
    for region, color, s in ((moat.intersection(foot), build.MOAT, step), (moat.difference(foot), build.SAND, step),
                             (hull.difference(G.ring).difference(G.moat), build.MEADOW, step)):
        tris = []
        x0, y0, x1, y1 = region.bounds
        for x in np.arange(np.floor(x0 / s) * s, x1, s):
            for y in np.arange(np.floor(y0 / s) * s, y1, s):
                q = region.intersection(shapely.box(x, y, x + s, y + s))
                for g in build.polygons(q):
                    g = orient(g, 1)
                    if g.is_empty: continue
                    for k in shapely.constrained_delaunay_triangles(g).geoms:
                        c = np.array(k.exterior.coords)[:3]; tris.append(c if k.exterior.is_ccw else c[::-1])
        t = np.array(tris, float); inw = t + (t.mean(1, keepdims=True) - t) * .02      # a corner on a step takes the level of its own side
        add("ground", np.dstack([t, z(inw[..., 0], inw[..., 1])]), color)
    # the vertical faces: under the courtyard, and at the outer edge of the moat
    for line, colour, lo_hi in ((ring.exterior, build.LOOK["old"][0], "ring"), (G.moat.exterior, "#7c8454", "moat")):
        Q, = kit.dense(np.array(line.coords), step=step)[:1]
        for a, b in zip(Q, Q[1:]):
            if lo_hi == "moat" and (G.ring.distance(Point(*((a + b) / 2))) < 1.0 or not hull.contains(Point(*((a + b) / 2)))): continue
            m = np.array([(b - a)[1], -(b - a)[0]]); m /= np.linalg.norm(m)
            inner = G.ring if lo_hi == "ring" else G.moat
            if inner.contains(Point(*((a + b) / 2 + m * .5))): m = -m
            za, zb = float(z(*(a + m * .3))), float(z(*(b + m * .3)))
            if lo_hi == "ring":
                if min(za, zb) < -.1: build.face("ground", [*a, za - .3], [*b, zb - .3], [*b, 0], [*a, 0], [*m, 0], colour)
            else: build.face("ground", [*a, build.FLOOR], [*b, build.FLOOR], [*b, zb], [*a, za], np.r_[-m, 0], colour)
    return z


def relief(G, hull, z):
    """The town terrain stays under the ground of the mesh: the lowest ground within 14.2 m, less 0.4 m."""
    x0, y0, x1, y1 = hull.bounds; X, Y = np.meshgrid(np.arange(x0, x1 + 4, 4.0), np.arange(y0, y1 + 4, 4.0))
    inner = hull.buffer(-14.2)
    o = np.arange(-14.5, 15, 2.9); OX, OY = np.meshgrid(o, o); k = np.hypot(OX, OY) <= 15; OX, OY = OX[k], OY[k]
    R = np.full(X.shape, np.nan); take = shapely.contains(inner.buffer(5.7), shapely.points(X, Y))
    R[take] = z(X[take][:, None] + OX, Y[take][:, None] + OY).min(1) - .4
    return (X[0, 0], Y[0, 0], 4.0, R)


def count(parts): return sum(len(t) for p in parts.values() for t, _ in p)


def make(lod, T):
    G = monument(lod); hull = site(G); z = ground(G, hull, T, 7.0 if lod == "town" else 12.0)
    return dict(kit.parts), G, hull, z


if __name__ == "__main__":
    out = os.path.join(REPO, "towns/suceava/overrides"); os.makedirs(out, exist_ok=True); T = town_terrain()
    near, G, hull, z = make("town", T); far = make("over", T)[0]
    write_mesh(os.path.join(out, "fortress-suceava.npz"), near, np.array(hull.exterior.coords)[:-1], relief(G, hull, z), overview=far)
    print("triangles", count(near), "(ground", sum(len(t) for t, _ in near["ground"]), ")", "overview", count(far), "site m2", round(hull.area))
