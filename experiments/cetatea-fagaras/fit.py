"""Solve the reference views together: one pinhole camera for each (pose, focal length, principal point) and the 3D points.
fit.py <folder of the resized pictures> -> fit.npz. points.json: pixel points and priors. O is EPSG:3844 (498092, 482829)."""
import json, os, sys, numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
HERE = os.path.dirname(os.path.abspath(__file__))


def size(ref, v):
    from PIL import Image
    return Image.open(os.path.join(ref, v + ".jpg")).size


def project(c, X):
    """c: rotation vector, camera position, focal, cx, cy -> pixels."""
    p = R.from_rotvec(c[:3]).apply(np.atleast_2d(X) - c[3:6])
    return c[6] * p[:, :2] / p[:, 2:] + c[7:9]


def start(az, el, d, w, h):
    a, e = np.radians(az), np.radians(el); pos = d * np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])
    fwd = -pos / np.linalg.norm(pos); right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); down = np.cross(fwd, right)
    return np.r_[R.from_matrix(np.array([right, down, fwd])).as_rotvec(), pos, 1.6 * w, w / 2, h / 2]


if __name__ == "__main__":
    J = json.load(open(os.path.join(HERE, "points.json"))); ref = sys.argv[1]; names = list(J["world"]); V = list(J["views"])
    used = [n for n in names if any(n in J["views"][v]["pts"] for v in V)]; P0 = np.array([J["world"][n][:3] for n in used], float); SG = [J["world"][n][3:] for n in used]
    C0, sz = [], []
    for v in V: w, h = size(ref, v); sz.append((w, h)); C0.append(start(J["views"][v]["az"], J["views"][v]["el"], J["views"][v]["d"], w, h))
    obs = [(i, used.index(n), np.array(p, float)) for i, v in enumerate(V) for n, p in J["views"][v]["pts"].items()]

    def res(z):
        C = z[:len(V) * 9].reshape(-1, 9); X = z[len(V) * 9:].reshape(-1, 3); r = []
        for i, k, p in obs: r += list((project(C[i], X[k])[0] - p) / 4.0)
        for X_, p0, s in zip(X, P0, SG): r += [(X_[j] - p0[j]) / s[j] for j in range(3) if s[j] is not None]
        for c, (w, h) in zip(C, sz): r += [(c[7] - w / 2) / (.08 * w), (c[8] - h / 2) / (.08 * h), np.log(max(c[6], 1.) / (1.6 * w)) / .6]
        return np.array(r)
    z = np.r_[np.ravel(C0), P0.ravel()]
    sol = least_squares(res, z, loss="soft_l1", x_scale="jac", max_nfev=400)
    C = sol.x[:len(V) * 9].reshape(-1, 9); X = sol.x[len(V) * 9:].reshape(-1, 3)
    for i, v in enumerate(V):
        e = [(used[k], np.round(project(C[i], X[k])[0] - p, 1).tolist()) for j, k, p in obs if j == i]
        rms = np.sqrt(np.mean([np.sum(np.square(d)) for _, d in e])); el = np.degrees(np.arcsin(C[i, 5] / np.linalg.norm(C[i, 3:6]))); az = np.degrees(np.arctan2(C[i, 3], C[i, 4])) % 360
        print(v, "rms %.1f px  az %.0f el %.0f d %.0f f %.0f c (%.0f, %.0f)" % (rms, az, el, np.linalg.norm(C[i, 3:6]), *C[i, 6:]), " ".join("%s%s" % (n, d) for n, d in e if np.hypot(*d) > 7))
    for n, x, p in zip(used, X, P0): print("%-7s" % n, np.round(x, 1), "moved", np.round(x - p, 1))
    # pictures that only check the model (a real photograph): the camera alone is solved, against the points of the bundle
    Cx, Vx = list(C), list(V)
    for v, J_ in J.get("check", {}).items():
        w, h = size(ref, v); c0 = start(J_["az"], J_["el"], J_["d"], w, h); Q = np.array([X[used.index(n)] for n in J_["pts"]]); p = np.array(list(J_["pts"].values()), float)
        s = least_squares(lambda c: np.r_[((project(c, Q) - p) / 4).ravel(), (c[7:9] - [w / 2, h / 2]) / (.02 * w)], c0, loss="soft_l1", x_scale="jac"); d = project(s.x, Q) - p
        print("check", v, "rms %.1f px  az %.0f el %.0f" % (np.sqrt((d ** 2).sum(1).mean()), np.degrees(np.arctan2(*s.x[3:5])) % 360, np.degrees(np.arcsin(s.x[5] / np.linalg.norm(s.x[3:6])))), {n: np.round(e, 1).tolist() for n, e in zip(J_["pts"], d)}); Cx.append(s.x); Vx.append(v)
    np.savez(os.path.join(HERE, "fit.npz"), views=Vx, cameras=Cx, names=used, points=X)
