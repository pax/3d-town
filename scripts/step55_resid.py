"""Brief 55: residual of the current shift field against the 50 m strip fits at each building centroid (north shift). Usage: python scripts/step55_resid.py town"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
from pipeline.aerial import ShiftField
BASE = Path("/Users/pax/xdev/l/3d-town/viewer/public/towns")
W = Path("/Volumes/geana/NAS-devbox/3d-cities/work/step-55")

def main(tid):
    m = json.loads((BASE / tid / "manifest.json").read_text())["stats"]["aerial"]
    f = ShiftField.from_stats(m["shift_field"])
    rows = [r for r in json.loads((W / "strips_ns_50_all.json").read_text())[tid]["rows"] if not r["skip"] and r["trust"]]
    c = np.array([r["c"] for r in rows]); s = np.array([r["dy"] for r in rows])
    sm = np.array([np.median(s[max(0, i - 1):i + 2]) for i in range(len(s))])
    b = json.loads((BASE / tid / "buildings.json").read_text())["buildings"]
    xy = np.array([v["centroid"] for v in b.values() if v.get("kind") == "building"])
    xy[:, 1] = -xy[:, 1]  # centroid is [x, z] of the scene frame; z is minus the north (brief 63)
    fd = f.at(xy[:, 0], xy[:, 1])[1]; sd = np.interp(xy[:, 1], c, sm)
    r = np.abs(fd - sd)
    for lo, hi in ((-800, 100), (100, 300), (300, 800)):
        k = (xy[:, 1] >= lo) & (xy[:, 1] < hi)
        print("y %5d..%4d: %4d buildings, residual median %.2f m, over 2 m: %d, over 3 m: %d" % (lo, hi, k.sum(), np.median(r[k]), (r[k] > 2).sum(), (r[k] > 3).sum()))
    print("all: %d buildings, over 2 m: %d, over 3 m: %d" % (len(r), (r > 2).sum(), (r > 3).sum()))

if __name__ == "__main__":
    main(sys.argv[1])
