"""overlay.py <picture folder> <out folder> [views]: the visible edges of the model over the solved pictures, to check the fit.
The pictures are for checking only: do not publish them."""
import os, sys, numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as R
import build
from fit import project
from measure import CAM


def raster(c, T, w, h):
    """Depth and face number per pixel."""
    X = T.reshape(-1, 3); q = project(c, X).reshape(-1, 3, 2); z = R.from_rotvec(c[:3]).apply(X - c[3:6])[:, 2].reshape(-1, 3); D = np.full((h, w), 1e9); I = np.full((h, w), -1)
    for k in np.flatnonzero((z > 1).all(1) & (q[..., 0].max(1) > 0) & (q[..., 0].min(1) < w) & (q[..., 1].max(1) > 0) & (q[..., 1].min(1) < h)):
        a, b, e = q[k]; d = (b[0] - a[0]) * (e[1] - a[1]) - (b[1] - a[1]) * (e[0] - a[0])
        if abs(d) < 1e-9: continue
        x0, y0 = np.maximum(np.floor(q[k].min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(q[k].max(0)).astype(int), (w - 1, h - 1)); U, V = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        u = ((U - a[0]) * (e[1] - a[1]) - (V - a[1]) * (e[0] - a[0])) / d; t = ((b[0] - a[0]) * (V - a[1]) - (b[1] - a[1]) * (U - a[0])) / d; m = (u >= -1e-6) & (t >= -1e-6) & (u + t <= 1 + 1e-6); iz = 1 / z[k, 0] + u * (1 / z[k, 1] - 1 / z[k, 0]) + t * (1 / z[k, 2] - 1 / z[k, 0]); s = D[y0:y1 + 1, x0:x1 + 1]; m &= 1 / np.maximum(iz, 1e-9) < s; s[m] = 1 / iz[m]; I[y0:y1 + 1, x0:x1 + 1][m] = k
    return D, I


if __name__ == "__main__":
    build.build(); T = np.concatenate([t for p in build.parts.values() for t, _ in p]); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
    for v in sys.argv[3:] or list(CAM):
        im = Image.open(os.path.join(sys.argv[1], v + ".jpg")).convert("RGB"); a = np.array(im); D, I = raster(CAM[v], T, *im.size); ok = I >= 0; E = np.zeros(D.shape, bool)
        for A, B in (((slice(None, -1), slice(None)), (slice(1, None), slice(None))), ((slice(None), slice(None, -1)), (slice(None), slice(1, None)))):
            E[A] |= (ok[A] != ok[B]) | (ok[A] & ok[B] & ((np.abs(D[A] - D[B]) > 1.) | ((n[I[A]] * n[I[B]]).sum(-1) < .8)))
        a[E] = (0, 255, 255); Image.fromarray(a).save(os.path.join(sys.argv[2], "over-%s.jpg" % v), quality=88); print(v)
