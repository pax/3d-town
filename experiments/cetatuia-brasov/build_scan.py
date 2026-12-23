"""The light model for the town scene: the parts of build.py, moved onto the scan by scan-fit.json. build_scan.py <work folder>
Writes site/cetatuia-light.glb (to look at) and light.npz in the work folder: triangles, colours and parts, the ground heights of the scan, the outline of the site."""
import os, sys, json, numpy as np, shapely
from scipy.ndimage import distance_transform_edt, grey_opening, gaussian_filter, median_filter
from scipy.interpolate import RegularGridInterpolator
import build, kit
from kit import parts, export, floating
from fit_scan import move
from slim import tin, hidden, merge
W = sys.argv[1]; FIT = {k: (np.array(c), np.array(q)) for k, (c, q) in json.load(open("scan-fit.json")).items()}


def moved(poly, part): c, q = FIT[part]; c0, g = FIT["all"]; p = np.array(poly.exterior.coords)[:, :2]; return shapely.Polygon(move(q, move(g, np.c_[p, np.full(len(p), 5.)], c0), c)[:, :2]).buffer(0)


HILL = moved(build.MOUND, "retaining_wall").difference(moved(shapely.Polygon(kit.ccw(build.C2)), "main_block").buffer(1.5))   # the terrace without the main block and its yard
COURT = (build.COURTP.buffer(-.3).difference(HILL.buffer(-1.5)).simplify(.15), HILL.buffer(-.1).simplify(.15))
TOWN_COLOURS = dict(grass="#84a070", path="#aaa69a")                          # the ground colours of the town scene
# median brightness of each roof in the photo texture of the scan (0 to 255): shade included, so only half counts:
ROOF = dict(gate_house=144, gate_tower=104, house_e=113, house_ne=111, house_nw1=113, house_nw2=130, house_se=133, house_sw=129, long_house=127, main_block=100, north_tower=103, north_wing=115, stair_wing=143, watch_tower=93, west_tower=123)


def town_colour(part, c):
    """The bastions are weathered brick with grey stone (scan: #b4a898); the photo model had them in plain brick red. The roofs differ in brightness."""
    if part.startswith("bastion_") and c == build.BRICK: return "#ad8a76"
    if part in ROOF and c in ("#a9563c", "#b8654a"): f = np.clip((ROOF[part] / 115) ** .5, .88, 1.14); return "#%02x%02x%02x" % tuple(int(min(255, round(int(c[k:k + 2], 16) * f))) for k in (1, 3, 5))
    return c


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


def court(G, M, tol=.12):
    """The ground inside the walls."""
    a, b = COURT; parts["court"] = tin([(a, build.PAVE)], at_(G), tol) + tin([(b, kit.GRASS)], at_(M), tol)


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
        P = {k: v for k, v in parts.items() if k not in ("flag", "flag_cloth")}; L = [(k, i) for k in sorted(P) for i in range(len(P[k]))]; off = np.cumsum([0] + [len(P[k][i][0]) for k, i in L]); H = hidden(np.concatenate([np.asarray(P[k][i][0], float) for k, i in L])); new = {k: [] for k in P}; print("triangles %d, never seen %d" % (len(H), H.sum()))
        for (k, i), a, b in zip(L, off, off[1:]): new[k].append((merge(np.asarray(P[k][i][0], float)[~H[a:b]]) if k not in ("court", "surface") else np.asarray(P[k][i][0], float)[~H[a:b]], town_colour(k, P[k][i][1])))
        P = {k: [(t, c) for t, c in v if len(t)] for k, v in new.items()}; print({k: sum(len(t) for t, _ in v) for k, v in P.items()})
        write_mesh(os.path.join(d, "cetatuia-brasov.npz"), P, hull, low); print("highest point", round(max(float(t[:, :, 2].max()) for v in P.values() for t, _ in v if len(t)), 2))
