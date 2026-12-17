"""Brief 47: re-run the crown filters of aerial_green.extract on the dumped inputs and keep the status and features of each raw crown.
Read-only use of pipeline.aerial_green; no change to the pipeline."""
import json, pickle
import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFont
from pipeline.aerial import Ortho, PX_M
from pipeline import aerial_green as ag

W = "/Volumes/geana/NAS-devbox/3d-cities/work/crowns-47/"


def load(town):
    d = pickle.load(open(W + f"in-{town}.pkl", "rb"))
    d["bpolys"] = [shapely.from_wkb(b) for b in d["buildings"]]
    d["g"] = {k: (shapely.from_wkb(v) if v is not None else None) for k, v in d["geoms"].items()}
    return d


def analyse(town):
    """Return (rows, ctx). rows: list of dicts per raw crown: x, y, r, status, index, texture."""
    d = load(town)
    shift = tuple(d["cfg"]["_aerial"]["shift_m"])
    o = Ortho(town)
    grid = ag.Grid(o, d["e0"], d["n0"], d["half"], shift)
    built = shapely.union_all(d["bpolys"]).buffer(ag.BUILDING_GROW_M)
    masks = {"building": grid.raster(built), "road": grid.raster(d["g"]["road"]), "mapped": grid.raster(d["g"]["mapped"]),
             "forest": grid.raster(d["g"]["forest"])}
    nc = d["g"].get("no_crown")
    veg, lum = ag.vegetation(grid.rgb)
    index, texture = ag.roofness(grid.rgb)
    nocr = grid.raster(nc.buffer(ag.NO_CROWN_BUFFER_M)) if nc is not None and not nc.is_empty else np.zeros(veg.shape, bool)
    raw = ag.crowns(veg, lum)
    ot = np.array(d["osm_trees"], float).reshape(-1, 2)
    half = d["half"]
    rows = []
    for c, r, rad in raw:
        x, y = (float(v) for v in grid.to_local(c + 0.5, r + 0.5))
        k = int(np.ceil(rad / PX_M))
        yy, xx = np.mgrid[max(r - k, 0):min(r + k + 1, veg.shape[0]), max(c - k, 0):min(c + k + 1, veg.shape[1])]
        disk = np.hypot(yy - r, xx - c) <= k
        ix, tx = float(index[yy, xx][disk].mean()), float(texture[yy, xx][disk].mean())
        if abs(x) >= half - 0.5 or abs(y) >= half - 0.5: st = "edge"
        elif masks["building"][r, c] or masks["road"][r, c] or masks["forest"][r, c]: st = "old_filter"
        elif len(ot) and (np.hypot(*(ot - [x, y]).T) <= ag.OSM_TREE_NEAR_M).any(): st = "osm_near"
        elif nocr[r, c]: st = "zone"
        elif ix < ag.ROOF_INDEX and tx < ag.ROOF_TEXTURE: st = "roof"
        else: st = "kept"
        rows.append(dict(x=round(x, 2), y=round(y, 2), r=round(float(rad), 1), status=st, index=round(ix, 3), texture=round(tx, 2), c=c, r_px=r))
    ctx = dict(d=d, grid=grid, ortho=o, shift=shift, index=index, texture=texture, veg=veg, lum=lum)
    return rows, ctx


def overlap(rows, ctx):
    """Add `ov`: share of the disc area inside the union of the footprints (unbuffered)."""
    bu = shapely.union_all(ctx["d"]["bpolys"])
    shapely.prepare(bu)
    for r in rows:
        disc = shapely.Point(r["x"], r["y"]).buffer(r["r"], 16)
        r["ov"] = round(float(disc.intersection(bu).area / disc.area), 3) if bu.intersects(disc) else 0.0


def tile(ctx, x, y, r, label, half=20.0, size=256, polys=None, extra=None):
    """40 m square crop around (x, y), ring of the disc, optional footprint outlines. Return a PIL image."""
    g, o = ctx["grid"], ctx["ortho"]
    def px(xx, yy):
        c, rr = o.to_px(np.asarray(xx) + ctx["d"]["e0"] + ctx["shift"][0], np.asarray(yy) + ctx["d"]["n0"] + ctx["shift"][1]); return c, rr
    c0, r0 = px(x - half, y + half); c1, r1 = px(x + half, y - half)
    c0, r0, c1, r1 = int(round(c0)), int(round(r0)), int(round(c1)), int(round(r1))
    H, Wd = o.rgb.shape[:2]
    crop = np.zeros((r1 - r0, c1 - c0, 3), np.uint8)
    a0, b0, a1, b1 = max(c0, 0), max(r0, 0), min(c1, Wd), min(r1, H)
    crop[b0 - r0:b1 - r0, a0 - c0:a1 - c0] = o.rgb[b0:b1, a0:a1]
    S = size / crop.shape[1]
    im = Image.fromarray(crop).resize((size, int(crop.shape[0] * S)), Image.BICUBIC)
    dr = ImageDraw.Draw(im)
    P = lambda xx, yy: tuple((np.array(px(xx, yy)) - [c0, r0]) * S)
    if polys:
        box = shapely.box(x - half - 5, y - half - 5, x + half + 5, y + half + 5)
        for p in polys:
            if p.intersects(box):
                for q in shapely.get_parts(p):
                    if q.geom_type == "Polygon":
                        dr.line([P(*c) for c in q.exterior.coords], fill=(0, 255, 255), width=1)
    a = P(x, y); k = r / PX_M * S
    dr.ellipse([a[0] - k, a[1] - k, a[0] + k, a[1] + k], outline=(255, 0, 255), width=1)
    dr.rectangle([0, 0, 40, 13], fill=(0, 0, 0)); dr.text((2, 1), str(label), fill=(255, 255, 0))
    return im


def sheet(tiles, path, cols=5, size=256):
    rows = (len(tiles) + cols - 1) // cols
    sh = Image.new("RGB", (cols * (size + 2), rows * (size + 2)), (40, 40, 40))
    for i, t in enumerate(tiles):
        sh.paste(t, ((i % cols) * (size + 2), (i // cols) * (size + 2)))
    sh.save(path)
