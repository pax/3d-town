"""overlay.py <picture folder> <out folder>: the visible edges of the model over the solved photos, and the distance between corners of the model and the same corners read on the photos.
The pictures are for checking only: do not publish them."""
import sys, numpy as np, fit, build
from PIL import Image
from measure import C, V, SZ, pix
# names of the corners read in fit.py -> where that corner is about in the model; the check takes the nearest vertex of the mesh, not these numbers
Q = dict(TW_ball=(-8.75, 4.2, 25.82), TN_ball=(12.55, 4.2, 25.82), TE_ball=(12.55, -8.95, 25.82), TS_ball=(-8.75, -8.95, 25.82), cap_N=(10.95, 3.15, 23.84), cap_S=(-7.15, -7.85, 23.84), cap_E=(10.95, -7.85, 23.84), cap_W=(-7.15, 3.15, 23.84), ridge_NE=(6.2, -2.35, 25.95), ridge_SW=(-2.4, -2.35, 25.95),
         ver_W_top=(-18.2, 11.15, 7.52), ver_W_slate=(-18.7, 11.6, 6.15), ver_W_foot=(-18.1, 11., .56), ver_ret=(-18.7, 5.4, 6.15), horn_f=(-24.7, 2.9, 16.72), horn_s=(-24.7, -7.2, 16.72), pav_c_f=(-25.25, 1.8, 14.6), pav_c_s=(-25.25, -6.1, 14.6), pav_win=(-24.2, -2.15, 11.9), balc_f=(-25.13, -.32, 4.1), balc_s=(-25.13, -3.98, 4.1),
         fin_f=(-24.2, 5.2, -.5), fin_s=(-24.2, -9.5, 0), ann_f=(-23.4, 6.05, 10.95), ann_l=(-18.6, 6.05, 10.95), ann_r=(-23.4, 2.9, 10.95), pb_f=(-23.3, 3.35, 14.75), cS_eave=(-19.2, -16.35, 12.95), cS_floor=(-19.2, -16.35, 5.95), cS_foot=(-18.7, -15.85, .2), cI_foot=(-10.35, -15.85, .2), cA_eave=(-10.85, -21.4, 12.95), cA_floor=(-10.85, -21.4, 5.95), cA_foot=(-10.35, -20.9, .2), cB_eave=(14.65, -21.4, 12.95), cB_foot=(14.15, -20.9, .2), box_top=(22.05, -20.05, 10.92), box_foot=(22.05, -20.05, .2), rN_foot=(30.15, 4.4, 0), rN_corn=(30.75, 5., 6.15), rE_foot=(30.15, -9.4, .2), gab_top=(22., -2.3, 19.), gab_r=(21.9, 5.6, 15.5), fin_ball=(27.5, 5.35, 11.3), fin_ball2=(27.5, -9.15, 11.3), dome=(21.9, -2.3, 14.65), hall_win=(1.9, 5.7, 14.2), bayN_l=(15.3, 6.15, 14.45), bayN_r=(21.3, 6.15, 14.45), bayS_l=(-11.5, 6.15, 14.45), bayS_r=(-18., 6.15, 14.45))


def raster(v, T, scale):
    """Depth and face number per pixel."""
    i = V.index(v); w, h = (SZ[i] * scale).astype(int); q, z = pix(v, T.reshape(-1, 3)); q = q.reshape(-1, 3, 2) * scale; z = z.reshape(-1, 3); D = np.full((h, w), 1e9); I = np.full((h, w), -1)
    for k in np.flatnonzero((z > 1).all(1) & (q[..., 0].max(1) > 0) & (q[..., 0].min(1) < w) & (q[..., 1].max(1) > 0) & (q[..., 1].min(1) < h)):
        a, b, c = q[k]; d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9: continue
        x0, y0 = np.maximum(np.floor(q[k].min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(q[k].max(0)).astype(int), (w - 1, h - 1)); X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); u = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / d; t = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / d; m = (u >= -1e-6) & (t >= -1e-6) & (u + t <= 1 + 1e-6); iz = 1 / z[k, 0] + u * (1 / z[k, 1] - 1 / z[k, 0]) + t * (1 / z[k, 2] - 1 / z[k, 0]); s = D[y0:y1 + 1, x0:x1 + 1]; m &= 1 / np.maximum(iz, 1e-9) < s; s[m] = 1 / iz[m]; I[y0:y1 + 1, x0:x1 + 1][m] = k
    return D, I


if __name__ == "__main__":
    build.parts.clear(); build.veranda(); build.hall(); build.turrets(); build.bays(); build.pavilion(); build.annexes(); build.sea_wing(); build.restaurant()
    T = np.concatenate([t for p in build.parts.values() for t, _ in p]); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; tot = []; X = T.reshape(-1, 3)
    for k, p in Q.items():
        f = '_foot' in k or k[:4] == 'fin_' and 'ball' not in k; w = np.array([1, 1, 0 if f else 1.]); d = np.linalg.norm((X - p) * w, axis=1); j = d.argmin(); Q[k] = np.where(w > 0, X[j], p)      # a foot: the upright edge, at the height of the pavement
        if d[j] > .3: print(f"  {k}: the nearest vertex is {d[j]:.2f} m from the expected corner", X[j].round(2))
    for v in (sys.argv[3].split(",") if len(sys.argv) > 3 else V):
        i = V.index(v); s = min(2., 2000 / SZ[i].max()); D, I = raster(v, T, s); im = Image.open(f"{sys.argv[1]}/{v[1:]}.png").convert("RGB"); im = im.resize(D.shape[::-1], 3); a = np.array(im); E = np.zeros(D.shape, bool); ok = I >= 0
        for ax in (0, 1):
            A, B = (slice(None, -1), slice(None)) if ax == 0 else (slice(None), slice(None, -1)), (slice(1, None), slice(None)) if ax == 0 else (slice(None), slice(1, None)); e = (ok[A] != ok[B]) | (ok[A] & ok[B] & ((np.abs(D[A] - D[B]) > .5) | ((n[I[A]] * n[I[B]]).sum(-1) < .8))); E[A] |= e
        a[E] = (255, 0, 200); Image.fromarray(a).save(f"{sys.argv[2]}/over-{v}.jpg", quality=88); r = []
        for k, p in Q.items():
            if v not in fit.P[k][1]: continue
            q, z = pix(v, np.array(p, float)); d = np.hypot(*(q - fit.P[k][1][v])); r.append((d, d * z / C[i][6] / SZ[i][0], k))
        px, m = np.array([k[:2] for k in r]).T; tot += [(k[1], k[2], v) for k in r]; print(f"{v}: {len(r)} corners, median {np.median(px):.1f} px = {np.median(m):.2f} m, 90 % under {np.quantile(m, .9):.2f} m, worst", sorted(((round(float(k[1]), 2), k[2]) for k in r), reverse=True)[:5])
    m = np.array([t[0] for t in tot]); print(f"all: {len(m)} readings, median {np.median(m):.2f} m, 90 % under {np.quantile(m, .9):.2f} m")
