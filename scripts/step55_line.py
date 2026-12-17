"""Brief 55: fine strips near the step, wide search range, in column groups (is the line straight?). Usage: python scripts/step55_line.py town y0 y1 hm rng ncols"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load, points, fit_points
from pipeline import aerial


def main(tid, y0, y1, hm, rng, ncols):
    cfg, rings, e0, n0 = load(tid)
    ortho = aerial.Ortho(tid)
    grad = aerial._gradient(ortho)
    P = points(rings) + [e0, n0]
    m = (P[:, 0] > ortho.xmin + 15) & (P[:, 0] < ortho.xmax - 15) & (P[:, 1] > ortho.ymin + 15) & (P[:, 1] < ortho.ymax - 15)
    P = P[m]; L = P - [e0, n0]
    h = cfg["size_m"] / 2
    cw = 2 * h / ncols
    for a in np.arange(y0, y1, hm):
        line = "y %5.0f..%5.0f:" % (a, a + hm)
        for c in range(ncols):
            x0 = -h + c * cw
            sel = (L[:, 1] >= a) & (L[:, 1] < a + hm) & (L[:, 0] >= x0) & (L[:, 0] < x0 + cw)
            if sel.sum() < 400:
                line += "   (n=%4d)        " % sel.sum(); continue
            f = fit_points(grad, ortho, P[sel], rng=rng)
            line += "  %5.2f,%5.2f s%.2f" % (f["dx"], f["dy"], f["sharp"])
        print(line, flush=True)


if __name__ == "__main__":
    a = sys.argv
    main(a[1], float(a[2]), float(a[3]), float(a[4]), float(a[5]), int(a[6]))
