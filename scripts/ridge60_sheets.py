"""Brief 60 question 3: audit sheets. Draws 20 disagreeing roofs per town (Brasov, Sighisoara, Cluj) and 10 agreeing controls per town,
mixed in a fixed random order. Each panel: raw photo (left), photo with outline (yellow), generated ridge (cyan), photo ridge by the
structure tensor (magenta) and by the two-halves model (green, dashed).
Usage (in pipeline/): python ../scripts/ridge60_sheets.py  -> sheets and audit_key.csv in work/ridge-60/audit/"""
import sys, csv, math, pickle, random
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60")
TOWNS = ("brasov", "sighisoara", "cluj")
PER_SHEET = 10


def load_meas(tid):
    rows = list(csv.DictReader(open(OUT / f"{tid}_meas.csv")))
    for r in rows:
        for k, v in r.items():
            if k not in ("town", "osm", "shape"):
                try:
                    r[k] = float(v) if v not in ("", "None") else None
                except ValueError:
                    pass
    return rows


def confident(r):
    return r["n_px"] >= 80 and r["t_coh"] is not None and r["t_coh"] >= 0.4


def rel(a, b):
    return abs(((a - b) + 90) % 180 - 90)


def pick_terrace():
    """Deep narrow plots in a terraced row: two parallel party edges, long axis along them, elongation >= 1.3. 10 per town, seed 61, any outcome."""
    rnd = random.Random(61)
    sel = []
    for tid in TOWNS:
        rows = [r for r in load_meas(tid) if confident(r) and r["n_party"] >= 2 and r["par_pair"] and r["party_dir"] is not None
                and rel(r["long_axis"], r["party_dir"]) <= 25 and r["elong"] >= 1.3]
        for r in rnd.sample(rows, 10):
            sel.append((r, "terrace"))
    rnd.shuffle(sel)
    return sel


def pick():
    rnd = random.Random(60)
    sel = []
    for tid in TOWNS:
        rows = [r for r in load_meas(tid) if confident(r)]
        dis = [r for r in rows if r["t_diff"] >= 60]
        agr = [r for r in rows if r["t_diff"] <= 15]
        for r in rnd.sample(dis, min(20, len(dis))):
            sel.append((r, "disagree"))
        for r in rnd.sample(agr, 10):
            sel.append((r, "agree"))
    rnd.shuffle(sel)
    return sel


def draw_panel(axs, r, rowd, ortho, e0, n0, shift):
    sx, sy = shift
    poly = rowd["poly"]
    x0, y0, x1, y1 = poly.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    half = max(x1 - x0, y1 - y0) / 2 * 1.3 + 3.0
    # photo frame: outline frame + shift
    c0, r0 = ortho.to_px(e0 + cx + sx - half, n0 + cy + sy + half)
    c1, r1 = ortho.to_px(e0 + cx + sx + half, n0 + cy + sy - half)
    c0, r0, c1, r1 = int(c0), int(r0), int(c1), int(r1)
    img = ortho.rgb[max(r0, 0):r1, max(c0, 0):c1]
    ext = (cx - half, cx + half, cy - half, cy + half)
    for k, ax in enumerate(axs):
        ax.imshow(img, extent=ext, interpolation="bicubic")
        ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_xticks([]); ax.set_yticks([])
    ax = axs[1]
    polys = [poly] if poly.geom_type == "Polygon" else list(poly.geoms)
    for g in polys:
        xy = np.asarray(g.exterior.coords)
        ax.plot(xy[:, 0], xy[:, 1], color="yellow", lw=0.8)
    for e in rowd["ridges"]:
        ax.plot([e[0], e[2]], [e[1], e[3]], color="cyan", lw=2.0)
    for a, b in rowd["party"]:
        ax.plot([a[0], b[0]], [a[1], b[1]], color="red", lw=2.5, alpha=0.8)
    L = max(x1 - x0, y1 - y0) * 0.45
    for key, col, ls in (("s_angle", "lime", "--"), ("t_angle", "magenta", "-")):
        a = r[key]
        if a is None:
            continue
        t = math.radians(a)
        ax.plot([cx - L * math.cos(t), cx + L * math.cos(t)], [cy - L * math.sin(t), cy + L * math.sin(t)], color=col, lw=1.6, ls=ls)


def main(mode="audit"):
    from pipeline import aerial
    from pipeline.features import to_local_transformer
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out = OUT / "audit"
    out.mkdir(exist_ok=True)
    sel = pick_terrace() if mode == "terrace" else pick()
    pre = "terrace_" if mode == "terrace" else "sheet_"
    data, ctx = {}, {}
    for tid in TOWNS:
        d = pickle.load(open(OUT / f"{tid}.pkl", "rb"))
        cfg, st = d["cfg"], d["aerial"] or {}
        aerial.GRADE.pop(tid, None)
        gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
        if gain:
            aerial.GRADE[tid] = gain
        _, e0, n0 = to_local_transformer(cfg["centre"]["lon"], cfg["centre"]["lat"])
        data[tid] = {int(r["fid"]): r for r in d["rows"]}
        ctx[tid] = (aerial.Ortho(tid), e0, n0, aerial.ShiftField.from_stats(st.get("shift_field")), tuple(st.get("shift_m", (0, 0))))
    key = []
    for s0 in range(0, len(sel), PER_SHEET):
        chunk = sel[s0:s0 + PER_SHEET]
        fig, axs = plt.subplots(5, 4, figsize=(12.4, 15.5))
        for i, (r, cat) in enumerate(chunk):
            tid = r["town"]
            ortho, e0, n0, field, sh0 = ctx[tid]
            rowd = data[tid][int(r["fid"])]
            cen = rowd["poly"].centroid
            sh = tuple(float(v) for v in field.at(cen.x, cen.y)) if field else sh0
            pair = axs[i // 2, (i % 2) * 2:(i % 2) * 2 + 2]
            draw_panel(pair, r, rowd, ortho, e0, n0, sh)
            n = s0 + i + 1
            pair[0].set_title(f"#{n}", fontsize=11, loc="left")
            key.append(dict(n=n, sheet=s0 // PER_SHEET + 1, cat=cat, town=tid, fid=int(r["fid"]), osm=r["osm"], gen=round(r["gen_angle"], 1), tensor=round(r["t_angle"], 1),
                            split=round(r["s_angle"], 1) if r["s_angle"] is not None else "", coh=round(r["t_coh"], 2), diff=round(r["t_diff"], 1)))
        for j in range(len(chunk), PER_SHEET):
            for ax in axs[j // 2, (j % 2) * 2:(j % 2) * 2 + 2]:
                ax.axis("off")
        fig.tight_layout()
        fig.savefig(out / f"{pre}{s0 // PER_SHEET + 1:02d}.png", dpi=80)
        plt.close(fig)
    with open(out / ("terrace_key.csv" if mode == "terrace" else "audit_key.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(key[0]))
        w.writeheader(); w.writerows(key)
    print(len(key), "panels,", (len(key) + PER_SHEET - 1) // PER_SHEET, "sheets")


if __name__ == "__main__":
    main(*sys.argv[1:])
