"""Brief 65, part B: OSM and Microsoft building coverage in central Yogyakarta (research only).

Windows: squares of 1.5 km and 2.5 km in UTM 49 S (EPSG:32749) around lon 110.3640, lat -7.8020
(between the Kraton and the south end of Malioboro; author's choice). Counts OSM buildings
(representative point inside), their tags and sizes, and the Microsoft footprints (one quadkey file,
2026-02-03 release) that overlap OSM buildings by less than 10 % of their area (rule of coverage_matrix.py).

  PY=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline/bin/python
With --globfp it also reads the 3D-GloBFP grid file 2210 (figshare file 59222513) and counts one-to-one
matches with OSM (IoU >= 0.65, unique both ways).

  $PY -I scripts/yogya65.py --pbf java-261217.osm.pbf --ms ms-310013122.csv.gz \
      --globfp globfp/2210_110.0_-8.75_111.25_-7.5_ID --work DIR > out.json
"""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import subprocess

import numpy as np
from pyproj import Transformer
from shapely import STRtree
from shapely.geometry import box, shape
from shapely.ops import transform, unary_union

T = Transformer.from_crs(4326, 32749, always_xy=True).transform
LON, LAT = 110.3640, -7.8020
HALVES = {"1500m": 750.0, "2500m": 1250.0}


def features(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip("\x1e\n ")
            if line:
                yield json.loads(line)


def has(t, k):
    return t.get(k) not in (None, "", "no")


def globfp_rows(stem):
    """3D-GloBFP grid file (shapefile without GDAL, as scripts/he21_globfp.py): polygons near the windows, with Height."""
    import struct
    import shapely
    f = open(f"{stem}.dbf", "rb")
    h = f.read(32)
    hl, rl = struct.unpack("<HH", h[8:12])
    fields = []
    while (d := f.read(32))[0] != 0x0D:
        fields.append((d[:11].split(b"\0")[0].decode(), d[16]))
    off = np.fromfile(f"{stem}.shx", dtype=">i4", offset=100).reshape(-1, 2)[:, 0].astype(np.int64) * 2
    shp = np.memmap(f"{stem}.shp", dtype=np.uint8, mode="r")
    bb = np.empty((len(off), 4))
    for s in range(0, len(off), 500000):
        idx = (off[s:s + 500000] + 12)[:, None] + np.arange(32)[None, :]
        bb[s:s + 500000] = np.ascontiguousarray(shp[idx]).view("<f8").reshape(-1, 4)
    x0, y0, x1, y1 = 110.350, -7.816, 110.378, -7.788
    rows = []
    for i in np.where((bb[:, 2] >= x0) & (bb[:, 0] <= x1) & (bb[:, 3] >= y0) & (bb[:, 1] <= y1))[0]:
        o = int(off[i]) + 8
        nparts, npts = struct.unpack("<ii", bytes(shp[o + 36:o + 44]))
        pts = np.frombuffer(bytes(shp[o + 44 + 4 * nparts:o + 44 + 4 * nparts + 16 * npts]), "<f8").reshape(-1, 2)
        x, y = T(pts[:, 0], pts[:, 1])
        f.seek(hl + int(i) * rl)
        row, p, vals = f.read(rl), 1, {}
        for name, ln in fields:
            vals[name] = row[p:p + ln].decode("latin1").strip()
            p += ln
        rows.append((shapely.Polygon(np.c_[x, y]).buffer(0), float(vals["Height"])))   # first ring only
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pbf", type=Path, required=True)
    ap.add_argument("--ms", type=Path, required=True)
    ap.add_argument("--globfp", help="path stem of the 3D-GloBFP grid shapefile (without extension)")
    ap.add_argument("--work", type=Path, required=True)
    a = ap.parse_args()
    small, gj = a.work / "yogya.osm.pbf", a.work / "yogya.geojsonseq"
    subprocess.run(["osmium", "extract", "-O", "-s", "smart", "-b", "110.350,-7.816,110.378,-7.788", str(a.pbf), "-o", str(small)], check=True)
    subprocess.run(["osmium", "export", "-O", "-f", "geojsonseq", "--add-unique-id=type_id", str(small), "-o", str(gj)], check=True)
    cx, cy = T(LON, LAT)
    wins = {k: box(cx - h, cy - h, cx + h, cy + h) for k, h in HALVES.items()}
    osm = {k: dict(geoms=[], c=Counter(), btype=Counter(), roof=Counter(), green=Counter()) for k in wins}
    for f in features(gj):
        p = f["properties"]
        try:
            g = transform(T, shape(f["geometry"]))
        except Exception:
            continue
        rp = g.representative_point() if g.area else g.centroid
        for k, w in wins.items():
            if not w.covers(rp):
                continue
            o = osm[k]
            if has(p, "building:part") and g.area > 0:
                o["c"]["building_parts"] += 1
            if p.get("natural") == "tree":
                o["c"]["tree_nodes"] += 1
            lu = p.get("landuse") or p.get("natural") or p.get("leisure")
            if lu in ("grass", "park", "wood", "forest", "garden", "farmland", "meadow", "scrub") and g.area > 0:
                o["green"][lu] += g.intersection(w).area
            if not has(p, "building") or g.area <= 0:
                continue
            o["geoms"].append(g)
            o["c"]["buildings"] += 1
            o["c"]["with_height"] += has(p, "height")
            o["c"]["with_levels"] += has(p, "building:levels")
            o["c"]["with_roof_shape"] += has(p, "roof:shape")
            o["c"]["with_name"] += has(p, "name")
            o["btype"][p["building"]] += 1
            if has(p, "roof:shape"):
                o["roof"][p["roof:shape"]] += 1
            if has(p, "building:levels"):
                o["c"]["levels_" + str(p["building:levels"])] += 1
    ms = {k: [] for k in wins}
    for line in gzip.open(a.ms, "rt"):
        f = json.loads(line)
        x0, y0 = f["geometry"]["coordinates"][0][0]
        if not (110.34 < x0 < 110.39 and -7.83 < y0 < -7.78):
            continue
        g = transform(T, shape(f["geometry"]))
        for k, w in wins.items():
            if w.covers(g.representative_point()):
                ms[k].append((g, f["properties"].get("height")))
    gfp = globfp_rows(a.globfp) if a.globfp else []
    out = {}
    for k, w in wins.items():
        o = osm[k]
        geoms = o["geoms"]
        areas = np.array([g.area for g in geoms]) if geoms else np.array([0.0])
        union = unary_union([g.buffer(0) for g in geoms]) if geoms else None
        gap = [g for g, _ in ms[k] if union is None or g.buffer(0).intersection(union).area < 0.1 * g.area]
        tree = STRtree([g for g, _ in ms[k]])
        covered = sum(1 for g in geoms if sum(ms[k][j][0].intersection(g).area for j in tree.query(g)) >= 0.5 * g.area)
        msa = np.array([g.area for g, _ in ms[k]]) if ms[k] else np.array([0.0])
        out[k] = dict(
            osm=dict(o["c"]), osm_building_types=dict(o["btype"].most_common(10)), osm_roof_shapes=dict(o["roof"]),
            osm_area_m2=round(float(areas.sum())), osm_area_median_m2=round(float(np.median(areas))),
            osm_area_p90_m2=round(float(np.percentile(areas, 90))), osm_cover_of_window=round(float(areas.sum()) / w.area, 3),
            green_m2={g: round(v) for g, v in o["green"].items()},
            ms=dict(buildings=len(ms[k]), area_m2=round(float(msa.sum())), area_median_m2=round(float(np.median(msa))),
                    heights=dict(Counter("null" if h is None else ("-1" if h < 0 else "positive") for _, h in ms[k])),
                    not_in_osm=len(gap), not_in_osm_area_m2=round(sum(g.area for g in gap)),
                    not_in_osm_area_share_of_osm=round(sum(g.area for g in gap) / max(float(areas.sum()), 1), 3)),
            osm_half_covered_by_ms=covered)
        if gfp:
            inside = [(g, h) for g, h in gfp if w.covers(g.representative_point())]
            hs = np.array([h for _, h in inside]) if inside else np.array([0.0])
            ga = np.array([g.area for g, _ in inside]) if inside else np.array([0.0])
            gt = STRtree([g for g, _ in inside])
            hits = []
            for i, g in enumerate(geoms):
                for j in gt.query(g):
                    c = inside[j][0].intersection(g).area
                    if c / (g.area + inside[j][0].area - c) >= 0.65:
                        hits.append((i, int(j)))
            li, rj = Counter(i for i, _ in hits), Counter(j for _, j in hits)
            pairs = [(i, j) for i, j in hits if li[i] == rj[j] == 1]
            out[k]["globfp"] = dict(buildings=len(inside), area_m2=round(float(ga.sum())), area_median_m2=round(float(np.median(ga))),
                                    height_median_m=round(float(np.median(hs)), 1),
                                    height_p10_p90_m=[round(float(np.percentile(hs, 10)), 1), round(float(np.percentile(hs, 90)), 1)],
                                    osm_one_to_one_iou065=len(pairs))
    print(json.dumps(dict(centre=dict(lon=LON, lat=LAT), crs="EPSG:32749", pbf=a.pbf.name, ms=a.ms.name, results=out), indent=1))


if __name__ == "__main__":
    main()
