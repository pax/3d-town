"""Cut a pinned orthophoto window into web-mercator map tiles (z/x/y), for a local background map (GISint test, owner 2026-12-21).

Input: a folder written by `python -m pipeline aerial-fetch` (PNG pieces and index.json, EPSG:3844, 0.5 m pixels).
Output: <out>/{z}/{x}/{y}.jpg or .webp (256 px, XYZ scheme) and <out>/metadata.json. No network. Local use only: the tiles are the photo itself.

    python scripts/aerial_tiles.py <pinned folder> <out folder> [--zmin 12] [--zmax 18] [--quality 85] [--format webp]

Needs rasterio (the pipeline environment has it). Memory stays small: the pieces are read through a VRT, tile by tile.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.windows import from_bounds

R = 6378137.0
HALF = math.pi * R
CREDIT = "Ortoimagini © Agenția de Informații Geospațiale a Apărării (MApN), CC BY 4.0"


def vrt_xml(index, folder):
    """A GDAL VRT over the PNG pieces (3 bands), placed by their EPSG:3844 boxes."""
    px = index["px_m"]
    xmin, ymin, xmax, ymax = index["bbox"]
    w, h = round((xmax - xmin) / px), round((ymax - ymin) / px)
    bands = []
    for b in (1, 2, 3):
        src = []
        for p in index["pieces"]:
            x0, _, _, y1 = p["bbox"]
            xo, yo = round((x0 - xmin) / px), round((ymax - y1) / px)
            src.append(f'<SimpleSource><SourceFilename relativeToVRT="0">{folder / p["file"]}</SourceFilename><SourceBand>{b}</SourceBand>'
                       f'<SrcRect xOff="0" yOff="0" xSize="{p["w"]}" ySize="{p["h"]}"/>'
                       f'<DstRect xOff="{xo}" yOff="{yo}" xSize="{p["w"]}" ySize="{p["h"]}"/></SimpleSource>')
        bands.append(f'<VRTRasterBand dataType="Byte" band="{b}">{"".join(src)}</VRTRasterBand>')
    return (f'<VRTDataset rasterXSize="{w}" rasterYSize="{h}"><SRS>{index["crs"]}</SRS>'
            f'<GeoTransform>{xmin}, {px}, 0, {ymax}, 0, {-px}</GeoTransform>{"".join(bands)}</VRTDataset>')


def tile_bounds(z, x, y):
    s = 2 * HALF / 2 ** z
    return -HALF + x * s, HALF - (y + 1) * s, -HALF + (x + 1) * s, HALF - y * s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--zmin", type=int, default=12)
    ap.add_argument("--zmax", type=int, default=18)
    ap.add_argument("--quality", type=int, default=85)
    ap.add_argument("--format", choices=["jpg", "webp"], default="jpg", help="webp: with alpha, clear where the photo has no pixel")
    a = ap.parse_args()
    index = json.loads((a.src / "index.json").read_text(encoding="utf-8"))
    vrt_path = a.out / "source.vrt"
    a.out.mkdir(parents=True, exist_ok=True)
    vrt_path.write_text(vrt_xml(index, a.src.resolve()), encoding="utf-8")
    counts, total = {}, 0
    with rasterio.open(vrt_path) as src, WarpedVRT(src, crs="EPSG:3857", resampling=Resampling.bilinear, add_alpha=True) as w:
        bx0, by0, bx1, by1 = w.bounds
        for z in range(a.zmin, a.zmax + 1):
            s = 2 * HALF / 2 ** z
            x0, x1 = int((bx0 + HALF) // s), int((bx1 + HALF) // s)
            y0, y1 = int((HALF - by1) // s), int((HALF - by0) // s)
            n = 0
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    tx0, ty0, tx1, ty1 = tile_bounds(z, x, y)
                    ix0, iy0, ix1, iy1 = max(tx0, bx0), max(ty0, by0), min(tx1, bx1), min(ty1, by1)      # the part of the tile in the photo
                    px = (tx1 - tx0) / 256
                    c0, c1 = round((ix0 - tx0) / px), round((ix1 - tx0) / px)
                    r0, r1 = round((ty1 - iy1) / px), round((ty1 - iy0) / px)
                    if c1 <= c0 or r1 <= r0:
                        continue
                    part = w.read(indexes=(1, 2, 3, 4), window=from_bounds(ix0, iy0, ix1, iy1, transform=w.transform),
                                  out_shape=(4, r1 - r0, c1 - c0), resampling=Resampling.average if z < a.zmax else Resampling.bilinear)
                    if not part[3].any():      # outside the photo
                        continue
                    rgba = np.zeros((4, 256, 256), dtype=np.uint8)
                    rgba[:, r0:r1, c0:c1] = part
                    rgba[3] = np.where(rgba[3] >= 128, 255, 0)      # a hard edge: no dark fringe from averaged alpha
                    rgba[:3, rgba[3] == 0] = 0
                    f = a.out / str(z) / str(x) / f"{y}.{a.format}"
                    f.parent.mkdir(parents=True, exist_ok=True)
                    if a.format == "webp":
                        Image.fromarray(np.moveaxis(rgba, 0, -1), "RGBA").save(f, "WEBP", quality=a.quality, method=4)
                    else:
                        Image.fromarray(np.moveaxis(rgba[:3], 0, -1)).save(f, "JPEG", quality=a.quality, optimize=True)
                    n += 1
                    total += f.stat().st_size
            counts[z] = n
            print(f"z{z}: {n} tiles", flush=True)
        from pyproj import Transformer
        t = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
        (lon0, lat0), (lon1, lat1) = t.transform(bx0, by0), t.transform(bx1, by1)
    meta = {"name": a.out.name, "format": a.format, "scheme": "xyz", "tile_px": 256, "minzoom": a.zmin, "maxzoom": a.zmax,
            "bounds": [round(lon0, 6), round(lat0, 6), round(lon1, 6), round(lat1, 6)], "tiles": counts, "bytes": total,
            "attribution": CREDIT, "image_date": "2017-2020", "source_crs": index["crs"], "source_px_m": index["px_m"],
            "notes": "Local copy for tests. The dataset record on data.gov.ro states CC BY 4.0; the map service states no licence. "
                     "The image is offset from OSM by a few metres; not corrected here. Tiles that the window covers in part are clear there (webp) or black (jpg)."}
    (a.out / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()
