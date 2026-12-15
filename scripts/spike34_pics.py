"""Spike 34: pictures and the fid -> colour JSON. Reads work/spike-34/samples.json (spike34_sample.py)."""
import json, sys
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from scipy.ndimage import gaussian_filter
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from spike34_common import *
from spike34_sample import DX, DY, enhance, classify
from pipeline.scene import roof_color
from pipeline.features import split_features

img = load_ortho()
polys, bj, raw = load_polys()
S = {int(k): v for k, v in json.load(open(WORK + "/samples.json")).items()}


def trusted(v):
    """Trust rule: at least 6 pixels, not shadow-dark, not tree green, luminance spread within the roof at most 28."""
    return v.get("n", 0) >= 6 and v["cls"] not in ("dark", "green") and v["lum_std"] <= 28


def px_rings(g):
    out = []
    for p in shapely.get_parts(g):
        if p.geom_type == "Polygon":
            c, r = local_to_px(*np.array(p.exterior.coords).T, DX, DY)
            out.append(np.column_stack([c, r]))
    return out


def panel(ax, cx, cy, half, mode):
    ax.imshow(img, interpolation="bilinear")
    if mode != "ortho":
        ax.imshow(np.full_like(img, 205), alpha=1.0)
        cols, rings = [], []
        for f, g in polys.items():
            if abs(g.centroid.x - cx) > half + 30 or abs(g.centroid.y - cy) > half + 30:
                continue
            rc = np.array(roof_color(f, 1, bj[str(f)]["roof_shape"])) / 255
            if mode == "random":
                col = rc
            else:
                v = S.get(f, {"n": 0})
                col = np.array(v["colour"]) / 255 if trusted(v) else (0.55, 0.55, 0.55)
            for r in px_rings(g):
                rings.append(r); cols.append(col)
        ax.add_collection(PolyCollection(rings, facecolors=cols, edgecolors="k", linewidths=0.2))
    c0, r0 = local_to_px(cx, cy, DX, DY)
    h = half / PX
    ax.set_xlim(c0 - h, c0 + h); ax.set_ylim(r0 + h, r0 - h); ax.axis("off")


def trio(name, cx, cy, half):
    fig, axs = plt.subplots(1, 3, figsize=(24, 8.4))
    for ax, m, t in zip(axs, ("ortho", "random", "sampled"), ("MApN orthophoto 1.5 m (raw)", "current roofs (random palette)",
                                                             "sampled roofs (grey = no trusted sample)")):
        panel(ax, cx, cy, half, m); ax.set_title(t, fontsize=13)
    fig.tight_layout(); fig.savefig(f"{WORK}/{name}.png", dpi=80); plt.close(fig)


if __name__ == "__main__":
    trio("pic1_centre", 0, 0, 250)
    trio("pic2_district", float(sys.argv[1]) if len(sys.argv) > 1 else -700, float(sys.argv[2]) if len(sys.argv) > 2 else -700, 250)
    # fid -> colour JSON (trusted only; the viewer keeps the random colour for the others)
    col = {str(f): "#%02x%02x%02x" % tuple(v["colour"]) for f, v in S.items() if trusted(v)}
    json.dump(col, open(WORK + "/roof_colours.json", "w"))
    ok = [v for v in S.values() if v.get("n", 0) >= 6]
    print("n>=6:", len(ok), "trusted:", sum(trusted(v) for v in S.values()), "of", len(bj))
