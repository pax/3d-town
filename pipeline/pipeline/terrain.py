"""Terrain: a regular grid in local metres (x east, y north), smoothed Copernicus DEM.

Heights stored here are absolute elevations. `height()` returns metres above the origin elevation,
that is the scene Y. The interpolation follows the mesh triangles exactly, so a base that is
computed from `height()` touches the rendered mesh.
"""
import logging

import numpy as np
import shapely
from shapely import Polygon
import trimesh

log = logging.getLogger("pipeline")


class Terrain:
    def __init__(self, half, cell, elevations, origin_elevation):
        """`elevations` has shape (n+1, n+1), indexed [row=y, col=x], n = 2*half/cell."""
        self.half, self.cell = half, cell
        self.n = int(round(2 * half / cell))
        assert elevations.shape == (self.n + 1, self.n + 1)
        self.h = (elevations - origin_elevation).astype(np.float64)
        self.origin_elevation = origin_elevation
        self.axis = -half + cell * np.arange(self.n + 1)

    def height(self, x, y):
        x = np.clip(np.asarray(x, float), -self.half, self.half - 1e-9)
        y = np.clip(np.asarray(y, float), -self.half, self.half - 1e-9)
        gx, gy = (x + self.half) / self.cell, (y + self.half) / self.cell
        i, j = np.floor(gx).astype(int), np.floor(gy).astype(int)
        fx, fy = gx - i, gy - j
        ha, hb = self.h[j, i], self.h[j, i + 1]
        hc, hd = self.h[j + 1, i + 1], self.h[j + 1, i]
        low = ha + fx * (hb - ha) + fy * (hc - hb)     # triangle a, b, c
        up = ha + fx * (hc - hd) + fy * (hd - ha)      # triangle a, c, d
        return np.where(fx >= fy, low, up)

    def triangles_xy(self):
        """All terrain triangles as an array (T, 3, 2), same order as the mesh faces."""
        n, ax = self.n, self.axis
        X0, Y0 = np.meshgrid(ax[:-1], ax[:-1])
        X1, Y1 = X0 + self.cell, Y0 + self.cell
        a, b, c, d = (np.stack([X, Y], -1).reshape(-1, 2) for X, Y in
                      ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)))
        return np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])

    def mesh(self, color):
        """Scene-space mesh. Vertices (x, y_up, z = -north)."""
        n = self.n
        X, Y = np.meshgrid(self.axis, self.axis)
        verts = np.column_stack([X.ravel(), self.h.ravel(), -Y.ravel()])
        idx = np.arange((n + 1) ** 2).reshape(n + 1, n + 1)
        a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
        faces = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3),
                                np.stack([a, c, d], -1).reshape(-1, 3)])
        return verts, faces, np.tile(np.array(color, np.uint8), (len(verts), 1))

    def drape(self, geom, dy):
        """Clip a (multi)polygon to the terrain triangles. Return scene vertices and faces."""
        if geom is None or geom.is_empty:
            return np.zeros((0, 3)), np.zeros((0, 3), int)
        tris = self.triangles_xy()
        tri_geoms = shapely.polygons(tris)
        geom = shapely.make_valid(geom)
        shapely.prepare(geom)
        hit = np.nonzero(shapely.intersects(tri_geoms, geom))[0]
        verts, faces = [], []
        count = 0
        for k in hit:
            piece = shapely.intersection(tri_geoms[k], geom)
            for g in getattr(piece, "geoms", [piece]):
                if g.geom_type != "Polygon" or g.area < 0.02:
                    continue
                v, f = trimesh.creation.triangulate_polygon(g, engine="earcut")
                y = self.height(v[:, 0], v[:, 1]) + dy
                verts.append(np.column_stack([v[:, 0], y, -v[:, 1]]))
                f = f.copy()
                # keep the face normal upward in the scene (x, y_up, -north)
                a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
                cross = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
                f[cross < 0] = f[cross < 0][:, ::-1]
                faces.append(f + count)
                count += len(v)
        if not verts:
            return np.zeros((0, 3)), np.zeros((0, 3), int)
        verts, faces = np.concatenate(verts), np.concatenate(faces)
        # weld the vertices that pieces share along triangle borders
        uniq, inverse = np.unique(np.round(verts, 3), axis=0, return_inverse=True)
        faces = inverse.reshape(-1)[faces]
        a, b, c = (uniq[faces[:, k]] for k in range(3))
        cross = (b[:, 0] - a[:, 0]) * (a[:, 2] - c[:, 2]) - (a[:, 2] - b[:, 2]) * (c[:, 0] - a[:, 0])
        return uniq, faces[np.abs(cross) > 2e-3]     # drop slivers made by the weld


def load_dem_terrain(dem_path, to_lonlat, half, cell, smooth_sigma_px=1.5):
    """Sample the smoothed DSM on the terrain grid. `to_lonlat(e, n)` maps local metres to lon, lat."""
    import rasterio
    from scipy.ndimage import gaussian_filter, minimum_filter
    from scipy.interpolate import RegularGridInterpolator

    n = int(round(2 * half / cell))
    ax = -half + cell * np.arange(n + 1)
    X, Y = np.meshgrid(ax, ax)
    lon, lat = to_lonlat(X, Y)
    with rasterio.open(dem_path) as ds:
        pad = 6
        r0, c0 = ds.index(lon.min(), lat.max())
        r1, c1 = ds.index(lon.max(), lat.min())
        win = rasterio.windows.Window(c0 - pad, r0 - pad, c1 - c0 + 2 * pad + 1, r1 - r0 + 2 * pad + 1)
        arr = ds.read(1, window=win).astype(np.float64)
        tf = ds.window_transform(win)
    # DSM: roofs and trees make bumps. A 3x3 minimum removes thin peaks, then a Gaussian smooths.
    arr = gaussian_filter(minimum_filter(arr, size=3), smooth_sigma_px)
    rows, cols = arr.shape
    lons = tf.c + tf.a * (np.arange(cols) + 0.5)
    lats = tf.f + tf.e * (np.arange(rows) + 0.5)       # descending
    interp = RegularGridInterpolator((lats[::-1], lons), arr[::-1], bounds_error=True)
    z = interp(np.column_stack([lat.ravel(), lon.ravel()])).reshape(lon.shape)
    log.debug("DEM terrain: min %.1f max %.1f m", z.min(), z.max())
    return z
