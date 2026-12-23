"""Draw the model edges over the reference photo with the solved camera. Usage: check_photo.py <photo.jpg> <out.png>"""
import sys, numpy as np, trimesh
from PIL import Image, ImageDraw
import fit_cameras as f
q = np.load(f.S + "/fit.npz")["q"][14:21]; b, _, _ = f.cam(q)
im = Image.open(sys.argv[1]).convert("RGB"); im = im.resize((im.width * 2, im.height * 2)); d = ImageDraw.Draw(im)
for n, m in trimesh.load(f.S + "/site/biertan.glb").geometry.items():
    if n in ("ground", "context", "outer_wall", "lower_houses", "long_house", "weavers_tower"): continue
    m = trimesh.Trimesh(np.round(m.vertices, 3), m.faces); m.merge_vertices(); v = np.c_[m.vertices[:, 0], -m.vertices[:, 2], m.vertices[:, 1]]
    fn = np.c_[m.face_normals[:, 0], -m.face_normals[:, 2], m.face_normals[:, 1]] @ b > 0; a = m.face_adjacency; ang = m.face_adjacency_angles
    e = m.face_adjacency_edges[(fn[a[:, 0]] | fn[a[:, 1]]) & (ang > .3)]; e = e[np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1) > 1.5]; p = f.proj(q, v) * 2
    for i, j in e: d.line([*p[i], *p[j]], fill=(0, 60, 255), width=2)
im.crop((0, 200, im.width, 1500)).save(sys.argv[2])
