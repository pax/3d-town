"""The coloured scan (GLB of Sketchfab) in the frame of scan.py: texture.py <cetatuia_-_brasov.glb> <work folder>. Writes tex.npz (points, texture coordinates, triangles of the citadel) and atlas.jpg."""
import sys, json, struct, numpy as np
from scan import transform
src, W = sys.argv[1:3]; b = np.memmap(src, np.uint8, mode="r"); n = struct.unpack("<I", b[12:16].tobytes())[0]; J = json.loads(b[20:20 + n].tobytes()); base = 28 + n; T = {5126: "<f4", 5125: "<u4", 5123: "<u2"}; K = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}


def acc(i):
    a = J["accessors"][i]; v = J["bufferViews"][a["bufferView"]]; t, k = np.dtype(T[a["componentType"]]), K[a["type"]]; o = base + v.get("byteOffset", 0) + a.get("byteOffset", 0); s = v.get("byteStride", k * t.itemsize)
    return np.lib.stride_tricks.as_strided(b[o:o + s * a["count"]], (a["count"], s))[:, :k * t.itemsize].copy().view(t).reshape(-1, k)


M = [np.array(x["matrix"], float).reshape(4, 4).T if "matrix" in x else np.eye(4) for x in J["nodes"]]; V, U, F, m = [], [], [], 0


def walk(i, A):
    global m
    x = J["nodes"][i]; A = A @ M[i]
    for p in (J["meshes"][x["mesh"]]["primitives"] if "mesh" in x else []):
        if J["materials"][p["material"]]["name"] != "material0": continue
        v = acc(p["attributes"]["POSITION"]).astype(float); V.append(v @ A[:3, :3].T + A[:3, 3]); U.append(acc(p["attributes"]["TEXCOORD_0"])); F.append(acc(p["indices"]).reshape(-1, 3).astype(np.int64) + m); m += len(v)
    for c in x.get("children", []): walk(c, A)


for r in J["scenes"][0]["nodes"]: walk(r, np.eye(4))
V, U, F = map(np.concatenate, (V, U, F)); V = np.c_[V[:, 0], -V[:, 2], V[:, 1]]; print("points", len(V), "triangles", len(F), "own frame", V.min(0).round(2), V.max(0).round(2))
raw = np.c_[np.round(V, 5), U]; _, i, inv = np.unique(np.ascontiguousarray(raw).view([("", raw.dtype)] * 5).ravel(), return_index=True, return_inverse=True); V, U, F = V[i], U[i], inv[F]; print("after welding", len(V)); np.savez(W + "/tex.npz", V=V, U=U, F=F.astype("<u4"))
im = J["bufferViews"][J["images"][J["textures"][J["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]["bufferView"]]; o = base + im.get("byteOffset", 0); open(W + "/atlas.jpg", "wb").write(b[o:o + im["byteLength"]].tobytes())
