"""terrain.py: pin the terrain nodes of the Brașov scene around Tâmpa -> terrain.npz (GEDTM30 v1.2, CC BY 4.0), as the pipeline samples them."""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/../../pipeline")
from pipeline.terrain import load_terrain, Terrain
from pyproj import Transformer
e0, n0 = Transformer.from_crs(4326, 3844, always_xy=True).transform(25.5890, 45.6420); S = "/Volumes/geana/NAS-devbox/3d-cities/sources/"
e = load_terrain("gedtm30", S + (sys.argv[1] if len(sys.argv) > 1 else "gedtm30_brasov_window_ec679d54.tif"), S + "Copernicus_DSM_COG_10_N45_00_E025_00_DEM.tif", e0, n0, 1250., 10.); z0 = float(Terrain(1250., 10., e, 0.).height(0, 0)); t = Terrain(1250., 10., e, z0)
np.savez_compressed(H + "/terrain.npz", x0=-1250., y0=-1250., cell=10., h=t.h.astype("f4")); print("origin elevation", z0)
if __name__ == "__main__":
    P0 = np.array([625.78, -697.04]); U = np.array([.7765, .6302]); V = np.array([.6302, -.7765])
    for v in (-15, -8, -3, 0, 6, 12, 20, 28, 34, 42): print("v", v, [round(float(t.height(*(P0 + U * u + V * v))), 1) for u in (-14, -6, 0, 8, 16, 24, 32, 40)])
    print("sign", [(round(s), [round(float(t.height(332 + s * .933 + d * -.34, -825 + s * .34 + d * .94)), 1) for d in (-12, -6, 0, 6, 12)]) for s in (0, 10, 20, 30, 41)])
