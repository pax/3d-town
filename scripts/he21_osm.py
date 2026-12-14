"""Brief 21, step 1: read the 10 km OSM building windows and match them one-to-one to EUBUCCO.

Input: work/evidence-21/osm/<town>.geojsonseq (osmium export of the pinned PBF, see the report).
Output: work/evidence-21/out/<town>-osm.pkl (list of records, EPSG:3035 geometry, EUBUCCO match if any).
Match rule: the pipeline's own rule (heights.match_eubucco): IoU >= 0.65 in EPSG:3035, unique in both directions,
closed OSM ways only (no relations).
"""
import json
import pickle
import sys

from pathlib import Path

import shapely

sys.path.insert(0, str(Path(__file__).resolve().parent))
from he21_common import EUB_FILE, TOWNS, WORK, to3035
from pipeline.heights import load_eubucco, match_eubucco
from pipeline.features import parse_levels, parse_number

KEEP = ["building", "building:part", "building:levels", "roof:levels", "height", "building:min_level", "min_height",
        "roof:shape", "name", "addr:street", "addr:housenumber", "building:levels:underground", "levels"]


def read(town):
    recs = []
    for line in open(WORK / "osm" / f"{town}.geojsonseq", encoding="utf-8"):
        f = json.loads(line.lstrip("\x1e"))
        g, p = f["geometry"], f["properties"]
        if g["type"] not in ("Polygon", "MultiPolygon") or p["@type"] not in ("way", "relation"):
            continue
        geom = shapely.geometry.shape(g)
        if not geom.is_valid:
            geom = shapely.make_valid(geom)
        if geom.is_empty or geom.area == 0:
            continue
        # osmium export emits a closed way as a one-polygon MultiPolygon
        if geom.geom_type == "MultiPolygon" and len(geom.geoms) == 1:
            geom = geom.geoms[0]
        recs.append({"ref": f"{p['@type']}/{p['@id']}", "kind": p["@type"], "version": p.get("@version"),
                     "ts": p.get("@timestamp"), "tags": {k: p[k] for k in KEEP if k in p}, "geom": to3035(geom)})
    return recs


def main(towns):
    for town in towns:
        recs = read(town)
        allb = shapely.union_all([r["geom"] for r in recs]).bounds
        rows = load_eubucco(EUB_FILE[town], (allb[0] - 100, allb[1] - 100, allb[2] + 100, allb[3] + 100))
        # one-to-one rule on closed ways that are buildings (not parts); relations are left out of the match
        idx = [i for i, r in enumerate(recs) if r["kind"] == "way" and "building" in r["tags"]
               and r["geom"].geom_type == "Polygon"]
        m = match_eubucco([recs[i]["geom"] for i in idx], rows)
        for k, i in enumerate(idx):
            if k in m:
                recs[i]["eub"] = {"id": m[k]["id"], "h": m[k]["height"], "iou": round(m[k]["iou"], 3),
                                  "src": m[k]["source"], "lo_hi": m[k]["interval"]}
        n_b = len(idx)
        print(town, "records", len(recs), "building ways", n_b, "matched", len(m), "eub rows", len(rows), flush=True)
        with open(WORK / "out" / f"{town}-osm.pkl", "wb") as f:
            pickle.dump(recs, f)


if __name__ == "__main__":
    main(sys.argv[1:] or TOWNS)
