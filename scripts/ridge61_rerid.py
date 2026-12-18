"""Brief 61: recompute the `ridges` of a dump with the midpoint rule of ridge61_dump.ridge_edges, from the stored triangles.
Usage (in pipeline/): python ../scripts/ridge61_rerid.py DIR TOWN..."""
import sys, pickle
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ridge61_dump as d

if __name__ == "__main__":
    for t in sys.argv[2:]:
        p = Path(sys.argv[1]) / f"{t}.pkl"
        data = pickle.load(open(p, "rb"))
        for r in data["rows"]:
            r["ridges"] = d.ridge_edges(SimpleNamespace(poly=r["poly"], roofs=r["tris"]))
        pickle.dump(data, open(p, "wb"))
        print(t, sum(1 for r in data["rows"] if r["ridges"]), "with ridges")
