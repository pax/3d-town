"""Brief 53: the shift field that the build would use, per town (what the pipeline code gives, with the block table). Usage: OUTDIR town..."""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from shift53_measure import load, BASE
from pipeline import aerial


def main(out, towns):
    res = {}
    for tid in towns:
        cfg, rings, e0, n0 = load(tid)
        gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
        if gain:
            aerial.GRADE[tid] = gain
        ortho = aerial.Ortho(tid)
        fit = json.loads((BASE / tid / "manifest.json").read_text())["stats"]["aerial"]["fit"]
        sc = (fit["dx"], fit["dy"])
        tr = []
        f = aerial.fit_field(ortho, rings, e0, n0, sc, trace=tr)
        used = np.array([t["used"] for t in tr]) - sc
        acc = [t for t in tr if t["why"] is None]
        accd = np.array([[t["dx"] - sc[0], t["dy"] - sc[1]] for t in acc]) if acc else np.zeros((0, 2))
        r = dict(scene=sc, field=bool(f), blocks=len(tr), accepted=len(acc),
                 refused=[t["why"] for t in tr if t["why"]].__len__(),
                 max_accepted_diff=float(np.hypot(*accd.T).max()) if len(acc) else None,
                 max_field_diff=float(np.hypot(*used.T).max()), trace=tr, field_stats=f.to_stats() if f else None)
        res[tid] = r
        print(tid, "scene", sc, "field", r["field"], "blocks", r["blocks"], "accepted", r["accepted"],
              "max accepted diff %s max field diff %.2f" % (None if r["max_accepted_diff"] is None else round(r["max_accepted_diff"], 2), r["max_field_diff"]), flush=True)
    Path(out).write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
