"""Forest: trees at a fixed density and seed on the wooded ground (natural=wood, landuse=forest).

The trees are one prototype mesh that the GLB repeats (EXT_mesh_gpu_instancing). A tile file holds the
prototype once and 24 bytes per tree. The GPU draws `TREE_TRIS` triangles per tree: that is the cost to bound.
"""
import numpy as np
import shapely

TREE_TRIS = 6                      # a six-sided cone without a base
SPACING_M = 14.0                   # one tree for each cell of SPACING_M x SPACING_M, jittered
MAX_TREE_TRIS = 60_000             # triangle budget of all forest trees in one release (about 10 % of the town's 0.5 M)
MAX_TILE_TREES = 6000              # area scene (trails.md section 4): at most this many instances in one tile
TREE_COLOR_BASE = (52, 88, 56)
TREE_COLOR_TIP = (84, 122, 76)
GROUND_DROP_M = 0.3                # the cone base sits this far below the ground, so a slope does not lift it


def scatter(geom, spacing=SPACING_M, seed=1, max_trees=MAX_TREE_TRIS // TREE_TRIS):
    """Tree positions (N, 2) in local metres inside `geom`, on a jittered grid. The grid and the jitter come
    from the seed and the bounding box of `geom`, never from a tile, so the trees do not depend on the tiling.
    When more than `max_trees` fall inside, the ones with the highest random rank are dropped."""
    if geom is None or geom.is_empty:
        return np.zeros((0, 2))
    x0, y0, x1, y1 = geom.bounds
    xs = np.arange(x0, x1 + spacing, spacing)
    ys = np.arange(y0, y1 + spacing, spacing)
    rng = np.random.default_rng([seed, 7])
    gx, gy = np.meshgrid(xs, ys)
    jitter = rng.uniform(-0.4, 0.4, size=(2,) + gx.shape) * spacing
    rank = rng.random(gx.shape)
    pts = np.column_stack([(gx + jitter[0]).ravel(), (gy + jitter[1]).ravel()])
    rank = rank.ravel()
    shapely.prepare(geom)
    inside = shapely.contains_xy(geom, pts[:, 0], pts[:, 1])
    pts, rank = pts[inside], rank[inside]
    if max_trees is not None and len(pts) > max_trees:
        keep = np.sort(np.argsort(rank, kind="stable")[:max_trees])
        pts = pts[keep]
    return pts


def cap_per_tile(points, tiling, cap=MAX_TILE_TREES, seed=1):
    """Area scene: keep at most `cap` trees in each tile. A tile over the cap keeps a random subset (from the seed and the tile index),
    in the original order, so the result does not depend on the other tiles."""
    if not len(points):
        return points
    owner = np.array([tiling.index(x, y) for x, y in points])
    keep = np.ones(len(points), bool)
    for ij in {tuple(o) for o in owner}:
        sel = np.nonzero((owner[:, 0] == ij[0]) & (owner[:, 1] == ij[1]))[0]
        if len(sel) > cap:
            pick = np.random.default_rng([seed, 9, ij[0], ij[1]]).choice(len(sel), cap, replace=False)
            keep[sel] = False
            keep[sel[pick]] = True
    return points[keep]


def sizes(points, seed=1):
    """Crown radius and height of each tree: (N, 2) array, metres."""
    rng = np.random.default_rng([seed, 8])
    return np.column_stack([rng.uniform(2.6, 3.8, len(points)), rng.uniform(7.0, 12.0, len(points))])


def prototype():
    """A tree of radius 1 and height 1 with its base ring at y = 0 (L9: it was 0.2, which lifted the cones 1 to 2 m off the ground). Flat shaded. Return vertices, faces, colours."""
    ang = np.linspace(0, 2 * np.pi, 7)[:-1]
    ring = [(np.cos(a), 0.0, np.sin(a)) for a in ang]
    tip = (0.0, 1.0, 0.0)
    verts, faces, cols = [], [], []
    for k in range(6):
        a, b = ring[k], ring[(k + 1) % 6]
        base = len(verts)
        verts += [a, tip, b]
        cols += [TREE_COLOR_BASE, TREE_COLOR_TIP, TREE_COLOR_BASE]
        faces.append((base, base + 1, base + 2))     # counter-clockwise seen from outside
    return np.array(verts, float), np.array(faces), np.array(cols, np.uint8)
