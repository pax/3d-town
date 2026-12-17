"""Brief 55: gradient score against north shift (dx fixed at the best) for strips. Usage: python scripts/step55_profile.py town rng y0,y1 ..."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load, points
from pipeline import aerial


def main(tid, rng, spans):
    cfg, rings, e0, n0 = load(tid)
    ortho = aerial.Ortho(tid); grad = aerial._gradient(ortho)
    P = points(rings) + [e0, n0]; L = P - [e0, n0]
    for sp in spans:
        y0, y1 = map(float, sp.split(","))
        Pb = P[(L[:, 1] >= y0) & (L[:, 1] < y1)]
        if len(Pb) > 20000: Pb = Pb[np.linspace(0, len(Pb) - 1, 20000).astype(int)]
        def sc(dx, dy):
            c, r = ortho.to_px(Pb[:, 0] + dx, Pb[:, 1] + dy)
            return float(ndimage.map_coordinates(grad, [r - 0.5, c - 0.5], order=1, mode="nearest").mean())
        ds = np.arange(-rng, rng + 1e-9, 1.0)
        best = max((sc(dx, dy), dx, dy) for dx in np.arange(-4, 0.1, 0.5) for dy in ds)
        print("y %s n=%d best dx=%.1f; score by dy:" % (sp, len(Pb), best[1]), " ".join("%d:%.1f" % (d, sc(best[1], d)) for d in ds), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]), sys.argv[3:])
