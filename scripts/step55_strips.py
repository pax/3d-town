"""Brief 55: shift fitted in narrow strips. Usage: python scripts/step55_strips.py OUTDIR HEIGHT_M AXIS(ns|ew) town...
ns = strips are east-west bands (height HEIGHT_M, full width), stepped by north. ew = north-south bands stepped by east."""
import sys, json, math
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load, points, fit_points, BASE
from pipeline import aerial


def main(out, hm, axis, towns):
    out = Path(out); hm = float(hm)
    res = {}
    for tid in towns:
        cfg, rings, e0, n0 = load(tid)
        aerial.GRADE.pop(tid, None)
        gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
        if gain:
            aerial.GRADE[tid] = gain
        ortho = aerial.Ortho(tid)
        grad = aerial._gradient(ortho)
        sc = json.loads((BASE / tid / "manifest.json").read_text())["stats"]["aerial"]["fit"]
        P = points(rings) + [e0, n0]
        m = (P[:, 0] > ortho.xmin + 15) & (P[:, 0] < ortho.xmax - 15) & (P[:, 1] > ortho.ymin + 15) & (P[:, 1] < ortho.ymax - 15)
        P = P[m]; L = P - [e0, n0]
        h = cfg["size_m"] / 2
        k = 1 if axis == "ns" else 0
        rows = []
        for a in np.arange(-h, h - hm / 2, hm):
            sel = (L[:, k] >= a) & (L[:, k] < a + hm)
            Pb = P[sel]
            if len(Pb) < 800:
                rows.append(dict(c=a + hm / 2, n=int(len(Pb)), skip=True)); continue
            if len(Pb) > 20000:
                Pb = Pb[np.linspace(0, len(Pb) - 1, 20000).astype(int)]
            f = fit_points(grad, ortho, Pb)
            f.update(c=a + hm / 2, n=int(sel.sum()), skip=False, trust=bool(f["ratio"] >= 1.05 or f["sharp"] >= 1.08))
            rows.append(f)
        ok = [r for r in rows if not r["skip"] and r["trust"]]
        res[tid] = dict(scene=[sc["dx"], sc["dy"]], e0=e0, n0=n0, rows=rows)
        d = [r["dy" if axis == "ns" else "dx"] for r in ok]
        print(tid, axis, "strips ok", len(ok), "of", len(rows), "range of", "dy" if axis == "ns" else "dx", "%.2f..%.2f" % (min(d), max(d)) if d else "-", flush=True)
    (out / f"strips_{axis}_{int(hm)}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
