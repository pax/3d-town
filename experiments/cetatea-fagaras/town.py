"""The two models as ready meshes of the town `fagaras` (docs/specs/mesh-landmarks.md): town.py -> towns/fagaras/overrides/.

Ground: each model brings a flat relief, so no foot follows the 10 m terrain of the town. The island is flat in reality, but the
terrain model carries the castle as a hill of 6 m (424 to 433 m on the island). The relief puts the island and the moat at one level;
the town draws the moat (OSM water) and the two bridges on it, and they stay outside the walls. A relief under the walls alone would
leave the moat on a slope, and the water would climb a wall."""
import os, sys, numpy as np, shapely
from shapely.geometry import Polygon
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "monument_kit"), os.path.join(HERE, "..", "..", "pipeline")]
import build, cathedral, kit
from pipeline.meshes import write_mesh

OUT = os.path.join(HERE, "../../towns/fagaras/overrides")
STEP = 2.5                                   # the grid of the reliefs
ELEV = dict(fortress=427.0, cathedral=429.6)  # z = 0 of each model: the median of the terrain round the site (GEDTM30, town grid)


def relief(area):
    """Level ground (z = 0 of the model) under `area`, the terrain of the town elsewhere."""
    x0, y0, x1, y1 = area.bounds; X, Y = np.meshgrid(np.arange(x0 - STEP, x1 + 2 * STEP, STEP), np.arange(y0 - STEP, y1 + 2 * STEP, STEP))
    z = np.where(shapely.contains(area.buffer(STEP * 1.5), shapely.points(X, Y)), 0.0, np.nan)
    return (X[0, 0], Y[0, 0], STEP, z)


def fortress(lod):
    parts = {k: v for k, v in build.build(lod).items()}
    out = dict(parts); paths = build.footpaths(build.osm())[0].simplify(.4)
    kit.parts.clear(); build.flat("paths", paths, .15, build.PAVE); out.update(kit.parts)
    return out


def church(lod):
    kit.parts.clear(); cathedral.build(lod)
    return dict(kit.parts)


def count(parts): return sum(len(t) for p in parts.values() for t, _ in p)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); A = build.osm()
    for name, make, hull, area in (("fortress", fortress, Polygon(A["island"]).simplify(1.0), Polygon(A["water"]).buffer(10)),
                                   ("cathedral", church, Polygon(cathedral.outline()), Polygon(cathedral.outline()).buffer(15))):
        near, far = make("town"), make("over")
        write_mesh(os.path.join(OUT, name + "-fagaras.npz"), near, np.array(hull.exterior.coords)[:-1], relief(area), overview=far)
        print(name, count(near), "triangles,", count(far), "in the overview")
