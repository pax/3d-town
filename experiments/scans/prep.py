"""prep.py <in.glb> <out.glb> [texture px]: keep the photo-textured scan of a Sketchfab GLB (no plinth, logo or library plants), put its feet at y = 0 and its middle at x = z = 0, no light; the result goes to gltfpack."""
import io, json, re, struct, sys, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
SKIP = re.compile(r"Spindle|Hydrangea|Rotten", re.I)      # library plants, not scanned
T, W = {5126: "<f4", 5125: "<u4", 5123: "<u2"}, {"SCALAR": 1, "VEC2": 2, "VEC3": 3}


def main(src, out, px=4096):
    f = open(src, "rb"); f.read(12); n = struct.unpack("<II", f.read(8))[0]; j = json.loads(f.read(n)); f.read(8); B = f.read()

    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; w = W[a["type"]]; t = np.dtype(T[a["componentType"]]); st = v.get("byteStride") or t.itemsize * w
        return np.ndarray((a["count"], w), t, B, v.get("byteOffset", 0) + a.get("byteOffset", 0), (st, t.itemsize))

    def local(d):
        if "matrix" in d: return np.array(d["matrix"], float).reshape(4, 4).T
        x, y, z, w = d.get("rotation", (0, 0, 0, 1)); M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * d.get("scale", (1, 1, 1)); M[:3, 3] = d.get("translation", (0, 0, 0)); return M
    G = {}; dropped = 0

    def walk(i, M):
        nonlocal dropped
        d = j["nodes"][i]; M = M @ local(d)
        if "mesh" in d:
            m = j["meshes"][d["mesh"]]
            for p in m["primitives"]:
                mt = j["materials"][p["material"]]; tex = mt.get("pbrMetallicRoughness", {}).get("baseColorTexture"); tri = j["accessors"][p["indices"]]["count"] // 3
                if tex is None or "TEXCOORD_0" not in p["attributes"] or SKIP.search(mt.get("name", "") + m.get("name", "")): dropped += tri; continue
                V = acc(p["attributes"]["POSITION"]).astype(float) @ M[:3, :3].T + M[:3, 3]; g = G.setdefault(j["textures"][tex["index"]]["source"], [[], [], [], 0]); F = acc(p["indices"]).reshape(-1, 3).astype(np.int64)
                if np.linalg.det(M[:3, :3]) < 0: F = F[:, ::-1]
                g[0].append(V); g[1].append(acc(p["attributes"]["TEXCOORD_0"])); g[2].append(F + g[3]); g[3] += len(V)
        for c in d.get("children", []): walk(c, M)
    for r in j["scenes"][j.get("scene", 0)]["nodes"]: walk(r, np.eye(4))
    A = np.concatenate([v for g in G.values() for v in g[0]]); lo, hi = np.percentile(A, .1, 0), np.percentile(A, 99.9, 0); mid = [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]
    bufs, views, accs, prims, mats, texs, ims = [], [], [], [], [], [], []

    def put(b, **k): views.append(dict(buffer=0, byteOffset=sum(map(len, bufs)), byteLength=len(b))); bufs.append(b + b"\0" * (-len(b) % 4)); return len(views) - 1

    def add(a, ct, ty, **k): accs.append(dict(bufferView=put(a.tobytes()), componentType=ct, count=a.size if ty == "SCALAR" else len(a), type=ty, **k)); return len(accs) - 1
    for k, (V, U, F, _) in G.items():
        v = j["bufferViews"][j["images"][k]["bufferView"]]; im = Image.open(io.BytesIO(B[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])).convert("RGB"); s = min(1, px / max(im.size)); im = im.resize([max(1, round(x * s)) for x in im.size], 1); b = io.BytesIO(); im.save(b, "JPEG", quality=84, subsampling=0)
        P = (np.concatenate(V) - mid).astype("<f4"); ims.append(dict(bufferView=put(b.getvalue()), mimeType="image/jpeg")); texs.append(dict(source=len(ims) - 1)); mats.append(dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=len(texs) - 1), metallicFactor=0, roughnessFactor=1), extensions=dict(KHR_materials_unlit={})))
        prims.append(dict(attributes=dict(POSITION=add(P, 5126, "VEC3", min=P.min(0).tolist(), max=P.max(0).tolist()), TEXCOORD_0=add(np.concatenate(U).astype("<f4"), 5126, "VEC2")), indices=add(np.concatenate(F).astype("<u4"), 5125, "SCALAR"), material=len(mats) - 1))
    bin_ = b"".join(bufs); e = j["asset"].get("extras", {}); o = dict(asset=dict(version="2.0", copyright="; ".join(str(e.get(k)) for k in ("title", "author", "license", "source"))), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name="scan")], meshes=[dict(primitives=prims)], materials=mats, extensionsUsed=["KHR_materials_unlit"], textures=texs, images=ims, buffers=[dict(byteLength=len(bin_))], bufferViews=views, accessors=accs)
    h = json.dumps(o).encode(); h += b" " * (-len(h) % 4); open(out, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(h) + len(bin_)) + struct.pack("<II", len(h), 0x4E4F534A) + h + struct.pack("<II", len(bin_), 0x004E4942) + bin_)
    print(src.split("/")[-1], "kept", sum(sum(map(len, g[2])) for g in G.values()), "dropped", dropped, "size", (hi - lo).round(1), "images", [Image.open(io.BytesIO(bufs[i["bufferView"]])).size for i in ims])


if __name__ == "__main__": main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4096)
