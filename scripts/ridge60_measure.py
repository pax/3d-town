"""Brief 60: photo ridge against generated ridge for every pitched generated roof of a town.
Reads work/ridge-60/<town>.pkl (from ridge60_dump.py), writes work/ridge-60/<town>_meas.csv.
Usage (in pipeline/): python ../scripts/ridge60_measure.py TOWN..."""
import sys, math, csv
import pickle
from pathlib import Path
import numpy as np
import shapely

ROOT = Path(__file__).resolve().parent.parent
OUT = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60")


def outline_features(poly, party):
    from pipeline.aerial_ridge import axis_diff, edge_angle
    if poly.geom_type != "Polygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    rect = poly.minimum_rotated_rectangle
    c = np.array(rect.exterior.coords)[:4]
    e1, e2 = c[1] - c[0], c[2] - c[1]
    l1, l2 = math.hypot(*e1), math.hypot(*e2)
    long_v = e1 if l1 >= l2 else e2
    long_a = math.degrees(math.atan2(long_v[1], long_v[0])) % 180.0
    elong = max(l1, l2) / max(min(l1, l2), 1e-6)
    pa = [edge_angle(a[0], a[1], b[0], b[1]) for a, b in party]
    pl = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in party]
    n_party = len(party)
    # party directions: the two main groups
    par_pair = False
    corner = False
    if n_party >= 2:
        for i in range(n_party):
            for j in range(i + 1, n_party):
                d = axis_diff(pa[i], pa[j])
                if d <= 20:
                    par_pair = True
                elif d >= 40:
                    corner = True
    pdir = None
    if n_party:
        from pipeline.aerial_ridge import mean_axis
        pdir = mean_axis(pa, pl)[0] if not corner or par_pair else pa[int(np.argmax(pl))]
        k = int(np.argmax(pl))
        pdir = pa[k]
    return dict(area=poly.area, elong=elong, long_axis=long_a, n_party=n_party, party_len=float(sum(pl)), party_dir=pdir,
                par_pair=par_pair, corner=corner, rect_fill=poly.area / rect.area, n_vert=len(poly.exterior.coords) - 1, perim=poly.length)


def main(towns):
    from pipeline import aerial
    from pipeline.features import to_local_transformer
    from pipeline.aerial_ridge import photo_ridge, generated_ridge, axis_diff
    for tid in towns:
        d = pickle.load(open(OUT / f"{tid}.pkl", "rb"))
        cfg, st = d["cfg"], d["aerial"] or {}
        gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
        aerial.GRADE.pop(tid, None)
        if gain:
            aerial.GRADE[tid] = gain
        ortho = aerial.Ortho(tid)
        field = aerial.ShiftField.from_stats(st.get("shift_field"))
        sh0 = tuple(st.get("shift_m", (0.0, 0.0)))
        _, e0, n0 = to_local_transformer(cfg["centre"]["lon"], cfg["centre"]["lat"])
        rows = []
        for r in d["rows"]:
            if r["kind"] != "building" or r["shape"] in ("flat", "cone") or not r["ridges"]:
                continue
            g = generated_ridge(r["ridges"])
            poly = r["poly"]
            cen = poly.centroid
            sh = tuple(float(v) for v in field.at(cen.x, cen.y)) if field else sh0
            p = photo_ridge(ortho, poly, e0, n0, sh, r["height_m"])
            f = outline_features(poly, r["party"])
            row = dict(town=tid, fid=r["fid"], osm=r["osm"], shape=r["shape"], level=r["level"], height_m=r["height_m"], cx=cen.x, cy=cen.y,
                       gen_angle=g["angle"], gen_longest=g["longest"], gen_len=g["length"], gen_n=g["n"], gen_spread=g["spread"], **p, **f)
            for k in ("t", "s"):
                a = row[f"{k}_angle"]
                row[f"{k}_diff"] = axis_diff(a, g["angle"]) if a is not None else None
            rows.append(row)
        keys = list(rows[0])
        with open(OUT / f"{tid}_meas.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, keys)
            w.writeheader()
            w.writerows(rows)
        print(tid, len(rows), "pitched roofs measured", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
