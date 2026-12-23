"""The scan "Corvin Castle" by 333DDD (Sketchfab, CC BY 4.0): scan.py <glb of ../scans/prep.py> <work folder>. Reads the mesh (y up), levels it by its plumb walls, samples the photo colour of each triangle -> raw.npz (z up, file units)."""
import io, json, struct, sys, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
f = open(sys.argv[1], "rb"); f.read(12); n = struct.unpack("<II", f.read(8))[0]; j = json.loads(f.read(n)); f.read(8); B = f.read()
def acc(i, w, t): a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; return np.frombuffer(B, t, a["count"] * w, v["byteOffset"]).reshape(-1, w)
V, F, C, k = [], [], [], 0
for p in j["meshes"][0]["primitives"]:
    v = acc(p["attributes"]["POSITION"], 3, "<f4").astype(float); u = acc(p["attributes"]["TEXCOORD_0"], 2, "<f4"); t = acc(p["indices"], 1, "<u4").reshape(-1, 3).astype(np.int64)
    b = j["bufferViews"][j["images"][j["textures"][j["materials"][p["material"]]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]["bufferView"]]; im = np.asarray(Image.open(io.BytesIO(B[b["byteOffset"]:b["byteOffset"] + b["byteLength"]])).reduce(2)); c = u[t].mean(1) % 1
    C.append(im[(c[:, 1] * (im.shape[0] - 1)).astype(int), (c[:, 0] * (im.shape[1] - 1)).astype(int)]); V.append(v); F.append(t + k); k += len(v)
V, F, C = np.concatenate(V), np.concatenate(F), np.concatenate(C); v = V[F]; n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); A = np.linalg.norm(n, axis=1); n /= np.maximum(A, 1e-12)[:, None]; up = np.array([0, 1., 0]); m = v.mean(1); ok = m[:, 1] > np.percentile(m[:, 1], 40)
for lim in (.3, .2, .12, .08, .08, .08): q = ok & (np.abs(n @ up) < lim); w, e = np.linalg.eigh((n[q] * A[q, None]).T @ n[q]); up = e[:, 0] * np.sign(e[1, 0])
print("lean of the file %.2f degrees, %d wall triangles" % (np.degrees(np.arccos(up[1])), q.sum()))
z = -np.array([0, 0, 1.]); y = z - (z @ up) * up; y /= np.linalg.norm(y); R = np.array([np.cross(y, up), y, up]); X = V @ R.T; print("det", np.linalg.det(R), "box", X.min(0).round(2), X.max(0).round(2)); np.savez(sys.argv[2] + "/raw.npz", V=X.astype("f4"), F=F.astype("i4"), C=C)
