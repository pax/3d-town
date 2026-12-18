"""Brief 61: causes of a stub or cross ridge on an elongated pitched roof (elongation >= 1.3), per town.
Reads the census CSV files of ridge61_census.py. Usage (in pipeline/): python ../scripts/ridge61_causes.py [CENSUS_DIR]"""
import sys, csv, collections
from pathlib import Path

W61 = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-61")
TOWNS = ["brasov", "sighisoara", "cluj", "sibiu", "oradea", "iasi", "timisoara", "ploiesti", "constanta"]


def cause(r):
    """One cause for each elongated roof with a stub (ridge sum under 6 m) or cross ridge (>= 60 deg to the long axis). None otherwise."""
    if float(r["elong"]) < 1.3 or r["ridge"] not in ("stub", "across"):
        return None
    if r["party"] == "long_side":
        return "A1 party on a long side, plain outline" if r["outline"] != "irregular" else "A2 party on a long side, irregular outline"
    if r["party"] == "long_short":
        return "B party piece on the long side shorter than half of it"
    if r["party"] in ("ends_only", "squat"):
        return "C party only at the ends"
    if r["fit"] == "cut":
        return "D free-standing, flat top (height cap)"
    return "E free-standing, hip with a short ridge" if r["outline"] != "irregular" else "F free-standing, irregular outline"


def main(d=W61):
    tot = collections.defaultdict(collections.Counter)
    n_el = {}
    for t in TOWNS:
        rows = list(csv.DictReader(open(Path(d) / f"{t}_census.csv")))
        n_el[t] = (len(rows), sum(1 for r in rows if float(r["elong"]) >= 1.3))
        for r in rows:
            c = cause(r)
            if c:
                tot[c][t] += 1
                tot[c]["all"] += 1
    print("cause | " + " | ".join(TOWNS) + " | all")
    for c in sorted(tot):
        print(c, "|", " | ".join(str(tot[c][t]) for t in TOWNS), "|", tot[c]["all"])
    print("pitched | " + " | ".join(str(n_el[t][0]) for t in TOWNS), "|", sum(v[0] for v in n_el.values()))
    print("elongated | " + " | ".join(str(n_el[t][1]) for t in TOWNS), "|", sum(v[1] for v in n_el.values()))


if __name__ == "__main__":
    main(*sys.argv[1:])
