"""Turn buildings, terrain and surfaces into the layers of the scene contract."""
from dataclasses import dataclass, field
import logging

import numpy as np
import shapely

from . import facades, industry
from . import roofs
from . import sea as sea_mod
from .terrain import Terrain

log = logging.getLogger("pipeline")

PALETTE = {
    "terrain": (158, 162, 134),       # ground without a mapped cover: a quiet dusty green-grey (brief 16; it was beige 178, 172, 150)
    "terrain_rock": (150, 140, 124),  # the same ground on a steep slope
    "road": (150, 148, 142),
    "plaza": (214, 205, 184),
    "green": (132, 160, 112),
    "water": (120, 160, 182),
    "context": (176, 176, 180),
    "tree": (96, 132, 84),
    "forest": (86, 120, 76),          # wooded ground (natural=wood, landuse=forest), darker than "green"
    "landmark_wall": (222, 212, 190),
    "landmark_roof": (112, 150, 138),
    "trail_forest": (126, 110, 84),   # a narrow path in a wood: dark earth, near the forest tone (brief 29)
    "trail_green": (166, 152, 120),   # a narrow path in a meadow or park: dry earth
    "rail": (104, 96, 88),            # ballast of a railway track: darker than a road, so that a track does not read as one (brief 29; it was 128, 122, 112)
    "rail_line": (176, 172, 166),     # the two rail lines on the ballast (brief 29, assumed colour)
    "tram": (96, 94, 96),             # a tram strip on the road: darker than the road, thin
    "rail_land": (150, 148, 132),     # landuse=railway: a quiet ground tone
    "wall_city": (176, 166, 148),     # town walls: weathered stone (assumed colour)
    "piste": (132, 160, 112),         # a piste band (area scene, trails.md section 6): the meadow tone; the viewer turns it white in the winter look
    "road_asphalt": (104, 106, 112),  # brief 107 (experiment): the carriageway, darker and a little cool
    "road_sett": (176, 162, 142),     # paved stone: warmer and lighter
    "road_earth": (148, 126, 96),     # an unpaved road: earth
    "pavement": (192, 188, 180),      # a pavement rim, 1.5 m
    "road_mark": (244, 244, 240),     # a marking line (the viewer draws it unlit and slightly transparent)
    "lift": (112, 112, 116),          # a lift support (trails.md section 7): grey
}
PLASTER = [(228, 208, 164), (234, 218, 186), (216, 176, 138), (206, 192, 164),
           (238, 228, 204), (200, 172, 124), (222, 196, 150), (190, 180, 160)]
CLAY = (176, 82, 58)
PLINTH_SHADE = 0.8


@dataclass
class Building:
    fid: int
    osm: str | None                  # None for a EUBUCCO-only building
    poly: object                     # shapely Polygon, local metres (x east, y north)
    kind: str = "building"           # building | landmark | context
    name: str | None = None
    tags: dict = field(default_factory=dict)
    height_m: float = 8.0
    eave_m: float | None = None
    eave_hint: float | None = None   # wall height from floor counts; the roof adds its rise
    keep_pitched: bool = False       # the tall-block flat rule does not apply (old core or listed in town.yaml `roofs`)
    levels: float | None = None
    roof_shape: str = "flat"
    height_method: str = "default"
    height_source: dict = field(default_factory=dict)
    roof_pitch_deg: float | None = None   # pitch after the height fit
    roof_reason: str | None = None   # "aerial_tile" (brief 44): a tile-coloured roof kept its pitch where row 5 or 5a would make it flat
    floor_m: float | None = None     # plinth: floor level above the lowest outline sample (terrain.md section 10)
    model: object = None             # a landmark model (see landmarks.py): replaces the generated volume
    tile: str | None = None          # tile id in a tiled release (scene contract v2)
    anchor: object = None            # the whole outline when this is one piece of it: kind and tile follow its point (L1)
    source: dict | None = None       # footprint source of a EUBUCCO-only building (brief 14)
    parent_name: str | None = None   # name of that outline (a part without a name takes it)
    parent: str | None = None        # OSM id of the outline when this record is one piece of a building with parts (brief 28)
    aerial: object = None            # aerial.RoofColour when the town switches `aerial.roof_colour` on (brief 36); None: palette colour
    roof_rgb: tuple | None = None    # the roof colour the scene used, set only when `aerial` decided it
    roof_ov: dict | None = None      # brief 78: reviewed roof keys of the height override (roof_shape, roof_pitch_max_deg, roof_colour)
    roof_palette_rgb: tuple | None = None   # brief 58: the palette colour of the same roof without the aerial stage (set with `roof_rgb`)
    tank: bool = False               # brief 116: a round tank (`industry: {tanks: true}`): its own roof and colours, no photo colour


class Layer:
    def __init__(self, with_fid=True, with_wall=False):
        self.v, self.f, self.c, self.fid, self.wall = [], [], [], [], []
        self.n = 0
        self.with_fid = with_fid
        self.with_wall = with_wall       # the `_WALL` attribute (facades.py): arrays() returns it as a fifth element

    def add(self, verts, faces, color, fid=0, wall=None):
        verts = np.asarray(verts, float)
        if len(verts) == 0 or len(faces) == 0:
            return
        self.v.append(verts)
        self.f.append(np.asarray(faces, np.int64) + self.n)
        col = np.asarray(color, np.uint8)
        self.c.append(np.tile(col, (len(verts), 1)) if col.ndim == 1 else col)
        self.fid.append(np.full(len(verts), fid, np.float32))
        if self.with_wall:
            self.wall.append(np.zeros((len(verts), 4), np.uint16) if wall is None else wall)
        self.n += len(verts)

    def arrays(self):
        if not self.v:
            return None
        v = np.concatenate(self.v)
        c = np.concatenate(self.c)
        c = np.column_stack([c, np.full(len(c), 255, np.uint8)]) if c.shape[1] == 3 else c
        out = v, np.concatenate(self.f), c, (np.concatenate(self.fid) if self.with_fid else None)
        return out + (np.concatenate(self.wall),) if self.with_wall else out


def _vary(rgb, rng, amount):
    k = 1 + rng.uniform(-amount, amount)
    return tuple(int(np.clip(x * k, 0, 255)) for x in rgb)


def building_wall_color(b, seed):
    return industry.tank_colours(b.fid, seed)[0] if b.tank else wall_color(b.fid, seed)


def wall_color(fid, seed):
    rng = np.random.default_rng([seed, fid, 1])
    return _vary(PLASTER[rng.integers(len(PLASTER))], rng, 0.04)


# Roof tones (brief 16): clay red, dark red, light orange, brown, tan, slate grey, wine. The weights give a clay-dominated
# town with brown and grey roofs among them. Colours are assumed (the OSM `roof:colour` tag is rare); a tile and the
# overview use the same function of the fid, so the two always agree.
ROOF_TONES = [((176, 82, 58), 0.30), ((150, 66, 48), 0.18), ((198, 110, 72), 0.14), ((124, 78, 60), 0.12),
              ((172, 128, 94), 0.08), ((104, 106, 112), 0.10), ((140, 62, 56), 0.08)]


# Flat roof tones (overseer, after brief 27): gravel grey, bitumen grey, pale screed. A flat roof never takes a tile tone:
# with the tall-block rule many blocks are flat, and a clay-red flat top reads as a wrong roof. Colours are assumed.
FLAT_ROOF_TONES = [((152, 151, 146), 0.50), ((126, 128, 131), 0.30), ((174, 168, 156), 0.20)]


def roof_color(fid, seed, shape=None):
    """Roof colour of a building. `shape` is the contract `roof_shape`; a flat roof takes a grey tone."""
    tones = FLAT_ROOF_TONES if shape == "flat" else ROOF_TONES
    rng = np.random.default_rng([seed, fid, 2])
    tone = tones[rng.choice(len(tones), p=[w for _, w in tones])][0]
    k = rng.uniform(-0.10, 0.10) if shape != "flat" else rng.uniform(-0.06, 0.06)
    return tuple(int(np.clip(x * (1 + k), 0, 255)) for x in tone)


def building_roof_color(b, seed, shape):
    """Roof colour of a generated building: the aerial colour when the aerial stage decided it, else the palette (`roof_color`)."""
    if b.tank:
        return industry.tank_colours(b.fid, seed)[1]
    if b.roof_ov and "roof_colour" in b.roof_ov:        # brief 78: a reviewed colour wins over the photo and the palette
        from .aerial import RoofColour, nearest_family
        b.roof_rgb = tuple(int(b.roof_ov["roof_colour"][i:i + 2], 16) for i in (1, 3, 5))
        b.aerial = RoofColour("override", nearest_family(b.roof_rgb))
        b.roof_palette_rgb = roof_color(b.fid, seed, "flat" if b.roof_reason == "aerial_tile" else shape)
        return b.roof_rgb
    if b.aerial is not None:
        c = b.aerial.rgb(b.fid, seed, shape)
        if c is not None:
            b.roof_rgb = tuple(c)
            # without the aerial stage a roof kept pitched by the tile hint would be flat: the palette colour is the one of the flat rule
            b.roof_palette_rgb = roof_color(b.fid, seed, "flat" if b.roof_reason == "aerial_tile" else shape)
            return b.roof_rgb
    return roof_color(b.fid, seed, shape)


def _noise(x, y, seed):
    """Smooth value noise in [-1, 1] of the position: a few sine waves with fixed random phases and directions."""
    rng = np.random.default_rng([seed, 31])
    out = np.zeros_like(np.asarray(x, float))
    for wavelength in (140.0, 60.0, 27.0):
        a, ph = rng.uniform(0, np.pi), rng.uniform(0, 2 * np.pi, 2)
        u = (x * np.cos(a) + y * np.sin(a)) / wavelength * 2 * np.pi
        w = (-x * np.sin(a) + y * np.cos(a)) / wavelength * 2 * np.pi
        out = out + np.sin(u + ph[0]) * np.cos(w + ph[1]) / 3
    return out


def ground_colour(terrain, x, y, seed=1):
    """Colour of the bare ground at local points (x, y), shape (N, 3) uint8: the quiet base tone, a slow variation
    (+-6 %) and a tint towards `terrain_rock` where the slope passes 12 degrees (full at 30). A function of the position,
    so that the tiles and the overview agree."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    e = 5.0
    gx = (terrain.height(x + e, y) - terrain.height(x - e, y)) / (2 * e)
    gy = (terrain.height(x, y + e) - terrain.height(x, y - e)) / (2 * e)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    t = np.clip((slope - 12.0) / 18.0, 0.0, 1.0)[:, None]
    base = np.array(PALETTE["terrain"], float) * (1 - t) + np.array(PALETTE["terrain_rock"], float) * t
    return np.clip(base * (1 + 0.06 * _noise(x, y, seed))[:, None], 0, 255).astype(np.uint8)


def _to_scene(verts, base_y):
    """Local (x, north, z above base) to scene (x, y up, -north). The map is a proper rotation:
    face windings and normals carry over."""
    v = np.asarray(verts, float)
    return np.column_stack([v[:, 0], base_y + v[:, 2], -v[:, 1]])


def building_base(poly, terrain, extra_xy=None):
    """z_base: the lowest terrain height on the outline (vertices, a sample every 2 m, and the
    extra points, for example gable corners). Also return the highest terrain height under the
    footprint (outline, grid nodes inside, centroid)."""
    pts = terrain.outline_samples(poly)
    if extra_xy is not None and len(extra_xy):
        pts = np.concatenate([pts, extra_xy])
    low = float(terrain.height(pts[:, 0], pts[:, 1]).min())
    x0, y0, x1, y1 = poly.bounds
    gx = terrain.axis[(terrain.axis >= x0) & (terrain.axis <= x1)]
    gy = terrain.axis_y[(terrain.axis_y >= y0) & (terrain.axis_y <= y1)]
    if len(gx) and len(gy):
        G = np.array(np.meshgrid(gx, gy)).reshape(2, -1).T
        G = G[shapely.contains_xy(poly, G[:, 0], G[:, 1])]
        pts = np.concatenate([pts, G])
    c = poly.centroid
    pts = np.concatenate([pts, [[c.x, c.y]]])
    return low, float(terrain.height(pts[:, 0], pts[:, 1]).max())


def add_building(b, roof, terrain, layers, seed):
    """Add the walls and roof of `roof` (a roofs.RoofResult) to the layers."""
    wall_xy = np.unique(np.concatenate([v[:, :2] for v, _ in roof.walls]), axis=0) if roof.walls else None
    low_all, high_all = building_base(roof.poly, terrain, wall_xy)    # lowest base and highest ground, the first rule
    base = roof.z_floor             # heights and roof start here; the walls reach down to z_low - 0.3 m
    b.roof_shape, b.eave_m = roof.shape, round(roof.eave_m, 2)
    b.height_m = round(roof.height_m, 2)
    b.roof_pitch_deg = roof.pitch_deg
    b.roof_reason = "aerial_tile" if roof.aerial_tile else None
    b.floor_m = round(roof.z_floor - roof.z_low, 2)
    if b.kind == "context":
        wc, rc = PALETTE["context"], tuple(int(x * 0.88) for x in PALETTE["context"])
        wl, rl = layers["context"], layers["context"]
    elif b.kind == "landmark":
        wc, rc = PALETTE["landmark_wall"], PALETTE["landmark_roof"]
        wl = rl = layers["landmarks"]
    else:
        wc, rc = building_wall_color(b, seed), building_roof_color(b, seed, roof.shape)
        wl, rl = layers["walls"], layers["roofs"]
    plinth_c = tuple(int(x * PLINTH_SHADE) for x in wc)
    wall_attr = facades.wall_attr(b, roof)[0] if wl is layers["walls"] else [None] * len(roof.walls)
    for (v, f), wa in zip(roof.walls, wall_attr):
        # plinth band: the faces with every vertex at or below the floor (z <= 0), see roofs._wall_strip
        col = np.tile(np.array(wc, np.uint8), (len(v), 1))
        low_faces = f[(v[f, 2] <= 1e-9).all(axis=1)]
        col[np.unique(low_faces)] = plinth_c
        wl.add(_to_scene(v, base), f, col, b.fid, wall=wa)
    for v, f in roof.roofs:
        rl.add(_to_scene(v, base), f, rc, b.fid)
    # floor y, burial (highest outline sample minus the floor: check T7), burial by the first rule (lowest base)
    return base, roof.z_high - roof.z_floor, high_all - low_all


def tree_mesh(x, north, ground_y, h=6.5, r=2.4):
    """Low crown: a stretched octahedron-like shape with 6 sides, 14 triangles (no trunk)."""
    ang = np.linspace(0, 2 * np.pi, 6, endpoint=False)
    ring_lo = [(x + r * 0.8 * np.cos(a), ground_y + h * 0.35, -(north + r * 0.8 * np.sin(a))) for a in ang]
    ring_hi = [(x + r * np.cos(a), ground_y + h * 0.62, -(north + r * np.sin(a))) for a in ang]
    verts = [(x, ground_y + h * 0.2, -north), *ring_lo, *ring_hi, (x, ground_y + h, -north)]
    f = []
    for i in range(6):
        j = (i + 1) % 6
        f += [(0, 1 + j, 1 + i), (1 + i, 1 + j, 7 + j), (1 + i, 7 + j, 7 + i), (7 + i, 7 + j, 13)]
    return np.array(verts), np.array(f)


def build_scene(buildings, terrain: Terrain, surfaces, trees, seed, sea=None, decks=(), aerial=None):
    """Return {layer name: (verts, faces, colors, fid or None)}.

    `surfaces`: list of (layer, colour key, geometry, dy) draped on the terrain.
    `trees`: list of (x, north). `aerial`: None, or the trees and yard green of the aerial stage (brief 43), added within the gzip budget.
    """
    layers = {"terrain": Layer(False), "roads": Layer(False), "water": Layer(False),
              "green": Layer(False), "walls": Layer(with_wall=True), "roofs": Layer(), "context": Layer(),
              "landmarks": Layer(), "landmarks_unlit": Layer(), "trees": Layer(False), "piers": Layer(False),
              "rails": Layer(False), "bridges": Layer(False)}
    v, f, c = terrain.mesh(PALETTE["terrain"])
    n = (terrain.n + 1) ** 2                       # the grid nodes come before the skirt
    c[:n] = ground_colour(terrain, v[:n, 0], -v[:n, 2], seed)
    layers["terrain"].add(v, f, c)
    for layer, key, geom, dy in surfaces:
        v, f = terrain.drape(geom, dy)
        layers[layer].add(v, f, PALETTE[key])
    if sea:
        layers["water"].add(*sea_mod.sea_surface(sea["geom"], sea["y"], sea["half"]), PALETTE["water"])
        for h, poly in sea["piers"]:
            layers["piers"].add(*sea_mod.prism(poly, sea["y"] - sea_mod.PIER_DEPTH_M, sea["y"] + h))
    for d in decks:
        layers["bridges"].add(*d["mesh"])
    bases = {}
    streets = shapely.unary_union([g for layer, _, g, _ in surfaces if layer == "roads" and g is not None])
    for b in buildings:
        if b.model is not None:
            if b.model.has_unlit:       # contract v2.4: the faces that the viewer draws without lighting, in one file as in a tile
                layers["landmarks_unlit"].add(*b.model.arrays(unlit=True), fid=b.fid)
            lit = b.model.arrays(unlit=False)
            if lit is not None:
                layers["landmarks"].add(*lit, fid=b.fid)
    generated = [b for b in buildings if b.model is None]
    landmark_outlines = [b.poly for b in buildings if b.model is not None and not getattr(b, "open_ground", False)]
    results = roofs.build(generated, terrain, {"streets": streets, "extra_outlines": landmark_outlines})
    for b, roof in zip(generated, results):
        bases[b.fid] = add_building(b, roof, terrain, layers, seed)
    for x, n in trees:
        gy = float(terrain.height(x, n))
        v, f = tree_mesh(x, n, gy)
        layers["trees"].add(v, f, PALETTE["tree"])
    if aerial:
        from . import aerial_green
        from .export import _glb
        inst, tint = {}, {}
        aerial_green.fit_layers(layers, terrain, aerial, lambda a, n, i, t=None: _glb(a, i, t), instances=inst, tint=tint)
        aerial["instances"] = inst
        aerial["tint"] = tint or None       # brief 48: the yard tint of the terrain      # brief 46: the instanced crowns; `build` hands them to `write_release`
    out = {k: l.arrays() for k, l in layers.items()}
    return {k: v for k, v in out.items() if v is not None}, bases   # bases: fid -> (base_y, buried_m)
