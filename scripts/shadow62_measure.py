"""Brief 62 tasks 2-3: shadow length of each building on open ground, from the luminance profile along the shadow direction.
For every outline edge that faces away from the sun, rays start at the wall foot and run along the shadow direction. On each ray the shadow edge is the
largest luminance step (dark to light). S_meas = distance from the wall foot to that edge. S_model(eps) = the same distance in the scene surface
(roof model of the release GLB) for a sun elevation eps. Output: one pickle with per-building values.
Usage (in pipeline/): python ../scripts/shadow62_measure.py town az_sun_deg [cell]"""
import sys, json, pickle
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shadow62_common import *
from shadow62_glb import build_dsm
from scipy import ndimage
from shapely.geometry.polygon import orient

DS = 0.25                       # step along the ray, m
S_BACK = 30.0                   # how far behind the wall foot the scene surface is sampled, m
S_MAX = 45.0
MIN_EDGE = 4.0
COS_MIN = 0.5                   # wall normal within 60 degrees of the shadow direction
EL_GRID = np.arange(15.0, 75.1, 1.0)
CONTRAST_MIN = 18.0             # grey levels (0..255) between shadow and lit ground
SLOPE_MAX = 0.04                # terrain slope along the ray (30 m terrain model, smoothed)


def dsm_cached(T, cell=1.0):
    f = OUT / f"dsm-{T.tid}-{cell}.npz"
    half = T.cfg["size_m"] / 2 + T.cfg["buffer_m"]
    if f.exists():
        z = np.load(f)
        return z["S"], z["T"], z["F"], tuple(z["b"])
    b = (-half, -half, half, half)
    S, Tm, Fm = build_dsm(T.tid, b, cell)
    np.savez_compressed(f, S=S.astype(np.float32), T=Tm.astype(np.float32), F=Fm, b=np.array(b))
    return S, Tm, Fm, b


def grid_sample(A, b, cell, x, y):
    c = (np.asarray(x) - b[0]) / cell - 0.5
    r = (b[3] - np.asarray(y)) / cell - 0.5
    return ndimage.map_coordinates(A, [r, c], order=1, mode="nearest")


def first_step(g, s, lo, hi):
    """Largest dark-to-light step of the profile g (on s) with the edge between lo and hi (m). Return (edge, contrast, dark mean) or None."""
    best = None
    for e in np.arange(lo, hi + 1e-9, DS):
        a = (s >= e - 3.0) & (s < e - 0.75); bb = (s > e + 0.75) & (s <= e + 3.0)
        if a.sum() < 4 or bb.sum() < 4:
            continue
        c = g[bb].mean() - g[a].mean()
        if best is None or c > best[1]:
            best = (e, c)
    if best is None:
        return None
    e, c = best
    a = (s >= e - 3.0) & (s < e - 0.75); bb = (s > e + 0.75) & (s <= e + 3.0)
    lo_v, hi_v = g[a].mean(), g[bb].mean()
    half = 0.5 * (lo_v + hi_v)
    m = (s >= e - 2.0) & (s <= e + 2.0)
    ss, gg = s[m], g[m]
    above = np.where(gg >= half)[0]
    if len(above) == 0 or above[0] == 0:
        return None
    i = above[0]
    s_edge = ss[i - 1] + (half - gg[i - 1]) / max(gg[i] - gg[i - 1], 1e-6) * (ss[i] - ss[i - 1])
    return s_edge, c, lo_v


def model_S(dsm_ray, z_g, s, eps_grid):
    """Shadow length of the scene surface along one ray, for each elevation. dsm_ray, z_g: absolute metres on s (from -S_BACK). nan when the
    shadow is still running at the end of the free distance."""
    out = np.full(len(eps_grid), np.nan)
    pos = s >= 0.5
    for k, e in enumerate(eps_grid):
        tn = np.tan(np.radians(e))
        top = np.maximum.accumulate(dsm_ray + s * tn)
        shaded = top > (z_g + s * tn) + 0.05
        ok = np.where(pos & ~shaded)[0]
        if len(ok):
            out[k] = s[ok[0]]
    return out


def main(tid, az, cell=1.0):
    az, cell = float(az), float(cell)
    T = Town(tid)
    items = load_items(tid)
    matched = match_records(T, items)
    S_, Tm, Fm, b = dsm_cached(T, cell)
    d = -sun_dir(az)                                   # shadow direction (east, north)
    g = ndimage.gaussian_filter(T.gray, 0.7)
    rgb = T.o.rgb.astype(np.float32)
    exg = 2 * rgb[..., 1] - rgb[..., 0] - rgb[..., 2]
    exg = ndimage.maximum_filter(exg, size=5)           # a green pixel near the ray blocks it
    height_above = S_ - Tm
    # smoothed terrain for slope
    Ts = ndimage.gaussian_filter(Tm, 5.0)
    s_all = np.arange(-S_BACK, S_MAX + 1e-9, DS)
    s_pos = np.arange(0.5, S_MAX + 1e-9, DS)
    recs = []
    for it, fid, rec, dist in matched:
        poly = orient(it["poly"].convex_hull if False else it["poly"], 1.0) if it["poly"].geom_type == "Polygon" else None
        if poly is None or poly.area < 12:
            continue
        sx, sy = T.shift_at(*poly.representative_point().coords[0])
        c = np.asarray(poly.exterior.coords)
        segs = []
        for p, q in zip(c[:-1], c[1:]):
            e = q - p; L = float(np.hypot(*e))
            if L < MIN_EDGE:
                continue
            n = np.array([e[1], -e[0]]) / L                  # outward normal (CCW ring)
            if float(n @ d) < COS_MIN:
                continue
            ts = np.arange(1.0, L - 1.0 + 1e-9, 1.0)
            if len(ts) < 4:
                continue
            P = p[None] + ts[:, None] * (e / L)[None]
            S_meas, S_mod, kept, why = [], [], 0, {"obstacle": 0, "slope": 0, "nostep": 0, "weak": 0}
            for P0 in P:
                xs = P0[0] + d[0] * s_all; ys = P0[1] + d[1] * s_all
                hz = grid_sample(height_above, b, cell, xs, ys)
                posm = s_all >= 1.2
                obst = np.where(posm & (hz > 2.0))[0]
                zg = grid_sample(Ts, b, cell, xs, ys)
                gr = ndimage.map_coordinates(exg, [(T.px(xs + sx, ys + sy)[1] - 0.5), (T.px(xs + sx, ys + sy)[0] - 0.5)], order=0, mode="nearest")
                green = np.where(posm & (gr > 14))[0]
                stops = [i for i in (obst[0] if len(obst) else None, green[0] if len(green) else None) if i is not None]
                F = s_all[min(stops)] if stops else S_MAX
                if F < 5.0:
                    why["obstacle"] += 1; continue
                i0, i1 = np.searchsorted(s_all, 0.0), np.searchsorted(s_all, min(F, S_MAX))
                slope = (zg[np.searchsorted(s_all, 20.0)] - zg[i0]) / 20.0
                if abs(slope) > SLOPE_MAX:
                    why["slope"] += 1; continue
                gg = ndimage.map_coordinates(g, [(T.px(xs[i0:i1] + sx, ys[i0:i1] + sy)[1] - 0.5), (T.px(xs[i0:i1] + sx, ys[i0:i1] + sy)[0] - 0.5)], order=1, mode="nearest")
                ss = s_all[i0:i1]
                r = first_step(gg, ss, 1.5, F - 2.0)
                if r is None:
                    why["nostep"] += 1; continue
                se, con, dark = r
                if con < CONTRAST_MIN or dark > 0.85 * (dark + con):
                    why["weak"] += 1; continue
                S_meas.append(se)
                dsm_ray = grid_sample(S_, b, cell, xs, ys)
                S_mod.append(model_S(dsm_ray, zg, s_all, EL_GRID) if F > 0 else None)
                kept += 1
            if kept >= 4:
                m = float(np.median(S_meas)); mad = float(np.median(np.abs(np.array(S_meas) - m)))
                if mad <= 1.2:
                    segs.append({"len": L, "n": kept, "S": m, "mad": mad, "Smod": np.nanmedian(np.array(S_mod), axis=0), "slope": float(slope),
                                 "normal_cos": float(n @ d), "mid": ((p + q) / 2).tolist()})
        if segs:
            recs.append({"fid": fid, "osm": it["osm"], "rec": rec, "area": poly.area, "segs": segs})
    pickle.dump({"town": tid, "az": az, "el_grid": EL_GRID, "recs": recs}, open(OUT / f"meas-{tid}-{int(az)}.pkl", "wb"))
    print(tid, "az", az, "buildings with a shadow measure:", len(recs), "of", len(matched), "segments:", sum(len(r["segs"]) for r in recs))


if __name__ == "__main__":
    main(*sys.argv[1:])
