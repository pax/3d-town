"""Brief 47: run a build up to the aerial green step, pickle its inputs (footprints, masks, OSM trees), then stop.
usage (in pipeline/): python ../scripts/crowns47/dump_inputs.py <town> <out.pkl>. Writes nothing into the release."""
import pickle, sys, tempfile
import shapely


class Stop(Exception):
    pass


def main(town, out):
    from pipeline import aerial_green, build
    def fake(cfg, tid, e0, n0, half, buildings, geoms, osm_trees):
        polys = [b.poly for b in buildings]
        pickle.dump({"cfg": cfg, "tid": tid, "e0": e0, "n0": n0, "half": half, "buildings": [shapely.to_wkb(p) for p in polys],
                     "geoms": {k: (shapely.to_wkb(v) if v is not None else None) for k, v in geoms.items()},
                     "osm_trees": list(osm_trees)}, open(out, "wb"))
        raise Stop()
    aerial_green.apply = fake
    with tempfile.TemporaryDirectory(dir="/Volumes/geana/NAS-devbox/3d-cities/work/crowns-47") as d:
        try:
            build.build_town(f"../towns/{town}/town.yaml", d)
        except Stop:
            print("dumped", town)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
