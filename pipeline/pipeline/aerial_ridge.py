"""Brief 60: ridge direction of a roof from the 0.5 m photo (report only; no roof of any release uses this).

Two estimates of the direction of the main ridge, in local map coordinates (east, north), as an angle in [0, 180) degrees
counted from east towards north:
  tensor  structure tensor of the luminance inside the shifted, shrunk outline; the dominant edge direction is the ridge
          direction (the gradient runs across the ridge). Coherence = (l1 - l2) / (l1 + l2).
  split   two-halves model: the line through the centre of the roof at angle theta splits it in two halves. The best
          theta has the largest difference of the mean luminance of the halves, in units of the luminance spread.
"""
from __future__ import annotations

import math

import numpy as np
import shapely
from scipy import ndimage

from . import aerial

SIGMA_PX = 1.0
MIN_PX = 80                 # roof pixels (spec 4.2)
COH_MIN = 0.4               # spec 4.2
ANGLES = np.arange(0.0, 180.0, 5.0)


def axis_diff(a, b):
    """Smallest angle between two undirected directions, degrees, in [0, 90]."""
    d = abs(a - b) % 180.0
    return min(d, 180.0 - d)


def mean_axis(angles_deg, weights):
    """Length-weighted mean of undirected directions (doubled-angle mean). Return (angle in [0, 180), spread in [0, 1])."""
    a = np.radians(2 * np.asarray(angles_deg, float))
    w = np.asarray(weights, float)
    c, s = (w * np.cos(a)).sum(), (w * np.sin(a)).sum()
    return (math.degrees(math.atan2(s, c)) / 2.0) % 180.0, float(math.hypot(c, s) / w.sum())


def edge_angle(x1, y1, x2, y2):
    return math.degrees(math.atan2(y2 - y1, x2 - x1)) % 180.0


def generated_ridge(ridges):
    """Main ridge of the generated roof from its horizontal interior edges [(x1, y1, x2, y2, z)].
    Return dict(angle, longest, length, n, spread) or None. `angle`: length-weighted direction; `longest`: direction of the longest edge."""
    if not ridges:
        return None
    ang = [edge_angle(*r[:4]) for r in ridges]
    ln = [math.hypot(r[2] - r[0], r[3] - r[1]) for r in ridges]
    m, spread = mean_axis(ang, ln)
    k = int(np.argmax(ln))
    return dict(angle=m, longest=ang[k], length=float(sum(ln)), n=len(ridges), spread=spread)


def luminance(rgb):
    return rgb.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)


def roof_window(ortho, poly, e0, n0, shift, height_m, shrink=aerial.SHRINK_M):
    """Luminance window and masks of the roof of `poly` (local metres), the outline moved by `shift`.
    Return dict(lum, mask, inner, X, Y, green) with X, Y the local map coordinates (east, north, outline frame without the shift) of each pixel
    centre, or None when the roof is too small."""
    from shapely import affinity
    g = poly.buffer(-shrink)
    if g.is_empty:
        g = poly.buffer(-0.5)
    if g.is_empty:
        return None
    if height_m > aerial.TALL_M:
        g = affinity.scale(poly, 0.7, 0.7, origin="centroid").intersection(poly)
    gp = shapely.transform(g, lambda a: np.column_stack(ortho.to_px(a[:, 0] + e0 + shift[0], a[:, 1] + n0 + shift[1])))
    x0, y0, x1, y1 = gp.bounds
    H, W = ortho.rgb.shape[:2]
    pad = 3
    c0, c1, r0, r1 = max(int(math.floor(x0)) - pad, 0), min(int(math.ceil(x1)) + pad, W), max(int(math.floor(y0)) - pad, 0), min(int(math.ceil(y1)) + pad, H)
    if c1 - c0 < 6 or r1 - r0 < 6:
        return None
    rgb = ortho.rgb[r0:r1, c0:c1]
    cc, rr = np.meshgrid(np.arange(c0, c1) + 0.5, np.arange(r0, r1) + 0.5)
    mask = shapely.contains_xy(gp, cc, rr)
    # local map coordinates of the pixel centres (the shift moves the outline, so subtract it again)
    X = (cc * ortho.px + ortho.xmin) - e0 - shift[0]
    Y = (ortho.ymax - rr * ortho.px) - n0 - shift[1]
    f = rgb.astype(np.float32)
    green = (2 * f[..., 1] - f[..., 0] - f[..., 2]) > 20.0
    return dict(lum=luminance(rgb), mask=mask, X=X, Y=Y, green=green, px=ortho.px)


def tensor_estimate(win):
    """Structure tensor direction of the edges. Return dict(angle, coh, n) or None."""
    L = ndimage.gaussian_filter(win["lum"], SIGMA_PX)
    gr, gc = np.gradient(L)             # row (south), column (east)
    gx, gy = gc, -gr                    # east, north
    inner = ndimage.binary_erosion(win["mask"], iterations=2) & ~ndimage.binary_dilation(win["green"], iterations=1)
    n = int(inner.sum())
    if n < MIN_PX:
        return None
    a, b, c = gx[inner], gy[inner], None
    jxx, jyy, jxy = float((a * a).sum()), float((b * b).sum()), float((a * b).sum())
    tr = jxx + jyy
    if tr <= 0:
        return None
    ang_grad = 0.5 * math.degrees(math.atan2(2 * jxy, jxx - jyy))       # dominant gradient orientation
    root = math.hypot(jxx - jyy, 2 * jxy)
    return dict(angle=(ang_grad + 90.0) % 180.0, coh=root / tr, n=n)


def split_estimate(win):
    """Two-halves model. Return dict(angle, score, score2) or None. `score2`: best score at least 40 degrees away from the best angle."""
    m = win["mask"] & ~win["green"]
    if int(m.sum()) < MIN_PX:
        return None
    X, Y, L = win["X"][m], win["Y"][m], win["lum"][m]
    sd = float(L.std())
    if sd < 1e-3:
        return None
    cx, cy = (X.min() + X.max()) / 2, (Y.min() + Y.max()) / 2
    sc = []
    for th in ANGLES:
        t = math.radians(th)
        s = -(X - cx) * math.sin(t) + (Y - cy) * math.cos(t)       # distance from the line through the centre at angle th
        lo, hi = float(s.min()), float(s.max())
        mid = (lo + hi) / 2
        up, dn = s > mid, s <= mid
        if up.sum() < 20 or dn.sum() < 20:
            sc.append(0.0)
            continue
        sc.append(abs(float(L[up].mean() - L[dn].mean())) / sd)
    sc = np.array(sc)
    k = int(np.argmax(sc))
    far = np.array([axis_diff(ANGLES[k], a) >= 40 for a in ANGLES])
    return dict(angle=float(ANGLES[k]), score=float(sc[k]), score2=float(sc[far].max()) if far.any() else 0.0)


def photo_ridge(ortho, poly, e0, n0, shift, height_m):
    """Both estimates for one roof. Return a dict (keys may be None)."""
    win = roof_window(ortho, poly, e0, n0, shift, height_m)
    if win is None:
        return dict(n_px=0, t_angle=None, t_coh=None, s_angle=None, s_score=None, s_ratio=None, green=None)
    t, s = tensor_estimate(win), split_estimate(win)
    return dict(n_px=int(win["mask"].sum()), green=float(win["green"][win["mask"]].mean()) if win["mask"].any() else None,
                t_angle=t["angle"] if t else None, t_coh=t["coh"] if t else None,
                s_angle=s["angle"] if s else None, s_score=s["score"] if s else None,
                s_ratio=(s["score"] / s["score2"]) if s and s["score2"] > 1e-6 else None)


def end_zone_diagonal(win, axis_deg, zone=0.25):
    """Question 5: share of the edge energy in the two end zones of a rectangle roof that runs at 25 to 65 degrees to the ridge axis
    (the hip rafters). A hipped end gives a high share, a gable end a low one. Return dict(share_ends, share_mid, n_end) or None.
    The axis is in map angle (east = 0); `zone` is the fraction of the roof length at each end."""
    L = ndimage.gaussian_filter(win["lum"], SIGMA_PX)
    gr, gc = np.gradient(L)
    gx, gy = gc, -gr
    inner = ndimage.binary_erosion(win["mask"], iterations=2)
    if inner.sum() < MIN_PX:
        return None
    t = math.radians(axis_deg)
    s = (win["X"] * math.cos(t) + win["Y"] * math.sin(t))[inner]       # position along the ridge
    gxi, gyi = gx[inner], gy[inner]
    mag = np.hypot(gxi, gyi)
    edge = (np.degrees(np.arctan2(gyi, gxi)) + 90.0) % 180.0           # edge direction
    rel = np.abs(((edge - axis_deg) + 90.0) % 180.0 - 90.0)            # angle to the ridge axis, 0..90
    lo, hi = float(s.min()), float(s.max())
    ends = (s < lo + zone * (hi - lo)) | (s > hi - zone * (hi - lo))
    mid = ~ends

    def share(m):
        w = (mag[m] ** 2)
        return float(w[(rel[m] >= 25) & (rel[m] <= 65)].sum() / w.sum()) if m.any() and w.sum() > 0 else None
    return dict(share_ends=share(ends), share_mid=share(mid), n_end=int(ends.sum()))
