"""Brief 21, task 3: OSM floor counts against EUBUCCO heights, 10 km windows of four towns.

Input: work/evidence-21/out/<town>-osm.pkl (he21_osm.py). Output: docs/evidence/floor-count-check.json and
plots in work/evidence-21/plots/.

Sample: closed OSM building ways with building:levels (1..40, numeric) and a one-to-one EUBUCCO match
(IoU >= 0.65, unique both ways). Primary set: EUBUCCO height_source == "estimated" (the model output). Rows with
height_source == "osm" copy an OSM tag and are reported apart (they are not an independent opinion).
Model: expected height = levels * L + A, L in {2.8, 3.0, 3.2}, A in {0, 1.5, 3.0} (roof allowance).
Pitched roofs sit above the eave; flat roofs do not. A = 3.0 is the pipeline's upper allowance, A = 0 the flat case.
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
from he21_common import EUB_FILE, EVID, TOWNS, WORK, load_window, summ
import pyarrow.parquet as pq
from pipeline.features import parse_levels, parse_number

LEVEL_SET = [2.8, 3.0, 3.2]
ALLOW = [0.0, 1.5, 3.0]


def sample(town):
    out = []
    for r in load_window(town):
        t = r["tags"]
        if r["kind"] != "way" or "building" not in t or "eub" not in r or "building:levels" not in t:
            continue
        lv = parse_levels(t["building:levels"])
        if lv is None or not (1 <= lv <= 40):
            continue
        ro = parse_levels(t.get("roof:levels")) if "roof:levels" in t else None
        h = parse_number(t["height"]) if "height" in t else None
        out.append({"ref": r["ref"], "eub_id": r["eub"]["id"], "levels": lv, "roof_levels": ro, "osm_h": h, "area": r["geom"].area,
                    "eub": r["eub"]["h"], "src": r["eub"]["src"], "lo_hi": r["eub"]["lo_hi"], "version": r["version"],
                    "ts": r["ts"], "btype": t["building"], "ctr": r["geom"].representative_point().coords[0]})
    return out


def tag_quality(town, S):
    """Signals of a mass edit or a default value: mode share, one timestamp day, version 1, area link."""
    lv = np.array([s["levels"] for s in S])
    cnt = collections.Counter(lv.astype(int))
    mode, mode_n = cnt.most_common(1)[0]
    days = collections.Counter((s["ts"] or 0) // 86400 for s in S)
    top_day, top_day_n = days.most_common(1)[0]
    area = np.array([s["area"] for s in S])
    rho = spearmanr(lv, area).statistic if len(S) > 5 else None
    # levels of each building type
    bt = {k: summ_levels([s["levels"] for s in S if s["btype"] == k]) for k, _ in collections.Counter(s["btype"] for s in S).most_common(4)}
    return {"n": len(S), "distribution": {str(k): v for k, v in sorted(cnt.items())},
            "mode": int(mode), "mode_share": round(mode_n / len(S), 3),
            "share_version_1": round(float(np.mean([s["version"] == 1 for s in S])), 3),
            "top_edit_day_share": round(top_day_n / len(S), 3),
            "n_distinct_edit_days": len(days),
            "share_with_osm_height_tag": round(float(np.mean([s["osm_h"] is not None for s in S])), 3),
            "share_with_roof_levels": round(float(np.mean([s["roof_levels"] is not None for s in S])), 3),
            "spearman_levels_vs_area": None if rho is None else round(float(rho), 3),
            "by_building_type": bt}


def summ_levels(v):
    v = np.array(v)
    return {"n": int(len(v)), "median": float(np.median(v)), "mean": round(float(v.mean()), 2)}


def eubucco_floor_source(town, S):
    """Circularity check: EUBUCCO keeps its own `floors` field. Where floors_source is "osm", EUBUCCO took the OSM
    floor count as an input, and its height is conditioned on it. Then the height is not an independent opinion."""
    ids = [s["eub_id"] for s in S]
    rows = pq.read_table(EUB_FILE[town], columns=["id", "floors", "floors_source"], filters=[("id", "in", ids)]).to_pylist()
    d = {r["id"]: r for r in rows}
    src = collections.Counter(d[i]["floors_source"] for i in ids if i in d)
    osm = [s for s in S if s["eub_id"] in d and d[s["eub_id"]]["floors_source"] == "osm"]
    eq = float(np.mean([float(d[s["eub_id"]]["floors"]) == s["levels"] for s in osm])) if osm else None
    spread = {}
    for lv in (4, 5):
        h = [s["eub"] for s in osm if s["levels"] == lv]
        if len(h) >= 20:
            spread[str(lv)] = {"n": len(h), "p10_p50_p90": [round(float(x), 1) for x in np.percentile(h, [10, 50, 90])]}
    return {"floors_source": dict(src), "share_eub_floors_equal_osm_levels": None if eq is None else round(eq, 3),
            "height_spread_for_fixed_levels": spread}


def compare(S, L, A):
    """EUBUCCO minus expected height, per building."""
    return np.array([s["eub"] - (s["levels"] * L + A) for s in S])


def main():
    res = {"method": {"sample": "closed OSM ways with building:levels 1..40 and a one-to-one EUBUCCO match",
                      "primary": "EUBUCCO height_source == estimated",
                      "model": "expected = levels * L + A", "L": LEVEL_SET, "A": ALLOW},
           "towns": {}}
    all_est = []
    for town in TOWNS:
        S = sample(town)
        est = [s for s in S if s["src"] == "estimated"]
        osm_src = [s for s in S if s["src"] == "osm"]
        t = {"n_with_levels_and_match": len(S), "n_estimated": len(est), "n_eub_height_from_osm": len(osm_src),
             "quality": tag_quality(town, est) if est else None,
             "eubucco_floor_input": eubucco_floor_source(town, est) if est else None, "grid": {}, "by_levels": {}}
        for L in LEVEL_SET:
            for A in ALLOW:
                t["grid"][f"L{L}_A{A}"] = summ(compare(est, L, A)) if est else None
        # by level count with L=3.0, A=0 (eave-like) and A=3 (ridge-like). Both are shown: the roof shape is unknown
        for lv in sorted({int(s["levels"]) for s in est}):
            sel = [s for s in est if int(s["levels"]) == lv]
            t["by_levels"][str(lv)] = {"n": len(sel), "eub_median": round(float(np.median([s["eub"] for s in sel])), 2),
                                       "eub_p10": round(float(np.percentile([s["eub"] for s in sel], 10)), 2),
                                       "eub_p90": round(float(np.percentile([s["eub"] for s in sel], 90)), 2),
                                       "area_median": round(float(np.median([s["area"] for s in sel])), 1),
                                       "diff_L3_A0": summ(compare(sel, 3.0, 0.0)), "diff_L3_A3": summ(compare(sel, 3.0, 3.0))}
        if est:
            lv = np.array([s["levels"] for s in est]); e = np.array([s["eub"] for s in est]); a = np.array([s["area"] for s in est])
            t["rank_corr"] = {"eub_vs_levels": round(float(spearmanr(e, lv).statistic), 3),
                              "eub_vs_area": round(float(spearmanr(e, a).statistic), 3),
                              "levels_vs_area": round(float(spearmanr(lv, a).statistic), 3)}
            # area-class split: does the error depend on footprint?
            t["by_area_class"] = {}
            for lo, hi in [(0, 100), (100, 200), (200, 400), (400, 800), (800, 1e9)]:
                sel = [s for s in est if lo <= s["area"] < hi]
                if sel:
                    t["by_area_class"][f"{lo}-{hi if hi < 1e8 else 'inf'}"] = {"n": len(sel), "diff_L3_A0": summ(compare(sel, 3.0, 0.0))}
        if osm_src:
            t["eub_height_from_osm_check"] = summ(compare(osm_src, 3.0, 0.0))
        # the OSM height tag where it exists (also a tag, but a measured-looking one): EUBUCCO minus tag
        ht = [s for s in est if s["osm_h"] is not None]
        if ht:
            t["vs_osm_height_tag"] = {"n": len(ht), "eub_minus_tag": summ([s["eub"] - s["osm_h"] for s in ht]),
                                      "levels_x3_minus_tag": summ([s["levels"] * 3.0 - s["osm_h"] for s in ht])}
        res["towns"][town] = t
        all_est += [dict(s, town=town) for s in est]
        print(town, len(S), len(est), t.get("rank_corr"))
    (EVID / "floor-count-check.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float))
    (WORK / "out" / "floors-est.json").write_text(json.dumps(all_est))


if __name__ == "__main__":
    main()
