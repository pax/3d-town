"""Brief 61: roofs changed, and the share of confident roofs 60 degrees or more off the photo ridge, before and after.
Before: work/ridge-60/<town>_meas.csv (code of main) and work/ridge-61/dump-before/<town>.pkl. After: DIR/<town>_meas.csv and DIR/<town>.pkl.
Usage (in pipeline/): python ../scripts/ridge61_compare.py DIR TOWN..."""
import sys, csv, pickle
from pathlib import Path
import numpy as np

W60 = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60")
W61 = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-61")


def load(p):
    out = {}
    for r in csv.DictReader(open(p)):
        for k in ("n_px", "t_coh", "t_diff", "s_diff", "gen_len"):
            r[k] = float(r[k]) if r[k] not in ("", "None") else None
        out[int(r["fid"])] = r
    return out


def same(ra, rb):
    if len(ra["tris"]) != len(rb["tris"]):
        return False
    return all(va.shape == vb.shape and np.allclose(va, vb, atol=1e-4) for (va, _), (vb, _) in zip(ra["tris"], rb["tris"]))


def main(d, towns):
    d = Path(d)
    tot = dict(n=0, ch=0, c0=0, b0=0, c1=0, b1=0, cc=0, cb0=0, cb1=0)
    for t in towns:
        a = {int(r["fid"]): r for r in pickle.load(open(W61 / "dump-before" / f"{t}.pkl", "rb"))["rows"]}
        b = {int(r["fid"]): r for r in pickle.load(open(d / f"{t}.pkl", "rb"))["rows"]}
        ma, mb = load(W61 / "dump-before" / f"{t}_meas.csv"), load(d / f"{t}_meas.csv")
        changed = {f for f in a if f in b and not same(a[f], b[f])}
        pitched = len(ma)
        conf = lambda r: r["n_px"] >= 80 and r["t_coh"] is not None and r["t_coh"] >= 0.4
        ca = [f for f, r in ma.items() if conf(r) and f in mb]
        off0 = sum(1 for f in ca if ma[f]["t_diff"] >= 60)
        cb = [f for f in ca if conf(mb[f])]
        off1 = sum(1 for f in ca if mb[f]["t_diff"] is not None and mb[f]["t_diff"] >= 60)
        chc = [f for f in ca if f in changed]
        o0 = sum(1 for f in chc if ma[f]["t_diff"] >= 60)
        o1 = sum(1 for f in chc if mb[f]["t_diff"] is not None and mb[f]["t_diff"] >= 60)
        print(f"{t}: pitched {pitched}, roofs changed {len(changed)} ({100 * len(changed) / max(pitched, 1):.1f}%), confident {len(ca)}: >=60 deg off before {off0} ({100 * off0 / max(len(ca), 1):.1f}%), after {off1} ({100 * off1 / max(len(ca), 1):.1f}%); "
              f"changed and confident {len(chc)}: before {o0}, after {o1}")
        for k, v in dict(n=pitched, ch=len(changed), c0=len(ca), b0=off0, b1=off1, cc=len(chc), cb0=o0, cb1=o1).items():
            tot[k] += v
    print("all:", tot)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
