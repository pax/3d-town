"""Turn buildings, terrain and surfaces into the layers of the scene contract."""
from dataclasses import dataclass, field
import logging

import numpy as np
import shapely
from shapely.geometry.polygon import orient

from .roofs import build_roof, pick_shape
from .terrain import Terrain

log = logging.getLogger("pipeline")

PALETTE = {
    "terrain": (178, 172, 150),
    "road": (150, 148, 142),
    "plaza": (214, 205, 184),
    "green": (132, 160, 112),
    "water": (120, 160, 182),
    "context": (176, 176, 180),
    "tree": (96, 132, 84),
    "landmark_wall": (222, 212, 190),
    "landmark_roof": (112, 150, 138),
}
PLASTER = [(228, 208, 164), (234, 218, 186), (216, 176, 138), (206, 192, 164),
           (238, 228, 204), (200, 172, 124), (222, 196, 150), (190, 180, 160)]
CLAY = (176, 82, 58)


@dataclass
class Building:
    fid: int
    osm: str
    poly: object                     # shapely Polygon, local metres (x east, y north)
    kind: str = "building"           # building | landmark | context
    name: str | None = None
    tags: dict = field(default_factory=dict)
    height_m: float = 8.0
    eave_m: float | None = None
    eave_hint: float | None = None   # wall height from floor counts; the roof adds its rise
    levels: float | None = None
    roof_shape: str = "flat"
    height_method: str = "default"
    height_source: dict = field(default_factory=dict)
    model: object = None             # a landmark model (see landmarks.py): replaces the generated volume


class Layer:
    def __init__(self, with_fid=True):
        self.v, self.f, self.c, self.fid = [], [], [], []
        self.n = 0
        self.with_fid = with_fid

    def add(self, verts, faces, color, fid=0):
        verts = np.asarray(verts, float)
        if len(verts) == 0 or len(faces) == 0:
            return
        self.v.append(verts)
        self.f.append(np.asarray(faces, np.int64) + self.n)
        col = np.asarray(color, np.uint8)
        self.c.append(np.tile(col, (len(verts), 1)) if col.ndim == 1 else col)
        self.fid.append(np.full(len(verts), fid, np.float32))
        self.n += len(verts)

    def arrays(self):
        if not self.v:
            return None
        v = np.concatenate(self.v)
        c = np.concatenate(self.c)
        c = np.column_stack([c, np.full(len(c), 255, np.uint8)]) if c.shape[1] == 3 else c
        return v, np.concatenate(self.f), c, (np.concatenate(self.fid) if self.with_fid else None)


def _vary(rgb, rng, amount):
    k = 1 + rng.uniform(-amount, amount)
    return tuple(int(np.clip(x * k, 0, 255)) for x in rgb)


def wall_color(fid, seed):
    rng = np.random.default_rng([seed, fid, 1])
    return _vary(PLASTER[rng.integers(len(PLASTER))], rng, 0.04)


def roof_color(fid, seed):
    rng = np.random.default_rng([seed, fid, 2])
    r, g, b = CLAY
    k = rng.uniform(-0.12, 0.12)
    return (int(np.clip(r * (1 + k), 0, 255)), int(np.clip(g * (1 + 1.4 * k), 0, 255)),
            int(np.clip(b * (1 + 1.4 * k), 0, 255)))


def _wall_quads(ring_pts, base_y, ox=0.0):
    """Walls for one ring. ring_pts (P, 3): x, north, z above base; closed (first == last).
    Returns scene verts and faces. Ring direction decides the outward side (exterior CCW)."""
    v, f = [], []
    for p, q in zip(ring_pts[:-1], ring_pts[1:]):
        if np.hypot(q[0] - p[0], q[1] - p[1]) < 0.02:
            continue
        k = len(v)
        v += [(p[0], base_y, -p[1]), (q[0], base_y, -q[1]),
              (q[0], base_y + q[2], -q[1]), (p[0], base_y + p[2], -p[1])]
        f += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        # degenerate top (gable corner): both triangles still valid, one may be flat
    return np.array(v).reshape(-1, 3), np.array(f).reshape(-1, 3)


def _roof_faces(tris, base_y):
    """Scene verts and faces from roof triangles (M, 3, 3) with local x, north, z."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    cross = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    keep = np.abs(cross) > 2e-3          # drop sliver triangles: their normal is numerical noise
    tris, cross = tris[keep].copy(), cross[keep]
    flip = cross < 0
    tris[flip] = tris[flip][:, ::-1]
    flat = tris.reshape(-1, 3)
    verts = np.column_stack([flat[:, 0], base_y + flat[:, 2], -flat[:, 1]])
    return verts, np.arange(len(verts)).reshape(-1, 3)


def building_base(poly, terrain):
    """Lowest terrain height under the footprint (ring points and grid nodes inside)."""
    pts = [np.array(r.coords) for r in [poly.exterior, *poly.interiors]]
    pts = np.concatenate(pts)
    x0, y0, x1, y1 = poly.bounds
    gx = terrain.axis[(terrain.axis >= x0) & (terrain.axis <= x1)]
    gy = terrain.axis[(terrain.axis >= y0) & (terrain.axis <= y1)]
    if len(gx) and len(gy):
        G = np.array(np.meshgrid(gx, gy)).reshape(2, -1).T
        G = G[shapely.contains_xy(poly, G[:, 0], G[:, 1])]
        pts = np.concatenate([pts, G])
    c = poly.centroid
    pts = np.concatenate([pts, [[c.x, c.y]]])
    h = terrain.height(pts[:, 0], pts[:, 1])
    return float(h.min()), float(h.max())


def add_building(b, terrain, layers, seed):
    poly = orient(b.poly, 1.0)
    low, high = building_base(poly, terrain)
    base = low - 0.2
    shape = "flat" if b.kind == "context" else pick_shape(poly, b.tags.get("roof:shape"))
    roof = build_roof(poly, b.height_m, shape, None if b.kind == "context" else b.eave_hint)
    b.roof_shape, b.eave_m = roof.shape, round(roof.eave_m, 2)
    b.height_m = round(roof.height_m, 2)
    if b.kind == "context":
        wc, rc = PALETTE["context"], PALETTE["context"]
        wl, rl = layers["context"], layers["context"]
    elif b.kind == "landmark":
        wc, rc = PALETTE["landmark_wall"], PALETTE["landmark_roof"]
        wl = rl = layers["landmarks"]
    else:
        wc, rc = wall_color(b.fid, seed), roof_color(b.fid, seed)
        wl, rl = layers["walls"], layers["roofs"]
    for ring in [poly.exterior, *poly.interiors]:
        pts = roof.wall_ring(ring.coords)
        v, f = _wall_quads(pts, base)
        wl.add(v, f, wc, b.fid)
    v, f = _roof_faces(roof.triangles, base)
    rl.add(v, f, rc if b.kind != "context" else tuple(int(x * 0.88) for x in rc), b.fid)
    return base, high - base      # base height and the deepest buried wall depth


def tree_mesh(x, north, ground_y, h=6.5, r=2.4):
    """Low crown: a stretched octahedron-like shape with 6 sides, 14 triangles (no trunk)."""
    ang = np.linspace(0, 2 * np.pi, 6, endpoint=False)
    ring_lo = [(x + r * 0.8 * np.cos(a), ground_y + h * 0.35, -(north + r * 0.8 * np.sin(a))) for a in ang]
    ring_hi = [(x + r * np.cos(a), ground_y + h * 0.62, -(north + r * np.sin(a))) for a in ang]
    verts = [(x, ground_y + h * 0.2, -north), *ring_lo, *ring_hi, (x, ground_y + h, -north)]
    f = []
    for i in range(6):
        j = (i + 1) % 6
        f += [(0, 1 + j, 1 + i), (1 + i, 1 + j, 7 + j), (1 + i, 7 + j, 7 + i), (7 + i, 7 + j, 13)]
    return np.array(verts), np.array(f)


def build_scene(buildings, terrain: Terrain, surfaces, trees, seed):
    """Return {layer name: (verts, faces, colors, fid or None)}.

    `surfaces`: list of (layer, colour key, geometry, dy) draped on the terrain.
    `trees`: list of (x, north).
    """
    layers = {"terrain": Layer(False), "roads": Layer(False), "water": Layer(False),
              "green": Layer(False), "walls": Layer(), "roofs": Layer(), "context": Layer(),
              "landmarks": Layer(), "trees": Layer(False)}
    v, f, c = terrain.mesh(PALETTE["terrain"])
    layers["terrain"].add(v, f, c)
    for layer, key, geom, dy in surfaces:
        v, f = terrain.drape(geom, dy)
        layers[layer].add(v, f, PALETTE[key])
    bases = {}
    for b in buildings:
        if b.model is not None:
            layers["landmarks"].add(*b.model.arrays(), fid=b.fid)
            continue
        bases[b.fid] = add_building(b, terrain, layers, seed)
    for x, n in trees:
        gy = float(terrain.height(x, n))
        v, f = tree_mesh(x, n, gy)
        layers["trees"].add(v, f, PALETTE["tree"])
    out = {k: l.arrays() for k, l in layers.items()}
    return {k: v for k, v in out.items() if v is not None}, bases   # bases: fid -> (base_y, buried_m)
