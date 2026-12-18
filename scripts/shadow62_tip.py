"""Brief 62 task 1: sun azimuth and elevation from the shadow tip of a tall reference. The apex of the reference is found in the release surface model
(highest cell of the building). The photo is drawn with candidate shadow lines (azimuth fan); one profile of the luminance along the line of the chosen azimuth is plotted.
The reader marks the tip. Usage (in pipeline/): python ../scripts/shadow62_tip.py town osm_id az0 az1 reach_m out.png"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shadow62_common import *
from shadow62_glb import build_dsm
from scipy import ndimage


def apex_of(T, osm, half=40.0):
    rec = [(f, r) for f, r in T.b.items() if r["osm"] == osm][0][1]
    cx, cy = rec["centroid"][0], -rec["centroid"][1]
    S, Tm, Fm = build_dsm(T.tid, (cx - half, cy - half, cx + half, cy + half), 0.5)
    h = S - Tm
    r, c = np.unravel_index(np.argmax(h), h.shape)
    return cx - half + (c + 0.5) * 0.5, cy + half - (r + 0.5) * 0.5, float(h[r, c]), rec


def main(tid, osm, az0, az1, reach, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    az0, az1, reach = float(az0), float(az1), float(reach)
    T = Town(tid)
    xa, ya, ha, rec = apex_of(T, osm)
    sx, sy = T.shift_at(xa, ya)
    print(f"{tid} {rec.get('name')} apex model ({xa:.1f}, {ya:.1f}) height above terrain {ha:.1f} m (release height_m {rec['height_m']}); shift here ({float(sx):.2f}, {float(sy):.2f})")
    g = ndimage.gaussian_filter(T.gray, 0.7)
    azs = np.arange(az0, az1 + 0.1, 4.0)
    fig, axs = plt.subplots(1, 2, figsize=(18, 9), gridspec_kw={"width_ratios": [1.4, 1]})
    x0, x1, y0, y1 = xa - reach - 10, xa + 30, ya - reach - 10, ya + reach + 10
    axs[0].imshow(T.crop(x0, y0, x1, y1), extent=(x0, x1, y0, y1))
    s = np.arange(0, reach, 0.5)
    for a in azs:
        d = -sun_dir(a)
        axs[0].plot([xa + sx, xa + sx + d[0] * reach], [ya + sy, ya + sy + d[1] * reach], lw=0.7, label=f"az {a:.0f}")
        lat = np.array([-d[1], d[0]])
        prof = np.min([T.sample(g, xa + sx + d[0] * s + lat[0] * o, ya + sy + d[1] * s + lat[1] * o) for o in (-1.0, 0, 1.0)], axis=0)
        axs[1].plot(s, prof, label=f"az {a:.0f}")
    axs[0].legend(fontsize=7); axs[1].legend(fontsize=7); axs[1].set_xlabel("distance from apex foot along the shadow line, m"); axs[1].grid(True)
    axs[0].set_xlim(x0, x1); axs[0].set_ylim(y0, y1)
    fig.tight_layout(); fig.savefig(out, dpi=70)


if __name__ == "__main__":
    main(*sys.argv[1:])
