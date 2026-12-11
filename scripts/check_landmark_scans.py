#!/usr/bin/env python3
"""Brief 19, task A: measure the INP photogrammetry scans of Brasov landmarks (GLB) and compare with the parametric models.

Step 1 (this module, `sample`): read the geometry of a GLB without decoding textures (JSON chunk + BIN chunk,
numpy), apply the node transforms, and sample points on the triangles (area weighted). Save an .npz of points
in the file's own units (before any scale fit).

Run with the pipeline's Python (not `uv run`):
  PY=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline/bin/python
  $PY -I scripts/check_landmark_scans.py sample <scan.glb> <out.npz> [--n 3000000]
"""
import argparse
import json
import struct
import sys
from pathlib import Path

import numpy as np

COMP = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_glb(path):
    f = open(path, "rb")
    magic, version, length = struct.unpack("<4sII", f.read(12))
    assert magic == b"glTF", magic
    js, binary = None, None
    while f.tell() < length:
        clen, ctype = struct.unpack("<II", f.read(8))
        data = f.read(clen)
        if ctype == 0x4E4F534A:
            js = json.loads(data)
        elif ctype == 0x004E4942:
            binary = data
    return js, binary


def accessor(js, binary, idx):
    a = js["accessors"][idx]
    bv = js["bufferViews"][a["bufferView"]]
    dt = np.dtype(COMP[a["componentType"]])
    n = NCOMP[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride")
    if stride and stride != dt.itemsize * n:
        raw = np.frombuffer(binary, np.uint8, count=stride * a["count"], offset=off).reshape(a["count"], stride)
        arr = np.frombuffer(np.ascontiguousarray(raw[:, :dt.itemsize * n]).tobytes(), dt).reshape(a["count"], n)
    else:
        arr = np.frombuffer(binary, dt, count=a["count"] * n, offset=off).reshape(a["count"], n)
    if a.get("normalized"):
        arr = arr.astype(np.float32) / np.iinfo(dt).max
    return arr


def node_matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    m = np.eye(4)
    s = node.get("scale", [1, 1, 1])
    t = node.get("translation", [0, 0, 0])
    q = node.get("rotation", [0, 0, 0, 1])
    x, y, z, w = q
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m[:3, :3] = R * np.array(s)
    m[:3, 3] = t
    return m


def load_triangles(path):
    """Return (vertices float64 (N,3) in glTF world axes, triangles int (M,3), info dict)."""
    js, binary = read_glb(path)
    info = {"extensionsUsed": js.get("extensionsUsed"), "meshes": len(js["meshes"]), "nodes": len(js["nodes"]),
            "asset": js.get("asset")}
    if js.get("extensionsUsed") and any(e in js["extensionsUsed"] for e in ("KHR_draco_mesh_compression", "EXT_meshopt_compression")):
        raise RuntimeError(f"compressed geometry: {js['extensionsUsed']}")
    verts, tris, base = [], [], 0
    scene = js["scenes"][js.get("scene", 0)]

    def walk(ni, parent):
        nonlocal base
        node = js["nodes"][ni]
        m = parent @ node_matrix(node)
        if "mesh" in node:
            for prim in js["meshes"][node["mesh"]]["primitives"]:
                if prim.get("mode", 4) != 4:
                    continue
                p = accessor(js, binary, prim["attributes"]["POSITION"]).astype(np.float64)
                p = p @ m[:3, :3].T + m[:3, 3]
                if "indices" in prim:
                    idx = accessor(js, binary, prim["indices"]).reshape(-1, 3).astype(np.int64)
                else:
                    idx = np.arange(len(p)).reshape(-1, 3)
                verts.append(p)
                tris.append(idx + base)
                base += len(p)
        for c in node.get("children", []):
            walk(c, m)
    for n in scene["nodes"]:
        walk(n, np.eye(4))
    V = np.concatenate(verts)
    T = np.concatenate(tris)
    info["n_vertices"], info["n_faces"] = int(len(V)), int(len(T))
    return V, T, info


def sample_points(V, T, n, seed=1):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    area_total = area.sum()
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(T), size=n, p=area / area_total)
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    pts = a[pick] * (1 - s)[:, None] + b[pick] * (s * (1 - r2))[:, None] + c[pick] * (s * r2)[:, None]
    # normals of the picked faces (for wall / roof separation)
    nrm = np.cross(b - a, c - a)[pick]
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    return pts, nrm, area_total



# ----------------------------------------------------------------------------- fit to the OSM outline
CROP = "/Volumes/geana/NAS-devbox/3d-cities/work/brasov/crop-09719ad0-d70a24.osm"
YAML = Path(__file__).resolve().parents[1] / "towns/brasov/overrides/landmarks.yaml"
SCANS = {"casa_sfatului": "casa_sfatului", "biserica_neagra": "neagra", "turnul_alb": "alb", "turnul_negru": "negru",
         "poarta_ecaterinei": "ecaterinei", "bastionul_tesatorilor": "bastion", "biserica_sf_nicolae": "sf_nicolae",
         "poarta_schei": "schei",
         "biserica_petru_pavel": "petru_pavel", "biserica_adormirea": "adormirea"}   # landmark key -> scan short name
# the two Part 3 churches have a spec (landmarks.md, section 18.2) but no entry in landmarks.yaml yet
EXTRA_CFG = {"biserica_petru_pavel": {"name": "Biserica Sf. Petru si Pavel", "outline": "way/271476824",
                                      "expect": {"area_m2": 898.4, "angle_deg": -12.52}},
             "biserica_adormirea": {"name": "Biserica Adormirea Maicii Domnului", "outline": "way/314375354",
                                    "expect": {"area_m2": 376.4, "angle_deg": 56.41}}}


# Scan level (y, scan units) where the low slice for the fit starts. Default: the lowest strong level of up-facing faces
# (the top of the terrain slab). Set by hand where the building stands on a rock or a slope (side views, report section A).
G_FIT = {"turnul_negru": 0.0, "turnul_alb": -5.5}


def osm_frame(key, cfg, raw):
    """Outline of a landmark in its spec frame (u, v) in metres: translate to the area centroid, rotate by the frame angle.
    The angle comes from the spec (`expect.angle_deg`, with `axis_fold`), as the pipeline's check_guard does."""
    from shapely import Polygon
    P = cfg.get(key) or EXTRA_CFG[key]
    wid = int(P["outline"].split("/")[1])
    refs = raw["ways"][wid][0]
    poly = Polygon([raw["xy"][r] for r in refs])
    c = poly.centroid
    ang = float(P["expect"]["angle_deg"])
    ca, sa = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    uv = Polygon([((x - c.x) * ca + (y - c.y) * sa, -(x - c.x) * sa + (y - c.y) * ca) for x, y in poly.exterior.coords])
    return uv, (c.x, c.y, ang)


BAND = (0.04, 0.45)     # fraction of the building height above the base level: the band of near-vertical faces used for the fit


def wall_points(d, g, n_max=6000, seed=2):
    """Points of near-vertical faces in the lowest part of the building, without the border of the terrain slab.
    Plan coordinates are (x, -z): the proper rotation to a map seen from above with y up."""
    p = d["pts"].astype(np.float64)
    nrm = d["nrm"].astype(np.float32)
    top = np.percentile(p[:, 1], 99.9)
    H = top - g
    m = (np.abs(nrm[:, 1]) < 0.3) & (p[:, 1] > g + BAND[0] * H) & (p[:, 1] < g + BAND[1] * H)
    x0, x1 = p[:, 0].min(), p[:, 0].max()
    z0, z1 = p[:, 2].min(), p[:, 2].max()
    e = 0.012
    m &= (p[:, 0] > x0 + e * (x1 - x0)) & (p[:, 0] < x1 - e * (x1 - x0)) & (p[:, 2] > z0 + e * (z1 - z0)) & (p[:, 2] < z1 - e * (z1 - z0))
    q = np.column_stack([p[m, 0], -p[m, 2]])
    rng = np.random.default_rng(seed)
    if len(q) > n_max:
        q = q[rng.choice(len(q), n_max, replace=False)]
    return q


def initial_ground(d):
    """Lowest strong level of up-facing faces: the top of the terrain slab. Returns y."""
    p = d["pts"]
    nrm = d["nrm"].astype(np.float32)
    up = nrm[:, 1] > 0.85
    y = p[up, 1]
    top = np.percentile(p[:, 1], 99.9)
    lo = p[:, 1].min()
    h, e = np.histogram(y, bins=np.linspace(lo, lo + 0.20 * (top - lo), 81))
    ok = np.where(h > 0.25 * h.max())[0]
    return float(0.5 * (e[ok[0]] + e[ok[0] + 1]))


class Fitter:
    def __init__(self, poly, q):
        from scipy import ndimage
        from scipy.spatial import cKDTree
        self.poly, self.q = poly, q
        minx, miny, maxx, maxy = poly.buffer(25).bounds
        self.res = 0.1
        self.x0, self.y0 = minx, miny
        nx, ny = int((maxx - minx) / self.res) + 1, int((maxy - miny) / self.res) + 1
        edge = np.zeros((ny, nx), bool)
        b = poly.exterior
        L = b.length
        pts = np.array([b.interpolate(t).coords[0] for t in np.arange(0, L, 0.05)])
        ix = np.clip(((pts[:, 0] - minx) / self.res).astype(int), 0, nx - 1)
        iy = np.clip(((pts[:, 1] - miny) / self.res).astype(int), 0, ny - 1)
        edge[iy, ix] = True
        self.dist = ndimage.distance_transform_edt(~edge) * self.res
        self.bpts = np.array([b.interpolate(t).coords[0] for t in np.arange(0, L, 0.5)])
        self.tree = cKDTree(q)
        self.ndimage = ndimage
        self.centre_q = np.median(q, axis=0)

    def transform(self, par, q=None):
        phi, ls, tx, ty, mir = par
        q = self.q if q is None else q
        s = np.exp(ls)
        c, si = np.cos(phi), np.sin(phi)
        x = q[:, 0] * (-1 if mir else 1)
        return np.column_stack([s * (c * x - si * q[:, 1]) + tx, s * (si * x + c * q[:, 1]) + ty])

    def cost(self, par, trunc=1.0, both=True):
        w = self.transform(par)
        ix = (w[:, 0] - self.x0) / self.res
        iy = (w[:, 1] - self.y0) / self.res
        d = self.ndimage.map_coordinates(self.dist, [iy, ix], order=1, mode="nearest")
        c1 = np.minimum(d, trunc).mean()
        if not both:
            return c1
        # the other direction: every boundary sample should have scan wall points near it
        from scipy.spatial import cKDTree
        t = cKDTree(w)
        d2, _ = t.query(self.bpts)
        return c1 + np.minimum(d2, 3 * trunc).mean()

    def fit(self, s_lo, s_hi, mirrors=(True, False), n_s=36):
        best = []
        cen = np.array(self.poly.centroid.coords[0])
        for mir in mirrors:
            for phi in np.radians(np.arange(0, 360, 3)):
                for ls in np.log(np.geomspace(s_lo, s_hi, n_s)):
                    par0 = (phi, ls, 0.0, 0.0, mir)
                    w0 = self.transform(par0)
                    t = cen - np.median(w0, axis=0)
                    par = (phi, ls, t[0], t[1], mir)
                    best.append((self.cost(par, both=True), par))
        best.sort(key=lambda a: a[0])
        # refine the best distinct candidates
        from scipy.optimize import minimize
        out, seen = [], []
        for c0, par in best[:600]:
            key = (par[4], round(np.degrees(par[0]) / 12), round(par[1] / 0.15))
            if key in seen:
                continue
            seen.append(key)
            if len(seen) > 14:
                break
            mir = par[4]
            f = lambda x: self.cost((x[0], x[1], x[2], x[3], mir))
            r = minimize(f, [par[0], par[1], par[2], par[3]], method="Nelder-Mead",
                         options={"xatol": 1e-3, "fatol": 1e-5, "maxiter": 1500})
            out.append((r.fun, (r.x[0], r.x[1], r.x[2], r.x[3], mir)))
        out.sort(key=lambda a: a[0])
        return out



def proper_twins(par):
    """An improper solution (mirror) of a nearly symmetric outline has proper twins: the same solution reflected across the
    u axis (v -> -v) or the v axis (u -> -u) of the outline. A scan is never mirrored, so only proper solutions count."""
    phi, ls, tx, ty, mir = par
    assert mir
    return [(np.pi - phi, ls, tx, -ty, False), (-phi, ls, -tx, ty, False)]


def refine_proper(fitter, cands, signed_cost):
    """Add the refined proper twins of the improper candidates to `cands`. `signed_cost(par)` is the objective (lower is better)."""
    from scipy.optimize import minimize
    out = [c for c in cands if not c[1][4]]
    for cst, par in cands:
        if not par[4]:
            continue
        for tw in proper_twins(par):
            r = minimize(lambda x: signed_cost((x[0], x[1], x[2], x[3], False)), [tw[0], tw[1], tw[2], tw[3]],
                         method="Nelder-Mead", options={"xatol": 1e-3, "fatol": 1e-6, "maxiter": 1500})
            out.append((r.fun, (r.x[0], r.x[1], r.x[2], r.x[3], False)))
    out.sort(key=lambda a: a[0])
    return out


# Silhouette settings by landmark: ("lift", fraction of height above the base level) or ("rel", window, threshold) in scan
# units: a cell belongs to the building when its top is more than `threshold` above the grey-opening (window) of the
# top map, which follows the terrain (use on slopes). Default: ("lift", 0.12).
OPEN_ITER = {"bastionul_tesatorilor": 22}
RES = {"bastionul_tesatorilor": 204}      # silhouette grid: cells across the largest side     # cuts the thin wall that leaves the silhouette (scan units / 0.2)
SIL = {"bastionul_tesatorilor": ("rel", 14.0, 3.0), "turnul_alb": ("rel", 14.0, 3.0)}


def silhouette(d, g, mode=("lift", 0.12), res=512, open_iter=0):
    """Plan mask (scan units) of the building. Returns (mask, a0, b0, cell). Plan coordinates (x, -z)."""
    from scipy import ndimage
    p = d["pts"]
    top = np.percentile(p[:, 1], 99.9)
    H = top - g
    if mode[0] == "lift":
        m = p[:, 1] > g + mode[1] * H
    else:
        m = np.ones(len(p), bool)
    a, b = p[m, 0].astype(np.float64), -p[m, 2].astype(np.float64)
    cell = max(a.max() - a.min(), b.max() - b.min()) / res
    a0, b0 = a.min() - 2 * cell, b.min() - 2 * cell
    nx, ny = int((a.max() - a0) / cell) + 3, int((b.max() - b0) / cell) + 3
    if mode[0] == "lift":
        M = np.zeros((ny, nx), bool)
        M[((b - b0) / cell).astype(int), ((a - a0) / cell).astype(int)] = True
    else:
        Hm = np.full((ny, nx), p[:, 1].min() - 1.0)
        np.fmax.at(Hm, (((b - b0) / cell).astype(int), ((a - a0) / cell).astype(int)), p[m, 1])
        op = ndimage.grey_opening(Hm, size=(int(mode[1] / cell), int(mode[1] / cell)))
        M = (Hm - op) > mode[2]
    M = ndimage.binary_closing(M, iterations=2)
    M = ndimage.binary_fill_holes(M)
    if open_iter:
        M = ndimage.binary_opening(M, iterations=open_iter)
    lab, n = ndimage.label(M)
    if n > 1:
        sizes = ndimage.sum(M, lab, range(1, n + 1))
        M = lab == (1 + int(np.argmax(sizes)))
    return M, a0, b0, cell


class FitterIoU:
    """Fit by the overlap (IoU) of the filled silhouette of the scan and the OSM outline."""
    def __init__(self, poly, sil):
        from PIL import Image, ImageDraw
        self.poly = poly
        self.M, self.a0, self.b0, self.cell = sil
        self.Image, self.ImageDraw = Image, ImageDraw
        self.ring = np.array(poly.exterior.coords)
        self.ny, self.nx = self.M.shape
        ys, xs = np.nonzero(self.M)
        self.c_scan = np.array([xs.mean() * self.cell + self.a0, ys.mean() * self.cell + self.b0])
        self.area_scan = self.M.sum() * self.cell ** 2
        self.sub = 1

    def to_scan(self, par):
        phi, ls, tx, ty, mir = par
        s = np.exp(ls)
        w = (self.ring - [tx, ty]) / s
        c, si = np.cos(-phi), np.sin(-phi)
        x = c * w[:, 0] - si * w[:, 1]
        y = si * w[:, 0] + c * w[:, 1]
        if mir:
            x = -x
        return np.column_stack([x, y])

    def iou(self, par):
        q = self.to_scan(par)
        px = (q[:, 0] - self.a0) / self.cell
        py = (q[:, 1] - self.b0) / self.cell
        img = self.Image.new("1", (self.nx, self.ny), 0)
        self.ImageDraw.Draw(img).polygon(list(zip(px, py)), fill=1)
        P = np.asarray(img, bool)
        inter = (P & self.M).sum()
        return inter / max((P | self.M).sum(), 1)

    def transform(self, par, q=None):
        phi, ls, tx, ty, mir = par
        q = self.q if q is None else q
        s = np.exp(ls)
        c, si = np.cos(phi), np.sin(phi)
        x = q[:, 0] * (-1 if mir else 1)
        return np.column_stack([s * (c * x - si * q[:, 1]) + tx, s * (si * x + c * q[:, 1]) + ty])

    def fit(self, s_lo, s_hi, mirrors=(True, False), n_s=30):
        from scipy.optimize import minimize
        cen = np.array(self.poly.centroid.coords[0])
        best = []
        for mir in mirrors:
            for phi in np.radians(np.arange(0, 360, 4)):
                for ls in np.log(np.geomspace(s_lo, s_hi, n_s)):
                    par0 = (phi, ls, 0.0, 0.0, mir)
                    w0 = self.transform(par0, self.c_scan[None, :])
                    t = cen - w0[0]
                    par = (phi, ls, t[0], t[1], mir)
                    best.append((-self.iou(par), par))
        best.sort(key=lambda a: a[0])
        out, seen = [], []
        for c0, par in best[:800]:
            key = (par[4], round(np.degrees(par[0]) / 15), round(par[1] / 0.2))
            if key in seen:
                continue
            seen.append(key)
            if len(seen) > 12:
                break
            mir = par[4]
            f = lambda x: -self.iou((x[0], x[1], x[2], x[3], mir))
            r = minimize(f, [par[0], par[1], par[2], par[3]], method="Nelder-Mead",
                         options={"xatol": 1e-3, "fatol": 1e-6, "maxiter": 800,
                                  "initial_simplex": None})
            out.append((r.fun, (r.x[0], r.x[1], r.x[2], r.x[3], mir)))
        out.sort(key=lambda a: a[0])
        return out


def fit_scan(key, cfg, raw, scandir, plotdir=None, log=print):
    """Fit one scan to its OSM outline. Return dict with the transform and the fit error."""
    from shapely import Polygon
    uv, frame = osm_frame(key, cfg, raw)
    d = np.load(Path(scandir) / f"{SCANS[key]}.npz")
    g0 = G_FIT.get(key, initial_ground(d))
    q = wall_points(d, g0)
    hull = Polygon(q).convex_hull if len(q) > 3 else None
    from shapely import MultiPoint
    hull = MultiPoint(q).convex_hull
    s0 = float(np.sqrt(uv.area / hull.area))
    sil = silhouette(d, g0, SIL.get(key, ("lift", 0.12)), res=RES.get(key, 512), open_iter=OPEN_ITER.get(key, 0))
    fi = FitterIoU(uv, sil)
    s_sil = float(np.sqrt(uv.area / fi.area_scan))
    fi.q = q
    cands = fi.fit(s_sil * 0.5, s_sil * 2.0)
    cands = refine_proper(fi, cands, lambda par: -fi.iou(par))
    # chamfer fit of the wall points, over the same scale range
    f = Fitter(uv, q)
    cands_c = f.fit(s_sil * 0.6, s_sil * 1.8, n_s=24)
    cands_c = refine_proper(f, cands_c, f.cost)
    return {"d": d, "uv": uv, "frame": frame, "g0": g0, "q": q, "iou": (fi, cands), "chamfer": (f, cands_c), "s_sil": s_sil}


def to_uvh(d, par, g, F):
    """Scan sample -> (u, v, h) in metres: plan transform of the fit, h = s * (y - g)."""
    p = d["pts"].astype(np.float64)
    q = np.column_stack([p[:, 0], -p[:, 2]])
    w = F.transform(par, q)
    s = np.exp(par[1])
    return np.column_stack([w, s * (p[:, 1] - g)])


def overlay(path, uvh, uv, q_w, title, cell=0.25, hmax=None):
    """Left: fitted wall points over the OSM outline. Right: height map (max h per cell) over the outline."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    minx, miny, maxx, maxy = uv.buffer(6).bounds
    fig, ax = plt.subplots(1, 2, figsize=(16, 8))
    ax[0].scatter(q_w[:, 0], q_w[:, 1], s=1, c="k", alpha=0.3)
    m = (uvh[:, 0] > minx) & (uvh[:, 0] < maxx) & (uvh[:, 1] > miny) & (uvh[:, 1] < maxy)
    P = uvh[m]
    nx, ny = int((maxx - minx) / cell) + 1, int((maxy - miny) / cell) + 1
    ix = ((P[:, 0] - minx) / cell).astype(int)
    iy = ((P[:, 1] - miny) / cell).astype(int)
    H = np.full((ny, nx), np.nan)
    np.fmax.at(H, (iy, ix), P[:, 2])
    im = ax[1].imshow(H, origin="lower", extent=[minx, maxx, miny, maxy], cmap="viridis", vmin=0, vmax=hmax or np.nanpercentile(H, 99.8))
    fig.colorbar(im, ax=ax[1], shrink=0.7, label="max h per cell, m")
    for a in ax:
        x, y = uv.exterior.xy
        a.plot(x, y, "r", lw=1.5)
        a.set_xlim(minx, maxx)
        a.set_ylim(miny, maxy)
        a.set_aspect("equal")
        a.set_xlabel("u, m")
        a.set_ylabel("v, m")
    ax[0].set_title("wall points of the low slice (fitted), OSM outline in red")
    ax[1].set_title(title)
    fig.tight_layout()
    fig.savefig(path, dpi=70)
    plt.close(fig)



# ----------------------------------------------------------------------------- final transform and measurements
# Choice of the final fit per landmark. `use`: the method whose rotation and translation are kept ("chamfer" = wall points of
# the low slice, "iou" = filled silhouette). `s`: the scale used for the heights and `s_range` its uncertainty. The two
# methods bracket the scale: the wall fit gives the larger value (the OSM outline is at or outside the walls), the silhouette
# fit the smaller (it includes eaves, annexes and neighbours). Where one of them failed (overlay checked by eye) the
# bracket is set from the other and a second source; the reason is in `note`. `top_at`: where the spec has the highest
# point (u, v); it picks among the solutions that differ by 180 or 90 degrees. None: the outline is symmetric.
FINAL = {
    "casa_sfatului": dict(use="chamfer", s=1.013, s_range=(0.979, 1.046), top_at=(2.5, 8.0), note="both fits good"),
    "biserica_neagra": dict(use="chamfer", s=10.2, s_range=(10.0, 10.35), top_at=(-31.6, -7.6),
                            note="silhouette fit failed (trees, ground slab); range from the wall fit: proper 10.35, mirror twin 10.01"),
    "turnul_alb": dict(use="chamfer", s=1.0, s_range=(0.85, 1.1), top_at=None, g_foot=-6.2,
                       manual=dict(phi_deg=270.0, flat_x=3.2, b_mid=0.05, v_flat=-3.70),
                       note="area fits fail (0.59 silhouette, 0.76 walls): the OSM D shape is 8.9 m deep, the scan 12 units; "
                            "scale from two lengths: flat side 16.05 m (OSM) = 16.5 units, largest width 19.2 m (published) = 18.7 units"),
    "turnul_negru": dict(use="chamfer", s=0.92, s_range=(0.88, 0.96), top_at=None, g_foot=0.0,
                         note="tower on a rock: both area fits poor (0.77, 0.89). Scale from the shaft width: OSM ring 6.45 x 5.86 m "
                              "= 6.7 units across the shaft in the side views; ground level = the foot of the shaft (y 0.0), not the rock"),
    "poarta_ecaterinei": dict(use="chamfer", s=0.94, s_range=(0.90, 0.98), top_at=None, note="square plan, 180 degree ambiguity"),
    "bastionul_tesatorilor": dict(use="iou", s=1.082, s_range=(1.05, 1.15), top_at=None,
                                  note="silhouette of the roof ring (terrain removed by a grey opening); the wall fit failed"),
    "biserica_sf_nicolae": dict(use="chamfer", s=0.888, s_range=(0.876, 0.90), top_at=(-15.6, 2.5), note="both fits good"),
    "poarta_schei": dict(use="chamfer", s=1.04, s_range=(0.95, 1.10), top_at=None,
                         note="area fits fail (neighbour house attached, thin wall points); scale from the length of the main block: "
                              "OSM 14.24 m = 13.7 units"),
    "biserica_petru_pavel": dict(use="chamfer", s=0.715, s_range=(0.635, 0.795), top_at=(20.3, 0.0),
                                 note="bracket 0.635 (silhouette) to 0.795 (walls); the earlier hand fit of brief 17 gave 0.745"),
    "biserica_adormirea": dict(use="chamfer", s=0.985, s_range=(0.935, 1.035), top_at=(-12.7, 0.19),
                               note="bracket 0.935 (silhouette) to 1.035 (walls); brief 17 gave 0.941"),
}

# Measurements per landmark, in the frame (u, v, h). Each item: (name, spec value or None, kind, params).
#   ("max", box (u0, u1, v0, v1))                    highest supported point in the box
#   ("xsec", axis, strip (a0, a1), edges [e], span)   upper envelope across the roof in a strip along `axis` ("u": the strip runs
#       along u and the profile is taken over v). The ridge is the maximum of the envelope; the eave is the mean envelope 0.3 .. 0.8 m
#       inside each edge e (a coordinate of the other axis).
MEASURES = {
    "casa_sfatului": [
        ("top", 58.0, "max", (-3, 9, 2, 14)), ("tower shaft top T1 (cornice)", 39.5, "level", (-2.36, 7.51, 3.29, 12.62, 36.0, 44.0)),
        ("main eave C1 (wall top)", 9.0, "xsec", "u", (-9, -4), [-11.09, 12.59], (-14, 15)),
        ("main roof ridge C3", 21.0, "xsec_ridge", "u", (-9, -4), [], (-14, 15)),
        ("wing ridge C7", 14.1, "max", (-15, -11, -5, 5)),
    ],
    "biserica_neagra": [
        ("top (tower apex/cross)", 65.0, "max", (-36.4, -26.8, -12.7, -2.5)),
        ("nave eave B1", 21.0, "xsec", "u", (-10, 0), [-12.70, 12.97], (-15, 15)),
        ("nave ridge B3", 42.0, "xsec_ridge", "u", (-10, 0), [], (-15, 15)),
        ("choir ridge B4", 38.0, "xsec_ridge", "u", (20, 30), [], (-12, 12)),
    ],
    "turnul_alb": [
        ("top", 17.0, "max", (-8, 8, -4, 6)),
        ("front wall top (town side)", 16.0, "xsec", "u", (-3, 3), [-3.70], (-6, 6)),
    ],
    "turnul_negru": [
        ("apex", 13.9, "max", (-3.3, 3.3, -3, 3)),
        ("shaft top / eave", 12.6, "xsec", "u", (-1, 1), [-2.9, 2.9], (-5, 5)),
    ],
    "poarta_ecaterinei": [
        ("top (spike)", 25.0, "max", (-1.5, 1.5, -1.5, 1.5)),
        ("main roof apex EC6", 22.2, "xsec_ridge", "u", (-0.5, 0.5), [], (-5, 5)),
        ("main eave EC1", 10.7, "xsec", "u", (-0.5, 0.5), [-4.62, 4.60], (-6, 6)),
        ("turret top (spike)", 18.4, "max", (2.0, 4.8, 1.6, 4.8)),
    ],
    "bastionul_tesatorilor": [
        ("top", 23.0, "max", (-30, 30, -30, 30)),
    ],
    "biserica_sf_nicolae": [
        ("top (clock tower cross)", 46.5, "max", (-18.6, -12.6, -0.5, 5.5)),
        ("nave eave NI1", 8.0, "xsec", "u", (0, 10), [-6.0, 6.1], (-9, 9)),
        ("nave ridge NI2", 15.5, "xsec_ridge", "u", (0, 10), [], (-9, 9)),
        ("west tower NI6 top", 31.2, "max", (-23.1, -18.1, -2.4, 2.4)),
        ("apse tower NI13 apex", 22.0, "max", (18, 22.4, -2.2, 2.3)),
    ],
    "poarta_schei": [
        ("top SC3", 12.0, "max", (-6.6, 6.7, -1.5, 1.5)),
        ("eave SC1", 9.4, "xsec", "u", (-6, 6), [-4.50, 4.55], (-7, 7)),
    ],
    "biserica_petru_pavel": [
        ("top (cross)", 39.8, "max", (17.55, 23.05, -2.77, 2.73)),
        ("nave eave", 13.0, "xsec", "u", (-2, 12), [-9.27, 9.53], (-12, 12)),
        ("nave ridge", 24.0, "xsec_ridge", "u", (-2, 12), [], (-12, 12)),
        ("choir ridge", 19.8, "xsec_ridge", "u", (-18, -9), [], (-8, 8)),
        ("tower cornice level", 27.5, "level", (17.55, 23.05, -2.77, 2.73, 26.0, 29.0)),
    ],
    "biserica_adormirea": [
        ("top (cross)", 33.6, "max", (-14.82, -10.57, -1.96, 2.35)),
        ("nave eave", 6.8, "xsec", "u", (-8, 0), [-5.36, 5.94], (-9, 9)),
        ("nave ridge", 13.9, "xsec_ridge", "u", (-8, 0), [], (-9, 9)),
        ("tower body top", 17.1, "level", (-14.82, -10.57, -1.96, 2.35, 15.0, 19.0)),
        ("dome top", 26.9, "level", (-14.82, -10.57, -1.96, 2.35, 24.0, 28.0)),
    ],
}


def refit_fixed_scale(fitter, par, s, use):
    """Keep the scale s, refit rotation and translation from the candidate `par`."""
    from scipy.optimize import minimize
    ls = np.log(s)
    if use == "chamfer":
        f = lambda x: fitter.cost((x[0], ls, x[1], x[2], False))
    else:
        f = lambda x: -fitter.iou((x[0], ls, x[1], x[2], False))
    r = minimize(f, [par[0], par[2], par[3]], method="Nelder-Mead", options={"xatol": 1e-3, "fatol": 1e-7, "maxiter": 1500})
    return (r.x[0], ls, r.x[1], r.x[2], False), float(r.fun)


def build_final(key, cfg, raw, W):
    """Rebuild the fitter of the chosen method, pick the candidate that puts the highest point where the spec has it,
    refit at the final scale. Return everything the measurements need."""
    from shapely import Polygon
    fin = FINAL[key]
    uv, frame = osm_frame(key, cfg, raw)
    d = np.load(Path(W) / "scans" / f"{SCANS[key]}.npz")
    g0 = G_FIT.get(key, initial_ground(d))
    fits = json.loads((Path(W) / "out" / f"fit-{key}.json").read_text())
    q = wall_points(d, g0)
    if fin["use"] == "chamfer":
        F = Fitter(uv, q)
    else:
        sil = silhouette(d, g0, SIL.get(key, ("lift", 0.12)), res=RES.get(key, 512), open_iter=OPEN_ITER.get(key, 0))
        F = FitterIoU(uv, sil)
        F.q = q
    cands = [c for c in fits[fin["use"]] if not c["mirror"]]
    out = []
    if fin.get("manual"):
        mn = fin["manual"]
        sc = fin["s"]
        # scan x -> -v (the flat side faces -v), scan plan b -> u: a proper rotation by phi = -90 degrees
        par = (np.radians(mn["phi_deg"]), np.log(sc), -sc * mn["b_mid"], mn["v_flat"] + sc * mn["flat_x"], False)
        return {"uv": uv, "frame": frame, "d": d, "F": F, "par": par, "cost": float(F.cost(par)) if fin["use"] == "chamfer" else None,
                "q": q, "g0": g0, "fin": fin}
    p = d["pts"].astype(np.float64)
    top_idx = np.argsort(p[:, 1])[-3000:]
    apex = np.column_stack([p[top_idx, 0], -p[top_idx, 2]]).mean(axis=0)
    # four rotations (0, 90, 180, 270 degrees about the outline centroid) of the best candidate at the final scale,
    # so that the tower side can be chosen
    base = cands[0]
    qq = F.q if hasattr(F, "q") else q
    par_b = (np.radians(base["phi_deg"]), np.log(base["s"]), base["tx"], base["ty"], False)
    w_med = np.median(F.transform(par_b, qq), axis=0)
    r = fin["s"] / base["s"]
    t1 = r * np.array([base["tx"], base["ty"]]) + (1 - r) * w_med
    trials = []
    for k in range(4):
        a = k * np.pi / 2
        Rk = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        t2 = Rk @ t1
        par, cost = refit_fixed_scale(F, (par_b[0] + a, 0, t2[0], t2[1], False), fin["s"], fin["use"])
        trials.append((cost, par))
    if fin["top_at"] is not None:
        def apex_err(par):
            a = F.transform(par, apex[None, :])[0]
            return float(np.hypot(a[0] - fin["top_at"][0], a[1] - fin["top_at"][1]))
        # among trials within 25 % of the best cost, the one whose apex is nearest the spec's tower
        best_cost = min(t[0] for t in trials)
        near = [t for t in trials if abs(t[0] - best_cost) <= 0.25 * abs(best_cost) + 1e-9]
        cost, par = min(near, key=lambda t: apex_err(t[1]))
    else:
        cost, par = min(trials, key=lambda t: t[0])
    return {"uv": uv, "frame": frame, "d": d, "F": F, "par": par, "cost": cost, "q": q, "g0": g0, "fin": fin}


def ground_levels(d, par, F, uv):
    """Terrain around the outline: y of up-facing faces 0.5 .. 4 m outside it (scan units). Returns (p5, p50, p95, n)."""
    import shapely
    p = d["pts"].astype(np.float64)
    nrm = d["nrm"].astype(np.float32)
    up = nrm[:, 1] > 0.8
    q = np.column_stack([p[up, 0], -p[up, 2]])
    w = F.transform(par, q)
    inside = shapely.contains_xy(uv, w[:, 0], w[:, 1])
    dist = shapely.distance(uv.exterior, shapely.points(w[:, 0], w[:, 1]))
    ring = (~inside) & (dist > 0.5) & (dist < 4.0)
    y = p[up, 1][ring]
    return (float(np.percentile(y, 5)), float(np.percentile(y, 50)), float(np.percentile(y, 95)), int(ring.sum())) if ring.sum() > 50 else None


def supported_max(P, box, min_count=6, vox=0.5):
    """Highest voxel (vox m) with at least min_count samples inside the box. P columns: u, v, h."""
    u0, u1, v0, v1 = box
    m = (P[:, 0] >= u0) & (P[:, 0] <= u1) & (P[:, 1] >= v0) & (P[:, 1] <= v1)
    Q = P[m]
    if not len(Q):
        return None
    key = np.floor(Q / vox).astype(np.int64)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    ok = cnt[inv.ravel()] >= min_count
    return float(Q[ok, 2].max()) if ok.any() else float(Q[:, 2].max())


def envelope(P, axis, strip, span, bin_m=0.2):
    """Upper envelope of the points in a strip. axis 'u': the strip is a range of v ... no: `strip` is a range of the
    coordinate along the strip, the profile runs over the other coordinate. Returns (x, h)."""
    a, b = (0, 1) if axis == "u" else (1, 0)
    m = (P[:, a] >= strip[0]) & (P[:, a] <= strip[1]) & (P[:, b] >= span[0]) & (P[:, b] <= span[1])
    Q = P[m]
    edges = np.arange(span[0], span[1] + bin_m, bin_m)
    idx = np.digitize(Q[:, b], edges) - 1
    h = np.full(len(edges) - 1, np.nan)
    for i in range(len(h)):
        sel = Q[idx == i, 2]
        if len(sel) >= 5:
            h[i] = np.percentile(sel, 99.5)
    return 0.5 * (edges[:-1] + edges[1:]), h


def measure_landmark(key, cfg, raw, W, plotdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    R = build_final(key, cfg, raw, W)
    d, F, par, uv, fin = R["d"], R["F"], R["par"], R["uv"], R["fin"]
    gl = ground_levels(d, par, F, uv)
    s = fin["s"]
    g_low = fin["g_foot"] if "g_foot" in fin else (gl[0] if gl else R["g0"])
    uvh = to_uvh(d, par, g_low, F)
    uvh[:, 2] = s * (d["pts"][:, 1].astype(np.float64) - g_low)
    res = {"landmark": key, "scale": s, "scale_range": fin["s_range"], "scale_note": fin["note"], "fit_method": fin["use"],
           "fit_cost": R["cost"], "rotation_deg": float(np.degrees(par[0]) % 360)}
    # fit error of the wall points to the OSM outline (metres), after the final transform
    wp = F.transform(par, R["q"])
    import shapely
    dist = shapely.distance(uv.exterior, shapely.points(wp[:, 0], wp[:, 1]))
    res["wall_points_to_outline_m"] = {"n": int(len(dist)), "median": round(float(np.median(dist)), 2),
                                      "p25": round(float(np.percentile(dist, 25)), 2),
                                      "share_within_1m": round(float((dist < 1.0).mean()), 3)}
    if fin["use"] == "iou":
        res["silhouette_iou"] = round(float(F.iou(par)), 3)
    if gl:
        res["ground_ring_m_above_p5"] = {"p5": 0.0, "p50": round(s * (gl[1] - gl[0]), 2), "p95": round(s * (gl[2] - gl[0]), 2), "n": gl[3]}
    bbox = np.array(uv.bounds)
    P = uvh[(uvh[:, 0] > bbox[0] - 8) & (uvh[:, 0] < bbox[2] + 8) & (uvh[:, 1] > bbox[1] - 8) & (uvh[:, 1] < bbox[3] + 8)]
    res["top_overall_m"] = round(supported_max(P, (bbox[0] - 8, bbox[2] + 8, bbox[1] - 8, bbox[3] + 8)), 2)
    rows = []
    figs = []
    for item in MEASURES.get(key, []):
        name, spec, kind = item[0], item[1], item[2]
        row = {"item": name, "spec_m": spec}
        if kind == "max":
            v = supported_max(P, item[3])
            row["scan_m"] = None if v is None else round(v, 2)
        elif kind == "level":
            u0, u1, v0, v1, h0, h1 = item[3]
            m = (P[:, 0] >= u0) & (P[:, 0] <= u1) & (P[:, 1] >= v0) & (P[:, 1] <= v1) & (P[:, 2] >= h0) & (P[:, 2] <= h1)
            sel = P[m, 2]
            if len(sel) > 50:
                hist, e = np.histogram(sel, bins=np.arange(h0, h1 + 0.1, 0.1))
                row["scan_m"] = round(float(0.5 * (e[np.argmax(hist)] + e[np.argmax(hist) + 1])), 2)
                row["how"] = "most populated 0.1 m level in the band"
        else:
            axis, strip, edges, span = item[3], item[4], item[5], item[6]
            x, h = envelope(P, axis, strip, span)
            figs.append((name, spec, x, h, edges))
            if kind == "xsec_ridge":
                row["scan_m"] = round(float(np.nanmax(h)), 2)
            else:
                vals = []
                for e in edges:
                    for sgn in (+1, -1):
                        mm = (x > e + sgn * 0.3 - 0.0) & (x < e + sgn * 0.8) if sgn > 0 else (x < e - 0.3) & (x > e - 0.8)
                        pass
                    # inside the outline: towards the centre of the span
                    inner = np.sign((span[0] + span[1]) / 2 - e) or 1.0
                    lo, hi = sorted([e + inner * 0.3, e + inner * 0.8])
                    mm = (x >= lo) & (x <= hi)
                    if np.isfinite(h[mm]).any():
                        vals.append(float(np.nanmean(h[mm])))
                row["scan_m"] = round(float(np.mean(vals)), 2) if vals else None
                row["scan_each_edge_m"] = [round(v, 2) for v in vals]
        if row.get("scan_m") is not None and spec is not None:
            row["diff_m"] = round(row["scan_m"] - spec, 2)
            row["diff_pct"] = round(100 * (row["scan_m"] - spec) / spec, 1)
            lo, hi = fin["s_range"]
            row["scale_uncertainty_m"] = round(row["scan_m"] * max(hi - s, s - lo) / s, 2)
        rows.append(row)
    res["rows"] = rows
    # plots: overlay and cross sections
    overlay(Path(plotdir) / f"scan-fit-{key}.png", uvh, uv, wp, f"{key}: s={s} ({fin['use']} fit), h above the lowest ground", hmax=None)
    if figs:
        fig, ax = plt.subplots(1, len(figs), figsize=(5.5 * len(figs), 4.2), squeeze=False)
        for a, (name, spec, x, h, edges) in zip(ax[0], figs):
            a.plot(x, h, "k")
            if spec is not None:
                a.axhline(spec, color="r", ls="--", lw=1, label=f"spec {spec}")
            for e in edges:
                a.axvline(e, color="b", ls=":", lw=1)
            a.set_title(name, fontsize=9)
            a.set_xlabel("m across the roof")
            a.set_ylabel("h, m")
            a.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(Path(plotdir) / f"scan-xsec-{key}.png", dpi=70)
        plt.close(fig)
    return res, uvh, R



def heightmap(P, bounds, cell=0.25):
    minx, miny, maxx, maxy = bounds
    nx, ny = int((maxx - minx) / cell) + 1, int((maxy - miny) / cell) + 1
    m = (P[:, 0] >= minx) & (P[:, 0] < maxx) & (P[:, 1] >= miny) & (P[:, 1] < maxy)
    Q = P[m]
    H = np.full((ny, nx), np.nan)
    np.fmax.at(H, (((Q[:, 1] - miny) / cell).astype(int), ((Q[:, 0] - minx) / cell).astype(int)), Q[:, 2])
    return H, minx, miny, cell


def bastion_extra(P, uv, plotdir):
    """Plan positions of the towers (local maxima of the height map) and the wall top along the ring."""
    from scipy import ndimage
    import shapely
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    b = uv.buffer(6).bounds
    H, minx, miny, cell = heightmap(P, b)
    Hf = np.where(np.isnan(H), np.nanmin(H), H)
    op = ndimage.grey_opening(Hf, size=(int(14 / cell), int(14 / cell)))
    local = Hf - op
    sm = ndimage.gaussian_filter(Hf, 2.0)
    mx = ndimage.maximum_filter(sm, size=int(8 / cell))
    pk = np.argwhere((sm == mx) & (sm > np.nanpercentile(Hf, 60)))
    towers = []
    for iy, ix in pk:
        u, v = minx + (ix + 0.5) * cell, miny + (iy + 0.5) * cell
        if not shapely.contains_xy(uv.buffer(2.0), u, v):
            continue
        apex = float(Hf[max(iy - 6, 0):iy + 7, max(ix - 6, 0):ix + 7].max())
        a_loc = float(local[iy, ix])
        reg = local > (a_loc - 6.0)
        lab, _ = ndimage.label(reg)
        comp = lab == lab[iy, ix]
        ys, xs = np.nonzero(comp)
        towers.append({"apex_u": round(u, 2), "apex_v": round(v, 2), "apex_h_above_lowest_ground_m": round(apex, 2),
                       "apex_h_above_local_ground_m": round(a_loc, 2),
                       "region_u": [round(minx + xs.min() * cell, 1), round(minx + (xs.max() + 1) * cell, 1)],
                       "region_v": [round(miny + ys.min() * cell, 1), round(miny + (ys.max() + 1) * cell, 1)]})
    towers.sort(key=lambda t: -t["apex_h_above_local_ground_m"])
    inner = uv.buffer(-1.2).exterior
    pts, tops = [], []
    for t in np.arange(0, inner.length, 3.0):
        x, y = inner.interpolate(t).coords[0]
        iy, ix = int((y - miny) / cell), int((x - minx) / cell)
        w = Hf[max(iy - 6, 0):iy + 7, max(ix - 6, 0):ix + 7]
        wl = local[max(iy - 6, 0):iy + 7, max(ix - 6, 0):ix + 7]
        pts.append((round(x, 1), round(y, 1)))
        tops.append((round(float(np.percentile(w, 90)), 1), round(float(np.percentile(wl, 90)), 1)))
    verts = []
    for (x, y) in list(uv.exterior.coords)[:-1]:
        iy, ix = int((y - miny) / cell), int((x - minx) / cell)
        r = int(1.5 / cell)
        w = Hf[max(iy - r, 0):iy + r + 1, max(ix - r, 0):ix + r + 1]
        wl = local[max(iy - r, 0):iy + r + 1, max(ix - r, 0):ix + r + 1]
        verts.append({"osm_vertex_uv": [round(x, 2), round(y, 2)], "max_h_within_1.5m_above_lowest_ground": round(float(w.max()), 1),
                      "max_local_h_within_1.5m": round(float(wl.max()), 1)})
    fig, ax = plt.subplots(1, 2, figsize=(16, 8))
    ext = [minx, minx + Hf.shape[1] * cell, miny, miny + Hf.shape[0] * cell]
    im0 = ax[0].imshow(Hf, origin="lower", extent=ext, cmap="turbo")
    im1 = ax[1].imshow(local, origin="lower", extent=ext, cmap="turbo", vmin=0, vmax=20)
    fig.colorbar(im0, ax=ax[0], shrink=0.6, label="h above the lowest ground, m")
    fig.colorbar(im1, ax=ax[1], shrink=0.6, label="h above local ground (grey opening 14 m), m")
    for a in ax:
        x, y = uv.exterior.xy
        a.plot(x, y, "w", lw=1.2)
        for t in towers[:4]:
            a.plot(t["apex_u"], t["apex_v"], "k^", ms=9)
            a.text(t["apex_u"] + 1, t["apex_v"] + 1, f"{t['apex_h_above_local_ground_m']:.0f} m", color="w", fontsize=9)
        a.set_aspect("equal")
        a.set_xlabel("u, m")
        a.set_ylabel("v, m")
    fig.tight_layout()
    fig.savefig(Path(plotdir) / "scan-bastion-towers.png", dpi=70)
    plt.close(fig)
    return {"towers": towers[:6], "ring_top_along_outline": [{"uv": p, "h_lowest": t[0], "h_local": t[1]} for p, t in zip(pts, tops)],
            "osm_vertices": verts}


def measure_main(keys, W, plotdir, out):
    import yaml
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
    from pipeline.features import read_osm
    cfg = yaml.safe_load(open(YAML))
    raw = read_osm(CROP, 25.589, 45.642)
    allres = {}
    for k in keys:
        res, uvh, R = measure_landmark(k, cfg, raw, W, plotdir)
        if k == "bastionul_tesatorilor":
            res["bastion"] = bastion_extra(uvh, R["uv"], plotdir)
        allres[k] = res
        print(k, "s", res["scale"], "top", res["top_overall_m"], [(r["item"], r.get("scan_m"), r["spec_m"]) for r in res["rows"]], file=sys.stderr)
    if out:
        Path(out).write_text(json.dumps(allres, indent=1, ensure_ascii=False, default=float) + "\n")
    return allres


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("glb")
    s.add_argument("out")
    s.add_argument("--n", type=int, default=3_000_000)
    m = sub.add_parser("measure")
    m.add_argument("--work", default="/Volumes/geana/NAS-devbox/3d-cities/work/checks-19")
    m.add_argument("--keys", default=",".join(FINAL))
    m.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "docs/evidence/landmark-scan-check.json"))
    a = ap.parse_args()
    if a.cmd == "measure":
        measure_main(a.keys.split(","), a.work, Path(a.work) / "plots", a.out)
        return
    if a.cmd == "sample":
        V, T, info = load_triangles(a.glb)
        pts, nrm, area = sample_points(V, T, a.n)
        np.savez_compressed(a.out, pts=pts.astype(np.float32), nrm=nrm.astype(np.float16), area=area,
                            vmin=V.min(0), vmax=V.max(0))
        print(json.dumps({**info, "bbox_min": V.min(0).tolist(), "bbox_max": V.max(0).tolist(), "area": area}))


if __name__ == "__main__":
    main()
