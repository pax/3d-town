"""The sea and the structures on it (brief 24, rule 1).

OSM maps the sea as `natural=coastline` lines. `features.sea_polygon` turns them into a polygon inside the terrain box.
The sea is one flat surface at sea level in the `water` layer. The terrain under it is pushed below the surface (`lower_under`),
so that the smoothed 30 m model cannot poke through or move the waterline. Piers, breakwaters, groynes and quays stand on the
sea as low grey prisms in the `piers` layer.
"""
import numpy as np
import shapely
from shapely.geometry.polygon import orient

SEA_LEVEL_M = 0.0      # absolute elevation of the sea in the terrain model: GEDTM30 holds a median of 0.00 m over the Black Sea at Constanta
SEA_DROP_M = 1.0       # the terrain under the sea lies this far below the sea surface
SKIRT_DEPTH_M = 2.5    # the sea edge at the scene border gets a wall of this depth
SHORE_BAND_M = 15.0    # land nodes within this distance of the sea polygon get a height range (brief 29): a mesh triangle that crosses the coastline reaches one cell diagonal (14 m) inland
SHORE_LIFT_M = 0.05    # at the coastline a land node lies this far above the sea surface
SHORE_SLOPE = 0.12     # and may rise this much for each metre of distance from the coastline (7 degrees)
PIER_HEIGHT_M = {"pier": 1.0, "breakwater": 2.5, "groyne": 1.2, "quay": 0.8}     # top above the sea surface (assumed)
PIER_DEPTH_M = 1.5     # a pier prism reaches this far below the sea surface
PIER_TOP = (158, 158, 154)
PIER_SIDE = (126, 126, 122)


def sea_y(origin_elevation, level_m=SEA_LEVEL_M):
    """Scene Y of the sea surface. `level_m`: absolute elevation of the sea in the terrain model (town.yaml `sea.level_m`)."""
    return level_m - origin_elevation


def lower_under(terrain, geom, y):
    """Push every terrain node inside `geom` down to at most `y - SEA_DROP_M` (scene Y). Return the node count."""
    if geom is None or geom.is_empty:
        return 0
    X, Y = np.meshgrid(terrain.axis, terrain.axis_y)
    # a node on the scene border or on the waterline goes down too
    inside = shapely.intersects_xy(geom, X.ravel(), Y.ravel()).reshape(X.shape)
    terrain.h[inside] = np.minimum(terrain.h[inside], y - SEA_DROP_M)
    terrain._tri_index = None
    terrain._grid_cache = None
    return int(inside.sum())


def shore_clamp(terrain, geom, y):
    """Brief 29. A land node within SHORE_BAND_M of the sea polygon is kept in the range [y + lift, y + lift + slope * distance]
    (scene Y). The sea nodes lie 1 m under the surface, so a mesh triangle on the coastline then crosses the sea plane inland
    of the coastline: the sea surface (an exact polygon) draws the waterline, and no terrain pokes through it. Without this
    clamp a land node 3 m high (a quay edge) pulled the crossing out into the sea as a zigzag of the 10 m mesh. Return the node count."""
    if geom is None or geom.is_empty:
        return 0
    X, Y = np.meshgrid(terrain.axis, terrain.axis_y)
    px, py = X.ravel(), Y.ravel()
    near = shapely.dwithin(geom, shapely.points(px, py), SHORE_BAND_M) & ~shapely.intersects_xy(geom, px, py)
    d = shapely.distance(geom, shapely.points(px[near], py[near]))
    h = terrain.h.ravel()
    lo = y + SHORE_LIFT_M
    h[near] = np.clip(h[near], lo, lo + SHORE_SLOPE * d)
    terrain.h = h.reshape(terrain.h.shape)
    terrain._tri_index = None
    terrain._grid_cache = None
    return int(near.sum())


def _ccw_triangles(geom):
    """Triangles of a (multi)polygon as an array (T, 3, 2), counter-clockwise in the local plane (x east, y north)."""
    out = []
    for g in shapely.get_parts(geom):
        if g.geom_type != "Polygon" or g.area < 0.05:
            continue
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(g)):
            c = np.array(t.exterior.coords)[:3]
            cross = (c[1, 0] - c[0, 0]) * (c[2, 1] - c[0, 1]) - (c[1, 1] - c[0, 1]) * (c[2, 0] - c[0, 0])
            out.append(c if cross > 0 else c[::-1])
    return np.array(out).reshape(-1, 3, 2)


def flat_mesh(geom, y):
    """A horizontal surface at scene height `y` over a (multi)polygon. Return scene vertices and faces (facing up)."""
    t = _ccw_triangles(geom)
    if not len(t):
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    v = t.reshape(-1, 2)
    return np.column_stack([v[:, 0], np.full(len(v), y), -v[:, 1]]), np.arange(len(v)).reshape(-1, 3)


def edge_skirt(geom, y, half, depth=SKIRT_DEPTH_M, tol=1e-3):
    """A wall under every edge of `geom` that lies on the border of the scene square (|x| or |y| equal to `half`), from
    `y` down by `depth`, facing outwards. Return scene vertices and faces."""
    hh = tuple(half) if isinstance(half, (tuple, list)) else (half, half)
    verts, faces = [], []
    for g in shapely.get_parts(geom):
        if g.geom_type != "Polygon":
            continue
        g = orient(g, 1.0)
        c = np.array(g.exterior.coords)
        for a, b in zip(c[:-1], c[1:]):
            on = any(abs(a[k]) > hh[k] - tol and abs(b[k]) > hh[k] - tol and np.sign(a[k]) == np.sign(b[k]) for k in (0, 1))
            if not on:
                continue
            k = len(verts)
            # outward for a counter-clockwise ring: bottom a, bottom b, top b, top a
            verts += [(a[0], y - depth, -a[1]), (b[0], y - depth, -b[1]), (b[0], y, -b[1]), (a[0], y, -a[1])]
            faces += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    return np.array(verts, float).reshape(-1, 3), np.array(faces, np.int64).reshape(-1, 3)


def sea_surface(geom, y, half):
    """Sea surface and its border wall as one mesh."""
    v, f = flat_mesh(geom, y)
    sv, sf = edge_skirt(geom, y, half)
    if len(sv):
        f = np.concatenate([f, sf + len(v)]) if len(f) else sf
        v = np.concatenate([v, sv]) if len(v) else sv
    return v, f


def prism(poly, y_bottom, y_top, top_rgb=PIER_TOP, side_rgb=PIER_SIDE):
    """A closed-top prism on a polygon (flat top at scene height `y_top`, sides down to `y_bottom`; no bottom face). Return
    scene vertices, faces, colours."""
    poly = orient(poly, 1.0)
    verts, faces, cols = [], [], []
    tv, tf = flat_mesh(poly, y_top)
    verts.append(tv), faces.append(tf), cols.append(np.tile(top_rgb, (len(tv), 1)))
    count = len(tv)
    for ring in [poly.exterior, *poly.interiors]:
        c = np.array(ring.coords)
        for a, b in zip(c[:-1], c[1:]):
            q = np.array([(a[0], y_bottom, -a[1]), (b[0], y_bottom, -b[1]), (b[0], y_top, -b[1]), (a[0], y_top, -a[1])])
            verts.append(q), faces.append(np.array([(0, 1, 2), (0, 2, 3)]) + count), cols.append(np.tile(side_rgb, (4, 1)))
            count += 4
    return np.concatenate(verts), np.concatenate(faces), np.concatenate(cols).astype(np.uint8)


def pier_pieces(piers, sea, region):
    """The pier prisms to draw: [(height above the sea, Polygon)]. `piers`: [(kind, geometry)] from `features.split_features`.
    Only the part within 4 m of the sea stays (a quay far from the water has nothing to stand on). One polygon per
    connected piece, so that a piece belongs to one tile."""
    if sea is None or sea.is_empty:
        return []
    near = sea.buffer(4.0)
    out = []
    for kind in sorted(PIER_HEIGHT_M):
        geoms = [g for k, g in piers if k == kind]
        if not geoms:
            continue
        u = shapely.make_valid(shapely.unary_union(geoms)).intersection(near).intersection(region)
        out += [(PIER_HEIGHT_M[kind], p) for p in shapely.get_parts(u) if p.geom_type == "Polygon" and p.area >= 2.0]
    return out
