"""plan.py <placed.npy> <raw.npz> <tex.png> <out.png>: the scan from above in the frame of the model, with the walls of the model (magenta) and the outlines of OSM (cyan)."""
import sys, numpy as np, build
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None; P = np.load(sys.argv[1]).astype(float); Z = np.load(sys.argv[2]); F = Z["F"].astype(int); U = Z["U"]; T = np.asarray(Image.open(sys.argv[3])); K = 10; X0, X1, Y0, Y1 = -85, 85, -45, 50
w = (P[F][:, :, 0] > X0).all(1) & (P[F][:, :, 0] < X1).all(1) & (P[F][:, :, 1] > Y0).all(1) & (P[F][:, :, 1] < Y1).all(1); F = F[w]; r = np.array([(a, b) for a in np.linspace(.05, .9, 7) for b in np.linspace(.05, .9, 7) if a + b < 1]); I = np.zeros(((Y1 - Y0) * K, (X1 - X0) * K, 3), "u1"); H = np.full(I.shape[:2], -999.)
for a, b in r:
    p = P[F[:, 0]] * (1 - a - b) + P[F[:, 1]] * a + P[F[:, 2]] * b; u = U[F[:, 0]] * (1 - a - b) + U[F[:, 1]] * a + U[F[:, 2]] * b; i, j = ((Y1 - p[:, 1]) * K).astype(int), ((p[:, 0] - X0) * K).astype(int); o = np.argsort(p[:, 2]); i, j, z = i[o], j[o], p[o, 2]; c = T[(u[o, 1] * (T.shape[0] - 1)).astype(int), (u[o, 0] * (T.shape[1] - 1)).astype(int)]
    k = z > H[i, j]; H[i[k], j[k]] = z[k]; I[i[k], j[k]] = c[k]
im = Image.fromarray(I); im.save(sys.argv[4].replace(".png", "-bare.png")); d = ImageDraw.Draw(im); q = lambda p: [(float(x - X0) * K, float(Y1 - y) * K) for x, y in p]; np.save(sys.argv[4] + ".npy", H)
for i, v in build.W.items():
    if "building" in v["tags"] or v["tags"].get("barrier"): p = np.array(v["geom"][0]["pts"]) - build.O; d.line(q(p), fill=(0, 230, 255), width=2)
d.line(q(np.r_[build.RING, build.RING[:1]]), fill=(255, 0, 220), width=3)
for n, ps in build.build().items():
    if n in ("surface", "ruins", "sign"): continue
    for t, _ in ps:
        N = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); v = (np.abs(N[:, 2]) < .05 * np.linalg.norm(N, axis=1)) & (np.linalg.norm(N, axis=1) > 3)
        for x in t[v]: d.line(q(x[:, :2]), fill=(255, 0, 220), width=1)
for x in range(X0, X1, 10): d.text(((x - X0) * K, 2), str(x), fill=(255, 255, 0)); d.line([((x - X0) * K, 0), ((x - X0) * K, 14)], fill=(255, 255, 0))
for y in range(Y0 + 5, Y1, 10): d.text((2, (Y1 - y) * K - 5), str(y), fill=(255, 255, 0))
im.save(sys.argv[4])
