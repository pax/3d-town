"""Solve the reference photos together: one pinhole camera for each (pose, focal length) and the 3D points of points.py.
fit.py -> fit.npz. O = EPSG:3844 (595559, 683629); z = 0 the grass of the inner courtyard. The pictures are not in git."""
import os, numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
from PIL import Image
from points import VIEWS, WORLD, PTS, pixel
HERE = os.path.dirname(os.path.abspath(__file__)); REF = "/Users/pax/xdev/l/3d-town/tmp/images/suceava"


def project(c, X):
    """c: rotation vector, camera position, focal, cx, cy -> pixels."""
    p = R.from_rotvec(c[:3]).apply(np.atleast_2d(X) - c[3:6])
    return c[6] * p[:, :2] / p[:, 2:] + c[7:9]


def start(az, el, d, w, h):
    a, e = np.radians(az), np.radians(el); pos = d * np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])
    fwd = -pos / np.linalg.norm(pos); right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); down = np.cross(fwd, right)
    return np.r_[R.from_matrix(np.array([right, down, fwd])).as_rotvec(), pos, 1.3 * max(w, h), w / 2, h / 2]


if __name__ == "__main__":
    V = list(VIEWS); names = list(WORLD); P0 = np.array([WORLD[n][:3] for n in names], float); SG = [WORLD[n][3:] for n in names]
    C0, sz = [], []
    for v in V: w, h = Image.open(os.path.join(REF, VIEWS[v][0])).size; sz.append((w, h)); C0.append(start(*VIEWS[v][3], w, h))
    obs = [(i, names.index(n), np.array(pixel(v, p))) for i, v in enumerate(V) for n, p in PTS[v].items()]

    def res(z):
        C = z[:len(V) * 9].reshape(-1, 9); X = z[len(V) * 9:].reshape(-1, 3); r = []
        for i, k, p in obs: r += list((project(C[i], X[k])[0] - p) / (3.0 * sz[i][0] / 1000))
        for X_, p0, s in zip(X, P0, SG): r += [(X_[j] - p0[j]) / s[j] for j in range(3) if s[j] is not None]
        for c, (w, h) in zip(C, sz): r += [(c[7] - w / 2) / (.04 * w), (c[8] - h / 2) / (.04 * h), np.log(max(c[6], 1.) / (1.3 * max(w, h))) / .5]
        return np.array(r)
    z = np.r_[np.ravel(C0), P0.ravel()]
    sol = least_squares(res, z, loss="soft_l1", x_scale="jac", max_nfev=600)
    C = sol.x[:len(V) * 9].reshape(-1, 9); X = sol.x[len(V) * 9:].reshape(-1, 3)
    for i, v in enumerate(V):
        e = [(names[k], np.round(project(C[i], X[k])[0] - p, 1).tolist()) for j, k, p in obs if j == i]
        rms = np.sqrt(np.mean([np.sum(np.square(d)) for _, d in e])); pos = C[i, 3:6]
        print(v, "rms %.1f px of %d  az %.0f el %.0f d %.0f f %.0f" % (rms, sz[i][0], np.degrees(np.arctan2(pos[0], pos[1])) % 360, np.degrees(np.arcsin(pos[2] / np.linalg.norm(pos))), np.linalg.norm(pos), C[i, 6]), " ".join("%s%s" % (n, d) for n, d in e if np.hypot(*d) > 9 * sz[i][0] / 1000))
    for n, x, p in zip(names, X, P0): print("%-8s" % n, np.round(x, 1), "moved", np.round(x - p, 1))
    np.savez(os.path.join(HERE, "fit.npz"), views=V, cameras=C, names=names, points=X)
