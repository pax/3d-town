"""Rays of the solved views against planes, cylinders and each other. Views and pixels as in points.py (full picture pixels)."""
import os, numpy as np
from scipy.spatial.transform import Rotation as R
from fit import project
HERE = os.path.dirname(os.path.abspath(__file__)); F = np.load(os.path.join(HERE, "fit.npz"))
CAM = dict(zip(F["views"], F["cameras"]))


def ray(v, p):
    c = CAM[v]; d = R.from_rotvec(c[:3]).inv().apply([(p[0] - c[7]) / c[6], (p[1] - c[8]) / c[6], 1]); return c[3:6], d / np.linalg.norm(d)


def on_plane(v, p, z): o, d = ray(v, p); return (o + d * (z - o[2]) / d[2])[:2]


def on_axis(v, p, xy):
    """Height where the ray passes nearest to the vertical line at xy."""
    o, d = ray(v, p); t = np.dot(np.subtract(xy, o[:2]), d[:2]) / np.dot(d[:2], d[:2]); return float((o + d * t)[2])


def on_cyl(v, p, xy, r):
    o, d = ray(v, p); w = o[:2] - np.asarray(xy); a = d[:2] @ d[:2]; b = 2 * w @ d[:2]; c = w @ w - r * r; k = b * b - 4 * a * c
    if k < 0: return on_axis(v, p, xy)
    return float(o[2] + d[2] * (-b - np.sqrt(k)) / (2 * a))
