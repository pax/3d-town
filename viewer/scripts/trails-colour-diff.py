"""Mean colour of the 9 x 9 pixel patch at the screen centre of <name>-overview.png and <name>-tile.png (made by trails-colour.mjs).
The difference is the largest channel difference in percent of 255. Usage: python3 trails-colour-diff.py <folder> [name ...]. Env PATCH_M (default 0: 9 x 9 pixels), ZOOMS="overview,tile" and H (viewport height, default 1000): the patch is then PATCH_M metres wide
(metres for one pixel = 1200 / (zoom * H) for an area scene with 1000 m tiles)."""
import os
import sys
from pathlib import Path
import numpy as np
from PIL import Image

PATCH_M = float(os.environ.get("PATCH_M", 0))
H = float(os.environ.get("H", 1000))
ZOOMS = dict(zip(("overview", "tile"), map(float, os.environ.get("ZOOMS", "0.45,3.5").split(","))))
folder = Path(sys.argv[1])
names = sys.argv[2:] or sorted({f.name.rsplit("-", 1)[0] for f in folder.glob("*-overview.png")})
for n in names:
    m = {}
    for mode in ("overview", "tile"):
        a = np.asarray(Image.open(folder / f"{n}-{mode}.png").convert("RGB")).astype(float)
        cy, cx = a.shape[0] // 2, a.shape[1] // 2
        half = 4
        if PATCH_M:
            half = max(2, int(PATCH_M / 2 / (1200 / (ZOOMS[mode] * H))))
        m[mode] = a[cy - half:cy + half + 1, cx - half:cx + half + 1].reshape(-1, 3).mean(0)
    d = np.abs(m["overview"] - m["tile"]).max() / 2.55
    print(f"{n:8s} overview {np.round(m['overview'], 1)} tile {np.round(m['tile'], 1)} diff {d:.1f} %")
