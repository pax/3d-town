"""The INP scan in the frame of this model: scan.py <cetatuia_-_brasov.stl> <work folder>. Writes scan.npz (vertices, triangles of the citadel with its ground), relief.npz (ground heights, 0.5 m).

The scan (8,578,011 triangles, metres, no colour) leans 1.5 degrees: 36 wall directions give the slope below. The citadel is one connected piece; the other 727,760 pieces are twelve
computer trees. Yaw and shift come from the walls of the photo model, which stands on the OSM outlines (site/cetatuia-1.glb). Scale stays that of the scan: the photo model is 0.5% off.
"""
import sys, os, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.ndimage import distance_transform_edt, median_filter, minimum_filter
LEAN = (1.46, -.42)                                                        # degrees, slope of the scan's own horizontal plane along its x and y


def level(V):
    s = np.tan(np.radians(LEAN)); up = np.array([-s[0], -s[1], 1]); up /= np.linalg.norm(up); x = np.cross([0, 1., 0], up); x /= np.linalg.norm(x); return V @ np.array([x, np.cross(up, x), up]).T


def read(path):
    D = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]); v = np.asarray(np.memmap(path, D, mode="r", offset=84)["v"]).reshape(-1, 3); b = v.view("<u4").astype(np.uint64)
    k = (b[:, 0] * np.uint64(0x9E3779B97F4A7C15)) ^ (b[:, 1] * np.uint64(0xC2B2AE3D27D4EB4F)) ^ ((b[:, 2] + np.uint64(77)) * np.uint64(0x165667B19E3779F9)); k ^= k >> np.uint64(31)
    _, i, inv = np.unique(k, return_index=True, return_inverse=True); F = inv.reshape(-1, 3); assert np.array_equal(v[i][inv[::97]], v[::97]); return v[i].astype(float), F


def main_piece(V, F):
    g = coo_matrix((np.ones(len(F) * 2, "i1"), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(len(V),) * 2); l = connected_components(g, False)[1]; fl = l[F[:, 0]]; F = F[fl == np.bincount(fl).argmax()]; u, inv = np.unique(F, return_inverse=True); return V[u], inv.reshape(-1, 3)


def transform(V, T): c, s = np.cos(-T[0]), np.sin(-T[0]); return (level(V) - T[1:4]) @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]]).T + T[4:7]


if __name__ == "__main__":
    src, out = sys.argv[1:3]; T = np.load("scan-place.npy"); V, F = main_piece(*read(src)); X = transform(V, T); v = X[F]; n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); A = np.linalg.norm(n, axis=1); n /= np.maximum(A, 1e-12)[:, None]
    # the socle: its bottom is one plane in the scan's own frame, its sides hang from the rim
    z0 = V[:, 2]; low = z0[F].min(1) < z0.min() + .25; print("triangles", len(F), "that touch the socle bottom", low.sum()); F, n, A = F[~low], n[~low], A[~low]
    np.savez(os.path.join(out, "scan.npz"), X=X.astype("<f4"), F=F.astype("<u4")); print("bounds", X.min(0).round(2), X.max(0).round(2))
