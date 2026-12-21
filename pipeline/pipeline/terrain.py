"""Terrain: a regular 10 m grid in local metres (x east, y north) on one bare-earth surface.

Heights stored here are absolute elevations. `height()` returns metres above the origin elevation,
that is the scene Y. The interpolation follows the mesh triangles exactly (docs/specs/terrain.md
section 5), so every layer that uses `height()` touches the rendered mesh.
"""
import logging

import numpy as np
import shapely
from shapely import STRtree
import trimesh

from .tiles import halves

log = logging.getLogger("pipeline")
SKIRT_DROP_M = 10.0
SKIRT_SHADE = 0.8
PLINTH_MAX_M = 2.0     # docs/specs/terrain.md section 10: the floor lies at most this far above the lowest outline sample
BURIAL_MAX_M = 3.0     # section 11: the highest outline sample lies at most this far above the floor (T7)
INNER_SKIRT_DROP_M = 3.0   # a tile border towards a tile that is not loaded: a short skirt closes the gap under it (L2)
PLINTH_CAP_M = 5.0     # section 11: the floor of a steep plot rises at most this far above the lowest outline sample


class Terrain:
    def __init__(self, half, cell, elevations, origin_elevation):
        """`half`: half the side of a square scene, or `(half_x, half_y)` of a rectangle (scene contract v2.38). `elevations` has shape (ny+1, nx+1), indexed
        [row=y, col=x], nx = 2*half_x/cell. `half` and `n` exist for a square only; a rectangle uses `hx`, `hy`, `nx`, `ny`."""
        self.hx, self.hy = halves(half)
        self.cell = cell
        self.nx, self.ny = int(round(2 * self.hx / cell)), int(round(2 * self.hy / cell))
        assert elevations.shape == (self.ny + 1, self.nx + 1)
        self.h = (elevations - origin_elevation).astype(np.float64)
        self.origin_elevation = origin_elevation
        self.axis = -self.hx + cell * np.arange(self.nx + 1)
        self.axis_y = -self.hy + cell * np.arange(self.ny + 1)

    @property
    def half(self):
        if self.hx != self.hy:
            raise ValueError("a rectangular terrain has no single `half`: use hx and hy")
        return self.hx

    @property
    def n(self):
        if self.nx != self.ny:
            raise ValueError("a rectangular terrain has no single `n`: use nx and ny")
        return self.nx

    def height(self, x, y):
        """Barycentric height. Every cell splits along the diagonal from its north-west node to its
        south-east node: triangle (a, b, d) in the south-west, (b, c, d) in the north-east."""
        x = np.clip(np.asarray(x, float), -self.hx, self.hx - 1e-9)
        y = np.clip(np.asarray(y, float), -self.hy, self.hy - 1e-9)
        gx, gy = (x + self.hx) / self.cell, (y + self.hy) / self.cell
        i, j = np.floor(gx).astype(int), np.floor(gy).astype(int)
        fx, fy = gx - i, gy - j
        ha, hb = self.h[j, i], self.h[j, i + 1]
        hc, hd = self.h[j + 1, i + 1], self.h[j + 1, i]
        sw = ha + fx * (hb - ha) + fy * (hd - ha)
        ne = hc + (1 - fx) * (hd - hc) + (1 - fy) * (hb - hc)
        return np.where(fx + fy <= 1.0, sw, ne)

    def _triangle_index(self):
        """All terrain triangles as shapely polygons and their STRtree. Built once: a tiled build drapes many pieces."""
        if getattr(self, "_tri_index", None) is None:
            geoms = shapely.polygons(self.triangles_xy())
            self._tri_index = (geoms, STRtree(geoms))
        return self._tri_index

    def triangles_xy(self):
        """All terrain triangles as an array (T, 3, 2), same order as the mesh faces."""
        X0, Y0 = np.meshgrid(self.axis[:-1], self.axis_y[:-1])
        X1, Y1 = X0 + self.cell, Y0 + self.cell
        a, b, c, d = (np.stack([X, Y], -1).reshape(-1, 2) for X, Y in
                      ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)))
        return np.concatenate([np.stack([a, b, d], 1), np.stack([b, c, d], 1)])

    def mesh(self, color):
        """Scene-space mesh (x, y_up, z = -north) with a vertical skirt round the edge."""
        nx, ny = self.nx, self.ny
        X, Y = np.meshgrid(self.axis, self.axis_y)
        verts = np.column_stack([X.ravel(), self.h.ravel(), -Y.ravel()])
        idx = np.arange((ny + 1) * (nx + 1)).reshape(ny + 1, nx + 1)
        a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
        faces = np.concatenate([np.stack([a, b, d], -1).reshape(-1, 3),
                                np.stack([b, c, d], -1).reshape(-1, 3)])
        cols = np.tile(np.array(color, np.uint8), (len(verts), 1))
        # skirt: counter-clockwise walk of the border nodes, outward-facing quads
        border = ([(0, i) for i in range(nx)] + [(j, nx) for j in range(ny)] +
                  [(ny, i) for i in range(nx, 0, -1)] + [(j, 0) for j in range(ny, 0, -1)])
        nodes = [(j, i) for j, i in border]
        bottom = float(self.h.min()) - SKIRT_DROP_M
        sv, sf = [], []
        for (j0, i0), (j1, i1) in zip(nodes, nodes[1:] + nodes[:1]):
            k = len(sv)
            p, q = verts[j0 * (nx + 1) + i0], verts[j1 * (nx + 1) + i1]
            sv += [(p[0], bottom, p[2]), (q[0], bottom, q[2]), tuple(q), tuple(p)]
            sf += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        sv, sf = np.array(sv), np.array(sf) + len(verts)
        shade = np.tile((np.array(color, np.uint8) * SKIRT_SHADE).astype(np.uint8), (len(sv), 1))
        return np.concatenate([verts, sv]), np.concatenate([faces, sf]), np.concatenate([cols, shade])

    def _grid(self):
        """Vertices and faces of the whole grid without skirt (the same triangulation as `mesh`), and the vertex
        normals of that surface. Built once."""
        if getattr(self, "_grid_cache", None) is None:
            nx, ny = self.nx, self.ny
            X, Y = np.meshgrid(self.axis, self.axis_y)
            verts = np.column_stack([X.ravel(), self.h.ravel(), -Y.ravel()])
            idx = np.arange((ny + 1) * (nx + 1)).reshape(ny + 1, nx + 1)
            a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
            faces = np.concatenate([np.stack([a, b, d], -1).reshape(-1, 3), np.stack([b, c, d], -1).reshape(-1, 3)])
            normals = np.asarray(trimesh.Trimesh(verts, faces, process=False).vertex_normals)
            self._grid_cache = (verts, faces, normals)
        return self._grid_cache

    def _skirt(self, nodes, bottom, normal, color, drop=0.0):
        """Vertical skirt quads along consecutive border nodes (j, i), facing `normal`. `bottom` None: each quad reaches
        `drop` metres under the lower of its two border nodes."""
        verts = self._grid()[0]
        n = self.nx
        sv, sf = [], []
        for (j0, i0), (j1, i1) in nodes:
            k = len(sv)
            p, q = verts[j0 * (n + 1) + i0], verts[j1 * (n + 1) + i1]
            b = bottom if bottom is not None else min(p[1], q[1]) - drop
            sv += [(p[0], b, p[2]), (q[0], b, q[2]), tuple(q), tuple(p)]
            sf += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        sv, sf = np.array(sv).reshape(-1, 3), np.array(sf).reshape(-1, 3)
        shade = np.tile((np.array(color, np.uint8) * SKIRT_SHADE).astype(np.uint8), (len(sv), 1))
        return sv, sf, shade, np.tile(np.array(normal, float), (len(sv), 1))

    def tile_mesh(self, x0, y0, x1, y1, color, skirt="", colour_at=None, inner="", inner_drop=INNER_SKIRT_DROP_M):
        """The part of the grid mesh in the local box [x0, x1] x [y0, y1] (grid lines, y north), with the vertex
        normals of the whole surface, so that neighbouring tiles light the shared border alike. `skirt`: any of
        "S", "E", "N", "W": the box sides that get a vertical skirt (the outer edge of the scene). `colour_at(x, y)`
        gives an (N, 3) colour array for local points instead of the plain colour. `inner`: sides that get a short
        skirt of `inner_drop` metres, for the border to a neighbour that is not loaded (it can lie lower, L2). Return
        scene vertices, faces, colours and normals."""
        nx, cell = self.nx, self.cell
        i0, i1 = int(round((x0 + self.hx) / cell)), int(round((x1 + self.hx) / cell))
        j0, j1 = int(round((y0 + self.hy) / cell)), int(round((y1 + self.hy) / cell))
        verts, _, normals = self._grid()
        jj, ii = np.meshgrid(np.arange(j0, j1 + 1), np.arange(i0, i1 + 1), indexing="ij")
        node = jj * (nx + 1) + ii
        local = np.arange(node.size).reshape(node.shape)
        a, b, c, d = local[:-1, :-1], local[:-1, 1:], local[1:, 1:], local[1:, :-1]
        faces = np.concatenate([np.stack([a, b, d], -1).reshape(-1, 3), np.stack([b, c, d], -1).reshape(-1, 3)])
        v, nr = verts[node.ravel()], normals[node.ravel()]
        cols = np.tile(np.array(color, np.uint8), (len(v), 1))
        if colour_at is not None:
            cols = np.asarray(colour_at(v[:, 0], -v[:, 2]), np.uint8)
        bottom = float(self.h.min()) - SKIRT_DROP_M
        # counter-clockwise walk of the sides, as in `mesh`: south (east), east (north), north (west), west (south)
        sides = {"S": ([((j0, i), (j0, i + 1)) for i in range(i0, i1)], (0, 0, 1)),
                 "E": ([((j, i1), (j + 1, i1)) for j in range(j0, j1)], (1, 0, 0)),
                 "N": ([((j1, i), (j1, i - 1)) for i in range(i1, i0, -1)], (0, 0, -1)),
                 "W": ([((j, i0), (j - 1, i0)) for j in range(j1, j0, -1)], (-1, 0, 0))}
        vs, fs, cs, ns = [v], [faces], [cols], [nr]
        count = len(v)
        for side in dict.fromkeys(list(inner) + list(skirt)):
            nodes, normal = sides[side]
            sv, sf, sc, sn = self._skirt(nodes, bottom if side in skirt else None, normal, color, inner_drop)
            vs.append(sv)
            fs.append(sf + count)
            cs.append(sc)
            ns.append(sn)
            count += len(sv)
        return np.concatenate(vs), np.concatenate(fs), np.concatenate(cs), np.concatenate(ns)

    def drape(self, geom, dy):
        """Cut a (multi)polygon by the terrain triangles and lift each piece onto its triangle.
        Return scene vertices and faces."""
        if geom is None or geom.is_empty:
            return np.zeros((0, 3)), np.zeros((0, 3), int)
        tri_geoms, tree = self._triangle_index()
        geom = shapely.make_valid(geom)
        shapely.prepare(geom)
        hit = np.sort(tree.query(geom, predicate="intersects"))
        verts, faces = [], []
        count = 0
        for k in hit:
            piece = shapely.intersection(tri_geoms[k], geom)
            for g in shapely.get_parts(piece):
                if g.geom_type != "Polygon" or g.area < 0.02:
                    continue
                tris = shapely.get_parts(shapely.constrained_delaunay_triangles(g))
                v = np.array([shapely.get_coordinates(t)[:3] for t in tris]).reshape(-1, 2)
                if len(v) == 0:
                    continue
                y = self.height(v[:, 0], v[:, 1]) + dy
                verts.append(np.column_stack([v[:, 0], y, -v[:, 1]]))
                faces.append(np.arange(len(v)).reshape(-1, 3) + count)
                count += len(v)
        if not verts:
            return np.zeros((0, 3)), np.zeros((0, 3), int)
        verts, faces = np.concatenate(verts), np.concatenate(faces)
        # weld the vertices that pieces share along triangle borders
        uniq, inverse = np.unique(np.round(verts, 3), axis=0, return_inverse=True)
        faces = inverse.reshape(-1)[faces]
        a, b, c = (uniq[faces[:, k]] for k in range(3))
        # scene cross product y component: positive when the face looks up
        cross = (b[:, 2] - a[:, 2]) * (c[:, 0] - a[:, 0]) - (b[:, 0] - a[:, 0]) * (c[:, 2] - a[:, 2])
        faces = np.where((cross < 0)[:, None], faces[:, ::-1], faces)
        return uniq, faces[np.abs(cross) > 2e-3]     # drop slivers made by the weld

    def floor_levels(self, poly):
        """Floor rule (docs/specs/terrain.md section 11). Return (z_low, z_floor, z_high): the lowest outline
        sample, the floor level and the highest outline sample, all as scene Y. The floor is the section 10 level
        `min(median, z_low + PLINTH_MAX_M)`, lifted where the uphill side would sink more than BURIAL_MAX_M, but
        never more than PLINTH_CAP_M above the lowest sample."""
        pts = self.outline_samples(poly)
        z = self.height(pts[:, 0], pts[:, 1])
        low, high = float(z.min()), float(z.max())
        floor = min(float(np.median(z)), low + PLINTH_MAX_M)
        return low, max(floor, min(high - BURIAL_MAX_M, low + PLINTH_CAP_M)), high

    def outline_samples(self, poly, step=2.0):
        """Points on every ring of `poly`: the vertices and a sample every `step` metres."""
        pts = []
        for ring in [poly.exterior, *poly.interiors]:
            c = np.array(ring.coords)
            for p, q in zip(c[:-1], c[1:]):
                m = max(int(np.ceil(np.hypot(*(q - p)) / step)), 1)
                pts.append(p + (q - p) * (np.arange(m) / m)[:, None])
        return np.concatenate(pts)


def read_window(path, bounds):
    """Read the raster cells that cover `bounds` (lon_min, lat_min, lon_max, lat_max). Return (array, transform).
    `path` is one file or a list of tiles; a list of several tiles is merged to one mosaic first (brief 42)."""
    import rasterio
    from rasterio.windows import from_bounds
    if isinstance(path, (list, tuple)):
        if len(path) == 1:
            path = path[0]
        else:
            from rasterio.merge import merge
            srcs = [rasterio.open(p) for p in path]
            try:
                mosaic, tf = merge(srcs)
            finally:
                for src in srcs:
                    src.close()
            win = from_bounds(*bounds, transform=tf).round_offsets().round_lengths()
            r0, c0 = max(int(win.row_off), 0), max(int(win.col_off), 0)
            r1, c1 = min(int(win.row_off + win.height), mosaic.shape[1]), min(int(win.col_off + win.width), mosaic.shape[2])
            win = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)
            return mosaic[0, r0:r1, c0:c1].astype("float64"), rasterio.windows.transform(win, tf)
    with rasterio.open(path) as src:
        win = from_bounds(*bounds, transform=src.transform).round_offsets().round_lengths()
        return src.read(1, window=win).astype("float64"), src.window_transform(win)


T1_OPEN_MIN_CELLS = 200      # an area scene: fewer open-ground cells than this, and T1 compares all cells with the wide limit
T1_LIMIT_M, T1_LIMIT_ALL_M = 10.0, 25.0


def t1_open_ground(gedtm, tf, glo, glo_tf, e0, n0, half, crs, wood):
    """T1 for an area scene (docs/specs/trails.md section 3). Compare the medians of GEDTM30 and GLO-30 on the GEDTM30 cells whose
    centre lies inside the scene square and outside `wood` (local metres). The canopy lifts GLO-30 under a forest; a wooded mountain
    would fail the town rule. Fewer than T1_OPEN_MIN_CELLS such cells: compare all cells in the square, limit T1_LIMIT_ALL_M.
    Return (difference in metres, cells used, limit in metres, GEDTM30 median, GLO-30 median, open cells, cells in the square)."""
    import rasterio.transform
    from pyproj import Transformer
    rows, cols = np.indices(gedtm.shape)
    lon, lat = rasterio.transform.xy(tf, rows.ravel(), cols.ravel())
    x, y = Transformer.from_crs(4326, crs, always_xy=True).transform(np.asarray(lon), np.asarray(lat))
    x, y = x - e0, y - n0
    hx, hy = halves(half)
    inside = (np.abs(x) <= hx) & (np.abs(y) <= hy)
    gr, gc = rasterio.transform.rowcol(glo_tf, lon, lat)
    gr, gc = np.clip(np.asarray(gr), 0, glo.shape[0] - 1), np.clip(np.asarray(gc), 0, glo.shape[1] - 1)
    g, o = gedtm.ravel(), glo[gr, gc]
    open_ = inside & ~shapely.contains_xy(wood, x, y) if wood is not None and not wood.is_empty else inside
    n_open, n_all = int(open_.sum()), int(inside.sum())
    if n_open >= T1_OPEN_MIN_CELLS:
        use, limit = open_, T1_LIMIT_M
    else:
        use, limit = inside, T1_LIMIT_ALL_M
        log.warning("T1: only %d open-ground cells (under %d): all %d cells, limit %.0f m", n_open, T1_OPEN_MIN_CELLS, n_all, limit)
    mg, mo = float(np.median(g[use])), float(np.median(o[use]))
    return mg - mo, int(use.sum()), limit, mg, mo, n_open, n_all


def load_terrain(source, window_path, glo_path, e0, n0, half, cell, crs="EPSG:3844", open_ground=None, check_t1=True):
    """Absolute elevations on the grid (rows = north ascending). `source`: 'gedtm30' or 'glo30'.

    gedtm30: the pinned window. glo30: the Copernicus tile (or a list of the tiles that touch the window; `read_window`
    merges them), with a 5 x 5 grey opening and no blur. Both are resampled once to the grid (cubic spline, in `crs`,
    nodes at multiples of `cell` from the origin). The T1 check of docs/specs/terrain.md stops the build when the two
    sources disagree. `open_ground`: None (a town: T1 compares all cells of the window), or the wooded ground as a geometry in
    local metres (an area scene: T1 compares the cells outside it, see `t1_open_ground`). `window_path` None (source 'glo30' only): no GEDTM30 window is pinned, the GLO-30 window comes from
    the scene square and T1 is not run. `check_t1` False skips the T1 test (the `tracks` command drapes on a terrain that a build has already checked).
    """
    import rasterio
    from pyproj import Transformer
    from rasterio.transform import Affine, array_bounds
    from rasterio.warp import Resampling, reproject
    from scipy.ndimage import grey_opening

    if window_path is None:
        if source != "glo30":
            raise ValueError("source gedtm30 needs a GEDTM30 window")
        back = Transformer.from_crs(crs, 4326, always_xy=True)
        hx, hy = halves(half)
        cs = [back.transform(e0 + sx * (hx + 150), n0 + sy * (hy + 150)) for sx in (-1, 1) for sy in (-1, 1)]
        bounds = (min(c[0] for c in cs), min(c[1] for c in cs), max(c[0] for c in cs), max(c[1] for c in cs))
        glo, glo_tf = read_window(glo_path, bounds)
        gedtm = None
        log.info("no GEDTM30 window: test T1 skipped")
    else:
        with rasterio.open(window_path) as src:
            gedtm, tf = src.read(1).astype("float64"), src.transform
            bounds = rasterio.transform.array_bounds(*gedtm.shape, tf)    # (west, south, east, north)
        glo, glo_tf = read_window(glo_path, bounds)
    if gedtm is not None:
        if not np.isfinite(gedtm).all() or (gedtm > 1e6).any():
            raise RuntimeError("T1: the GEDTM30 window holds NoData cells")
        if not check_t1:
            diff, limit = 0.0, 10
        elif open_ground is not None:
            diff, used, limit, mg, mo, n_open, n_all = t1_open_ground(gedtm, tf, glo, glo_tf, e0, n0, half, crs, open_ground)
            log.info("T1 (open ground): %d of %d cells in the square lie outside the wooded ground, %d used; GEDTM30 median %.1f m, "
                     "GLO-30 median %.1f m (difference %.1f m, limit %.0f m)", n_open, n_all, used, mg, mo, diff, limit)
        else:
            diff, limit = float(np.median(gedtm) - np.median(glo)), 10
            log.info("T1: GEDTM30 median %.1f m, GLO-30 median %.1f m (difference %.1f m)", np.median(gedtm), np.median(glo), diff)
        if abs(diff) > limit:
            raise RuntimeError(f"T1: the medians of GEDTM30 and GLO-30 differ by {diff:.1f} m")
    if source == "gedtm30":
        arr, src_tf = gedtm, tf
    elif source == "glo30":
        arr, src_tf = grey_opening(glo, size=5), glo_tf
    else:
        raise ValueError(f"terrain.source must be gedtm30 or glo30, not {source!r}")
    hx, hy = halves(half)
    nx, ny = int(round(2 * hx / cell)), int(round(2 * hy / cell))
    dst_tf = Affine(cell, 0, e0 - hx - cell / 2, 0, -cell, n0 + hy + cell / 2)
    out = np.full((ny + 1, nx + 1), np.nan)
    reproject(arr, out, src_transform=src_tf, src_crs="EPSG:4326", dst_transform=dst_tf, dst_crs=crs,
              resampling=Resampling.cubic_spline, dst_nodata=np.nan)
    if not np.isfinite(out).all():
        raise RuntimeError("the terrain grid reaches beyond the DEM window")
    z = out[::-1]                      # row 0 = south
    log.debug("terrain %s: min %.1f max %.1f m", source, z.min(), z.max())
    return z
