"""Solve the reference views of Cetatea Râșnov together: fit.py [picture folder] -> fit.npz (cameras, 3D points).
Metres from the centre of the town scene (EPSG:3844, x east, y north). z: free, 0 = the ruined lower chapel.
Views: B3-B7 screenshots of one photogrammetry model (same lens, no distortion), B10 a photo. Measuring only: authors not known.
A point is read in pixels of an enlarged crop: OFF gives the crop offset and scale."""
import sys, numpy as np
from scipy.optimize import least_squares
OFF = {"B3": (450, 40, 1), "B4": (300, 200, 1), "B5": (550, 350, 1), "B6": (150, 220, 1), "B7": (700, 80, 1), "B10": (300, 220, 1.5)}
SIZE = {"B10": (1996, 1496)}
# name: (prior x, y or None, {view: (u, v)})
P = {
 "arms_apex": ((249, 11), dict(B3=(1467, 395), B4=(655, 80), B5=(1633, 222), B7=(703, 500), B6=(810, 190), B10=(915, 167))),
 "pent_apex": ((254, 44), dict(B3=(1293, 127), B4=(338, 75), B5=(1617, 87), B7=(903, 360), B6=(805, 288), B10=(530, 73))),
 "tri_apex": ((171, 27), dict(B3=(545, 587), B4=(1100, 420), B5=(580, 168), B7=(333, 280), B6=(1398, 153), B10=(972, 560))),
 "nhouse_e": (None, dict(B4=(487, 372), B5=(983, 101), B7=(643, 233))),
 "nhouse_w": (None, dict(B4=(553, 378), B5=(930, 98), B7=(605, 232), B3=(675, 232))),
 "spike": (None, dict(B3=(1000, 42), B4=(35, 260), B7=(961, 283), B6=(945, 475), B10=(92, 170))),
 "n1_low_e": (None, dict(B10=(553, 1085), B4=(1115, 812))),
 "n1_low_w": (None, dict(B10=(660, 1115), B4=(1190, 805))),
 "n1_top": (None, dict(B10=(740, 945), B4=(1180, 700))),
 "n2_e": (None, dict(B10=(988, 1200), B4=(1395, 775))),
 "n2_w": (None, dict(B10=(1172, 1240), B4=(1498, 765))),
 "n2_foot": (None, dict(B10=(1172, 1505), B4=(1505, 915))),
 "ne_ridge_w": (None, dict(B4=(810, 655), B3=(350, 405))),
 "ne_ridge_e": (None, dict(B4=(690, 600), B3=(475, 365))),
 "west_eave": (None, dict(B5=(243, 262), B3=(322, 920), B7=(160, 305))),
 "west_foot": (None, dict(B5=(240, 372), B3=(342, 1000), B7=(158, 368))),
 "west_ridge": (None, dict(B5=(247, 205), B3=(247, 845), B7=(165, 277), B10=(1435, 868))),
 "tri_eave": (None, dict(B5=(573, 233), B3=(580, 660), B7=(325, 321))),
 "tri_foot": (None, dict(B5=(573, 338), B3=(587, 748), B7=(325, 377))),
 "arms_eave": (None, dict(B5=(1670, 293), B7=(690, 552), B3=(1502, 455))),
 "sdoor": (None, dict(B5=(1120, 295), B3=(1088, 530), B7=(535, 445))),
 "sbreak": (None, dict(B5=(885, 230), B3=(843, 510))),
 "gate": ((265, -21), dict(B3=(1685, 790), B7=(605, 855), B4=(838, 195), B10=(1190, 378))),
 "chapel_s": ((340.5, 43.5), dict(B6=(250, 685), B3=(1615, 285))),
 "chapel_n": ((337, 53), dict(B6=(275, 730), B7=(1437, 877))),
 "apse": ((358, 53), dict(B6=(90, 805))),
 "but_e": ((339, 80), dict(B7=(1520, 765))),
 "but_w": ((334, 80), dict(B7=(1480, 745))),
 "barn_e": (None, dict(B4=(610, 272), B10=(580, 290))),
 "bell_ridge": (None, dict(B4=(800, 315), B5=(925, 175), B10=(765, 380))),
}
VERT = [("west_eave", "west_foot"), ("tri_eave", "tri_foot")]
V = list(OFF); N = list(P); ob = [(V.index(v), N.index(n), (u / OFF[v][2] + OFF[v][0], w / OFF[v][2] + OFF[v][1])) for n in N for v, (u, w) in P[n][1].items()]
vi, pi = np.array([o[0] for o in ob]), np.array([o[1] for o in ob]); uv = np.array([o[2] for o in ob]); W = np.array([SIZE.get(v, (2560, 1440)) for v in V], float); norm = np.ones(len(vi))


def project(C, f, k, X, w):
    """C: x, y, z, yaw (0 = north, clockwise), pitch down, roll."""
    d = X - C[..., :3]; a, p, r = C[..., 3], C[..., 4], C[..., 5]; sa, ca, sp, cp = np.sin(a), np.cos(a), np.sin(p), np.cos(p)
    x = d[..., 0] * ca - d[..., 1] * sa; h = d[..., 0] * sa + d[..., 1] * ca; z = h * cp - d[..., 2] * sp; y = -h * sp - d[..., 2] * cp      # y down in the picture
    u, v = x / z, y / z; u, v = u * np.cos(r) - v * np.sin(r), u * np.sin(r) + v * np.cos(r); q = 1 + k * (u * u + v * v)
    return np.stack([u * f * q + w[..., 0] / 2, v * f * q + w[..., 1] / 2], -1), z


def unpack(s): n = len(V); C = s[:6 * n].reshape(n, 6); f = s[6 * n:6 * n + 3]; k = s[6 * n + 3:6 * n + 5]; return C, np.array([{"B10": f[1], "B1": f[2]}.get(v, f[0]) for v in V]) * 1000, np.array([{"B10": k[0], "B1": k[1]}.get(v, 0) for v in V]), s[6 * n + 5:].reshape(-1, 3)


def res(s, full=False):
    C, f, k, X = unpack(s); q, z = project(C[vi], f[vi], k[vi], X[pi], W[vi]); r = (q - uv) / norm[:, None]
    if full: return r, X, C, f, k
    pr = [(X[N.index(n), :2] - P[n][0]) / 1.5 for n in N if P[n][0]]; ve = [(X[N.index(a), :2] - X[N.index(b), :2]) / .4 for a, b in VERT]; cz = [X[N.index(n), 2] / 1. for n in ("chapel_s", "chapel_n")]
    roll = [C[i, 5] / np.radians(.15 if v != "B10" else 1.) for i, v in enumerate(V)]
    return np.concatenate([(r / 5).ravel(), np.minimum(z, 0) * 10, np.ravel(pr), np.ravel(ve), np.array(cz) * .7, roll, k * 5])


def start(v, C): return [C[0], C[1], C[2], np.radians(C[3]), np.radians(C[4]), np.radians(C[5]) if len(C) > 5 else 0.]
S0 = dict(B3=(130, -130, 150, 25, 40), B4=(130, 190, 140, 150, 35), B5=(170, -190, 50, 10, 8), B6=(350, 200, 130, 235, 35), B7=(400, -110, 110, 300, 25), B10=(60, 100, 100, 118, 35))
if __name__ == "__main__":
    x0 = np.concatenate([np.ravel([start(v, S0[v]) for v in V]), [2.2, 1.4, .7], [0, 0], np.ravel([[*(P[n][0] or (190, 40)), 25.] for n in N])]); best = None
    rng = np.random.default_rng(1)
    for t in range(5):
        x = x0.copy()
        if t: x[:6 * len(V)] += (rng.normal(0, 1, (len(V), 6)) * [40, 40, 25, .25, .12, 0]).ravel()
        s = least_squares(res, x, loss="soft_l1", x_scale="jac", max_nfev=300)
        if best is None or s.cost < best.cost: best = s; print(t, round(s.cost, 1), flush=True)
    r, X, C, f, k = res(best.x, True)
    for i, v in enumerate(V): e = np.hypot(*r[vi == i].T); print(v, "camera", C[i, :3].round(0), "yaw/pitch/roll", np.degrees(C[i, 3:]).round(1), "f", f[i].round(0), "k", k[i].round(3), "rms px", np.sqrt((e ** 2).mean()).round(1), "worst", N[pi[vi == i][e.argmax()]], e.max().round(1))
    for n, x in zip(N, X): print(f"{n:12s}", x.round(1), "views", len(P[n][1]), "prior", P[n][0])
    np.savez_compressed("fit.npz", C=C, f=f, k=k, X=X, views=V, names=N, size=W)
    for i, v in enumerate(V):
        if v != "x": print(v, {N[p]: tuple(int(q) for q in d) for p, d in zip(pi[vi == i], r[vi == i]) if np.hypot(*d) > 6})
    if len(sys.argv) > 1:
        from PIL import Image, ImageDraw
        for i, v in enumerate(V):
            im = Image.open(f"{sys.argv[1]}/{v}.png").convert("RGB"); d = ImageDraw.Draw(im); q, z = project(C[i], f[i], k[i], X, W[i])
            for n, (a, b), zz in zip(N, q, z):
                if zz > 0: d.ellipse([a - 5, b - 5, a + 5, b + 5], outline=(255, 0, 255), width=2); d.text((a + 6, b - 6), n, fill=(255, 0, 255))
            for (a, b) in uv[vi == i]: d.line([(a - 8, b), (a + 8, b)], fill=(0, 255, 255), width=2); d.line([(a, b - 8), (a, b + 8)], fill=(0, 255, 255), width=2)
            im.save(f"{sys.argv[1]}/o{v}.png")
