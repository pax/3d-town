"""Square tiles of the detailed scene (scene contract v2).

The scene is a square of `size_m`, centred on the origin. Tiles are squares of `tile_m` with their grid lines on
the origin: tile edges lie at +-tile_m/2 + k * tile_m. An odd number of tiles on a side puts the origin in the
middle of the centre tile. Tile (i, j): `i` counts from the west edge, `j` from the north edge. Tile bounds are
scene coordinates (x east, z south). Local coordinates (x east, y north) are the ones of the other stages.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Tiling:
    size_m: float
    tile_m: float

    def __post_init__(self):
        n = self.size_m / self.tile_m
        if abs(n - round(n)) > 1e-9 or round(n) % 2 == 0:
            raise ValueError(f"size_m {self.size_m} must be an odd multiple of tile_m {self.tile_m}")

    @property
    def n(self):
        return int(round(self.size_m / self.tile_m))

    @property
    def half(self):
        return self.size_m / 2

    def index(self, x, y):
        """The tile that holds the local point (x, y). A point on a border belongs to the tile east or south of
        it. A point outside the scene belongs to the nearest edge tile."""
        i = int((x + self.half) // self.tile_m)
        j = int((-y + self.half) // self.tile_m)
        return min(max(i, 0), self.n - 1), min(max(j, 0), self.n - 1)

    @staticmethod
    def id(i, j):
        return f"{i}_{j}"

    def all(self):
        return [(i, j) for j in range(self.n) for i in range(self.n)]

    def bounds(self, i, j):
        """Scene bounds [x0, z0, x1, z1]."""
        x0, z0 = -self.half + i * self.tile_m, -self.half + j * self.tile_m
        return [x0, z0, x0 + self.tile_m, z0 + self.tile_m]

    def local_box(self, i, j):
        """Local bounds (x0, y0, x1, y1), y north."""
        x0, z0, x1, z1 = self.bounds(i, j)
        return x0, -z1, x1, -z0

    def outer_sides(self, i, j):
        """Sides of the tile on the edge of the scene, as letters of the terrain skirt (S, E, N, W; north is -z)."""
        s = ""
        if j == self.n - 1:
            s += "S"
        if i == self.n - 1:
            s += "E"
        if j == 0:
            s += "N"
        if i == 0:
            s += "W"
        return s
