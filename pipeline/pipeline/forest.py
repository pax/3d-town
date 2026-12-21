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


# ---- area scenes: the viewer makes the trees (scene contract v2.37, brief T08 part B) ----------------------------------------------
# The tile file holds no tree. The viewer scatters the trees of a tile from this rule and from the layers of the tile. `scatter_lattice` is the
# reference of the rule on exact polygons: the build uses it for its statistics, and the tests compare the viewer rule with it.

LATTICE_JITTER = 0.4                 # a tree lies up to this many cells from its lattice node
CROWN_RADIUS_M = (2.6, 3.8)          # as `sizes`: radius and height are uniform in these ranges, from the hash of the lattice node
CROWN_HEIGHT_M = (7.0, 12.0)
MARGIN_BAND_M, MARGIN_ROAD_M, MARGIN_BUILDING_M = 2.0, 1.0, 2.0      # no crown centre this close to a piste band, a road or trail, a building
GOLDEN_HASH = {(0, 0, 0, 1): 0x65B9B98E, (-3, 7, 2, 1): 0xE3C55DC6, (123, -456, 4, 42): 0xA7787076}      # (a, b, k, seed): the tests of both sides check these values


def hash32(a, b, k, seed):
    """The hash of the scatter rule (uint32 arrays or scalars): two lattice indices, a salt `k` (0 x, 1 z, 2 rank, 3 radius, 4 height) and the seed.
    The viewer has the same function in `forest-scatter.ts`; each step is a 32-bit wrap."""
    m = np.uint32
    a, b = np.asarray(a, np.int64).astype(np.uint32), np.asarray(b, np.int64).astype(np.uint32)
    with np.errstate(over="ignore"):
        h = np.full(np.shape(a), (int(seed) ^ 0x9E3779B9) & 0xFFFFFFFF, np.uint32)
        h = (h ^ a) * m(0x85EBCA6B)
        h ^= h >> m(13)
        h = (h ^ b) * m(0xC2B2AE35)
        h ^= h >> m(16)
        h = (h ^ m(k)) * m(0x27D4EB2F)
        h ^= h >> m(15)
        h = h * m(0x165667B1)
        h ^= h >> m(13)
    return h


def lattice(box, spacing=SPACING_M, seed=1):
    """The tree candidates in the local box (x0, y0, x1, y1), y north: positions (N, 2) in local metres, rank in [0, 1), crown radius and height. The lattice
    lies in scene coordinates: node (a, b) is at x = a * spacing, z = b * spacing (z south), and the tree stands up to LATTICE_JITTER * spacing from it.
    A tree belongs to the tile that holds its position (`Tiling.index`)."""
    x0, y0, x1, y1 = box
    a = np.arange(int(np.floor(x0 / spacing)) - 1, int(np.ceil(x1 / spacing)) + 2)
    b = np.arange(int(np.floor(-y1 / spacing)) - 1, int(np.ceil(-y0 / spacing)) + 2)
    A, B = np.meshgrid(a, b)
    A, B = A.ravel(), B.ravel()
    u = lambda k: hash32(A, B, k, seed).astype(np.float64) / 4294967296.0
    x = (A + (u(0) - 0.5) * 2 * LATTICE_JITTER) * spacing
    z = (B + (u(1) - 0.5) * 2 * LATTICE_JITTER) * spacing
    keep = (x >= x0) & (x < x1) & (-z > y0) & (-z <= y1)
    rank, radius, height = u(2), CROWN_RADIUS_M[0] + u(3) * (CROWN_RADIUS_M[1] - CROWN_RADIUS_M[0]), CROWN_HEIGHT_M[0] + u(4) * (CROWN_HEIGHT_M[1] - CROWN_HEIGHT_M[0])
    return np.column_stack([x, -z])[keep], rank[keep], radius[keep], height[keep]


def scatter_lattice(free, tiling, spacing=SPACING_M, seed=1, cap=MAX_TILE_TREES, cut=None):
    """The reference of the viewer rule: the lattice trees inside `free` (shapely, local metres; the wooded ground less the ground that a road, water or a building
    covers, each with its margin), not inside `cut` (the piste bands with their margin), at most `cap` for each tile (the lowest ranks stay). Return the positions
    (N, 2), the sizes (N, 2) (radius, height) and the number of trees that `cut` removed."""
    if free is None or free.is_empty:
        return np.zeros((0, 2)), np.zeros((0, 2)), 0
    pts, rank, radius, height = lattice(free.bounds, spacing, seed)
    shapely.prepare(free)
    inside = shapely.contains_xy(free, pts[:, 0], pts[:, 1])
    pts, rank, radius, height = pts[inside], rank[inside], radius[inside], height[inside]
    removed = 0
    if cut is not None and not cut.is_empty and len(pts):
        shapely.prepare(cut)
        hit = shapely.contains_xy(cut, pts[:, 0], pts[:, 1])
        removed = int(hit.sum())
        pts, rank, radius, height = pts[~hit], rank[~hit], radius[~hit], height[~hit]
    if cap is not None and len(pts):
        owner = np.array([tiling.index(x, y) for x, y in pts])
        keep = np.ones(len(pts), bool)
        for ij in {tuple(o) for o in owner}:
            sel = np.nonzero((owner[:, 0] == ij[0]) & (owner[:, 1] == ij[1]))[0]
            if len(sel) > cap:
                keep[sel] = False
                keep[sel[np.argsort(rank[sel], kind="stable")[:cap]]] = True
        pts, radius, height = pts[keep], radius[keep], height[keep]
    return pts, np.column_stack([radius, height]), removed
