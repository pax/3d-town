"""scan.py <glb of the scan> <work folder>: the scan "Bran Castle - Romania" by VibrantNebula (CC BY-SA 4.0): reads the mesh (node transforms applied, z up),
levels it by its plumb walls -> <work folder>/tex.png, raw.npz (vertices, faces, uv, one colour for each triangle) and lev.npz (the level vertices). File units, not metres."""
import io, json, struct, sys
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
src, W = sys.argv[1], sys.argv[2]
with open(src, "rb") as f:
    f.read(12)
    j = json.loads(f.read(struct.unpack("<II", f.read(8))[0]))
    f.read(8)
    B = f.read()


def acc(i):
    a = j["accessors"][i]
    v = j["bufferViews"][a["bufferView"]]
    w = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
    t = np.dtype({5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]])
    o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    return np.ndarray((a["count"], w), t, B, o, (v.get("byteStride") or t.itemsize * w, t.itemsize)).copy()


V, U, F, count = [], [], [], 0


def walk(i, M):
    global count
    nd = j["nodes"][i]
    assert not {"rotation", "scale", "translation"} & set(nd)
    M = M @ np.array(nd.get("matrix", np.eye(4).ravel().tolist())).reshape(4, 4).T
    for c in nd.get("children", []):
        walk(c, M)
    if "mesh" in nd:
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            v = acc(p["attributes"]["POSITION"]).astype(float) @ M[:3, :3].T + M[:3, 3]
            V.append(v)
            U.append(acc(p["attributes"]["TEXCOORD_0"]))
            F.append(acc(p["indices"]).reshape(-1, 3).astype(np.int64) + count)
            count += len(v)


walk(j["scenes"][0]["nodes"][0], np.eye(4))
V, U, F = np.concatenate(V), np.concatenate(U), np.concatenate(F)
V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)          # z up
view = j["bufferViews"][j["images"][0]["bufferView"]]
o = view.get("byteOffset", 0)
im = Image.open(io.BytesIO(B[o:o + view["byteLength"]])).convert("RGB")
im.save(W + "/tex.png")
a = np.asarray(im)
c = U[F].mean(1) % 1
C = a[(c[:, 1] * (a.shape[0] - 1)).astype(int), (c[:, 0] * (a.shape[1] - 1)).astype(int)]
np.savez(W + "/raw.npz", V=V.astype("f4"), F=F.astype("i4"), C=C, U=U.astype("f4"))
# level: the walls must be plumb
v = V[F]
n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
A = np.linalg.norm(n, axis=1)
n /= np.maximum(A, 1e-12)[:, None]
up = np.array([0, 0, 1.])
m = v.mean(1)
high = m[:, 2] > np.percentile(m[:, 2], 55)
for lim in (.35, .25, .15, .1, .08, .08, .08):
    q = high & (np.abs(n @ up) < lim)
    e = np.linalg.eigh((n[q] * A[q, None]).T @ n[q])[1]
    up = e[:, 0] * np.sign(e[2, 0])
x = np.array([1., 0, 0]) - up[0] * up
x /= np.linalg.norm(x)
R = np.array([x, np.cross(up, x), up])
np.savez(W + "/lev.npz", V=(V @ R.T).astype("f4"), F=F, C=C, R=R)
print(len(V), "vertices", len(F), "triangles; lean of the file %.2f degrees, from %d wall triangles; picture %s" % (np.degrees(np.arccos(up[2])), q.sum(), im.size))
