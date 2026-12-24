"""fit_photo.py <work folder> <photos.json> : solves one pinhole camera for each photo against points of the scan.
photos.json names, for each photo, pixel pairs: [pixel in a render of the scan with a known camera, pixel in the photo]. The script casts the render pixel on the scan to get the 3D point.
The camera position in metres, against the geotag of the photo, is the second check of the scale of place.json."""
import json, os, sys, numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from pyproj import Transformer

HERE = os.path.dirname(os.path.abspath(__file__))
W = sys.argv[1]
Z = np.load(W + "/lev.npz")
V, F = Z["V"].astype(float), Z["F"]
A, E1, E2 = V[F[:, 0]], V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]
J = json.load(open(HERE + "/place.json"))
R, k, t = np.array(J["R"]), J["k"], np.array(J["t"])
O = np.array(json.load(open(HERE + "/osm.json"))["o"])


def look(pos, target):
    f = np.subtract(target, pos)
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1])
    r /= np.linalg.norm(r)
    return r, np.cross(r, f), f


def cast(o, d):
    p = np.cross(d, E2)
    det = (E1 * p).sum(1)
    det[np.abs(det) < 1e-14] = 1e-14
    s = o - A
    u = (s * p).sum(1) / det
    q = np.cross(s, E1)
    v = (q @ d) / det
    dist = (E2 * q).sum(1) / det
    ok = (u >= 0) & (v >= 0) & (u + v <= 1) & (dist > 0)
    return o + d * dist[ok].min()


def solve(ph):
    r, u, f = look(ph["render"]["pos"], ph["render"]["target"])
    w, h, fov = ph["render"]["w"], ph["render"]["h"], ph["render"]["fov"]
    foc = h / 2 / np.tan(np.radians(fov) / 2)
    X = np.array([cast(np.array(ph["render"]["pos"], float), (f + r * (a[0] - w / 2) / foc - u * (a[1] - h / 2) / foc) / np.linalg.norm(f + r * (a[0] - w / 2) / foc - u * (a[1] - h / 2) / foc)) for a, _ in ph["points"]])
    x = np.array([b for _, b in ph["points"]], float)
    c = np.array(ph["size"]) / 2

    def proj(p, X):
        cam = Rotation.from_rotvec(p[:3]).apply(X - p[3:6])
        return c + p[6] * cam[:, :2] / cam[:, 2:]

    r0, u0, f0 = look(ph["render"]["pos"], ph["render"]["target"])
    p0 = np.r_[Rotation.from_matrix([r0, -u0, f0]).as_rotvec(), ph["render"]["pos"], ph["size"][0] * 1.2]
    scales = [.1, .1, .1, .3, .3, .3, 200]
    if "focal" in ph:                       # the focal length is in the EXIF data of the file: solve only the pose, from a start beside the render camera
        start = R.T @ (np.array(ph["start"][:2]) - t) / k
        p0[3:6] = np.r_[start, ph["start"][2] / k + 1.675]
        r1, u1, f1 = look(p0[3:6], ph["render"]["target"])
        p0[:3] = Rotation.from_matrix([r1, -u1, f1]).as_rotvec()
        sol = least_squares(lambda p: (proj(np.r_[p, ph["focal"]], X) - x).ravel(), p0[:6], loss="soft_l1", f_scale=4, x_scale=scales[:6])
        sol.x = np.r_[sol.x, ph["focal"]]
    else:
        sol = least_squares(lambda p: (proj(p, X) - x).ravel(), p0, loss="soft_l1", f_scale=4, x_scale=scales)
    res = np.linalg.norm(proj(sol.x, X) - x, axis=1)
    if "--points" in sys.argv:
        for q, e in zip(X, res):
            print("  point", np.r_[k * R @ q[:2] + t, k * (q[2] - 1.675)].round(2), "residual %.1f px" % e)
    pos = sol.x[3:6]
    q = k * R @ pos[:2] + t
    geo = np.array(Transformer.from_crs(4326, 3844, always_xy=True).transform(ph["geotag"][1], ph["geotag"][0])) - O
    g = np.load(HERE + "/terrain.npz")
    from scipy.ndimage import map_coordinates
    ground = float(map_coordinates(g["h"], [[(q[1] + 1000) / 10], [(q[0] + 1000) / 10]], order=1)[0])
    mid = X.mean(0)
    mid_m = np.r_[k * R @ mid[:2] + t]
    d_fit, d_geo = np.linalg.norm(q - mid_m), np.linalg.norm(geo - mid_m)
    print("%s: %d points, residual median %.1f px, max %.1f px; focal %.0f px" % (ph["name"], len(x), np.median(res), res.max(), sol.x[6]))
    print("  camera at %s m, geotag at %s m, difference %.1f m" % (q.round(1), geo.round(1), np.linalg.norm(q - geo)))
    print("  distance to the points: %.1f m fitted, %.1f m from the geotag (ratio %.2f); camera height in scan units %.3f, ground there %.1f m a.s.l." % (d_fit, d_geo, d_geo / d_fit, pos[2], ground))
    return dict(name=ph["name"], pos_lev=pos.round(5).tolist(), rotvec=sol.x[:3].round(6).tolist(), focal=round(float(sol.x[6]), 1), size=ph["size"], residual_median_px=round(float(np.median(res)), 2), distance_fit_m=round(float(d_fit), 1), distance_geotag_m=round(float(d_geo), 1), ground_asl=round(ground, 1))


json.dump([solve(p) for p in json.load(open(sys.argv[2]))], open(HERE + "/cameras.json", "w"), indent=1)
