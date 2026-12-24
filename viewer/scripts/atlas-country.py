"""The country map of the start page: borders of Romania and its counties from OSM -> src/country.json (km in EPSG:3844, y to the south).
Input: osmium tags-filter romania-latest.osm.pbf r/admin_level=2,4 | osmium export (geojsonseq). Usage: python scripts/atlas-country.py adm.geojsonseq
"""
import json
import sys
from pathlib import Path

from pyproj import Transformer
from shapely import line_merge, set_precision, simplify, unary_union
from shapely.geometry import shape
from shapely.ops import polygonize, transform

to = Transformer.from_crs(4326, 3844, always_xy=True).transform
counties = []
for line in open(sys.argv[1], encoding="utf-8"):
    f = json.loads(line.strip("\x1e\n"))
    if f["properties"].get("admin_level") == "4" and str(f["properties"].get("ISO3166-2", "")).startswith("RO-"):
        counties.append(set_precision(transform(to, shape(f["geometry"])), 1))
assert len(counties) == 42, len(counties)
lines = simplify(line_merge(unary_union([c.boundary for c in counties])), 1800)
land = max(polygonize(unary_union(lines).geoms), key=lambda p: p.area)
land = max(getattr(unary_union(list(polygonize(unary_union(lines)))), "geoms", [unary_union(list(polygonize(unary_union(lines))))]), key=lambda p: p.area)
inner = line_merge(unary_union(lines).difference(land.exterior.buffer(50)))
path = lambda c: "M" + "L".join(f"{x / 1000:.1f} {-y / 1000:.1f}" for x, y in c)
out = {"box": [round(v / 1000, 1) for v in (land.bounds[0], -land.bounds[3], land.bounds[2], -land.bounds[1])], "land": path(land.exterior.coords[:-1]) + "Z", "counties": "".join(path(g.coords) for g in getattr(inner, "geoms", [inner]) if g.length > 3000)}
p = Path(__file__).parent.parent / "src" / "country.json"
p.write_text(json.dumps(out))
print(out["box"], p.stat().st_size, "bytes")
for n, lon, lat in (("m:castelul-bran", 25.3672, 45.5149), ("m:biertan", 24.5214, 46.1350)):
    print(n, [round(v / 1000, 1) for v in to(lon, lat)])
