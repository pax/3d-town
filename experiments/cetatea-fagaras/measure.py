"""Rays of the solved views against known lines and planes of the plan. measure.py: prints the measured heights (M)."""
import os, numpy as np
from scipy.spatial.transform import Rotation as R
from fit import project
HERE = os.path.dirname(os.path.abspath(__file__)); F = np.load(os.path.join(HERE, "fit.npz"))
CAM = dict(zip(F["views"], F["cameras"])); PT = dict(zip(F["names"], F["points"]))


def ray(v, p):
    c = CAM[v]; d = R.from_rotvec(c[:3]).inv().apply([(p[0] - c[7]) / c[6], (p[1] - c[8]) / c[6], 1]); return c[3:6], d / np.linalg.norm(d)


def on_plane(v, p, z): o, d = ray(v, p); return (o + d * (z - o[2]) / d[2])[:2]


def on_axis(v, p, xy):
    """Height where the ray passes nearest to the vertical line at xy, and the miss in metres."""
    o, d = ray(v, p); t = np.dot(np.subtract(xy, o[:2]), d[:2]) / np.dot(d[:2], d[:2]); q = o + d * t; return q[2], float(np.linalg.norm(q[:2] - xy))


def on_cyl(v, p, xy, r):
    o, d = ray(v, p); w = o[:2] - np.asarray(xy); a = d[:2] @ d[:2]; b = 2 * w @ d[:2]; c = w @ w - r * r; k = b * b - 4 * a * c
    if k < 0: return on_axis(v, p, xy)[0]
    return float(o[2] + d[2] * (-b - np.sqrt(k)) / (2 * a))


def on_wall(v, p, a, b):
    """Ray against the upright plane through a and b: (share along a-b, height)."""
    o, d = ray(v, p); a, b = np.array(a, float), np.array(b, float); e = b - a; n = np.array([-e[1], e[0]]); t = np.dot(a - o[:2], n) / np.dot(d[:2], n); q = o + d * t
    return float(np.dot(q[:2] - a, e) / np.dot(e, e)), float(q[2])


AX = dict(TNE=((38.6, 25), 8.6), TS=((-1.6, -32.3), 8.3), TW=((-45.4, -5.8), 6.0), TNW=((-23, 37.2), 6.5), TN=((7.2, 39), 6.5))
