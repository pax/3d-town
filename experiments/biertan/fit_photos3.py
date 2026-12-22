"""Pinhole cameras of the two aerial photos (1.Biertan*: from the east; 2.Biertan*: from the south-east), solved against the model's tower tops, held fixed.
Then heights: a ray through a photo point meets the vertical face above a known OSM wall line. Writes fit3.npz.
Usage: fit_photos3.py [<photo1.jpg> <photo2.jpg> <out folder>] also draws the edges of biertan-2.glb over the photos."""
import sys, numpy as np, fit_photos2 as g
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
f, ax, c, BF, SZ = g.f, g.ax, g.c, (18.4, 36.8), np.array([650., 528.])
P1 = [((*c("5800"), 26.1), (532, 372)), (ax(5.4, 33.5), (701, 314)), (ax(18.8, 25.4), (704, 393)), ((*c("5827"), 21.5), (887, 441)), ((*c("5782"), 28.9), (917, 341)), ((*c("5782"), 22.3), (916, 394)), ((*BF, 20.2), (976, 440)), ((-13.3, 12.6, 23), (770, 378)), ((-11.4, -14.6, 23), (624, 383))]
P2 = [((*c("5800"), 26.1), (453, 546)), (ax(-12.4, 33.5), (453, 390)), (ax(5.4, 33.5), (607, 402)), (ax(18.8, 25.4), (718, 478)), ((*c("5827"), 21.5), (800, 447)), ((*c("5782"), 28.9), (631, 364)), ((*BF, 20.2), (768, 424)), ((-11.4, -14.6, 23), (422, 506)), ((8, 1, 35.4), (632, 384))]


def rot(q):                                                               # rows: right, down, forward
    a, e, r = np.radians(q[3:6]); fw = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), -np.sin(e)]); rt = np.array([np.cos(a), -np.sin(a), 0.]); dn = np.cross(fw, rt); return np.array([rt * np.cos(r) + dn * np.sin(r), dn * np.cos(r) - rt * np.sin(r), fw])


def proj(q, X):                                                           # q: position, heading, down, roll, focal length, radial distortion
    p = (np.atleast_2d(np.asarray(X, float)) - q[:3]) @ rot(q).T; u = p[:, :2] / p[:, 2:3]; return SZ + q[6] * u * (1 + q[7] * (u ** 2).sum(1))[:, None]


def ray(q, uv):
    w = (np.asarray(uv, float) - SZ) / q[6]; u = w.copy()
    for _ in range(20): u = w / (1 + q[7] * (u ** 2).sum())
    return np.array([*u, 1.]) @ rot(q)


def on_line(q, uv, line):
    """Where the ray meets the vertical face above a polyline; the hit nearest to the camera is first."""
    d, o, out = ray(q, uv), q[:3], []
    for a, b in zip(line, line[1:]):
        M = np.array([d[:2], -(b - a)]).T
        if abs(np.linalg.det(M)) < 1e-9: continue
        t, s = np.linalg.solve(M, a - o[:2])
        if t > 0 and -.01 <= s <= 1.01: out.append((t, o + t * d))
    return [x for _, x in sorted(out, key=lambda v: v[0])]


# heights read from the winter photo, which is almost level: ring wall foot, top and foot of the middle wall at its east corner
P1 += [((28.2, 11, -4.7), (770, 652)), ((26.3, 20.5, -4.8), (840, 650)), ((54.2, 13.8, -7.2), (815, 800)), ((54.2, 13.8, -14.6), (815, 862))]
# corners with a height that is solved: name of the height, OSM corner, pixel. Camera 0 is photo 1, camera 1 is photo 2.
gB, gC, gD, gM = (-28.4, -67.5), (-27.2, -61.2), (-34.3, -59.9), c("5817")
FREE = [(0, "gate top", gM, (363, 516)), (0, "gate eave", gB, (341, 540)), (0, "gate eave", gC, (371, 540)), (0, "gate eave", gD, (385, 533)), (0, "gate foot", gC, (373, 579)), (1, "gate top", gM, (21, 982)), (1, "gate eave", gC, (80, 998)), (1, "gate eave", gB, (20, 1045)), (1, "gate foot", gC, (97, 1050)),
  (0, "long eave", (53, -21.9), (488, 813)), (0, "long eave", (30.7, -52.4), (301, 715)), (0, "long foot S", (30.7, -52.4), (303, 738)), (0, "long foot N", (53, -21.9), (487, 848)), (1, "long eave", (53, -21.9), (985, 940)), (1, "long foot N", (53, -21.9), (980, 966)),
  (1, "lard top", c("5812"), (166, 657)), (1, "lard eave", (-35, -37.9), (190, 744)), (1, "lard eave", (-41.7, -37.4), (139, 730)), (1, "lard eave", (-34.5, -31.6), (228, 714)), (1, "lard foot NE", (-34.5, -31.6), (243, 787)), (1, "lard foot SE", (-35, -37.9), (205, 812)),
  (0, "bastion eave", (21, -18.3), (556, 570)), (0, "bastion eave", (26.7, -9.4), (622, 585)), (0, "bastion foot S", (21, -18.3), (557, 632)), (0, "bastion foot E", (26.7, -9.4), (622, 650)), (1, "bastion eave", (21, -18.3), (675, 741)), (1, "bastion eave", (26.7, -9.4), (750, 700)), (1, "bastion foot S", (21, -18.3), (675, 807)), (1, "bastion foot E", (26.7, -9.4), (749, 770))]
ZN = list(dict.fromkeys(n for _, n, _, _ in FREE))


def solve():
    fix = [(i, X, u) for i, P in enumerate((P1, P2)) for X, u in P]; start = [[95, 5, 45, 262, 18, 0, 900, 0], [42, -101, 68, 343, 25, 0, 960, 0]]
    def r(v):
        q = v[:16].reshape(2, 8); z = dict(zip(ZN, v[16:])); return np.array([proj(q[i], X)[0] - u for i, X, u in fix] + [proj(q[i], [*xy, z[n]])[0] - u for i, n, xy, u in FREE])
    z0 = [{"top": -6, "eave": -11, "foot": -17}[n.split()[1]] if n[0] in "gl" and n[:4] != "lard" else {"top": 10, "eave": 1 if n[0] == "l" else 2.3, "foot": -8 if n[0] == "l" else -5}[n.split()[1]] for n in ZN]
    s = least_squares(lambda v: np.r_[(r(v) / 3).ravel(), v[[5, 13]] / 2, v[[7, 15]] / .04, (v[[6, 14]] - 950) / 400], np.r_[np.ravel(start), z0], loss="soft_l1", x_scale=np.r_[np.tile([20, 20, 20, 5, 5, 2, 100, .05], 2), np.full(len(ZN), 3.)], max_nfev=2000); J = np.linalg.pinv(s.jac.T @ s.jac); return s.x, r(s.x), len(fix), np.sqrt(np.diag(J))


if __name__ == "__main__":
    v, R, nf, sd = solve(); out = dict(p1=v[:8], p2=v[8:16]); print("p1", v[:8].round(2).tolist(), "\np2", v[8:16].round(2).tolist()); print("rms px", np.sqrt((R ** 2).mean()).round(1), "\nfixed", R[:nf].round().astype(int).tolist())
    for (i, n, xy, u), e in zip(FREE, R[nf:]): print("  photo", i + 1, n, xy, e.round().astype(int).tolist())
    for n, z, d in zip(ZN, v[16:], sd[16:]): print("%-16s %6.1f +- %.1f" % (n, z, d))
    np.savez(f.S + "/fit3.npz", **out)
    if len(sys.argv) > 3:
        import trimesh; from PIL import Image, ImageDraw
        sc = trimesh.load(f.S + "/site/biertan-2.glb")
        for nm, src in zip(("p1", "p2"), sys.argv[1:]):
            im = Image.open(src).convert("RGB"); im = im.resize((im.width * 2, im.height * 2)); d = ImageDraw.Draw(im); q = out[nm]
            for n, m in sc.geometry.items():
                if n in ("ground", "landscape", "village", "roads"): continue
                m = trimesh.Trimesh(np.round(m.vertices, 3), m.faces); m.merge_vertices(); v = np.c_[m.vertices[:, 0], -m.vertices[:, 2], m.vertices[:, 1]]; F = v[m.faces]; nrm = np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]); fn = ((q[:3] - F[:, 0]) * nrm).sum(1) > 0
                e = m.face_adjacency_edges[(fn[m.face_adjacency[:, 0]] | fn[m.face_adjacency[:, 1]]) & (m.face_adjacency_angles > .3)]; e = e[np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1) > 1.2]; e = e[((v[e] - q[:3]) @ rot(q)[2] > 5).all(1)]; p = proj(q, v) * 2
                for i, j in e: d.line([*p[i], *p[j]], fill=(0, 60, 255) if n != "context" else (0, 170, 90), width=1)
            im.crop((300, 560, 2400, 1900) if nm == "p1" else (0, 640, 2300, 2112)).save(sys.argv[3] + "/" + nm + "-over.png")
