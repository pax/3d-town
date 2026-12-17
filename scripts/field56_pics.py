"""Brief 56: overlay of the footprints on the photo with the field of today (left, release of main) and the new field (right).
Usage (in pipeline/): python ../scripts/field56_pics.py OLD_ROOT NEW_ROOT OUT.png town x0 y0 x1 y1   (local metres)"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load
from pipeline import aerial


def main(old, new, out, tid, x0, y0, x1, y1):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    x0, y0, x1, y1 = map(float, (x0, y0, x1, y1))
    cfg, rings, e0, n0 = load(tid)
    gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
    if gain:
        aerial.GRADE[tid] = gain
    o = aerial.Ortho(tid)
    c0, r0 = o.to_px(e0 + x0, n0 + y1); c1, r1 = o.to_px(e0 + x1, n0 + y0)
    c0, r0, c1, r1 = int(c0), int(r0), int(c1), int(r1)
    img = o.rgb[r0:r1, c0:c1]
    ext = (x0, x1, y0, y1)
    fig, axs = plt.subplots(1, 2, figsize=(16, 8.5 * (y1 - y0) / (x1 - x0) * 1.0 + 0.6))
    for ax, root, name in ((axs[0], old, "today (main)"), (axs[1], new, "new field")):
        st = json.loads((Path(root) / tid / "manifest.json").read_text())["stats"]["aerial"]
        f = aerial.ShiftField.from_stats(st.get("shift_field"))
        ax.imshow(img, extent=ext)
        for r in rings:
            xy = np.asarray(r.coords)
            if xy[:, 0].max() < x0 - 30 or xy[:, 0].min() > x1 + 30 or xy[:, 1].max() < y0 - 30 or xy[:, 1].min() > y1 + 30:
                continue
            sx, sy = f.at(xy[:, 0], xy[:, 1]) if f else (np.full(len(xy), st["shift_m"][0]), np.full(len(xy), st["shift_m"][1]))
            # the outline is drawn where the photo shows the roof: outline plus the field shift
            ax.plot(xy[:, 0] + sx, xy[:, 1] + sy, color="yellow", lw=0.8)
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_title(f"{tid}: {name}", fontsize=9)
    fig.tight_layout(); fig.savefig(out, dpi=80); plt.close(fig)


if __name__ == "__main__":
    main(*sys.argv[1:])
