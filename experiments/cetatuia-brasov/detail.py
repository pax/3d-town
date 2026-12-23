"""The coloured scan as a web mesh: detail.py prep <work folder>, then node pack.mjs <work folder>, then detail.py atlas <work folder>.

prep: places the points, cuts the socle, and gives each point the normal of the full scan and its distance to the edge of the scan (the page blends the ground there).
pack.mjs reduces the triangles and compresses them (site/scan.bin). atlas writes the texture in two sizes (site/atlas-4k.webp first, then atlas-8k.webp on a large screen)."""
import sys, numpy as np, shapely
from scipy.ndimage import distance_transform_edt, binary_closing
from scan import transform
W = sys.argv[2]


def prep():
    z = np.load(W + "/tex.npz"); V, U, F = z["V"], z["U"], z["F"].astype(np.int64); X = transform(V, np.load("scan-place.npy")); v = X[F]; n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); c = v.mean(1)
    # the socle: its bottom and its side wall. The side is the outermost near-vertical surface; the rim of the ground stays
    st = .25; ix = lambda p: tuple(((p[:, :2] - [-70, -60]) / st).astype(int).T); up = n[:, 2] > .5 * np.linalg.norm(n, axis=1); G = np.zeros((560, 540), bool); G[ix(c[up])] = True; G = binary_closing(G, iterations=3); D = distance_transform_edt(np.pad(G, 1))[1:-1, 1:-1] * st
    low = V[F][:, :, 2].min(1) < V[:, 2].min() + .25; side = (D[ix(c)] < .8) & (n[:, 2] < .35 * np.linalg.norm(n, axis=1)); F = F[~(low | side)]; print("socle triangles cut", int((low | side).sum()))
    _, p = np.unique(np.round(X, 4).view([("", X.dtype)] * 3).ravel(), return_inverse=True); v = X[F]; n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); N = np.stack([np.bincount(p[F].ravel(), np.repeat(n[:, k], 3), p.max() + 1) for k in range(3)], 1); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; N = N[p]
    u, i = np.unique(F, return_inverse=True); X, U, N, F = X[u], U[u], N[u], i.reshape(-1, 3); rim = np.minimum(D[ix(X)], 12)
    np.c_[X[:, 0], X[:, 2], -X[:, 1]].astype("<f4").tofile(W + "/d.pos"); U.astype("<f4").tofile(W + "/d.uv"); np.c_[N[:, 0], N[:, 2], -N[:, 1]].astype("<f4").tofile(W + "/d.nor"); rim.astype("<f4").tofile(W + "/d.rim"); F.astype("<u4").tofile(W + "/d.idx"); np.savez(W + "/rim.npz", D=D.astype("f4"), x0y0step=[-70, -60, st]); print(len(X), "points", len(F), "triangles, uv", U.min(0), U.max(0))


def atlas():
    from PIL import Image; Image.MAX_IMAGE_PIXELS = None; im = Image.open(W + "/atlas.jpg").convert("RGB"); im.save("site/atlas-8k.webp", quality=72, method=4); im.resize((4096, 4096), Image.LANCZOS).save("site/atlas-4k.webp", quality=74, method=4)


if __name__ == "__main__": {"prep": prep, "atlas": atlas}[sys.argv[1]]()
