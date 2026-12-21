"""T01 part B: terrain of the Poiana Brașov window. GEDTM30 (pinned by the normal fetch) against Copernicus GLO-30 on the 10 m scene grid.
Usage (in pipeline/, PYTHONPATH set): python scripts/trails/terrain_survey.py CROP.osm OUT_DIR
Writes OUT_DIR/terrain.json and the pictures hillshade.png, diff.png, profiles.png."""
import json, sys, collections
from pathlib import Path
import numpy as np
import shapely
from shapely import LineString, Point
from pyproj import Transformer
import rasterio
from rasterio.transform import Affine
from rasterio.warp import Resampling, reproject
from scipy.ndimage import grey_opening, gaussian_filter
sys.path.insert(0, str(Path(__file__).resolve().parent))
import osmload
from pipeline import fetch
from pipeline.terrain import read_window


def load_terrain(source, window_path, glo_path, e0, n0, half, cell, crs):
    """The body of pipeline.terrain.load_terrain without the T1 check (T1 stops the build on this window: report T01, part C)."""
    with rasterio.open(window_path) as src:
        gedtm, tf = src.read(1).astype("float64"), src.transform
        bounds = rasterio.transform.array_bounds(*gedtm.shape, tf)
    glo, glo_tf = read_window(glo_path, bounds)
    arr, src_tf = (gedtm, tf) if source == "gedtm30" else (grey_opening(glo, size=5), glo_tf)
    n = int(round(2 * half / cell))
    dst_tf = Affine(cell, 0, e0 - half - cell / 2, 0, -cell, n0 + half + cell / 2)
    out = np.full((n + 1, n + 1), np.nan)
    reproject(arr, out, src_transform=src_tf, src_crs="EPSG:4326", dst_transform=dst_tf, dst_crs=crs, resampling=Resampling.cubic_spline, dst_nodata=np.nan)
    return out[::-1]

crop, outdir = sys.argv[1], Path(sys.argv[2]); outdir.mkdir(exist_ok=True, parents=True)
LON, LAT, HALF_SCENE, HALF_WIN, CELL, CRS = 25.558, 45.580, 3250.0, 3000.0, 10.0, "EPSG:3844"
fwd = Transformer.from_crs(4326, CRS, always_xy=True); back = Transformer.from_crs(CRS, 4326, always_xy=True)
e0, n0 = fwd.transform(LON, LAT)
m = HALF_SCENE + 150
cs = [back.transform(e0 + sx * m, n0 + sy * m) for sx in (-1, 1) for sy in (-1, 1)]
bounds = (min(c[0] for c in cs), min(c[1] for c in cs), max(c[0] for c in cs), max(c[1] for c in cs))
gpath, gsrc = fetch.ensure_gedtm30("poiana-brasov", bounds)
dem, _ = fetch.ensure_dem_tiles(bounds)
print("GEDTM30 window", gpath, gsrc["bytes"], "bytes", gsrc["sha256"][:12], "GLO-30 tiles", [p.name for p in dem])
# T1 of the build: median of GEDTM30 minus median of GLO-30 over the pinned window (stops the build above 10 m)
with rasterio.open(gpath) as _s:
    _g = _s.read(1).astype("float64"); _b = rasterio.transform.array_bounds(*_g.shape, _s.transform)
_glo, _ = read_window(dem, _b)
print("T1 median difference over the whole window: %.1f m" % (np.median(_g) - np.median(_glo)))
# 10 m grids (rows south to north), same call as the build
G = load_terrain("gedtm30", gpath, dem, e0, n0, HALF_SCENE, CELL, CRS)                # GEDTM30
Gp = load_terrain("glo30", gpath, dem, e0, n0, HALF_SCENE, CELL, CRS)                  # GLO-30 with the 5 x 5 opening (pipeline fallback)
with rasterio.open(gpath) as s:
    wb = rasterio.transform.array_bounds(*s.shape, s.transform)
glo, glo_tf = read_window(dem, wb)
n = int(round(2 * HALF_SCENE / CELL))
dst_tf = Affine(CELL, 0, e0 - HALF_SCENE - CELL / 2, 0, -CELL, n0 + HALF_SCENE + CELL / 2)
Gr = np.full((n + 1, n + 1), np.nan)
reproject(glo, Gr, src_transform=glo_tf, src_crs="EPSG:4326", dst_transform=dst_tf, dst_crs=CRS, resampling=Resampling.cubic_spline, dst_nodata=np.nan)
Gr = Gr[::-1]                                                                          # GLO-30 raw
ax = -HALF_SCENE + CELL * np.arange(n + 1)
def at(grid, x, y):
    i = np.clip((np.asarray(x) + HALF_SCENE) / CELL, 0, n - 1e-9); j = np.clip((np.asarray(y) + HALF_SCENE) / CELL, 0, n - 1e-9)
    i0, j0 = np.floor(i).astype(int), np.floor(j).astype(int); fx, fy = i - i0, j - j0
    return (grid[j0, i0] * (1 - fx) * (1 - fy) + grid[j0, i0 + 1] * fx * (1 - fy) + grid[j0 + 1, i0] * (1 - fx) * fy + grid[j0 + 1, i0 + 1] * fx * fy)
def local(lon, lat):
    e, nn = fwd.transform(lon, lat); return e - e0, nn - n0
R = {"window": dict(centre=[LON, LAT], half_scene_m=HALF_SCENE, half_survey_m=HALF_WIN, cell_m=CELL, gedtm_bytes=gsrc["bytes"], gedtm_file=gpath.name)}
sel = (np.abs(ax) <= HALF_WIN)
sub = lambda g: g[np.ix_(sel, sel)]
X, Y = np.meshgrid(ax, ax)
for name, g in (("gedtm30", G), ("glo30_raw", Gr), ("glo30_opened5", Gp)):
    s = sub(g)
    R[name] = dict(min=round(float(s.min()), 1), max=round(float(s.max()), 1), mean=round(float(s.mean()), 1), median=round(float(np.median(s)), 1))
# slope on the 10 m grid (degrees). Native 30 m cells: the grid is cubic resampled from them, so the 10 m slope is smoother than a 10 m DEM.
def slope(g):
    gy, gx = np.gradient(g, CELL)
    return np.degrees(np.arctan(np.hypot(gx, gy)))
S, Sr = slope(G), slope(Gr)
R["slope_share_pct_gedtm30"] = {f">{t}deg": round(100 * float((sub(S) > t).mean()), 2) for t in (10, 20, 30, 35, 40, 45)}
R["slope_share_pct_glo30"] = {f">{t}deg": round(100 * float((sub(Sr) > t).mean()), 2) for t in (10, 20, 30, 35, 40, 45)}
R["slope_percentiles_gedtm30"] = {f"p{p}": round(float(np.percentile(sub(S), p)), 1) for p in (50, 75, 90, 95, 99)}
R["slope_max_gedtm30"] = round(float(sub(S).max()), 1)
# the survey window is cut to 6000 m: nodes are the same grid; hillshade next
# ---- OSM objects
nodes, nt, ways, rels = osmload.load(crop)
def way_xy(w):
    return np.array([local(*nodes[nn]) for nn in ways[w][0] if nn in nodes])
def line_of(w):
    a = way_xy(w); return LineString(a) if len(a) > 1 else None
# named points: peaks, hut, station
pts = {}
for nn, tg in nt.items():
    if nn in nodes and tg.get("name") in ("Postăvaru", "Vârful Cristianul Mare", "Cabana Postăvaru", "Crucurul Mare", "Varna", "Pisiac", "Oabănu", "Șaua Paltinu", "Muchia Cheii") and (tg.get("natural") or tg.get("tourism")):
        pts[tg["name"]] = (nodes[nn], tg.get("ele"))
for w, (r, tg) in ways.items():
    if tg.get("name") == "Cabana Postăvaru" and w in ways and "Cabana Postăvaru" not in pts:
        a = way_xy(w); c = a.mean(0); pts["Cabana Postăvaru"] = (back.transform(c[0] + e0, c[1] + n0), tg.get("ele"))
# stations of the lifts with ele? list stations
station_rows = []
for w, (r, tg) in ways.items():
    if tg.get("aerialway") == "station":
        a = way_xy(w)
        if len(a) and np.abs(a.mean(0)).max() < HALF_WIN:
            c = a.mean(0); station_rows.append((tg.get("name"), tg.get("ele"), c))
rows = []
for k, (ll, ele) in list(pts.items()):
    x, y = local(*ll)
    if max(abs(x), abs(y)) > HALF_SCENE - 50:
        del pts[k]; continue
    rows.append(dict(name=k, osm_ele=ele, local=[round(x), round(y)], gedtm30=round(float(at(G, x, y)), 1), glo30_raw=round(float(at(Gr, x, y)), 1), glo30_opened5=round(float(at(Gp, x, y)), 1),
                     gedtm_max_3x3=round(float(G[int((y + HALF_SCENE) / CELL) - 3:int((y + HALF_SCENE) / CELL) + 4, int((x + HALF_SCENE) / CELL) - 3:int((x + HALF_SCENE) / CELL) + 4].max()), 1)))
for nm, ele, c in station_rows:
    rows.append(dict(name="station: " + str(nm), osm_ele=ele, local=[round(c[0]), round(c[1])], gedtm30=round(float(at(G, *c)), 1), glo30_raw=round(float(at(Gr, *c)), 1), glo30_opened5=round(float(at(Gp, *c)), 1)))
R["points"] = rows
# the sample cell value of the summit in the native 30 m GEDTM30: max in a 100 m radius
with rasterio.open(gpath) as s:
    pk = pts["Postăvaru"][0]
    r, c = s.index(*pk); w3 = s.read(1, window=((r - 2, r + 3), (c - 2, c + 3)))
    R["summit_native_gedtm30_5x5_max"] = round(float(w3.max()), 1); R["summit_native_gedtm30_cell_at_peak"] = round(float(s.read(1, window=((r, r + 1), (c, c + 1)))[0, 0]), 1)
    rawres = s.res
glo_r, glo_c = read_window(dem, (pk[0] - 0.0003, pk[1] - 0.0003, pk[0] + 0.0003, pk[1] + 0.0003))
R["summit_native_glo30_window_max"] = round(float(glo_r.max()), 1)
R["native_cell_deg"] = [float(rawres[0]), float(rawres[1])]
# ---- piste, forest, route lines: sample both models
def pl_for(pred):
    out = []
    for w, (r, tg) in ways.items():
        if pred(tg) and w in ways:
            ln = line_of(w)
            if ln is not None: out.append(ln)
    return out
pistes = pl_for(lambda t: t.get("piste:type") == "downhill")
lifts = pl_for(lambda t: t.get("aerialway") in ("cable_car", "gondola", "chair_lift", "platter", "drag_lift"))
rng = np.random.default_rng(1)
def sample_along(lines, step=10.0):
    xs, ys = [], []
    for ln in lines:
        for d in np.arange(0, ln.length, step):
            p = ln.interpolate(d); xs.append(p.x); ys.append(p.y)
    xs, ys = np.array(xs), np.array(ys); ok = (np.abs(xs) <= HALF_WIN) & (np.abs(ys) <= HALF_WIN)
    return xs[ok], ys[ok]
def diffstats(x, y, tag):
    d1 = at(Gr, x, y) - at(G, x, y); d2 = at(Gp, x, y) - at(G, x, y)
    R["diff_" + tag] = dict(n=int(len(x)), glo_raw_minus_gedtm=dict(mean=round(float(d1.mean()), 1), median=round(float(np.median(d1)), 1), p10=round(float(np.percentile(d1, 10)), 1), p90=round(float(np.percentile(d1, 90)), 1), absmax=round(float(np.abs(d1).max()), 1)),
                            glo_opened5_minus_gedtm=dict(mean=round(float(d2.mean()), 1), median=round(float(np.median(d2)), 1), p10=round(float(np.percentile(d2, 10)), 1), p90=round(float(np.percentile(d2, 90)), 1)))
    return d1
px, py = sample_along(pistes); diffstats(px, py, "on_piste_lines")
lx, ly = sample_along(lifts); diffstats(lx, ly, "on_lift_lines")
# forest polygons (union), distance from pistes/paths/roads
from shapely.ops import unary_union, polygonize
polys = []
for w, (r, tg) in ways.items():
    if (tg.get("natural") == "wood" or tg.get("landuse") == "forest") and r[0] == r[-1] and len(r) >= 4 and w in ways:
        a = way_xy(w); polys.append(shapely.make_valid(shapely.Polygon(a)))
for rid, (tg, mem) in rels.items():
    if tg.get("type") == "multipolygon" and (tg.get("natural") == "wood" or tg.get("landuse") == "forest"):
        outers = [line_of(mm[1]) for mm in mem if mm[0] == "way" and mm[2] in ("outer", "") and mm[1] in ways]
        inners = [line_of(mm[1]) for mm in mem if mm[0] == "way" and mm[2] == "inner" and mm[1] in ways]
        outers = [o for o in outers if o is not None]
        if outers:
            o = unary_union(list(polygonize(unary_union(outers))))
            inn = [i for i in inners if i is not None]
            if inn: o = o.difference(unary_union(list(polygonize(unary_union(inn)))))
            polys.append(shapely.make_valid(o))
forest = unary_union(polys)
W = shapely.box(-HALF_WIN, -HALF_WIN, HALF_WIN, HALF_WIN)
gx, gy = np.meshgrid(ax[sel][::3], ax[sel][::3])        # every 30 m
fin = shapely.contains_xy(forest, gx.ravel(), gy.ravel())
fx, fy = gx.ravel()[fin], gy.ravel()[fin]
diffstats(fx, fy, "in_forest_polygons_all_30m_grid")
# open ground: not in the forest polygons
ox, oy = gx.ravel()[~fin], gy.ravel()[~fin]
diffstats(ox, oy, "outside_forest_polygons_30m_grid")
# forest and above 1,700 m? elevation bands: difference by band of GEDTM30
band = {}
for lo, hi in ((600, 800), (800, 1000), (1000, 1200), (1200, 1400), (1400, 1600), (1600, 1900)):
    z = at(G, gx.ravel(), gy.ravel()); sel_b = (z >= lo) & (z < hi)
    if sel_b.sum() > 20:
        d = at(Gr, gx.ravel()[sel_b], gy.ravel()[sel_b]) - z[sel_b]
        band[f"{lo}-{hi}"] = dict(n=int(sel_b.sum()), mean=round(float(d.mean()), 1), median=round(float(np.median(d)), 1), forest_share_pct=round(100 * float(fin[sel_b].mean()), 0))
R["diff_by_elevation_band"] = band
R["forest_share_of_survey_window_pct"] = round(100 * float(fin.mean()), 1)
# ---- where does a 30 m grid fail
# 1. a piste is 20 to 40 m wide: no cell row holds the cut. 2. relief of the 10 m grid vs a 30 m native box: cell-to-cell max difference
gy_, gx_ = np.gradient(G, CELL)
# profile along Drumul Roșu / longest piste: elevation by distance, GEDTM30 vs GLO raw; step 10 m
longest = max(pistes, key=lambda l: l.length)
d = np.arange(0, longest.length, 5.0); pp = np.array([longest.interpolate(v).coords[0] for v in d])
prof = dict(len=round(longest.length), g=at(G, pp[:, 0], pp[:, 1]), r=at(Gr, pp[:, 0], pp[:, 1]))
R["longest_piste_profile"] = dict(length_m=round(longest.length), drop_gedtm30=round(float(prof["g"][0] - prof["g"][-1]), 1), mean_slope_deg=round(float(np.degrees(np.arctan((prof["g"][0] - prof["g"][-1]) / longest.length))), 1),
                                  max_local_slope_deg_gedtm30=round(float(np.degrees(np.arctan(np.abs(np.diff(prof["g"])).max() / 5.0))), 1),
                                  rms_diff_glo_minus_gedtm=round(float(np.sqrt(np.mean((prof["r"] - prof["g"]) ** 2))), 1))
# slope under pistes (10 m grid): median and share above the 25 deg limit of a red slope (assumed)
sp = at(S, px, py)
R["slope_on_piste_lines_deg"] = dict(median=round(float(np.median(sp)), 1), p90=round(float(np.percentile(sp, 90)), 1), share_gt30=round(100 * float((sp > 30).mean()), 1))
# 3. cell count across a typical piste (25 m): fraction of a 30 m cell
# ---- pictures
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
ext = (-HALF_SCENE, HALF_SCENE, -HALF_SCENE, HALF_SCENE)
ls = LightSource(azdeg=315, altdeg=35)
hs = ls.hillshade(G, vert_exag=1.5, dx=CELL, dy=CELL)
fig, ax_ = plt.subplots(figsize=(11, 11), dpi=110)
ax_.imshow(hs, cmap="gray", origin="lower", extent=ext)
cs_ = ax_.contour(X, Y, G, levels=np.arange(600, 1900, 100), colors="saddlebrown", linewidths=0.5, alpha=0.7)
ax_.clabel(cs_, fontsize=6, fmt="%d")
for ln in pistes: ax_.plot(*ln.xy, color="crimson", lw=1.2)
for ln in lifts: ax_.plot(*ln.xy, color="royalblue", lw=1.6)
for k, (ll, ele) in pts.items():
    x, y = local(*ll); ax_.plot(x, y, "k^", ms=5); ax_.annotate(f"{k}\n{ele or ''}", (x, y), fontsize=6, xytext=(3, 3), textcoords="offset points", color="black")
ax_.add_patch(plt.Rectangle((-HALF_WIN, -HALF_WIN), 2 * HALF_WIN, 2 * HALF_WIN, fill=False, ec="orange", lw=1.2))
ax_.set_title("GEDTM30 hillshade (10 m grid, 1.5x), contours 100 m; red = piste lines, blue = lifts; orange = 6 km survey square", fontsize=8)
ax_.set_xlim(-HALF_SCENE - 100, HALF_SCENE + 100); ax_.set_ylim(-HALF_SCENE - 100, HALF_SCENE + 100)
fig.savefig(outdir / "hillshade.png", bbox_inches="tight"); plt.close(fig)
fig, ax_ = plt.subplots(figsize=(11, 11), dpi=110)
D = Gr - G
im = ax_.imshow(D, cmap="RdBu_r", origin="lower", extent=ext, vmin=-20, vmax=20)
ax_.contour(X, Y, G, levels=np.arange(600, 1900, 100), colors="k", linewidths=0.3)
fc = shapely.get_coordinates(forest.boundary.intersection(shapely.box(-HALF_SCENE, -HALF_SCENE, HALF_SCENE, HALF_SCENE)))
plt.colorbar(im, ax=ax_, shrink=0.6, label="GLO-30 raw minus GEDTM30 (m)")
for ln in pistes: ax_.plot(*ln.xy, color="k", lw=0.8)
ax_.set_title("GLO-30 surface model minus GEDTM30 terrain model, 10 m grid", fontsize=9)
ax_.set_xlim(-HALF_SCENE, HALF_SCENE); ax_.set_ylim(-HALF_SCENE, HALF_SCENE)
fig.savefig(outdir / "diff.png", bbox_inches="tight"); plt.close(fig)
fig, axs = plt.subplots(2, 1, figsize=(11, 6.5), dpi=110)
axs[0].plot(d, prof["g"], label="GEDTM30"); axs[0].plot(d, prof["r"], label="GLO-30 raw", alpha=0.7); axs[0].legend(); axs[0].set_title(f"Profile along the longest piste line ({longest.length:.0f} m)", fontsize=9); axs[0].set_ylabel("m")
axs[1].plot(d, prof["r"] - prof["g"]); axs[1].set_ylabel("GLO-30 minus GEDTM30 (m)"); axs[1].set_xlabel("distance (m)")
fig.savefig(outdir / "profile.png", bbox_inches="tight"); plt.close(fig)
np.save(outdir / "gedtm_10m.npy", G); np.save(outdir / "glo_raw_10m.npy", Gr)
json.dump(R, open(outdir / "terrain.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(R, indent=1, ensure_ascii=False))
