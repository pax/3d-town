"""Brief 56: roof colour audit sheet. 40 random buildings of a town with y > 300 (seed 56): photo crop with the outline at the field of today
(top row of each pair) and the new field (bottom row); the small square shows the roof colour of the release. Usage (in pipeline/): OLD_ROOT NEW_ROOT OUTPREFIX town"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load
from pipeline import aerial


def main(old, new, outp, tid):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    cfg, rings, e0, n0 = load(tid)
    gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
    if gain:
        aerial.GRADE[tid] = gain
    o = aerial.Ortho(tid)
    rel = {}
    for k, root in (("old", old), ("new", new)):
        d = Path(root) / tid
        m = json.loads((d / "manifest.json").read_text())["stats"]["aerial"]
        rel[k] = (aerial.ShiftField.from_stats(m.get("shift_field")), json.loads((d / "buildings.json").read_text())["buildings"])
    b = rel["new"][1]
    for v in b.values():        # `centroid` of buildings.json is the scene frame (x east, z south): the local north is minus z
        v["centroid"] = [v["centroid"][0], -v["centroid"][1]]
    ids = [k for k, v in b.items() if v.get("kind") == "building" and v["centroid"][1] > 300 and v.get("roof_colour") and rel["old"][1].get(k, {}).get("roof_colour")]
    import shapely
    rc = np.array([shapely.Polygon(r).centroid.coords[0] for r in rings])
    ids = [k for k in ids if np.hypot(*(rc - b[k]["centroid"]).T).min() < 6.0]       # the building has its outline in the OSM rings (not a part or a hole)
    ids = list(np.random.default_rng(56).choice(ids, 40, replace=False))
    for sheet in range(2):
        fig, axs = plt.subplots(4, 10, figsize=(20, 8.6))
        for n, k in enumerate(ids[sheet * 20:(sheet + 1) * 20]):
            cx, cy = b[k]["centroid"]
            for row, which in enumerate(("old", "new")):
                ax = axs[(n // 10) * 2 + row, n % 10]
                f = rel[which][0]
                c0, r0 = o.to_px(e0 + cx - 20, n0 + cy + 20); c1, r1 = o.to_px(e0 + cx + 20, n0 + cy - 20)
                ax.imshow(o.rgb[int(r0):int(r1), int(c0):int(c1)], extent=(cx - 20, cx + 20, cy - 20, cy + 20))
                for r in rings:
                    xy = np.asarray(r.coords)
                    if abs(xy[:, 0].mean() - cx) > 40 or abs(xy[:, 1].mean() - cy) > 40:
                        continue
                    sx, sy = f.at(xy[:, 0], xy[:, 1])
                    ax.plot(xy[:, 0] + sx, xy[:, 1] + sy, color="yellow", lw=0.8)
                ax.add_patch(plt.Rectangle((cx - 20, cy - 20), 7, 7, color=rel[which][1][k]["roof_colour"], ec="white"))
                ax.set_xlim(cx - 20, cx + 20); ax.set_ylim(cy - 20, cy + 20); ax.set_xticks([]); ax.set_yticks([])
                ax.set_title(f"#{sheet * 20 + n + 1} {k} {which} {rel[which][1][k]['roof_colour']}", fontsize=6)
        fig.tight_layout(); fig.savefig(f"{outp}_{sheet + 1}.png", dpi=70); plt.close(fig)
    json.dump([str(i) for i in ids], open(f"{outp}_ids.json", "w"))


if __name__ == "__main__":
    main(*sys.argv[1:])
