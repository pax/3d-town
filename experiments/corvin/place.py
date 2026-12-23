"""place.py <work folder> <osm geojsonseq> <gedtm30 tif>: scale, north and place of the levelled scan from the OSM outlines, height from GEDTM30 on the ground around the castle -> place.npy (3 x 4, file units to metres from O), osm.json."""
import json, os, sys, numpy as np, shapely, rasterio
from shapely.geometry import shape
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
from pyproj import Transformer
HERE = os.path.dirname(os.path.abspath(__file__)); O = np.array([335854.18, 474352.39])      # EPSG:3844: 606 m west, 245 m south of the town centre
W, seq, tif = sys.argv[1:4]; T = Transformer.from_crs(4326, 3844, always_xy=True); G = {}
for l in open(seq):
    f = json.loads(l.strip("\x1e\n")); p = f["properties"]
    if f["geometry"]["type"] == "MultiPolygon" and "building" in p: g = shapely.transform(shape(f["geometry"]), lambda c: np.stack(T.transform(c[:, 0], c[:, 1]), 1) - O); G[str(p["@id"])] = (p.get("name", ""), max(g.geoms, key=lambda a: a.area))
def sim(a, b): ca, cb = a.mean(0), b.mean(0); H = (a - ca).T @ (b - cb); u, s, vt = np.linalg.svd(H); d = np.sign(np.linalg.det(vt.T @ u.T)); R = vt.T @ np.diag([1, d]) @ u.T; k = (s * [1, d]).sum() / ((a - ca) ** 2).sum(); return k, R, cb - k * R @ ca
TW = {"253875244": (.49, -4.87), "253875245": (-1.88, -1.93), "253889752": (1.75, .72), "253898601": (-.22, 2.52), "253868802": (1.93, -2.9), "253898599": (1.2, 5.45), "253898600": (-2.45, 1.45)}
a = np.array(list(TW.values())); b = np.array([G[i][1].centroid.coords[0] for i in TW]); k, R, t = sim(a, b); r = np.linalg.norm(a @ R.T * k + t - b, axis=1); print("towers: scale %.3f turn %.1f deg residuals" % (k, np.degrees(np.arctan2(R[1, 0], R[0, 0]))), dict(zip([G[i][0] or i for i in TW], r.round(1))))
Z = np.load(W + "/raw.npz"); V, F = Z["V"].astype(float), Z["F"]; v = V[F]; n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); A = np.linalg.norm(n, axis=1); w = (np.abs(n[:, 2]) < .15 * A) & (A > 0); m = v.mean(1)[w][:, :2]
IDS = "253868802 253875243 253875244 253875245 253876966 253876968 253876969 253876971 253889752 253889753 253889754 253898597 253898599 253898600 253898601".split(); q = np.concatenate([np.array(G[i][1].exterior.segmentize(.4).coords) for i in IDS]); lab = np.concatenate([[i] * len(G[i][1].exterior.segmentize(.4).coords) for i in IDS])
for lim in (6, 5, 4, 3, 3, 2.5, 2.5, 2, 2, 2, 2, 2, 2): d, i = cKDTree(m @ R.T * k + t).query(q); g = d < lim; k, R, t = sim(m[i[g]], q[g])
print("walls: scale %.4f turn %.2f; OSM outline to the nearest wall: median %.2f m, 80%% %.2f m, used %d of %d" % (k, np.degrees(np.arctan2(R[1, 0], R[0, 0])), np.median(d), np.percentile(d, 80), g.sum(), len(q))); print({G[i][0] or i: round(float(np.median(d[lab == i])), 1) for i in IDS})
P = np.c_[V[:, :2] @ R.T * k + t, V[:, 2] * k]; r = rasterio.open(tif); print("gedtm", r.crs, r.res, r.shape); z = r.read(1).astype(float)
# ground: the lowest point in cells of 4 m, more than 8 m from every building
c = np.floor(P[:, :2] / 4).astype(int); u, inv = np.unique(c, axis=0, return_inverse=True); lo = np.full(len(u), np.inf); np.minimum.at(lo, inv.ravel(), P[:, 2]); ce = (u + .5) * 4; far = shapely.distance(shapely.unary_union([G[i][1] for i in IDS]), shapely.points(ce)) > 8
tr = Transformer.from_crs(3844, r.crs, always_xy=True); X, Y = tr.transform(*(ce + O).T); row, col = (np.asarray(Y) - r.transform.f) / r.transform.e - .5, (np.asarray(X) - r.transform.c) / r.transform.a - .5; ge = map_coordinates(z, [row, col], order=1) * (r.scales[0] if r.scales else 1); dz = (ge - lo)[far]; z0 = float(np.median(dz)); print("ground: %d cells, offset %.2f, spread 80%% %.1f m" % (far.sum(), z0, np.percentile(abs(dz - z0), 80)))
co = np.linalg.lstsq(np.c_[ce[far], np.ones(far.sum())], dz, rcond=None)[0]; print("slope difference to GEDTM30 %.1f deg" % np.degrees(np.hypot(*co[:2])))
M = np.zeros((3, 4)); M[:2, :2] = k * R; M[:2, 3] = t; M[2, 2] = k; M[2, 3] = z0; np.save(HERE + "/place.npy", M); json.dump({i: [n, np.round(np.array(g.exterior.coords), 2).tolist()] for i, (n, g) in G.items() if g.distance(shapely.Point(0, 0)) < 100}, open(HERE + "/osm.json", "w"), ensure_ascii=False)
Q = P[:, 2] + z0
for i in ("253875244", "253875245", "253889752", "253898601", "253868802", "253898599"):
    g = G[i][1]; s = shapely.contains_xy(g.buffer(1), *P[:, :2].T); o = shapely.contains_xy(g.buffer(4), *P[:, :2].T) & ~shapely.contains_xy(g.buffer(1.5), *P[:, :2].T); print(G[i][0], "top %.1f, lowest foot within 4 m %.1f, height %.1f" % (Q[s].max(), np.percentile(Q[o], 1), Q[s].max() - np.percentile(Q[o], 1)))
