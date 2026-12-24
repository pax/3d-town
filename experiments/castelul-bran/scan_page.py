"""scan_page.py <work folder>: the scan placed on the map (place.json), its mesh simplified and its picture reduced -> site/scan.glb (CC BY-SA 4.0, see LICENSE.md)."""
import io, json, os, struct, subprocess, sys
import numpy as np, shapely
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
W = sys.argv[1]
J = json.load(open(HERE + "/place.json"))
R, k, t = np.array(J["R"]), J["k"], np.array(J["t"])
Z = np.load(W + "/lev.npz")
V, F, U = Z["V"].astype(float), Z["F"], np.load(W + "/raw.npz")["U"]
V = np.c_[V[:, :2] @ R.T * k + t, (V[:, 2] - 1.675) * k]
b = io.BytesIO()
Image.open(W + "/tex.png").resize((2048, 2048), Image.LANCZOS).save(b, "JPEG", quality=86, subsampling=0)
P = np.c_[V[:, 0], V[:, 2], -V[:, 1]].astype("<f4")
B = [P.tobytes(), U.astype("<f4").tobytes(), F.astype("<u4").tobytes(), b.getvalue()]
off = np.cumsum([0] + [(len(x) + 3) // 4 * 4 for x in B])
bin_ = b"".join(x + b"\0" * (-len(x) % 4) for x in B)
credit = ("Bran Castle - Romania, VibrantNebula, CC BY-SA 4.0, https://sketchfab.com/3d-models/bran-castle-romania-b90f2e25cfbd47ae9487e7db5a985abb; "
          "from the video \"Bran Castle, Romania (aerial view 4K)\" by Alex -124; levelled, scaled, placed, simplified, picture reduced")
j = dict(asset=dict(version="2.0", copyright=credit), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name="scan")],
         meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, TEXCOORD_0=1), indices=2, material=0)])],
         materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=1), extensions=dict(KHR_materials_unlit={}))],
         extensionsUsed=["KHR_materials_unlit"], textures=[dict(source=0)], images=[dict(bufferView=3, mimeType="image/jpeg")], buffers=[dict(byteLength=len(bin_))],
         bufferViews=[dict(buffer=0, byteOffset=int(o), byteLength=len(x)) for o, x in zip(off, B)],
         accessors=[dict(bufferView=0, componentType=5126, count=len(V), type="VEC3", min=P.min(0).tolist(), max=P.max(0).tolist()), dict(bufferView=1, componentType=5126, count=len(V), type="VEC2"), dict(bufferView=2, componentType=5125, count=F.size, type="SCALAR")])
h = json.dumps(j).encode()
h += b" " * (-len(h) % 4)
with open(W + "/scan-full.glb", "wb") as f:
    f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(h) + len(bin_)) + struct.pack("<II", len(h), 0x4E4F534A) + h + struct.pack("<II", len(bin_), 0x004E4942) + bin_)
subprocess.run(["npx", "-y", "gltfpack@0.22", "-i", W + "/scan-full.glb", "-o", HERE + "/site/scan.glb", "-si", "0.5", "-cc", "-kn", "-vtf"], check=True, env=dict(os.environ, npm_config_cache=W + "/npm"), stdout=subprocess.DEVNULL)
out = open(HERE + "/site/scan.glb", "rb").read()                # gltfpack drops the copyright line: put it back
n = struct.unpack("<I", out[12:16])[0]
j = json.loads(out[20:20 + n])
j["asset"]["copyright"] = credit
h = json.dumps(j, separators=(",", ":")).encode()
h += b" " * (-len(h) % 4)
with open(HERE + "/site/scan.glb", "wb") as f:
    f.write(out[:8] + struct.pack("<III", 20 + len(h) + len(out) - 20 - n, len(h), 0x4E4F534A) + h + out[20 + n:])
print("site/scan.glb", os.path.getsize(HERE + "/site/scan.glb"), "bytes")
