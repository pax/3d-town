"""Brief 53 pictures. Usage: python scripts/shift53_pics.py OUTDIR NEW_ROOT town...
1. `ov_<town>_<north|south>.png`: footprint outlines on the photo, left with the scene shift, right with the shift field (window 80 m).
2. `audit_<town>.png`: 40 roofs of the block with the largest field-scene difference: photo at the field shift with the outline, then the colour before (baseline release) and after."""
import sys, json, random
from pathlib import Path
import numpy as np, shapely
from PIL import Image, ImageDraw
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).parent))
from shift53_measure import load, BASE
from pipeline import aerial


def crop(ortho, e0, n0, cx, cy, half, scene, field, res=0.25):
    n = int(2 * half / res)
    u = (np.arange(n) + 0.5) * res - half
    X, Y = np.meshgrid(cx + u, cy - u)           # row 0 = north
    if field is None:
        sx, sy = scene
    else:
        sx, sy = field.at(X, Y)
    c, r = ortho.to_px(X + e0 + sx, Y + n0 + sy)
    im = np.stack([ndimage.map_coordinates(ortho.rgb[..., k].astype(np.float32), [r - 0.5, c - 0.5], order=1, mode="nearest") for k in range(3)], -1)
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)), n


def outline(img, polys, cx, cy, half, res=0.25, col=(255, 255, 0)):
    d = ImageDraw.Draw(img)
    for p in polys:
        for g in ([p] if p.geom_type == "Polygon" else list(p.geoms)):
            d.line([((x - cx + half) / res, (cy + half - y) / res) for x, y in g.exterior.coords], fill=col, width=1)


def main(out, root, towns):
    out = Path(out)
    for tid in towns:
        cfg, rings, e0, n0 = load(tid)
        gain = (cfg.get("aerial") or {}).get("grade", {}).get("gain")
        if gain:
            aerial.GRADE[tid] = gain
        ortho = aerial.Ortho(tid)
        st = json.loads((Path(root) / tid / "manifest.json").read_text())["stats"]["aerial"]
        scene = tuple(st["shift_m"])
        field = aerial.ShiftField.from_stats(st["shift_field"])
        polys = [shapely.Polygon(r) for r in rings]
        tree = shapely.STRtree(polys)
        diff = np.hypot(field.dx - scene[0], field.dy - scene[1])
        ny, nx = diff.shape
        for end, j in (("north", ny - 1), ("south", 0)):
            cen = np.array([[q.centroid.x, q.centroid.y] for q in polys])
            best = (-1, 0, 0, 0)
            for i in range(nx):       # in the end row: the building with most neighbours within 40 m, in a block whose shift differs from the scene shift
                inb = cen[(cen[:, 0] >= field.minx + i * field.cw) & (cen[:, 0] < field.minx + (i + 1) * field.cw)
                          & (cen[:, 1] >= field.miny + j * field.ch) & (cen[:, 1] < field.miny + (j + 1) * field.ch)]
                for q in inb[::5]:
                    k = int((np.hypot(*(cen - q).T) < 40).sum())
                    if k > best[0] and diff[j, i] > 1.0:
                        best = (k, i, q[0], q[1])
            _, i, cx, cy = best
            half = 40.0
            ims = []
            for fld in (None, field):
                im, _ = crop(ortho, e0, n0, cx, cy, half, scene, fld)
                outline(im, [polys[k] for k in tree.query(shapely.box(cx - half, cy - half, cx + half, cy + half))], cx, cy, half)
                ims.append(im.resize((480, 480), Image.NEAREST))
            sheet = Image.new("RGB", (970, 480), (255, 255, 255))
            sheet.paste(ims[0], (0, 0)); sheet.paste(ims[1], (490, 0))
            sheet.save(out / f"ov_{tid}_{end}.png")
            print(tid, end, "block", (i, j), "centre", (round(cx), round(cy)), "scene", scene, "field", (float(field.dx[j, i]), float(field.dy[j, i])), flush=True)
        # audit: the block with the largest difference
        cnt = {}
        for q in polys:
            ii, jj = int((q.centroid.x - field.minx) // field.cw), int((q.centroid.y - field.miny) // field.ch)
            cnt[jj, ii] = cnt.get((jj, ii), 0) + 1
        j, i = max(((jj, ii) for (jj, ii), n in cnt.items() if n >= 60 and 0 <= jj < ny and 0 <= ii < nx), key=lambda t: diff[t])   # worst block with at least 60 buildings
        bx0, by0 = field.minx + i * field.cw, field.miny + j * field.ch
        old = json.loads((BASE / tid / "buildings.json").read_text())["buildings"]
        new = json.loads((Path(root) / tid / "buildings.json").read_text())["buildings"]
        ids = [k for k, v in new.items() if v.get("kind") == "building" and bx0 <= v["centroid"][0] < bx0 + field.cw and by0 <= -v["centroid"][1] < by0 + field.ch and k in old]
        random.Random(53).shuffle(ids)
        ids = ids[:40]
        W = 8
        tiles = []
        for k in ids:
            x, y = new[k]["centroid"][0], -new[k]["centroid"][1]       # the centroid of buildings.json has y = -north
            im, _ = crop(ortho, e0, n0, x, y, 20.0, scene, field)
            outline(im, [polys[q] for q in tree.query(shapely.Point(x, y).buffer(1))] if False else [polys[q] for q in tree.query(shapely.box(x - 20, y - 20, x + 20, y + 20))], x, y, 20.0)
            im = im.resize((160, 160), Image.NEAREST)
            d = ImageDraw.Draw(im)
            ho, hn = old[k].get("roof_colour", "#808080"), new[k].get("roof_colour", "#808080")
            d.rectangle([0, 128, 79, 159], fill=ho); d.rectangle([80, 128, 159, 159], fill=hn)
            d.text((2, 2), f"{k} {'same' if ho == hn else 'chg'}", fill=(255, 255, 255))
            tiles.append(im)
        sheet = Image.new("RGB", (W * 164, ((len(tiles) + W - 1) // W) * 164), (0, 0, 0))
        for n, t in enumerate(tiles):
            sheet.paste(t, ((n % W) * 164, (n // W) * 164))
        sheet.save(out / f"audit_{tid}.png")
        print(tid, "audit block", (i, j), "buildings", len(ids), "changed colour", sum(old[k].get("roof_colour") != new[k].get("roof_colour") for k in ids), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
