"""The overview terrain of an area scene as a height grid (scene contract v2.36, brief T08): `overview-terrain.bin`.

The file holds a 28-byte header and the heights of the coarse grid as uint16. The viewer builds the meshes of the
overview pieces `ovt_<tile>` from it (positions, normals, uv, skirts). Everything is little endian.

    0   4  magic "OTG1"
    4   2  n: cells on each side (the grid has n + 1 nodes on each side); for a rectangle (scene contract v2.38), the cells in x
    6   2  0 for a square; for a rectangle, the cells in y (the grid has (ny + 1) x (n + 1) nodes)
    8   4  float32 cell_m
    12  4  float32 half_m: the grid covers -half_m .. +half_m on both axes; for a rectangle, half_m is half the width and half the depth is ny * cell_m / 2
    16  4  float32 height_offset_m
    20  4  float32 height_scale_m
    24  4  float32 skirt_bottom_m: the scene Y of the lower edge of the skirts
    28  .  (ny + 1) x (n + 1) uint16 (ny = n for a square), row j = node at local north -half + j * cell (south first), column i = east -half + i * cell
          height of the node = height_offset_m + value * height_scale_m (metres above the scene origin)
"""
import struct

import numpy as np

MAGIC = b"OTG1"
HEADER = struct.Struct("<4sHHfffff")
HEIGHT_SCALE_M = 0.1          # a coarser step when the relief does not fit 65,535 steps (a range over 6.5 km)


def pack(h, half, cell, skirt_bottom):
    """The bytes of the file. `h`: (ny + 1, n + 1) heights [row = y, column = x] in scene metres. `half`: half the side of a square, or `(half_x, half_y)`."""
    h = np.asarray(h, np.float64)
    n, ny = h.shape[1] - 1, h.shape[0] - 1
    assert 0 < n < 65536 and 0 < ny < 65536
    half = half[0] if isinstance(half, (tuple, list)) else half
    offset = np.float32(np.floor(h.min() * 10) / 10)
    scale = np.float32(HEIGHT_SCALE_M)
    while (h.max() - float(offset)) / float(scale) > 65534:
        scale = np.float32(scale * 2)
    q = np.round((h - float(offset)) / float(scale)).astype("<u2")
    return HEADER.pack(MAGIC, n, 0 if ny == n else ny, cell, half, offset, scale, skirt_bottom) + q.tobytes()


def unpack(data):
    """The grid of `pack`: {"n" (cells in x), "ny", "half" (half the width), "half_y", "cell", "h" (ny + 1, n + 1) float64, "skirt_bottom"}."""
    magic, n, ny, cell, half, offset, scale, bottom = HEADER.unpack_from(data)
    assert magic == MAGIC
    ny = ny or n
    q = np.frombuffer(data, "<u2", (n + 1) * (ny + 1), HEADER.size).reshape(ny + 1, n + 1)
    return {"n": n, "ny": ny, "half": float(half), "half_y": float(np.float32(ny * cell / 2)), "cell": float(cell), "h": float(offset) + q.astype(np.float64) * float(scale), "skirt_bottom": float(bottom)}
