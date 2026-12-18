"""Brief 65, part A: data readiness of Saxon villages with fortified churches.

Reuses the functions of scripts/coverage_matrix.py (same window, match rule and readiness rule),
but centres the 1 x 1 km window on the fortified church (OSM object, coordinates below), not on a
place node. Adds what a village needs: building tags and sizes, the linear extent of the village,
orchards and woods, terrain relief (Copernicus GLO-30 DSM) and, with --fetch, one orthophoto window
per village (MApN RGBS42S70, 0.5 m, one request at a time) with an overlay of OSM and EUBUCCO outlines.

  export UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline UV_NO_SYNC=1
  uv run --no-project python scripts/villages65.py --pbf SOURCES/romania-latest.osm.pbf \
      --eubucco SOURCES/RO12.parquet --dem DIR [DIR ...] --work WORK [--fetch] > out.json
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys
import time

import numpy as np
from pyproj import Transformer
from shapely import box
from shapely.geometry import shape
from shapely.ops import transform

sys.path.insert(0, str(Path(__file__).parent))
import coverage_matrix as cm  # noqa: E402

TO_3035 = Transformer.from_crs(4326, 3035, always_xy=True).transform
T3035_3844 = Transformer.from_crs(3035, 3844, always_xy=True).transform
T3035_4326 = Transformer.from_crs(3035, 4326, always_xy=True).transform

# (id, name, UNESCO 1993/1999 site, OSM object of the fortified church, lon, lat)
CHURCHES = [
    ("biertan", "Biertan", True, "w248435811", 24.52138, 46.135193),
    ("viscri", "Viscri", True, "n441159206", 25.088581, 46.054861),
    ("prejmer", "Prejmer", True, "w266834556", 25.773764, 45.722005),
    ("saschiz", "Saschiz", True, "n394138735", 24.96016, 46.194158),
    ("calnic", "Câlnic", True, "w289450183", 23.660365, 45.88907),
    ("valea-viilor", "Valea Viilor", True, "w532169163", 24.277231, 46.083211),
    ("darjiu", "Dârjiu", True, "w289452515", 25.199069, 46.20212),
    ("malancrav", "Mălâncrav", False, "n1907412111", 24.647128, 46.109873),
    ("copsa-mare", "Copșa Mare", False, "w313221883", 24.549849, 46.133259),
    ("richis", "Richiș", False, "w231072657", 24.480593, 46.097208),
    ("alma-vii", "Alma Vii", False, "w342712447", 24.433919, 46.047984),
    ("cincsor", "Cincșor", False, "w123455430", 24.834652, 45.836385),
    ("harman", "Hărman", False, "n903735896", 25.684839, 45.715478),
    ("cisnadioara", "Cisnădioara", False, "w30795433", 24.112145, 45.702991),
    ("mesendorf", "Meșendorf", False, "n3497003621", 24.979845, 46.090657),
]
HALF = 500.0
REACH = 1500.0      # village extent: buildings up to 1.5 km from the church


def extras(path, win, church):
    """Building tags and sizes in the window; linear extent of the buildings within REACH; green areas."""
    tags_c, sizes, pts, green = Counter(), [], [], Counter()
    trees = 0
    for f in cm.features(path):
        p = f["properties"]
        try:
            g = transform(TO_3035, shape(f["geometry"]))
        except Exception:
            continue
        rp = g.representative_point() if g.area else g.centroid
        if cm.has(p, "building") and g.area > 0:
            if rp.distance(church) <= REACH:
                pts.append((rp.x, rp.y))
            if win.covers(rp):
                tags_c[p["building"]] += 1
                sizes.append(g.area)
        if p.get("natural") == "tree" and win.covers(rp):
            trees += 1
        kind = p.get("landuse") if p.get("landuse") in ("orchard", "vineyard", "forest", "meadow", "grass", "farmland") \
            else p.get("natural") if p.get("natural") in ("wood", "scrub") else None
        if kind and g.area > 0:
            green[kind] += g.intersection(win).area
    a = np.array(pts) - (church.x, church.y)
    shape_ = {}
    if len(a) > 10:
        c = a - a.mean(0)
        w, v = np.linalg.eigh(np.cov(c.T))
        major, minor = c @ v[:, 1], c @ v[:, 0]
        q = lambda x: round(float(np.percentile(x, 95) - np.percentile(x, 5)))  # noqa: E731
        ang = math.degrees(math.atan2(v[1, 1], v[0, 1])) % 180
        inside = float(np.mean((np.abs(a[:, 0]) <= HALF) & (np.abs(a[:, 1]) <= HALF)))
        shape_ = dict(buildings_within_1500m=len(a), extent_major_5_95_m=q(major), extent_minor_5_95_m=q(minor),
                      major_axis_deg_from_east=round(ang), share_inside_1km_window=round(inside, 3))
    s = np.array(sizes) if sizes else np.array([0.0])
    return dict(building_tags=dict(tags_c.most_common(8)),
                area_m2_median=round(float(np.median(s))), area_m2_p90=round(float(np.percentile(s, 90))),
                under_40m2=int((s < 40).sum()),
                green_m2={k: round(v) for k, v in green.items()}, tree_nodes=trees, **shape_)


def relief(dems, church):
    import rasterio
    lon, lat = T3035_4326(church.x, church.y)
    for d in dems:
        for tif in Path(d).glob("Copernicus_DSM_COG_10_N*_DEM.tif"):
            with rasterio.open(tif) as r:
                b = r.bounds
                if not (b.left <= lon <= b.right and b.bottom <= lat <= b.top):
                    continue
                dlat, dlon = 500 / 111320, 500 / (111320 * math.cos(math.radians(lat)))
                win = rasterio.windows.from_bounds(lon - dlon, lat - dlat, lon + dlon, lat + dlat, r.transform)
                z = r.read(1, window=win).astype(float)
                row, col = r.index(lon, lat)
                zc = float(r.read(1, window=rasterio.windows.Window(col, row, 1, 1))[0, 0])
                # ring 100-250 m around the church: is the church on a mound?
                h, w = z.shape
                yy, xx = np.mgrid[0:h, 0:w]
                cy, cx = (row - win.row_off), (col - win.col_off)
                dist = np.hypot((yy - cy) * 30.9, (xx - cx) * 30.9 * math.cos(math.radians(lat)))
                ring = z[(dist > 100) & (dist < 250)]
                return dict(dem=tif.name, z_min=round(z.min()), z_max=round(z.max()), z_p5_p95=round(np.percentile(z, 95) - np.percentile(z, 5)),
                            church_dsm=round(zc), church_above_ring_median_m=round(zc - float(np.median(ring)), 1))
    return None


def ortho(cid, win, osm_polys, gap_polys, work):
    """One 1 km window (2000 x 2000 px at 0.5 m) from the MApN display service, and an overlay at 1 m per pixel."""
    import requests
    from PIL import Image, ImageDraw
    sys.path.insert(0, str(Path(__file__).parents[1] / "pipeline"))
    from pipeline import aerial
    bb = transform(T3035_3844, win).bounds
    bb = tuple(round(v / 0.5) * 0.5 for v in bb)
    w, h = round((bb[2] - bb[0]) / 0.5), round((bb[3] - bb[1]) / 0.5)
    out = work / "ortho" / f"{cid}.png"
    out.parent.mkdir(exist_ok=True)
    fetched = False
    if not out.exists():
        url = aerial._piece_url(bb, w, h)
        r = requests.get(url, headers={"User-Agent": aerial.CLIENT}, timeout=300)
        r.raise_for_status()
        if not r.headers.get("Content-Type", "").startswith("image/"):
            raise RuntimeError(r.text[:200])
        out.write_bytes(r.content)
        fetched = True
    im = Image.open(out).convert("RGB")
    sc = 0.5    # overlay at 1 m per pixel
    im = im.resize((int(im.width * sc), int(im.height * sc)))
    dr = ImageDraw.Draw(im)

    def px(x, y):
        return ((x - bb[0]) / 0.5 * sc, (bb[3] - y) / 0.5 * sc)
    for polys, col in ((osm_polys, (255, 230, 0)), (gap_polys, (255, 0, 255))):
        for g in polys:
            g = transform(T3035_3844, g)
            for part in getattr(g, "geoms", [g]):
                if part.geom_type == "Polygon":
                    dr.line([px(*c) for c in part.exterior.coords], fill=col, width=1)
    im.save(work / "ortho" / f"{cid}-overlay.png")
    return dict(file=out.name, bytes=out.stat().st_size, bbox_epsg3844=list(bb), size_px=[w, h]), fetched


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pbf", type=Path, required=True)
    ap.add_argument("--eubucco", type=Path, nargs="+", required=True)
    ap.add_argument("--dem", type=Path, nargs="+", default=[])
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--fetch", action="store_true")
    a = ap.parse_args()
    a.work.mkdir(parents=True, exist_ok=True)
    pts = {cid: TO_3035(lon, lat) for cid, _, _, _, lon, lat in CHURCHES}
    wins = {cid: box(x - HALF, y - HALF, x + HALF, y + HALF) for cid, (x, y) in pts.items()}
    big = {cid: box(x - REACH, y - REACH, x + REACH, y + REACH) for cid, (x, y) in pts.items()}
    cm.extract_osm(a.pbf, a.work, big)
    rows, regions = cm.eubucco_scan(a.eubucco, wins)
    out = {}
    from shapely.geometry import Point
    for cid, name, unesco, oid, lon, lat in CHURCHES:
        win, church = wins[cid], Point(pts[cid])
        path = a.work / "osm" / (cid + ".geojsonseq")
        osm, buildings, ways_missing = cm.osm_window(path, win)
        m = cm.match(ways_missing, rows[cid], win)
        eub = cm.eubucco_window(rows[cid], win, buildings)
        level, why = cm.readiness(osm, m, eub)
        n = osm.get("buildings", 0)
        res = dict(name=name, unesco=unesco, church_osm=oid, lon=lon, lat=lat, osm=osm, match=m, eubucco=eub,
                   height_ready_share=round((osm.get("with_height_or_levels", 0) + m["matched"]) / n, 3) if n else None,
                   footprint_gap_area_share=round(eub["not_in_osm_area_m2"] / osm["buildings_area_m2"], 3)
                   if osm.get("buildings_area_m2") else None,
                   readiness=level, readiness_reason=why, village=extras(path, win, church),
                   relief=relief(a.dem, church))
        if a.fetch:
            union = None
            gap = [r["geom"] for r in rows[cid] if win.covers(r["geom"].representative_point())]
            from shapely.ops import unary_union
            union = unary_union([g.buffer(0) for g in buildings]) if buildings else None
            gap = [g for g in gap if union is None or g.buffer(0).intersection(union).area < 0.1 * g.area]
            res["ortho"], fetched = ortho(cid, win, buildings, gap, a.work)
            if fetched:
                time.sleep(3.0)
        out[cid] = res
        print(cid, level, res["height_ready_share"], file=sys.stderr, flush=True)
    print(json.dumps(dict(credit="© OpenStreetMap contributors (ODbL 1.0); EUBUCCO v0.2 (ODbL 1.0); Copernicus DEM GLO-30; "
                                 "Ortoimagini © AIGA (MApN), CC BY 4.0",
                          method=dict(window_m=2 * HALF, centre="fortified church (OSM object)", reach_m=REACH,
                                      rule="scripts/coverage_matrix.py readiness()"),
                          pbf_sha256=cm.digest(a.pbf), results=out), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
