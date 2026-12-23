"""Heights from the solved views: a ray through a pixel meets the vertical face over a mapped line. z in metres above the lower chapel, after the tilt correction.
TILT: the solve leaves the east-west tilt open (+-7 m at the west end cost almost nothing). The mountain ridges behind B10 fit GLO-30 with the scene
turned by 3 to 4 deg (near hill: 2 deg); GLO-30 minus the solve gives 3.5 deg on the upper ward. Used: 3 deg about (340, 48), along the view of B10."""
import numpy as np, fit
Z = np.load("fit.npz", allow_pickle=True); C, F, K, SZ, V = Z["C"], Z["f"], Z["k"], Z["size"], list(Z["views"]); TILT = np.tan(np.radians(3.)); U = np.array([.952, -.306]); O = np.array([340, 48])
def lift(p): p = np.array(p, float); p[..., 2] += TILT * ((p[..., :2] - O) @ U); return p      # solve -> true
def drop(p): p = np.array(p, float); p[..., 2] -= TILT * ((p[..., :2] - O) @ U); return p      # true -> solve
def pix(v, p): i = V.index(v); return fit.project(C[i], F[i], K[i], drop(p), SZ[i])
def ray(v, uv):
    i = V.index(v); o = fit.OFF[v]; x, y = (uv[0] / o[2] + o[0] - SZ[i][0] / 2) / F[i], (uv[1] / o[2] + o[1] - SZ[i][1] / 2) / F[i]; r = C[i][5]; x, y = x * np.cos(r) + y * np.sin(r), -x * np.sin(r) + y * np.cos(r)
    a, p = C[i][3], C[i][4]; h = np.cos(p) - y * np.sin(p); z = -np.sin(p) - y * np.cos(p); return C[i][:3], np.array([x * np.cos(a) + h * np.sin(a), -x * np.sin(a) + h * np.cos(a), z])
def on_line(v, uv, line, nth=0):
    o, d = ray(v, uv); L = np.array(line, float); hit = []
    for a, b in zip(L, L[1:]):
        M = np.array([d[:2], a - b]).T
        if abs(np.linalg.det(M)) < 1e-9: continue
        t, s = np.linalg.solve(M, a - o[:2])
        if t > 0 and -.02 <= s <= 1.02: hit.append((t, lift(o + d * t)))
    return sorted(hit, key=lambda h: h[0])[nth][1] if len(hit) > nth else None
def on_level(v, uv, z):
    o, d = ray(v, uv); t = 1.
    for _ in range(30): q = lift(o + d * t); t += (z - q[2]) / d[2]
    return lift(o + d * t)
