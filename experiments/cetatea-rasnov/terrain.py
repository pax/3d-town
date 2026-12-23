"""terrain.py: pin the terrain nodes of the town scene around the citadel -> terrain.npz (GEDTM30 v1.2, CC BY 4.0), exactly as the pipeline samples them."""
import sys, numpy as np
sys.path.insert(0, "../../pipeline")
from pipeline.terrain import load_terrain, Terrain
from pyproj import Transformer
e0, n0 = Transformer.from_crs(4326, 3844, always_xy=True).transform(25.4661, 45.5903); S = "/Volumes/geana/NAS-devbox/3d-cities/sources/"; e = load_terrain("gedtm30", S + "gedtm30_rasnov_window.tif", S + "Copernicus_DSM_COG_10_N45_00_E025_00_DEM.tif", e0, n0, 750., 10.); t = Terrain(750., 10., e, 0.); z0 = float(t.height(0, 0)); t = Terrain(750., 10., e, z0)
np.savez_compressed("terrain.npz", x0=-750., y0=-750., cell=10., h=t.h); r = np.random.default_rng(0).uniform(-700, 700, (500, 2)); import build; d = build.town(r[:, 0] - 195, r[:, 1] - 40) + build.DATUM - t.height(*r.T); print("origin elevation", z0, "largest difference to the pipeline", np.abs(d).max())
