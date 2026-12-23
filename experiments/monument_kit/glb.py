"""Read a textured GLB of Sketchfab (one material): vertices in the frame of the file (y up), uv, triangles, picture."""
import io, json, struct, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None


def read(path):
    b = open(path, "rb"); b.read(12); n, _ = struct.unpack("<II", b.read(8)); j = json.loads(b.read(n)); b.read(8); B = b.read(); T = {5126: "<f4", 5125: "<u4", 5123: "<u2"}; W = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}

    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; w = W[a["type"]]; t = np.dtype(T[a["componentType"]]); o = v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride", 0)
        if st and st != t.itemsize * w: return np.ndarray((a["count"], w), t, B, o, (st, t.itemsize))
        return np.frombuffer(B, t, a["count"] * w, o).reshape(-1, w)
    V, U, F, k = [], [], [], 0
    for m in j["meshes"]:
        for p in m["primitives"]: v = acc(p["attributes"]["POSITION"]); V.append(v); U.append(acc(p["attributes"]["TEXCOORD_0"])); F.append(acc(p["indices"]).reshape(-1, 3).astype(np.int64) + k); k += len(v)
    i = j["images"][0]; v = j["bufferViews"][i["bufferView"]]; o = v.get("byteOffset", 0); return np.concatenate(V).astype(float), np.concatenate(U), np.concatenate(F), Image.open(io.BytesIO(B[o:o + v["byteLength"]])).convert("RGB"), j["asset"]
