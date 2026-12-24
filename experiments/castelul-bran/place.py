"""place.py <work folder>: scale, turn and place of the levelled scan (lev.npz of scan.py) from the OSM outline of the castle (relation 3300200) -> place.json.
The fit lays the plan of the red roofs of the scan on the OSM outline and makes the overlap (IoU) as large as possible, from 54 starts.
A first fit of the walls of the scan to the outline gave a wrong minimum (33.2 m per unit, turn 96 degrees, the round tower 8 m from its circle). Do not use it again."""
import json, os, sys, numpy as np, shapely
from scipy.ndimage import binary_closing, binary_opening, label, map_coordinates
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
W = sys.argv[1]
Z = np.load(W + "/lev.npz")
V, F, C = Z["V"].astype(float), Z["F"], Z["C"].astype(float)
# points on the triangles, in proportion to the area
T = V[F]
n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
area = np.linalg.norm(n, axis=1)
rs = np.random.default_rng(0)
i = np.repeat(np.arange(len(F)), np.clip((area / area.sum() * 4e6).astype(int), 1, 500))
u = rs.random((len(i), 2))
u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]
P = T[i, 0] + u[:, :1] * (T[i, 1] - T[i, 0]) + u[:, 1:] * (T[i, 2] - T[i, 0])
c = C[i]
red = (c[:, 0] > c[:, 1] * 1.12) & (c[:, 0] > c[:, 2] * 1.12) & (P[:, 2] > 1.7)
ST, X0, Y0, N = .008, -1.2, -1.8, 350
M = np.zeros((N, N), bool)
M[((P[red, 1] - Y0) / ST).astype(int), ((P[red, 0] - X0) / ST).astype(int)] = 1
M = binary_opening(binary_closing(M, iterations=2))
lab = label(M)[0]
M = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1
pts = np.argwhere(M)[:, ::-1] * ST + [X0 + ST / 2, Y0 + ST / 2]
ways = json.load(open(HERE + "/osm.json"))["ways"]
G = ways["relation/3300200"]["geom"][0]
poly = shapely.Polygon(G["pts"], G["holes"])
S = .4
X, Y = np.meshgrid(np.arange(-60, 50, S), np.arange(-35, 60, S))
Q = np.c_[X.ravel(), Y.ravel()][shapely.contains_xy(poly, X, Y).ravel()]


def turn(d):
    c, s = np.cos(d), np.sin(d)
    return np.array([[c, -s], [s, c]])


def cost(p):
    d, k, tx, ty = p
    q = (Q - [tx, ty]) @ turn(d) / k
    hit = map_coordinates(M.astype(float), [(q[:, 1] - Y0) / ST - .5, (q[:, 0] - X0) / ST - .5], order=1) > .5
    both = hit.sum() * S * S
    return -both / (len(Q) * S * S + M.sum() * ST * ST * k * k - both)


res = []
for deg in range(0, 360, 20):
    for k in (26, 31, 36):
        d = np.radians(deg)
        p = np.array([d, k, *(Q.mean(0) - k * turn(d) @ pts.mean(0))])
        r = minimize(cost, p, method="Nelder-Mead", options=dict(initial_simplex=p + np.vstack([np.zeros(4), np.diag([.15, 3, 4, 4])]), maxiter=300, xatol=1e-3))
        res.append((r.fun, list(r.x)))
res.sort()
f, (d, k, tx, ty) = res[0]
R, t = turn(d), np.array([tx, ty])
print("scale %.2f m/unit, turn %.1f deg, shift %s, IoU %.3f" % (k, np.degrees(d) % 360, t.round(2), -f))
other = next(r for r in res if abs((np.degrees(r[1][0] - d) + 180) % 360 - 180) > 15)
print("best fit with another turn: %.1f deg, IoU %.3f" % (np.degrees(other[1][0]) % 360, -other[0]))
# features that the fit did not use: the centre of four parts of the scan against the OSM parts (by eye in the plan of the scan, file units)
mid = lambda k: np.array(shapely.Polygon(ways[k]["geom"][0]["pts"]).centroid.coords[0])
feats = [("round tower", (.01, .15), "way/394381215"), ("domed turret", (-.555, -.37), "way/394381218")]
res_f = {}
for name, p, key in feats:
    q = k * R @ p + t
    res_f[name] = float(np.linalg.norm(q - mid(key)))
    print("%s: %.1f m from %s" % (name, res_f[name], key))
# outline to the nearest near-vertical triangle of the scan above the rock
wall = (np.abs(n[:, 2]) < .2 * area) & (area > 0) & (T.mean(1)[:, 2] > 1.75) & (T.mean(1)[:, 2] < 2.15)
from scipy.spatial import cKDTree
B = np.concatenate([np.array(shapely.LineString(r).segmentize(.5).coords) for r in (G["pts"], *G["holes"])])
dist = cKDTree(T.mean(1)[wall, :2] @ R.T * k + t).query(B)[0]
print("OSM outline to the nearest wall of the scan: median %.2f m, 80%% %.2f m" % (np.median(dist), np.percentile(dist, 80)))
json.dump(dict(k=round(float(k), 3), turn=round(float(np.degrees(d) % 360), 2), R=R.round(6).tolist(), t=t.round(3).tolist(), iou=round(float(-f), 3), outline_median_m=round(float(np.median(dist)), 2), outline_p80_m=round(float(np.percentile(dist, 80)), 2), features_m={a: round(b, 2) for a, b in res_f.items()}), open(HERE + "/place.json", "w"), indent=1)
