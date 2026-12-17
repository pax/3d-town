"""Brief 53 task 4: numbers before and after for a town. Usage: python scripts/shift53_compare.py OLD_ROOT NEW_ROOT OLD_DBG NEW_DBG town...
OLD_ROOT / NEW_ROOT: folders `viewer/public/towns`. DBG: AERIAL_DEBUG_DIR of the build (JSON and masks)."""
import sys, json
from pathlib import Path
import numpy as np
from pipeline import aerial
from pipeline import aerial_green as ag


def overlap_share(dbg, tid, thr=0.2):
    """Kept crowns with more than `thr` of the disc inside the building mask (the footprints grown by 0.5 m: the same mask before and after)."""
    d = json.loads((Path(dbg) / f"{tid}.json").read_text())
    z = np.load(Path(dbg) / f"{tid}-masks.npz")
    b, c0, r0 = z["building"], int(z["c0"]), int(z["r0"])
    o = aerial.Ortho(tid)
    sh = d["shift"]
    n = bad = 0
    t = np.linspace(-1, 1, 9)
    gx, gy = np.meshgrid(t, t)
    disc = (gx ** 2 + gy ** 2) <= 1
    for x, y, r in d["trees"]:
        c, rr = o.to_px(np.asarray(x + gx[disc] * r) + d["e0"] + sh[0], np.asarray(y + gy[disc] * r) + d["n0"] + sh[1])
        ci, ri = np.floor(c - c0).astype(int), np.floor(rr - r0).astype(int)
        ok = (ci >= 0) & (ci < b.shape[1]) & (ri >= 0) & (ri < b.shape[0])
        if ok.sum() == 0:
            continue
        n += 1
        bad += (b[ri[ok], ci[ok]].mean() > thr)
    return bad, n


def main(old, new, dold, dnew, towns):
    for tid in towns:
        a = json.loads((Path(old) / tid / "manifest.json").read_text())["stats"]["aerial"]
        b = json.loads((Path(new) / tid / "manifest.json").read_text())["stats"]["aerial"]
        print(tid)
        for k in ("trusted", "fallback_neighbour", "fallback_palette"):
            print("  %-20s %5d -> %5d  (of %d)" % (k, a["by_result"][k], b["by_result"][k], b["buildings"]))
        print("  families", a["trusted_by_family"], "->", b["trusted_by_family"])
        ga, gb = a.get("trees_green", {}), b.get("trees_green", {})
        for k in ("trees_found", "trees_kept", "trees_removed_roof", "trees_removed_no_crown_zone", "green_m2_kept", "green_m2", "veg_share"):
            print("  %-28s %s -> %s" % (k, ga.get(k), gb.get(k)))
        bo = json.loads((Path(old) / tid / "buildings.json").read_text())["buildings"]
        bn = json.loads((Path(new) / tid / "buildings.json").read_text())["buildings"]
        h = lambda c: aerial.srgb_to_lab(np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]))
        both = [k for k in bn if k in bo and bn[k].get("roof_colour") and bo[k].get("roof_colour")]
        de = np.array([np.linalg.norm(h(bn[k]["roof_colour"]) - h(bo[k]["roof_colour"])) for k in both])
        print("  roof colour: %d of %d buildings differ; %d by more than 10 Lab units (a family change or a large tone change); %d of the %d by more than 25" % (
            int((de > 0).sum()), len(both), int((de > 10).sum()), int((de > 25).sum()), len(both)))
        if dold:
            print("  crowns over 20 %% on a footprint: before %d of %d, after %d of %d" % (*overlap_share(dold, tid), *overlap_share(dnew, tid)))
        if "shift_field" in b:
            f = b["shift_field"]
            print("  field cells", f["cell_m"], "nodes", len(f["dx"]), "x", len(f["dx"][0]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
