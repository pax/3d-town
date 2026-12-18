"""Brief 62 task 4: contact sheet of the 30 largest disagreements (shadow height minus scene cast height) of one town, on the photo.
Yellow: footprint at the roof shift. Cyan line: sun line from the wall to the measured shadow edge (x), one per wall used.
Usage (in pipeline/): python ../scripts/shadow62_sheet.py town out.png [abs|pos|neg]"""
import sys, pickle
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shadow62_common import *
from shadow62_analyse import FITS


def main(tid, out, mode="abs"):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    az, el, _ = FITS[tid]
    rows = [r for r in pickle.load(open(OUT / "rows.pkl", "rb")) if r["town"] == tid]
    key = (lambda r: -abs(r["delta"])) if mode == "abs" else (lambda r: -r["delta"]) if mode == "pos" else (lambda r: r["delta"])
    rows = sorted(rows, key=key)[:30]
    T = Town(tid); d = -sun_dir(az)
    items = {fid: (it, rec) for it, fid, rec, _ in match_records(T, load_items(tid))}
    meas = pickle.load(open(OUT / f"meas-{tid}-{int(az)}.pkl", "rb"))
    segs = {r["fid"]: r["segs"] for r in meas["recs"]}
    fig, axs = plt.subplots(5, 6, figsize=(24, 20))
    for ax, r in zip(axs.ravel(), rows):
        it, rec = items[r["fid"]]
        cx, cy = it["poly"].representative_point().coords[0]
        sx, sy = T.shift_at(cx, cy)
        h = 30.0
        ax.imshow(T.crop(cx - h, cy - h, cx + h, cy + h), extent=(cx - h, cx + h, cy - h, cy + h))
        for g in ([it["poly"]] if it["poly"].geom_type == "Polygon" else list(it["poly"].geoms)):
            xy = np.asarray(g.exterior.coords); ax.plot(xy[:, 0] + sx, xy[:, 1] + sy, "y", lw=0.8)
        for s in segs[r["fid"]]:
            m = np.array(s["mid"]) + [float(sx), float(sy)]
            e = m + d * s["S"]
            ax.plot([m[0], e[0]], [m[1], e[1]], "c", lw=0.8); ax.plot(*e, "cx", ms=7)
        ax.set_xlim(cx - h, cx + h); ax.set_ylim(cy - h, cy + h); ax.axis("off")
        ax.set_title(f"fid {r['fid']} {r['method'][:8]} eave {r['eave']:.1f} tot {r['total']:.1f}\nshadow {r['h_shadow']:.1f}  scene cast {r['h_cast_scene']:.1f}", fontsize=8)
    fig.tight_layout(); fig.savefig(out, dpi=55)


if __name__ == "__main__":
    main(*sys.argv[1:])
