"""The surroundings of a monument: around.py <osm geojsonseq> <town release buildings.json> <town lon> <town lat> <ox> <oy> <out.npz>
Woods, roads and houses (OSM, heights of the town release: OSM and EUBUCCO, ODbL) and a wide terrain (Copernicus GLO-30), in metres from (ox, oy) of the town scene."""
import sys, json, numpy as np, shapely
from shapely.geometry import shape
from shapely.ops import unary_union

R = 1500.


def extract(seq, rel, lon, lat, ox, oy, dst):
    import rasterio
    from pyproj import Transformer
    T = Transformer.from_crs(4326, 3844, always_xy=True); o = np.array(T.transform(lon, lat)); s = o + [ox, oy]; box = shapely.box(-R, -R, R, R); wood, roads, bld = [], [], []
    for l in open(seq):
        f = json.loads(l.strip("\x1e\n")); p = f["properties"]; g = shapely.transform(shape(f["geometry"]), lambda c: np.stack(T.transform(c[:, 0], c[:, 1]), 1) - s)
        if not g.intersects(box): continue
        if g.geom_type in ("Polygon", "MultiPolygon") and (p.get("landuse") == "forest" or p.get("natural") == "wood"): wood.append(shapely.make_valid(g).intersection(box))
        elif g.geom_type == "LineString" and p.get("highway"): roads.append(((2.4 if p["highway"] in ("primary", "secondary", "tertiary", "residential", "service", "unclassified") else 1.), np.round(np.array(g.simplify(1).coords), 1).tolist()))
    BL = {b["osm"]: b for b in json.load(open(rel))["buildings"].values()}
    for l in open(seq):
        f = json.loads(l.strip("\x1e\n")); p = f["properties"]; k = "%s/%s" % (p["@type"], p["@id"])
        if "building" in p and f["geometry"]["type"] in ("Polygon", "MultiPolygon") and k in BL:
            g = shapely.transform(shape(f["geometry"]), lambda c: np.stack(T.transform(c[:, 0], c[:, 1]), 1) - s); a = max(getattr(g, "geoms", [g]), key=lambda a: a.area); b = BL.pop(k); q = np.array(a.minimum_rotated_rectangle.exterior.coords)[:4]
            if a.area > 25: bld.append((np.round(q, 1).tolist(), b.get("eave_m") or 4, b.get("height_m") or 7, k))
    r = rasterio.open("/Volumes/geana/NAS-devbox/3d-cities/sources/Copernicus_DSM_COG_10_N45_00_E025_00_DEM.tif"); a = r.read(1); inv = Transformer.from_crs(3844, 4326, always_xy=True); g = np.arange(-3600, 3601, 60.); X, Y = np.meshgrid(g, g); lo, la = inv.transform(X + s[0], Y + s[1])
    from scipy.ndimage import map_coordinates
    z = map_coordinates(a, [(np.asarray(la) - r.transform.f) / r.transform.e - .5, (np.asarray(lo) - r.transform.c) / r.transform.a - .5], order=1)
    w = unary_union(wood) if wood else shapely.Polygon(); json.dump(dict(wood=[[np.round(np.array(x.coords), 1).tolist() for x in (q.exterior, *q.interiors)] for q in getattr(w.simplify(3), "geoms", [w.simplify(3)]) if q.geom_type == "Polygon" and not q.is_empty], roads=roads, buildings=bld), open(dst + ".json", "w"), separators=(",", ":"))
    np.savez_compressed(dst + ".npz", g=g, z=np.float32(z)); print(len(wood), "woods", len(roads), "roads", len(bld), "houses", z.min(), z.max())


def surroundings(kit, path, near, z0, clear, skip=(), rmax=560., seed=3, trees_out=None, ntrees=6500, tree_h=(11, 18)):
    """Add landscape, village and the tree list. near(x, y): town terrain; z0: elevation of z = 0; clear: polygon without trees; skip: OSM ids that the model replaces."""
    from scipy.ndimage import map_coordinates
    A = json.load(open(path + ".json")); N = np.load(path + ".npz"); g, zz = N["g"], N["z"] - z0 - 9.; wood = unary_union([shapely.Polygon(p[0], p[1:]).buffer(0) for p in A["wood"]]); rs = np.random.default_rng(seed)
    def G(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float); d = np.hypot(x, y); f = np.clip((d - rmax * .6) / (rmax * .4), 0, 1); f = f * f * (3 - 2 * f); far = map_coordinates(zz, [(y - g[0]) / 60, (x - g[0]) / 60], order=1, mode="nearest"); return np.where(f < 1, near(x, y), 0) * (1 - f) + far * f
    rd = unary_union([shapely.LineString(p).buffer(w) for w, p in A["roads"]]); kit.TOWN = G
    for st, lo, hi in ((10., 0, 480.), (40., 480., 3500.)):
        t = np.arange(-hi, hi + .1, st); X, Y = np.meshgrid(t, t); Z = kit.shell(X, Y) if lo == 0 else G(X, Y) - 0.; P = np.stack([X, Y, Z], -1); a, b, c, d = P[:-1, :-1], P[:-1, 1:], P[1:, 1:], P[1:, :-1]; k = np.maximum(np.abs(X[:-1, :-1] + st / 2), np.abs(Y[:-1, :-1] + st / 2)) > lo
        T = np.concatenate([np.stack([a[k], b[k], d[k]], 1), np.stack([b[k], c[k], d[k]], 1)]); m = T.mean(1); q = shapely.points(m[:, 0], m[:, 1]); iw = shapely.contains(wood, q); kit.add("landscape", T[~iw], "#7d8f52"); kit.add("landscape", T[iw], "#5d6e3c")
    for w, p in A["roads"]:
        ln = shapely.LineString(p).intersection(shapely.Point(0, 0).buffer(470)).difference(clear)
        for s in getattr(ln, "geoms", [ln]):
            if s.is_empty or s.length < 3: continue
            c = np.array(s.segmentize(5).coords); e = np.gradient(c, axis=0); e /= np.maximum(np.linalg.norm(e, axis=1), 1e-6)[:, None]; n = np.c_[-e[:, 1], e[:, 0]]; u, v = c + n * w, c - n * w; zu, zv = np.maximum(kit.shell(*u.T), kit.shell(*c.T)) + .25, np.maximum(kit.shell(*v.T), kit.shell(*c.T)) + .25; U, V = np.c_[u, zu], np.c_[v, zv]
            kit.add("roads", [x for i in range(len(c) - 1) for x in ([V[i], V[i + 1], U[i + 1]], [V[i], U[i + 1], U[i]])], "#cdbf9b")
    n = 0; H = []
    for q, e, h, k in A["buildings"]:
        c = np.mean(q, 0)
        if k in skip or clear.contains(shapely.Point(c)) or np.hypot(*c) > 1400: continue
        q = np.array(q); q = kit.ccw(q); q = np.roll(q, -1, 0) if np.linalg.norm(q[1] - q[0]) < np.linalg.norm(q[2] - q[1]) else q; z = float(G(*q.T).min()); u = (q[1] - q[0]) / np.linalg.norm(q[1] - q[0]) * .3; w = (q[2] - q[1]) / np.linalg.norm(q[2] - q[1]) * .3; e, h = z + e, z + max(h, e + 1.5) if h > e else z + e + 2.5; h = max(h, e + 1.5); wl = ["#e3cfa6", "#e9dfcb", "#d9b98c", "#efeae0"][n % 4]; n += 1; r0, r1 = (q[0] + q[3]) / 2 - u, (q[1] + q[2]) / 2 + u; Q = [q[0] - u - w, q[1] + u - w, q[2] + u + w, q[3] - u + w]
        kit.prism("village", q, z - 1.5, e, wl, top=False); kit.add("village", [[[*q[1], e], [*q[2], e], [*(q[1] + q[2]) / 2, h]], [[*q[3], e], [*q[0], e], [*(q[0] + q[3]) / 2, h]]], wl); f = [[[*Q[0], e], [*Q[1], e], [*r1, h]], [[*Q[0], e], [*r1, h], [*r0, h]], [[*Q[2], e], [*Q[3], e], [*r0, h]], [[*Q[2], e], [*r0, h], [*r1, h]]]; kit.add("village", f, "#a9563c"); H.append(shapely.Polygon(q).buffer(3))
    no = unary_union([clear, rd, *H]); T = []; tries = 0
    for rad, cnt in ((230, ntrees * .42), (480, ntrees * .33), (1450, ntrees * .25)):
        X, Y = rs.uniform(-rad, rad, 40000), rs.uniform(-rad, rad, 40000); k = shapely.contains_xy(wood, X, Y) & ~shapely.contains_xy(no, X, Y) & (np.hypot(X, Y) > (0 if rad == 230 else 230 if rad == 480 else 480)); T += [(x, y, rs.uniform(*tree_h), int(rs.random() < .22)) for x, y in zip(X[k][:int(cnt)], Y[k][:int(cnt)])]
    T = np.array(T); z = np.where(np.hypot(T[:, 0], T[:, 1]) < 470, kit.shell(T[:, 0], T[:, 1]), G(T[:, 0], T[:, 1])); json.dump([[round(float(x), 1), round(float(y), 1), round(float(c), 1), round(float(h), 1), int(k)] for (x, y, h, k), c in zip(T, z)], open(trees_out, "w"), separators=(",", ":")); print("houses", n, "trees", len(T))


if __name__ == "__main__": extract(sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7]), sys.argv[7])
