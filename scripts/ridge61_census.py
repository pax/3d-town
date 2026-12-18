"""Brief 61: census of the pitched generated roofs. Reads work/ridge-60/<town>.pkl (ridge60_dump.py) or a dump dir given by --dir,
writes <outdir>/<town>_census.csv with one row per roof: fit kind, party class, outline class, ridge class.
Usage (in pipeline/): python ../scripts/ridge61_census.py [--dir DIR] [--out DIR] TOWN..."""
import sys, math, csv, pickle, argparse
from pathlib import Path
import numpy as np

W60 = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60")
W61 = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-61")
TOWNS = ["brasov", "sighisoara", "cluj", "sibiu", "oradea", "iasi", "timisoara", "ploiesti", "constanta"]


def axis_deg(dx, dy):
    return math.degrees(math.atan2(dy, dx)) % 180.0


def adiff(a, b):
    d = abs(a - b) % 180.0
    return min(d, 180.0 - d)


def features(r):
    poly = r["poly"]
    if poly.geom_type != "Polygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    rect = poly.minimum_rotated_rectangle
    c = np.array(rect.exterior.coords)[:4]
    e1, e2 = c[1] - c[0], c[2] - c[1]
    l1, l2 = math.hypot(*e1), math.hypot(*e2)
    v = e1 if l1 >= l2 else e2
    long_a = axis_deg(*v)
    elong = max(l1, l2) / max(min(l1, l2), 1e-6)
    # party edges: parallel to the long axis (<= 30 deg) or across it
    par_long = par_end = 0.0
    for a, b in r["party"]:
        ang = axis_deg(b[0] - a[0], b[1] - a[1])
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        if adiff(ang, long_a) <= 30.0:
            par_long += ln
        else:
            par_end += ln
    rx = r["ridges"]
    gen_len = sum(math.hypot(e[2] - e[0], e[3] - e[1]) for e in rx)
    gen_angle = None
    if rx:
        s = sum(math.hypot(e[2] - e[0], e[3] - e[1]) * np.array([math.cos(math.radians(2 * axis_deg(e[2] - e[0], e[3] - e[1]))), math.sin(math.radians(2 * axis_deg(e[2] - e[0], e[3] - e[1])))]) for e in rx)
        gen_angle = (math.degrees(math.atan2(s[1], s[0])) / 2) % 180.0
    return dict(area=poly.area, elong=elong, long_a=long_a, long_m=max(l1, l2), short_m=min(l1, l2), fill=poly.area / rect.area, nv=len(poly.exterior.coords) - 1,
                n_party=len(r["party"]), par_long=par_long, par_end=par_end, gen_len=gen_len, gen_angle=gen_angle)


def classify(r, f):
    theta = 30.0 if f["area"] < 40 else 50.0
    if r["shape"] == "skeleton_cut":
        fit = "cut"
    elif r["pitch"] is not None and r["pitch"] < theta - 0.15:
        fit = "lowered"
    else:
        fit = "full"
    if r["shape"] == "gabled_fallback":
        fit = "gable_fallback"
    if f["n_party"] == 0:
        party = "none"
    elif f["elong"] < 1.3:
        party = "squat"
    elif f["par_long"] >= 0.5 * f["long_m"]:
        party = "long_side"
    elif f["par_long"] > 0:
        party = "long_short"      # a party piece on the long side shorter than half the long side
    else:
        party = "ends_only"
    outline = "rect" if (f["fill"] >= 0.9 and f["nv"] <= 6) else ("rectish" if f["fill"] >= 0.9 else "irregular")
    if f["gen_len"] < 6.0:
        ridge = "stub"
    elif f["elong"] >= 1.3 and f["gen_angle"] is not None:
        d = adiff(f["gen_angle"], f["long_a"])
        ridge = "along" if d <= 30 else ("across" if d >= 60 else "mid")
    else:
        ridge = "long"
    return fit, party, outline, ridge


def main(towns, src=W60, out=W61):
    out.mkdir(parents=True, exist_ok=True)
    for t in towns:
        d = pickle.load(open(src / f"{t}.pkl", "rb"))
        rows = []
        for r in d["rows"]:
            if r["kind"] != "building" or r["shape"] in ("flat", "cone") or not r["ridges"]:
                continue
            f = features(r)
            fit, party, outline, ridge = classify(r, f)
            rows.append(dict(town=t, fid=r["fid"], osm=r["osm"], shape=r["shape"], pitch=r["pitch"], h=round(r["height_m"], 2), fit=fit, party=party, outline=outline, ridge=ridge,
                             **{k: (round(v, 2) if isinstance(v, float) else v) for k, v in f.items()}))
        with open(out / f"{t}_census.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(t, len(rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(W60))
    ap.add_argument("--out", default=str(W61))
    ap.add_argument("towns", nargs="*", default=TOWNS)
    a = ap.parse_args()
    main(a.towns, Path(a.dir), Path(a.out))
