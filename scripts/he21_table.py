"""Brief 21, task 2 (part 1): one table row per OSM building way of the 10 km window, with every height source.

Columns: ref, area, eub_h/eub_src (one-to-one EUBUCCO match, IoU >= 0.65), glo_h (3D-GloBFP, one-to-one IoU >= 0.5,
plus glo_h_in/glo_h_ratio for the looser rules), ua_med/ua_n (Urban Atlas BBH 2021 median of pixels with >= 50 %
cover, >= 3 such pixels; same rule as brief 19), levels, fid/rel_h/rel_method (release record when the building is in
the scene). Output: work/evidence-21/out/<town>-table.pkl
"""
import glob
import pickle
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
from shapely import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pipeline.heights as H
from he21_common import TOWNS, WORK, load_release, load_window
from pipeline.features import parse_levels

COVER, MIN_PIX, NODATA = 0.5, 3, 65535
RASTER = {"brasov": "RO504L1", "sibiu": "RO009L1", "oradea": "RO006L1"}


def ua_median(arr, tr, geom):
    minx, miny, maxx, maxy = geom.bounds
    c0, c1 = int(np.floor((minx - tr.c) / 10)), int(np.ceil((maxx - tr.c) / 10))
    r0, r1 = int(np.floor((tr.f - maxy) / 10)), int(np.ceil((tr.f - miny) / 10))
    c0, r0, c1, r1 = max(c0, 0), max(r0, 0), min(c1, arr.shape[1]), min(r1, arr.shape[0])
    if c1 <= c0 or r1 <= r0:
        return None, 0
    rr, cc = np.meshgrid(np.arange(r0, r1), np.arange(c0, c1), indexing="ij")
    rr, cc = rr.ravel(), cc.ravel()
    boxes = shapely.box(tr.c + cc * 10.0, tr.f - (rr + 1) * 10.0, tr.c + (cc + 1) * 10.0, tr.f - rr * 10.0)
    cov = shapely.area(shapely.intersection(boxes, geom)) / 100.0
    val = arr[rr, cc].astype(float)
    ok = (cov >= COVER) & (val != NODATA)
    if ok.sum() < MIN_PIX:
        return None, int(ok.sum())
    return float(np.median(val[ok])), int(ok.sum())


def glo_match(polys, glo, iou):
    H.IOU_MIN = iou
    rows = [{"geom": g["geom"], "height": g["h"], "id": g["fid"]} for g in glo]
    m = H._unique_pairs(polys, rows)
    H.IOU_MIN = 0.65
    return {i: r["height"] for i, r in m.items()}


def main(towns):
    for town in towns:
        recs = [r for r in load_window(town) if r["kind"] == "way" and r["geom"].geom_type == "Polygon" and "building" in r["tags"]]
        glo = [g for g in pickle.load(open(WORK / "out" / f"{town}-globfp.pkl", "rb")) if g["geom"].geom_type == "Polygon" and g["geom"].is_valid]
        polys = [r["geom"] for r in recs]
        g65, g50 = glo_match(polys, glo, 0.65), glo_match(polys, glo, 0.5)
        # looser rule: GloBFP polygon holds the representative point and has 0.67..1.5 x the outline area
        tree = STRtree([g["geom"] for g in glo])
        ii, jj = tree.query([p.representative_point() for p in polys], predicate="within")
        cnt = np.bincount(ii, minlength=len(polys))
        ratio = {}
        for i, j in zip(ii, jj):
            if cnt[i] == 1 and 0.67 <= glo[j]["geom"].area / polys[i].area <= 1.5:
                ratio[i] = glo[j]["h"]
        rel = {b["osm"]: (fid, b) for fid, b in load_release(town).items() if b.get("osm")}
        arr = tr = None
        if town in RASTER:
            tif = glob.glob(str(WORK / "ua" / "**" / f"*{RASTER[town]}*.tif"), recursive=True)[0]
            with rasterio.open(tif) as src:
                arr, tr = src.read(1), src.transform
        rows = []
        for i, r in enumerate(recs):
            t = r["tags"]
            row = {"ref": r["ref"], "area": polys[i].area, "eub_h": r.get("eub", {}).get("h"), "eub_src": r.get("eub", {}).get("src"),
                   "eub_lo_hi": r.get("eub", {}).get("lo_hi"), "glo_h": g50.get(i), "glo_h65": g65.get(i), "glo_h_ratio": ratio.get(i),
                   "levels": parse_levels(t.get("building:levels")), "btype": t["building"], "ts": r["ts"], "version": r["version"],
                   "x": polys[i].representative_point().x, "y": polys[i].representative_point().y, "ua_med": None, "ua_n": 0}
            if arr is not None and polys[i].area >= 120:
                row["ua_med"], row["ua_n"] = ua_median(arr, tr, polys[i])
            if r["ref"] in rel:
                fid, b = rel[r["ref"]]
                row.update(fid=fid, rel_h=b["height_m"], rel_method=b["height_method"], kind=b["kind"])
            rows.append(row)
        pickle.dump(rows, open(WORK / "out" / f"{town}-table.pkl", "wb"))
        k = lambda f: sum(r[f] is not None for r in rows)
        print(town, len(rows), "eub", k("eub_h"), "glo50", k("glo_h"), "glo65", k("glo_h65"), "ratio", k("glo_h_ratio"),
              "ua", k("ua_med"), "release", k("rel_h") if False else sum("fid" in r for r in rows), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or TOWNS)
