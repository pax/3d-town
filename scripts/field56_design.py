"""Brief 56, tasks 2 to 4: score shift-field designs against the reference of `field56_ref.py` (`docs/briefs/reports/56-reference.json`).
Block fits are cached (they cost the time); the assembly rules are cheap and take parameters.
Usage (in pipeline/): python ../scripts/field56_design.py CACHE_DIR town..."""
import sys, json, pickle, math
from pathlib import Path
import numpy as np, shapely
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load, BASE
from pipeline import aerial
from pipeline.aerial import _search, _gradient, ShiftField, FIT_MIN_RATIO, FIT_MIN_SHARP

ROOT = Path(__file__).resolve().parent.parent
REF = json.loads((ROOT / "docs/briefs/reports/56-reference.json").read_text())


def search_prior(grad, ortho, P, rng_m, prior, lam, step=0.25):
    """`_search` with a pull to `prior`: the best cell maximises score * (1 - lam * distance to prior in m); ratio and sharpness stay raw."""
    def score(dx, dy):
        c, r = ortho.to_px(P[:, 0] + dx, P[:, 1] + dy)
        return float(ndimage.map_coordinates(grad, [r - 0.5, c - 0.5], order=1, mode="nearest").mean())
    pen = lambda s, dx, dy: s * (1 - lam * math.hypot(dx - prior[0], dy - prior[1]))
    coarse = np.arange(-rng_m, rng_m + 1e-9, 0.5)
    grid = [(score(dx, dy), dx, dy) for dy in coarse for dx in coarse]
    best = max(grid, key=lambda g: pen(*g))
    far = [g[0] for g in grid if math.hypot(g[1] - best[1], g[2] - best[2]) >= 3.0]
    sharp = best[0] / float(np.mean(far)) if far and np.mean(far) > 0 else 1.0
    fine = [(score(best[1] + a, best[2] + b), best[1] + a, best[2] + b) for a in np.arange(-0.75, 0.76, step) for b in np.arange(-0.75, 0.76, step)]
    s, dx, dy = max(fine, key=lambda g: pen(*g))
    s0 = score(0.0, 0.0)
    return dx, dy, (s / s0 if s0 > 0 else 1.0), sharp, abs(dx) > rng_m - 0.5 or abs(dy) > rng_m - 0.5


def block_fits(ortho, rings, e0, n0, block, rng, grad, two_stage=False, prior=None, lam=0.0):
    """Raw fit of each block of about `block` m (same geometry as aerial.fit_field): dict with the grid and a list of fits."""
    P = np.vstack([shapely.get_coordinates(shapely.line_interpolate_point(r, np.arange(0.0, r.length, 1.0))) for r in rings])
    minx, miny = P.min(0); maxx, maxy = P.max(0)
    nx, ny = max(2, round((maxx - minx) / block)), max(2, round((maxy - miny) / block))
    cw, ch = (maxx - minx) / nx, (maxy - miny) / ny
    G = P + [e0, n0]
    inside = ((G[:, 0] > ortho.xmin + 15) & (G[:, 0] < ortho.xmax - 15) & (G[:, 1] > ortho.ymin + 15) & (G[:, 1] < ortho.ymax - 15))
    P, G = P[inside], G[inside]
    fits = {}
    for j in range(ny):
        for i in range(nx):
            m = (P[:, 0] >= minx + i * cw) & (P[:, 0] < minx + (i + 1) * cw + (i == nx - 1) * 1e-6) & \
                (P[:, 1] >= miny + j * ch) & (P[:, 1] < miny + (j + 1) * ch + (j == ny - 1) * 1e-6)
            Pb = G[m]
            if len(Pb) < 300:
                fits[j, i] = dict(n=int(len(Pb))); continue
            if len(Pb) > 20000:
                Pb = Pb[np.linspace(0, len(Pb) - 1, 20000).astype(int)]
            if two_stage:       # the window of today first; the wide window only when the best shift lies on the border of the narrow one
                dx, dy, ratio, sharp, edge = _search(grad, ortho, Pb)
                if edge:
                    dx, dy, ratio, sharp, edge = _search(grad, ortho, Pb, rng_m=rng)
            elif lam:
                dx, dy, ratio, sharp, edge = search_prior(grad, ortho, Pb, rng, prior, lam)
            else:
                dx, dy, ratio, sharp, edge = _search(grad, ortho, Pb, rng_m=rng)
            fits[j, i] = dict(n=int(m.sum()), dx=dx, dy=dy, ratio=ratio, sharp=sharp, edge=bool(edge))
    return dict(minx=minx, miny=miny, cw=cw, ch=ch, nx=nx, ny=ny, fits=fits)


class JumpField(ShiftField):
    """ShiftField that does not blend across a jump: nearest block value where the four surrounding block values differ by more than `jump`."""
    jump = 3.0

    def at(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        shape = np.broadcast(x, y).shape
        fy = np.clip(np.atleast_1d((y - self.miny) / self.ch - 0.5), 0, self.dx.shape[0] - 1).ravel()
        fx = np.clip(np.atleast_1d((x - self.minx) / self.cw - 0.5), 0, self.dx.shape[1] - 1).ravel()
        fx, fy = np.broadcast_arrays(fx, fy)
        j0, i0 = np.floor(fy).astype(int), np.floor(fx).astype(int)
        j1, i1 = np.minimum(j0 + 1, self.dx.shape[0] - 1), np.minimum(i0 + 1, self.dx.shape[1] - 1)
        out = []
        for a in (self.dx, self.dy):
            c = np.stack([a[j0, i0], a[j0, i1], a[j1, i0], a[j1, i1]])
            lin = ndimage.map_coordinates(a, [fy, fx], order=1, mode="nearest")
            near = a[np.rint(fy).astype(int), np.rint(fx).astype(int)]
            out.append((lin, near, c.max(0) - c.min(0)))
        big = (out[0][2] > self.jump) | (out[1][2] > self.jump)
        return tuple(np.where(big, o[1], o[0]).reshape(shape) for o in out)


def assemble(raw, scene, min_pts=1500, outlier=3.0, sharp_keep=None, support=None, support_n=1, fill="mean", jump=None, rng=5.0, near=0.5):
    """Field from raw block fits. sharp_keep: a block with sharpness at or above it is never refused as an outlier. fill: 'mean' (brief 53) or
    'side' (mean of the neighbours within 3 m of the nearest accepted neighbour). jump: None (bilinear) or the jump size for nearest values."""
    nx, ny = raw["nx"], raw["ny"]
    acc = np.full((ny, nx, 2), np.nan); sh = np.zeros((ny, nx))
    for (j, i), f in raw["fits"].items():
        if f["n"] < min_pts or "dx" not in f:
            continue
        ok = (f["ratio"] >= FIT_MIN_RATIO or f["sharp"] >= FIT_MIN_SHARP) and abs(f["dx"]) <= rng - 0.5 + 1e-9 and abs(f["dy"]) <= rng - 0.5 + 1e-9
        if ok:
            acc[j, i] = (f["dx"], f["dy"]); sh[j, i] = f["sharp"]
    rawv = acc.copy()
    for j in range(ny):
        for i in range(nx):
            if np.isnan(rawv[j, i, 0]):
                continue
            nb = np.array([rawv[b, a] for b in range(max(j - 1, 0), min(j + 2, ny)) for a in range(max(i - 1, 0), min(i + 2, nx))
                           if (a, b) != (i, j) and not np.isnan(rawv[b, a, 0])])
            if len(nb) >= 2 and np.any(np.abs(rawv[j, i] - np.median(nb, 0)) > outlier):
                if sharp_keep is not None and sh[j, i] >= sharp_keep:
                    continue
                if support is not None and np.all(np.abs(nb - rawv[j, i]) <= support, axis=1).sum() >= support_n:
                    continue            # a neighbour agrees with the block: a jump with a second block on this side, not an alias
                acc[j, i] = np.nan
    ok = ~np.isnan(acc[..., 0])
    own = int(ok.sum())
    full = np.empty_like(acc)
    for j in range(ny):
        for i in range(nx):
            if ok[j, i]:
                full[j, i] = acc[j, i]; continue
            pos = [(b, a) for b in range(max(j - 1, 0), min(j + 2, ny)) for a in range(max(i - 1, 0), min(i + 2, nx)) if ok[b, a]]
            nb = np.array([acc[b, a] for b, a in pos])
            if len(nb) >= 2 and fill == "side":
                d = [math.hypot(b - j, a - i) for b, a in pos]
                ref = nb[int(np.argmin(d))]
                nb = nb[np.all(np.abs(nb - ref) <= 3.0, axis=1)]
            full[j, i] = nb.mean(0) if len(nb) >= 2 else scene
    if not ok.any() or np.abs(acc[ok] - np.asarray(scene)).max() <= near:
        return None, own, nx * ny
    cls = ShiftField if jump is None else JumpField
    f = cls(raw["minx"], raw["miny"], raw["cw"], raw["ch"], full[..., 0], full[..., 1])
    if jump is not None:
        f.jump = jump
    return f, own, nx * ny


def ref_lookup(tid, h):
    cells = {(c["x"], c["y"]): c for c in REF[tid]["cells"] if c["trust"]}
    def look(x, y):
        k = (math.floor((x + h) / 100.0) * 100.0 - h + 50.0, math.floor((y + h) / 100.0) * 100.0 - h + 50.0)
        c = cells.get(k)
        return (c["dx"], c["dy"]) if c else None
    return look


def score_field(tid, field, scene, cen, h):
    look = ref_lookup(tid, h)
    xy, r = [], []
    for x, y in cen:
        v = look(x, y)
        if v is None: continue
        fx, fy = (field.at(x, y) if field is not None else scene)
        xy.append((x, y)); r.append(math.hypot(float(fx) - v[0], float(fy) - v[1]))
    xy, r = np.array(xy), np.array(r)
    out = dict(n=len(r), med=float(np.median(r)), over2=float((r > 2).mean()))
    if tid == "timisoara":
        k = xy[:, 1] > 300
        out["north_med"] = float(np.median(r[k])); out["north_n"] = int(k.sum())
        # brief 55 strip reference (50 m strips, north shift only, median of three): all buildings with y > 300, not only those in trusted cells
        rows = [q for q in json.loads(Path("/Volumes/geana/NAS-devbox/3d-cities/work/step-55/strips_ns_50_all.json").read_text())[tid]["rows"] if not q["skip"] and q["trust"]]
        c = np.array([q["c"] for q in rows]); sv = np.array([q["dy"] for q in rows])
        sm = np.array([np.median(sv[max(0, i - 1):i + 2]) for i in range(len(sv))])
        a = np.array(cen)
        a = a[a[:, 1] > 300]
        fd = np.array([float(field.at(x, y)[1]) if field is not None else scene[1] for x, y in a])
        rr = np.abs(fd - np.interp(a[:, 1], c, sm))
        out["strip_med"], out["strip_over2"], out["strip_n"] = float(np.median(rr)), int((rr > 2).sum()), len(rr)
    return out


def holdout(ortho, grad, rings, e0, n0, field, scene):
    P = np.vstack([shapely.get_coordinates(shapely.line_interpolate_point(r, np.arange(0.0, r.length, 1.0))) for r in rings[1::2]])
    def score(dx, dy):
        c, r = ortho.to_px(P[:, 0] + e0 + dx, P[:, 1] + n0 + dy)
        return float(ndimage.map_coordinates(grad, [r - 0.5, c - 0.5], order=1, mode="nearest").mean())
    fx, fy = field.at(P[:, 0], P[:, 1]) if field is not None else scene
    return score(fx, fy) / score(*scene)


def prepare(tid, cache):
    cfg, rings, e0, n0 = load(tid)
    gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
    if gain:
        aerial.GRADE[tid] = gain
    ortho = aerial.Ortho(tid); grad = _gradient(ortho)
    fit = json.loads((BASE / tid / "manifest.json").read_text())["stats"]["aerial"]["fit"]
    scene = (fit["dx"], fit["dy"])
    cen = [(b["centroid"][0], -b["centroid"][1]) for b in json.loads((BASE / tid / "buildings.json").read_text())["buildings"].values() if b.get("kind") == "building"]
    return cfg, rings, e0, n0, ortho, grad, scene, cen


def cached(tid, cache, name, fn):
    p = Path(cache) / f"{tid}-{name}.pkl"
    if p.exists():
        return pickle.loads(p.read_bytes())
    v = fn(); p.write_bytes(pickle.dumps(v)); return v


if __name__ == "__main__":
    cache = sys.argv[1]
    # "aerial.fit_field" is whatever aerial.py holds on PYTHONPATH (run once with the code of main and once with the branch); the others
    # are the cached designs of brief 56 (assembly rules of `assemble`; block fits cached).
    DESIGNS = {
        "aerial.fit_field": None,
        "150_bil_nosup_L0": dict(block=150, rng=10.0, lam=0.0, kw=dict(min_pts=400, fill="side")),
        "L.02_bil_sup2_m400": dict(block=150, rng=10.0, lam=0.02, kw=dict(min_pts=400, support=2.0, fill="side")),
        "L.02_jump_sup2_m400": dict(block=150, rng=10.0, lam=0.02, kw=dict(min_pts=400, jump=3.0, support=2.0, fill="side")),
        "L.02_bil_sup2n2_m400": dict(block=150, rng=10.0, lam=0.02, kw=dict(min_pts=400, support=2.0, support_n=2, fill="side")),
        "L.02_bil_sup2n3_m400": dict(block=150, rng=10.0, lam=0.02, kw=dict(min_pts=400, support=2.0, support_n=3, fill="side")),
        "L.01_bil_sup2_m400": dict(block=150, rng=10.0, lam=0.01, kw=dict(min_pts=400, support=2.0, fill="side")),
        "L.03_bil_sup2_m400": dict(block=150, rng=10.0, lam=0.03, kw=dict(min_pts=400, support=2.0, fill="side")),
    }
    if len(sys.argv) > 1 and sys.argv[-1] == "--main":
        DESIGNS = {"aerial.fit_field": None}; sys.argv.pop()
    for tid in sys.argv[2:]:
        cfg, rings, e0, n0, ortho, grad, scene, cen = prepare(tid, cache)
        for name, d in DESIGNS.items():
            if d is None:
                f = aerial.fit_field(ortho, rings, e0, n0, scene)
                ho = aerial.fit_field(ortho, rings[0::2], e0, n0, scene)
                own = ""
            else:
                raw = cached(tid, cache, f"b{d['block']}r{int(d['rng'])}{'t' if d.get('two') else ''}{'L%g' % d['lam'] if d.get('lam') else ''}", lambda: block_fits(ortho, rings, e0, n0, d["block"], d["rng"], grad, d.get("two", False), scene, d.get("lam", 0.0)))
                rawh = cached(tid, cache, f"b{d['block']}r{int(d['rng'])}{'t' if d.get('two') else ''}{'L%g' % d['lam'] if d.get('lam') else ''}h", lambda: block_fits(ortho, rings[0::2], e0, n0, d["block"], d["rng"], grad, d.get("two", False), scene, d.get("lam", 0.0)))
                f, o, tot = assemble(raw, scene, rng=d["rng"], **d["kw"])
                ho = assemble(rawh, scene, rng=d["rng"], **{**d["kw"], "min_pts": d["kw"]["min_pts"] // 2})[0]
                own = "own %d/%d" % (o, tot)
            s = score_field(tid, f, scene, cen, cfg['size_m'] / 2)
            print("%-11s %-17s n=%4d med %.2f over2 %.3f %s holdout %.4f %s" % (
                tid, name, s["n"], s["med"], s["over2"], ("north_med %.2f (%d) strips: med %.2f over2 %d/%d" % (s["north_med"], s["north_n"], s["strip_med"], s["strip_over2"], s["strip_n"])) if "north_med" in s else "",
                holdout(ortho, grad, rings, e0, n0, ho, scene), own), flush=True)
