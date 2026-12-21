"""Square tiles of the detailed scene (scene contract v2).

The scene is a square of `size_m` (or a rectangle `[width, depth]`), centred on the origin. Tiles are squares of `tile_m` with their grid lines on
the origin: tile edges lie at +-tile_m/2 + k * tile_m. An odd number of tiles on a side puts the origin in the
middle of the centre tile. Tile (i, j): `i` counts from the west edge, `j` from the north edge. Tile bounds are
scene coordinates (x east, z south). Local coordinates (x east, y north) are the ones of the other stages.
"""
from dataclasses import dataclass

import numpy as np


def halves(size):
    """(x, y) of an extent given as one number (a square) or a pair (a rectangle, brief T09). Used for half sides and for full sides."""
    if isinstance(size, (list, tuple, np.ndarray)):
        return float(size[0]), float(size[1])
    return float(size), float(size)


@dataclass(frozen=True)
class Tiling:
    """`size_m`: the side of a square scene, or `(width, depth)` of a rectangle (scene contract v2.38; brief T09). Each side is an odd multiple of `tile_m`."""
    size_m: object
    tile_m: float

    def __post_init__(self):
        for side in self.sides:
            n = side / self.tile_m
            if abs(n - round(n)) > 1e-9 or round(n) % 2 == 0:
                raise ValueError(f"size_m {self.size_m} must be an odd multiple of tile_m {self.tile_m}")

    @property
    def sides(self):
        return (float(self.size_m[0]), float(self.size_m[1])) if isinstance(self.size_m, (list, tuple)) else (float(self.size_m),) * 2

    @property
    def nx(self):
        return int(round(self.sides[0] / self.tile_m))

    @property
    def ny(self):
        return int(round(self.sides[1] / self.tile_m))

    @property
    def n(self):
        if self.nx != self.ny:
            raise ValueError("a rectangular scene has no single `n`: use nx and ny")
        return self.nx

    @property
    def half_x(self):
        return self.sides[0] / 2

    @property
    def half_y(self):
        return self.sides[1] / 2

    @property
    def half(self):
        if self.half_x != self.half_y:
            raise ValueError("a rectangular scene has no single `half`: use half_x and half_y")
        return self.half_x

    def index(self, x, y):
        """The tile that holds the local point (x, y). A point on a border belongs to the tile east or south of
        it. A point outside the scene belongs to the nearest edge tile."""
        i = int((x + self.half_x) // self.tile_m)
        j = int((-y + self.half_y) // self.tile_m)
        return min(max(i, 0), self.nx - 1), min(max(j, 0), self.ny - 1)

    @staticmethod
    def id(i, j):
        return f"{i}_{j}"

    def all(self):
        return [(i, j) for j in range(self.ny) for i in range(self.nx)]

    def bounds(self, i, j):
        """Scene bounds [x0, z0, x1, z1]."""
        x0, z0 = -self.half_x + i * self.tile_m, -self.half_y + j * self.tile_m
        return [x0, z0, x0 + self.tile_m, z0 + self.tile_m]

    def local_box(self, i, j):
        """Local bounds (x0, y0, x1, y1), y north."""
        x0, z0, x1, z1 = self.bounds(i, j)
        return x0, -z1, x1, -z0

    def outer_sides(self, i, j):
        """Sides of the tile on the edge of the scene, as letters of the terrain skirt (S, E, N, W; north is -z)."""
        s = ""
        if j == self.ny - 1:
            s += "S"
        if i == self.nx - 1:
            s += "E"
        if j == 0:
            s += "N"
        if i == 0:
            s += "W"
        return s
