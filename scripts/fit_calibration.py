#!/usr/bin/env python3
"""Fit a height correction from the filled Brasov floor-count sheet (docs/calibration/brasov-floor-counts.csv).

  python3 scripts/fit_calibration.py docs/calibration/brasov-floor-counts.csv [--json out.json]
  python3 scripts/fit_calibration.py --selftest

Needs numpy and scipy (the pipeline venv has both). It changes no file except --json. It applies nothing to a town.

Observed height of a building (the owner counts floors, this script converts):
  observed = floors_full * LEVEL_M + (GROUND_EXTRA_M if ground_floor_tall) + (ATTIC_ROOF_M if attic else ROOF_M)
Defaults: LEVEL_M 3.0 (the pipeline's value), GROUND_EXTRA_M 1.5, ROOF_M 1.5 (mean rise of a roof above the eave,
unknown roof shape), ATTIC_ROOF_M 3.0 (roof with a habitable attic). Change them with the options. The conversion is
an assumption: the report must state it. The error of the conversion is about 1 to 2 m for one building.
Candidates (h = our_height_m):  raw (no change), offset (h + median error), linear (a + b h, Theil-Sen).
Each candidate gets a leave-one-out median absolute error. A rule is advised only when n >= 20 and the best
candidate beats raw by at least 0.5 m of leave-one-out median error.
"""
import argparse
import csv
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr, theilslopes


def yes(v):
    return str(v).strip().lower() in ("yes", "y", "da", "true", "1")


def load(path, level_m, ground_m, roof_m, attic_roof_m):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                floors = float(str(r["floors_full"]).replace(",", "."))
            except ValueError:
                continue  # empty or not a number: the owner did not fill this row
            if not 0.5 <= floors <= 60:
                continue
            attic, tall = yes(r["attic_yes_no"]), yes(r["ground_floor_tall_yes_no"])
            rows.append({"fid": r["fid"], "h": float(r["our_height_m"]), "area": float(r["footprint_m2"]), "floors": floors,
                         "district": r.get("district", ""),
                         "obs": floors * level_m + (ground_m if tall else 0.0) + (attic_roof_m if attic else roof_m)})
    return rows


def stats(e):
    e = np.asarray(e, float)
    return {"n": int(len(e)), "median": round(float(np.median(e)), 2), "median_abs": round(float(np.median(np.abs(e))), 2),
            "p90_abs": round(float(np.percentile(np.abs(e), 90)), 2)}


def fit_linear(x, y):
    s, i, _, _ = theilslopes(y, x)
    return float(i), float(s)


def loo(x, y):
    """Leave-one-out median absolute error of raw, offset and linear candidates (prediction minus observation)."""
    n = len(x)
    out = {"raw": [], "offset": [], "linear": []}
    for k in range(n):
        m = np.arange(n) != k
        out["raw"].append(x[k] - y[k])
        out["offset"].append(x[k] + float(np.median(y[m] - x[m])) - y[k])
        a, b = fit_linear(x[m], y[m])
        out["linear"].append(a + b * x[k] - y[k])
    return {k: round(float(np.median(np.abs(v))), 2) for k, v in out.items()}


def run(rows, seed=1):
    x = np.array([r["h"] for r in rows]); y = np.array([r["obs"] for r in rows]); ar = np.array([r["area"] for r in rows])
    res = {"n_rows": len(rows), "our_minus_observed": stats(x - y) if len(rows) else None}
    if len(rows) < 8:
        res["advice"] = "Fewer than 8 filled rows. No fit."
        return res
    res["rank_corr"] = {"ours_vs_observed": round(float(spearmanr(x, y).statistic), 3),
                        "ours_vs_area": round(float(spearmanr(x, ar).statistic), 3),
                        "observed_vs_area": round(float(spearmanr(y, ar).statistic), 3)}
    res["by_our_height"] = {}
    for lo, hi in [(0, 9), (9, 12), (12, 15), (15, 99)]:
        s = (x >= lo) & (x < hi)
        if s.sum() >= 3:
            res["by_our_height"][f"{lo}-{hi}"] = stats(x[s] - y[s])
    res["by_area"] = {}
    for lo, hi in [(0, 150), (150, 300), (300, 600), (600, 1e9)]:
        s = (ar >= lo) & (ar < hi)
        if s.sum() >= 3:
            res["by_area"][f"{lo}-{int(hi) if hi < 1e8 else 'inf'}"] = stats(x[s] - y[s])
    res["by_district"] = {d: stats(x[[r["district"] == d for r in rows]] - y[[r["district"] == d for r in rows]])
                          for d in sorted({r["district"] for r in rows}) if sum(r["district"] == d for r in rows) >= 3}
    a, b = fit_linear(x, y)
    off = float(np.median(y - x))
    rng = np.random.default_rng(seed)
    bs = [fit_linear(x[i], y[i])[1] for i in (rng.integers(0, len(x), len(x)) for _ in range(300))]
    res["offset"] = {"add_m": round(off, 2)}
    res["linear"] = {"a": round(a, 2), "b": round(b, 3), "b_ci95": [round(float(np.percentile(bs, 2.5)), 3), round(float(np.percentile(bs, 97.5)), 3)]}
    res["loo_median_abs_error"] = loo(x, y)
    best = min(("offset", "linear"), key=lambda k: res["loo_median_abs_error"][k])
    gain = res["loo_median_abs_error"]["raw"] - res["loo_median_abs_error"][best]
    if len(rows) >= 20 and gain >= 0.5:
        res["advice"] = (f"Candidate rule: {best}. Leave-one-out median error {res['loo_median_abs_error'][best]} m against "
                         f"{res['loo_median_abs_error']['raw']} m now. Check the by_* tables before use. This is one town and {len(rows)} buildings.")
        res["best"] = best
    else:
        res["advice"] = (f"No rule advised: n={len(rows)} (need 20) or gain {gain:.2f} m (need 0.5 m).")
    return res


def selftest():
    """Synthetic sheet: floors follow 0.8 x height. The fit must find a slope near 0.8 and beat the raw error."""
    src = Path(__file__).resolve().parents[1] / "docs" / "calibration" / "brasov-floor-counts.csv"
    rng = np.random.default_rng(7)
    with open(src, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        h = float(r["our_height_m"])
        # truth: observed height 0.8 h; floors are whole numbers; roof 1.5 m, no attic, no tall ground floor
        r["floors_full"] = str(max(1, int(round((0.8 * h - 1.5) / 3.0 + rng.normal(0, 0.3)))))
        r["attic_yes_no"], r["ground_floor_tall_yes_no"] = "no", "no"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "filled.csv"
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
        res = run(load(p, 3.0, 1.5, 1.5, 3.0))
        # empty sheet and a half-filled sheet must not crash
        for r in rows[5:]:
            r["floors_full"] = ""
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
        half = run(load(p, 3.0, 1.5, 1.5, 3.0))
    print(json.dumps(res, indent=1))
    assert res["n_rows"] == 40
    assert 0.6 < res["linear"]["b"] < 1.0, res["linear"]
    assert res["loo_median_abs_error"]["linear"] < res["loo_median_abs_error"]["raw"] - 0.5
    assert res["our_minus_observed"]["median"] > 0.5
    assert half["n_rows"] == 5 and "No fit" in half["advice"]
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet", nargs="?")
    ap.add_argument("--json")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--level-m", type=float, default=3.0)
    ap.add_argument("--ground-extra-m", type=float, default=1.5)
    ap.add_argument("--roof-m", type=float, default=1.5)
    ap.add_argument("--attic-roof-m", type=float, default=3.0)
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.sheet:
        ap.error("give the sheet or --selftest")
    res = run(load(a.sheet, a.level_m, a.ground_extra_m, a.roof_m, a.attic_roof_m))
    print(json.dumps(res, indent=1, ensure_ascii=False))
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
