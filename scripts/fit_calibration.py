#!/usr/bin/env python3
"""Check our building heights against the filled Brasov floor-count sheet (docs/calibration/brasov-floor-counts.csv).

  python3 scripts/fit_calibration.py docs/calibration/brasov-floor-counts.csv [--buildings <buildings.json> | --predictions <snapshot.csv>] [--json out.json]
  python3 scripts/fit_calibration.py --selftest

Brief 69: the sheet holds the owner's observations only. Our predictions (height, eave, roof class) come from a release
`buildings.json` (default: viewer/public/towns/brasov/buildings.json) or from a snapshot written by
`scripts/he21_sheet.py --snapshot`. The join is by OSM reference. A reference that is missing, or that matches more than one
record, stops the script with an error that names the reference. The result carries the sha256 of the predictions file and the date.

Needs numpy and scipy (the pipeline venv has both). It changes no file except --json. It applies nothing to a town.

Why two parts (brief 26, review three finding H1): EUBUCCO and our scene give the total height up to the ridge.
The owner counts floors, and a floor count reaches the eave (the top of the wall), not the ridge. So the script
compares the two things separately:
  1. EAVE.  Counted floors against `our_eave_m`.
       observed_eave = floors_full * storey + (GROUND_EXTRA_M if ground_floor_tall_yes_no is yes)
     The result depends on the storey height. The script prints it for 2.8, 3.0 and 3.3 m.
  2. ROOF.  `roof_type` (flat, low, steep) and `roof_floors` (0, 1, 2) against our roof (`our_roof_type`, `our_roof_rise_m`).
     The sheet gives a class, not a height in metres. So the roof part counts wrong classes. It does not fit a roof height.
The total height error is the eave error plus a roof error. The roof error is 0 where the owner's roof class equals ours
(the sheet cannot measure the rise inside a class). It is our rise minus an assumed rise where the classes differ.
The total height error is therefore only indicative.
A correction rule is suggested only for the eave, and only when ALL of these hold: at least 20 rows have floors,
the best candidate beats "no change" by 0.5 m of leave-one-out median error, the 95% interval of the offset (or of the slope)
excludes "no change", and the median error has the same sign at storey 2.8 and 3.3 m.
Candidates (x = our_eave_m):  raw (no change), offset (x + median error), linear (a + b x, Theil-Sen).
"""
import argparse
import csv
import datetime
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr, theilslopes

STOREYS = (2.8, 3.0, 3.3)
ROOF_TYPES = ("flat", "low", "steep")
# Assumed roof rise (m) of the owner's class. Used only where the owner's class differs from ours. These are guesses.
ASSUMED_RISE_M = {"flat": 0.5, "low": 2.0, "steep": 4.5}
ASSUMED_RISE_PER_ROOF_FLOOR_M = 1.5
DEFAULT_BUILDINGS = Path(__file__).resolve().parents[1] / "viewer" / "public" / "towns" / "brasov" / "buildings.json"
SHEET = Path(__file__).resolve().parents[1] / "docs" / "calibration" / "brasov-floor-counts.csv"
MIN_ROWS_FIT, MIN_ROWS_RULE, MIN_GAIN_M = 8, 20, 0.5


def yes(v):
    return str(v).strip().lower() in ("yes", "y", "da", "true", "1")


def num(v):
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None


def roof_class(b):
    """Our roof class in the owner's words (same rule as he21_sheet.our_roof_type)."""
    if b.get("roof_shape") == "flat":
        return "flat"
    return "low" if (b.get("roof_pitch_deg") or 45) < 30 else "steep"


def load_predictions(path):
    """Returns (predictions, sha256). predictions: OSM ref -> list of {height, eave, roof}. A release buildings.json (.json)
    or a snapshot CSV from he21_sheet.py --snapshot."""
    raw = Path(path).read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    pred = {}
    if str(path).endswith(".json"):
        for b in json.loads(raw)["buildings"].values():
            if b.get("osm"):
                pred.setdefault(b["osm"], []).append({"height": float(b["height_m"]), "eave": float(b["eave_m"]), "roof": roof_class(b)})
    else:
        for r in csv.DictReader(raw.decode("utf-8").splitlines()):
            pred.setdefault(r["osm_id"], []).append({"height": float(r["height_m"]), "eave": float(r["eave_m"]), "roof": r["roof_type"]})
    return pred, sha


def load(path, pred):
    """One dict per sheet row, joined with `pred` by OSM reference. `floors` is None when the owner left the row empty or wrote nonsense."""
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ref = r["osm_id"].strip()
            hit = pred.get(ref, [])
            if len(hit) != 1:
                sys.exit(f"error: {ref or '(empty osm_id)'}: {len(hit)} prediction records (need exactly 1)")
            p = hit[0]
            r = dict(r, our_height_m=p["height"], our_eave_m=p["eave"], our_roof_rise_m=round(p["height"] - p["eave"], 2), our_roof_type=p["roof"])
            fl = num(r["floors_full"])
            rt = str(r.get("roof_type", "")).strip().lower()
            rf = num(r.get("roof_floors", ""))
            rows.append({
                "fid": r["fid"], "district": r.get("district", ""), "area": float(r["footprint_m2"]),
                "our_h": float(r["our_height_m"]), "our_eave": float(r["our_eave_m"]), "our_rise": float(r["our_roof_rise_m"]),
                "our_roof": r["our_roof_type"],
                "floors": fl if fl is not None and 0.5 <= fl <= 60 else None,
                "tall": yes(r.get("ground_floor_tall_yes_no", "")), "tall_blank": not str(r.get("ground_floor_tall_yes_no", "")).strip(),
                "roof": rt if rt in ROOF_TYPES else None, "roof_bad": bool(rt) and rt not in ROOF_TYPES,
                "roof_floors": rf if rf in (0, 1, 2) else None,
                "photo": bool(str(r.get("photo", "")).strip()),
            })
    return rows


def obs_eave(r, storey, ground_m):
    return r["floors"] * storey + (ground_m if r["tall"] else 0.0)


def stats(e):
    e = np.asarray(e, float)
    return {"n": int(len(e)), "median": round(float(np.median(e)), 2), "median_abs": round(float(np.median(np.abs(e))), 2),
            "p90_abs": round(float(np.percentile(np.abs(e), 90)), 2)}


def boot_median(e, seed=1, n=2000):
    e = np.asarray(e, float)
    rng = np.random.default_rng(seed)
    m = [np.median(e[rng.integers(0, len(e), len(e))]) for _ in range(n)]
    return [round(float(np.percentile(m, 2.5)), 2), round(float(np.percentile(m, 97.5)), 2)]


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


def classes(res, key, vals, err, edges, label):
    res[key] = {}
    for lo, hi in edges:
        s = (vals >= lo) & (vals < hi)
        if s.sum() >= 3:
            res[key][label(lo, hi)] = stats(err[s])


def eave_part(rows, ground_m, storey, seed):
    er = [r for r in rows if r["floors"] is not None]
    res = {"n_rows": len(er)}
    if len(er) < MIN_ROWS_FIT:
        res["advice"] = f"Fewer than {MIN_ROWS_FIT} rows with floors ({len(er)}). No fit."
        return res
    x = np.array([r["our_eave"] for r in er]); y = np.array([obs_eave(r, storey, ground_m) for r in er])
    h = np.array([r["our_h"] for r in er]); ar = np.array([r["area"] for r in er])
    err = x - y  # ours minus observed
    res["storey_m"] = storey
    res["our_eave_minus_observed"] = {**stats(err), "median_ci95": boot_median(err, seed)}
    res["by_storey_assumption"] = {}
    for s in STOREYS:
        e = x - np.array([obs_eave(r, s, ground_m) for r in er])
        res["by_storey_assumption"][str(s)] = {"median": round(float(np.median(e)), 2), "median_ci95": boot_median(e, seed)}
    classes(res, "by_our_height", h, err, [(0, 9), (9, 12), (12, 15), (15, 99)], lambda lo, hi: f"{lo}-{hi}")
    classes(res, "by_footprint_m2", ar, err, [(0, 150), (150, 300), (300, 600), (600, 1e9)],
            lambda lo, hi: f"{lo}-{int(hi) if hi < 1e8 else 'inf'}")
    res["by_district"] = {d: stats(err[[r["district"] == d for r in er]]) for d in sorted({r["district"] for r in er})
                          if sum(r["district"] == d for r in er) >= 3}
    res["rank_corr"] = {"our_eave_vs_observed": round(float(spearmanr(x, y).statistic), 3)}
    a, b = fit_linear(x, y)
    rng = np.random.default_rng(seed)
    bs = [fit_linear(x[i], y[i])[1] for i in (rng.integers(0, len(x), len(x)) for _ in range(300))]
    slope_ci = [round(float(np.percentile(bs, 2.5)), 3), round(float(np.percentile(bs, 97.5)), 3)]
    off = float(np.median(y - x))
    res["offset"] = {"add_m": round(off, 2), "add_m_ci95": [-res["our_eave_minus_observed"]["median_ci95"][1], -res["our_eave_minus_observed"]["median_ci95"][0]]}
    res["linear"] = {"a": round(a, 2), "b": round(b, 3), "b_ci95": slope_ci}
    res["loo_median_abs_error"] = loo(x, y)
    best = min(("offset", "linear"), key=lambda k: res["loo_median_abs_error"][k])
    gain = res["loo_median_abs_error"]["raw"] - res["loo_median_abs_error"][best]
    ci = res["our_eave_minus_observed"]["median_ci95"]
    significant = (ci[0] > 0 or ci[1] < 0) if best == "offset" else (slope_ci[1] < 1 or slope_ci[0] > 1)
    signs = {s: np.sign(res["by_storey_assumption"][str(s)]["median"]) for s in (2.8, 3.3)}
    robust = signs[2.8] == signs[3.3] != 0
    res["rule_checks"] = {"rows_ge_20": len(er) >= MIN_ROWS_RULE, "gain_m": round(gain, 2), "gain_ge_0.5": gain >= MIN_GAIN_M,
                          "interval_excludes_no_change": bool(significant), "same_sign_at_storey_2.8_and_3.3": bool(robust)}
    if all((len(er) >= MIN_ROWS_RULE, gain >= MIN_GAIN_M, significant, robust)):
        res["advice"] = (f"Candidate rule for the EAVE: {best}. Leave-one-out median error {res['loo_median_abs_error'][best]} m against "
                         f"{res['loo_median_abs_error']['raw']} m now. It holds for a storey of {storey} m. Check the by_* tables "
                         f"before use. One town, {len(er)} buildings, none above 18 m.")
        res["best"] = best
    else:
        res["advice"] = "No rule advised. Failed checks: " + ", ".join(k for k, v in res["rule_checks"].items() if k != "gain_m" and not v) + "."
    return res


def roof_part(rows, ground_m, storey):
    rr = [r for r in rows if r["roof"] is not None]
    res = {"n_rows": len(rr)}
    if not rr:
        res["note"] = "No roof_type filled."
        return res
    wrong_type = [r["roof"] != r["our_roof"] for r in rr]
    flat_vs_pitched = [(r["roof"] == "flat") != (r["our_roof"] == "flat") for r in rr]
    conf = {}
    for r in rr:
        k = f"observed {r['roof']} / ours {r['our_roof']}"
        conf[k] = conf.get(k, 0) + 1
    res["share_wrong_flat_or_pitched"] = round(float(np.mean(flat_vs_pitched)), 3)
    res["share_wrong_class"] = round(float(np.mean(wrong_type)), 3)
    res["confusion"] = dict(sorted(conf.items()))
    res["our_rise_m_by_observed_roof_type"] = {t: stats([r["our_rise"] for r in rr if r["roof"] == t])["median"]
                                               for t in ROOF_TYPES if any(r["roof"] == t for r in rr)}
    rf = [r for r in rr if r["roof_floors"] is not None]
    res["our_rise_m_by_roof_floors"] = {str(int(k)): {"n": sum(r["roof_floors"] == k for r in rf),
                                                       "median": stats([r["our_rise"] for r in rf if r["roof_floors"] == k])["median"]}
                                        for k in (0, 1, 2) if any(r["roof_floors"] == k for r in rf)}
    # Total height error = eave error + roof error. Only rows with both floors and roof_type.
    both = [r for r in rr if r["floors"] is not None]
    if len(both) >= MIN_ROWS_FIT:
        tot = []
        for r in both:
            if r["roof"] == r["our_roof"]:
                rise_err = 0.0  # same class: the sheet cannot show a rise error
            else:
                assumed = ASSUMED_RISE_M[r["roof"]] + (ASSUMED_RISE_PER_ROOF_FLOOR_M * (r["roof_floors"] or 0) if r["roof"] == "steep" else 0)
                rise_err = r["our_rise"] - assumed
            tot.append(r["our_eave"] - obs_eave(r, storey, ground_m) + rise_err)
        res["total_height_error_indicative"] = {**stats(tot), "median_ci95": boot_median(tot), "n": len(both),
                                                "note": "Eave error plus roof error. Roof error is 0 where the class is right. Needs the assumed rises "
                                                        f"{ASSUMED_RISE_M} where the class is wrong."}
    return res


def run(rows, ground_m=1.5, storey=3.0, seed=1, source=None):
    res = {"n_sheet_rows": len(rows), "predictions": source,
           "assumptions": {"storey_m": storey, "ground_floor_extra_m": ground_m,
                           "text": (f"The eave result depends on the storey height ({storey} m here; 2.8 and 3.3 m are in by_storey_assumption) and on the "
                                    f"{ground_m} m extra for a tall ground floor. Old-town storeys can be higher than 3 m. If the error changes sign "
                                    "between 2.8 and 3.3 m, the sheet cannot tell a wrong height from a wrong storey height."),
                           "what_40_rows_show": "A median eave offset to about +-1 m, and a gross slope.",
                           "what_40_rows_do_not_show": "A rule for one district (8 rows in Schei), a rule for buildings over 18 m (none in the sheet), "
                                                       "or the roof rise in metres (the sheet records classes)."}}
    warn = []
    if any(r["roof_bad"] for r in rows):
        warn.append(f"{sum(r['roof_bad'] for r in rows)} rows have a roof_type that is not flat, low or steep. They count as empty.")
    if any(r["floors"] is not None and r["tall_blank"] for r in rows):
        warn.append(f"{sum(r['floors'] is not None and r['tall_blank'] for r in rows)} rows have floors but an empty ground_floor_tall_yes_no. They count as no.")
    if any(r["floors"] is not None and not r["photo"] for r in rows):
        warn.append(f"{sum(r['floors'] is not None and not r['photo'] for r in rows)} rows have floors but no photo name.")
    if warn:
        res["warnings"] = warn
    res["eave"] = eave_part(rows, ground_m, storey, seed)
    res["roof"] = roof_part(rows, ground_m, storey)
    res["advice"] = res["eave"]["advice"]
    return res


def write_sheet(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


def selftest():
    """Checks on copies of the committed sheet, with the fixed predictions of the legacy snapshot (the sheet has none since brief 69)."""
    with open(SHEET, newline="", encoding="utf-8") as f:
        base = list(csv.DictReader(f))
    assert len(base) == 40, len(base)
    rng = np.random.default_rng(7)
    syn, _ = load_predictions(SHEET.parent / "predictions" / "legacy-2026-12-15.csv")  # a fixed model, as a stand-in for a release
    assert all(r["osm_id"] in syn for r in base)

    def filled(offset=0.0, jitter=0.0, roof_extra=0.0, n=None):
        """Owner sheet for a world where the true eave is our eave minus `offset`. Floors are whole numbers (storey 3.0)."""
        out = []
        for r in base:
            r = dict(r)
            q = syn[r["osm_id"]][0]
            r["floors_full"] = str(max(1, int(round((q["eave"] - offset) / 3.0 + (rng.uniform(-0.5, 0.5) if jitter else 0.0)))))
            r["ground_floor_tall_yes_no"] = "no"
            r["roof_type"], r["roof_floors"], r["photo"] = q["roof"], "0", "x.jpg"
            out.append(r)
        return out if n is None else out[:n]

    pred = syn
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "s.csv"

        def go(rows):
            write_sheet(p, rows)
            return run(load(p, pred))

        # (a) sheet filled from our own scene: near zero error, no rule, roof types right
        a = go(filled())
        print("(a) own scene:", json.dumps({"eave": a["eave"]["our_eave_minus_observed"], "storey_sens": a["eave"]["by_storey_assumption"],
                                           "roof_wrong_flat_or_pitched": a["roof"]["share_wrong_flat_or_pitched"],
                                           "total": a["roof"]["total_height_error_indicative"]["median"], "advice": a["advice"]}))
        assert abs(a["eave"]["our_eave_minus_observed"]["median"]) <= 0.5, a["eave"]["our_eave_minus_observed"]
        assert a["eave"]["our_eave_minus_observed"]["median_ci95"][0] <= 0 <= a["eave"]["our_eave_minus_observed"]["median_ci95"][1] or \
            abs(a["eave"]["our_eave_minus_observed"]["median"]) <= 0.5
        assert "best" not in a["eave"] and a["advice"].startswith("No rule"), a["advice"]
        assert a["roof"]["share_wrong_flat_or_pitched"] == 0 and abs(a["roof"]["total_height_error_indicative"]["median"]) <= 0.5
        # (b) planted offset: our eave 2.0 m too high. The script must find about +2.0 and advise a rule.
        b = go(filled(offset=2.0, jitter=1))
        print("(b) planted +2.0 m:", json.dumps({"eave": b["eave"]["our_eave_minus_observed"], "offset": b["eave"]["offset"],
                                                "rule_checks": b["eave"]["rule_checks"], "advice": b["advice"]}))
        assert 1.5 <= b["eave"]["our_eave_minus_observed"]["median"] <= 2.5, b["eave"]["our_eave_minus_observed"]
        assert b["eave"]["our_eave_minus_observed"]["median_ci95"][0] > 0
        assert "best" in b["eave"] and b["advice"].startswith("Candidate rule"), b["advice"]
        # (c) half-filled sheet: 5 rows -> "No fit". Empty sheet: no crash. 15 rows: error shown, no rule.
        rows = filled(offset=2.0, jitter=1)
        for r in rows[5:]:
            r["floors_full"] = r["roof_type"] = r["roof_floors"] = ""
        c = go(rows)
        print("(c) 5 rows:", c["advice"])
        assert c["eave"]["n_rows"] == 5 and "No fit" in c["advice"]
        for r in rows[:5]:
            r["floors_full"] = r["roof_type"] = r["roof_floors"] = ""
        c0 = go(rows)
        assert c0["eave"]["n_rows"] == 0 and "No fit" in c0["advice"] and c0["roof"]["n_rows"] == 0
        rows = filled(offset=2.0, jitter=1)
        for r in rows[15:]:
            r["floors_full"] = ""
        c15 = go(rows)
        print("(c) 15 rows:", c15["advice"])
        assert c15["eave"]["n_rows"] == 15 and c15["advice"].startswith("No rule") and "best" not in c15["eave"]
        # (d) H1 must not come back: a roof 3 m higher in our scene (ridge up, eave the same) must not move the eave result
        # and must not make a rule. Old script: +3.85 m and a slope rule on the scene-filled sheet.
        pred = {k: [dict(v[0], height=v[0]["height"] + 3.0)] for k, v in syn.items()}
        dd = go(filled())
        pred = syn
        print("(d) roof +3 m:", json.dumps({"eave_median": dd["eave"]["our_eave_minus_observed"]["median"], "advice": dd["advice"]}))
        assert dd["eave"]["our_eave_minus_observed"] == a["eave"]["our_eave_minus_observed"], "eave result moved with the roof"
        assert "best" not in dd["eave"] and abs(dd["eave"]["our_eave_minus_observed"]["median"]) <= 0.5
        # (e) join errors name the reference: one reference missing, one matching two records
        rows = filled()
        bad = {k: v for k, v in syn.items() if k != rows[3]["osm_id"]}
        write_sheet(p, rows)
        for pr, ref in ((bad, rows[3]["osm_id"]), ({**syn, rows[5]["osm_id"]: syn[rows[5]["osm_id"]] * 2}, rows[5]["osm_id"])):
            try:
                load(p, pr)
                raise AssertionError("join error expected")
            except SystemExit as e:
                assert ref in str(e), e
        # (f) the same observations against two models give different eave errors where the eave differs
        moved = {k: [dict(v[0], eave=v[0]["eave"] + (1.0 if i < 5 else 0.0))] for i, (k, v) in enumerate(syn.items())}
        rows = filled()
        write_sheet(p, rows)
        e1 = run(load(p, syn))["eave"]["our_eave_minus_observed"]
        e2 = run(load(p, moved))["eave"]["our_eave_minus_observed"]
        assert e1 != e2, (e1, e2)
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet", nargs="?")
    ap.add_argument("--buildings", help="release buildings.json with our predictions (default: the Brasov release in viewer/public)")
    ap.add_argument("--predictions", help="snapshot CSV from he21_sheet.py --snapshot, to test an older model")
    ap.add_argument("--json")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--storey-m", type=float, default=3.0, help="storey height for the main result (default 3.0)")
    ap.add_argument("--ground-extra-m", type=float, default=1.5, help="extra height of a tall ground floor (default 1.5)")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.sheet:
        ap.error("give the sheet or --selftest")
    if a.buildings and a.predictions:
        ap.error("give --buildings or --predictions, not both")
    src = Path(a.predictions or a.buildings or DEFAULT_BUILDINGS)
    pred, sha = load_predictions(src)
    res = run(load(a.sheet, pred), a.ground_extra_m, a.storey_m,
              source={"file": str(src), "sha256": sha, "date": datetime.date.today().isoformat()})
    print(json.dumps(res, indent=1, ensure_ascii=False))
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
