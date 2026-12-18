"""Brief 62: minimal GLB reader and roof height-map rasteriser (numpy only). Positions in the scene frame: x east, y up, z = -north."""
import json, struct
from pathlib import Path
import numpy as np

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def read_glb(path):
    b = Path(path).read_bytes()
    jl, _ = struct.unpack_from("<II", b, 12)
    js = json.loads(b[20:20 + jl])
    off = 20 + jl
    bl, _ = struct.unpack_from("<II", b, off)
    bin_ = b[off + 8: off + 8 + bl]
    return js, bin_


def accessor(js, bin_, i):
    a = js["accessors"][i]; bv = js["bufferViews"][a["bufferView"]]
    n, c = a["count"], NC[a["type"]]
    dt = np.dtype(CT[a["componentType"]])
    stride = bv.get("byteStride")
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    if stride and stride != dt.itemsize * c:
        raw = np.frombuffer(bin_, np.uint8, count=n * stride, offset=start).reshape(n, stride)[:, :dt.itemsize * c]
        return np.ascontiguousarray(raw).view(dt).reshape(n, c)
    return np.frombuffer(bin_, dt, count=n * c, offset=start).reshape(n, c)


def meshes(path, want=("buildings", "landmarks", "landmarks_unlit", "ov", "ovl")):
    """Yield (node name, positions Nx3, indices Mx3, feature id per vertex or None) for the nodes whose name starts with one of `want`."""
    js, bin_ = read_glb(path)
    for node in js["nodes"]:
        if "mesh" not in node:
            continue
        name = node.get("name", "")
        if not any(name == w or name.startswith(w) for w in want):
            continue
        for prim in js["meshes"][node["mesh"]]["primitives"]:
            at = prim["attributes"]
            pos = accessor(js, bin_, at["POSITION"]).astype(np.float64)
            idx = accessor(js, bin_, prim["indices"]).reshape(-1, 3).astype(np.int64) if "indices" in prim else np.arange(len(pos)).reshape(-1, 3)
            fid = accessor(js, bin_, at["_FEATURE_ID"])[:, 0].astype(np.int64) if "_FEATURE_ID" in at else None
            t = node.get("translation")
            if t:
                pos = pos + np.array(t)
            yield name, pos, idx, fid


def raster_heights(tris, x0, y0, n, cell, base=None):
    """Max height of triangle surfaces on a grid (row 0 = north edge) of n x n cells. tris: K x 3 x 3 in (east, north, up)."""
    H = np.full((n, n), -1e9)
    F = np.full((n, n), -1, np.int64)
    return H, F


def rasterise(tris, fids, x0, y0, nrow, ncol, cell):
    """tris K x 3 x 3 (east, north, up) -> (height grid, fid grid). Cell centre sampling, barycentric height."""
    H = np.full((nrow, ncol), -1e9)
    F = np.full((nrow, ncol), -1, np.int64)
    ytop = y0 + nrow * cell
    for t, f in zip(tris, fids):
        cmin = int(np.floor((t[:, 0].min() - x0) / cell - 0.5)); cmax = int(np.ceil((t[:, 0].max() - x0) / cell - 0.5))
        rmin = int(np.floor((ytop - t[:, 1].max()) / cell - 0.5)); rmax = int(np.ceil((ytop - t[:, 1].min()) / cell - 0.5))
        cmin, rmin, cmax, rmax = max(cmin, 0), max(rmin, 0), min(cmax, ncol - 1), min(rmax, nrow - 1)
        if cmax < cmin or rmax < rmin:
            continue
        cs = x0 + (np.arange(cmin, cmax + 1) + 0.5) * cell
        rs = ytop - (np.arange(rmin, rmax + 1) + 0.5) * cell
        X, Y = np.meshgrid(cs, rs)
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9:
            continue
        l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / d
        l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / d
        l3 = 1 - l1 - l2
        eps = -1e-6
        ok = (l1 >= eps) & (l2 >= eps) & (l3 >= eps)
        if not ok.any():
            continue
        Z = l1 * az + l2 * bz + l3 * cz
        sub = H[rmin:rmax + 1, cmin:cmax + 1]
        upd = ok & (Z > sub)
        sub[upd] = Z[upd]
        F[rmin:rmax + 1, cmin:cmax + 1][upd] = f
    return H, F


def build_dsm(tid, bounds, cell=1.0, base="/Users/pax/xdev/l/3d-town/viewer/public/towns", cache=None):
    """Surface model (roofs, walls, landmarks; absolute metres) and terrain model for the window bounds = (x0, y0, x1, y1) local metres.
    Returns (dsm, dtm, fid grid). Reads the tiles of the release that touch the window (or scene.glb for schema 1)."""
    x0, y0, x1, y1 = bounds
    root = Path(base) / tid
    man = json.loads((root / "manifest.json").read_text())
    if isinstance(man.get("tiles"), dict) and "list" in man["tiles"]:
        files = [root / t["path"] for t in man["tiles"]["list"] if not (t["bounds"][2] < x0 or t["bounds"][0] > x1 or t["bounds"][3] < y0 or t["bounds"][1] > y1)]
    else:
        files = [root / "scene.glb"]
    ncol, nrow = int(round((x1 - x0) / cell)), int(round((y1 - y0) / cell))
    S = np.full((nrow, ncol), -1e9); Tm = np.full((nrow, ncol), -1e9); Fm = np.full((nrow, ncol), -1, np.int64)
    for f in files:
        for name, pos, idx, fid in meshes(f, want=("terrain", "roofs", "walls", "landmarks", "landmarks_unlit", "context", "walls_city")):
            tri = pos[idx]                                    # K x 3 x 3 (x, y up, z)
            tri = np.stack([tri[..., 0], -tri[..., 2], tri[..., 1]], -1)
            keep = (tri[..., 0].max(1) >= x0) & (tri[..., 0].min(1) <= x1) & (tri[..., 1].max(1) >= y0) & (tri[..., 1].min(1) <= y1)
            tri = tri[keep]
            fids = fid[idx[keep, 0]] if fid is not None else np.full(len(tri), -1)
            H, F = rasterise(tri, fids, x0, y0, nrow, ncol, cell)
            if name == "terrain":
                Tm = np.maximum(Tm, H)
            else:
                upd = H > S
                S[upd] = H[upd]; Fm[upd] = F[upd]
    S = np.where(S < -1e8, Tm, S)
    S = np.maximum(S, Tm)
    return S, Tm, Fm
