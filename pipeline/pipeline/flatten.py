"""No false hill under a large building (docs/specs/terrain.md section 13, brief 140, `terrain.flatten: true`).

GEDTM30 keeps a part of the height of a large building as ground. The rule finds these rises against a plane through the ground
round the building and replaces the nodes under it with a harmonic surface. It only lowers nodes."""
import logging

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from shapely.ops import unary_union

from .terrain import Terrain

log = logging.getLogger("pipeline")
GROUP_MIN_M2 = 1500.0      # an outline or a touching group of outlines under this area is not judged
RING_M = (20.0, 60.0)      # the ground that gives the plane: this far outside the group
MARGIN_M = 30.0            # the nodes this far round the group are replaced
RISE_MIN_M = 2.5           # median of the ground inside the group above the plane
RING_RMS_M = 2.0           # the ring is nearly a plane: root mean square distance from it
SLOPE_MAX = 0.06           # and nearly level: a citadel hill or a terrace edge is not


def _samples(geom, step):
    """Points of the lattice with `step` (multiples of it) inside `geom`."""
    if geom.is_empty:
        return np.zeros(0), np.zeros(0)
    x0, y0, x1, y1 = geom.bounds
    X, Y = np.meshgrid(np.arange(np.floor(x0 / step), np.ceil(x1 / step) + 1) * step, np.arange(np.floor(y0 / step), np.ceil(y1 / step) + 1) * step)
    inside = shapely.contains_xy(geom, X.ravel(), Y.ravel())
    return X.ravel()[inside], Y.ravel()[inside]


def measure(terrain, polys, water=None, box=None):
    """One record for each outline or touching group of at least GROUP_MIN_M2: `geom`, `area`, `rise` (median ground inside minus
    the ring plane), `rms` (of the ring about the plane) and `slope` (of the plane). `water`: ground that is no part of a ring."""
    parts = shapely.get_parts(unary_union([p.buffer(0.5, join_style="mitre") for p in polys]))
    big = [g for g in parts if g.area >= GROUP_MIN_M2]
    others = unary_union(big + ([water] if water is not None else []))
    box = box if box is not None else shapely.box(-terrain.hx, -terrain.hy, terrain.hx, terrain.hy)
    out = []
    for g in big:
        ring = g.buffer(RING_M[1]).difference(g.buffer(RING_M[0])).intersection(box).difference(others)
        xr, yr = _samples(ring, 5.0)
        xi, yi = _samples(g.intersection(box), 3.0)
        if len(xr) < 20 or len(xi) < 3:
            continue
        A = np.column_stack([xr, yr, np.ones(len(xr))])
        zr = terrain.height(xr, yr)
        c = np.linalg.lstsq(A, zr, rcond=None)[0]
        out.append(dict(geom=g, area=float(g.area), rise=float(np.median(terrain.height(xi, yi) - np.column_stack([xi, yi, np.ones(len(xi))]) @ c)),
                        rms=float(np.sqrt(((zr - A @ c) ** 2).mean())), slope=float(np.hypot(c[0], c[1]))))
    return out


def is_false_rise(r):
    return r["rise"] > RISE_MIN_M and r["rms"] <= RING_RMS_M and r["slope"] <= SLOPE_MAX


def harmonic(z, free):
    """`z` with the nodes of `free` replaced by the solution of Laplace's equation. The other nodes are the boundary values;
    there is no flux through the edge of the grid. `free` must not be the whole grid."""
    ny, nx = z.shape
    idx = np.full(z.shape, -1)
    r, c = np.nonzero(free)
    n = len(r)
    idx[r, c] = np.arange(n)
    rows, cols, diag, rhs = [], [], np.zeros(n), np.zeros(n)
    for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        here = np.flatnonzero((r + dr >= 0) & (r + dr < ny) & (c + dc >= 0) & (c + dc < nx))
        nr, nc = r[here] + dr, c[here] + dc
        diag[here] += 1
        inner = free[nr, nc]
        rows.append(here[inner]), cols.append(idx[nr[inner], nc[inner]])
        rhs[here[~inner]] += z[nr[~inner], nc[~inner]]
    rows, cols = np.concatenate(rows), np.concatenate(cols)
    a = coo_matrix((np.concatenate([np.full(len(rows), -1.0), diag]), (np.concatenate([rows, np.arange(n)]), np.concatenate([cols, np.arange(n)]))),
                   shape=(n, n)).tocsc()
    out = z.copy()
    out[r, c] = splu(a).solve(rhs)
    return out


def flatten(elev, half, cell, polys, water=None, keep=None, box=None, also=()):
    """`elev` (absolute, rows = north ascending) without the false rises under the large outlines of `polys`. `water`: these nodes
    stay. `keep`: ground with a relief of its own (a mesh relief, a rampart); a group whose margin touches it stays whole.
    `also` (brief 148, a reviewed override): outlines whose group is flattened even when the gate rejects it."""
    terrain = Terrain(half, cell, elev, 0.0)
    records = measure(terrain, polys, water, box)
    fills = []
    points = [p.representative_point() for p in also]
    for p in points:
        if not any(r["geom"].intersects(p) for r in records):
            raise ValueError(f"flatten_also: the outline at ({p.x:.0f}, {p.y:.0f}) is in no group of {GROUP_MIN_M2:.0f} m2 or more")
    for r in (r for r in records if is_false_rise(r) or any(r["geom"].intersects(p) for p in points)):
        fill = r["geom"].buffer(MARGIN_M)
        if keep is not None and fill.intersects(keep):
            log.info("flatten: a group of %.0f m2 with a rise of %.1f m touches a relief of its own: it stays", r["area"], r["rise"])
            continue
        fills.append((r, fill))
    log.info("flatten: %d groups of %.0f m2 or more, %d with a false rise", len(records), GROUP_MIN_M2, len(fills))
    if not fills:
        return elev
    X, Y = np.meshgrid(terrain.axis, terrain.axis_y)
    free = shapely.contains_xy(unary_union([f for _, f in fills]), X, Y)
    if water is not None and not water.is_empty:
        free &= ~shapely.contains_xy(water, X, Y)
    out = np.minimum(elev, harmonic(elev, free))
    after = Terrain(half, cell, out, 0.0)
    for r, _ in fills:
        p = r["geom"].representative_point()
        now = next((s for s in measure(after, [r["geom"].buffer(-0.5, join_style="mitre")], water, box)), None)
        log.info("flatten: (%.0f, %.0f) %.0f m2: rise %.1f -> %s m (ring rms %.2f m, slope %.1f %%)", p.x, p.y, r["area"], r["rise"],
                 "?" if now is None else f"{now['rise']:.1f}", r["rms"], 100 * r["slope"])
    log.info("flatten: %d terrain nodes lowered, at most %.1f m", int((elev - out > 0.01).sum()), float((elev - out).max()))
    return out
