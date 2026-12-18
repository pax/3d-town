"""Brief 61: like ridge60_dump.py, and the roof triangles are kept (key tris) to draw the roofs.
Usage (in pipeline/): python ../scripts/ridge61_dump.py TOWN [OUTDIR]"""
import sys, pickle, math
from pathlib import Path
import numpy as np
from shapely import STRtree

ROOT = Path(__file__).resolve().parent.parent
OUT = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-61/dump-before")


class Stop(Exception):
    pass


def ridge_edges(res):      # brief 61: the midpoint rule replaces the two-ends rule of brief 60
    """Horizontal interior edges of the roof pieces of one RoofResult: [(x1, y1, x2, y2, z)] (local metres). Ridges and flat tops."""
    bnd = res.poly.boundary
    out = {}
    for v, f in res.roofs:
        cnt = {}
        for t in f:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                k = (min(a, b), max(a, b))
                cnt[k] = cnt.get(k, 0) + 1
        for (a, b), n in cnt.items():
            if n != 1:
                continue
            p, q = v[a], v[b]
            ln = float(np.hypot(*(p[:2] - q[:2])))
            if ln < 0.5 or abs(p[2] - q[2]) > max(0.02, 0.05 * ln):     # brief 61: a ridge of a skewed outline slopes by a few centimetres, up to 5 %
                continue
            from shapely.geometry import Point
            if bnd.distance(Point((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) < 0.05:     # an edge on the outline (eave). Brief 60 also dropped a ridge that runs from gable to gable (both ends on the outline)
                continue
            key = tuple(np.round([min((p[0], p[1]), (q[0], q[1]))[0], min((p[0], p[1]), (q[0], q[1]))[1], max((p[0], p[1]), (q[0], q[1]))[0], max((p[0], p[1]), (q[0], q[1]))[1]], 2))
            out[key] = (float(p[0]), float(p[1]), float(q[0]), float(q[1]), float(p[2]))
    return list(out.values())


def main(tid, outdir=OUT):
    from pipeline import roofs, aerial, build
    import os
    v = os.environ.get('RIDGE61_VARIANT')       # 'elong,fill,mode[,min long m]' for an experiment, e.g. 1.5,0.85,any; 1e9,0,both = off
    if v:
        e, f, m, *lg = v.split(',')
        roofs.DEEP_ELONG, roofs.DEEP_FILL, roofs.DEEP_MODE = float(e), float(f), m
        if lg:
            roofs.DEEP_MIN_LONG_M = float(lg[0])
    import yaml
    cap = {}
    real_build, real_apply = roofs.build, aerial.apply_roof_colour

    def apply(*a, **k):
        r = real_apply(*a, **k)
        cap["aerial"] = r
        return r

    def hook(buildings, terrain=None, cfg=None):
        results = real_build(buildings, terrain, cfg)
        polys = [r.poly for r in results]
        others = polys + list((cfg or {}).get("extra_outlines", []))
        tree = STRtree(others)
        rows = []
        for i, (b, r) in enumerate(zip(buildings, results)):
            edges = roofs.party_edges(r.poly, tree, others, i)
            rows.append(dict(tris=[(v.astype(np.float32), f.astype(np.int32)) for v, f in r.roofs], fid=b.fid, osm=b.osm, kind=b.kind, height_m=float(b.height_m), shape=r.shape, level=r.level, eave=r.eave_m, pitch=r.pitch_deg,
                             poly=r.poly, ridges=ridge_edges(r), party=[(tuple(map(float, e[0])), tuple(map(float, e[1]))) for e in edges],
                             tags=b.tags or {}, name=getattr(b, "name", None)))
        cap["rows"] = rows
        raise Stop()

    roofs.build, aerial.apply_roof_colour = hook, apply
    try:
        build.build_town(ROOT / f"towns/{tid}/town.yaml", out_dir=ROOT / "tmp" / f"ridge61-{tid}")
    except Stop:
        pass
    finally:
        roofs.build, aerial.apply_roof_colour = real_build, real_apply
    cfg = yaml.safe_load((ROOT / f"towns/{tid}/town.yaml").read_text())
    Path(outdir).mkdir(parents=True, exist_ok=True)
    with open(Path(outdir) / f"{tid}.pkl", "wb") as fh:
        pickle.dump(dict(rows=cap["rows"], aerial=cap.get("aerial"), cfg=cfg), fh)
    print(tid, len(cap["rows"]), "buildings;", sum(1 for r in cap["rows"] if r["ridges"]), "with ridges")


if __name__ == "__main__":
    main(*sys.argv[1:])
