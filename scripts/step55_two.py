"""Brief 55: which of two candidate shifts fits each small cell? Usage: python scripts/step55_two.py OUT.png town cell_m y0 y1 dxA,dyA dxB,dyB"""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load, points
from pipeline import aerial


def main(out, tid, cell, y0, y1, A, B):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    cell, y0, y1 = float(cell), float(y0), float(y1)
    A = [float(v) for v in A.split(",")]; B = [float(v) for v in B.split(",")]
    cfg, rings, e0, n0 = load(tid)
    ortho = aerial.Ortho(tid); grad = aerial._gradient(ortho)
    P = points(rings) + [e0, n0]; L = P - [e0, n0]
    h = cfg["size_m"] / 2
    def sc(Q, s):
        c, r = ortho.to_px(Q[:, 0] + s[0], Q[:, 1] + s[1])
        return float(ndimage.map_coordinates(grad, [r - 0.5, c - 0.5], order=1, mode="nearest").mean())
    fig, ax = plt.subplots(figsize=(9, 5)); rows = []
    for yy in np.arange(y0, y1, cell):
        for xx in np.arange(-h, h, cell):
            sel = (L[:, 0] >= xx) & (L[:, 0] < xx + cell) & (L[:, 1] >= yy) & (L[:, 1] < yy + cell)
            if sel.sum() < 100: continue
            a, b = sc(P[sel], A), sc(P[sel], B)
            v = (a - b) / ((a + b) / 2)
            rows.append(dict(x=xx + cell / 2, y=yy + cell / 2, n=int(sel.sum()), rel=v))
            ax.add_patch(plt.Rectangle((xx, yy), cell, cell, color=plt.cm.coolwarm((np.clip(v, -.3, .3) + .3) / .6), alpha=.85))
            ax.text(xx + cell / 2, yy + cell / 2, "%.0f" % (v * 100), ha="center", va="center", fontsize=5)
    ax.set_xlim(-h, h); ax.set_ylim(y0, y1); ax.set_aspect("equal")
    ax.set_title(f"{tid}: (score A - score B)/mean in %, A={A} (red wins), B={B} (blue wins), {cell:.0f} m cells", fontsize=8)
    fig.savefig(out, dpi=110)
    Path(out).with_suffix(".json").write_text(json.dumps(rows))


if __name__ == "__main__":
    main(*sys.argv[1:8])
