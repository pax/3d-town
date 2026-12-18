"""Brief 62 tasks 3-4: from the measure pickles to the sheet, the group table and the contact sheet of the 30 largest disagreements.
Usage (in pipeline/): python ../scripts/shadow62_analyse.py   (sun fits are set in FITS below, from shadow62_azfit / shadow62_tip)"""
import sys, json, pickle, csv
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shadow62_common import *

# town: (azimuth deg, elevation deg, elevation uncertainty deg). Elevation from the shadow tip of a tall reference (Cluj, Brasov) or the window fit (Sibiu).
FITS = {"brasov": (97.0, 45.0, 5.0), "cluj": (116.0, 52.0, 3.0), "sibiu": (134.0, 70.0, 8.0)}
B_ERR = 1.5      # m, footprint position error along the shadow direction (shift field; a systematic term, assumed)
EDGE_ERR = 0.6   # m, shadow edge blur and pixel (assumed from the 0.5 m pixel and the profile smoothing)


def per_building(tid, el):
    d = pickle.load(open(OUT / f"meas-{tid}-{int(FITS[tid][0])}.pkl", "rb"))
    grid = d["el_grid"]
    rows = []
    for r in d["recs"]:
        ds, ss, sm, ws = [], [], [], []
        for s in r["segs"]:
            m = np.interp(el, grid, np.nan_to_num(s["Smod"], nan=np.nan)) if not np.isnan(s["Smod"]).any() else np.nan
            if np.isnan(m):
                continue
            ss.append(s["S"]); sm.append(m); ws.append(s["n"])
        if not ss:
            continue
        S, M = float(np.median(ss)), float(np.median(sm))
        tn = np.tan(np.radians(el))
        rec = r["rec"]
        rows.append(dict(fid=r["fid"], osm=r["osm"], method=rec["height_method"], eave=rec["eave_m"], total=rec["height_m"], S=S, Smod=M,
                         h_shadow=S * tn, h_cast_scene=M * tn, delta=(S - M) * tn, ratio=S / M if M > 0.5 else np.nan, nseg=len(ss),
                         spread=float(np.max(ss) - np.min(ss)) if len(ss) > 1 else np.nan, area=r["area"]))
    return rows


def err_budget(S, el, sig_el):
    tn, sec2 = np.tan(np.radians(el)), 1 / np.cos(np.radians(el)) ** 2
    return float(np.hypot(np.hypot(B_ERR, EDGE_ERR) * tn, S * sec2 * np.radians(sig_el)))


def main():
    out_rows, report = [], {}
    for tid, (az, el, sel) in FITS.items():
        rows = per_building(tid, el)
        for r in rows:
            r["err"] = err_budget(r["S"], el, sel)
            r["town"] = tid
            flags = []
            if r["nseg"] < 2: flags.append("one_wall")
            if r["spread"] == r["spread"] and r["spread"] > 2.0: flags.append("walls_disagree")
            if r["total"] > 20: flags.append("tall")
            r["flags"] = ";".join(flags)
        out_rows += rows
        g = {}
        for m in ("osm_height", "osm_levels", "eubucco_estimate", "default", "landmark_model"):
            R = [r for r in rows if r["method"] == m]
            if not R: continue
            row = {"n": len(R)}
            for lab, e in (("el", el), ("el-", el - sel), ("el+", el + sel)):
                rr = per_building(tid, e)
                dd = np.array([x["delta"] for x in rr if x["method"] == m]); 
                row[lab] = (round(float(np.median(dd)), 2), round(float(np.median(np.abs(dd - np.median(dd)))), 2), len(dd)) if len(dd) else None
            row["median_total"] = round(float(np.median([x["total"] for x in R])), 1)
            row["median_h_shadow"] = round(float(np.median([x["h_shadow"] for x in R])), 1)
            row["median_h_cast_scene"] = round(float(np.median([x["h_cast_scene"] for x in R])), 1)
            g[m] = row
        # split-half stability of the EUBUCCO group median (random halves of buildings; stability only, not accuracy)
        rng = np.random.default_rng(1)
        E = np.array([r["delta"] for r in rows if r["method"] == "eubucco_estimate"])
        halves = []
        for _ in range(200):
            p = rng.permutation(len(E)); halves.append(np.median(E[p[:len(E) // 2]]) - np.median(E[p[len(E) // 2:]]))
        # within-building: spread of the wall estimates (random error of one wall)
        sp = [r["spread"] for r in rows if r["nseg"] > 1 and r["spread"] == r["spread"]]
        report[tid] = {"az": az, "el": el, "sig_el": sel, "n_buildings": len(rows), "groups": g,
                       "eubucco_split_half_median_diff_sd": round(float(np.std(halves)), 2) if len(E) > 6 else None,
                       "wall_spread_median_m": round(float(np.median(sp)), 2) if sp else None, "n_multi_wall": len(sp),
                       "median_err_per_building": round(float(np.median([r["err"] for r in rows])), 2)}
    json.dump(report, open(OUT / "analysis.json", "w"), indent=1)
    cols = ["town", "fid", "osm", "method", "eave", "total", "h_shadow", "h_cast_scene", "delta", "err", "S", "Smod", "nseg", "flags"]
    root = Path(__file__).resolve().parent.parent
    with open(root / "docs/calibration/shadow-heights.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["town", "fid", "osm", "scene_height_method", "scene_eave_m", "scene_total_m", "shadow_height_m", "scene_cast_height_m", "shadow_minus_scene_m",
                    "expected_error_m", "shadow_len_m", "scene_shadow_len_m", "walls_used", "flags"])
        for r in out_rows:
            w.writerow([r["town"], r["fid"], r["osm"], r["method"], r["eave"], r["total"], round(r["h_shadow"], 1), round(r["h_cast_scene"], 1), round(r["delta"], 1),
                        round(r["err"], 1), round(r["S"], 1), round(r["Smod"], 1), r["nseg"], r["flags"]])
    pickle.dump(out_rows, open(OUT / "rows.pkl", "wb"))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
