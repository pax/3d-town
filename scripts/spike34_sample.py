"""Spike 34: one colour per building from the MApN orthophoto. Writes work/spike-34/samples.json (fid -> n, rgb, spread, class)
and prints the numbers. Shift (3.0 E, -2.1 N) is the georeference offset from spike34_geo.py."""
import colorsys, json, sys, collections
import numpy as np
import shapely
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from spike34_common import *
from pipeline.scene import roof_color

DX, DY = 3.0, -2.1
MIN_PX = 6


def classify(rgb):
    """Class of a median colour. The orthophoto is hazy and pale (road median 133,141,153): balance on the road median, then use
    CIELAB. Thresholds are relative: balanced clay roofs reach a* 6 to 11, a real clay tile has a* 30 to 40."""
    L, a, b = rgb2lab(white_balance(rgb))
    if a < -1.5:
        return "green"
    if L < 55:
        return "dark"
    if a >= 6:
        return "clay red"
    if a >= 3.5:
        return "brown"
    if b < -3:
        return "blue-grey"
    return "grey"


def classify_true(rgb):
    """Class of a true (designed) colour, for the random palette."""
    r, g, b = [c / 255 for c in rgb]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    h *= 360
    if v < 0.30:
        return "dark"
    if s < 0.13:
        return "grey"
    if (h <= 24 or h >= 340) and s >= 0.28:
        return "clay red"
    return "brown" if h <= 50 else "other"


def enhance(rgb, k=5.0, dL=-12.0, cmax=45.0):
    """Preview colour: balance, then lower L by `dL` and multiply a*, b* by `k` (the haze removed by a fixed rule). Not a
    measurement: a styling rule to show the relative differences."""
    L, a, b = rgb2lab(white_balance(rgb))
    a, b = k * a, k * b
    c = np.hypot(a, b)
    if c > cmax:
        a, b = a * cmax / c, b * cmax / c
    return lab2rgb(np.array([L + dL, a, b]))


def sample_all(shift=(DX, DY), shrink=1.0):
    img = load_ortho()
    polys, bj, raw = load_polys()
    H, W = img.shape[:2]
    out = {}
    for fid, g in polys.items():
        gi = g.buffer(-shrink)
        if gi.is_empty:
            out[fid] = {"n": 0}
            continue
        # to pixel coordinates (float, cell edges at integers)
        gp = shapely.transform(gi, lambda a: np.column_stack(local_to_px(a[:, 0], a[:, 1], *shift)))
        x0, y0, x1, y1 = gp.bounds
        c0, c1, r0, r1 = max(int(np.floor(x0)), 0), min(int(np.ceil(x1)), W), max(int(np.floor(y0)), 0), min(int(np.ceil(y1)), H)
        if c1 <= c0 or r1 <= r0:
            out[fid] = {"n": 0}
            continue
        cc, rr = np.meshgrid(np.arange(c0, c1) + 0.5, np.arange(r0, r1) + 0.5)
        m = shapely.contains_xy(gp, cc, rr)
        n = int(m.sum())
        if n == 0:
            out[fid] = {"n": 0}
            continue
        px = img[r0:r1, c0:c1][m].astype(float)
        med = np.median(px, axis=0)
        lum = px @ [0.299, 0.587, 0.114]
        rec = {"n": n, "rgb": [int(round(x)) for x in med], "lum_std": round(float(lum.std()), 1),
               "rgb_std": round(float(px.std(axis=0).mean()), 1)}
        rec["cls"] = classify(rec["rgb"])
        rec["colour"] = [int(x) for x in enhance(rec["rgb"])]
        out[fid] = rec
    return out, bj


if __name__ == "__main__":
    out, bj = sample_all()
    json.dump({str(k): v for k, v in out.items()}, open(WORK + "/samples.json", "w"))
    tot = len(bj)
    ns = np.array([v["n"] for v in out.values()])
    print("buildings", tot, "with outline", len(out))
    for t in (1, 3, 6, 10, 20):
        print(f">= {t} px:", int((ns >= t).sum()), f"{(ns >= t).sum() / tot:.1%}")
    ok = {f: v for f, v in out.items() if v["n"] >= MIN_PX}
    c = collections.Counter(v["cls"] for v in ok.values())
    print("class shares (>=6 px)", {k: f"{n / len(ok):.1%}" for k, n in c.most_common()})
    rc = collections.Counter(classify_true(roof_color(int(f), 1, bj[str(f)]["roof_shape"])) for f in ok)
    print("random palette, same buildings", {k: f"{n / len(ok):.1%}" for k, n in rc.most_common()})
    print("median n", np.median(ns), "median lum_std", np.median([v["lum_std"] for v in ok.values()]))
