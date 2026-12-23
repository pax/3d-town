"""The hill and the town around the scan: around.py <work folder>. Writes site/around-2.glb and site/trees-2.json.

As build.py, but the ground comes from the scan (relief.npz, build_scan.py) up to its edge, and from GEDTM30 beyond, moved so that both agree on the ring where they meet.
The colour of the ground near the scan continues the colours at its edge, so that a path does not stop there."""
import sys, json, numpy as np, shapely
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import cKDTree
import build, kit
from kit import parts, export
from fit_scan import move
W = sys.argv[1]; r = np.load("relief.npz"); x0, y0, st = r["x0y0step"]; Z = r["out"].astype(float); q = np.load(W + "/rim.npz"); D = q["D"]; dx, dy, ds = q["x0y0step"]; Image.MAX_IMAGE_PIXELS = None
pad = 160; Zp = np.pad(Z, pad, constant_values=np.nan); ok = np.isfinite(Zp); dist, idx = distance_transform_edt(~ok, return_indices=True); dist = dist * st; Zf = Zp[tuple(idx)]; Zs = np.where(ok, Zf, gaussian_filter(Zf, 6)); Zs = Zf + (Zs - Zf) * np.clip(dist / 5, 0, 1); ax = (y0 + st * (np.arange(Zp.shape[0]) - pad), x0 + st * (np.arange(Zp.shape[1]) - pad))
fz, fd = (RegularGridInterpolator(ax, A, bounds_error=False, fill_value=None) for A in (Zs, dist)); fD = RegularGridInterpolator((dy + ds * (np.arange(D.shape[1]) + .5), dx + ds * (np.arange(D.shape[0]) + .5)), D.T, bounds_error=False, fill_value=0.)
jj, ii = np.nonzero(ok & (distance_transform_edt(ok) * st < 3)); rx, ry = ax[1][ii], ax[0][jj]; OFF = float(np.median(build.dem(rx, ry) - Zp[jj, ii])); print("GEDTM30 against the scan at its edge: %.2f m, spread %.2f m" % (OFF, np.std(build.dem(rx, ry) - Zp[jj, ii])))


def hill(x, y):
    """The ground outside the walls: the scan up to its edge, GEDTM30 from 48 m further on."""
    sh = np.shape(x); x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); p = np.stack([np.clip(y, ax[0][0], ax[0][-1]), np.clip(x, ax[1][0], ax[1][-1])], -1); d = np.where((abs(p[..., 0] - y) < 1e-9) & (abs(p[..., 1] - x) < 1e-9), fd(p), 99.); a = build.smooth(d / 48); return (fz(p) * (1 - a) + (build.dem(x, y) - OFF) * a).reshape(sh)


def out(x, y): x, y = np.asarray(x, float), np.asarray(y, float); return hill(x, y) - .03 - .9 * np.clip((fD(np.stack([y, x], -1)).reshape(x.shape) - .5) / 1.5, 0, 1)


build._out = out; build._far = RegularGridInterpolator((build.RINGS, build.ANG), out(build._r * np.cos(build._a), build._r * np.sin(build._a)), bounds_error=False, fill_value=None); FORT0 = build.FORT; build.COURTP, build.MOUND = shapely.box(-3, -3, 3, 3), shapely.box(-1, -1, 1, 1); kit.ground = build.ground
TREES = [t for t in json.load(open("scan-trees.json")) if not (-24 < t[0] < -20 and t[1] < -28)]   # that one hides the flag mast; the photos show a shrub there
FIT = json.load(open("scan-fit.json")); c0, g = map(np.array, FIT["all"])


def rim_colours():
    """Mean texture colour of the ground along the edge of the scan."""
    P, U, R, N = (np.fromfile(W + "/d." + f, "<f4") for f in ("pos", "uv", "rim", "nor")); P = P.reshape(-1, 3); U = U.reshape(-1, 2); k = (R > .4) & (R < 3) & (N.reshape(-1, 3)[:, 1] > .6); im = np.asarray(Image.open("site/atlas-4k.webp").convert("RGB")); c = im[np.clip((U[k, 1] * 4096).astype(int), 0, 4095), np.clip((U[k, 0] * 4096).astype(int), 0, 4095)].astype(float); xy = np.c_[P[k, 0], -P[k, 2]]; t = cKDTree(xy); s = np.random.default_rng(1).choice(len(xy), 6000, replace=False); m = np.array([c[i].mean(0) for i in t.query_ball_point(xy[s], .9)]); m = m / 255; l = m @ [.3, .59, .11]; m = (l[:, None] + (m - l[:, None]) * .8) * [1.05, 1., .93]; return xy[s], 255 * np.clip(m, 0, 1) ** 2.2 * 1.12   # linear, with the colour change of scan.js


def apron(wide=14., cell=3.):
    """The fine ground for the town scene: grass and paths round the walls, its outer edge under the town terrain. Returns the part, its outline and the lowered heights for the town terrain."""
    from scipy.ndimage import minimum_filter
    m = np.pad(ok, 0) | (dist < wide); g = shapely.unary_union([shapely.box(ax[1][i] - st / 2, ax[0][a] - st / 2, ax[1][b - 1] + st / 2, ax[0][a] + st / 2) for a in range(m.shape[0]) for e in [np.flatnonzero(np.diff(np.r_[0, m[a].astype(int), 0]))] for i, b in zip(e[::2], e[1::2])]).buffer(3).buffer(-3).simplify(.6); inner = FORT0.buffer(-1.2); pv = build.paved(); P = []; x0_, y0_, x1, y1 = g.bounds; ring = g.exterior
    for reg, c in ((g.difference(inner).difference(pv), "grass"), (g.difference(inner).intersection(pv), "path")):
        T = [np.array(t.exterior.coords)[:3] for x in np.arange(x0_, x1, cell) for y in np.arange(y0_, y1, cell) for h in [reg.intersection(shapely.box(x, y, x + cell, y + cell))] if h.area > .01 for h in getattr(h, "geoms", [h]) if h.geom_type == "Polygon" for t in shapely.constrained_delaunay_triangles(h).geoms]; T = np.array(T); z = hill(T[..., 0], T[..., 1]) - 1.8 * np.clip(1 - shapely.distance(shapely.points(T[..., 0], T[..., 1]), ring) / 2.5, 0, 1)
        t = np.dstack([T, z[..., None]]); w = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2] < 0; t[w] = t[w][:, ::-1]; P.append((t, c))
    X, Y = np.meshgrid(ax[1], ax[0]); H = np.where(m | (dist < wide + 15), hill(X, Y), np.nan); k = int(14.2 / st); L = minimum_filter(np.where(np.isfinite(H), H, 99.), size=2 * k + 1) - .4; L[~m] = np.nan; q = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0)); L = L[q[0][0]:q[0][-1] + 1, q[1][0]:q[1][-1] + 1]; return P, np.array(ring.coords)[:-1], (ax[1][q[1][0]], ax[0][q[0][0]], st, L)


if __name__ == "__main__":
    build.main_block(); build.towers(); build.annex(); build.long_house(); build.ring_houses(); [build.bastion(k) for k in build.BAST]; build.terraces(); [parts.pop(k) for k in list(parts) if k not in ("flag", "flag_cloth")]
    for k in parts: parts[k] = [(move(g, t.reshape(-1, 3), c0).reshape(-1, 3, 3), h) for t, h in parts[k]]
    f = np.concatenate([t.reshape(-1, 3) for t, _ in parts["flag"]]); b = f[f[:, 2] < f[:, 2].min() + .3].mean(0); dz = float(build.ground(b[0], b[1])) - .3 - b[2]; print("flag mast moved by %.2f m" % dz)
    for k in parts: parts[k] = [(t + [0, 0, dz], h) for t, h in parts[k]]
    build.town(); build.terrain(); xy, m = rim_colours(); T = cKDTree(xy)
    for i, (t, c) in enumerate(parts["ground"]):
        p = t.reshape(-1, 3); d, j = T.query(p[:, :2], k=6); w = np.clip(1 - d.mean(1) / 26, 0, 1)[:, None] ** 1.5; parts["ground"][i] = (t, (np.asarray(c, float).reshape(-1, 3) * (1 - w) + m[j].mean(1) * w).reshape(-1, 3, 3))
    export("site/around-2.glb"); build.trees("site/trees-2.json", [(x, y, h, 0) for x, y, z, h, w in TREES])
    t = json.load(open("site/trees-2.json"))
    for a, s in zip(t, TREES): a[2] = s[2]
    t = [a for i, a in enumerate(t) if i < len(TREES) or not (4 < a[0] < 48 and -98 < a[1] < -38)]                    # the slope in front of the gate holds low scrub only (photo 10)
    json.dump(t, open("site/trees-2.json", "w"), separators=(",", ":"))
