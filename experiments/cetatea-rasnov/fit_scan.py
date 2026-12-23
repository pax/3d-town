"""Fit the heights of build.py to the placed scan: fit_scan.py <placed.npy> <raw.npz>. Writes scan-fit.json (the plane that build.py adds) and prints what remains for each part."""
import json, sys, numpy as np, shapely
from scipy.ndimage import maximum_filter
import build
P = np.load(sys.argv[1]).astype(float); F = np.load(sys.argv[2])["F"].astype(int); m = P[F].mean(1); m = np.concatenate([m, P]); s = .5; x0, y0 = -110., -110.
H = np.full((440, 700), np.nan); i, j = ((m[:, 1] - y0) / s).astype(int), ((m[:, 0] - x0) / s).astype(int); k = (i >= 0) & (j >= 0) & (i < 440) & (j < 700); o = np.argsort(m[k, 2]); H[i[k][o], j[k][o]] = m[k, 2][o]            # the highest surface of each cell
def scan(x, y): i, j = ((np.asarray(y) - y0) / s).astype(int), ((np.asarray(x) - x0) / s).astype(int); ok = (i >= 0) & (j >= 0) & (i < 440) & (j < 700); r = np.full(len(i), np.nan); r[ok] = H[i[ok], j[ok]]; return r
if __name__ == "__main__":
    A = build.build(); D = {}; top = np.full(H.shape, -99.)
    S = {}
    for n, ps in A.items():
        t = np.concatenate([a for a, _ in ps]); N = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ar = np.linalg.norm(N, axis=1) / 2; up = (N[:, 2] / np.maximum(2 * ar, 1e-9) > .5) & (ar > .3); t, ar = t[up], ar[up]
        if not len(t): continue
        q = np.repeat(np.arange(len(t)), np.clip((ar * 6).astype(int), 1, 400)); r = np.random.default_rng(0).random((len(q), 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]; p = t[q, 0] + r[:, :1] * (t[q, 1] - t[q, 0]) + r[:, 1:] * (t[q, 2] - t[q, 0]); S[n] = p; i, j = ((p[:, 1] - y0) / s).astype(int), ((p[:, 0] - x0) / s).astype(int); k = (i >= 0) & (j >= 0) & (i < 440) & (j < 700); np.maximum.at(top, (i[k], j[k]), p[k, 2])
    for n, p in S.items():        # only the surfaces that are the highest of the model at their place
        i, j = ((p[:, 1] - y0) / s).astype(int).clip(0, 439), ((p[:, 0] - x0) / s).astype(int).clip(0, 699); v = p[:, 2] > top[i, j] - .4; d = scan(*p[v, :2].T) - p[v, 2]; k = np.isfinite(d); D[n] = np.c_[p[v][k], d[k]]
    old = build.PLANE; X = np.concatenate([D[n] for n in D if n not in ("surface", "sign") and len(D[n])]); X = X[shapely.contains_xy(build.RP.buffer(2), X[:, 0], X[:, 1])]; c = np.array([np.median(X[:, 3]), 0, 0]); B = np.c_[np.ones(len(X)), X[:, :2]]
    for lim in (6, 4, 3, 2, 1.5, 1.5, 1.5): e = np.abs(X[:, 3] - B @ c) < lim; c = np.linalg.lstsq(B[e], X[e, 3], rcond=None)[0]
    print("plane to add: %.2f m, %.2f and %.2f degrees; kept %d%%" % (c[0], *np.degrees(c[1:]), 100 * e.mean()))
    if "--write" in sys.argv: json.dump([round(float(a + b), 5) for a, b in zip(old, c)], open("scan-fit.json", "w"))
    for n in sorted(D):
        d = D[n]
        if len(d) > 12: r = d[:, 3] - (c[0] + d[:, :2] @ c[1:] if "--write" in sys.argv else 0); print("%-16s %5d  median %5.1f  80%% within %4.1f" % (n, len(d), np.median(r), np.percentile(np.abs(r - np.median(r)), 80)))
