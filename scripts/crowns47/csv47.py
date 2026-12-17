"""Write docs/calibration/aerial-crown-audit.csv from the sheet lists and the verdict strings, and print the summary numbers.
Plain Python. usage: python3 csv47.py"""
import csv, json, sys, collections
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from verdicts import V
W = "/Volumes/geana/NAS-devbox/3d-cities/work/crowns-47/"
Q1 = dict(T="tree", R="roof", L="lawn or bush", S="shadow", U="unclear")
Q2 = dict(B="tree beside the building", O="tree over the roof (overhang)", F="false crown (roof or shadow)", U="unclear")
rows = []
spec = [("q1-oradea", "oradea", "Q1", Q1), ("q1-brasov", "brasov", "Q1", Q1), ("q2-cluj", "cluj", "Q2", Q2), ("q2-brasov", "brasov", "Q2", Q2),
        ("q2-sibiu", "sibiu", "Q2", Q2), ("q3-brasov", "brasov", "Q3", Q1)]
summ = {}
for name, town, q, m in spec:
    items = json.load(open(W + name + ".json"))
    v = V[name]
    assert len(v) == len(items), (name, len(v), len(items))
    for it, c in zip(items, v):
        rows.append([town, it["x"], it["y"], it["r"], q, m[c], it["status"], it["index"], it["texture"], it["ov"], name])
    summ[name] = collections.Counter(m[c] for c in v)
# Q4: the two yard-green patches on the Sibiu hall roof (areas of the yard mask, not crowns; r is the radius of the circle of equal area)
for x, y, a in [(224.0, -190.5, 28), (234.4, -194.9, 48)]:
    rows.append(["sibiu", x, y, round((a / 3.14159) ** .5, 1), "Q4", "tree overhang or shadow on the roof (not a crown; yard green)", "yard", "", "", "", "q4"])
with open("docs/calibration/aerial-crown-audit.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["town", "x_m", "y_m", "r_m", "question", "verdict", "filter_status", "mean_index", "mean_texture", "disc_share_in_footprint", "sheet"])
    w.writerows(rows)
for k, c in summ.items():
    n = sum(c.values()); print(k, n, {a: f"{b} ({100*b/n:.0f} %)" for a, b in c.most_common()})
