"""Brief 62 task 1a: sun azimuth by shadow-map correlation on the real scene surface (roofs of the release GLB). The model casts shadows for a sun
(azimuth, elevation); the score is the (negative) correlation between the edge map of the model shadow and the edge map of the photo on open ground.
Azimuth does not depend much on the exact heights. The elevation of this fit is NOT used (the scene heights are the object of the test).
Usage (in pipeline/): python ../scripts/shadow62_azfit.py town cx cy half"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shadow62_common import *
from shadow62_glb import build_dsm
from scipy import ndimage


def shadow_map(S, T, az, elev, cell=1.0, tmax=70.0):
    """True where the ground (terrain T) is shaded by the surface S (absolute metres). Row axis south, column axis east. Integer-cell shifts."""
    u = sun_dir(az)
    sh = np.zeros(S.shape, bool)
    tn = np.tan(np.radians(elev))
    n0, n1 = S.shape
    for t in np.arange(cell, tmax + 1e-9, cell):
        dc, dr = int(round(u[0] * t / cell)), int(round(-u[1] * t / cell))
        src = np.full_like(S, -1e9)
        r0, r1 = max(0, -dr), min(n0, n0 - dr); c0, c1 = max(0, -dc), min(n1, n1 - dc)
        src[r0:r1, c0:c1] = S[r0 + dr:r1 + dr, c0 + dc:c1 + dc]
        sh |= (src - T) > t * tn
    return sh


def window_inputs(T_, cx, cy, half, cell=1.0):
    b = (cx - half, cy - half, cx + half, cy + half)
    S, Tm, Fm = build_dsm(T_.tid, b, cell)
    n = S.shape[0]
    xs = b[0] + (np.arange(n) + 0.5) * cell; ys = b[3] - (np.arange(n) + 0.5) * cell
    X, Y = np.meshgrid(xs, ys)
    sx, sy = T_.shift_at(X, Y)
    g = ndimage.gaussian_filter(T_.gray, 1.0)
    G = T_.sample(g, X + sx, Y + sy)
    rgb = T_.o.rgb.astype(float)
    green = T_.sample(2 * rgb[..., 1] - rgb[..., 0] - rgb[..., 2], X + sx, Y + sy) > 12
    bld = (S - Tm) > 1.0
    ground = ~ndimage.binary_dilation(bld, iterations=2) & ~ndimage.binary_dilation(green, iterations=2) & ndimage.binary_dilation(bld, iterations=30)
    return S, Tm, G, ground


def edge_score(G, s, ground):
    sm = ndimage.gaussian_filter(s.astype(float), 1.5)
    em = np.hypot(ndimage.sobel(sm, 0), ndimage.sobel(sm, 1))
    gm = np.hypot(ndimage.sobel(G, 0), ndimage.sobel(G, 1))
    return float(np.corrcoef(em[ground], gm[ground])[0, 1])


def scan(S, Tm, G, ground, azs, els):
    return {(float(a), float(e)): edge_score(G, shadow_map(S, Tm, a, e), ground) for a in azs for e in els}


def main(tid, cx, cy, half):
    cx, cy, half = float(cx), float(cy), float(half)
    T_ = Town(tid)
    S, Tm, G, ground = window_inputs(T_, cx, cy, half)
    res = scan(S, Tm, G, ground, range(70, 161, 6), range(25, 61, 7))
    best = sorted(res.items(), key=lambda kv: -kv[1])[:4]
    print(tid, "coarse best (az, el, corr):", [(k, round(v, 3)) for k, v in best])
    az0, el0 = best[0][0]
    fine = scan(S, Tm, G, ground, np.arange(az0 - 6, az0 + 6.1, 2.0), np.arange(el0 - 6, el0 + 6.1, 3.0))
    prof = {}
    for (a, e), v in fine.items():
        prof[a] = max(prof.get(a, -9), v)
    print(" azimuth profile (best over elevation):", {k: round(v, 4) for k, v in sorted(prof.items())})
    print(" fine best:", [(k, round(v, 4)) for k, v in sorted(fine.items(), key=lambda kv: -kv[1])[:3]], "n ground", int(ground.sum()))
    json.dump({"town": tid, "window": [cx, cy, half], "fine": {f"{k[0]},{k[1]}": v for k, v in fine.items()}}, open(OUT / f"azfit-{tid}-{int(cx)}_{int(cy)}.json", "w"))


if __name__ == "__main__":
    main(*sys.argv[1:])
