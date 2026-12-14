"""Brief 21, task 4: test a correction of EUBUCCO heights against OSM floor counts, cross-checked with 3D-GloBFP.

Target for a floor-count building: T = levels * 3.0 + 1.5 m (mid roof allowance; the roof shape is unknown for most rows).
Rule tested: h_new = a + b * h_eubucco (Theil-Sen line, robust). Fit on two towns, test on the third (leave one town out).
Second source: does 3D-GloBFP also read higher than EUBUCCO for tall EUBUCCO values and lower for the low ones?
Nothing is applied. Output: docs/evidence/height-bias-rule.json, plot work/evidence-21/plots/rule.png.
"""
import json
import pickle
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import theilslopes

sys.path.insert(0, str(Path(__file__).resolve().parent))
from he21_common import EVID, WORK, summ

TOWNS3 = ["brasov", "sibiu", "oradea"]
A = 1.5


def rows(town):
    T = pickle.load(open(WORK / "out" / f"{town}-table.pkl", "rb"))
    return [r for r in T if r["eub_src"] == "estimated" and r["levels"] is not None and 1 <= r["levels"] <= 40]


def fit(R):
    x = np.array([r["eub_h"] for r in R]); y = np.array([r["levels"] * 3.0 + A for r in R])
    s, i, lo, hi = theilslopes(y, x)
    return float(i), float(s)


def main():
    D = {t: rows(t) for t in TOWNS3}
    res = {"target": f"levels x 3.0 + {A} m", "per_town_fit": {}, "leave_one_town_out": {}, "glo_agreement": {}}
    for t, R in D.items():
        a, b = fit(R)
        res["per_town_fit"][t] = {"n": len(R), "a": round(a, 2), "b": round(b, 3)}
    for test in TOWNS3:
        train = [r for t in TOWNS3 if t != test for r in D[t]]
        a, b = fit(train)
        R = D[test]
        raw = np.array([r["eub_h"] - (r["levels"] * 3 + A) for r in R])
        new = np.array([a + b * r["eub_h"] - (r["levels"] * 3 + A) for r in R])
        lv = np.array([r["levels"] for r in R])
        res["leave_one_town_out"][test] = {"fit_on": [t for t in TOWNS3 if t != test], "a": round(a, 2), "b": round(b, 3),
                                           "raw_error": summ(raw), "corrected_error": summ(new),
                                           "by_levels_raw_median": {k: round(float(np.median(raw[(lv >= lo) & (lv <= hi)])), 2) for k, (lo, hi) in {"1-2": (1, 2), "3-5": (3, 5), "6-8": (6, 8), "9+": (9, 99)}.items() if ((lv >= lo) & (lv <= hi)).sum() >= 5},
                                           "by_levels_corrected_median": {k: round(float(np.median(new[(lv >= lo) & (lv <= hi)])), 2) for k, (lo, hi) in {"1-2": (1, 2), "3-5": (3, 5), "6-8": (6, 8), "9+": (9, 99)}.items() if ((lv >= lo) & (lv <= hi)).sum() >= 5}}
    allr = [r for t in TOWNS3 for r in D[t]]
    a, b = fit(allr)
    res["all_three_fit"] = {"n": len(allr), "a": round(a, 2), "b": round(b, 3)}
    # does the error depend on area once EUBUCCO height is known? partial check: residual after the rule vs log area
    resid = np.array([a + b * r["eub_h"] - (r["levels"] * 3 + A) for r in allr])
    la = np.log([r["area"] for r in allr])
    from scipy.stats import spearmanr
    res["corrected_residual_vs_log_area_spearman"] = round(float(spearmanr(resid, la).statistic), 3)
    # second source: GloBFP minus EUBUCCO by EUBUCCO height class, window-wide (all matched EUBUCCO-estimated rows)
    for t in TOWNS3 + ["sighisoara"]:
        T = pickle.load(open(WORK / "out" / f"{t}-table.pkl", "rb"))
        S = [r for r in T if r["eub_src"] == "estimated" and r["glo_h_ratio"] is not None]
        x = np.array([r["eub_h"] for r in S]); y = np.array([r["glo_h_ratio"] for r in S])
        s, i, _, _ = theilslopes(y, x)
        cls = {}
        for k, (lo, hi) in {"<9": (0, 9), "9-14": (9, 14), "14-20": (14, 20), ">=20": (20, 999)}.items():
            m = (x >= lo) & (x < hi)
            if m.sum() >= 10:
                cls[k] = {"n": int(m.sum()), "glo_minus_eub_median": round(float(np.median(y[m] - x[m])), 2)}
        res["glo_agreement"][t] = {"n": len(S), "slope_glo_on_eub": round(float(s), 3), "intercept": round(float(i), 2), "by_eub_height": cls}
    (EVID / "height-bias-rule.json").write_text(json.dumps(res, indent=1, default=float))
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True)
    for ax, t in zip(axs, TOWNS3):
        R = D[t]; x = np.array([r["eub_h"] for r in R]); y = np.array([r["levels"] * 3 + A for r in R])
        ax.scatter(x + np.random.default_rng(1).uniform(-.2, .2, len(x)), y, s=5, alpha=0.25)
        xx = np.linspace(4, 40, 10); ax.plot(xx, xx, "r--", lw=1, label="equal"); ax.plot(xx, a + b * xx, "k-", lw=1.2, label=f"fit all: {a:.1f} + {b:.2f} h")
        ax.set_title(f"{t}: n={len(R)}"); ax.set_xlabel("EUBUCCO height (m)"); ax.legend(fontsize=8)
    axs[0].set_ylabel(f"OSM levels x 3 + {A} m")
    fig.tight_layout(); fig.savefig(WORK / "plots" / "rule.png", dpi=110)
    for k in ("per_town_fit", "all_three_fit", "corrected_residual_vs_log_area_spearman"):
        print(k, res[k])
    for t, v in res["leave_one_town_out"].items():
        print(t, v["a"], v["b"], "raw", v["raw_error"]["median"], v["raw_error"]["median_abs"], v["raw_error"]["p90_abs"], "->", v["corrected_error"]["median"], v["corrected_error"]["median_abs"], v["corrected_error"]["p90_abs"], v["by_levels_raw_median"], v["by_levels_corrected_median"])
    print(json.dumps(res["glo_agreement"]))


if __name__ == "__main__":
    main()
