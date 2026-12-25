"""The model of build2.py as a ready mesh of the town `biertan` (docs/specs/mesh-landmarks.md): town.py -> towns/biertan/overrides/.

The town scene draws the village, the trees and the far hills. The model brings the church, the towers, the walls, the houses at the foot
of the hill and the fine ground inside the outer wall. The town terrain has cells of 10 m, so the relief lies under the fine ground, and
the edge of the fine ground goes under the town terrain."""
import os, sys, time, numpy as np, shapely
from shapely.geometry import Polygon
from scipy.ndimage import minimum_filter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "monument_kit"), os.path.join(HERE, "..", "..", "pipeline")]
import build2 as B
from pipeline.meshes import write_mesh
from pipeline.terrain import load_terrain, Terrain

S = "/Volumes/geana/NAS-devbox/3d-cities/sources/"
CENTRE = (24.52142, 46.13610)                 # towns/biertan/town.yaml
O = np.array(B.json.load(open(HERE + "/osm.json"))["o"])      # EPSG:3844 of the model origin
OUT = os.path.join(HERE, "../../towns/biertan/overrides")
SKIP = ("context", "village", "ground", "landscape", "roads")


def town_terrain():
    """The terrain of the town scene, as absolute heights at model coordinates, exactly as the pipeline samples it."""
    from pyproj import Transformer
    e0, n0 = Transformer.from_crs(4326, 3844, always_xy=True).transform(*CENTRE)
    e = load_terrain("gedtm30", S + "gedtm30_biertan_window.tif", S + "Copernicus_DSM_COG_10_N46_00_E024_00_DEM.tif", e0, n0, 770., 10.)
    t = Terrain(770., 10., e, 0.)
    return lambda x, y: t.height(np.asarray(x, float) + O[0] - e0, np.asarray(y, float) + O[1] - n0)


def main():
    t0 = time.time()
    town = town_terrain()
    W = B.W
    houses = [Polygon(W(k)) for k in ("5776", "5774", "5775")] + [Polygon([(-28.3, 60.2), (-13.1, 63), (-13.1, 72.5), (-35.4, 73.6), (-47.6, 47), (-37.8, 44.3)]).convex_hull]
    site = shapely.unary_union([B.out_poly, *[h.buffer(1.5) for h in houses]]).buffer(3).buffer(-1.5).simplify(.4)
    site = Polygon(site.exterior)
    edge = np.array(site.exterior.segmentize(3.0).coords)
    elev = float(np.round(np.median(town(*edge.T) - B.ground(*edge.T)), 2))       # the foot of the model meets the town terrain
    print("elevation of z = 0:", elev, "| town minus model on the edge of the site, percentiles 5/50/95:", np.round(np.percentile(town(*edge.T) - B.ground(*edge.T) - elev, (5, 50, 95)), 2))
    low = lambda x, y: town(x, y) - elev - .6

    def surface(x, y):
        """Model ground inside the site; outside, it falls (or rises) to 0.6 m under the town terrain."""
        d = shapely.distance(site, shapely.points(x, y)); a = np.clip((d - 3) / 11, 0, 1); a = a * a * (3 - 2 * a)
        return np.where(a > 0, B.ground(x, y) * (1 - a) + low(x, y) * a, B.ground(x, y))

    parts = {k: v for k, v in B.parts.items() if k not in SKIP}
    # the fine ground as few large triangles: the looks with lines draw each edge of the ground, a fine grid reads as hatching
    from scipy.spatial import Delaunay
    area = site.buffer(18)
    roads = shapely.unary_union([shapely.LineString(w["pts"]).buffer(2.6 if w["tags"]["highway"] in ("residential", "secondary", "tertiary", "unclassified") else .7) for w in B.WAYS.values() if "highway" in w["tags"]])
    rings = lambda g, step: [np.array(r.segmentize(step).coords)[:-1] for q_ in getattr(g, "geoms", [g]) if not q_.is_empty for r in [q_.exterior, *q_.interiors]]
    # points on both sides of each step of the ground (they are under the walls), on the paths and on the skirt
    pts = [r for g in (B.yard_in, B.yard_in.buffer(.9), B.mid_in, B.mid_in.buffer(1.3), B.out_in, B.out_in.buffer(1.3)) for r in rings(g, 2.0)]
    pts += rings(roads.intersection(area).simplify(.4), 3.0) + [r for g in (area, site.buffer(3), site.buffer(8), site.buffer(14)) for r in rings(g, 5.0)]
    pts = np.concatenate(pts); _, i = np.unique(np.round(pts / .8), axis=0, return_index=True); pts = pts[np.sort(i)]
    g = np.arange(-150, 150.1, 1.5); X, Y = np.meshgrid(g, g); cand = np.c_[X.ravel(), Y.ravel()]; cand = cand[shapely.contains_xy(area.buffer(-.8), cand[:, 0], cand[:, 1])]; zc = surface(*cand.T)
    from scipy.interpolate import LinearNDInterpolator
    for _ in range(40):          # greedy refinement: add the worst points until the triangles follow the ground within 0.25 m
        err = np.abs(np.nan_to_num(LinearNDInterpolator(Delaunay(pts), surface(*pts.T))(cand) - zc)); bad = np.argsort(-err); bad = bad[err[bad] > .25]
        if not len(bad): break
        add = []
        for k in bad:
            if len(add) >= 150: break
            if all(np.hypot(*(cand[k] - a_)) > 3. for a_ in add): add.append(cand[k])
        pts = np.r_[pts, add]
    tri = pts[Delaunay(pts).simplices]; m = tri.mean(1); tri = tri[shapely.contains_xy(area, m[:, 0], m[:, 1])]
    d1, d2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]; cw = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0] < 0; tri[cw] = tri[cw][:, ::-1]
    t = np.dstack([tri, surface(tri[..., 0].ravel(), tri[..., 1].ravel()).reshape(tri.shape[:2])]); m = tri.mean(1); path = shapely.contains_xy(roads, m[:, 0], m[:, 1])
    parts["surface"] = [(t[~path], "#7f8f58"), (t[path], "#b9ad8e")]
    print("surface", len(t), "triangles; largest error left", round(float(err.max()), 2))
    # the relief of the town terrain: under the lowest fine ground within the diagonal of a cell
    s = 2.0; x0, y0, x1, y1 = site.buffer(30).bounds; X, Y = np.meshgrid(np.arange(x0, x1, s), np.arange(y0, y1, s)); z = surface(X.ravel(), Y.ravel()).reshape(X.shape)
    n = int(np.ceil(14.2 / s)); disc = np.hypot(*np.mgrid[-n:n + 1, -n:n + 1]) <= 14.2 / s
    z = minimum_filter(z, footprint=disc, mode="nearest") - .4; d = shapely.distance(site, shapely.points(X, Y))
    # the overview: the large triangles of the walls and the roofs, and a coarse ground (small cells would be skipped by the default rule)
    def large(t):
        area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
        return t[(area >= 1.) | (np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1) >= 5.)]
    q = lambda A: np.concatenate([np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([A[:-1, :-1], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 3, 3)])
    over = {k: [(large(t), c) for t, c in v] for k, v in parts.items() if k != "surface"}
    g = np.arange(-150, 150.1, 5.0); X5, Y5 = np.meshgrid(g, g); Q = np.dstack([X5, Y5, surface(X5.ravel(), Y5.ravel()).reshape(X5.shape) - .25]); coarse = q(Q)
    over["surface"] = [(coarse[shapely.contains_xy(area, coarse[..., 0].mean(1), coarse[..., 1].mean(1))], "#7f8f58")]
    write_mesh(os.path.join(OUT, "biserica-biertan.npz"), parts, np.array(site.exterior.coords)[:-1], (x0, y0, s, np.where(d < 13, z, np.nan)), overview=over)
    print("overview", sum(len(t) for v in over.values() for t, _ in v), "triangles")
    top = max(float(t[..., 2].max()) for v in parts.values() for t, _ in v if len(t))
    open(os.path.join(OUT, "meshes.yaml"), "w").write(f"""# Ready meshes of this town (docs/specs/mesh-landmarks.md). Written by: python experiments/biertan/town.py
biserica-biertan:
  name: Biserica fortificată din Biertan
  mesh: biserica-biertan.npz
  osm: way/248435811
  east: {O[0]:.2f}              # EPSG:3844 of the model origin (the church)
  north: {O[1]:.2f}
  elevation_m: {elev}       # height above sea level of z = 0 (the churchyard): the foot of the model meets the town terrain
  height_m: {top:.0f}             # highest point of the model above the churchyard
  eave_m: 15
""")
    print(sum(len(t) for v in parts.values() for t, _ in v), "triangles; top", top)


if __name__ == "__main__":
    main()
