"""Brief 61: sheets of the 30 audited terrace plots of brief 60 (work/ridge-60/audit/terrace_key.csv).
Each row: photo with outline, photo ridge (magenta, tensor) | roof before (colour = height of the roof surface) | roof after (if --after is given).
Also: --fids town:fid,town:fid to draw another set. Usage (in pipeline/): python ../scripts/ridge61_sheet.py OUT.png [--after DIR] [--set terrace|NAME:town:fid,...]"""
import sys, csv, math, pickle, argparse
from pathlib import Path
import numpy as np

W60 = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60")
W61 = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-61")


def draw_roof(ax, row, ext, vmax):
    from matplotlib.collections import PolyCollection
    polys, cols = [], []
    for v, f in row["tris"]:
        for t in f:
            polys.append(v[t, :2])
            cols.append(float(v[t, 2].mean()))
    pc = PolyCollection(polys, array=np.array(cols), cmap="viridis", edgecolors="none")
    pc.set_clim(0, vmax)
    ax.add_collection(pc)
    p = row["poly"]
    for g in ([p] if p.geom_type == "Polygon" else list(p.geoms)):
        xy = np.asarray(g.exterior.coords)
        ax.plot(xy[:, 0], xy[:, 1], color="black", lw=0.8)
    for e in row["ridges"]:
        ax.plot([e[0], e[2]], [e[1], e[3]], color="white", lw=1.5)
    for a, b in row["party"]:
        ax.plot([a[0], b[0]], [a[1], b[1]], color="red", lw=2.5, alpha=0.8)
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect("equal")


def main(out, after=None, sel="terrace"):
    from pipeline import aerial
    from pipeline.features import to_local_transformer
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if sel == "terrace":
        items = [(int(r["n"]), r["town"], int(r["fid"])) for r in csv.DictReader(open(W60 / "audit/terrace_key.csv"))]
    else:
        items = [(i + 1, s.split(":")[0], int(s.split(":")[1])) for i, s in enumerate(sel.split(","))]
    before, aft, ctx = {}, {}, {}
    for tid in sorted({t for _, t, _ in items}):
        d = pickle.load(open(W61 / "dump-before" / f"{tid}.pkl", "rb"))
        before[tid] = {int(r["fid"]): r for r in d["rows"]}
        if after:
            aft[tid] = {int(r["fid"]): r for r in pickle.load(open(Path(after) / f"{tid}.pkl", "rb"))["rows"]}
        cfg, st = d["cfg"], d["aerial"] or {}
        aerial.GRADE.pop(tid, None)
        gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
        if gain:
            aerial.GRADE[tid] = gain
        _, e0, n0 = to_local_transformer(cfg["centre"]["lon"], cfg["centre"]["lat"])
        ctx[tid] = (aerial.Ortho(tid), e0, n0, aerial.ShiftField.from_stats(st.get("shift_field")), tuple(st.get("shift_m", (0, 0))))
    meas = {}
    for tid in before:
        meas[tid] = {int(r["fid"]): r for r in csv.DictReader(open(W60 / f"{tid}_meas.csv"))}
    ncol = 3 if after else 2
    per = 5
    for s0 in range(0, len(items), per):
        chunk = items[s0:s0 + per]
        fig, axs = plt.subplots(per, ncol, figsize=(4.2 * ncol, 4.2 * per))
        for i, (n, tid, fid) in enumerate(chunk):
            ortho, e0, n0, field, sh0 = ctx[tid]
            row = before[tid][fid]
            poly = row["poly"]
            x0, y0, x1, y1 = poly.bounds
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            half = max(x1 - x0, y1 - y0) / 2 * 1.25 + 3.0
            cen = poly.centroid
            sx, sy = tuple(float(v) for v in field.at(cen.x, cen.y)) if field else sh0
            c0, r0 = ortho.to_px(e0 + cx + sx - half, n0 + cy + sy + half)
            c1, r1 = ortho.to_px(e0 + cx + sx + half, n0 + cy + sy - half)
            img = ortho.rgb[max(int(r0), 0):int(r1), max(int(c0), 0):int(c1)]
            ext = (cx - half, cx + half, cy - half, cy + half)
            ax = axs[i, 0]
            ax.imshow(img, extent=ext, interpolation="bicubic")
            for g in ([poly] if poly.geom_type == "Polygon" else list(poly.geoms)):
                xy = np.asarray(g.exterior.coords)
                ax.plot(xy[:, 0], xy[:, 1], color="yellow", lw=0.8)
            for a, b in row["party"]:
                ax.plot([a[0], b[0]], [a[1], b[1]], color="red", lw=2.5, alpha=0.8)
            m = meas[tid].get(fid)
            if m and m["t_angle"] not in ("", "None"):
                L = max(x1 - x0, y1 - y0) * 0.45
                t = math.radians(float(m["t_angle"]))
                ax.plot([cx - L * math.cos(t), cx + L * math.cos(t)], [cy - L * math.sin(t), cy + L * math.sin(t)], color="magenta", lw=1.8)
            ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_xticks([]); ax.set_yticks([])
            ax.set_title(f"#{n} {tid} {fid}", fontsize=10, loc="left")
            vmax = max(row["eave"] + 0.0, 1) + 7
            draw_roof(axs[i, 1], row, ext, 14.0)
            axs[i, 1].set_title(f"before: {row['shape']} {row['pitch']} deg", fontsize=9, loc="left")
            if after:
                ra = aft[tid][fid]
                draw_roof(axs[i, 2], ra, ext, 12.0)
                axs[i, 2].set_title(f"after: {ra['shape']} {ra['pitch']} deg", fontsize=9, loc="left")
        for j in range(len(chunk), per):
            for ax in axs[j]:
                ax.axis("off")
        fig.tight_layout()
        o = Path(out)
        fig.savefig(o.with_name(f"{o.stem}_{s0 // per + 1:02d}{o.suffix}"), dpi=70)
        plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--after")
    ap.add_argument("--set", default="terrace")
    a = ap.parse_args()
    main(a.out, a.after, a.set)
