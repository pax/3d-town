"""overlay.py <picture folder> <out folder>: the edges of the model over the reference views."""
import sys, numpy as np, build
from PIL import Image, ImageDraw
import measure as M, fit
P = build.build(); EDGE = {}
for n, ps in P.items():
    if n in ("surface",): continue
    E = {}
    for t, _ in ps:
        N = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        for tri, nn in zip(np.round(t, 2), N):
            for a, b in ((0, 1), (1, 2), (2, 0)): k = tuple(sorted((tuple(tri[a]), tuple(tri[b])))); E.setdefault(k, []).append(nn)
    EDGE[n] = np.array([k for k, v in E.items() if (len(v) == 1 or min(np.dot(v[0], x) for x in v) < .9) and np.linalg.norm(np.subtract(*k)) > 1.2]) + [*build.O, 0]
for v in M.V:
    o = fit.OFF[v]; im = Image.open(f"{sys.argv[1]}/{v}.png").convert("RGB"); d = ImageDraw.Draw(im)
    for n, e in EDGE.items():
        q, z = M.pix(v, e.reshape(-1, 3)); q = q.reshape(-1, 2, 2); z = z.reshape(-1, 2)
        for (a, b), zz in zip(q, z):
            if zz.min() > 5: d.line([*a, *b], fill=(255, 0, 200) if "wall" in n else (0, 120, 255), width=1)
    im.save(f"{sys.argv[2]}/ov{v}.png")
