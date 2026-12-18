"""T03: counts and lengths of the routes read by pipeline/trails.py against the T01 survey, for the 6 km window of T01 and the 7 km scene.
Usage (in pipeline/, with the shared environment): python ../scripts/trails/t03_counts.py CROP.osm SURVEY.json
Terrain is flat here: only 2D lengths and counts are compared."""
import json
import sys

import numpy as np

from pipeline import trails
from pipeline.features import read_osm
from pipeline.terrain import Terrain

crop, survey = sys.argv[1], json.load(open(sys.argv[2]))
raw = read_osm(crop, 25.5580, 45.5800)
terrain = Terrain(3500.0, 20.0, np.zeros((351, 351)), 0.0)
t01 = {r["id"]: r for kind in ("hiking", "ski") for r in survey["routes"][kind]["rows"]}
for half in (3000.0, 3500.0):
    out = trails.build(trails.collect(raw, half), terrain, 0.0)
    routes, lines = out["routes"]["routes"], out["routes"]["lines"]
    hik = {k: r for k, r in routes.items() if r["kind"] == "hiking"}
    ski = {k: r for k, r in routes.items() if r["kind"] == "piste" and k.startswith("relation/")}
    print(f"\n== window {2 * half / 1000:.0f} km: hiking relations {len(hik)}, ski relations {len(ski)}, piste ways {sum(ln['kind'] == 'piste' for ln in lines.values())}, "
          f"lift lines {sum(ln['kind'] == 'lift' for ln in lines.values())}, pylons {sum(lf['n_pylon'] for _, lf in out['lifts'])}, "
          f"places {dict((k, sum(p['kind'] == k for p in out['places']['places'])) for k in ('peak', 'saddle', 'hut', 'spring', 'viewpoint', 'cave', 'station', 'parking'))}")
    hiking_lines_km = sum(ln["len_m"] for ln in lines.values() if ln["kind"] == "hiking") / 1000
    print(f"hiking line length {hiking_lines_km:.1f} km (T01: 60.8 km of unique way length in the 6 km window; 93.7 km counted for each relation)")
    print(f"sum of hiking route len_m {sum(r['len_m'] for r in hik.values()) / 1000:.1f} km")
    if half == 3000.0:
        print("id          T01 km   mine km   diff %   name")
        for k, r in sorted(hik.items()) + sorted(ski.items()):
            rid = int(k.split("/")[1])
            a = t01.get(rid)
            if a is None:
                print(f"{rid:<11d} {'-':>7}  {r['len_m'] / 1000:8.2f}   (not in T01)  {r['name']}")
            else:
                d = 100 * (r["len_m"] / 1000 - a["inside_km"]) / a["inside_km"]
                print(f"{rid:<11d} {a['inside_km']:7.2f}  {r['len_m'] / 1000:8.2f}  {d:7.1f}   {r['name']}")
        missing = [r["name"] for rid, r in t01.items() if f"relation/{rid}" not in routes]
        print("in T01, not in mine:", missing)
