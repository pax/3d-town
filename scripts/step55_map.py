"""Brief 55: map of the best north shift in small cells (search +-8 m), to place the step. Usage: python scripts/step55_map.py OUT.png town cell_m"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load, points, fit_points
from pipeline import aerial


def main(out, tid, cell):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    cell = float(cell)
    cfg, rings, e0, n0 = load(tid)
    ortho = aerial.Ortho(tid); grad = aerial._gradient(ortho)
    P = points(rings) + [e0, n0]
    m = (P[:, 0] > ortho.xmin + 15) & (P[:, 0] < ortho.xmax - 15) & (P[:, 1] > ortho.ymin + 15) & (P[:, 1] < ortho.ymax - 15)
    P = P[m]; L = P - [e0, n0]
    h = cfg["size_m"] / 2
    k = int(2 * h / cell)
    fig, ax = plt.subplots(figsize=(9, 9))
    rows = []
    for r in range(k):
        for c in range(k):
            x0, y0 = -h + c * cell, -h + r * cell
            sel = (L[:, 0] >= x0) & (L[:, 0] < x0 + cell) & (L[:, 1] >= y0) & (L[:, 1] < y0 + cell)
            if sel.sum() < 300: continue
            f = fit_points(grad, ortho, P[sel], rng=8.0)
            rows.append(dict(x=x0 + cell / 2, y=y0 + cell / 2, n=int(sel.sum()), dx=f["dx"], dy=f["dy"], sharp=f["sharp"]))
            col = plt.cm.coolwarm((np.clip(f["dy"], -6, 6) + 6) / 12)
            ax.add_patch(plt.Rectangle((x0, y0), cell, cell, color=col, alpha=0.8))
            ax.text(x0 + cell / 2, y0 + cell / 2, "%.0f\n%.0f" % (f["dy"], f["dx"]), ha="center", va="center", fontsize=6)
    ax.set_xlim(-h, h); ax.set_ylim(-h, h); ax.set_aspect("equal")
    ax.set_title(f"{tid}: best north shift (top number, colour) and east shift (bottom), {cell:.0f} m cells; red = north, blue = south", fontsize=8)
    fig.savefig(out, dpi=100)
    Path(out).with_suffix(".json").write_text(json.dumps(rows))


if __name__ == "__main__":
    main(*sys.argv[1:4])
