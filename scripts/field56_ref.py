"""Brief 56, task 1: reference shift per 100 m cell, all towns. Search +-10 m, trust rule of brief 50 (ratio 1.05 or sharpness 1.08, best shift
not on the border of the search), at least MIN_PTS outline points in the cell. Usage (in pipeline/): python ../scripts/field56_ref.py OUT.json town..."""
import sys, json, math
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load, points, fit_points
from pipeline import aerial

CELL = 100.0
MIN_PTS = 300
RNG = 10.0


def ref_town(tid):
    cfg, rings, e0, n0 = load(tid)
    gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
    if gain:
        aerial.GRADE[tid] = gain
    ortho = aerial.Ortho(tid); grad = aerial._gradient(ortho)
    P = points(rings) + [e0, n0]
    m = (P[:, 0] > ortho.xmin + 15) & (P[:, 0] < ortho.xmax - 15) & (P[:, 1] > ortho.ymin + 15) & (P[:, 1] < ortho.ymax - 15)
    P = P[m]; L = P - [e0, n0]
    h = cfg["size_m"] / 2
    k = int(round(2 * h / CELL))
    cells = []
    for r in range(k):
        for c in range(k):
            x0, y0 = -h + c * CELL, -h + r * CELL
            sel = (L[:, 0] >= x0) & (L[:, 0] < x0 + CELL) & (L[:, 1] >= y0) & (L[:, 1] < y0 + CELL)
            if sel.sum() < MIN_PTS:
                continue
            Pb = P[sel]
            if len(Pb) > 20000:
                Pb = Pb[np.linspace(0, len(Pb) - 1, 20000).astype(int)]
            f = fit_points(grad, ortho, Pb, rng=RNG)
            edge = abs(f["dx"]) > RNG - 0.5 or abs(f["dy"]) > RNG - 0.5
            trust = bool((f["ratio"] >= 1.05 or f["sharp"] >= 1.08) and not edge)
            cells.append(dict(x=x0 + CELL / 2, y=y0 + CELL / 2, n=int(sel.sum()), dx=round(f["dx"], 2), dy=round(f["dy"], 2),
                              ratio=round(f["ratio"], 3), sharp=round(f["sharp"], 3), trust=trust))
    return dict(cell=CELL, min_points=MIN_PTS, range=RNG, cells=cells)


def noise(cells):
    """Spread between neighbouring trusted cells (4-neighbours): differences below 3 m only (a jump is not noise); median and 90th percentile."""
    d = {(c["x"], c["y"]): c for c in cells if c["trust"]}
    diffs = []
    for (x, y), c in d.items():
        for nb in ((x + CELL, y), (x, y + CELL)):
            if nb in d:
                v = math.hypot(c["dx"] - d[nb]["dx"], c["dy"] - d[nb]["dy"])
                if v < 3.0:
                    diffs.append(v)
    return (float(np.median(diffs)), float(np.percentile(diffs, 90)), len(diffs)) if diffs else (None, None, 0)


if __name__ == "__main__":
    out = {}
    for tid in sys.argv[2:]:
        out[tid] = ref_town(tid)
        c = out[tid]["cells"]
        print(tid, "cells", len(c), "trusted", sum(x["trust"] for x in c), "neighbour spread (median, p90, pairs) %s" % (noise(c),), flush=True)
    Path(sys.argv[1]).write_text(json.dumps(out))
