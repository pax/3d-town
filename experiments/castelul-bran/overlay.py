"""overlay.py <work folder>: the edges of the model over the photos of photos.json, seen from the cameras of cameras.json -> overlay-<photo>.png in the work folder.
The photos are <work folder>/photos/<name>.jpg (Wikimedia Commons, not in git)."""
import json, os, subprocess, sys
import numpy as np, trimesh
from PIL import Image
from scipy.ndimage import sobel
from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.abspath(__file__))
W = sys.argv[1]
J = json.load(open(HERE + "/place.json"))
R, k, t = np.array(J["R"]), J["k"], np.array(J["t"])
s = trimesh.load(HERE + "/site/castelul-bran.glb")
for n in ("landscape", "roads", "village"):
    s.delete_geometry(n)
s.export(W + "/model-castle.glb")
jobs = []
cams = json.load(open(HERE + "/cameras.json"))
g = lambda v: [float(v[0]), float(v[2]), float(-v[1])]
turn = lambda v: np.r_[R @ v[:2], v[2]]
for c in cams:
    M = Rotation.from_rotvec(c["rotvec"]).as_matrix()          # rows: right, down, forward
    p = np.array(c["pos_lev"])
    pos = np.r_[k * R @ p[:2] + t, k * (p[2] - 1.675)]
    f, down = turn(M[2]), turn(M[1])
    w, h = c["size"]
    jobs.append(dict(name="m-" + c["name"], glb=[W + "/model-castle.glb"], pos=g(pos), target=g(pos + 10 * f), up=g(-down), fov=float(np.degrees(2 * np.arctan(h / 2 / c["focal"]))), w=w, h=h, lit=True))
json.dump(dict(out=W, jobs=jobs), open(W + "/overlay-spec.json", "w"))
subprocess.run(["node", HERE + "/render.mjs", W + "/overlay-spec.json"], check=True)
for c in cams:
    m = np.asarray(Image.open(W + "/m-" + c["name"] + ".png").convert("RGB"), float)
    b = np.asarray(Image.open(W + "/photos/" + c["name"] + ".jpg").convert("RGB").resize((m.shape[1], m.shape[0]))).copy()
    e = np.hypot(*[sum(np.abs(sobel(m[..., i], a)) for i in range(3)) for a in (0, 1)]) > 160
    b[e] = (255, 0, 0)
    Image.fromarray(b).save(W + "/overlay-" + c["name"] + ".png")
