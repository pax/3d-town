"""terrain.py <work folder> <Copernicus tile> : the ground around the castle -> terrain.npz, a 10 m grid of 2 km round O (metres, heights above sea level).
GEDTM30 v1.2 (CC BY 4.0, a bare-ground model, 30 m): a window of the world file goes to <work folder> once. Copernicus GLO-30 (a surface model) is only printed for a check."""
import json, os, sys, numpy as np, rasterio
from rasterio.windows import from_bounds
from scipy.ndimage import map_coordinates
from pyproj import Transformer

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://s3.opengeohub.org/global/dtm/v1.2/gedtm_rf_m_30m_s_20060101_20151231_go_epsg.4326.3855_v1.2.tif"
W, glo = sys.argv[1], sys.argv[2]
win = W + "/gedtm30_bran_window.tif"
if not os.path.exists(win):
    with rasterio.open("/vsicurl/" + URL) as src:
        w = from_bounds(25.345, 45.500, 25.390, 45.530, src.transform).round_offsets().round_lengths()
        a = src.read(1, window=w)
        prof = dict(driver="GTiff", height=a.shape[0], width=a.shape[1], count=1, dtype=a.dtype, crs=src.crs, transform=src.window_transform(w), compress="deflate")
        with rasterio.open(win, "w", **prof) as dst:
            dst.write(a, 1)
O = np.array(json.load(open(HERE + "/osm.json"))["o"])
g = np.arange(-1000, 1001, 10.)
X, Y = np.meshgrid(g, g)
lon, lat = Transformer.from_crs(3844, 4326, always_xy=True).transform(X + O[0], Y + O[1])


def sample(path):
    with rasterio.open(path) as r:
        a = r.read(1).astype(float)       # the raw values of GEDTM30 are metres: its scale tag (0.1) is not applied, as in pipeline/fetch.py
        return map_coordinates(a, [(np.asarray(lat) - r.transform.f) / r.transform.e - .5, (np.asarray(lon) - r.transform.c) / r.transform.a - .5], order=1)


h, s = sample(win), sample(glo)
np.savez_compressed(HERE + "/terrain.npz", g=g.astype("f4"), h=h.astype("f4"))
at = lambda a, x, y: a[int(round((y + 1000) / 10)), int(round((x + 1000) / 10))]
for p in ((0, 0), (-20, 15), (40, 0), (-60, -30), (0, -60), (0, 60), (60, 60), (-100, 0), (100, 0), (0, 150), (0, -150), (150, -100), (-200, 100)):
    print(p, "GEDTM30 %.1f  GLO-30 %.1f" % (at(h, *p), at(s, *p)))
