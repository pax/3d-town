"""Brief 63, item 1: the two suspect Cluj blocks (east shift 8.0 and 9.5 m). Usage (in pipeline/):
  python ../scripts/small63_cluj.py surfaces OUTDIR     score surfaces of the two blocks (all, low, tall) and of two neighbours
  python ../scripts/small63_cluj.py pick OUTDIR         pick 12 buildings, write OUTDIR/picks.json
  python ../scripts/small63_cluj.py pics OUTDIR         crops of 60 m with three shifts for each pick
"""
import sys, json, math
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load, BASE
from field56_design import ref_lookup
from pipeline import aerial

TID = "cluj"
BLOCKS = {"A (x 0..150, y -300..-150)": (3, 5), "B (x 0..150, y -150..0)": (4, 5),
          "W of A (x -150..0, y -300..-150)": (3, 4), "E of A (x 150..300, y -300..-150)": (3, 6)}


def setup():
    cfg, rings, e0, n0 = load(TID)
    gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
    if gain:
        aerial.GRADE[TID] = gain
    o = aerial.Ortho(TID)
    st = json.loads((BASE / TID / "manifest.json").read_text())["stats"]["aerial"]
    field = aerial.ShiftField.from_stats(st["shift_field"])
    scene = tuple(st["shift_m"])
    bl = json.loads((BASE / TID / "buildings.json").read_text())["buildings"]
    cen = np.array([[b["centroid"][0], -b["centroid"][1]] for b in bl.values() if b.get("kind") == "building"])
    hts = np.array([b.get("height_m") or 0 for b in bl.values() if b.get("kind") == "building"])
    meth = [b.get("height_method") for b in bl.values() if b.get("kind") == "building"]
    return cfg, rings, e0, n0, o, field, scene, cen, hts, meth


def ring_info(rings, cen, hts, meth):
    """For each ring: polygon centroid, area, and the height of the nearest building centroid within 4 m (else None)."""
    out = []
    for r in rings:
        p = Polygon(r)
        c = p.centroid
        d = np.hypot(cen[:, 0] - c.x, cen[:, 1] - c.y)
        k = int(np.argmin(d))
        out.append(dict(c=(c.x, c.y), area=p.area, h=float(hts[k]) if d[k] < 4 else None, m=meth[k] if d[k] < 4 else None))
    return out


def block_bounds(field, j, i):
    return field.minx + i * field.cw, field.minx + (i + 1) * field.cw, field.miny + j * field.ch, field.miny + (j + 1) * field.ch


def ring_points(rings, idx):
    return np.vstack([shapely.get_coordinates(shapely.line_interpolate_point(rings[k], np.arange(0.0, rings[k].length, 1.0))) for k in idx])


def surface(grad, o, P, rng=12.0, step=0.5):
    ax = np.arange(-rng, rng + 1e-9, step)
    S = np.zeros((len(ax), len(ax)))
    for a, dy in enumerate(ax):
        for b, dx in enumerate(ax):
            c, r = o.to_px(P[:, 0] + dx, P[:, 1] + dy)
            S[a, b] = ndimage.map_coordinates(grad, [r - 0.5, c - 0.5], order=1, mode="nearest").mean()
    return ax, S


def peaks(ax, S, n=4, sep=3.0):
    """Local maxima, strongest first, at least `sep` m apart: list of (dx, dy, score)."""
    order = np.dstack(np.unravel_index(np.argsort(-S, axis=None), S.shape))[0]
    out = []
    for a, b in order:
        dx, dy = ax[b], ax[a]
        if all(math.hypot(dx - p[0], dy - p[1]) >= sep for p in out):
            out.append((float(dx), float(dy), float(S[a, b])))
        if len(out) == n:
            break
    return out


def surfaces(outdir):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    cfg, rings, e0, n0, o, field, scene, cen, hts, meth = setup()
    grad = aerial._gradient(o)
    info = ring_info(rings, cen, hts, meth)
    pts = {}
    fig, axs = plt.subplots(len(BLOCKS), 3, figsize=(13, 4.2 * len(BLOCKS)))
    lines = []
    for row, (name, (j, i)) in enumerate(BLOCKS.items()):
        x0, x1, y0, y1 = block_bounds(field, j, i)
        inb = [k for k, q in enumerate(info) if x0 <= q["c"][0] < x1 and y0 <= q["c"][1] < y1]
        low = [k for k in inb if info[k]["h"] is not None and info[k]["h"] < 10]
        tall = [k for k in inb if info[k]["h"] is not None and info[k]["h"] >= 14]
        fv = (float(field.dx[j, i]), float(field.dy[j, i]))
        lines.append("%s: field %.2f,%.2f; %d buildings, %d low (<10 m), %d tall (>=14 m)" % (name, fv[0], fv[1], len(inb), len(low), len(tall)))
        for col, (lab, idx) in enumerate((("all", inb), ("low <10 m", low), ("tall >=14 m", tall))):
            ax_ = axs[row, col]
            if len(idx) < 3:
                ax_.set_title("%s: %s (%d, too few)" % (name, lab, len(idx)), fontsize=8); continue
            P = ring_points(rings, idx) + [e0, n0]
            ax, S = surface(grad, o, P)
            pk = peaks(ax, S)
            lines.append("  %-12s n_pts %5d  peaks (dx,dy,score): %s   score at scene %.4f, at field %.4f" % (
                lab, len(P), "; ".join("(%.1f,%.1f,%.4f)" % p for p in pk),
                S[int(round((scene[1] + 12) / 0.5)), int(round((scene[0] + 12) / 0.5))], S[int(round((fv[1] + 12) / 0.5)), int(round((fv[0] + 12) / 0.5))]))
            im = ax_.imshow(S, origin="lower", extent=(-12.25, 12.25, -12.25, 12.25), cmap="viridis")
            ax_.plot(*scene, "r+", ms=12, mew=2); ax_.plot(*fv, "wx", ms=10, mew=2)
            ax_.set_title("%s: %s (%d pts)\nred + scene, white x field" % (name, lab, len(P)), fontsize=8)
            ax_.set_xlabel("east shift m"); ax_.set_ylabel("north shift m")
            plt.colorbar(im, ax=ax_, fraction=0.046)
    fig.tight_layout(); fig.savefig(Path(outdir) / "surfaces.png", dpi=70); plt.close(fig)
    (Path(outdir) / "surfaces.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def pick(outdir):
    cfg, rings, e0, n0, o, field, scene, cen, hts, meth = setup()
    info = ring_info(rings, cen, hts, meth)
    res = []
    for name, (j, i) in list(BLOCKS.items())[:2]:
        x0, x1, y0, y1 = block_bounds(field, j, i)
        # three columns x two rows of sub-cells of 50 m x 75 m; the largest building (footprint over 120 m2) of each sub-cell
        for a in range(3):
            for b in range(2):
                sx0, sx1 = x0 + a * (x1 - x0) / 3, x0 + (a + 1) * (x1 - x0) / 3
                sy0, sy1 = y0 + b * (y1 - y0) / 2, y0 + (b + 1) * (y1 - y0) / 2
                c = [k for k, q in enumerate(info) if sx0 <= q["c"][0] < sx1 and sy0 <= q["c"][1] < sy1 and q["area"] > 120]
                if c:
                    k = max(c, key=lambda k: info[k]["area"])
                    res.append(dict(ring=k, block=name[0], x=round(info[k]["c"][0], 1), y=round(info[k]["c"][1], 1), area=round(info[k]["area"]), h=info[k]["h"], m=info[k]["m"]))
    res = res[:12] if len(res) >= 12 else res
    # when a sub-cell is empty fill from the largest remaining buildings of the block
    for name, (j, i) in list(BLOCKS.items())[:2]:
        x0, x1, y0, y1 = block_bounds(field, j, i)
        while sum(r["block"] == name[0] for r in res) < 6:
            used = {r["ring"] for r in res}
            c = [k for k, q in enumerate(info) if x0 <= q["c"][0] < x1 and y0 <= q["c"][1] < y1 and k not in used and q["area"] > 80]
            if not c: break
            k = max(c, key=lambda k: info[k]["area"])
            res.append(dict(ring=k, block=name[0], x=round(info[k]["c"][0], 1), y=round(info[k]["c"][1], 1), area=round(info[k]["area"]), h=info[k]["h"], m=info[k]["m"]))
    (Path(outdir) / "picks.json").write_text(json.dumps(res, indent=1))
    for r in res:
        print(r)


def pics(outdir):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    cfg, rings, e0, n0, o, field, scene, cen, hts, meth = setup()
    picks = json.loads((Path(outdir) / "picks.json").read_text())
    look = ref_lookup(TID, cfg["size_m"] / 2)
    H = 30.0
    for sheet in range(0, len(picks), 3):
        fig, axs = plt.subplots(3, 3, figsize=(12, 12.4))
        for row, p in enumerate(picks[sheet:sheet + 3]):
            fx, fy = (float(v) for v in field.at(p["x"], p["y"]))
            rf = look(p["x"], p["y"])
            shifts = [("field %.1f,%.1f" % (fx, fy), (fx, fy)), ("scene %.2f,%.2f" % scene, scene),
                      ("ref cell %.1f,%.1f" % rf if rf else "ref cell: none trusted", rf)]
            c0, r0 = o.to_px(e0 + p["x"] - H, n0 + p["y"] + H); c1, r1 = o.to_px(e0 + p["x"] + H, n0 + p["y"] - H)
            c0, r0, c1, r1 = int(c0), int(r0), int(c1), int(r1)
            img = o.rgb[r0:r1, c0:c1]
            ext = (o.xmin + c0 * o.px - e0, o.xmin + c1 * o.px - e0, o.ymax - r1 * o.px - n0, o.ymax - r0 * o.px - n0)   # exact edges of the cropped pixels
            for col, (lab, sh) in enumerate(shifts):
                ax = axs[row, col]
                ax.imshow(img, extent=ext, interpolation="nearest")
                if sh is not None:
                    for k, r in enumerate(rings):
                        xy = np.asarray(r.coords)
                        if xy[:, 0].max() < ext[0] or xy[:, 0].min() > ext[1] or xy[:, 1].max() < ext[2] or xy[:, 1].min() > ext[3]:
                            continue
                        ax.plot(xy[:, 0] + sh[0], xy[:, 1] + sh[1], color="yellow" if k != p["ring"] else "red", lw=0.7 if k != p["ring"] else 1.4)
                ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_xticks([]); ax.set_yticks([])
                ax.set_title("#%d %s | %s" % (sheet + row + 1, p["block"], lab), fontsize=9)
        fig.tight_layout(); fig.savefig(Path(outdir) / ("cluj_pics_%d.png" % (sheet // 3 + 1)), dpi=115); plt.close(fig)


def table(outdir):
    """Per pick: best shift of its own outline (+-12 m), score at field / scene / ref shift. Per block: best score within 2.5 m of the scene
    shift against the global best and the median of the surface; the same for a window of +-20 m on the blocks east of B."""
    cfg, rings, e0, n0, o, field, scene, cen, hts, meth = setup()
    grad = aerial._gradient(o)
    picks = json.loads((Path(outdir) / "picks.json").read_text())
    look = ref_lookup(TID, cfg["size_m"] / 2)
    def sc(P, dx, dy):
        c, r = o.to_px(P[:, 0] + dx, P[:, 1] + dy)
        return float(ndimage.map_coordinates(grad, [r - 0.5, c - 0.5], order=1, mode="nearest").mean())
    lines = ["#  blk  h_m   area  field_at_centroid  own best (dx,dy)   score own/field/scene/ref   (mean gradient)"]
    for n, p in enumerate(picks, 1):
        P = ring_points(rings, [p["ring"]]) + [e0, n0]
        ax, S = surface(grad, o, P)
        a, b = np.unravel_index(np.argmax(S), S.shape)
        fx, fy = (float(v) for v in field.at(p["x"], p["y"]))
        rf = look(p["x"], p["y"])
        lines.append("%2d  %s  %5s %5d  (%.1f,%.1f)  (%.1f,%.1f)  %.1f / %.1f / %.1f / %s" % (
            n, p["block"], p["h"], p["area"], fx, fy, ax[b], ax[a], S[a, b], sc(P, fx, fy), sc(P, *scene), ("%.1f" % sc(P, *rf)) if rf else "-"))
    lines.append("")
    for name, (j, i), rng in [(k, v, 12.0) for k, v in list(BLOCKS.items())[:2]] + [("block (4,6) x 150..300 y -150..0", (4, 6), 20.0), ("block (5,6) x 150..300 y 0..150", (5, 6), 20.0), ("block (4,7) x 300..450 y -150..0", (4, 7), 20.0), ("block (3,6) x 150..300 y -300..-150", (3, 6), 20.0)]:
        x0, x1, y0, y1 = block_bounds(field, j, i)
        idx = [k for k, r in enumerate(rings) if x0 <= Polygon(r).centroid.x < x1 and y0 <= Polygon(r).centroid.y < y1]
        P = ring_points(rings, idx) + [e0, n0]
        ax, S = surface(grad, o, P, rng=rng)
        X, Y = np.meshgrid(ax, ax)
        near = np.hypot(X - scene[0], Y - scene[1]) <= 2.5
        a, b = np.unravel_index(np.argmax(S), S.shape)
        an, bn = np.unravel_index(np.argmax(np.where(near, S, -1)), S.shape)
        lines.append("%s window +-%d m: global best (%.1f,%.1f) %.1f; best within 2.5 m of scene (%.1f,%.1f) %.1f; surface median %.1f, 90th pct %.1f; field value (%.1f,%.1f) score %.1f" % (
            name, rng, ax[b], ax[a], S[a, b], ax[bn], ax[an], S[an, bn], np.median(S), np.percentile(S, 90), field.dx[j, i], field.dy[j, i], sc(P, field.dx[j, i], field.dy[j, i])))
    (Path(outdir) / "table.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def east(outdir):
    """Block (4,6), x 150..300, y -150..0: its own best shift lies at (10,-1), the field value is (4.0,-2.3). Four buildings, shifts: field, (10,-1)."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    cfg, rings, e0, n0, o, field, scene, cen, hts, meth = setup()
    info = ring_info(rings, cen, hts, meth)
    x0, x1, y0, y1 = block_bounds(field, 4, 6)
    c = sorted([k for k, q in enumerate(info) if x0 <= q["c"][0] < x1 and y0 <= q["c"][1] < y1 and q["area"] > 150], key=lambda k: -info[k]["area"])
    sel = []
    for k in c:     # four large buildings at least 50 m apart
        if all(math.hypot(info[k]["c"][0] - info[m]["c"][0], info[k]["c"][1] - info[m]["c"][1]) > 50 for m in sel):
            sel.append(k)
        if len(sel) == 4: break
    H = 30.0
    fig, axs = plt.subplots(4, 2, figsize=(8.5, 16))
    for row, k in enumerate(sel):
        cx, cy = info[k]["c"]
        fx, fy = (float(v) for v in field.at(cx, cy))
        c0, r0 = o.to_px(e0 + cx - H, n0 + cy + H); c1, r1 = o.to_px(e0 + cx + H, n0 + cy - H)
        c0, r0, c1, r1 = int(c0), int(r0), int(c1), int(r1)
        ext = (o.xmin + c0 * o.px - e0, o.xmin + c1 * o.px - e0, o.ymax - r1 * o.px - n0, o.ymax - r0 * o.px - n0)
        for col, (lab, sh) in enumerate((("field %.1f,%.1f" % (fx, fy), (fx, fy)), ("10.0,-1.0", (10.0, -1.0)))):
            ax = axs[row, col]; ax.imshow(o.rgb[r0:r1, c0:c1], extent=ext, interpolation="nearest")
            for m, r in enumerate(rings):
                xy = np.asarray(r.coords)
                if xy[:, 0].max() < ext[0] or xy[:, 0].min() > ext[1] or xy[:, 1].max() < ext[2] or xy[:, 1].min() > ext[3]:
                    continue
                ax.plot(xy[:, 0] + sh[0], xy[:, 1] + sh[1], color="red" if m == k else "yellow", lw=1.4 if m == k else 0.7)
            ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_xticks([]); ax.set_yticks([])
            ax.set_title("E%d (%.0f,%.0f) | %s" % (row + 1, cx, cy, lab), fontsize=9)
    fig.tight_layout(); fig.savefig(Path(outdir) / "cluj_east_check.png", dpi=100); plt.close(fig)


if __name__ == "__main__":
    {"east": east, "surfaces": surfaces, "pick": pick, "pics": pics, "table": table}[sys.argv[1]](sys.argv[2])
