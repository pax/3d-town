"""Compare OSM and EUBUCCO v0.2. Requires Python 3.11+, pyarrow, pyproj, shapely 2.

Run audit_osm.py DIRECTORY first. Put RO11.parquet and RO12.parquet in DIRECTORY
using the public links in docs/height-sources.md. No raw geometries are exported.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import xml.etree.ElementTree as ET

import pyarrow.compute as pc
import pyarrow.parquet as pq
from pyproj import Transformer
from shapely import Polygon, STRtree, box, from_wkb
from shapely.ops import transform

from audit_osm import BOXES

PROJECT = Transformer.from_crs(4326, 3035, always_xy=True).transform
REGIONS = {"brasov": "RO12", "sibiu": "RO12", "oradea": "RO11"}
IOU = 0.65


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def missing_ways(path, window):
    root = ET.parse(path).getroot()
    nodes = {n.get("id"): PROJECT(float(n.get("lon")), float(n.get("lat")))
             for n in root.findall("node")}
    for way in root.findall("way"):
        tags = {t.get("k"): t.get("v") for t in way.findall("tag")}
        if tags.get("building") in (None, "", "no") or tags.get("height") or tags.get("building:levels"):
            continue
        refs = [n.get("ref") for n in way.findall("nd")]
        if len(refs) < 4 or refs[0] != refs[-1]:
            continue
        shape = Polygon([nodes[r] for r in refs])
        if shape.is_valid and shape.area > 0 and window.covers(shape.representative_point()):
            yield shape


def candidates(path, window):
    # Allow edge matches to buildings with a representative point just outside.
    x0, y0, x1, y1 = window.buffer(100).bounds
    columns = ["bbox", "geometry", "height", "height_source",
               "height_confidence_lower", "height_confidence_upper"]
    for batch in pq.ParquetFile(path).iter_batches(columns=columns):
        bounds = batch.column("bbox")
        keep_x = pc.and_(pc.greater_equal(bounds.field("xmax"), x0),
                         pc.less_equal(bounds.field("xmin"), x1))
        keep_y = pc.and_(pc.greater_equal(bounds.field("ymax"), y0),
                         pc.less_equal(bounds.field("ymin"), y1))
        batch = batch.filter(pc.and_(keep_x, keep_y))
        for i in range(len(batch)):
            geom = from_wkb(batch.column("geometry")[i].as_py())
            height, source, low, high = (batch.column(k)[i].as_py() for k in columns[2:])
            if geom.is_valid and geom.area > 0 and height is not None and height > 0:
                yield geom, float(height), source, float(high-low) if None not in (low, high) else None


def audit(folder, town):
    window = transform(PROJECT, box(*map(float, BOXES[town].split(","))))
    ways = list(missing_ways(folder / (town + ".osm"), window))
    rows = list(candidates(folder / (REGIONS[town] + ".parquet"), window))
    tree = STRtree([r[0] for r in rows])
    hits = []
    overlapping = set()
    for i, way in enumerate(ways):
        for j in tree.query(way):
            shape = rows[j][0]
            common = way.intersection(shape).area
            if common > 0:
                overlapping.add(i)
            score = common / (way.area + shape.area - common)
            if score >= IOU:
                hits.append((i, j))
    left = Counter(i for i, j in hits)
    right = Counter(j for i, j in hits)
    pairs = [rows[j] for i, j in hits if left[i] == right[j] == 1]
    widths = [r[3] for r in pairs if r[3] is not None]
    return dict(missing_closed_ways=len(ways), any_positive_overlap=len(overlapping),
                matched=len(pairs),
                height_sources=dict(Counter(r[2] for r in pairs)),
                median_height_m=median(r[1] for r in pairs) if pairs else None,
                intervals=len(widths), median_interval_width_m=round(median(widths), 2) if widths else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    folder = parser.parse_args().directory
    inputs = [t + ".osm" for t in BOXES] + ["RO11.parquet", "RO12.parquet"]
    print(json.dumps(dict(credit="EUBUCCO v0.2 and © OpenStreetMap contributors (ODbL 1.0)",
                          min_iou=IOU, sha256={k: digest(folder / k) for k in inputs},
                          results={t: audit(folder, t) for t in BOXES}), indent=2, ensure_ascii=False))
