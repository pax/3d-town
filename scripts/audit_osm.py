"""Count tags in three small OSM XML map responses using only the standard library.

Run python3 scripts/audit_osm.py DIRECTORY. Existing town.osm files are read
as-is. Missing files are fetched once from the public map API. For bulk work
use a regional PBF extract. Output counts objects, including boundary overlap,
without validating values or deduplicating multipart physical buildings.
"""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

BOXES = {
    "brasov": "25.584,45.638,25.594,45.645",
    "oradea": "21.923,47.052,21.933,47.059",
    "sibiu": "24.137,45.793,24.147,45.800",
}


def audit(data, bbox):
    root = ET.fromstring(data)
    bounds = root.find("bounds")
    if bounds is None or [float(bounds.get(k)) for k in
            ("minlon", "minlat", "maxlon", "maxlat")] != list(map(float, bbox.split(","))):
        raise ValueError("Unexpected OSM map bounds")
    buildings = []
    for obj in root:
        if obj.tag not in ("way", "relation"):
            continue
        tags = {t.get("k"): t.get("v") for t in obj.findall("tag")}
        if tags.get("building") not in (None, "", "no"):
            buildings.append(tags)
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "objects": len(buildings),
        **{key: sum(bool(tags.get(key)) for tags in buildings)
           for key in ("height", "building:levels", "roof:shape")},
        "height_or_levels": sum(bool(t.get("height") or t.get("building:levels"))
                                for t in buildings),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    folder = parser.parse_args().directory
    folder.mkdir(parents=True, exist_ok=True)
    results = {}
    for town, bbox in BOXES.items():
        url = "https://api.openstreetmap.org/api/0.6/map?bbox=" + bbox
        path = folder / (town + ".osm")
        if path.exists():
            data = path.read_bytes()
        else:
            req = Request(url, headers={"User-Agent": "RomanianTownMapSample/1.0"})
            with urlopen(req, timeout=60) as response:
                data = response.read()
        results[town] = {"url": url, **audit(data, bbox)}
        if not path.exists():
            path.write_bytes(data)
    print(json.dumps({"credit": "© OpenStreetMap contributors, ODbL 1.0",
                      "terms": "https://www.openstreetmap.org/copyright",
                      "samples": results}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
