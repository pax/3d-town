"""Brief 53, task 1: best aerial shift per block, with sharpness, for each town. Usage: python scripts/shift53_measure.py OUTDIR N town..."""
import sys, glob, json, math
from pathlib import Path
import numpy as np, yaml, shapely
from scipy import ndimage
from pipeline import aerial, build
from pipeline.features import read_osm, split_features, to_local_transformer

ROOT = Path(__file__).resolve().parent.parent
BASE = Path("/Users/pax/xdev/l/3d-town/viewer/public/towns")


def load(tid):
    cfg = yaml.safe_load((ROOT / f"towns/{tid}/town.yaml").read_text())
    half = cfg["size_m"] / 2 + cfg["buffer_m"]
    crop = max(glob.glob(f"/Volumes/geana/NAS-devbox/3d-cities/work/{tid}/crop-*.osm"), key=lambda p: Path(p).stat().st_size)
    raw = read_osm(crop, cfg["centre"]["lon"], cfg["centre"]["lat"], "EPSG:3844")
    feats = split_features(raw, half, forest=bool(cfg.get("forest")), wall_polygons=bool(cfg.get("tile_m") and cfg.get("walls")))
    outlines, attached, orphans = build._make_items(feats, half)
    _, e0, n0 = to_local_transformer(cfg["centre"]["lon"], cfg["centre"]["lat"])
    rings = []
    for o in outlines + orphans:
        p = o["poly"]
        rings += [p.exterior] if p.geom_type == "Polygon" else [g.exterior for g in p.geoms]
    return cfg, rings, e0, n0


def points(rings):
    return np.vstack([shapely.get_coordinates(shapely.line_interpolate_point(r, np.arange(0.0, r.length, 1.0))) for r in rings])


def fit_points(grad, ortho, P, rng=5.0):
    """Same search as aerial.fit_shift on the points P (EPSG:3844): coarse 0.5 m, fine 0.25 m, ratio and sharpness."""
    def score(dx, dy):
        c, r = ortho.to_px(P[:, 0] + dx, P[:, 1] + dy)
        return float(ndimage.map_coordinates(grad, [r - 0.5, c - 0.5], order=1, mode="nearest").mean())
    coarse = np.arange(-rng, rng + 1e-9, 0.5)
    grid = [(score(dx, dy), dx, dy) for dy in coarse for dx in coarse]
    best = max(grid)
    far = [g[0] for g in grid if math.hypot(g[1] - best[1], g[2] - best[2]) >= 3.0]
    sharp = best[0] / float(np.mean(far)) if far and np.mean(far) > 0 else 1.0
    s, dx, dy = max((score(best[1] + a, best[2] + b), best[1] + a, best[2] + b)
                    for a in np.arange(-0.75, 0.76, 0.25) for b in np.arange(-0.75, 0.76, 0.25))
    s0 = score(0.0, 0.0)
    return dict(dx=float(dx), dy=float(dy), ratio=s / s0 if s0 > 0 else 1.0, sharp=sharp, n=int(len(P)))


def main(out, n, towns):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out = Path(out)
    res = {}
    for tid in towns:
        cfg, rings, e0, n0 = load(tid)
        ortho = aerial.Ortho(tid)
        aerial.GRADE.pop(tid, None)
        gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
        if gain:
            aerial.GRADE[tid] = gain
            ortho = aerial.Ortho(tid)
        grad = aerial._gradient(ortho)
        scene = json.loads((BASE / tid / "manifest.json").read_text())["stats"]["aerial"]["fit"]
        sx, sy = scene["dx"], scene["dy"]
        P = points(rings) + [e0, n0]
        m = (P[:, 0] > ortho.xmin + 15) & (P[:, 0] < ortho.xmax - 15) & (P[:, 1] > ortho.ymin + 15) & (P[:, 1] < ortho.ymax - 15)
        P = P[m]
        L = P - [e0, n0]
        h = cfg["size_m"] / 2
        t = cfg["size_m"] / n
        blocks = []
        for r in range(n):
            for c in range(n):
                box = (-h + c * t, h - (r + 1) * t, -h + (c + 1) * t, h - r * t)
                Pb = P[(L[:, 0] >= box[0]) & (L[:, 0] < box[2]) & (L[:, 1] >= box[1]) & (L[:, 1] < box[3])]
                if len(Pb) < 500:
                    blocks.append(dict(r=r, c=c, cx=(box[0] + box[2]) / 2, cy=(box[1] + box[3]) / 2, n=len(Pb), skip=True)); continue
                if len(Pb) > 20000:
                    Pb = Pb[np.linspace(0, len(Pb) - 1, 20000).astype(int)]
                f = fit_points(grad, ortho, Pb)
                f.update(r=r, c=c, cx=(box[0] + box[2]) / 2, cy=(box[1] + box[3]) / 2, skip=False,
                         diff=math.hypot(f["dx"] - sx, f["dy"] - sy),
                         trust=bool(f["ratio"] >= 1.05 or f["sharp"] >= 1.08) and abs(f["dx"]) <= 4.5 and abs(f["dy"]) <= 4.5)
                blocks.append(f)
        ok = [b for b in blocks if not b["skip"]]
        tr = [b for b in ok if b["trust"]]
        res[tid] = dict(scene=[sx, sy], grid=n, blocks=blocks,
                        max_diff_all=max(b["diff"] for b in ok), max_diff_trusted=max((b["diff"] for b in tr), default=None),
                        trusted=len(tr), fitted=len(ok))
        print(tid, "scene", (sx, sy), "blocks fitted", len(ok), "trusted", len(tr), "max diff all %.2f trusted %s" % (
            res[tid]["max_diff_all"], res[tid]["max_diff_trusted"]), flush=True)
        fig, ax = plt.subplots(figsize=(7, 7))
        for b in ok:
            col = "tab:blue" if b["trust"] else "tab:red"
            ax.annotate("", xy=(b["cx"] + (b["dx"] - sx) * t / 4, b["cy"] + (b["dy"] - sy) * t / 4), xytext=(b["cx"], b["cy"]),
                        arrowprops=dict(arrowstyle="->", color=col))
            ax.text(b["cx"], b["cy"] - t * 0.3, "%.1f s%.2f" % (b["diff"], b["sharp"]), fontsize=6, ha="center")
        ax.set_xlim(-h, h); ax.set_ylim(-h, h); ax.set_aspect("equal")
        ax.set_title(f"{tid}: block shift minus scene shift {sx:+.2f},{sy:+.2f} (arrow length: 4 m = 1 cell/4... see text; blue trusted)", fontsize=7)
        fig.savefig(out / f"vec_{tid}_{n}.png", dpi=90); plt.close(fig)
    (out / f"blocks_{n}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3:])
