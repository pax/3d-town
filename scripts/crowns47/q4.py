"""Question 4: the yard green patch on the Sibiu hall roof. Print its index and texture, and the cost of thresholds."""
import json
import numpy as np
from scipy import ndimage
from lib import *

rows, ctx = analyse("sibiu")
g, d = ctx["grid"], ctx["d"]
index, texture, veg = ctx["index"], ctx["texture"], ctx["veg"]
masks = {"building": g.raster(shapely.union_all(d["bpolys"]).buffer(ag.BUILDING_GROW_M)), "road": g.raster(d["g"]["road"]),
         "mapped": g.raster(d["g"]["mapped"]), "forest": g.raster(d["g"]["forest"])}
free = ~(masks["building"] | masks["road"] | masks["mapped"] | masks["forest"])
nc = d["g"]["no_crown"]
nocr = g.raster(nc.buffer(2.0)) if nc is not None and not nc.is_empty else np.zeros(veg.shape, bool)
yard0 = ndimage.binary_opening(veg & free, np.ones((3, 3), bool))
def yard(ri, tx, open_px=5):
    roofy = ndimage.binary_opening((index < ri) & (texture < tx), np.ones((open_px, open_px), bool))
    roof = yard0 & ~(yard0 & nocr) & ndimage.binary_dilation(roofy, np.ones((3, 3), bool))
    return yard0 & ~(yard0 & nocr) & ~roof
cur = yard(ag.ROOF_INDEX, ag.ROOF_TEXTURE)
lab, n = ndimage.label(cur)
_sz = ndimage.sum(cur, lab, range(1, n + 1)) * .25
cur_ok = float(sum(s_ for s_ in _sz if s_ >= 25))
# components in the hall window
cols, rws = np.meshgrid(np.arange(g.w), np.arange(g.h))
X, Y = g.to_local(cols + .5, rws + .5)
win = (X > 205) & (X < 250) & (Y < -185) & (Y > -230)
print("components (>=25 m2) in the hall window of the current yard mask:")
comp = []
for i in range(1, n + 1):
    m = lab == i
    a = m.sum() * 0.25
    if a < 25 or not (m & win).any():
        continue
    cx, cy = float(X[m].mean()), float(Y[m].mean())
    ov = shapely.Point(cx, cy).within(shapely.union_all(d["bpolys"]))
    print(f"  id {i} area {a:.0f} m2 centre ({cx:.1f},{cy:.1f}) index mean {index[m].mean():.3f} (p10 {np.quantile(index[m], .1):.3f}, p90 {np.quantile(index[m], .9):.3f}) texture mean {texture[m].mean():.2f} (p10 {np.quantile(texture[m], .1):.2f} p90 {np.quantile(texture[m], .9):.2f}) in OSM building: {ov}")
    comp.append((i, a, cx, cy))
json.dump(comp, open(W + "q4-comps.json", "w"))
# town-wide stats of yard pixels
print("town yard0 px index/texture quantiles:", np.quantile(index[yard0], [.1, .25, .5, .75, .9]).round(3), np.quantile(texture[yard0], [.1, .25, .5, .75, .9]).round(2))
base = cur.sum() * .25
print("current yard m2 (all sizes)", base, "yard0 m2", yard0.sum() * .25)
print("threshold sweep: (index, texture) -> yard m2 removed vs current; green m2 for components >=25 m2; crowns removed vs now")
kept = [r for r in rows if r["status"] == "kept"]
for ri, tx in [(0.13, 9), (0.14, 9), (0.15, 9), (0.16, 9), (0.18, 9), (0.13, 10), (0.13, 11), (0.13, 12), (0.14, 10), (0.15, 10), (0.15, 11), (0.16, 11)]:
    y = yard(ri, tx)
    lb, nn = ndimage.label(y)
    sz = ndimage.sum(y, lb, range(1, nn + 1)) * .25 if nn else []
    ok = np.isin(lb, [i + 1 for i, s in enumerate(sz) if s >= 25])
    # the hall patches: do any pixels of the hall components remain
    left = sum(int((ok & (lab == i)).sum() * .25) for i, *_ in comp)
    # crowns: roof test with these thresholds, on crowns that passed other filters
    lost = 0
    for r in rows:
        if r["status"] not in ("kept", "roof"): continue
        if r["status"] == "kept" and not (r["index"] < ri and r["texture"] < tx): continue
        if r["status"] == "roof" and (r["index"] < ri and r["texture"] < tx): continue
        lost += 1 if r["status"] == "kept" else 0
    newkept = sum(1 for r in rows if r["status"] in ("kept", "roof") and not (r["index"] < ri and r["texture"] < tx))
    print(f"  index<{ri} tex<{tx}: green m2 (>=25) {ok.sum()*.25:.0f}, hall-window comps left {left} m2, crowns kept {newkept} (now {len(kept)})")

print("--- patches 712 and 715: threshold pairs that remove them (share of the two patches removed), cost in Sibiu")
patch = np.isin(lab, [712, 715])
print("patch px", int(patch.sum()), "m2", patch.sum() * .25)
for ri, tx in [(0.13, 9), (0.16, 14), (0.18, 14), (0.18, 16), (0.2, 16), (0.2, 18), (0.22, 20), (0.25, 20), (0.25, 25)]:
    y = yard(ri, tx)
    lb, nn = ndimage.label(y)
    sz = ndimage.sum(y, lb, range(1, nn + 1)) * .25 if nn else []
    ok = np.isin(lb, [i + 1 for i, s in enumerate(sz) if s >= 25])
    removed_patch = 1 - (ok & patch).sum() / patch.sum()
    nk = sum(1 for r in rows if r["status"] in ("kept", "roof") and not (r["index"] < ri and r["texture"] < tx))
    print(f"  index<{ri} tex<{tx}: patch removed {removed_patch*100:.0f} %, green m2 {ok.sum()*.25:.0f} (now {cur_ok:.0f}) lost {cur_ok-ok.sum()*.25:.0f} m2 ({(1-ok.sum()*.25/cur_ok)*100:.0f} %), crowns kept {nk} of 700 (lost {700-nk})")

# picture: what index<0.16 and texture<14 would remove in Sibiu (red), against the current rule
ri, tx = 0.16, 14
y_new, y_cur = yard(ri, tx), cur
img = g.rgb.copy().astype(np.float32)
lost_px = y_cur & ~y_new
img[lost_px] = img[lost_px] * 0.3 + np.array([255, 0, 0]) * 0.7
img[y_new] = img[y_new] * 0.6 + np.array([255, 255, 0]) * 0.4
from PIL import Image, ImageDraw
S = 1600 / g.w
im = Image.fromarray(img.clip(0, 255).astype(np.uint8)).resize((1600, int(g.h * S)), Image.BILINEAR)
dr = ImageDraw.Draw(im)
for r in rows:
    if r["status"] not in ("kept",): continue
    c, rr = g.to_px(r["x"], r["y"]); k = r["r"] / 0.5 * S
    gone = r["index"] < ri and r["texture"] < tx
    dr.ellipse([c * S - k, rr * S - k, c * S + k, rr * S + k], outline=(255, 0, 0) if gone else (0, 255, 0), width=1)
im.save(W + "q4-sibiu-threshold.png")
print("picture written", im.size)
