"""Brief 62 task 1b: sun elevation (and azimuth) from reference objects of known height.
For each reference, a window around it is rendered with the scene surface (the reference at its reference height; the rest of the scene is the release) and the
model shadow is compared with the photo. Score = correlation of model shadow and photo luminance (high-pass, all non-green pixels of the window) minus nothing else;
second score = edge-map correlation on open ground. The fit is the (azimuth, elevation) pair with the best summed score over the references.
Usage (in pipeline/): python ../scripts/shadow62_elfit.py town az_lo az_hi    (reference list below)"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shadow62_azfit import *

# osm id -> (label, reference height m, class). Class A = published, B = OSM height tag (mapper's value).
REFS = {
    "sibiu": {"way/1590501707": ("Evanghelica tower", 73.3, "A", 0), "way/1590517586": ("Turnul Sfatului", 41.5, "B", 0), "way/1590629444": ("blk 40.4", 40.4, "B", 0),
              "way/1590487775": ("Catedrala ortodoxa", 36.5, "B", 0), "way/1590629440": ("Catolica Sf Treime", 31.2, "B", 0),
              "way/1590636138": ("Ursula", 32.5, "B", 0), "way/1592446918": ("Reformata", 34.8, "B", 0)},
    "brasov": {"way/866090450": ("Biserica Neagra", 65.0, "A", 0), "way/287371398": ("Casa Sfatului", 49.0, "A?", 0)},
    "sighisoara": {"way/264048674": ("Turnul cu Ceas", 64.0, "A", 0), "way/264051096": ("Biserica din Deal", 42.0, "B?", 0)},
    "cluj": {"relation/12141980": ("Sf Mihail", 80.0, "A?", 0), "way/202370084": ("Catedrala Mitropolitana", 64.0, "B?", 0)},
}


def main(tid, az_lo, az_hi, half=70.0):
    az_lo, az_hi, half = float(az_lo), float(az_hi), float(half)
    T_ = Town(tid)
    azs = np.arange(az_lo, az_hi + 0.1, 3.0); els = np.arange(30.0, 80.1, 2.0)
    out = {}
    for fid, rec in T_.b.items():
        if rec["osm"] not in REFS[tid]:
            continue
        label, hh, cls, _ = REFS[tid][rec["osm"]]
        cx, cy = rec["centroid"][0], -rec["centroid"][1]
        S, Tm, G, ground = window_inputs(T_, cx, cy, half)
        all_px = np.ones(S.shape, bool)
        Gh = G
        res_e, res_t = {}, {}
        for a in azs:
            for e in els:
                sh = shadow_map(S, Tm, a, e)
                res_e[(a, e)] = edge_score(G, sh, ground)
                x, y = Gh[all_px], sh[all_px].astype(float)
                res_t[(a, e)] = -float(np.corrcoef(x, y)[0, 1])
        for nm, res in (("edge", res_e), ("tone", res_t)):
            best = max(res.items(), key=lambda kv: kv[1])
            prof = {float(e): max(res[(a, e)] for a in azs) for e in els}
            print(f"{tid} {label} ({hh} m, {cls}) {nm}: best az {best[0][0]:.0f} el {best[0][1]:.0f} score {best[1]:.3f}; el profile:",
                  {int(e): round(v, 3) for e, v in list(prof.items())[::3]})
        out[label] = {"edge": {f"{k[0]},{k[1]}": v for k, v in res_e.items()}, "tone": {f"{k[0]},{k[1]}": v for k, v in res_t.items()}, "h": hh, "cls": cls}
    json.dump(out, open(OUT / f"elfit-{tid}.json", "w"))


if __name__ == "__main__":
    main(*sys.argv[1:])
