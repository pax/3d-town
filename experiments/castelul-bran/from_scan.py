"""from_scan.py <work folder>: what build.py takes from the placed scan -> from-scan.npz (derived from a CC BY-SA 4.0 work, see LICENSE.md).
<work folder> holds lev.npz of scan.py. Kept: the plane of each roof face of plan.py, the height of chimneys and turrets, the top of the scan near the walls,
and the rock and grass below the walls as a simplified mesh with a few flat colours. No texture and no raw scan data is kept."""
import json, os, struct, subprocess, sys, numpy as np, shapely
from scipy.ndimage import map_coordinates, distance_transform_edt, minimum_filter
from scipy.spatial import cKDTree
import plan

HERE = os.path.dirname(os.path.abspath(__file__))
W = sys.argv[1]
J = json.load(open(HERE + "/place.json"))
R, k, t = np.array(J["R"]), J["k"], np.array(J["t"])
FLOOR = 1.675          # the floor of the inner court, file units: z = 0 of the model
Z = np.load(W + "/lev.npz")
V, F, C = Z["V"].astype(float), Z["F"].astype(np.int64), Z["C"].astype(float)
V = np.c_[V[:, :2] @ R.T * k + t, (V[:, 2] - FLOOR) * k]
T = V[F]
n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
area = np.linalg.norm(n, axis=1) / 2
n /= np.maximum(2 * area, 1e-12)[:, None]
rs = np.random.default_rng(0)
i = np.repeat(np.arange(len(F)), np.clip((area * 40).astype(int), 1, 2000))
u = rs.random((len(i), 2))
u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]
P = T[i, 0] + u[:, :1] * (T[i, 1] - T[i, 0]) + u[:, 1:] * (T[i, 2] - T[i, 0])
NZ = n[i, 2]
out = {}

# ---- the roof faces: z = a x + b y + c, by least squares with a falling limit
planes = {}
for name, (_, faces) in plan.BLOCKS.items():
    for f, q in faces.items():
        g = shapely.Polygon(q)
        inner = g.buffer(-.25) if g.buffer(-.25).area > 1 else g
        m = shapely.contains_xy(inner, P[:, 0], P[:, 1]) & (NZ > .3) & (NZ < .97)
        X, z = np.c_[P[m, :2], np.ones(m.sum())], P[m, 2]
        # start from the densest height band: the roof, not the ground of a gap
        best, c = 0, None
        for _ in range(300):
            s = rs.choice(len(z), 3, replace=False)
            try:
                cc = np.linalg.solve(X[s], z[s])
            except np.linalg.LinAlgError:
                continue
            if np.hypot(*cc[:2]) > 4:
                continue
            e = np.abs(X @ cc - z) < .3
            score = e.sum() * (1 + .02 * np.median(z[e]))
            if score > best:
                best, c = score, cc
        for lim in (.5, .35, .25, .25):
            e = np.abs(X @ c - z) < lim
            c = np.linalg.lstsq(X[e], z[e], rcond=None)[0]
        planes[name + "." + f] = c
        zs = c[0] * q[:, 0] + c[1] * q[:, 1] + c[2]
        print("%-22s %6d points, %3.0f%% within 0.3 m, slope %2.0f deg, z %.1f to %.1f" % (name + "." + f, m.sum(), 100 * (np.abs(X @ c - z) < .3).mean(), np.degrees(np.arctan(np.hypot(*c[:2]))), zs.min(), zs.max()))
out["planes"] = json.dumps({a: b.round(5).tolist() for a, b in planes.items()})

# ---- the highest point of the scan in cells of 0.5 m (walls stop 1 m below what is just outside them)
ST, X0, Y0, NX, NY = .5, -55., -25., 180, 150
top = np.full((NY, NX), -99.)
ix, iy = ((P[:, 0] - X0) / ST).astype(int), ((P[:, 1] - Y0) / ST).astype(int)
ok = (ix >= 0) & (iy >= 0) & (ix < NX) & (iy < NY)
np.maximum.at(top, (iy[ok], ix[ok]), P[ok, 2])
out["top"] = top.astype("f4")
out["top_grid"] = np.array([X0, Y0, ST])


def highest(x, y, r, q=98):
    m = np.hypot(P[:, 0] - x, P[:, 1] - y) < r
    return float(np.percentile(P[m, 2], q)) if m.any() else 0.


out["chimneys"] = np.array([highest(x, y, .45) for _, x, y in plan.CHIMNEYS], "f4")
c = plan.ROUND_TOWER["c"]
out["round_apex"] = highest(*c, .5, 99)
ring = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1])
m = (ring > plan.ROUND_TOWER["r_roof"] - .35) & (ring < plan.ROUND_TOWER["r_roof"] - .05) & (NZ > .2)
out["round_eave"] = float(np.median(P[m, 2]))
out["turrets"] = np.array([highest(*d["c"], .5, 99) for d in plan.TURRETS], "f4")
out["bastion_eave"] = np.array([highest(*(p + (np.array([-24., 18.]) - p) / np.linalg.norm(np.array([-24., 18.]) - p) * .6), .5, 70) for p in plan.BASTION], "f4")
print("round tower eave %.1f apex %.1f; turrets %s; bastion eave %s" % (out["round_eave"], out["round_apex"], out["turrets"].round(1), out["bastion_eave"].round(1)))

# ---- rock and grass: the scan below the walls
feet = shapely.unary_union([shapely.Polygon(q) for _, faces in plan.BLOCKS.values() for q in faces.values()] + [shapely.Polygon(plan.BASTION), shapely.Point(plan.ROUND_TOWER["c"]).buffer(3.4)]).buffer(.3).buffer(-.3)
keep_in = feet.buffer(-.7)
inside = shapely.unary_union([feet, shapely.Polygon(plan.COURT), shapely.Polygon(plan.WELL)]).buffer(.8).buffer(-.8)
# the wall base round the castle: the lowest top of the scan 0.5 to 1.3 m outside the outline
edge = np.concatenate([np.array(shapely.LineString(g.exterior.coords).segmentize(.5).coords) for g in getattr(inside, "geoms", [inside])])
ET = cKDTree(edge)
base = np.full(len(edge), 99.)
for d in (.7, 1.3):
    for j, p in enumerate(edge):
        for a in np.arange(0, 2 * np.pi, np.pi / 8):
            q = p + d * np.array([np.cos(a), np.sin(a)])
            if not inside.contains(shapely.Point(q)):
                v = top[int((q[1] - Y0) / ST), int((q[0] - X0) / ST)]
                if v > -90:
                    base[j] = min(base[j], v)
base[base > 90] = 0
M = T.mean(1)
pts = shapely.points(M[:, :2])
inn = shapely.contains(inside, pts)
dist = shapely.distance(inside.boundary, pts) * np.where(inn, -1, 1)
near = ET.query(M[:, :2])[1]
zb = base[near]
low = M[:, 2] < np.minimum(zb + 2.5, 3.0)
rock = np.where(dist > 1.2, M[:, 2] < 4.0, np.where(dist > -.9, low, False))
# the scaffold of the south front (in the video of 2024 or so): flatten what stands in this region to the ground
SCAF = shapely.Polygon([(-4.5, -1.5), (8.5, 2.0), (12.5, -2.5), (3.0, -11.5), (-6.0, -8.0)])
scaf = shapely.contains(SCAF, pts)
ground_s = np.percentile(M[scaf, 2], 8)
rock &= ~(scaf & (M[:, 2] > ground_s + 3.5))
rock &= ~(shapely.contains(shapely.Polygon(plan.WELL), pts) | (shapely.contains(shapely.Polygon(plan.COURT).buffer(1.5), pts) & (M[:, 2] > -3)))
use = F[rock]
ids, inv = np.unique(use, return_inverse=True)
RV, RF = V[ids].copy(), inv.reshape(-1, 3)
sc = shapely.contains_xy(SCAF, RV[:, 0], RV[:, 1])
RV[sc, 2] = np.minimum(RV[sc, 2], ground_s + .25 * np.maximum(RV[sc, 2] - ground_s, 0))
_, first, weld = np.unique(np.round(RV, 2), axis=0, return_index=True, return_inverse=True)
RV, RF = RV[first], weld.ravel()[RF]
RF = RF[(RF[:, 0] != RF[:, 1]) & (RF[:, 1] != RF[:, 2]) & (RF[:, 0] != RF[:, 2])]


def glb(path, P, T):
    a, b = P.astype("<f4"), T.astype("<u4").tobytes()
    j = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)], meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), indices=1)])], buffers=[dict(byteLength=a.nbytes + len(b))],
             bufferViews=[dict(buffer=0, byteLength=a.nbytes), dict(buffer=0, byteOffset=a.nbytes, byteLength=len(b))], accessors=[dict(bufferView=0, componentType=5126, count=len(a), type="VEC3", min=a.min(0).tolist(), max=a.max(0).tolist()), dict(bufferView=1, componentType=5125, count=T.size, type="SCALAR")])
    h = json.dumps(j).encode()
    h += b" " * (-len(h) % 4)
    open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(h) + a.nbytes + len(b)) + struct.pack("<II", len(h), 0x4E4F534A) + h + struct.pack("<II", a.nbytes + len(b), 0x004E4942) + a.tobytes() + b)


glb(W + "/rock-cut.glb", RV, RF)
ROCK_N = 9000
subprocess.run(["npx", "-y", "gltfpack@0.22", "-i", W + "/rock-cut.glb", "-o", W + "/rock-low.glb", "-si", "%.5f" % (ROCK_N / len(RF)), "-se", "1", "-noq", "-kn"], check=True, env=dict(os.environ, npm_config_cache=W + "/npm"), stdout=subprocess.DEVNULL)
f = open(W + "/rock-low.glb", "rb")
f.read(12)
h = struct.unpack("<II", f.read(8))[0]
j = json.loads(f.read(h))
f.read(8)
D = f.read()


def acc(i, w):
    a = j["accessors"][i]
    v = j["bufferViews"][a["bufferView"]]
    d = np.dtype({5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]])
    return np.ndarray((a["count"], w), d, D, v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride") or d.itemsize * w, d.itemsize))


p = j["meshes"][0]["primitives"][0]
nd = next(d for d in j["nodes"] if "mesh" in d)
assert not {"matrix", "rotation"} & set(nd)
L = acc(p["attributes"]["POSITION"], 3).astype(float) * nd.get("scale", 1) + nd.get("translation", 0)
low_t = L[acc(p["indices"], 1).reshape(-1, 3).astype(np.int64)]
# the colour of each new triangle: the median of the scan colours near it, then rock or grass
src = cKDTree(M[rock])
s = np.concatenate([low_t.mean(1)] + [(low_t[:, a] * 2 + low_t[:, (a + 1) % 3]) / 3 for a in range(3)])
d, q = src.query(s, 8)
col = np.median(C[rock][q].reshape(4, len(low_t), 8, 3).transpose(1, 0, 2, 3).reshape(len(low_t), 32, 3), 1)
print("rock: %d triangles -> %d; new surface to the scan: median %.2f m, 95%% %.2f m" % (len(RF), len(low_t), np.median(d[:, 0]), np.percentile(d[:, 0], 95)))
green = (col[:, 1] > col[:, 0] * 1.02) & (col[:, 1] > col[:, 2] * 1.06)
lum = col @ [.3, .6, .1]
cls = np.where(green, 3 + np.digitize(lum, np.percentile(lum[green], [33, 66])), np.digitize(lum, np.percentile(lum[~green], [30, 70])))
out["rock"] = low_t.astype("f4")
out["rock_class"] = cls.astype("u1")

# ---- the ground: the lowest point of the scan in cells of 2 m, for the terrain round the rock
gs, gx0, gy0, gn = 2., -56., -34., 56
lo = np.full((gn, gn), np.inf)
ix, iy = ((V[:, 0] - gx0) / gs).astype(int), ((V[:, 1] - gy0) / gs).astype(int)
ok = (ix >= 0) & (iy >= 0) & (ix < gn) & (iy < gn)
np.minimum.at(lo, (iy[ok], ix[ok]), V[ok, 2])
out["ground"] = np.where(np.isfinite(lo), lo, np.nan).astype("f4")
out["ground_grid"] = np.array([gx0, gy0, gs])
np.savez_compressed(HERE + "/from-scan.npz", **out)
print("from-scan.npz", os.path.getsize(HERE + "/from-scan.npz") // 1024, "KB")
