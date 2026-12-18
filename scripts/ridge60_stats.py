"""Brief 60: numbers for questions 1, 2, 4 and the audit tally. Reads work/ridge-60/<town>_meas.csv and the audit key and verdicts.
Writes docs/calibration/ridge-audit.csv. Usage (in pipeline/): python ../scripts/ridge60_stats.py"""
import csv, sys, collections
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60")
TOWNS = ["brasov", "sighisoara", "cluj", "sibiu", "oradea", "iasi", "timisoara", "ploiesti", "constanta"]
BINS = [0, 15, 30, 45, 60, 75, 90.001]


def load(tid):
    p = OUT / f"{tid}_meas.csv"
    if not p.exists():
        return []
    rows = list(csv.DictReader(open(p)))
    for r in rows:
        for k, v in r.items():
            if v in ("True", "False"):
                r[k] = v == "True"
            elif k not in ("town", "osm", "shape"):
                r[k] = float(v) if v not in ("", "None") else None
    return rows


def conf(r):
    return r["n_px"] >= 80 and r["t_coh"] is not None and r["t_coh"] >= 0.4


def high(r):
    """Tensor confident and the two-halves model within 20 degrees of it."""
    return conf(r) and r["s_angle"] is not None and abs(((r["s_angle"] - r["t_angle"]) + 90) % 180 - 90) <= 20


def ridge_short(r):
    return r["gen_len"] < 0.3 * max(r["perim"] / 2 * 0 + (r["area"] * r["elong"]) ** 0.5, 1)    # unused placeholder, see below


def long_side(r):
    # long side of the minimum rotated rectangle from area, fill and elongation: a = sqrt(area / fill * elong)
    return (r["area"] / r["rect_fill"] * r["elong"]) ** 0.5


def cls(r):
    if r["n_party"] >= 2 and r["par_pair"]:
        return "terrace (2 parallel party edges)"
    if r["n_party"] >= 2:
        return "corner or courtyard (2+ party edges, not parallel)"
    if r["n_party"] == 1:
        return "one party edge"
    return "free-standing"


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "-"


def main():
    allr = {t: load(t) for t in TOWNS}
    print("## Q1: roofs with an estimate (pitched generated roofs with a horizontal ridge edge)")
    print("town | pitched | >=80 px | coh>=0.2 | coh>=0.4 (confident) | confident and split agrees (high)")
    for t, rows in allr.items():
        if not rows:
            continue
        n = len(rows)
        a = sum(r["n_px"] >= 80 for r in rows)
        c2 = sum(r["n_px"] >= 80 and r["t_coh"] is not None and r["t_coh"] >= 0.2 for r in rows)
        c4 = sum(conf(r) for r in rows)
        h = sum(high(r) for r in rows)
        print(f"{t} | {n} | {a} ({pct(a, n)}) | {c2} | {c4} ({pct(c4, n)}) | {h} ({pct(h, n)})")
    print("\n## Q2: angle between photo ridge (tensor) and generated main ridge, confident estimates")
    print("town | n | " + " | ".join(f"{BINS[i]:g}-{min(BINS[i + 1], 90):g}" for i in range(6)) + " | >=60 | >=60 share | high: n, >=60, share | confident, gen ridge >=30% of long side: n, >=60, share")
    for t, rows in allr.items():
        cr = [r for r in rows if conf(r)]
        if not cr:
            continue
        d = np.array([r["t_diff"] for r in cr])
        h = np.histogram(d, BINS)[0]
        n60 = int((d >= 60).sum())
        hr = [r for r in rows if high(r)]
        h60 = sum(r["t_diff"] >= 60 for r in hr)
        lg = [r for r in cr if r["gen_len"] >= 0.3 * long_side(r)]
        l60 = sum(r["t_diff"] >= 60 for r in lg)
        print(f"{t} | {len(cr)} | " + " | ".join(str(x) for x in h) + f" | {n60} | {pct(n60, len(cr))} | {len(hr)}, {h60}, {pct(h60, len(hr))} | {len(lg)}, {l60}, {pct(l60, len(lg))}")
    tot = [r for rows in allr.values() for r in rows if conf(r)]
    d = np.array([r["t_diff"] for r in tot])
    print(f"all towns: confident {len(tot)}, >=60: {(d >= 60).sum()} ({pct((d >= 60).sum(), len(tot))})")

    print("\n## Q4: who disagrees (confident estimates, all towns): share with diff >= 60 by class")
    def tab(title, fn, labels):
        print(f"\n{title}\nclass | n | >=60 | share | n(high) | >=60(high) | share(high)")
        for lab in labels:
            sub = [r for r in tot if fn(r) == lab]
            hs = [r for r in sub if high(r)]
            print(f"{lab} | {len(sub)} | {sum(r['t_diff'] >= 60 for r in sub)} | {pct(sum(r['t_diff'] >= 60 for r in sub), len(sub))} | {len(hs)} | {sum(r['t_diff'] >= 60 for r in hs)} | {pct(sum(r['t_diff'] >= 60 for r in hs), len(hs))}")
    tab("by neighbours", cls, ["free-standing", "one party edge", "terrace (2 parallel party edges)", "corner or courtyard (2+ party edges, not parallel)"])
    tab("by elongation", lambda r: "<1.3" if r["elong"] < 1.3 else ("1.3-2" if r["elong"] < 2 else ">=2"), ["<1.3", "1.3-2", ">=2"])
    tab("by area", lambda r: "<60" if r["area"] < 60 else ("60-150" if r["area"] < 150 else ("150-400" if r["area"] < 400 else ">=400")), ["<60", "60-150", "150-400", ">=400"])
    tab("by outline shape (fill of the rotated rectangle)", lambda r: "rectangle-like (fill>=0.9)" if r["rect_fill"] >= 0.9 else "L, U or irregular", ["rectangle-like (fill>=0.9)", "L, U or irregular"])
    tab("by length of the generated ridge against the long side", lambda r: "<30%" if r["gen_len"] < 0.3 * long_side(r) else ("30-60%" if r["gen_len"] < 0.6 * long_side(r) else ">=60%"), ["<30%", "30-60%", ">=60%"])
    tab("by generated roof shape", lambda r: r["shape"] + (" L%d" % r["level"] if r["level"] else ""), sorted({r["shape"] + (" L%d" % r["level"] if r["level"] else "") for r in tot}))

    print("\n## Q4 terrace test: roofs with two parallel party edges (confident). Angle of ridge to the party-wall direction.")
    ter = [r for r in tot if r["n_party"] >= 2 and r["par_pair"] and r["party_dir"] is not None]
    def rel(a, b):
        return abs(((a - b) + 90) % 180 - 90)
    for lab, key in (("generated", "gen_angle"), ("photo", "t_angle")):
        par = sum(rel(r[key], r["party_dir"]) <= 30 for r in ter)
        perp = sum(rel(r[key], r["party_dir"]) >= 60 for r in ter)
        print(f"{lab}: n={len(ter)}, along party wall (<=30 deg) {par} ({pct(par, len(ter))}), across (>=60 deg) {perp} ({pct(perp, len(ter))})")
    both = collections.Counter(("gen_along" if rel(r["gen_angle"], r["party_dir"]) <= 30 else "gen_across" if rel(r["gen_angle"], r["party_dir"]) >= 60 else "gen_mid",
                                "photo_along" if rel(r["t_angle"], r["party_dir"]) <= 30 else "photo_across" if rel(r["t_angle"], r["party_dir"]) >= 60 else "photo_mid") for r in ter)
    for k, v in sorted(both.items()):
        print("  ", k, v)
    deep = [r for r in ter if rel(r["long_axis"], r["party_dir"]) <= 25 and r["elong"] >= 1.3]
    print(f"deep narrow plots (long axis along the party wall, elongation>=1.3): n={len(deep)}; photo across the party wall: {sum(rel(r['t_angle'], r['party_dir']) >= 60 for r in deep)}; generated across: {sum(rel(r['gen_angle'], r['party_dir']) >= 60 for r in deep)}")
    print("\n## Q6 candidate rules: share of the pitched roofs of each town that the rule would turn")
    rules = {
        "R1 high, diff>=60, generated ridge < 6 m": lambda r: high(r) and r["t_diff"] >= 60 and r["gen_len"] < 6.0,
        "R2 = R1 and rectangle-like (fill>=0.9) and no party edge": lambda r: high(r) and r["t_diff"] >= 60 and r["gen_len"] < 6.0 and r["rect_fill"] >= 0.9 and r["n_party"] == 0,
        "R3 = R1 and rectangle-like (fill>=0.9), party edges allowed": lambda r: high(r) and r["t_diff"] >= 60 and r["gen_len"] < 6.0 and r["rect_fill"] >= 0.9,
    }
    for name, f in rules.items():
        print(name, {t: f"{sum(f(r) for r in rows)} of {len(rows)} ({pct(sum(f(r) for r in rows), len(rows))})" for t, rows in allr.items() if rows})
    # audit
    key = list(csv.DictReader(open(OUT / "audit" / "audit_key.csv")))
    ver = {}
    for l in open(ROOT / "docs/calibration/ridge-verdicts.txt"):
        if l[0] != "#" and l.strip():
            a, b = l.split()
            ver[int(a)] = b
    idx = {(t, int(r["fid"])): r for t, rows in allr.items() for r in rows}
    out = []
    for k in key:
        r = idx[(k["town"], int(k["fid"]))]
        out.append(dict(n=k["n"], town=k["town"], fid=k["fid"], osm=k["osm"], category=k["cat"], gen_angle=round(r["gen_angle"], 1), photo_tensor=round(r["t_angle"], 1),
                        photo_split=round(r["s_angle"], 1) if r["s_angle"] is not None else "", diff_tensor=round(r["t_diff"], 1), coherence=round(r["t_coh"], 2),
                        px=int(r["n_px"]), **{"class": cls(r)}, elongation=round(r["elong"], 2), area=round(r["area"]), gen_ridge_m=round(r["gen_len"], 1), shape=r["shape"], verdict=ver[int(k["n"])]))
    with open(ROOT / "docs/calibration/ridge-audit.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(out[0]))
        w.writeheader()
        for o in out:
            w.writerow(o)
    print("\n## Audit tally (verdict code: A both right, G generated right, P photo right, B both wrong, U unclear)")
    for cat in ("disagree", "agree"):
        for t in (None, "brasov", "sighisoara", "cluj"):
            sub = [o for o in out if o["category"] == cat and (t is None or o["town"] == t)]
            print(cat, t or "all", len(sub), dict(collections.Counter(o["verdict"] for o in sub)))
    print("\nAudit disagreeing roofs by class and verdict")
    for c in sorted({o["class"] for o in out}):
        sub = [o for o in out if o["category"] == "disagree" and o["class"] == c]
        print(c, len(sub), dict(collections.Counter(o["verdict"] for o in sub)))
    sub = [o for o in out if o["category"] == "disagree"]
    for lab, f in (("gen ridge <30% of long side", lambda o: o["gen_ridge_m"] < 0.3 * (o["area"] * o["elongation"]) ** 0.5), ("else", lambda o: True)):
        pass
    for name, f in rules.items():
        rr = []
        for o in out:
            r = idx[(o["town"], int(o["fid"]))]
            if f(r):
                rr.append(o)
        print("audit panels under", name, len(rr), dict(collections.Counter(o["verdict"] for o in rr)))
    print("Audit disagreeing roofs by generated ridge length (m): ", [(o["gen_ridge_m"], o["verdict"]) for o in sorted(sub, key=lambda o: o["gen_ridge_m"])])


if __name__ == "__main__":
    main()
