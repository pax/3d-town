"""Solve four pictures of the cathedral together with a symmetric model of its main points: one pinhole camera for each.
fit_cathedral.py <folder of the resized pictures> -> cathedral.npz. cathedral.json: pixel points and priors.
Local frame: x along the nave to the east (the apse), y north, z up; the origin is on the ground, at the middle of the OSM outline.
The plan of the ground corners comes from OSM and gives the scale. Heights are free, with weak priors."""
import json, os, sys, numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
from fit import project, size, start
HERE = os.path.dirname(os.path.abspath(__file__))


def points(P, c):
    """The 3D points from the parameters P, for the camera c (the silhouette of a dome depends on the view)."""
    u, a = P["u"], P["a"]; X = dict(MC=(u, 0, P["top"]), MB=(u, 0, P["base"]), GE=(P["uE"], 0, P["gE"]), GW=(P["uW"], 0, P["gW"]), GS=(u, -P["v"], P["gS"]), GN=(u, P["v"], P["gS"]), AF=(P["ua"], 0, P["ha"]),
                                     SE=(14.4, -16.5, 0), NE=(14.4, 16.5, 0), SW=(-15.0, -16.0, 0), NW=(-15.0, 16.3, 0), KN=(P["uk"], P["vk"], P["hk"]), KS=(P["uk"], -P["vk"], P["hk"]))
    for n, (su, sv) in dict(ne=(1, 1), nw=(-1, 1), se=(1, -1), sw=(-1, -1)).items(): X["C" + n] = (u + su * a, sv * a, P["tc"]); X["S" + n] = (u + su * a, sv * a, P["ts"])
    d = np.array([u - c[3], -c[4]]); d /= np.linalg.norm(d); right = np.array([d[1], -d[0]]) * P["r"]
    X["DL"] = (u - right[0], -right[1], P["zw"]); X["DR"] = (u + right[0], right[1], P["zw"])
    return X


if __name__ == "__main__":
    J = json.load(open(os.path.join(HERE, "cathedral.json"))); ref = sys.argv[1]; names = list(J["params"]); V = list(J["views"])
    P0 = np.array([J["params"][n][0] for n in names], float); S = np.array([J["params"][n][1] for n in names], float)
    C0, sz = [], []
    for v in V:
        w, h = size(ref, v); sz.append((w, h)); o = J["views"][v]; c = start(o["az"], o["el"], o["d"], w, h)
        target = np.array([0, 0, 20.]); c[3:6] += target; c[6] = o.get("f", 1.6) * w; C0.append(c)

    def res(z):
        C = z[:len(V) * 9].reshape(-1, 9); P = dict(zip(names, z[len(V) * 9:])); r = []
        for c, v, (w, h) in zip(C, V, sz):
            X = points(P, c)
            for n, p in J["views"][v]["pts"].items(): r += list((project(c, np.array(X[n]))[0] - p) / 4.0)
            r += [(c[7] - w / 2) / (.1 * w), (c[8] - h / 2) / (J["views"][v].get("cy", .12) * h), np.log(max(c[6], 1.) / (J["views"][v].get("f", 1.6) * w)) / .5]
            if "z" in J["views"][v]: r.append((c[5] - J["views"][v]["z"][0]) / J["views"][v]["z"][1])
        return np.array(r + list((z[len(V) * 9:] - P0) / S))
    sol = least_squares(res, np.r_[np.ravel(C0), P0], loss="soft_l1", x_scale="jac", max_nfev=600)
    C = sol.x[:len(V) * 9].reshape(-1, 9); P = dict(zip(names, sol.x[len(V) * 9:]))
    for c, v in zip(C, V):
        X = points(P, c); e = {n: np.round(project(c, np.array(X[n]))[0] - p, 1) for n, p in J["views"][v]["pts"].items()}
        print(v, "rms %.1f px  az %.0f d %.0f z %.0f f %.0f" % (np.sqrt(np.mean([d @ d for d in e.values()])), np.degrees(np.arctan2(c[3], c[4])) % 360, np.linalg.norm(c[3:5]), c[5], c[6]), " ".join("%s%s" % (n, d.tolist()) for n, d in e.items() if np.hypot(*d) > 8))
    print({n: round(float(x), 1) for n, x in P.items()})
    np.savez(os.path.join(HERE, "cathedral.npz"), views=V, cameras=C, names=names, params=[P[n] for n in names])
