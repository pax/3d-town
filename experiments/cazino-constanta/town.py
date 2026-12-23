"""town.py: the casino for the town scene -> towns/constanta/overrides/cazino-constanta.npz (docs/specs/mesh-landmarks.md). The square of the page stays out: the town has its own ground."""
import os, sys, numpy as np, shapely
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + "/../monument_kit", H + "/../../pipeline"]
import build
from pipeline.meshes import write_mesh
P = build.build(); t = np.concatenate([a for ps in P.values() for a, _ in ps]); f = shapely.polygons(t[:, :, :2]); g = shapely.make_valid(shapely.unary_union(f[shapely.area(f) > 1e-4], grid_size=.01)); g = max(getattr(g.buffer(.3), "geoms", [g.buffer(.3)]), key=lambda x: x.area); g = shapely.Polygon(g.exterior).simplify(.2)
print({k: sum(len(a) for a, _ in v) for k, v in P.items()}, len(t), "triangles, site %.0f m2" % g.area, "z", t[..., 2].min(), t[..., 2].max(), "origin", build.O, build.DATUM); os.makedirs(H + "/../../towns/constanta/overrides", exist_ok=True); write_mesh(H + "/../../towns/constanta/overrides/cazino-constanta.npz", P, np.array(g.exterior.coords)[:-1])
