"""monument.py <name> <work folder>: one Sketchfab scan of brief 157 -> experiments/<name>/site/scan.glb.

prep.py reads the source (read only). Then the scan is turned, scaled and placed with the values below, levelled where needed,
cut to the monument and its near ground, its picture cleaned outside the cut, and the mesh simplified with gltfpack.
The file is in metres: x = east, y = up, z = south, origin at `ref` (longitude, latitude), y = 0 at the low ground.
Environment: GLTFPACK = path of gltfpack 0.22 (cli.js or a program). Scale and turn: fitted to OpenStreetMap outlines (report 157)."""
import io, json, os, re, struct, subprocess, sys
import numpy as np, shapely
from PIL import Image, ImageFilter
import prep

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = "/Volumes/geana/NAS-devbox/3d-cities/sources/sketchfab-scans/"
BY = "CC BY 4.0, {url}; turned, scaled, cut and simplified"
# k: metres for one file unit; turn: degrees counter-clockwise; move: metres east, north (after k and turn); cut: east, north (None: all); si: gltfpack simplify ratio
MONUMENTS = {
    "castelul-cantacuzino": dict(
        file="cantacuzino_castle_nevermore_wednesday", ref=(25.54287, 45.41398), k=3.2028, turn=-102.6, move=(-13.62, -23.5), px=2048, si=0.3,
        cut=[(52, 40), (54, 20), (42, -25), (27, -70), (13, -80), (0, -78), (-17, -88), (-22, -73), (-44, -67), (-55, -63), (-60, -48), (-72, -44), (-49, 62)],
        credit="Cantacuzino Castle (Nevermore, Wednesday), Dok11, ", url="https://sketchfab.com/3d-models/cantacuzino-castle-nevermore-wednesday-0479c4bc1fd24bccb85ca87d0bfe90a7"),
    "cetatea-rupea": dict(
        file="medieval_rupea_fortress-_cetatea_rupea_2014", ref=(25.21243, 46.03736), k=161.156, turn=99.211, move=(-31.823, 8.255), px=4096, si=0.2, level=(8.5, -2.4),
        cut=[(20, -104), (-16, -91), (-49, -64), (-65, -4), (-44, 45), (-32, 92), (6, 99), (53, 93), (69, 76), (64, 47), (53, -3), (54, -51), (44, -93)],
        credit="Medieval Rupea fortress- Cetatea Rupea 2014, FAE_Drones, ", url="https://sketchfab.com/3d-models/medieval-rupea-fortress-cetatea-rupea-2014-4ba1548845ad4e2ea92c4bcf43188ea4"),
    "biserica-prejmer": dict(
        file="biserica_fortificata_de_la_prejmer", ref=(25.77374, 45.72201), k=0.9369, turn=-13.71, move=(-6.56, -27.54), px=1024, si=0.07, cut=None,
        drop="Tree|Plane",   # library trees and the plinth of the author, not scanned
        credit="Biserica fortificata de la Prejmer, Institutul National al Patrimoniului, ", url="https://sketchfab.com/3d-models/biserica-fortificata-de-la-prejmer-d5ac918d893c4e308ef05654bbca26dc"),
}


def read(path):
    """The GLB that prep.py writes: a list of (positions, uv, faces, picture)."""
    f = open(path, "rb"); f.read(12); n = struct.unpack("<II", f.read(8))[0]; j = json.loads(f.read(n)); f.read(8); B = f.read()

    def part(i):
        v = j["bufferViews"][i]; return B[v["byteOffset"]:v["byteOffset"] + v["byteLength"]]

    def acc(i, t, w):
        return np.frombuffer(part(j["accessors"][i]["bufferView"]), t).reshape(-1, w)
    out = []
    for p in j["meshes"][0]["primitives"]:
        k = j["materials"][p["material"]]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
        out.append((acc(p["attributes"]["POSITION"], "<f4", 3).astype(float), acc(p["attributes"]["TEXCOORD_0"], "<f4", 2), acc(p["indices"], "<u4", 3).astype(np.int64),
                    Image.open(io.BytesIO(part(j["images"][k]["bufferView"]))).convert("RGB")))
    return out


def clean(im, U, F, cell=8):
    """Flat colour in the parts of the picture that no kept triangle uses: a smaller file."""
    a = np.array(im); h, w = a.shape[:2]; use = np.zeros((h // cell, w // cell), bool); T = U[F]
    for b in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1 / 3, 1 / 3, 1 / 3), (.5, .5, 0), (0, .5, .5), (.5, 0, .5)):
        q = np.einsum("ijk,j->ik", T, np.array(b, "f4")) % 1
        use[(q[:, 1] * use.shape[0]).astype(int).clip(0, use.shape[0] - 1), (q[:, 0] * use.shape[1]).astype(int).clip(0, use.shape[1] - 1)] = True
    m = np.array(Image.fromarray(use.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5)).resize((w, h), Image.NEAREST)) > 0
    a[~m] = np.median(a[m][::97], 0)
    return Image.fromarray(a)


def glb(path, parts, credit):
    bufs, views, accs, prims, mats, texs, ims = [], [], [], [], [], [], []

    def put(b):
        views.append(dict(buffer=0, byteOffset=sum(map(len, bufs)), byteLength=len(b))); bufs.append(b + b"\0" * (-len(b) % 4)); return len(views) - 1

    def add(a, ct, ty, **k):
        accs.append(dict(bufferView=put(a.tobytes()), componentType=ct, count=a.size if ty == "SCALAR" else len(a), type=ty, **k)); return len(accs) - 1
    for P, U, F, im in parts:
        b = io.BytesIO(); im.save(b, "JPEG", quality=82, subsampling=0)
        ims.append(dict(bufferView=put(b.getvalue()), mimeType="image/jpeg")); texs.append(dict(source=len(ims) - 1))
        mats.append(dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=len(texs) - 1), metallicFactor=0, roughnessFactor=1), extensions=dict(KHR_materials_unlit={})))
        prims.append(dict(attributes=dict(POSITION=add(P, 5126, "VEC3", min=P.min(0).tolist(), max=P.max(0).tolist()), TEXCOORD_0=add(U.astype("<f4"), 5126, "VEC2")),
                          indices=add(F.astype("<u4"), 5125, "SCALAR"), material=len(mats) - 1))
    bin_ = b"".join(bufs)
    j = dict(asset=dict(version="2.0", copyright=credit), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name="scan")], meshes=[dict(primitives=prims)], materials=mats,
             extensionsUsed=["KHR_materials_unlit"], textures=texs, images=ims, buffers=[dict(byteLength=len(bin_))], bufferViews=views, accessors=accs)
    h = json.dumps(j).encode(); h += b" " * (-len(h) % 4)
    open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(h) + len(bin_)) + struct.pack("<II", len(h), 0x4E4F534A) + h + struct.pack("<II", len(bin_), 0x004E4942) + bin_)


def place(c, P):
    """File coordinates (y up) -> metres east, up, south."""
    turn = np.exp(1j * np.radians(c["turn"]))
    if "level" in c:   # the file is tilted: the measured slope east, north (degrees) is taken out with a true rotation
        g = complex(*np.tan(np.radians(c["level"]))) * np.conj(turn)
        n = np.array([-g.real, 1, g.imag]); n /= np.linalg.norm(n)
        v = np.cross(n, (0, 1, 0)); V = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
        P = P @ (np.eye(3) + V + V @ V / (1 + n[1])).T
    z = c["k"] * turn * (P[:, 0] - 1j * P[:, 2]) + complex(*c["move"])
    return np.c_[z.real, P[:, 1] * c["k"], -z.imag]


def main(name, work):
    c = MONUMENTS[name]; src = f"{work}/{name}-prep.glb"; full = f"{work}/{name}-full.glb"
    if "drop" in c: prep.SKIP = re.compile(prep.SKIP.pattern + "|" + c["drop"], re.I)
    if not os.path.exists(src): prep.main(SOURCES + c["file"] + ".glb", src)
    cut = shapely.Polygon(c["cut"]) if c["cut"] else None
    parts, low, tri = [], [], 0
    for P, U, F, im in read(src):
        P = place(c, P)
        if cut is not None:
            F = F[shapely.contains_xy(cut, P[:, 0], -P[:, 2])[F].all(1)]
        u, i = np.unique(F, return_inverse=True); P, U, F = P[u], U[u], i.reshape(-1, 3)
        if not len(F): continue
        # one vertex for each place and picture point: the source comes in chunks, and unjoined chunk edges open into cracks when simplified
        _, i, j = np.unique(np.c_[np.round(P, 3), np.round(U * 65536)], axis=0, return_index=True, return_inverse=True); P, U, F = P[i], U[i], j.reshape(-1)[F]
        im = im.resize([min(c["px"], x) for x in im.size], Image.LANCZOS)
        parts.append([P, U, F, clean(im, U, F)]); low.append(P[:, 1]); tri += len(F)
    ground = np.percentile(np.concatenate(low), 2)
    for p in parts: p[0][:, 1] -= ground; p[0] = p[0].astype("<f4")
    credit = c["credit"] + BY.format(url=c["url"])
    glb(full, parts, credit)
    A = np.concatenate([p[0] for p in parts]); print(name, tri, "triangles; size east, up, south", np.ptp(A, axis=0).round(1))
    site = os.path.join(HERE, "..", name, "site"); os.makedirs(site, exist_ok=True); out = f"{site}/scan.glb"
    pack = os.environ.get("GLTFPACK", "gltfpack")
    subprocess.run((["node", pack] if pack.endswith(".js") else [pack]) + ["-i", full, "-o", out, "-si", str(c["si"]), "-cc", "-kn", "-vtf", "-vt", "14", "-r", f"{work}/{name}-pack.json"], check=True, stdout=subprocess.DEVNULL)
    b = open(out, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n])   # gltfpack drops the copyright line: put it back
    j["asset"]["copyright"] = credit; h = json.dumps(j, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4)
    open(out, "wb").write(b[:8] + struct.pack("<III", 20 + len(h) + len(b) - 20 - n, len(h), 0x4E4F534A) + h + b[20 + n:])
    print(name, "scan.glb", os.path.getsize(out), "bytes;", json.load(open(f"{work}/{name}-pack.json"))["render"]["triangleCount"], "triangles")


if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
