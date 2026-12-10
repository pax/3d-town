# /// script
# requires-python = ">=3.12"
# dependencies = ["pyarrow", "shapely>=2", "pyproj"]
# ///
"""Measure data coverage of Romanian town centres: OSM, EUBUCCO v0.2, LiDAR zones,
Urban Atlas 2021 and heritage models.

For each city, the script takes a 1 x 1 km window (EPSG:3035) around a centre from OSM:
the named main square (place=square, or a pedestrian area) when the CITIES table names
one and OSM has it within 3 km of the place node, else the place=city|town node. In the
window it counts OSM buildings and their height tags, EUBUCCO buildings and heights, and
EUBUCCO footprints that OSM lacks. It matches OSM outlines without height or levels to
EUBUCCO with the rule of scripts/audit_heights.py (IoU >= 0.65 in EPSG:3035, unique both
ways, closed ways only).

Needs osmium-tool on PATH and Python 3.12 with pyarrow, shapely 2 and pyproj (through uv):
  export UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-10
  export UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache
  uv venv $UV_PROJECT_ENVIRONMENT --python 3.12
  uv pip install --python $UV_PROJECT_ENVIRONMENT/bin/python pyarrow shapely pyproj
  $UV_PROJECT_ENVIRONMENT/bin/python scripts/coverage_matrix.py --pbf PBF --eubucco DIR [DIR ...] \
      --work DIR [--lidar-dir DIR] [--debug] > docs/evidence/coverage-matrix.json

--eubucco is a list of directories; every RO*.parquet in them is read once.
--region-summary prints only whole-file counts per EUBUCCO region (needs --eubucco only).
--lidar-dir holds the RO-LiDAR zone layers; the script fetches them when they are absent.
The Urban Atlas 2021 product list comes from the Copernicus Data Space catalogue (no login);
the script saves it in --work and reuses the saved copy. The same holds for the Sketchfab
search of models by the Institutul National al Patrimoniului (account "cimec").
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import re
import subprocess
import sys
import unicodedata
import urllib.parse
import urllib.request
import warnings

import pyarrow.compute as pc
import pyarrow.parquet as pq
from pyproj import Transformer
from shapely import STRtree, box, from_wkb
from shapely.geometry import shape
from shapely.ops import transform, unary_union

warnings.filterwarnings("ignore", category=DeprecationWarning)
TO_3035 = Transformer.from_crs(4326, 3035, always_xy=True).transform
TO_4326 = Transformer.from_crs(3035, 4326, always_xy=True).transform
HALF = 500.0          # half side of the window, metres
IOU = 0.65            # match rule of audit_heights.py
CAND_BUFFER = 100.0   # EUBUCCO candidates up to 100 m outside the window (as audit_heights.py)
GAP_OVERLAP = 0.10    # EUBUCCO footprint counts as "not in OSM" below 10 % overlap

# (id, OSM name of the place node, role, OSM name of the main square or None)
# Role and square names are the author's choice; the coordinates come from OSM.
CITIES = [
    ("alba-iulia", "Alba Iulia", "county seat", None),
    ("alexandria", "Alexandria", "county seat", None),
    ("arad", "Arad", "county seat", None),
    ("bacau", "Bacău", "county seat", None),
    ("baia-mare", "Baia Mare", "county seat", "Piața Libertății"),
    ("bistrita", "Bistrița", "county seat", "Piața Centrală"),
    ("botosani", "Botoșani", "county seat", None),
    ("braila", "Brăila", "county seat", None),
    ("brasov", "Brașov", "county seat", "Piața Sfatului"),
    ("bucuresti", "București", "capital", None),
    ("buftea", "Buftea", "county seat", None),
    ("buzau", "Buzău", "county seat", None),
    ("calarasi", "Călărași", "county seat", None),
    ("cluj-napoca", "Cluj-Napoca", "county seat", "Piața Unirii"),
    ("constanta", "Constanța", "county seat", "Piața Ovidiu"),
    ("craiova", "Craiova", "county seat", None),
    ("deva", "Deva", "county seat", None),
    ("drobeta-turnu-severin", "Drobeta-Turnu Severin", "county seat", None),
    ("focsani", "Focșani", "county seat", None),
    ("galati", "Galați", "county seat", None),
    ("giurgiu", "Giurgiu", "county seat", None),
    ("iasi", "Iași", "county seat", "Piața Unirii"),
    ("miercurea-ciuc", "Miercurea Ciuc", "county seat", None),
    ("oradea", "Oradea", "county seat", "Piața Unirii"),
    ("piatra-neamt", "Piatra-Neamț", "county seat", None),
    ("pitesti", "Pitești", "county seat", None),
    ("ploiesti", "Ploiești", "county seat", None),
    ("ramnicu-valcea", "Râmnicu Vâlcea", "county seat", None),
    ("resita", "Reșița", "county seat", None),
    ("satu-mare", "Satu Mare", "county seat", "Piața Libertății"),
    ("sfantu-gheorghe", "Sfântu Gheorghe", "county seat", None),
    ("sibiu", "Sibiu", "county seat", "Piața Mare"),
    ("slatina", "Slatina", "county seat", None),
    ("slobozia", "Slobozia", "county seat", None),
    ("suceava", "Suceava", "county seat", None),
    ("targoviste", "Târgoviște", "county seat", None),
    ("targu-jiu", "Târgu Jiu", "county seat", None),
    ("targu-mures", "Târgu Mureș", "county seat", "Piața Trandafirilor"),
    ("timisoara", "Timișoara", "county seat", "Piața Unirii"),
    ("tulcea", "Tulcea", "county seat", None),
    ("vaslui", "Vaslui", "county seat", None),
    ("zalau", "Zalău", "county seat", None),
    ("aiud", "Aiud", "other", None),
    ("barlad", "Bârlad", "other", None),
    ("blaj", "Blaj", "other", None),
    ("campulung", "Câmpulung", "other", None),
    ("campulung-moldovenesc", "Câmpulung Moldovenesc", "other", None),
    ("caransebes", "Caransebeș", "other", None),
    ("cisnadie", "Cisnădie", "other", None),
    ("curtea-de-arges", "Curtea de Argeș", "other", None),
    ("dej", "Dej", "other", None),
    ("fagaras", "Făgăraș", "other", None),
    ("gherla", "Gherla", "other", None),
    ("hunedoara", "Hunedoara", "other", None),
    ("lugoj", "Lugoj", "other", None),
    ("medias", "Mediaș", "other", "Piața Regele Ferdinand"),
    ("odorheiu-secuiesc", "Odorheiu Secuiesc", "other", None),
    ("orastie", "Orăștie", "other", None),
    ("radauti", "Rădăuți", "other", None),
    ("rasnov", "Râșnov", "other", None),
    ("roman", "Roman", "other", None),
    ("sebes", "Sebeș", "other", None),
    ("sighetu-marmatiei", "Sighetu Marmației", "other", None),
    ("sighisoara", "Sighișoara", "other", "Piața Cetății"),
    ("sinaia", "Sinaia", "other", None),
    ("turda", "Turda", "other", None),
]

LIDAR_BASE = "https://services9.arcgis.com/Q2Kmg0bQDn3rySgn/arcgis/rest/services"
LIDAR_LAYERS = ["0.5_m", "Ro_1m_Integral", "Ro_1m_Agregare5m", "2_m", "5m", "ANCPI_MNT"]

DEBUG = False


def log(*args):
    if DEBUG:
        print(*args, file=sys.stderr, flush=True)


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(*cmd):
    log("run", " ".join(map(str, cmd)))
    subprocess.run(list(map(str, cmd)), check=True, stdout=subprocess.DEVNULL)


def features(path):
    """Read an osmium geojsonseq file."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip("\x1e\n ")
            if line:
                yield json.loads(line)


def centres(pbf, work):
    """Place nodes and named squares from OSM, projected to EPSG:3035."""
    run("osmium", "tags-filter", "-O", "-o", work / "centres.osm.pbf", pbf,
        "n/place=city,town", "nwr/place=square", "wr/highway=pedestrian")
    run("osmium", "export", "-O", "-f", "geojsonseq", "--add-unique-id=type_id",
        work / "centres.osm.pbf", "-o", work / "centres.geojsonseq")
    places, squares = {}, []
    for f in features(work / "centres.geojsonseq"):
        p = f["properties"]
        geom = transform(TO_3035, shape(f["geometry"]))
        if p.get("place") in ("city", "town") and f["id"].startswith("n"):
            places.setdefault(p.get("name"), []).append((f["id"], geom, p.get("population")))
        elif p.get("name") and (p.get("place") == "square" or
                                (p.get("highway") == "pedestrian" and geom.area > 0)):
            squares.append((f["id"], p["name"], geom.representative_point() if geom.area else geom.centroid))
    out = {}
    for cid, name, role, square in CITIES:
        found = places.get(name, [])
        if not found:
            out[cid] = None
            continue
        # Two place nodes with one name: take the larger population.
        node_id, node, _ = max(found, key=lambda r: int(r[2]) if (r[2] or "").isdigit() else 0)
        entry = dict(place_node=node_id, place_nodes_with_name=len(found), source="place node",
                     point=node)
        if square:
            near = [(s[2].distance(node), s) for s in squares if s[1] == square and s[2].distance(node) < 3000]
            if near:
                dist, (sid, _, pt) = min(near, key=lambda r: r[0])
                entry.update(source="square", square=square, square_id=sid, point=pt,
                             square_to_place_node_m=round(dist))
            else:
                entry["square_not_found"] = square
        out[cid] = entry
    return out


def extract_osm(pbf, work, wins):
    """One osmium pass: a small PBF per city, then GeoJSON features."""
    config = {"directory": str(work / "osm"), "extracts": []}
    (work / "osm").mkdir(exist_ok=True)
    for cid, win in wins.items():
        lon0, lat0, lon1, lat1 = transform(TO_4326, win.buffer(300).envelope).bounds
        config["extracts"].append(dict(output=cid + ".osm.pbf", output_format="pbf",
                                       bbox=[lon0, lat0, lon1, lat1]))
    (work / "extracts.json").write_text(json.dumps(config))
    run("osmium", "extract", "-O", "-s", "smart", "-c", work / "extracts.json", pbf)
    for cid in wins:
        run("osmium", "export", "-O", "-f", "geojsonseq", "--add-unique-id=type_id",
            work / "osm" / (cid + ".osm.pbf"), "-o", work / "osm" / (cid + ".geojsonseq"))


def has(tags, key):
    return tags.get(key) not in (None, "", "no")


def osm_window(path, win):
    buildings, ways_missing, counts = [], [], Counter()
    for f in features(path):
        tags = f["properties"]
        try:
            geom = transform(TO_3035, shape(f["geometry"]))
        except Exception:
            counts["geometry_errors"] += 1
            continue
        pt = geom.representative_point() if geom.area else geom.centroid
        if not win.covers(pt):
            continue
        if any(k.lower() == "ref:ro:lmi" for k in tags):
            counts["lmi_objects"] += 1
        if has(tags, "wikidata"):
            counts["wikidata_objects"] += 1
        if has(tags, "building:part") and geom.area > 0:
            counts["building_parts"] += 1
        if not has(tags, "building") or geom.area <= 0:
            continue
        # osmium area ids: "a" + 2 * way id, or "a" + 2 * relation id + 1.
        kind = "relations" if int(f["id"][1:]) % 2 else "ways"
        if geom.geom_type == "MultiPolygon" and len(geom.geoms) == 1:
            geom = geom.geoms[0]
        counts["buildings"] += 1
        counts["buildings_" + kind] += 1
        h, lv = has(tags, "height"), has(tags, "building:levels")
        counts["with_height"] += h
        counts["with_levels"] += lv
        counts["with_height_or_levels"] += h or lv
        counts["with_roof_shape"] += has(tags, "roof:shape")
        counts["with_lmi"] += any(k.lower() == "ref:ro:lmi" for k in tags)
        buildings.append(geom)
        if kind == "ways" and not (h or lv) and geom.is_valid and geom.geom_type == "Polygon":
            ways_missing.append(geom)
    counts["buildings_area_m2"] = round(sum(g.area for g in buildings))
    return dict(counts), buildings, ways_missing


def eubucco_scan(files, wins):
    """One pass over each region file; keep rows near any window."""
    rows = {cid: [] for cid in wins}
    regions = {cid: Counter() for cid in wins}
    cols = ["bbox", "geometry", "height", "height_source", "geometry_source", "region_id",
            "height_confidence_lower", "height_confidence_upper"]
    zones = {cid: win.buffer(CAND_BUFFER).bounds for cid, win in wins.items()}
    for path in files:
        log("scan", path.name)
        for batch in pq.ParquetFile(path).iter_batches(columns=cols, batch_size=65536):
            b = batch.column("bbox")
            xmin, ymin, xmax, ymax = (b.field(k) for k in ("xmin", "ymin", "xmax", "ymax"))
            for cid, (x0, y0, x1, y1) in zones.items():
                mask = pc.and_(pc.and_(pc.greater_equal(xmax, x0), pc.less_equal(xmin, x1)),
                               pc.and_(pc.greater_equal(ymax, y0), pc.less_equal(ymin, y1)))
                sub = batch.filter(mask)
                if not len(sub):
                    continue
                for r in sub.to_pylist():
                    geom = from_wkb(r["geometry"])
                    lo, hi = r["height_confidence_lower"], r["height_confidence_upper"]
                    rows[cid].append(dict(
                        geom=geom, height=float(r["height"]) if r["height"] is not None else None,
                        height_source=r["height_source"], geometry_source=r["geometry_source"],
                        width=float(hi - lo) if None not in (lo, hi) else None))
                    regions[cid][path.stem + "/" + (r["region_id"] or "?")] += 1
    return rows, regions


def match(ways, rows, win):
    """Rule of audit_heights.py: IoU >= 0.65, unique in both directions."""
    cands = [r for r in rows if r["geom"].is_valid and r["geom"].area > 0
             and r["height"] is not None and r["height"] > 0]
    tree = STRtree([r["geom"] for r in cands])
    hits, overlapping, half = [], set(), 0
    for i, way in enumerate(ways):
        covered = 0.0
        for j in tree.query(way):
            g = cands[j]["geom"]
            common = way.intersection(g).area
            covered += common
            if common > 0:
                overlapping.add(i)
            if common / (way.area + g.area - common) >= IOU:
                hits.append((i, j))
        half += covered >= 0.5 * way.area
    left = Counter(i for i, _ in hits)
    right = Counter(j for _, j in hits)
    pairs = [cands[j] for i, j in hits if left[i] == right[j] == 1]
    return dict(eligible_closed_ways=len(ways), any_positive_overlap=len(overlapping),
                matched=len(pairs),
                # Not the pipeline rule: ways whose area is at least half covered by
                # EUBUCCO polygons with a height (an area-weighted transfer could use them).
                half_covered=half,
                match_rate=round(len(pairs) / len(ways), 3) if ways else None,
                median_matched_height_m=round(median(p["height"] for p in pairs), 1) if pairs else None)


def eubucco_window(rows, win, osm_buildings):
    inside = [r for r in rows if win.covers(r["geom"].representative_point())]
    heights = [r["height"] for r in inside if r["height"] is not None and r["height"] > 0]
    widths = [r["width"] for r in inside if r["width"] is not None]
    union = unary_union([g.buffer(0) for g in osm_buildings]) if osm_buildings else None
    gap = [r for r in inside if union is None or
           r["geom"].buffer(0).intersection(union).area < GAP_OVERLAP * r["geom"].area]
    return dict(
        buildings=len(inside),
        with_positive_height=len(heights),
        median_height_m=round(median(heights), 1) if heights else None,
        median_interval_width_m=round(median(widths), 1) if widths else None,
        height_source=dict(Counter(r["height_source"] for r in inside)),
        geometry_source=dict(Counter(r["geometry_source"] for r in inside)),
        buildings_area_m2=round(sum(r["geom"].area for r in inside)),
        not_in_osm=len(gap),
        not_in_osm_area_m2=round(sum(r["geom"].area for r in gap)),
        not_in_osm_geometry_source=dict(Counter(r["geometry_source"] for r in gap)),
    )


def lidar_layers(folder):
    folder.mkdir(parents=True, exist_ok=True)
    layers = {}
    for name in LIDAR_LAYERS:
        path = folder / (name + ".geojson")
        if not path.exists():
            url = f"{LIDAR_BASE}/{name}/FeatureServer/0/query?where=1%3D1&outFields=*&outSR=4326&f=geojson"
            log("fetch", url)
            with urllib.request.urlopen(url, timeout=120) as r:
                path.write_bytes(r.read())
        data = json.loads(path.read_text())
        layers[name] = dict(sha256=digest(path), features=[
            (transform(TO_3035, shape(f["geometry"])), f["properties"]) for f in data["features"]])
    return layers


def lidar_window(layers, win):
    out = {}
    for name, layer in layers.items():
        hits = [p for g, p in layer["features"] if g.intersects(win)]
        if name == "ANCPI_MNT":
            out["ancpi_mnt_tiles"] = sorted(p.get("TILE") for p in hits)
        else:
            full = any(g.covers(win) for g, _ in layer["features"])
            out[name] = "covers" if full else ("partial" if hits else "none")
    return out


ODATA = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products?"
UA_PRODUCTS = {"building_block_height_2021": "UA_BBH_S2021", "street_tree_layer_2021": "UA_STL_S2021"}


def fold(name):
    """'Drobeta-Turnu Severin' -> 'DROBETA_TURNU_SEVERIN' (Urban Atlas file names)."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]+", "_", plain.upper()).strip("_")


def urban_atlas(work):
    """Romanian Urban Atlas 2021 products listed in the Copernicus Data Space catalogue."""
    path = work / "urban_atlas_catalogue.json"
    if not path.exists():
        found = {}
        for key, prefix in UA_PRODUCTS.items():
            query = urllib.parse.urlencode({
                "$filter": f"Collection/Name eq 'CLMS' and contains(Name,'{prefix}') and contains(Name,'_RO')",
                "$top": "200"})
            log("fetch", ODATA + query)
            with urllib.request.urlopen(ODATA + query, timeout=120) as r:
                rows = json.load(r)["value"]
            found[key] = sorted(p["Name"] for p in rows if re.search(r"_RO\d{3}L\d_", p["Name"]))
        path.write_text(json.dumps(found, indent=1))
    found = json.loads(path.read_text())
    by_city = {}
    for key, names in found.items():
        for n in names:
            m = re.search(r"_(RO\d{3})L\d_(.+?)_03035_", n)
            by_city.setdefault(m.group(2), {})[key] = dict(fua=m.group(1), product=n)
    return by_city, digest(path), {k: len(v) for k, v in found.items()}


SKETCHFAB = "https://api.sketchfab.com/v3/search?"
INP_ACCOUNT = "cimec"   # Institutul National al Patrimoniului on Sketchfab


def heritage_models(work, cities):
    """INP models on Sketchfab whose name contains the city name (search API, no login)."""
    path = work / "sketchfab_cimec.json"
    cache = json.loads(path.read_text()) if path.exists() else {}
    for cid, name, _, _ in cities:
        if cid in cache:
            continue
        found, url = [], SKETCHFAB + urllib.parse.urlencode(
            {"type": "models", "user": INP_ACCOUNT, "q": name, "count": 24})
        for _ in range(10):   # at most 240 results per city
            log("fetch", url)
            with urllib.request.urlopen(url, timeout=60) as r:
                page = json.load(r)
            found += [dict(name=m["name"], uid=m["uid"],
                           licence=(m.get("license") or {}).get("label"),
                           downloadable=m.get("isDownloadable"))
                      for m in page.get("results", [])]
            url = page.get("next")
            if not url:
                break
        cache[cid] = found
        path.write_text(json.dumps(cache, indent=1, ensure_ascii=False))
    def plain(text):
        return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()

    out = {}
    for cid, name, _, _ in cities:
        # Case-sensitive, so "roman" (adjective) does not count for Roman; "jud. Sibiu" is the county.
        words = "|".join(map(re.escape, {plain(name), plain(name).upper()}))
        pattern = re.compile(rf"(?<!jud\. )\b({words})\b")
        hits = [m for m in cache[cid] if pattern.search(plain(m["name"]))]
        out[cid] = dict(models=len(hits), cc_by=sum(m["licence"] == "CC Attribution" for m in hits),
                        examples=[m["name"] for m in hits[:5]])
    return out, digest(path)


READY_SHARE, READY_GAP, STEP_SHARE, STEP_GAP, MIN_BUILDINGS = 0.90, 0.05, 0.60, 0.15, 150


def readiness(osm, m, eub):
    """Rule calibrated on the two towns that build today (Brașov, Sibiu)."""
    n = osm.get("buildings", 0)
    if n < MIN_BUILDINGS:
        return "blocked", f"fewer than {MIN_BUILDINGS} OSM buildings in the window"
    share = (osm.get("with_height_or_levels", 0) + m["matched"]) / n
    gap = eub["not_in_osm_area_m2"] / max(osm.get("buildings_area_m2", 0), 1)
    if share >= READY_SHARE and gap <= READY_GAP:
        return "ready", None
    if share >= STEP_SHARE and gap <= STEP_GAP:
        return "one step", ("height share below 0.90" if share < READY_SHARE
                            else "EUBUCCO footprint area missing in OSM above 5 %")
    why = []
    if share < STEP_SHARE:
        why.append("height share below 0.60")
    if gap > STEP_GAP:
        why.append("EUBUCCO footprint area missing in OSM above 15 %")
    return "blocked", "; ".join(why)


def region_summary(files):
    """Whole-file counts per EUBUCCO region: rows, footprint source, height source."""
    out = {}
    for path in files:
        t = pq.read_table(path, columns=["geometry_source", "height_source", "floors_source"])
        out[path.stem] = dict(
            sha256=digest(path), rows=t.num_rows,
            **{c: {r["values"]: r["counts"] for r in pc.value_counts(t[c]).to_pylist()}
               for c in ("geometry_source", "height_source", "floors_source")})
    return out


def main():
    global DEBUG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pbf", type=Path)
    ap.add_argument("--eubucco", type=Path, nargs="+", required=True)
    ap.add_argument("--work", type=Path)
    ap.add_argument("--region-summary", action="store_true",
                    help="only print whole-file counts of the EUBUCCO region files")
    ap.add_argument("--lidar-dir", type=Path)
    ap.add_argument("--only", nargs="*", help="city ids (default: all)")
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    DEBUG = a.debug
    files = sorted({p for d in a.eubucco for p in d.glob("RO*.parquet")}, key=lambda p: p.name)
    if a.region_summary:
        print(json.dumps(dict(credit="EUBUCCO v0.2 (ODbL 1.0)", regions=region_summary(files)), indent=1))
        return
    if not (a.pbf and a.work):
        ap.error("--pbf and --work are required")
    a.work.mkdir(parents=True, exist_ok=True)

    cents = centres(a.pbf, a.work)
    cities = [c for c in CITIES if not a.only or c[0] in a.only]
    missing = [c[0] for c in cities if cents[c[0]] is None]
    cities = [c for c in cities if cents[c[0]] is not None]
    wins = {cid: box(p.x - HALF, p.y - HALF, p.x + HALF, p.y + HALF)
            for cid, p in ((c[0], cents[c[0]]["point"]) for c in cities)}

    extract_osm(a.pbf, a.work, wins)
    rows, regions = eubucco_scan(files, wins)
    layers = lidar_layers(a.lidar_dir or a.work / "lidar")
    ua, ua_sha, ua_counts = urban_atlas(a.work)
    models, models_sha = heritage_models(a.work, cities)

    results = {}
    for cid, name, role, _ in cities:
        win = wins[cid]
        osm, buildings, ways_missing = osm_window(a.work / "osm" / (cid + ".geojsonseq"), win)
        m = match(ways_missing, rows[cid], win)
        eub = eubucco_window(rows[cid], win, buildings)
        eub["region_files"] = dict(regions[cid])
        n = osm.get("buildings", 0)
        level, why = readiness(osm, m, eub)
        c = cents[cid]
        lon, lat = TO_4326(c["point"].x, c["point"].y)
        results[cid] = dict(
            name=name, role=role,
            centre=dict(lon=round(lon, 6), lat=round(lat, 6),
                        **{k: v for k, v in c.items() if k != "point"}),
            osm=osm, match=m, eubucco=eub, lidar_zones=lidar_window(layers, win),
            urban_atlas_2021=ua.get(fold(name), {}),
            inp_sketchfab_models=models[cid],
            height_ready_share=round((osm.get("with_height_or_levels", 0) + m["matched"]) / n, 3) if n else None,
            tag_share=round(osm.get("with_height_or_levels", 0) / n, 3) if n else None,
            footprint_gap_share=round(eub["not_in_osm"] / n, 3) if n else None,
            footprint_gap_area_share=round(eub["not_in_osm_area_m2"] / osm["buildings_area_m2"], 3)
            if osm.get("buildings_area_m2") else None,
            readiness=level, readiness_reason=why)
        log(cid, results[cid]["readiness"], results[cid]["height_ready_share"])

    info = subprocess.run(["osmium", "fileinfo", "-g", "header.option.osmosis_replication_timestamp", a.pbf],
                          capture_output=True, text=True).stdout.strip()
    print(json.dumps(dict(
        credit="© OpenStreetMap contributors (ODbL 1.0); EUBUCCO v0.2 (ODbL 1.0); "
               "RO-LiDAR GeoQuickView zone layers (ArcGIS Online, account Q2Kmg0bQDn3rySgn)",
        method=dict(window_m=2 * HALF, crs="EPSG:3035", min_iou=IOU, candidate_buffer_m=CAND_BUFFER,
                    not_in_osm_max_overlap=GAP_OVERLAP,
                    readiness_rule=dict(min_osm_buildings=MIN_BUILDINGS, ready_height_share=READY_SHARE,
                                        ready_max_gap=READY_GAP, one_step_height_share=STEP_SHARE,
                                        one_step_max_gap=STEP_GAP),
                    note="Match rates measure footprint matching in a 1 km window. They do not "
                         "measure height accuracy or citywide coverage."),
        inputs=dict(pbf=dict(path=a.pbf.name, sha256=digest(a.pbf), replication_timestamp=info),
                    eubucco={p.name: digest(p) for p in files},
                    lidar_layers={k: v["sha256"] for k, v in layers.items()},
                    urban_atlas_catalogue=dict(sha256=ua_sha, romanian_products=ua_counts),
                    sketchfab_cimec_search=dict(sha256=models_sha)),
        cities_not_found_in_osm=missing,
        results=results), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
