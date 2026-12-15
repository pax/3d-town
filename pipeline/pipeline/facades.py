"""Wall coordinates and building class for the window shader (brief 39, scene contract v2.11).

Each vertex of the `walls` layer carries `_WALL`, four unsigned 16-bit integers (not normalised):

    x  offset c of the wall coordinate: (c + 2048 m) in 1/16 m. The distance along the wall of a point at scene (X, Z) is
       u = X * tx + Z * tz + c, with (tx, tz) = (nz, -nx) / |(nx, nz)| from the unit normal of the face. The offset is constant on
       one face, so that the bytes compress well; the shader forms u in the vertex stage.
    y  length of the wall run, in 1/16 m
    z  height above the floor of the building, (z + 32 m) in 1/64 m (the plinth lies below 0)
    w  bits 0-8 eave height above the floor in 1/4 m; bits 9-11 class; bit 12 shop level; bit 13 party wall

A wall run is a chain of outline edges that bend by less than 15 degrees: it is one facade for the layout.
"""
import numpy as np

C_STEP, C_OFFSET, L_STEP, Z_STEP, Z_OFFSET, EAVE_STEP = 16.0, 2048.0, 16.0, 64.0, 32.0, 4.0

NONE, HOUSE, OLD, GRID, HALL = 0, 1, 2, 3, 4
CLASS_NAMES = {NONE: "none", HOUSE: "house", OLD: "old core", GRID: "grid", HALL: "hall"}

# building=* values that never get windows: outbuildings, sheds, garages, ruins, technical and farm buildings, worship, towers
NO_WINDOW_BUILDING = {"garage", "garages", "carport", "roof", "shed", "hut", "cabin", "kiosk", "greenhouse", "barn", "farm_auxiliary", "stable",
                      "cowshed", "sty", "bunker", "ruins", "construction", "service", "transformer_tower", "toilets", "container", "parking",
                      "silo", "storage_tank", "hangar", "boathouse", "outbuilding", "digester", "tent", "static_caravan", "bridge", "tower",
                      "church", "cathedral", "chapel", "monastery", "synagogue", "mosque", "temple", "stadium", "grandstand", "ruin"}
HALL_BUILDING = {"industrial", "warehouse", "retail", "supermarket", "manufacture", "factory", "storage"}
GRID_BUILDING = {"school", "kindergarten", "hospital", "university", "college", "office", "hotel", "public", "civic", "government", "dormitory"}
SHOP_AMENITY = {"restaurant", "cafe", "bar", "pub", "fast_food", "bank", "pharmacy", "marketplace", "ice_cream"}
MIN_AREA_M2, MIN_EAVE_M = 30.0, 3.5     # a smaller or lower building gets no windows
HALL_AREA_M2, HALL_EAVE_M = 1000.0, 9.0 # an untagged low building with a flat roof this large is a hall; no hall in the old core
GRID_FLOORS, FLOOR_M = 5, 2.8           # a flat-roofed building of at least this many floors is a block
OLD_SHOP_EAVE_M = 6.4                   # an old-core house at least this high has a shop level


def facade_class(b, roof):
    """(class, shop) of a generated building from its tags and size. Class NONE: no window pattern."""
    tags = b.tags or {}
    kind = tags.get("building", "yes")
    area, eave = roof.poly.area, roof.eave_m
    if b.kind != "building" or kind in NO_WINDOW_BUILDING or area < MIN_AREA_M2 or eave < MIN_EAVE_M:
        return NONE, False
    if tags.get("man_made") or tags.get("tower:type") or tags.get("castle_type") or tags.get("power") or tags.get("amenity") in ("parking", "toilets", "shelter", "place_of_worship"):
        return NONE, False
    levels = b.levels if b.levels is not None else None
    low = levels is None or levels <= 2
    shop = bool(tags.get("shop")) or tags.get("amenity") in SHOP_AMENITY or kind == "retail"
    if not b.keep_pitched and (kind in HALL_BUILDING or (kind == "commercial" and low and area >= 600.0 and eave <= HALL_EAVE_M) or
                               (kind == "yes" and low and area >= HALL_AREA_M2 and eave <= HALL_EAVE_M and roof.shape == "flat")):
        return HALL, False
    floors = levels if levels is not None else eave / FLOOR_M
    if kind in GRID_BUILDING and eave >= 6.0 or (roof.shape == "flat" and floors >= GRID_FLOORS) or (kind == "apartments" and eave >= 9.0):
        return GRID, shop
    if b.keep_pitched:
        return OLD, shop or eave >= OLD_SHOP_EAVE_M
    return HOUSE, shop


def wall_word(cls, shop, party, eave):
    return int(min(round(eave * EAVE_STEP), 511)) | (cls << 9) | (int(shop) << 12) | (int(party) << 13)


def wall_attr(b, roof):
    """`_WALL` rows for the vertices of each strip of `roof.walls` (list of (N, 4) uint16), and the class of the building."""
    cls, shop = facade_class(b, roof)
    out = []
    for (v, _f), meta in zip(roof.walls, roof.wall_meta):
        a = np.zeros((len(v), 4), np.uint16)
        if meta is not None:
            p, q, u0, run, party = meta
            d = np.array([q[0] - p[0], -(q[1] - p[1])]) / np.hypot(q[0] - p[0], q[1] - p[1])     # direction of the edge in scene axes (X, Z = -north)
            c = u0 - (p[0] * d[0] - p[1] * d[1])
            if abs(c) < C_OFFSET - 1.0 and run < 4095.0:
                a[:, 0] = round((c + C_OFFSET) * C_STEP)
                a[:, 1] = round(run * L_STEP)
                a[:, 3] = wall_word(cls, shop, party, roof.eave_m)
            a[:, 2] = np.clip(np.round((v[:, 2] + Z_OFFSET) * Z_STEP), 0, 65535)
        else:                      # the inner side of a parapet: no pattern
            a[:, 2] = np.clip(np.round((v[:, 2] + Z_OFFSET) * Z_STEP), 0, 65535)
        out.append(a)
    return out, cls
