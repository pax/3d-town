"""build.py <work folder>: the placed scan as a mesh landmark of Hunedoara (docs/specs/mesh-landmarks.md).
Cut to the castle, its rock and the entrance bridge; simplified by gltfpack; one photo colour for each triangle, 48 colours in all; a skirt at the cut; the ground of the scan goes into the town terrain."""
import json, os, struct, subprocess, sys, numpy as np, shapely
from scipy.spatial import cKDTree
from scipy.cluster.vq import kmeans2
from scipy.ndimage import distance_transform_edt, grey_opening, gaussian_filter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../../pipeline"); from pipeline.meshes import write_mesh
W, N = sys.argv[1], 40000; Z = np.load(W + "/raw.npz"); M = np.load(HERE + "/place.npy"); V = Z["V"].astype(float) @ M[:, :3].T + M[:, 3]; F, C = Z["F"].astype(np.int64), Z["C"].astype(float); DATUM = 264.5     # the court
G = {k: shapely.Polygon(p) for k, (n, p) in json.load(open(HERE + "/osm.json")).items()}
IDS = "253868802 253875243 253875244 253875245 253876966 253876968 253876969 253876970 253876971 253889752 253889753 253889754 253898597 253898598 253898599 253898600 253898601 253898603".split()
B = shapely.unary_union([G[i] for i in IDS]); BRIDGE = shapely.LineString([(-3, 24), (-18.5, 63)]).buffer(3.2)
HULL = shapely.unary_union([B.buffer(9).buffer(-5), B.convex_hull.intersection(B.buffer(14)), BRIDGE]); HULL = shapely.Polygon(HULL.buffer(1).buffer(-1).exterior).simplify(.5)
# weld by position, cut
_, i, inv = np.unique(np.round(V, 3), axis=0, return_index=True, return_inverse=True); V = V[i]; F = inv.ravel()[F]; m = V[F].mean(1); scan = shapely.concave_hull(shapely.MultiPoint(m[::300, :2]), .1); HULL = HULL.intersection(scan.buffer(-1.5)); HULL = max(getattr(HULL, "geoms", [HULL]), key=lambda g: g.area)
k = shapely.contains_xy(HULL, *m[:, :2].T) & (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); T, TC, TM = F[k], C[k], m[k]; u, inv = np.unique(T, return_inverse=True); P = V[u] - [0, 0, DATUM]; T = inv.reshape(-1, 3)
def glb(path, P, T):
    a, b = P.astype("<f4"), T.astype("<u4").tobytes(); j = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)], meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), indices=1)])], buffers=[dict(byteLength=a.nbytes + len(b))], bufferViews=[dict(buffer=0, byteLength=a.nbytes), dict(buffer=0, byteOffset=a.nbytes, byteLength=len(b))], accessors=[dict(bufferView=0, componentType=5126, count=len(a), type="VEC3", min=a.min(0).tolist(), max=a.max(0).tolist()), dict(bufferView=1, componentType=5125, count=T.size, type="SCALAR")])
    h = json.dumps(j).encode(); h += b" " * (-len(h) % 4); open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(h) + a.nbytes + len(b)) + struct.pack("<II", len(h), 0x4E4F534A) + h + struct.pack("<II", a.nbytes + len(b), 0x004E4942) + a.tobytes() + b)
glb(W + "/cut.glb", P, T); tree = cKDTree(TM - [0, 0, DATUM])
def level(n):
    """n triangles, their colours, the skirt: 48 flat colours"""
    subprocess.run(["npx", "-y", "gltfpack@0.22", "-i", W + "/cut.glb", "-o", W + "/low.glb", "-si", "%.5f" % (n / len(T)), "-se", "1", "-noq", "-kn"], check=True, env=dict(os.environ, npm_config_cache=W + "/../rasnov/npm"), stdout=subprocess.DEVNULL)
    f = open(W + "/low.glb", "rb"); f.read(12); h = struct.unpack("<II", f.read(8))[0]; j = json.loads(f.read(h)); f.read(8); D = f.read(); p = j["meshes"][0]["primitives"][0]
    def acc(i, w): a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; t = np.dtype({5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]); return np.ndarray((a["count"], w), t, D, v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride") or t.itemsize * w, t.itemsize))
    nd = next(d for d in j["nodes"] if "mesh" in d); assert not {"matrix", "rotation"} & set(nd); L = acc(p["attributes"]["POSITION"], 3).astype(float) * nd.get("scale", 1) + nd.get("translation", 0); t = L[acc(p["indices"], 1).reshape(-1, 3).astype(np.int64)]
    s = np.concatenate([t.mean(1)] + [(t[:, i] * 2 + t[:, (i + 1) % 3]) / 3 for i in range(3)]); d, q = tree.query(s, 12); col = np.median(TC[q].reshape(4, len(t), 12, 3).transpose(1, 0, 2, 3).reshape(len(t), 48, 3), 1); print("cut %d triangles -> %d; new surface to the scan: median %.3f m, 95%% %.2f m, max %.2f" % (len(T), len(t), np.median(d[:, 0]), np.percentile(d[:, 0], 95), d[:, 0].max()))
    d2 = cKDTree(s).query(TM[::40] - [0, 0, DATUM])[0]; print("scan to the nearest sample of the new surface: median %.2f, 95%% %.2f" % (np.median(d2), np.percentile(d2, 95)))
    # skirt: every open edge near the cut goes 6 m down
    R = np.round(t, 3).reshape(-1, 3); _, inv = np.unique(R, axis=0, return_inverse=True); I = inv.ravel().reshape(-1, 3); e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); own = np.tile(np.arange(len(t)), 3); _, inv, cnt = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True); rim = (cnt[inv.ravel()] == 1) & (shapely.distance(HULL.exterior, shapely.points(E[:, :, :2].mean(1))) < 1.2) & ~shapely.contains_xy(BRIDGE.buffer(1), *E[:, :, :2].mean(1).T)
    a, b = E[rim][:, 0], E[rim][:, 1]; dn = np.array([0, 0, 6.]); sk = np.concatenate([np.stack([b, a, a - dn], 1), np.stack([b, a - dn, b - dn], 1)]); scol = np.tile(col[own[rim]], (2, 1))
    allt, c = np.concatenate([t, sk]), np.concatenate([col, scol]); c = 255 * (c / 255) ** .78; gr = (c[:, 1] > c[:, 0] * 1.04) & (c[:, 1] > c[:, 2] * 1.1); c[gr] = c[gr] * .45 + np.array([124, 146, 90]) * .55     # the photo has its own shade; the grass goes towards the grass of the town
    cc, lab = kmeans2(c, 48, seed=1, minit="++"); hx = ["#%02x%02x%02x" % tuple(np.clip(np.round(x), 0, 255).astype(int)) for x in cc]; print("level", len(t), "skirt", len(sk)); return {"castle": [(allt[lab == i], hx[i]) for i in range(48) if (lab == i).any()]}
# ground of the scan: lowest point in cells of 2 m, opened, without the buildings
st = 2.; x0, y0 = np.floor(V[:, :2].min(0) / st) * st; nx, ny = (np.ceil((V[:, :2].max(0) - [x0, y0]) / st)).astype(int) + 1; ix = ((V[:, 0] - x0) / st).astype(int); iy = ((V[:, 1] - y0) / st).astype(int); lo = np.full((ny, nx), np.inf); np.minimum.at(lo, (iy, ix), V[:, 2]); X, Y = np.meshgrid(x0 + st * (np.arange(nx) + .5), y0 + st * (np.arange(ny) + .5)); bad = ~np.isfinite(lo); lo[bad] = lo[tuple(distance_transform_edt(bad, return_indices=True)[1][:, bad])]
lo = np.minimum(lo, grey_opening(lo, 5)); lo = gaussian_filter(lo, .8); inside = shapely.contains_xy(HULL, X, Y); depth = shapely.distance(HULL.exterior, shapely.points(X, Y)) * inside; g = lo - DATUM - np.clip(depth / 6, 0, 1) * 1.5; edge = shapely.contains_xy(scan.buffer(-2), X, Y); g = np.where(edge, g, np.nan)
def core(ring, zs, scales, cols):
    """A plain closed body behind a hole of the scan: rings of the outline at the heights zs, scaled about the middle."""
    r = np.array(ring.exterior.coords)[:-1]; r = r if ring.exterior.is_ccw else r[::-1]; c = r.mean(0); L = [np.c_[c + (r - c) * s, np.full(len(r), z)] for s, z in zip(scales, zs)]
    return [(np.array([x for i in range(len(r)) for k in [(i + 1) % len(r)] for x in ([a[i], a[k], b[k]], [a[i], b[k], b[i]])]), h) for a, b, h in zip(L, L[1:], cols)]
NEB = core(G["253898599"].buffer(-.7, join_style="mitre"), (0, 28, 33, 40), (1, 1, .5, .03), ("#9b958b", "#cf8068", "#cf8068"))      # the scan is open on the north side of the Neboisa tower; by eye
parts, far = level(N), level(7000); parts["neboisa_core"] = far["neboisa_core"] = NEB
hull = np.array(HULL.exterior.coords)[:-1]; out = HERE + "/../../towns/hunedoara/overrides/corvin-castle.npz"; write_mesh(out, parts, hull, (x0 + st / 2, y0 + st / 2, st, g), far); print("site %.0f m2" % HULL.area, os.path.getsize(out) // 1024, "KB")
