"""Brief 53: hold-out test. Fit the field on the even outlines, score the odd outlines with the field and with the scene shift.
The score is the mean image gradient along the outline (the fit measure). Usage: town..."""
import sys, json
from pathlib import Path
import numpy as np, shapely
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).parent))
from shift53_measure import load, BASE
from pipeline import aerial


def main(towns):
    for tid in towns:
        cfg, rings, e0, n0 = load(tid)
        gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
        if gain:
            aerial.GRADE[tid] = gain
        ortho = aerial.Ortho(tid)
        fit = json.loads((BASE / tid / "manifest.json").read_text())["stats"]["aerial"]["fit"]
        sc = (fit["dx"], fit["dy"])
        f = aerial.fit_field(ortho, rings[0::2], e0, n0, sc)
        if f is None:
            print(tid, "no field from the even outlines"); continue
        grad = aerial._gradient(ortho)
        P = np.vstack([shapely.get_coordinates(shapely.line_interpolate_point(r, np.arange(0.0, r.length, 1.0))) for r in rings[1::2]])
        def score(dx, dy):
            c, r = ortho.to_px(P[:, 0] + e0 + dx, P[:, 1] + n0 + dy)
            return float(ndimage.map_coordinates(grad, [r - 0.5, c - 0.5], order=1, mode="nearest").mean())
        fx, fy = f.at(P[:, 0], P[:, 1])
        print(tid, "odd outlines: score scene %.3f field %.3f ratio %.3f; zero shift %.3f" % (score(*sc), score(fx, fy), score(fx, fy) / score(*sc), score(0.0, 0.0)), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
