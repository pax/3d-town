#!/usr/bin/env python3
"""Brief 19, task B: compare the heights of a release with the Urban Atlas Building Block Height 2021 raster.

Run with the pipeline's Python (do not use `uv run`: it re-installs the project into the shared venv):

  PY=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline/bin/python
  $PY -I scripts/check_urban_atlas.py --work /Volumes/geana/NAS-devbox/3d-cities/work/checks-19

Reads (never writes) a copy of each release (rel/<town>/{manifest,buildings}.json), the unzipped rasters (ua/),
the OSM crop of the pinned PBF that the pipeline used (the pipeline's own read_osm). Writes
docs/evidence/urban-atlas-check.json, plots/ua-<town>*.png and out/ua-<town>.csv in the work folder.

Method (see docs/briefs/reports/19-height-checks.md):
- The raster value is an integer height in metres: a normalised DSM (DSM - DTM) clipped to Urban Atlas building
  blocks, 10 m pixels, nodata 65535.
- A pixel belongs to a building when at least COVER (0.5) of the pixel area lies inside the footprint (EPSG:3035).
- A building enters the comparison with at least 3 such valid pixels.
- The raster height of a building is the MEDIAN of its pixels (justification: --stat-test in the report).
"""
import argparse
import csv
import json
import hashlib
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
import yaml
from pyproj import Transformer
from shapely import box

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "pipeline"))
from pipeline.features import read_osm, split_features, to_local_transformer, repair  # noqa: E402

COVER = 0.5
MIN_PIX = 3
NODATA = 65535
SIZE_CLASSES = [(0, 100), (100, 200), (200, 400), (400, 800), (800, 1e9)]
RASTERS = {"brasov": "RO504L1", "sibiu": "RO009L1", "oradea": "RO006L1"}
CROP_DIR = Path("/Volumes/geana/NAS-devbox/3d-cities/work")
PBF_SHA8 = "09719ad0"


def crop_path(town, cfg):
    lon0, lat0 = cfg["centre"]["lon"], cfg["centre"]["lat"]
    half_ctx = cfg["size_m"] / 2 + cfg.get("buffer_m", 0)
    fwd, e0, n0 = to_local_transformer(lon0, lat0)
    back = Transformer.from_crs(3844, 4326, always_xy=True)
    m = half_ctx + 60
    corners = [back.transform(e0 + sx * m, n0 + sy * m) for sx in (-1, 1) for sy in (-1, 1)]
    bbox = (min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners))
    tag = hashlib.sha1(",".join(f"{v:.5f}" for v in bbox).encode()).hexdigest()[:6]
    return CROP_DIR / town / f"crop-{PBF_SHA8}-{tag}.osm", half_ctx


def load_footprints(town, work):
    """Return {osm ref: polygon in EPSG:3035} for the buildings of the release."""
    cfg = yaml.safe_load((REPO / "towns" / town / "town.yaml").read_text())
    crop, half_ctx = crop_path(town, cfg)
    raw = read_osm(crop, cfg["centre"]["lon"], cfg["centre"]["lat"])
    feats = split_features(raw, half_ctx, forest=bool(cfg.get("forest", False)))
    e0, n0 = raw["origin"]
    t = Transformer.from_crs(3844, 3035, always_xy=True)
    out = {}
    # an outline that carries only building:part tags is a building of the release too (the pipeline keeps orphan parts)
    for oid, tags, geom in feats["buildings"] + feats["parts"]:
        g = shapely.transform(geom, lambda c: np.column_stack(t.transform(c[:, 0] + e0, c[:, 1] + n0)))
        out[oid] = g
    return out, str(crop.name)


EUBUCCO_FILES = {"brasov": "/Volumes/geana/NAS-devbox/3d-cities/sources/RO12.parquet",
                 "sibiu": "/Volumes/geana/NAS-devbox/3d-cities/sources/RO12.parquet",
                 "oradea": "/Volumes/geana/NAS-devbox/3d-cities/sources/eubucco/RO11.parquet"}


def eubucco_for(town, foot, refs):
    """One-to-one EUBUCCO match (the pipeline's own rule: IoU >= 0.65, unique both ways) for the OSM refs.
    Return {ref: (height, iou)}. Used to compare EUBUCCO and the raster with a mapped height on the same buildings."""
    from pipeline.heights import load_eubucco, match_eubucco
    refs = [r for r in refs if r in foot]
    polys = [foot[r] for r in refs]
    allb = shapely.union_all(polys).bounds
    rows = load_eubucco(EUBUCCO_FILES[town], (allb[0] - 100, allb[1] - 100, allb[2] + 100, allb[3] + 100))
    m = match_eubucco(polys, rows)
    return {refs[i]: (r["height"], r["iou"]) for i, r in m.items()}


def pixel_stats(arr, tr, geom):
    """Pixel values with coverage >= COVER inside geom. Return dict or None."""
    minx, miny, maxx, maxy = geom.bounds
    c0 = int(np.floor((minx - tr.c) / 10.0))
    c1 = int(np.ceil((maxx - tr.c) / 10.0))
    r0 = int(np.floor((tr.f - maxy) / 10.0))
    r1 = int(np.ceil((tr.f - miny) / 10.0))
    c0, r0 = max(c0, 0), max(r0, 0)
    c1, r1 = min(c1, arr.shape[1]), min(r1, arr.shape[0])
    if c1 <= c0 or r1 <= r0:
        return None
    rr, cc = np.meshgrid(np.arange(r0, r1), np.arange(c0, c1), indexing="ij")
    rr, cc = rr.ravel(), cc.ravel()
    boxes = shapely.box(tr.c + cc * 10.0, tr.f - (rr + 1) * 10.0, tr.c + (cc + 1) * 10.0, tr.f - rr * 10.0)
    cov = shapely.area(shapely.intersection(boxes, geom)) / 100.0
    val = arr[rr, cc].astype(float)
    mostly = cov >= COVER
    valid = mostly & (val != NODATA)
    inner = (cov >= 0.9) & (val != NODATA)
    return {"n_mostly": int(mostly.sum()), "n_valid": int(valid.sum()), "n_inner": int(inner.sum()),
            "vals": val[valid], "inner_vals": val[inner], "cov_valid": cov[valid]}


def summarise(d):
    d = np.asarray(d, float)
    if len(d) == 0:
        return None
    return {"n": int(len(d)), "median": round(float(np.median(d)), 2), "mad": round(float(np.median(np.abs(d))), 2),
            "p90_abs": round(float(np.percentile(np.abs(d), 90)), 2), "mean": round(float(d.mean()), 2),
            "p10": round(float(np.percentile(d, 10)), 2), "p90": round(float(np.percentile(d, 90)), 2)}


def run_town(town, work, plots=True):
    rel = work / "rel" / town
    bj = json.loads((rel / "buildings.json").read_text())["buildings"]
    manifest_sha = hashlib.sha256((rel / "manifest.json").read_bytes()).hexdigest()
    bsha = hashlib.sha256((rel / "buildings.json").read_bytes()).hexdigest()
    foot, crop_name = load_footprints(town, work)
    tif = next((work / "ua" / RASTERS[town]).rglob("*.tif"))
    with rasterio.open(tif) as src:
        arr = src.read(1)
        tr = src.transform
    eub = eubucco_for(town, foot, [b["osm"] for b in bj.values() if b.get("osm")])
    rows, skipped = [], {"no_osm": 0, "no_footprint": 0, "landmark": 0, "no_pixels": 0, "few_pixels": 0}
    for fid, b in bj.items():
        if b["kind"] == "landmark" or b["height_method"] == "landmark_model":
            skipped["landmark"] += 1
            continue
        if not b.get("osm"):
            skipped["no_osm"] += 1
            continue
        g = foot.get(b["osm"])
        if g is None or g.is_empty:
            skipped["no_footprint"] += 1
            continue
        s = pixel_stats(arr, tr, g)
        if s is None or s["n_mostly"] == 0:
            skipped["no_pixels"] += 1
            continue
        if s["n_valid"] < MIN_PIX:
            skipped["few_pixels"] += 1
            continue
        v = s["vals"]
        rows.append({"fid": fid, "osm": b["osm"], "method": b["height_method"], "kind": b["kind"],
                     "roof": b.get("roof_shape"), "area": round(g.area, 1), "height_m": b["height_m"],
                     "eave_m": b.get("eave_m"), "n_pix": s["n_valid"], "n_inner": s["n_inner"],
                     "r_med": float(np.median(v)), "r_p75": float(np.percentile(v, 75)), "r_max": float(v.max()),
                     "r_mean": float(v.mean()), "r_min": float(v.min()),
                     "r_inner_med": float(np.median(s["inner_vals"])) if s["n_inner"] >= 3 else None,
                     "iou": (b.get("height_source") or {}).get("iou"),
                     "eub_h": eub[b["osm"]][0] if b["osm"] in eub else None})
    for r in rows:
        r["d"] = r["r_med"] - r["height_m"]
    res = {"town": town, "release_manifest_sha256": manifest_sha, "release_buildings_sha256": bsha, "crop": crop_name,
           "raster": tif.name, "n_release": len(bj), "skipped": skipped, "n_compared": len(rows)}

    def by(keyf, key_name):
        out = {}
        for k in sorted({keyf(r) for r in rows}, key=str):
            sel = [r for r in rows if keyf(r) == k]
            out[str(k)] = {"raster_minus_height": summarise([r["d"] for r in sel]),
                           "raster_median_of_raster": round(float(np.median([r["r_med"] for r in sel])), 2),
                           "median_height_m": round(float(np.median([r["height_m"] for r in sel])), 2)}
        return out
    res["by_method"] = by(lambda r: r["method"], "method")
    res["all"] = summarise([r["d"] for r in rows])

    def size_class(a):
        for lo, hi in SIZE_CLASSES:
            if lo <= a < hi:
                return f"{lo}-{int(hi) if hi < 1e8 else 'inf'}"
    res["by_size"] = by(lambda r: size_class(r["area"]), "size")
    res["by_method_size"] = {m: {k: v for k, v in by(lambda r: size_class(r["area"]), "size").items()} for m in []}
    ms = {}
    for m in sorted({r["method"] for r in rows}):
        sub = [r for r in rows if r["method"] == m]
        ms[m] = {}
        for lo, hi in SIZE_CLASSES:
            sel = [r["d"] for r in sub if lo <= r["area"] < hi]
            if sel:
                ms[m][f"{lo}-{int(hi) if hi < 1e8 else 'inf'}"] = summarise(sel)
    res["by_method_size"] = ms
    # statistic test: buildings with a mapped height (osm_height), the least circular reference we have
    ref = [r for r in rows if r["method"] == "osm_height"]
    res["stat_test_osm_height"] = {k: summarise([r[k] - r["height_m"] for r in ref])
                                   for k in ("r_med", "r_p75", "r_max", "r_mean")} if ref else None
    ref2 = [r for r in rows if r["method"] == "osm_height" and r["n_inner"] >= 3]
    res["stat_test_osm_height_inner3"] = {"r_inner_med": summarise([r["r_inner_med"] - r["height_m"] for r in ref2])} if ref2 else None
    # head to head against a mapped height (osm_height) and a floor count (osm_levels): EUBUCCO and raster on the same buildings.
    # EUBUCCO is matched again here for every building, so that it can be compared where the release used the tag.
    hh = {}
    for m in ("osm_height", "osm_levels"):
        allm = [(b, eub[b["osm"]][0]) for b in bj.values() if b["height_method"] == m and b.get("osm") in eub]
        sel = [r for r in rows if r["method"] == m and r["eub_h"] is not None]
        hh[m] = {"n_buildings": sum(1 for b in bj.values() if b["height_method"] == m),
                 "n_eubucco_matched": len(allm),
                 "eubucco_minus_release_height_all_sizes": summarise([e - b["height_m"] for b, e in allm]),
                 "eubucco_minus_release_eave_all_sizes": summarise([e - b["eave_m"] for b, e in allm if b.get("eave_m") is not None]),
                 "n_with_raster": len(sel),
                 "same_buildings_eubucco_minus_ref": summarise([r["eub_h"] - r["height_m"] for r in sel]),
                 "same_buildings_raster_minus_ref": summarise([r["r_med"] - r["height_m"] for r in sel]),
                 "same_buildings_raster_p75_minus_ref": summarise([r["r_p75"] - r["height_m"] for r in sel]),
                 "same_buildings_raster_max_minus_ref": summarise([r["r_max"] - r["height_m"] for r in sel]),
                 "same_buildings_raster_minus_eubucco": summarise([r["r_med"] - r["eub_h"] for r in sel])}
    res["head_to_head"] = hh
    # all non-default estimates: which statistic tracks EUBUCCO best (reports agreement, not truth)
    ref3 = [r for r in rows if r["method"] in ("eubucco_estimate", "osm_height", "osm_levels")]
    res["stat_test_all_known"] = {k: summarise([r[k] - r["height_m"] for r in ref3]) for k in ("r_med", "r_p75", "r_max", "r_mean")}
    # ridge versus eave: buildings with a clear roof (ridge - eave >= 2 m); the mean roof surface lies between the two
    pitched = [r for r in rows if r["eave_m"] is not None and r["height_m"] - r["eave_m"] >= 2.0 and r["method"] != "default"]
    res["ridge_eave"] = {"n": len(pitched),
                         "raster_minus_ridge": summarise([r["r_med"] - r["height_m"] for r in pitched]),
                         "raster_minus_eave": summarise([r["r_med"] - r["eave_m"] for r in pitched]),
                         "raster_minus_mid": summarise([r["r_med"] - (r["height_m"] + r["eave_m"]) / 2 for r in pitched]),
                         "by_method": {m: {"n": len([r for r in pitched if r["method"] == m]),
                                           "ridge": summarise([r["r_med"] - r["height_m"] for r in pitched if r["method"] == m]),
                                           "eave": summarise([r["r_med"] - r["eave_m"] for r in pitched if r["method"] == m]),
                                           "mid": summarise([r["r_med"] - (r["height_m"] + r["eave_m"]) / 2 for r in pitched if r["method"] == m])}
                                       for m in sorted({r["method"] for r in pitched})}}
    flat = [r for r in rows if r["eave_m"] is not None and abs(r["height_m"] - r["eave_m"]) < 0.3 and r["method"] != "default"]
    res["flat_roofs"] = {"n": len(flat), "raster_minus_height": summarise([r["r_med"] - r["height_m"] for r in flat])}
    # regression of raster on height for matched EUBUCCO buildings (used for the Oradea rule)
    eub = [r for r in rows if r["method"] == "eubucco_estimate"]
    if len(eub) >= 20:
        x = np.array([r["r_med"] for r in eub]); y = np.array([r["height_m"] for r in eub])
        a, b0 = np.polyfit(x, y, 1)
        res["eub_vs_raster_fit"] = {"n": len(eub), "slope": round(float(a), 3), "intercept": round(float(b0), 3),
                                    "corr": round(float(np.corrcoef(x, y)[0, 1]), 3)}
    # rank correlation per method
    res["spearman"] = {}
    from scipy.stats import spearmanr
    for m in sorted({r["method"] for r in rows}):
        sel = [r for r in rows if r["method"] == m]
        if len(sel) >= 10 and len({r["height_m"] for r in sel}) > 1:
            res["spearman"][m] = {"n": len(sel), "rho": round(float(spearmanr([r["r_med"] for r in sel], [r["height_m"] for r in sel])[0]), 3)}
    res["default_rule_test"] = default_rule_test(bj, foot, rows)
    work_out = work / "out"
    work_out.mkdir(exist_ok=True)
    with open(work_out / f"ua-{town}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    if plots:
        make_plots(town, rows, work / "plots")
    return res, rows


def default_rule_test(bj, foot, rows):
    """Candidate rules for buildings without a height (Oradea default), tested on buildings that have a one-to-one
    EUBUCCO height (eubucco_estimate, eubucco_area). The error is the disagreement with EUBUCCO, which is itself
    an estimate. Leave-one-out; no rule sees the building it predicts."""
    ref = [(b["osm"], b["height_m"], foot[b["osm"]].area) for b in bj.values()
           if b["height_method"] in ("eubucco_estimate", "eubucco_area") and b.get("osm") in foot]
    if len(ref) < 20:
        return None
    y = np.array([r[1] for r in ref])
    la = np.log([r[2] for r in ref])

    def loo(predict):
        e = []
        for i in range(len(y)):
            m = np.ones(len(y), bool)
            m[i] = False
            e.append(predict(m, i) - y[i])
        return summarise(e)
    out = {"n_reference": len(ref), "reference_height_median": round(float(np.median(y)), 2),
           "constant_median": loo(lambda m, i: np.median(y[m])),
           "log_area_fit": loo(lambda m, i: np.polyval(np.polyfit(la[m], y[m], 1), la[i]))}
    a, b0 = np.polyfit(la, y, 1)
    out["log_area_fit_coef"] = {"slope_per_ln_m2": round(float(a), 3), "intercept": round(float(b0), 3)}
    # raster rules on the subset that has a raster height
    rr = {r["osm"]: r for r in rows}
    sub = [i for i, r in enumerate(ref) if r[0] in rr]
    if len(sub) >= 20:
        ys = y[sub]
        for stat in ("r_med", "r_p75", "r_max"):
            xs = np.array([rr[ref[i][0]][stat] for i in sub])
            e1, e2, e0, e3 = [], [], [], []
            las = la[sub]
            for k in range(len(sub)):
                m = np.ones(len(sub), bool)
                m[k] = False
                e0.append(np.median(ys[m]) - ys[k])
                e1.append(np.polyval(np.polyfit(xs[m], ys[m], 1), xs[k]) - ys[k])
                e2.append(np.median(ys[m] - xs[m]) + xs[k] - ys[k])
                A = np.column_stack([np.ones(m.sum()), las[m], xs[m]])
                coef = np.linalg.lstsq(A, ys[m], rcond=None)[0]
                e3.append(coef @ [1, las[k], xs[k]] - ys[k])
            out[f"raster_subset_{stat}"] = {"n": len(sub), "constant": summarise(e0), "linear_in_raster": summarise(e1),
                                            "offset_to_raster": summarise(e2), "log_area_plus_raster": summarise(e3)}
    # what the rules say for the default buildings
    d = [b for b in bj.values() if b["height_method"] == "default" and b.get("osm") in foot]
    if d:
        da = np.array([foot[b["osm"]].area for b in d])
        out["default_buildings"] = {"n": len(d), "current_heights": sorted({b["height_m"] for b in d}),
                                    "area_m2_median": round(float(np.median(da)), 1),
                                    "log_area_rule_height_median": round(float(np.median(np.polyval([a, b0], np.log(da)))), 2),
                                    "log_area_rule_height_p10_p90": [round(float(v), 1) for v in np.percentile(np.polyval([a, b0], np.log(da)), [10, 90])],
                                    "reference_area_m2_median": round(float(np.median(np.exp(la))), 1)}
    return out


def make_plots(town, rows, pdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pdir.mkdir(exist_ok=True)
    methods = sorted({r["method"] for r in rows})
    cols = {"eubucco_estimate": "#1f77b4", "default": "#d62728", "osm_height": "#2ca02c", "osm_levels": "#ff7f0e",
            "eubucco_area": "#9467bd", "override": "#8c564b"}
    fig, axs = plt.subplots(1, len(methods), figsize=(5 * len(methods), 5), squeeze=False)
    for ax, m in zip(axs[0], methods):
        sel = [r for r in rows if r["method"] == m]
        x = [r["height_m"] for r in sel]; y = [r["r_med"] for r in sel]
        ax.scatter(x, y, s=8, alpha=0.5, c=cols.get(m, "k"))
        lim = max(max(x), max(y)) + 2
        ax.plot([0, lim], [0, lim], "k--", lw=0.8)
        ax.set_xlim(0, lim); ax.set_ylim(0, lim)
        ax.set_xlabel("our height_m (ridge), m"); ax.set_ylabel("raster median of building pixels, m")
        d = np.array(y) - np.array(x)
        ax.set_title(f"{town} {m}: n={len(sel)}, median diff {np.median(d):+.1f} m")
        ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(pdir / f"ua-{town}-scatter.png", dpi=110)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/Volumes/geana/NAS-devbox/3d-cities/work/checks-19")
    ap.add_argument("--towns", default="brasov,sibiu,oradea")
    ap.add_argument("--out", default=str(REPO / "docs/evidence/urban-atlas-check.json"))
    a = ap.parse_args()
    work = Path(a.work)
    result = {"cover": COVER, "min_pixels": MIN_PIX, "size_classes_m2": SIZE_CLASSES[:-1] + [[800, None]], "towns": {}}
    for t in a.towns.split(","):
        res, rows = run_town(t, work)
        result["towns"][t] = res
        print(t, res["n_release"], "->", res["n_compared"], res["skipped"], file=sys.stderr)
    Path(a.out).write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
