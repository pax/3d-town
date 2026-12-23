"""town.py: the landmarks for the town scenes -> towns/constanta/overrides/*.npz and the records in meshes.yaml of `constanta` and `constanta-port` (docs/specs/mesh-landmarks.md).
The two scenes share the files. Their terrain comes from two sources, so each scene has its own height (m above the sea) for z = 0 of a model."""
import os, sys, numpy as np, shapely
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + "/../../pipeline"]
import build
from pipeline.meshes import write_mesh
O, T, MARK = np.array([792648.10, 303767.58]), H + "/../../towns/", "# Below: written by experiments/constanta-landmarks/town.py\n"
LEVEL = {"moscheea-carol-i": (20.9, 18.2), "muzeul-de-istorie": (17.1, 17.4), "statuia-lui-ovidiu": (17.1, 17.65), "lupa-capitolina": (33.4, 31.45), "monumentul-victoriei": (33.8, 34.9), "palatul-administrativ": (35.2, 34.5), "gradina-tomis": (34.6, 35.9)}
CASINO = "# Ready meshes of this scene (docs/specs/mesh-landmarks.md). The files are those of the scene `constanta`. The casino: experiments/cazino-constanta/town.py\n"
text = ["", ""]
for key, m in build.landmarks().items():
    f = shapely.polygons(np.concatenate([a for ps in m["parts"].values() for a, _ in ps])[:, :, :2]); g = shapely.unary_union(f[shapely.area(f) > 1e-4], grid_size=.01).buffer(.3); g = max(getattr(g, "geoms", [g]), key=lambda x: x.area); g = shapely.Polygon(g.exterior).simplify(.2)
    write_mesh(f"{T}constanta/overrides/{key}.npz", m["parts"], np.array(g.exterior.coords)[:-1]); e = O + m["o"]
    for i, up in enumerate(("", "../../constanta/overrides/")):
        text[i] += f"{key}:\n  name: {m['name']}\n  mesh: {up}{key}.npz\n  osm: {m['osm']}\n" + (f"  replaces: [{', '.join(m['replaces'])}]\n" if m["replaces"] else "") + f"  east: {e[0]:.2f}\n  north: {e[1]:.2f}\n  elevation_m: {LEVEL[key][i]}\n  height_m: {m['height']}\n" + (f"  eave_m: {m['eave']}\n" if "eave" in m else "")
    print(key, "site %.0f m2" % g.area)
p = T + "constanta/overrides/meshes.yaml"; old = open(p, encoding="utf-8").read().split(MARK)[0]; open(p, "w", encoding="utf-8").write(old.rstrip("\n") + "\n" + MARK + text[0])
rec = old[old.index("cazino-constanta:"):].rstrip("\n").replace("mesh: ", "mesh: ../../constanta/overrides/"); open(T + "constanta-port/overrides/meshes.yaml", "w", encoding="utf-8").write(CASINO + rec + "\n" + MARK + text[1])
