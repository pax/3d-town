"""Brief 63, item 3: roofs that look flat in the photo but are pitched in the scene. Reads the pickles and sheets of brief 60 (work/ridge-60) and the
releases (read only). Usage (in pipeline/): python ../scripts/small63_flat.py list OUT.csv | towns OUT.csv | rule OUT.csv
`list`: one row for each flat-looking roof of the sheets (my own reading, FLAT below). `towns`: count of pitched roofs by rule in nine towns.
`rule`: effect of candidate rules on the 60 sheet roofs and on all roofs of the nine towns."""
import sys, csv, json, pickle, math
from pathlib import Path
from collections import Counter
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline import roofs

R60 = Path("/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60")
BASE = Path("/Users/pax/xdev/l/3d-town/viewer/public/towns")
TOWNS = ["brasov", "sighisoara", "cluj", "sibiu", "oradea", "iasi", "timisoara", "ploiesti", "constanta"]
# numbers of the panels of hip_<town>.png that look flat to me (one reader, second pass over the sheets of brief 60)
FLAT = {"brasov": [1, 2, 3, 9], "sighisoara": [3, 5, 8, 10, 16, 18, 19, 20], "cluj": [2, 3, 8, 10, 15, 16]}
PITCHED = ("skeleton", "skeleton_cut", "skeleton_single", "hipped", "gabled", "pyramidal", "skillion", "half-hipped", "mansard", "gabled_fallback", "tower", "cone")
ROOF_TAGS = ("roof:shape", "roof:angle", "roof:height", "roof:orientation", "roof:levels")


def load_town(tid):
    d = pickle.load(open(R60 / f"{tid}.pkl", "rb"))
    rel = json.loads((BASE / tid / "buildings.json").read_text())["buildings"]
    return d, rel


def rule_of(row, rel):
    """The row of roofs.md section 5.1 (with the amendments) that made this roof pitched."""
    tags = row["tags"] or {}
    shape = (tags.get("roof:shape") or "").strip().lower()
    if rel.get("roof_reason") == "aerial_tile":
        return "tile hint (brief 44)"
    if shape and shape != "no":
        return "row 4 (roof:shape tag)"
    plan = roofs._classify(row["poly"], tags, "building")
    if plan["type"] == "tower":
        return "row 6 (tower)"
    return "row 7 (all other, no roof tag)"


def sheet(out):
    """All 60 sheet roofs with the features that a rule could use; `flat_look` is my reading (1) or not (0)."""
    rows = []
    for tid in FLAT:
        d, rel = load_town(tid)
        byfid = {int(r["fid"]): r for r in d["rows"]}
        for k in csv.DictReader(open(R60 / f"hip_{tid}_key.csv")):
            r = byfid[int(k["fid"])]; b = rel[str(int(k["fid"]))]; t = r["tags"] or {}
            src = b.get("roof_source")
            rows.append(dict(town=tid, panel=int(k["n"]), flat_look=int(int(k["n"]) in FLAT[tid]), area=int(k["area"]), h=b.get("height_m"), method=b.get("height_method"),
                             levels=b.get("levels") or "", building=t.get("building", ""), family=b.get("roof_family") or "", trusted=int(isinstance(src, dict) and src.get("method", "").endswith("trusted")),
                             pitch=b.get("roof_pitch_deg") or "", roof_levels=t.get("roof:levels", ""), rule=rule_of(r, b)))
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(r["town"][:3], r["panel"], "FLAT" if r["flat_look"] else "    ", r["area"], r["h"], r["method"], r["levels"], r["building"], r["family"], r["trusted"], r["pitch"], r["roof_levels"], "|", r["rule"][:9])


def tile_trusted(b):
    src = b.get("roof_source")
    return isinstance(src, dict) and src.get("method", "").endswith("trusted") and b.get("roof_family") in ("red", "brown")


def rules(out):
    """Candidate rules for a flat roof, on top of the catch-all row 7. C1: no roof tag, no trusted red or brown colour, simple rectangle (fill >= 0.95,
    at most 6 vertices, no party edge), 300 m2 <= area <= 1500 m2. C3: no roof tag, no trusted red or brown colour, building:levels = 4, area >= 300 m2.
    Count of roofs that become flat, for each town; and the result on the 60 sheet roofs (flat-looking against the others)."""
    rows = []
    sheet_hits = {"C1": [0, 0], "C3": [0, 0]}      # [flat-looking caught, others caught]
    for tid in TOWNS:
        d, rel = load_town(tid)
        n = Counter()
        for r in d["rows"]:
            b = rel.get(str(int(r["fid"])))
            if b is None or b.get("kind") != "building" or b.get("roof_shape") not in PITCHED or not rule_of(r, b).startswith("row 7"):
                continue
            poly = r["poly"]
            nv = len(poly.exterior.coords) - 1
            fill = poly.area / poly.minimum_rotated_rectangle.area
            c1 = (not tile_trusted(b)) and fill >= 0.95 and nv <= 6 and not r["party"] and 300 <= poly.area <= 1500
            c3 = (not tile_trusted(b)) and b.get("levels") == 4 and poly.area >= 300
            n["roof_levels0"] += (r["tags"] or {}).get("roof:levels") == "0"
            n["row7"] += 1; n["C1"] += c1; n["C3"] += c3; n["C1 or C3"] += (c1 or c3)
            if tid in FLAT:
                for k in csv.DictReader(open(R60 / f"hip_{tid}_key.csv")):
                    if int(k["fid"]) == int(r["fid"]):
                        fl = int(k["n"]) in FLAT[tid]
                        sheet_hits["C1"][0 if fl else 1] += c1; sheet_hits["C3"][0 if fl else 1] += c3
        rows.append(dict(town=tid, **n))
        print(tid, dict(n))
    print("sheet (60 roofs: 18 flat-looking, 42 others): flat-looking caught / others caught", sheet_hits)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, ["town", "row7", "C1", "C3", "C1 or C3", "roof_levels0"]); w.writeheader(); w.writerows(rows)


def sheet0(out):
    """Contact sheet of pitched roofs with roof:levels=0 (row 7): 12 random from Constanta, 8 from Cluj, 4 from Brasov. Photo only, thin outline, no label of the shape."""
    import random
    import numpy as np
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from pipeline import aerial
    from pipeline.features import to_local_transformer
    pick = []
    for tid, k in (("constanta", 12), ("cluj", 8), ("brasov", 4)):
        d, rel = load_town(tid)
        c = [r for r in d["rows"] if (r["tags"] or {}).get("roof:levels") == "0" and rel.get(str(int(r["fid"])), {}).get("roof_shape") in PITCHED and rule_of(r, rel[str(int(r["fid"]))]).startswith("row 7")]
        random.Random(63).shuffle(c)
        pick += [(tid, r, d, rel[str(int(r["fid"]))]) for r in c[:k]]
    fig, axs = plt.subplots(4, 6, figsize=(14, 9.6))
    cur, ortho, rows = None, None, []
    for i, (tid, r, d, b) in enumerate(pick):
        if tid != cur:
            cur = tid; cfg, st = d["cfg"], d["aerial"] or {}
            aerial.GRADE.pop(tid, None)
            gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
            if gain: aerial.GRADE[tid] = gain
            ortho = aerial.Ortho(tid); _, e0, n0 = to_local_transformer(cfg["centre"]["lon"], cfg["centre"]["lat"])
            field = aerial.ShiftField.from_stats(st.get("shift_field")); sh0 = tuple(st.get("shift_m", (0, 0)))
        poly = r["poly"]; cen = poly.centroid
        sh = tuple(float(v) for v in field.at(cen.x, cen.y)) if field else sh0
        x0, y0, x1, y1 = poly.bounds; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        half = max(x1 - x0, y1 - y0) / 2 * 1.25 + 2.0
        c0, r0 = ortho.to_px(e0 + cx + sh[0] - half, n0 + cy + sh[1] + half); c1, r1 = ortho.to_px(e0 + cx + sh[0] + half, n0 + cy + sh[1] - half)
        ax = axs[i // 6, i % 6]
        ax.imshow(ortho.rgb[int(r0):int(r1), int(c0):int(c1)], extent=(cx - half, cx + half, cy - half, cy + half), interpolation="bicubic")
        xy = np.asarray(poly.exterior.coords); ax.plot(xy[:, 0], xy[:, 1], color="yellow", lw=0.5)
        ax.set_xlim(cx - half, cx + half); ax.set_ylim(cy - half, cy + half); ax.set_xticks([]); ax.set_yticks([])
        ax.set_title("#%d %s %.0f m2" % (i + 1, tid[:3], poly.area), fontsize=8, loc="left")
        t = r["tags"] or {}
        rows.append(dict(n=i + 1, town=tid, osm=r["osm"], area=round(poly.area), building=t.get("building", ""), levels=t.get("building:levels", ""), roof_levels=t.get("roof:levels"), shape=b.get("roof_shape"), height_m=b.get("height_m"), method=b.get("height_method")))
    fig.tight_layout(); fig.savefig(Path(out) / "roof_levels0.png", dpi=80); plt.close(fig)
    with open(Path(out) / "roof_levels0_key.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)


def lst(out):
    key = {}
    rows = []
    for tid, nums in FLAT.items():
        d, rel = load_town(tid)
        byfid = {int(r["fid"]): r for r in d["rows"]}
        for k in csv.DictReader(open(R60 / f"hip_{tid}_key.csv")):
            if int(k["n"]) not in nums:
                continue
            r = byfid[int(k["fid"])]
            b = rel[str(int(k["fid"]))]
            assert b["osm"] == r["osm"], (tid, k)
            t = r["tags"] or {}
            rows.append(dict(town=tid, panel=k["n"], osm=r["osm"], area=k["area"], size=f"{k['width_m']}x{round((float(k['area'])/float(k['width_m'])))}",
                             roof_shape=b.get("roof_shape"), roof_reason=b.get("roof_reason") or "", rule=rule_of(r, b),
                             height_m=b.get("height_m"), height_method=b.get("height_method"), levels=b.get("levels") or "",
                             family=b.get("roof_family") or "", source=b.get("roof_source") or "", pitch=b.get("roof_pitch_deg") or "",
                             building=t.get("building", ""), tags=";".join(f"{a}={v}" for a, v in t.items() if not a.startswith("addr:") and a not in ("source", "name:ro"))))
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(r)


def towns(out):
    rows = []
    for tid in TOWNS:
        d, rel = load_town(tid)
        c = Counter(); fam = Counter(); n_pitched = 0
        for r in d["rows"]:
            b = rel.get(str(int(r["fid"])))
            if b is None or b.get("kind") != "building" or b.get("roof_shape") not in PITCHED:
                continue
            n_pitched += 1
            rl = rule_of(r, b)
            c[rl] += 1
            if rl.startswith("row 7"):
                fam[(b.get("roof_family") or "none", (b.get("roof_source") or {}).get("method", "none") if isinstance(b.get("roof_source"), dict) else "none")] += 1
        rows.append(dict(town=tid, pitched=n_pitched, **{k: c[k] for k in ("row 4 (roof:shape tag)", "tile hint (brief 44)", "row 6 (tower)", "row 7 (all other, no roof tag)")}))
        print(tid, rows[-1], "row 7 by (family, source):", dict(fam.most_common(8)))
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    {"list": lst, "towns": towns, "sheet": sheet, "rules": rules, "sheet0": sheet0}[sys.argv[1]](sys.argv[2])
