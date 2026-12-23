"""Fewer triangles for the town scene, with the same look: used by build_scan.py --town.

tin():  the ground as large cells where it is flat and small cells where it bends. Neighbouring cells share their points, so there is no crack.
hidden(): the faces that no view from above the horizon sees (feet in the ground, walls inside walls)."""
import numpy as np, shapely
from shapely import box


def tin(regions, z, tol, bend=None, top=24., low=3., extra=()):
    """`regions`: [(polygon, colour)], without overlap. `z(x, y)`: the height. `bend(x, y)`: the height for the test, when `z` has an edge that `extra` lines follow.
    A cell is cut in four while the plane through its middle leaves the ground by more than `tol` metres."""
    bend = bend or z; whole = shapely.unary_union([p for p, _ in regions]); x0, y0, x1, y1 = whole.bounds; leaves = []

    def cut(x, y, s):
        c = box(x, y, x + s, y + s)
        if not whole.intersects(c): return
        if s > low:
            k = np.arange(0, s + .01, .75); X, Y = np.meshgrid(x + k, y + k); m = shapely.contains_xy(whole, X, Y)
            if m.sum() > 3:
                Z = bend(X, Y)[m]; A = np.c_[X[m], Y[m], np.ones(m.sum())]
                if abs(Z - A @ np.linalg.lstsq(A, Z, rcond=None)[0]).max() > tol: [cut(x + a * s / 2, y + b * s / 2, s / 2) for a in (0, 1) for b in (0, 1)]; return
        leaves.append(c)
    [cut(x, y, top) for x in np.arange(x0, x1, top) for y in np.arange(y0, y1, top)]
    lines = shapely.unary_union([c.boundary for c in leaves] + [p.boundary for p, _ in regions] + list(extra)); out = {c: [] for _, c in regions}; cells = shapely.get_parts(shapely.polygonize(shapely.get_parts(lines))); mid = shapely.point_on_surface(cells)
    for p, c in regions:
        for h in cells[shapely.contains(p, mid)]:
            for t in shapely.constrained_delaunay_triangles(h).geoms: out[c].append(np.array(t.exterior.coords)[:3, :2])
    res = []
    for _, c in regions:
        T = np.array(out[c]); t = np.dstack([T, z(T[..., 0], T[..., 1])[..., None]]); w = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]; t[w < 0] = t[w < 0][:, ::-1]; res.append((t[abs(w) > 2e-3], c))
    return res


def hidden(tris, step=.12, cell=.2, slack=.3):
    """True for each triangle that is behind something in all 145 directions (elevation 3 to 90 degrees). A triangle with one free sample stays."""
    t = np.asarray(tris, float); n = np.clip(np.ceil(np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1) / step).astype(int), 1, 260); P, I = [], []
    for k in np.unique(n):
        m = np.flatnonzero(n == k); a, b = np.meshgrid(np.arange(k + 1), np.arange(k + 1)); f = a + b <= k; u, v = (a[f] + .33) / (k + 1), (b[f] + .33) / (k + 1); q = t[m]; s = q[:, None, 0] + u[None, :, None] * (q[:, None, 1] - q[:, None, 0]) + v[None, :, None] * (q[:, None, 2] - q[:, None, 0]); P.append(s.reshape(-1, 3)); I.append(np.repeat(m, len(u)))
    P, I = np.concatenate(P).astype("f4"), np.concatenate(I); seen = np.zeros(len(t), bool); D = [(a, e) for e in (3, 12, 25, 40, 60, 78) for a in range(0, 360, 15)] + [(0, 90)]
    for a, e in D:
        a, e = np.radians(a), np.radians(e); r = np.array([np.cos(a), np.sin(a), 0]); w = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); u = np.cross(w, r); x, y = (((P @ k.astype("f4")) / cell).astype("i4") for k in (r, u)); d = P @ w.astype("f4"); x -= x.min(); y -= y.min(); g = x * (int(y.max()) + 1) + y; B = np.full(g.max() + 1, -1e9, "f4"); np.maximum.at(B, g, d); seen[I[d >= B[g] - slack]] = True
    return ~seen


def merge(t, dec=3, grid=.01):
    """The same surface with fewer triangles: faces in one plane that touch become one outline, cut again. A group that does not get smaller stays."""
    t = np.asarray(t, float); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1); t, n, a = t[a > 1e-4], n[a > 1e-4], a[a > 1e-4]; n = n / a[:, None]; left = np.ones(len(t), bool); out = []
    for i in np.argsort(-a, kind="stable"):
        if not left[i]: continue
        o, w = t[i].mean(0), n[i]; g = np.flatnonzero(left & (n @ w > .9998) & (abs((t - o) @ w).max(1) < .02)); left[g] = False; new = t[g]
        if len(g) > 1:
            r = np.cross(w, [0, 0, 1.] if abs(w[2]) < .9 else [1., 0, 0]); r /= np.linalg.norm(r); u = np.cross(w, r); P = shapely.polygons(np.stack([(new - o) @ r, (new - o) @ u], -1)); U = shapely.unary_union(P, grid_size=grid); A = U.area; U = U.simplify(grid)
            T = [np.array(c.exterior.coords)[:3] for p in getattr(U, "geoms", [U]) if p.geom_type == "Polygon" and p.area > 1e-3 for c in shapely.constrained_delaunay_triangles(p).geoms]
            if T and len(T) < len(g) and abs(sum(shapely.area(shapely.polygons(T))) - A) < .01 * A + .02:
                q = np.array(T); q = o + q[..., :1] * r + q[..., 1:] * u; f = np.einsum("ij,j->i", np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), w) < 0; q[f] = q[f][:, ::-1]; new = q
        out.append(new)
    return np.concatenate(out) if out else t
