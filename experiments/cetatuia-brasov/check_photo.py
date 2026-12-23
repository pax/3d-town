"""Visible model edges over the photos: check_photo.py <folder with the photos> <out folder>. Only for looking: the pictures are not published."""
import sys, os, numpy as np, trimesh, plan
from PIL import Image, ImageDraw
KEY = {10: ("_14.jpeg", (300, 380, 3850, 1650), 1), 9: ("vedere-de-sus", (0, 90, 1000, 667), 2), 1: ("6492", (80, 560, 1000, 1260), 2), 4: ("cetatuia img", (130, 0, 960, 440), 2), 3: ("Cetatea_B", (150, 90, 660, 510), 3), 8: ("din-orasul", (0, 70, 640, 340), 3), 6: ("770x540", (140, 10, 770, 510), 2.5), 5: ("aeronav", (820, 380, 2260, 1680), 1)}
sc = trimesh.load("site/cetatuia-1.glb"); V, E, FN, T, n = [], [], [], [], 0
for name, m in sc.geometry.items():
    if name in ("town", "roads", "landscape", "ground"): continue
    m = trimesh.Trimesh(np.round(m.vertices, 3), m.faces); m.merge_vertices(); k = m.face_adjacency_angles > .35; V.append(np.c_[m.vertices[:, 0], -m.vertices[:, 2], m.vertices[:, 1]]); E.append(m.face_adjacency_edges[k] + n); T.append(m.faces + n); n += len(m.vertices)
V, E, T = map(np.concatenate, (V, E, T)); E = E[np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) > 1.3]
for p, (key, (x0, y0, x1, y1), z) in KEY.items():
    f = [a for a in os.listdir(sys.argv[1]) if key in a][0]; im = Image.open(os.path.join(sys.argv[1], f)).convert("RGB").crop((x0, y0, x1, y1)); im = im.resize((int(im.width * z), int(im.height * z)), Image.LANCZOS); k = min(1, 900 / im.width); W, H = int(im.width * k) + 1, int(im.height * k) + 1
    q = plan.Q[p]; R = plan.fit.rots(q[None])[0]; dep = (V - q[:3]) @ R[2]; uv = (plan.proj(p, V) - [x0, y0]) * z; B = np.full((H, W), np.inf); P = uv * k
    for t in T:
        a, b, c = P[t]; lo, hi = np.maximum(np.floor(P[t].min(0)), 0).astype(int), np.minimum(np.ceil(P[t].max(0)), [W - 1, H - 1]).astype(int); D = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if (hi < lo).any() or abs(D) < 1e-6: continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); u = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / D; v = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / D; ok = (u >= -.01) & (v >= -.01) & (u + v <= 1.01); d = dep[t] @ np.stack([1 - u - v, u, v]).reshape(3, -1); d = np.where(ok, d.reshape(X.shape), np.inf); B[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] = np.minimum(B[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1], d)
    d = ImageDraw.Draw(im); s = np.linspace(0, 1, 25)
    for i, j in E:
        pts = P[i] + (P[j] - P[i]) * s[:, None]; de = dep[i] + (dep[j] - dep[i]) * s; g = np.round(pts).astype(int); ok = ((g >= 0) & (g < [W, H])).all(1); vis = np.zeros(25, bool); vis[ok] = de[ok] < B[g[ok, 1], g[ok, 0]] + .5
        for h in range(24):
            if vis[h] and vis[h + 1]: d.line([*(pts[h] / k), *(pts[h + 1] / k)], fill=(0, 70, 255), width=2)
    im.save("%s/over%d.png" % (sys.argv[2], p))
