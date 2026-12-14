"""Brief 21, task 5 (columns changed in brief 26): choose 40 Brasov buildings for a floor-count check and write docs/calibration/brasov-floor-counts.csv.

Inputs: work/evidence-21/out/brasov-osm.pkl and -table.pkl, work/evidence-21/osm/brasov-hw.geojsonseq (named streets),
work/evidence-21/rel/brasov/buildings.json (release; fid, height, method, scene position).
Selection (seed 21, repeatable):
  pool    = release buildings of kind "building", method eubucco_estimate, closed OSM way, no building:levels tag,
            building type in a residential or commercial list, footprint 80..1500 m2, an edge within 10 m of a named street
            (so that a person sees the front from the pavement), at least 45 m from every landmark, in a district.
  quota   = old town 16, Schei 8, new centre 16 (scene coordinates, see DISTRICTS).
  Brief 26: python3 scripts/he21_sheet.py --refresh <release>/buildings.json keeps the 40 rows and rewrites the "our_*" columns
  from the current release. Run it again after each town rebuild. The selection above is not repeated.
  balance = inside each district take the candidate that fills the least-used footprint class and height class;
            prefer a house number; at most 3 per street; at least 50 m between picks.
"""
import csv
import json
import pickle
import random
import sys
from pathlib import Path

import numpy as np
import shapely
from pyproj import Transformer
from shapely import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from he21_common import REPO, SRC, WORK, T_3035, to3035

OUT = REPO / "docs" / "calibration" / "brasov-floor-counts.csv"
STREET_CLASSES = {"primary", "secondary", "tertiary", "residential", "living_street", "pedestrian", "unclassified"}
BTYPES = {"yes", "apartments", "residential", "house", "commercial", "retail", "office", "terrace", "hotel", "detached", "semidetached_house"}
AREA_CLASSES = [(80, 150), (150, 300), (300, 600), (600, 1500)]
H_CLASSES = [(0, 8), (8, 11), (11, 14), (14, 99)]
QUOTA = {"old town": 16, "Schei": 8, "new centre": 16}
BACK = Transformer.from_crs(3035, 4326, always_xy=True)


def district(x, z):
    """Scene coordinates: x east, z south, origin Piata Sfatului (contract). Approximate rules, see the report."""
    if x < -120 and np.hypot(x + 300, z - 400) <= 450:
        return "Schei"
    if np.hypot(x, z) <= 450:
        return "old town"
    if 550 <= np.hypot(x, z) <= 1400 and x > -100:
        return "new centre"
    return None


def cls(v, classes):
    for i, (lo, hi) in enumerate(classes):
        if lo <= v < hi:
            return i


def streets():
    names, geoms = [], []
    for line in open(WORK / "osm" / "brasov-hw.geojsonseq", encoding="utf-8"):
        f = json.loads(line.lstrip("\x1e"))
        p = f["properties"]
        if f["geometry"]["type"] == "LineString" and p.get("name") and p.get("highway") in STREET_CLASSES:
            names.append(p["name"]); geoms.append(to3035(shapely.geometry.shape(f["geometry"])))
    return names, geoms


def main():
    win = {r["ref"]: r for r in pickle.load(open(WORK / "out" / "brasov-osm.pkl", "rb")) if r["kind"] == "way"}
    rel = json.loads((WORK / "rel" / "brasov" / "buildings.json").read_text())["buildings"]
    lm = [(b["centroid"][0], b["centroid"][1]) for b in rel.values() if b["kind"] == "landmark"]
    snames, sgeoms = streets()
    stree = STRtree(sgeoms)
    pool = []
    for fid, b in rel.items():
        if b["kind"] != "building" or b["height_method"] != "eubucco_estimate" or not b.get("osm") or b["osm"] not in win:
            continue
        r = win[b["osm"]]
        t = r["tags"]
        if "building:levels" in t or t.get("building") not in BTYPES or r["geom"].geom_type != "Polygon":
            continue
        area = r["geom"].area
        x, z = b["centroid"]
        d = district(x, z)
        if d is None or not (80 <= area < 1500) or min(np.hypot(x - a, z - c) for a, c in lm) < 45:
            continue
        j = stree.nearest(r["geom"])
        dist = r["geom"].distance(sgeoms[j])
        if dist > 10:
            continue
        # prefer the address street; else the nearest named street
        street = t.get("addr:street") or snames[j]
        pt = r["geom"].representative_point()
        lon, lat = BACK.transform(pt.x, pt.y)
        pool.append({"fid": fid, "osm": b["osm"], "street": street, "num": t.get("addr:housenumber", ""), "lon": lon, "lat": lat,
                     "area": area, "h": b["height_m"], "method": b["height_method"], "district": d, "x": x, "z": z,
                     "ac": cls(area, AREA_CLASSES), "hc": cls(b["height_m"], H_CLASSES)})
    print("pool", len(pool), {d: sum(p["district"] == d for p in pool) for d in QUOTA})
    rng = random.Random(21)
    picked = []
    for d, quota in QUOTA.items():
        cand = [p for p in pool if p["district"] == d]
        rng.shuffle(cand)
        use_a, use_h, use_s = np.zeros(4), np.zeros(4), {}
        mine = []
        while len(mine) < quota:
            best, best_score = None, None
            for p in cand:
                if use_s.get(p["street"], 0) >= 3 or any(np.hypot(p["x"] - q["x"], p["z"] - q["z"]) < 50 for q in picked + mine):
                    continue
                score = use_a[p["ac"]] + use_h[p["hc"]] + (0 if p["num"] else 0.75)
                if best is None or score < best_score:
                    best, best_score = p, score
            if best is None:
                break
            mine.append(best); cand.remove(best)
            use_a[best["ac"]] += 1; use_h[best["hc"]] += 1; use_s[best["street"]] = use_s.get(best["street"], 0) + 1
        picked += mine
        print(d, len(mine), "area classes", use_a.astype(int).tolist(), "height classes", use_h.astype(int).tolist())
    picked.sort(key=lambda p: (p["district"], p["street"], p["num"]))
    rows = []
    for p in picked:
        way = p["osm"].split("/")[1]
        addr = f"{p['street']} {p['num']}".strip() + ("" if p["num"] else " (nearest street)")
        rows.append({"fid": p["fid"], "osm_id": p["osm"], "district": p["district"], "street_address": addr, "lon": f"{p['lon']:.6f}",
                     "lat": f"{p['lat']:.6f}", "footprint_m2": round(p["area"])})
    write_sheet(rows, rel)


COLS = ["fid", "osm_id", "district", "street_address", "lon", "lat", "footprint_m2", "geo_link", "osm_link", "viewer_link",
        "floors_full", "ground_floor_tall_yes_no", "roof_type", "roof_floors", "photo", "note",
        "our_height_m", "our_eave_m", "our_roof_rise_m", "our_roof_type", "our_roof_pitch_deg", "height_method"]
# The owner columns come first, the "our_*" columns last, so that the printout can hide them (the counter must not see our numbers).


def our_roof_type(b):
    """Our roof class in the owner's words: flat, low (pitch under 30 degrees) or steep."""
    if b.get("roof_shape") == "flat":
        return "flat"
    return "low" if (b.get("roof_pitch_deg") or 45) < 30 else "steep"


def write_sheet(rows, rel):
    """rows: dicts with fid, osm_id, district, street_address, lon, lat, footprint_m2 (+ the owner columns, kept if present).
    rel: release buildings dict (fid -> record). The "our_*" values come from the release, found by OSM id."""
    by_osm = {b["osm"]: (k, b) for k, b in rel.items() if b.get("osm")}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            fid, b = by_osm[r["osm_id"]]  # KeyError: this OSM way is not in the release any more
            way = r["osm_id"].split("/")[1]
            out = {c: r.get(c, "") for c in COLS}
            out.update(fid=fid, geo_link=f"geo:{r['lat']},{r['lon']}", osm_link=f"https://www.openstreetmap.org/way/{way}",
                       viewer_link=f"http://localhost:5173/#t=brasov&s=way/{way}", our_height_m=b["height_m"],
                       our_eave_m=b["eave_m"], our_roof_rise_m=round(b["height_m"] - b["eave_m"], 2), our_roof_type=our_roof_type(b),
                       our_roof_pitch_deg=b.get("roof_pitch_deg", ""), height_method=b["height_method"])
            w.writerow(out)
    print("wrote", OUT, len(rows))


def refresh(release_json):
    """Brief 26: keep the 40 chosen buildings, rewrite the sheet from the current release (new columns, moved values)."""
    rel = json.loads(Path(release_json).read_text())["buildings"]
    with open(OUT, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    write_sheet(rows, rel)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--refresh":
        refresh(sys.argv[2])
    else:
        main()
