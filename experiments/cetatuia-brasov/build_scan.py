"""The light model for the town scene: the parts of build.py, moved onto the scan by scan-fit.json. build_scan.py <work folder>
Writes site/cetatuia-light.glb (to look at) and light.npz in the work folder: triangles, colours and parts, the ground heights of the scan, the outline of the site."""
import os, sys, json, numpy as np, shapely
from scipy.ndimage import distance_transform_edt, grey_opening, gaussian_filter, median_filter
from scipy.interpolate import RegularGridInterpolator
import build, kit
from kit import parts, export, floating
from fit_scan import move
W = sys.argv[1]; FIT = {k: (np.array(c), np.array(q)) for k, (c, q) in json.load(open("scan-fit.json")).items()}


def moved(poly, part): c, q = FIT[part]; c0, g = FIT["all"]; p = np.array(poly.exterior.coords)[:, :2]; return shapely.Polygon(move(q, move(g, np.c_[p, np.full(len(p), 5.)], c0), c)[:, :2]).buffer(0)


HILL = moved(build.MOUND, "retaining_wall").difference(moved(shapely.Polygon(kit.ccw(build.C2)), "main_block").buffer(1.5))   # the terrace without the main block and its yard
TOWN_COLOURS = dict(grass="#84a070", path="#aaa69a")                          # the ground colours of the town scene
STEP, X0, Y0, NX, NY = .5, -64., -52., 250, 232


def covered():
    """Cells under a wall, a roof or a bastion of the light model."""
    M = np.zeros((NY, NX), bool); C = shapely.points(*np.meshgrid(X0 + STEP * (np.arange(NX) + .5), Y0 + STEP * (np.arange(NY) + .5)))
    for k in parts:
        if k in ("flag", "flag_cloth", "terrace", "well"): continue
        t = np.concatenate([t for t, _ in parts[k]])[:, :, :2]; p = shapely.polygons(t); p = p[shapely.area(p) > 1e-3]; M |= shapely.intersects(shapely.unary_union(p).buffer(.6), C)
    return M


def fill(G, ok): return G[tuple(distance_transform_edt(~ok, return_distances=False, return_indices=True))]


def relief():
    """Ground heights of the scan at the middle of each cell (rows = y): `out` is the slope outside the walls and runs on under the fortress; `court` is the ground inside. NaN outside the scan."""
    z = np.load(W + "/scan.npz"); v = z["X"].astype(float)[z["F"]]; n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); c = v[n[:, 2] > .7 * np.linalg.norm(n, axis=1)].mean(1)
    i, j = ((c[:, 0] - X0) / STEP).astype(int), ((c[:, 1] - Y0) / STEP).astype(int); G = np.full((NY, NX), 99.); np.minimum.at(G, (j, i), c[:, 2]); seen = G < 90; near = distance_transform_edt(~seen) < 4
    XY = np.meshgrid(X0 + STEP * (np.arange(NX) + .5), Y0 + STEP * (np.arange(NY) + .5)); inner = shapely.contains_xy(build.FORT, *XY); free = seen & ~covered(); smooth = lambda A: gaussian_filter(np.minimum(grey_opening(A, 5), median_filter(A, 25) + .3), 1.2)
    out = smooth(fill(G, free & ~shapely.contains_xy(build.FORT.buffer(.8), *XY))); court = smooth(fill(G, free & shapely.contains_xy(build.COURTP, *XY) & ~shapely.contains_xy(build.MOUND.buffer(.8), *XY))); mound = smooth(fill(G, free & shapely.contains_xy(HILL.buffer(-.5), *XY)))
    out = np.where(inner, out - .6, out); out[~(near | inner)] = np.nan; return out, court, mound


def FIT_Z(k): c, q = FIT["bastion_" + k]; c0, g = FIT["all"]; p = np.r_[np.mean(build.BPOLY[k].exterior.coords, axis=0)[:2], build.BAST[k][3]][None]; return move(q, move(g, p, c0), c)[0, 2]


def stand(g, floors, x, y):
    z = g(x, y)
    for k, f in floors.items(): z = np.where(shapely.contains_xy(build.BPOLY[k], x, y), f, z)
    c, q = FIT["main_block"]; c0, g_ = FIT["all"]; return np.where(shapely.contains_xy(shapely.Polygon(kit.ccw(build.C2)), x, y), move(q, move(g_, np.array([[0, 0, build.YARD_Z]]), c0), c)[0, 2], z)


def at_(G): f = RegularGridInterpolator((Y0 + STEP * (np.arange(NY) + .5), X0 + STEP * (np.arange(NX) + .5)), G, bounds_error=False, fill_value=None); return lambda x, y: f(np.stack([y, x], -1))


def court(G, M):
    """The ground inside the walls, cut into 3 m cells."""
    for poly, H, h in ((build.COURTP.buffer(-.3).difference(HILL.buffer(-1.5)), G, build.PAVE), (HILL.buffer(-.1), M, kit.GRASS)):
        x0, y0, x1, y1 = poly.bounds; T = [np.array(t.exterior.coords)[:3] for x in np.arange(x0, x1, 3) for y in np.arange(y0, y1, 3) for c in [poly.intersection(shapely.box(x, y, x + 3, y + 3))] if c.area > 1e-3 for c in getattr(c, "geoms", [c]) if c.geom_type == "Polygon" for t in shapely.constrained_delaunay_triangles(c).geoms]
        T = np.array(T); t = np.dstack([T, at_(H)(T[..., 0], T[..., 1])[..., None]]); w = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2] < 0; t[w] = t[w][:, ::-1]; parts.setdefault("court", []).append((t, h))


if __name__ == "__main__":
    build.main_block(); build.towers(); build.annex(); build.long_house(); build.ring_houses(); [build.bastion(k) for k in build.BAST]; build.terraces()
    c0, g = FIT["all"]; FEET = {k: [t.reshape(-1, 3)[:, 2] < build.ground(t.reshape(-1, 3)[:, 0], t.reshape(-1, 3)[:, 1]) + .45 for t, _ in parts[k]] for k in parts}
    for k in list(parts):
        c, q = FIT.get(k, (np.zeros(3), np.zeros(10))); parts[k] = [(move(q, move(g, np.asarray(t, float).reshape(-1, 3), c0), c).reshape(-1, 3, 3), h) for t, h in parts[k]]
    o, cg, mg = relief(); court(cg, mg); np.savez_compressed("relief.npz", x0y0step=[X0 + STEP / 2, Y0 + STEP / 2, STEP], out=np.round(o, 2).astype("<f4")); GO, GC, GM = at_(np.nan_to_num(fill(o, np.isfinite(o)))), at_(cg), at_(mg)
    for k in parts:                                                         # every foot goes 1.2 m into the ground outside, so that no wall stands in the air
        if k in ("court", "flag_cloth", "terrace", "well"): continue
        for (t, _), feet in zip(parts[k], FEET[k]):
            p = t.reshape(-1, 3); d = np.c_[p[:, 0], p[:, 1]]; gnd = np.where(shapely.contains_xy(HILL, *d.T), GM(*d.T), np.where(shapely.contains_xy(build.COURTP, *d.T), GC(*d.T), GO(*d.T))); low = feet | (p[:, 2] < gnd + .2); p[low, 2] = np.minimum(p[low, 2], gnd[low] - 1.2)
    kit.ground = lambda x, y: np.where(shapely.contains_xy(HILL, x, y), GM(x, y), np.where(shapely.contains_xy(build.COURTP, x, y), GC(x, y), GO(x, y)))
    floors = {k: float(FIT_Z(k)) for k in build.BAST}; g0 = kit.ground
    kit.ground = lambda x, y: stand(g0, floors, x, y)
    export("site/cetatuia-light.glb"); cloth = parts.pop("flag_cloth"); print("in the air:", floating() or "nothing"); parts["flag_cloth"] = cloth
    if "--town" in sys.argv:                                               # the files for the Brașov scene (docs/specs/mesh-landmarks.md)
        sys.path.insert(0, os.environ.get("MESH_PIPELINE") or os.path.join(build.H, "..", "..", "pipeline")); from pipeline.meshes import write_mesh
        import around; ground_, hull, low = around.apron(); print("altitude of z = 0: %.2f m" % (646.5 + around.OFF)); d = os.path.join(build.H, "..", "..", "towns", "brasov", "overrides"); parts["surface"] = [(t, TOWN_COLOURS[c]) for t, c in ground_]
        P = {k: v for k, v in parts.items() if k not in ("flag", "flag_cloth")}
        write_mesh(os.path.join(d, "cetatuia-brasov.npz"), P, hull, low); print("highest point", round(max(float(t[:, :, 2].max()) for v in P.values() for t, _ in v if len(t)), 2))
