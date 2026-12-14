"""Brief 21, task 2 (part 2): three-way comparison of building heights, plots and JSON.

Sources: ours (release height_m, mostly EUBUCCO), EUBUCCO raw (one-to-one match), 3D-GloBFP (2020 machine estimate),
Urban Atlas Building Block Height 2021 (10 m raster, unvalidated). Differences are "second minus first".
Outputs: docs/evidence/height-three-way.json, plots in work/evidence-21/plots/.
"""
import json
import pickle
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
from he21_common import EVID, TOWNS, WORK, summ

AREA_CLASSES = [(0, 100), (100, 200), (200, 400), (400, 800), (800, 1e9)]
H_CLASSES = [(0, 6), (6, 9), (9, 12), (12, 16), (16, 1e9)]


def rho(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 8:
        return None
    return round(float(spearmanr(a, b).statistic), 3)


def col(rows, k):
    return np.array([r[k] for r in rows], float)


def pair(rows, a, b):
    sel = [r for r in rows if r.get(a) is not None and r.get(b) is not None]
    if not sel:
        return {"n": 0}
    x, y, ar = col(sel, a), col(sel, b), col(sel, "area")
    d = summ(y - x)
    d.update(rho_ab=rho(x, y), rho_a_area=rho(x, ar), rho_b_area=rho(y, ar), median_a=round(float(np.median(x)), 2),
             median_b=round(float(np.median(y)), 2))
    return d


def classes(rows, a, b, key, classes_):
    out = {}
    for lo, hi in classes_:
        sel = [r for r in rows if r.get(a) is not None and r.get(b) is not None and lo <= r[key] < hi]
        if len(sel) >= 10:
            out[f"{lo}-{int(hi) if hi < 1e8 else 'inf'}"] = summ(col(sel, b) - col(sel, a))
    return out


def main():
    res = {"definition": "difference = second minus first; glo = one-to-one IoU>=0.5 unless stated; ua = median of pixels, "
                         "area >= 120 m2, >= 3 pixels with >= 50 % cover", "towns": {}}
    for town in TOWNS:
        T = pickle.load(open(WORK / "out" / f"{town}-table.pkl", "rb"))
        for r in T:
            r["rel"] = r.get("rel_h")
            r["glo_h_n"] = r["glo_h"]
        eub_est = [r for r in T if r["eub_src"] == "estimated"]
        scene = [r for r in T if "fid" in r and r.get("kind") != "landmark"]
        t = {"n_window_ways": len(T), "n_eubucco_match": sum(r["eub_h"] is not None for r in T),
             "n_eub_estimated": len(eub_est), "n_glo_iou50": sum(r["glo_h"] is not None for r in T),
             "n_glo_iou65": sum(r["glo_h65"] is not None for r in T), "n_glo_ratio_rule": sum(r["glo_h_ratio"] is not None for r in T),
             "n_ua": sum(r["ua_med"] is not None for r in T), "n_scene": len(scene)}
        # A. scene buildings: our height_m against the two other sources, all methods and by method
        A = {"all_methods": {"ours_vs_glo": pair(scene, "rel_h", "glo_h"), "ours_vs_ua": pair(scene, "rel_h", "ua_med"),
                              "glo_vs_ua": pair(scene, "glo_h", "ua_med")}}
        tri = [r for r in scene if r["glo_h"] is not None and r["ua_med"] is not None]
        A["three_way_same_buildings"] = {"n": len(tri), "ours_vs_glo": pair(tri, "rel_h", "glo_h"),
                                          "ours_vs_ua": pair(tri, "rel_h", "ua_med"), "glo_vs_ua": pair(tri, "glo_h", "ua_med")}
        A["by_method"] = {}
        for m in sorted({r["rel_method"] for r in scene}):
            sub = [r for r in scene if r["rel_method"] == m]
            A["by_method"][m] = {"n_scene": len(sub), "ours_vs_glo": pair(sub, "rel_h", "glo_h"), "ours_vs_ua": pair(sub, "rel_h", "ua_med")}
        t["scene"] = A
        # B. window, EUBUCCO estimated rows (the model output), raw height
        B = {"eub_vs_glo": pair(eub_est, "eub_h", "glo_h"), "eub_vs_ua": pair(eub_est, "eub_h", "ua_med"),
             "glo_vs_ua": pair(eub_est, "glo_h", "ua_med"),
             "eub_vs_glo_iou65": pair(eub_est, "eub_h", "glo_h65"), "eub_vs_glo_ratio_rule": pair(eub_est, "eub_h", "glo_h_ratio"),
             "eub_vs_glo_by_area": classes(eub_est, "eub_h", "glo_h", "area", AREA_CLASSES),
             "eub_vs_glo_by_eub_height": classes(eub_est, "eub_h", "glo_h", "eub_h", H_CLASSES),
             "eub_vs_ua_by_area": classes(eub_est, "eub_h", "ua_med", "area", AREA_CLASSES),
             "eub_vs_ua_by_eub_height": classes(eub_est, "eub_h", "ua_med", "eub_h", H_CLASSES)}
        tri = [r for r in eub_est if r["glo_h"] is not None and r["ua_med"] is not None]
        B["three_way_same_buildings"] = {"n": len(tri), "eub_vs_glo": pair(tri, "eub_h", "glo_h"),
                                         "eub_vs_ua": pair(tri, "eub_h", "ua_med"), "glo_vs_ua": pair(tri, "glo_h", "ua_med")}
        t["window_eubucco_estimated"] = B
        # C. floors: glo against floors x 3 (and EUBUCCO on the same buildings)
        F = [r for r in eub_est if r["levels"] is not None and 1 <= r["levels"] <= 40]
        for r in F:
            r["fl3"] = r["levels"] * 3.0
        C = {"n_floor_sample": len(F)}
        for key in ("glo_h", "glo_h_ratio"):
            sel = [r for r in F if r[key] is not None]
            if sel:
                C[key] = {"n": len(sel), "glo_minus_floors3": summ(col(sel, key) - col(sel, "fl3")),
                          "eub_minus_floors3_same": summ(col(sel, "eub_h") - col(sel, "fl3")),
                          "rho_glo_levels": rho(col(sel, key), col(sel, "levels")), "rho_eub_levels": rho(col(sel, "eub_h"), col(sel, "levels")),
                          "rho_glo_area": rho(col(sel, key), col(sel, "area")), "rho_eub_area": rho(col(sel, "eub_h"), col(sel, "area")),
                          "rho_residuals_eub_glo": rho(col(sel, "eub_h") - col(sel, "fl3"), col(sel, key) - col(sel, "fl3"))}
                C[key]["by_levels"] = {}
                for lv in sorted({int(r["levels"]) for r in sel}):
                    s2 = [r for r in sel if int(r["levels"]) == lv]
                    if len(s2) >= 8:
                        C[key]["by_levels"][str(lv)] = {"n": len(s2), "glo_median": round(float(np.median(col(s2, key))), 2),
                                                        "eub_median": round(float(np.median(col(s2, "eub_h"))), 2),
                                                        "glo_minus_f3_median": round(float(np.median(col(s2, key) - col(s2, "fl3"))), 2),
                                                        "eub_minus_f3_median": round(float(np.median(col(s2, "eub_h") - col(s2, "fl3"))), 2)}
        ua = [r for r in F if r["ua_med"] is not None]
        if ua:
            C["ua"] = {"n": len(ua), "ua_minus_floors3": summ(col(ua, "ua_med") - col(ua, "fl3")),
                       "eub_minus_floors3_same": summ(col(ua, "eub_h") - col(ua, "fl3"))}
        t["floors_three_sources"] = C
        res["towns"][town] = t
        plots(town, T, eub_est, F)
        print(town, json.dumps({k: (B[k].get("n"), B[k].get("median"), B[k].get("median_abs"), B[k].get("p90_abs"), B[k].get("rho_ab")) for k in ("eub_vs_glo", "eub_vs_ua", "glo_vs_ua")}))
    (EVID / "height-three-way.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float))


def binned(ax, x, y, color, label, bins):
    xs, ms, lo, hi = [], [], [], []
    for a, b in zip(bins[:-1], bins[1:]):
        s = (x >= a) & (x < b)
        if s.sum() >= 15:
            xs.append(np.sqrt(a * b)); ms.append(np.median(y[s])); lo.append(np.percentile(y[s], 25)); hi.append(np.percentile(y[s], 75))
    ax.plot(xs, ms, "-o", color=color, label=label, ms=3)
    ax.fill_between(xs, lo, hi, color=color, alpha=0.15)


def plots(town, T, eub_est, F):
    P = WORK / "plots"
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.2))
    for ax, (a, b, na, nb) in zip(axs, [("eub_h", "glo_h", "EUBUCCO", "3D-GloBFP"), ("eub_h", "ua_med", "EUBUCCO", "Urban Atlas 2021"),
                                         ("glo_h", "ua_med", "3D-GloBFP", "Urban Atlas 2021")]):
        sel = [r for r in eub_est if r[a] is not None and r[b] is not None]
        if not sel:
            ax.set_title(f"{na} vs {nb}: no data"); continue
        x, y = col(sel, a), col(sel, b)
        ax.hexbin(x, y, gridsize=40, extent=(0, 40, 0, 40), mincnt=1, cmap="viridis", bins="log")
        ax.plot([0, 40], [0, 40], "r--", lw=1)
        ax.set_xlabel(f"{na} height (m)"); ax.set_ylabel(f"{nb} height (m)")
        ax.set_title(f"n={len(sel)}  median diff {np.median(y - x):+.1f} m  rho {rho(x, y)}", fontsize=9)
    fig.suptitle(f"{town}: height sources on EUBUCCO-estimated buildings (hexbin, log count; red = equal)")
    fig.tight_layout(); fig.savefig(P / f"three-way-{town}.png", dpi=110); plt.close(fig)
    # height against footprint area, per source
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    bins = np.array([40, 70, 100, 150, 220, 330, 500, 800, 1300, 2500, 6000])
    for key, lab, c in [("eub_h", "EUBUCCO", "#d95f02"), ("glo_h", "3D-GloBFP", "#1b9e77"), ("ua_med", "Urban Atlas", "#7570b3")]:
        s = [r for r in eub_est if r[key] is not None]
        if len(s) > 50:
            binned(ax, col(s, "area"), col(s, key), c, f"{lab} (n={len(s)})", bins)
    s = [r for r in F]
    if len(s) > 50:
        binned(ax, col(s, "area"), col(s, "fl3"), "#444", f"OSM floors x 3 m (n={len(s)})", bins)
    ax.set_xscale("log"); ax.set_xlabel("footprint area (m2)"); ax.set_ylabel("median height (m), band = quartiles")
    ax.set_title(f"{town}: height by footprint area"); ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(P / f"height-vs-area-{town}.png", dpi=110); plt.close(fig)
    # floors
    Fe = [r for r in F if r["levels"] <= 12]
    if len(Fe) > 30:
        fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
        lv = sorted({int(r["levels"]) for r in Fe})
        for ax, key, nm in [(axs[0], "eub_h", "EUBUCCO"), (axs[1], "glo_h_ratio", "3D-GloBFP (footprint-compatible polygon)")]:
            data = [[r[key] for r in Fe if int(r["levels"]) == l and r[key] is not None] for l in lv]
            keep = [i for i, d in enumerate(data) if len(d) >= 5]
            ax.boxplot([data[i] for i in keep], positions=[lv[i] for i in keep], widths=0.6, showfliers=False)
            ax.plot([0, 13], [0, 39], "r--", lw=1, label="3 m per level")
            ax.plot([0, 13], [3, 42], "r:", lw=1, label="3 m per level + 3 m roof")
            ax.set_xlim(0, 13); ax.set_ylim(0, 45); ax.set_xlabel("OSM building:levels"); ax.set_title(f"{town}: {nm}", fontsize=9)
        axs[0].set_ylabel("height (m)"); axs[0].legend(fontsize=8); fig.tight_layout()
        fig.savefig(P / f"floors-{town}.png", dpi=110); plt.close(fig)


if __name__ == "__main__":
    main()
