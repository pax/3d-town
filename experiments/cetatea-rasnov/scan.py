"""The photogrammetry scan "Cetatea Rasnov - Rasnov citadel - Romania" by Popa Cristian Vlad (Sketchfab, CC BY 4.0) in the frame of this model.
scan.py <raw.npz from monument_kit/glb.py>: level by the plumb walls, scale, yaw and shift by the OSM outlines, height by the terrain of the open meadow. Writes scan-place.npz."""
import os, sys, numpy as np, shapely
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def level(V, F):
    v = V[F]; n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); A = np.linalg.norm(n, axis=1); n /= np.maximum(A, 1e-12)[:, None]; m = v.mean(1); up = np.array([0, 1., 0]); ok = (m[:, 1] > np.percentile(m[:, 1], 55))
    for lim in (.3, .2, .12, .08, .08, .08):         # the walls stand plumb on the average: the up direction is normal to their normals
        k = ok & (np.abs(n @ up) < lim); w, e = np.linalg.eigh((n[k] * A[k, None]).T @ n[k]); up = e[:, 0] * np.sign(e[1, 0])
    print("lean of the file %.2f degrees, %d wall triangles" % (np.degrees(np.arccos(up[1])), k.sum())); return up


def rot(up): x = np.cross([0, 0, -1.], up) * -1; x = np.cross(up, [0, 0, 1.]); x /= np.linalg.norm(x); y = np.cross(up, x); return np.array([x, y, up])


def sim2(a, b):
    ca, cb = a.mean(0), b.mean(0); H = (a - ca).T @ (b - cb); u, s, vt = np.linalg.svd(H); d = np.sign(np.linalg.det(vt.T @ u.T)); R = vt.T @ np.diag([1, d]) @ u.T; k = (s * [1, d]).sum() / ((a - ca) ** 2).sum(); return k, R, cb - k * R @ ca


if __name__ == "__main__":
    import build; from shapely.geometry import Polygon
    Z = np.load(sys.argv[1]); V, F = Z["V"].astype(float), Z["F"].astype(np.int64); up = level(V, F); R3 = rot(up); X = V @ R3.T
    pick = np.array([[-51.8, -66.3], [-32.9, -83.4], [6.5, -36.6], [37.3, -33.2]]); y = np.array([-10., -14, -22, -22]); src = np.array([[a, h, b] for (a, b), h in zip(pick, y)]) @ R3.T; dst = np.array([[259.3, 43.6], [252.8, 10.2], [170.6, 27.7], [138, 13]]) - build.O
    k, R, t = sim2(src[:, :2], dst); print("start: scale %.4f, residuals" % k, np.linalg.norm(src[:, :2] @ R.T * k + t - dst, axis=1).round(1))
    # wall triangles against the OSM outlines (without the shift that build.py adds)
    v = X[F]; n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); A = np.linalg.norm(n, axis=1); w = (np.abs(n[:, 2]) < .15 * A) & (A > 0); m = v.mean(1)[w][:, :2]
    lines = [np.array(Polygon(np.array(build.W[i]["geom"][0]["pts"]) - build.O).exterior.segmentize(.4).coords) for i in build.W if "building" in build.W[i]["tags"] and len(build.W[i]["geom"][0]["pts"]) > 3 and Polygon(build.RING).buffer(6).contains(shapely.Point(np.mean(np.array(build.W[i]["geom"][0]["pts"]) - build.O, 0)))]; q = np.concatenate(lines); print("OSM outlines", len(lines), "points", len(q))
    for lim in (6, 5, 4, 3, 3, 2.5, 2.5, 2, 2, 2, 2, 2, 2, 2):
        tr = cKDTree(m @ R.T * k + t); d, i = tr.query(q); g = d < lim; k, R, t = sim2(m[i[g]], q[g])
    print("scale %.4f; OSM outline to the nearest wall: median %.2f m, 80%% %.2f m, used %d of %d" % (k, np.median(d), np.percentile(d, 80), g.sum(), len(q)))
    P = np.c_[X[:, :2] @ R.T * k + t, X[:, 2] * k]; me = Polygon(np.array([(285, 20), (330, 20), (330, 60), (285, 60)]) - build.O); s = shapely.contains_xy(me, P[:, 0], P[:, 1]); dz = build.town(P[s, 0], P[s, 1]) - P[s, 2]; z0 = float(np.median(dz)); print("meadow: %d points, height difference to GEDTM30 spread %.2f m" % (s.sum(), np.percentile(np.abs(dz - z0), 80)))
    c = np.linalg.lstsq(np.c_[P[s, :2], np.ones(s.sum())], dz, rcond=None)[0]; print("meadow slope difference %.2f degrees" % np.degrees(np.hypot(*c[:2]))); M = np.zeros((3, 4)); M[:2, :3] = k * R @ R3[:2]; M[:2, 3] = t; M[2, :3] = k * R3[2]; M[2, 3] = z0
    np.save(HERE + "/scan-place.npy", M); np.save(os.path.dirname(sys.argv[1]) + "/placed.npy", (V @ M[:, :3].T + M[:, 3]).astype("f4"))
