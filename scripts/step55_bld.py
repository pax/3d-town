"""Brief 55: per-footprint vote between two shifts A and B (score of the outline points in the gradient). Usage: python scripts/step55_bld.py OUT.png town y0 y1 dxA,dyA dxB,dyB"""
import sys, json
from pathlib import Path
import numpy as np, shapely
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load
from pipeline import aerial


def main(out, tid, y0, y1, A, B):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    y0, y1 = float(y0), float(y1)
    A = [float(v) for v in A.split(",")]; B = [float(v) for v in B.split(",")]
    cfg, rings, e0, n0 = load(tid)
    ortho = aerial.Ortho(tid); grad = aerial._gradient(ortho)
    def sc(Q, s):
        c, r = ortho.to_px(Q[:, 0] + s[0], Q[:, 1] + s[1])
        return float(ndimage.map_coordinates(grad, [r - 0.5, c - 0.5], order=1, mode="nearest").mean())
    pts = []
    for r in rings:
        if r.length < 30: continue
        c = shapely.centroid(r)
        if not (y0 <= c.y < y1): continue
        Q = shapely.get_coordinates(shapely.line_interpolate_point(r, np.arange(0.0, r.length, 1.0))) + [e0, n0]
        a, b = sc(Q, A), sc(Q, B)
        pts.append((c.x, c.y, (a - b) / ((a + b) / 2), len(Q)))
    pts = np.array(pts)
    fig, ax = plt.subplots(figsize=(11, 5))
    s = ax.scatter(pts[:, 0], pts[:, 1], c=np.clip(pts[:, 2], -.4, .4), cmap="coolwarm", s=10)
    ax.set_aspect("equal"); ax.set_title(f"{tid}: per footprint, red = shift A {A} fits better, blue = B {B}; {len(pts)} footprints", fontsize=8)
    fig.savefig(out, dpi=110)
    np.save(Path(out).with_suffix(".npy"), pts)


if __name__ == "__main__":
    main(*sys.argv[1:7])
