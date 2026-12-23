"""The parts of the photo model (build.py) moved onto the scan: fit_scan.py <work folder>. Writes scan-fit.json: for each part a shift, a stretch and a slope; build_scan.py uses them.

p' = p + t + M (p - c), without a lean of the walls (M[0:2, 2] = 0). Each step pairs the samples of a part with the nearest scan point whose surface looks the same way (point to plane, soft L1)."""
import sys, json, numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
import build, kit
from kit import parts
SKIP = ("flag_cloth", "flag", "terrace", "well")
W = sys.argv[1]; z = np.load(W + "/scan.npz"); X, F = z["X"].astype(float), z["F"]; v = X[F[::3]]; N = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); a = np.linalg.norm(N, axis=1); ok = a > 1e-7; C, N = v.mean(1)[ok], N[ok] / a[ok, None]
LIM = np.array([9, 9, 9, .3, .1, .1, .3, .08, .08, .18]); KN = 3.0; T = cKDTree(np.c_[C, N * KN])                                    # six numbers: place and direction; 3 m equals one radian


def sample(tris, n=6000):
    t = np.concatenate([np.asarray(t, float).reshape(-1, 3, 3) for t, _ in tris]); m = trimesh.Trimesh(t.reshape(-1, 3), np.arange(len(t) * 3).reshape(-1, 3), process=False); p, f = trimesh.sample.sample_surface(m, n, seed=1); return p, m.face_normals[f]


def move(q, P, c):
    d = P - c; return P + q[:3] + np.c_[d[:, 0] * q[3] + d[:, 1] * q[4], d[:, 0] * q[5] + d[:, 1] * q[6], d @ q[7:10]]


def solve(P, n, q, c, reach, its, reg):
    for i in range(its):
        Y = move(q, P, c); d, j = T.query(np.c_[Y, n * KN], workers=4); k = d < max(reach * .88 ** i, .9); G, M, B = P[k], N[j[k]], C[j[k]]; w = 1 / np.sqrt(max(k.sum(), 1))
        q = least_squares(lambda q: np.r_[((move(q, G, c) - B) * M).sum(1) * w, reg * q[3:9], 12 * reg * q[9:]], q, loss="soft_l1", f_scale=.15 * w, max_nfev=8, bounds=(-LIM, LIM)).x
    Y = move(q, P, c); d, j = T.query(np.c_[Y, n * KN], workers=4); return q, abs(((Y - C[j]) * N[j]).sum(1)), d


if __name__ == "__main__":
    build.main_block(); build.towers(); build.annex(); build.long_house(); build.ring_houses(); [build.bastion(k) for k in build.BAST]; build.terraces(); S = {k: sample(t) for k, t in parts.items() if k not in SKIP}
    P, n = (np.concatenate([S[k][i] for k in S]) for i in (0, 1)); r = np.random.default_rng(1).choice(len(P), 20000, replace=False); c0 = P.mean(0); g, e, _ = solve(P[r], n[r], np.zeros(10), c0, 5, 16, .02); print("whole model: shift", g[:3].round(2), "slope deg", np.degrees(g[7:9]).round(2), "height x %.3f" % (1 + g[9]), "median %.2f p90 %.2f" % tuple(np.percentile(e, (50, 90)))); out = {"all": [c0.round(4).tolist(), g.round(6).tolist()]}
    for k, (p, m) in S.items():
        u = p[:, 2] > np.quantile(p[:, 2], .12); p, m = p[u], m[u]                    # the feet stand in the ground: no scan surface there
        b = move(g, p, c0); c = b.mean(0); e0 = solve(b, m, np.zeros(10), c, 3, 0, 1)[1]; q, e, d = solve(b, m, np.zeros(10), c, 3.5, 26, .12); out[k] = [c.round(4).tolist(), q.round(6).tolist()]
        print("%-15s median %.2f -> %.2f  p80 %.2f -> %.2f | shift %s stretch %s" % (k, np.median(e0), np.median(e), np.percentile(e0, 80), np.percentile(e, 80), q[:3].round(2), q[[3, 6, 9]].round(3)))
    json.dump(out, open("scan-fit.json", "w"), indent=0)
