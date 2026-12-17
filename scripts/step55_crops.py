"""Brief 55: full-resolution photo crops along the step, and photo statistics by strip. Usage: python scripts/step55_crops.py OUTDIR town y0 y1 x0,x1 ..."""
import sys, yaml, math
from pathlib import Path
import numpy as np
from PIL import Image
from pipeline import aerial
from pipeline.features import to_local_transformer

ROOT = Path(__file__).resolve().parent.parent


def main(out, tid, y0, y1, xs):
    cfg = yaml.safe_load((ROOT / f"towns/{tid}/town.yaml").read_text())
    _, e0, n0 = to_local_transformer(cfg["centre"]["lon"], cfg["centre"]["lat"])
    gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
    if gain: aerial.GRADE[tid] = gain
    o = aerial.Ortho(tid)
    y0, y1 = float(y0), float(y1)
    for sp in xs:
        a, b = map(float, sp.split(","))
        c0, r0 = o.to_px(e0 + a, n0 + y1); c1, r1 = o.to_px(e0 + b, n0 + y0)
        Image.fromarray(o.rgb[int(r0):int(r1), int(c0):int(c1)]).save(Path(out) / f"crop_{tid}_x{int(a)}_{int(b)}_y{int(y0)}_{int(y1)}.png")
    # statistics by 50 m strip over the full width
    print("strip(y)  mean lum  mean R G B   sd lum   dark share(<60)")
    for yy in np.arange(-300, 600, 50):
        c0, r0 = o.to_px(o.xmin + 30, n0 + yy + 50); c1, r1 = o.to_px(o.xmax - 30, n0 + yy)
        c0, r0 = o.to_px(e0 - 700, n0 + yy + 50); c1, r1 = o.to_px(e0 + 700, n0 + yy)
        px = o.rgb[int(r0):int(r1), int(c0):int(c1)].reshape(-1, 3).astype(float)
        lum = px @ [0.299, 0.587, 0.114]
        print("%5d  %6.1f  %6.1f %6.1f %6.1f  %6.1f  %.3f" % (yy, lum.mean(), *px.mean(0), lum.std(), (lum < 60).mean()))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
