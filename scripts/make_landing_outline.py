"""Outline of Romania for the landing map (brief 96).

Source: the pinned GISint layer `uat-ancpi` (ANCPI, UAT limits, CC BY 4.0, data.gov.ro). The script dissolves the 3186 UAT
polygons into one shape, closes slivers, simplifies it and writes rings of [lon, lat] with 2 decimals (about 1 km) to
viewer/public/landing-outline.json. The viewer projects them with the same function as the dots.

Run: /Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline/bin/python scripts/make_landing_outline.py
"""
import json, sys
from pathlib import Path
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

SRC = Path('/Volumes/geana/NAS-devbox/3d-cities/sources/layers/uat-ancpi.ro.20261221.geojson')
OUT = Path(__file__).resolve().parent.parent / 'viewer' / 'public' / 'landing-outline.json'
TOL = float(sys.argv[1]) if len(sys.argv) > 1 else 0.012  # degrees, about 1.3 km
MIN_AREA = 0.01  # square degrees: drops islets (the Danube delta keeps its main body)

fc = json.load(open(SRC))
geoms = [shape(f['geometry']).buffer(0) for f in fc['features']]
u = unary_union([g.buffer(0.0005) for g in geoms]).buffer(-0.0005)
u = u.simplify(TOL, preserve_topology=True)
polys = [u] if u.geom_type == 'Polygon' else list(u.geoms)
rings = []
for p in polys:
    if p.area < MIN_AREA:
        continue
    rings.append([[round(x, 2), round(y, 2)] for x, y in p.exterior.coords])  # holes (enclaves) are dropped
doc = {
    'source': 'ANCPI, Unități administrativ-teritoriale (INSPIRE AU), data.gov.ro, CC BY 4.0; pinned layer uat-ancpi.ro.20261221',
    'licence': 'CC BY 4.0',
    'script': 'scripts/make_landing_outline.py',
    'rings': rings,
}
OUT.write_text(json.dumps(doc, separators=(',', ':'), ensure_ascii=False))
print(OUT, OUT.stat().st_size, 'bytes', sum(len(r) for r in rings), 'points', len(rings), 'rings')
