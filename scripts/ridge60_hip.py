"""Brief 60 question 5: hip or gable. The 20 largest simple rectangles of a town (pitched, no party edge, rotated-rectangle fill >= 0.95,
at most 6 vertices, elongation >= 1.2, area <= 600 m2) on a sheet, raw photo with a thin outline, no ridge drawn. Also the end-zone measure.
Usage (in pipeline/): python ../scripts/ridge60_hip.py TOWN..."""
import sys, csv, math, pickle
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60")
sys.path.insert(0, str(Path(__file__).resolve().parent))


def main(towns):
    from pipeline import aerial
    from pipeline.features import to_local_transformer
    from pipeline.aerial_ridge import roof_window, end_zone_diagonal
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ridge60_stats import load
    for tid in towns:
        d = pickle.load(open(OUT / f"{tid}.pkl", "rb"))
        cfg, st = d["cfg"], d["aerial"] or {}
        aerial.GRADE.pop(tid, None)
        gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
        if gain:
            aerial.GRADE[tid] = gain
        ortho = aerial.Ortho(tid)
        _, e0, n0 = to_local_transformer(cfg["centre"]["lon"], cfg["centre"]["lat"])
        field = aerial.ShiftField.from_stats(st.get("shift_field"))
        sh0 = tuple(st.get("shift_m", (0, 0)))
        rows = {int(r["fid"]): r for r in d["rows"]}
        cand = [r for r in load(tid) if r["n_party"] == 0 and r["rect_fill"] >= 0.95 and r["n_vert"] <= 6 and r["elong"] >= 1.2 and r["area"] <= 600 and r["n_px"] >= 80]
        cand.sort(key=lambda r: -r["area"])
        cand = cand[:20]
        fig, axs = plt.subplots(4, 5, figsize=(13, 10.5))
        key = []
        for i, r in enumerate(cand):
            rd = rows[int(r["fid"])]
            poly = rd["poly"]
            cen = poly.centroid
            sh = tuple(float(v) for v in field.at(cen.x, cen.y)) if field else sh0
            win = roof_window(ortho, poly, e0, n0, sh, rd["height_m"])
            m = end_zone_diagonal(win, r["long_axis"]) if win else None
            x0, y0, x1, y1 = poly.bounds
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            half = max(x1 - x0, y1 - y0) / 2 * 1.25 + 2.0
            c0, r0 = ortho.to_px(e0 + cx + sh[0] - half, n0 + cy + sh[1] + half)
            c1, r1 = ortho.to_px(e0 + cx + sh[0] + half, n0 + cy + sh[1] - half)
            img = ortho.rgb[int(r0):int(r1), int(c0):int(c1)]
            ax = axs[i // 5, i % 5]
            ax.imshow(img, extent=(cx - half, cx + half, cy - half, cy + half), interpolation="bicubic")
            xy = np.asarray(poly.exterior.coords)
            ax.plot(xy[:, 0], xy[:, 1], color="yellow", lw=0.5)
            ax.set_xlim(cx - half, cx + half); ax.set_ylim(cy - half, cy + half); ax.set_xticks([]); ax.set_yticks([])
            ax.set_title(f"#{i + 1}  {math.sqrt(r['area'] / r['elong']):.0f} x {math.sqrt(r['area'] * r['elong']):.0f} m", fontsize=8, loc="left")
            key.append(dict(n=i + 1, town=tid, fid=int(r["fid"]), osm=r["osm"], area=round(r["area"]), elong=round(r["elong"], 2), width_m=round(math.sqrt(r["area"] / r["elong"]), 1),
                            gen_shape=r["shape"], gen_ridge_m=round(r["gen_len"], 1), share_ends=round(m["share_ends"], 3) if m and m["share_ends"] is not None else "",
                            share_mid=round(m["share_mid"], 3) if m and m["share_mid"] is not None else ""))
        for j in range(len(cand), 20):
            axs[j // 5, j % 5].axis("off")
        fig.tight_layout()
        fig.savefig(OUT / f"hip_{tid}.png", dpi=80)
        plt.close(fig)
        with open(OUT / f"hip_{tid}_key.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, list(key[0])); w.writeheader(); w.writerows(key)
        print(tid, len(cand), "rectangles")


if __name__ == "__main__":
    main(sys.argv[1:])
