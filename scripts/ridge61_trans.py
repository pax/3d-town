"""Brief 61: transitions of the angle to the photo ridge for the changed confident roofs. Usage (in pipeline/): python ../scripts/ridge61_trans.py DIR TOWN..."""
import sys, csv, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ridge61_compare as c

if __name__ == "__main__":
    import pickle
    d = Path(sys.argv[1])
    cnt = collections.Counter()
    for t in sys.argv[2:]:
        a = {int(r["fid"]): r for r in pickle.load(open(c.W61 / "dump-before" / f"{t}.pkl", "rb"))["rows"]}
        b = {int(r["fid"]): r for r in pickle.load(open(d / f"{t}.pkl", "rb"))["rows"]}
        ma, mb = c.load(c.W61 / "dump-before" / f"{t}_meas.csv"), c.load(d / f"{t}_meas.csv")
        for f, r in ma.items():
            if f not in mb or f not in b or c.same(a[f], b[f]) or not (r["n_px"] >= 80 and r["t_coh"] is not None and r["t_coh"] >= 0.4):
                continue
            x, y = r["t_diff"], mb[f]["t_diff"]
            bin_ = lambda v: "ok(<30)" if v < 30 else ("mid" if v < 60 else "off(>=60)")
            cnt[(bin_(x), bin_(y))] += 1
    for k, v in sorted(cnt.items()):
        print(k, v)
