"""Spike 34 helpers: load the MApN orthophoto window, OSM outlines of Brasov, buildings.json. Run with the pipeline venv:
PYTHONPATH=<worktree>/pipeline /Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline/bin/python scripts/spike34_*.py"""
import json
import numpy as np
import shapely
from PIL import Image
from pyproj import Transformer
from pipeline.features import read_osm, split_features

ORTHO = "/Volumes/geana/NAS-devbox/3d-cities/sources/mapn-ortho/brasov_3035_1p5m.png"
OSM = "/Volumes/geana/NAS-devbox/3d-cities/work/brasov/crop-09719ad0-d70a24.osm"
BJ = "/Users/pax/xdev/l/3d-town/viewer/public/towns/brasov/buildings.json"
WORK = "/Volumes/geana/NAS-devbox/3d-cities/work/spike-34"
BBOX = (5526531.0, 2628889.5, 5529333.0, 2631691.5)      # EPSG:3035 xmin ymin xmax ymax of the exported PNG
PX = 1.5
LON, LAT = 25.589, 45.642
E0, N0 = 546028.3135628285, 460419.38038787805            # origin in EPSG:3844 (manifest)
_T = Transformer.from_crs(3844, 3035, always_xy=True)


def load_ortho():
    return np.asarray(Image.open(ORTHO).convert("RGB"))


def local_to_px(x, y, dx=0.0, dy=0.0):
    """Local metres (x east, y north) to float pixel (col, row) of the PNG (pixel centres at +0.5). dx, dy: shift of the
    OSM data in local metres (east, north) to apply before sampling."""
    X, Y = _T.transform(np.asarray(x) + E0 + dx, np.asarray(y) + N0 + dy)
    return (X - BBOX[0]) / PX, (BBOX[3] - Y) / PX


def load_polys():
    """fid -> shapely geometry in local metres (x east, y north), from the pinned-source OSM crop; record by fid."""
    raw = read_osm(OSM, LON, LAT)
    byid = {oid: g for oid, tg, g, src in raw["polys"]}
    bj = json.load(open(BJ))["buildings"]
    out = {}
    for fid, r in bj.items():
        g = byid.get(r["osm"]) if r.get("osm") else None
        if g is not None:
            out[int(fid)] = g
    return out, bj, raw


ROAD_MEDIAN = np.array([133.0, 141.0, 153.0])   # median RGB of OSM road pixels (centre 1.2 km): the haze cast, measured by spike34_sample.py


def white_balance(rgb, ref=ROAD_MEDIAN):
    """Scale channels so that the road median becomes neutral grey of the same mean."""
    gain = ref.mean() / ref
    return np.clip(np.asarray(rgb, float) * gain, 0, 255)


def rgb2lab(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = (c @ M.T) / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab2rgb(lab):
    L, a, b = np.asarray(lab, float).T if np.ndim(lab) > 1 else lab
    fy = (L + 16) / 116
    fx, fz = fy + a / 500, fy - b / 200
    f = lambda t: np.where(t ** 3 > 0.008856, t ** 3, (t - 16 / 116) / 7.787)
    xyz = np.stack([f(fx) * 0.95047, f(fy), f(fz) * 1.08883], -1)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    c = np.clip(xyz @ np.linalg.inv(M).T, 0, 1)
    c = np.where(c > 0.0031308, 1.055 * c ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.clip(np.round(c * 255), 0, 255)
