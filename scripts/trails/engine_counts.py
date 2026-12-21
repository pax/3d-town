"""T01 part C: what today's feature stage does with the trail, piste and lift content of the crop.
Usage (pipeline/, PYTHONPATH set): python scripts/trails/engine_counts.py CROP.osm LON LAT HALF_M
CROP.osm is the crop that the build wrote (work/<id>/crop-*.osm)."""
import sys, collections
import shapely
from pipeline.features import read_osm, split_features
crop, lon, lat, half = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
raw = read_osm(crop, lon, lat)
f = split_features(raw, half, forest=True)
for k in ("trail_forest", "trail_green", "road", "plaza", "main_road", "forest", "green", "water", "buildings", "trees"):
    v = f[k]
    g = [x for x in v if hasattr(x, "area")]
    print(f"{k:13s} items {len(v):5d}  area {sum(x.area for x in g)/1e4:9.1f} ha")
ways = raw["ways"]
c = collections.Counter(); 
for w, (r, tg) in ways.items():
    if "piste:type" in tg or "aerialway" in tg:
        c[("piste" if "piste:type" in tg else "aerialway", tg.get("highway"), tg.get("area"), tg.get("natural") or tg.get("landuse"))] += 1
print("piste/aerialway ways in the crop by (kind, highway, area, landcover tag):", dict(c))
tf = shapely.unary_union(f["trail_forest"]); tg_ = shapely.unary_union(f["trail_green"])
print("trail_forest strip length ~ %.1f km (area/2 m), trail_green ~ %.1f km" % (tf.area / 2.0 / 1000, tg_.area / 2.0 / 1000))
