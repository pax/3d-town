"""Spike 34: ground tint. Mask the buildings, smooth the ortho (normalised convolution), balance and stretch; one picture
plus the share of ground pixels that look green, by OSM class."""
import sys, json
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.ndimage import gaussian_filter, binary_dilation
from matplotlib.collections import PolyCollection
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from spike34_common import *
from spike34_sample import DX, DY
from pipeline.scene import PALETTE
from pipeline.features import split_features

img = load_ortho().astype(float)
H, W = img.shape[:2]
polys, bj, raw = load_polys()
sf = split_features(raw, 1250, forest=True)


def raster(geoms, shift=(DX, DY)):
    """Boolean pixel mask of a list of local-metre geometries (pixel-centre test)."""
    g = shapely.unary_union([x for x in geoms if x is not None and not x.is_empty])
    m = np.zeros((H, W), bool)
    for p in shapely.get_parts(g):
        if p.geom_type != "Polygon":
            continue
        pp = shapely.transform(p, lambda a: np.column_stack(local_to_px(a[:, 0], a[:, 1], *shift)))
        x0, y0, x1, y1 = pp.bounds
        c0, c1, r0, r1 = max(int(x0), 0), min(int(x1) + 1, W), max(int(y0), 0), min(int(y1) + 1, H)
        if c1 <= c0 or r1 <= r0:
            continue
        cc, rr = np.meshgrid(np.arange(c0, c1) + .5, np.arange(r0, r1) + .5)
        m[r0:r1, c0:c1] |= shapely.contains_xy(pp, cc, rr)
    return m


box = shapely.box(-1250, -1250, 1250, 1250)
bmask = raster([g.buffer(1.0) for g in polys.values()])
inside = raster([box])
lab = rgb2lab(white_balance(img))
green = (lab[..., 1] < -1.5) & (lab[..., 0] >= 35)
stats = {}
classes = {"OSM green park/garden": sf["green"], "OSM forest": sf["forest"], "road": sf["road"] + sf["main_road"], "plaza/pedestrian": sf["plaza"]}
used = np.zeros((H, W), bool)
for k, gs in classes.items():
    if not gs:
        continue
    m = raster(gs) & ~bmask & inside
    used |= m
    stats[k] = {"pixels": int(m.sum()), "looks_green": round(float(green[m].mean()), 3), "median_L": round(float(np.median(lab[..., 0][m])), 1),
                "median_a": round(float(np.median(lab[..., 1][m])), 2)}
rest = inside & ~bmask & ~used
stats["unmapped ground"] = {"pixels": int(rest.sum()), "looks_green": round(float(green[rest].mean()), 3), "median_L": round(float(np.median(lab[..., 0][rest])), 1),
                            "median_a": round(float(np.median(lab[..., 1][rest])), 2)}
print(json.dumps(stats, indent=1))

# tint: normalised convolution of the balanced colour over non-building pixels
w = (~bmask).astype(float)
sig = 3.0
bal = white_balance(img)
sm = np.stack([gaussian_filter(bal[..., i] * w, sig) for i in range(3)], -1) / np.maximum(gaussian_filter(w, sig), 1e-3)[..., None]
labs = rgb2lab(sm)
labs[..., 0] += 8
labs[..., 1:] *= 2.5
tint = lab2rgb(labs.reshape(-1, 3)).reshape(H, W, 3).astype(np.uint8)
tint[bmask] = (150, 150, 150)

# current palette ground: terrain tone, green, forest, road, plaza (buildings grey)
cur = np.empty((H, W, 3), np.uint8); cur[:] = PALETTE["terrain"]
for key, gs in (("green", sf["green"]), ("forest", sf["forest"]), ("road", sf["road"] + sf["main_road"]), ("plaza", sf["plaza"])):
    if gs:
        cur[raster(gs)] = PALETTE[key]
cur[bmask] = (150, 150, 150)
fig, axs = plt.subplots(1, 3, figsize=(24, 8.4))
c0, r0 = local_to_px(0, 0, DX, DY)
for ax, im, t in zip(axs, (img.astype(np.uint8), cur, tint), ("MApN orthophoto 1.5 m (raw)", "current ground (palette, OSM classes)",
                                                              "ortho tint (buildings masked, balanced, x2.5 chroma)")):
    ax.imshow(im, interpolation="bilinear"); ax.set_title(t, fontsize=13); ax.axis("off")
    ax.set_xlim(c0 - 833, c0 + 833); ax.set_ylim(r0 + 833, r0 - 833)
fig.tight_layout(); fig.savefig(WORK + "/pic3_ground.png", dpi=80)
