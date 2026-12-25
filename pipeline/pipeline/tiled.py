"""Tiled scene (scene contract v2): the detailed layers cut into square tiles, and a coarse overview.

A tile holds the layers of the contract v1 (terrain, roads, water, green, walls, roofs, landmarks, trees), the
wooded ground (`forest`) and the instanced forest trees (`forest_trees`). A building belongs to the tile that
holds its representative point, with all its faces, even where the roof reaches over the tile edge. The
overview holds one coarse terrain and, for each tile, a node `ov_<i>_<j>` with plain volumes of its buildings.
"""
import logging

import numpy as np
import shapely
from shapely import Polygon

from . import cranes as cranes_mod
from . import industry
from . import forest as forest_mod
from . import roofs
from . import sea as sea_mod
from . import walls as walls_mod
from .scene import PALETTE, Layer, _to_scene, add_building, building_roof_color, building_wall_color, ground_colour, roof_color, tree_mesh
from .tiles import Tiling

log = logging.getLogger("pipeline")
TILE_LAYERS = ("terrain", "roads", "water", "green", "forest", "walls", "roofs", "landmarks", "trees", "walls_city", "landmarks_unlit", "piers", "rails", "bridges", "pistes", "lifts", "roads_top", "road_marks", "breakwaters")
FID_LAYERS = ("walls", "roofs", "landmarks", "landmarks_unlit")
OVERVIEW_STEP = 2            # overview terrain: every second node, so 20 m cells (it was 50 m: blobby)
OVERVIEW_SIMPLIFY_M = 2.0    # overview footprints
OVERVIEW_MIN_AREA_M2 = 40.0  # smaller buildings stay out of the overview
OVERVIEW_ROOF_SHARE = 0.4    # the flat top stands at the eave plus this part of the roof rise
OVERVIEW_BASE_DROP_M = 2.5   # a volume reaches this far below its lowest outline sample: the coarse terrain can lie lower
OVERVIEW_ROAD_MIN_WIDTH_M = 6.6   # a road stays in the overview where a circle of this width fits: tertiary and wider
OVERVIEW_PLAZA_OPEN_M = 3.0       # pedestrian areas narrower than twice this drop out: paths and trails
OVERVIEW_PLAZA_MIN_M2 = 600.0     # a pedestrian area stays in the overview from this size
OVERVIEW_SURFACE_SIMPLIFY_M = 1.0
OVERVIEW_PATH_WIDEN_M = 0.5       # `overview_paths` (brief 147): a footway strip grows by this on each side (2 m to 3 m), so that it shows from far
OVERVIEW_PATH_MIN_M2 = 40.0       # smaller narrow pieces stay out (the corners that the opening cuts off a square, stubs under 20 m)
OVERVIEW_PATH_SIMPLIFY_M = 1.5
OVERVIEW_RAIL_WIDEN_M = 1.5       # a track strip grows by this on each side in the overview (3 m to 6 m)
OVERVIEW_TREE_EVERY = 4           # the overview draws one forest tree out of this many (brief 29), static cones, bigger than the tile trees
OVERVIEW_TREE_SCALE = 1.5
OVERVIEW_FOREST_DARK = 0.90       # the forest tone in the overview is this much darker, with a noise of +-OVERVIEW_FOREST_NOISE (brief 29)
OVERVIEW_FOREST_NOISE = 0.10
LIFT_SINK_M = 0.5                 # a support reaches this far under the ground at its centre: a slope does not open a gap under it
OVERVIEW_SURFACE_DY_M = 0.15      # roads and water lie this far above the coarse terrain (the viewer adds a depth offset)


def _new_layers():
    return {name: Layer(with_fid=name in FID_LAYERS, with_wall=name == "walls") for name in TILE_LAYERS}


def assign_tiles(buildings, tiling: Tiling):
    """Set `Building.tile` from the representative point of the outline anchor (`Building.anchor`: the whole outline of
    a building cut into pieces) or, without an anchor, of the footprint. All pieces of one OSM way then share a tile
    (L1). Return {tile id: count}."""
    counts = {}
    for b in buildings:
        p = (b.anchor if b.anchor is not None else b.poly).representative_point()
        b.tile = tiling.id(*tiling.index(p.x, p.y))
        counts[b.tile] = counts.get(b.tile, 0) + 1
    return counts


def _clip(geom, x0, y0, x1, y1):
    """`shapely.clip_by_rect`. A sliver that GEOS refuses ("Invalid number of points in LinearRing", Bucegi) is cut with a full intersection of the repaired geometry.
    A sound geometry takes the first path, so no other release changes."""
    try:
        return shapely.clip_by_rect(geom, x0, y0, x1, y1)
    except shapely.errors.GEOSException:
        return shapely.intersection(shapely.make_valid(geom), shapely.box(x0, y0, x1, y1))


def build_tiles(buildings, terrain, surfaces, trees, forest_points, seed, tiling: Tiling, walls=None, sea=None, decks=(), aerial=None, lifts=(), cranes=(), objects=(), rims=()):
    """Build every tile. `surfaces`: (layer, colour key, geometry, dy) as in `scene.build_scene`; `trees`: OSM
    trees (x, north); `forest_points`: (N, 2) local positions of the forest trees. Return
    ({(i, j): {"layers", "normals", "instances"}}, bases). `walls`: None, or the dict of `build.wall_setup`. `sea`: None, or the dict of `build.sea_setup` (flat sea in the
    `water` layer, pier prisms in `piers`). `lifts`: [(x, north, side, y_ground, y_top)], the supports of an area scene (layer `lifts`, one square
    prism each, in the tile that holds its centre; trails.md section 7). `sea["body"]`: the breakwater bodies (brief 110), layer `breakwaters`.
    `cranes`: the records of `cranes.load_cranes`, layer `piers`. `objects`: the records of `industry.load_industry` and
    `rims`: [(polygon, water)] of the open basins (brief 116), layer `piers` too."""
    grid = {ij: _new_layers() for ij in tiling.all()}
    normals = {ij: {} for ij in tiling.all()}
    for (i, j), layers in grid.items():
        x0, y0, x1, y1 = tiling.local_box(i, j)
        outer = tiling.outer_sides(i, j)
        v, f, c, n = terrain.tile_mesh(x0, y0, x1, y1, PALETTE["terrain"], outer, lambda x, y: ground_colour(terrain, x, y, seed),
                                       inner="".join(sd for sd in "SENW" if sd not in outer))
        layers["terrain"].add(v, f, c)
        normals[(i, j)]["terrain"] = n
        for layer, key, geom, dy in surfaces:
            if geom is None or geom.is_empty:
                continue
            part = _clip(geom, x0, y0, x1, y1)
            if not part.is_empty:
                v, f = terrain.drape(part, dy)
                layers[layer].add(v, f, PALETTE[key])
    assign_tiles(buildings, tiling)
    by_id = {tiling.id(*ij): grid[ij] for ij in grid}
    if sea:
        for (i, j), layers in grid.items():
            x0, y0, x1, y1 = tiling.local_box(i, j)
            part = shapely.clip_by_rect(sea["geom"], x0, y0, x1, y1)
            if not part.is_empty:
                layers["water"].add(*sea_mod.sea_surface(part, sea["y"], sea["half"]), PALETTE["water"])
        for h, poly in sea["piers"]:
            p = poly.representative_point()
            layers = by_id[tiling.id(*tiling.index(p.x, p.y))]
            layers["piers"].add(*sea_mod.prism(poly, sea["y"] - sea_mod.PIER_DEPTH_M, sea["y"] + h))
        if sea.get("body"):
            tris, cols = sea_mod.body_mesh(*sea["body"], sea["y"], seed=seed)
            for tid, mesh in sea_mod.body_by_tile(tris, cols, tiling).items():
                by_id[tid]["breakwaters"].add(*mesh)
    cranes_mod.add_to(cranes, terrain, sea, tiling, lambda tid: by_id[tid]["piers"])
    industry.add_to(objects, terrain, tiling, lambda tid: by_id[tid]["piers"])
    for poly, _ in rims:       # a rim belongs to the tile of its representative point, whole
        p = poly.representative_point()
        by_id[tiling.id(*tiling.index(p.x, p.y))]["piers"].add(*industry.rim_mesh(poly, terrain))
    for d in decks:       # a deck belongs to the tile of its middle point, whole
        by_id[tiling.id(*tiling.index(*d["mid"]))]["bridges"].add(*d["mesh"])
    for x, n, side, y_ground, y_top in lifts:     # a support: a square prism from just under the ground to the cable height
        h = side / 2
        by_id[tiling.id(*tiling.index(x, n))]["lifts"].add(
            *sea_mod.prism(shapely.box(x - h, n - h, x + h, n + h), y_ground - LIFT_SINK_M, y_top, PALETTE["lift"], PALETTE["lift"]))
    if walls and walls["lines"]:
        for (i, j), layers in grid.items():
            x0, y0, x1, y1 = tiling.local_box(i, j)
            v, f, c = walls_mod.tile_mesh(walls, terrain, shapely.box(x0, y0, x1, y1))
            layers["walls_city"].add(v, f, c)
    for b in buildings:
        if b.model is not None:
            if b.model.has_unlit:       # contract v2.4: the faces that the viewer draws without lighting
                by_id[b.tile]["landmarks_unlit"].add(*b.model.arrays(unlit=True), fid=b.fid)
            lit = b.model.arrays(unlit=False)
            if lit is not None:
                by_id[b.tile]["landmarks"].add(*lit, fid=b.fid)
    streets = shapely.unary_union([g for layer, _, g, _ in surfaces if layer == "roads" and g is not None])
    generated = [b for b in buildings if b.model is None]
    landmark_outlines = [b.poly for b in buildings if b.model is not None and not getattr(b, "open_ground", False)]
    results = roofs.build(generated, terrain, {"streets": streets, "extra_outlines": landmark_outlines})
    bases = {}
    for b, roof in zip(generated, results):
        bases[b.fid] = add_building(b, roof, terrain, by_id[b.tile], seed)
    for x, n, *crown in trees:       # crown: (radius, height) of the canopy round an OSM tree (v2.62)
        gy = float(terrain.height(x, n))
        v, f = tree_mesh(x, n, gy, crown[1], crown[0]) if crown else tree_mesh(x, n, gy)
        by_id[tiling.id(*tiling.index(x, n))]["trees"].add(v, f, PALETTE["tree"])
    instances = {ij: {} for ij in grid}
    if len(forest_points):
        sizes = forest_mod.sizes(forest_points, seed)
        ground = terrain.height(forest_points[:, 0], forest_points[:, 1])
        proto = forest_mod.prototype()
        owner = np.array([tiling.index(x, y) for x, y in forest_points])
        for ij in grid:
            sel = np.nonzero((owner[:, 0] == ij[0]) & (owner[:, 1] == ij[1]))[0]
            if not len(sel):
                continue
            p = forest_points[sel]
            trans = np.column_stack([p[:, 0], ground[sel] - forest_mod.GROUND_DROP_M, -p[:, 1]])
            scale = np.column_stack([sizes[sel, 0], sizes[sel, 1], sizes[sel, 0]])
            instances[ij]["forest_trees"] = (*proto, trans, scale)
    tints = {ij: {} for ij in grid}
    if aerial:      # brief 43: the trees and yard green of the aerial stage, each tile within its gzip budget
        from . import aerial_green
        from .export import _glb_v2
        for ij, layers in grid.items():
            aerial_green.fit_layers(layers, terrain, aerial, _glb_v2, tiling.local_box(*ij), normals[ij], instances[ij], tints[ij])
    tiles = {}
    for ij, layers in grid.items():
        arrays = {k: l.arrays() for k, l in layers.items()}
        tiles[ij] = {"layers": {k: v for k, v in arrays.items() if v is not None},
                     "normals": normals[ij], "instances": instances[ij], "tint": tints[ij] or None}
    return tiles, bases


def extrude(ring, z_bottom, z_top, wall_rgb, roof_rgb):
    """A prism with a flat top on a footprint ring, with shared vertices: a bottom ring, a wall-top ring (wall
    colour) and a roof ring (roof colour). No normals: the viewer flat-shades the overview. `ring` is a Polygon
    in local metres without holes. Return local vertices (x, y, z up), faces and colours."""
    import mapbox_earcut
    ring = shapely.geometry.polygon.orient(ring, 1.0)
    xy = np.array(ring.exterior.coords)[:-1]
    n = len(xy)
    verts = np.concatenate([np.column_stack([xy, np.full(n, z_bottom)]), np.column_stack([xy, np.full(n, z_top)]),
                            np.column_stack([xy, np.full(n, z_top)])])
    cols = np.concatenate([np.tile(wall_rgb, (2 * n, 1)), np.tile(roof_rgb, (n, 1))]).astype(np.uint8)
    faces = []
    for k in range(n):
        k1 = (k + 1) % n
        faces += [(k, k1, n + k1), (k, n + k1, n + k)]        # outward for a counter-clockwise ring
    tri = mapbox_earcut.triangulate_float64(xy, np.array([n], np.uint32)).reshape(-1, 3)
    for a, b, c in tri:
        cross = (xy[b, 0] - xy[a, 0]) * (xy[c, 1] - xy[a, 1]) - (xy[b, 1] - xy[a, 1]) * (xy[c, 0] - xy[a, 0])
        faces.append((2 * n + a, 2 * n + b, 2 * n + c) if cross > 0 else (2 * n + a, 2 * n + c, 2 * n + b))
    return verts, np.array(faces), cols


def overview_surfaces(surfaces, main_roads=None, water_min_m=None, paths=False):
    """The surfaces that the overview draws: main roads (opened by half the minimum width, so that narrow streets
    drop out), large pedestrian areas and all water. `surfaces`: (layer, colour key, geometry, dy) as in
    `build_tiles`. Return [(colour key, geometry)]."""
    by_key = {}
    for _layer, key, geom, _dy in surfaces:
        if geom is not None and not geom.is_empty:
            by_key[key] = geom
    out = []
    r = OVERVIEW_ROAD_MIN_WIDTH_M / 2
    if "piste" in by_key:      # an area scene: the piste bands stay in the overview (trails.md section 6)
        out.append(("piste", by_key["piste"].simplify(OVERVIEW_SURFACE_SIMPLIFY_M)))
    if main_roads is not None:      # by class (brief 16): a main road stays whatever its mapped width
        if not main_roads.is_empty:
            out.append(("road", main_roads.simplify(OVERVIEW_SURFACE_SIMPLIFY_M)))
    elif "road" in by_key:
        out.append(("road", by_key["road"].buffer(-r).buffer(r).simplify(OVERVIEW_SURFACE_SIMPLIFY_M)))
    if "plaza" in by_key:
        opened = by_key["plaza"].buffer(-OVERVIEW_PLAZA_OPEN_M).buffer(OVERVIEW_PLAZA_OPEN_M)    # squares, not paths
        big = [g for g in shapely.get_parts(opened) if g.area >= OVERVIEW_PLAZA_MIN_M2]
        if big:
            out.append(("plaza", shapely.unary_union(big).simplify(OVERVIEW_SURFACE_SIMPLIFY_M)))
        if paths:      # the footways, which the opening dropped
            narrow = by_key["plaza"].difference(shapely.unary_union(big).buffer(0.5)) if big else by_key["plaza"]
            strips = [g for g in shapely.get_parts(narrow) if g.geom_type == "Polygon" and g.area >= OVERVIEW_PATH_MIN_M2]
            if strips:
                wide = shapely.unary_union(strips).buffer(OVERVIEW_PATH_WIDEN_M, join_style="mitre")
                out.append(("plaza", wide.simplify(OVERVIEW_PATH_SIMPLIFY_M)))
    if "rail" in by_key:      # railways stay at far zoom, drawn wider than the 3 m of a track
        out.append(("rail", by_key["rail"].buffer(OVERVIEW_RAIL_WIDEN_M, cap_style="flat").simplify(OVERVIEW_SURFACE_SIMPLIFY_M)))
    if "water" in by_key:
        water = by_key["water"]
        if water_min_m:     # an area scene: only water that a circle of `water_min_m` fits in (rivers, lakes), not streams
            water = water.buffer(-water_min_m / 2).buffer(water_min_m / 2)
        out.append(("water", water.simplify(OVERVIEW_SURFACE_SIMPLIFY_M)))
    return [(k, g) for k, g in out if not g.is_empty]


def forest_tone(x, y, seed=1):
    """Brief 29: a factor for the forest colour at local points: darker than the plain tone and mottled, so that a wooded hill reads as canopy
    from far. A function of the position (a hash of the cell and a smooth wave), so that it does not depend on the tiling."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = np.sin(np.floor(x / 20.0) * 12.9898 + np.floor(y / 20.0) * 78.233 + seed) * 43758.5453
    h = h - np.floor(h)                                   # per-cell value in [0, 1)
    wave = np.sin(x / 55.0 + seed) * np.cos(y / 70.0 - seed)
    return OVERVIEW_FOREST_DARK * (1 + OVERVIEW_FOREST_NOISE * (0.7 * (2 * h - 1) + 0.3 * wave))


def overview_trees(forest_points, coarse, seed, tiling):
    """Static cones for the overview: every OVERVIEW_TREE_EVERY-th forest point, OVERVIEW_TREE_SCALE times the tile size. Return {(i, j): (vertices,
    faces, colours)} in scene axes."""
    if forest_points is None or not len(forest_points):
        return {}
    sz = forest_mod.sizes(forest_points, seed)
    keep = np.arange(0, len(forest_points), OVERVIEW_TREE_EVERY)
    pv, pf, pc = forest_mod.prototype()
    out = {}
    owner = np.array([tiling.index(x, y) for x, y in forest_points[keep]])
    for ij in {tuple(o) for o in owner}:
        sel = keep[(owner[:, 0] == ij[0]) & (owner[:, 1] == ij[1])]
        p, r = forest_points[sel], sz[sel] * OVERVIEW_TREE_SCALE
        ground = coarse.height(p[:, 0], p[:, 1]) - forest_mod.GROUND_DROP_M
        v = (pv[None] * np.stack([r[:, 0], r[:, 1], r[:, 0]], 1)[:, None] + np.column_stack([p[:, 0], ground, -p[:, 1]])[:, None]).reshape(-1, 3)
        f = (pf[None] + (np.arange(len(sel)) * len(pv))[:, None, None]).reshape(-1, 3)
        out[ij] = (v, f, np.tile(pc, (len(sel), 1)))
    return out


OVERVIEW_AREA_WATER_MIN_M = 6.0       # an area overview keeps water at least this wide: a river (8 m) stays, a stream (2.5 m) drops out


COVER_MPP = 4.0           # an area overview carries its land cover as a texture: metres of ground for one pixel (brief T07, scene contract v2.35)
CANOPY_TINT_GAIN = 3.0      # the canopy of a city is thin in most pixels: the tint is this many times the share
COVER_SUPERSAMPLE = 2     # the masks are drawn at this factor and averaged, so that an edge is antialiased


def _mask(geom, box, n, ss):
    """Coverage of `geom` (shapely, local metres, y north) on a grid that covers `box` = (x0, y0, x1, y1), row 0 = north: float32 in [0, 1]. `n`: the pixels on each side
    of a square, or `(nx, ny)` of a rectangle."""
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = box
    nx, ny = n if isinstance(n, tuple) else (n, n)
    k = nx * ss / (x1 - x0)
    im = Image.new("L", (nx * ss, ny * ss), 0)
    d = ImageDraw.Draw(im)
    polys = [p for p in shapely.get_parts(shapely.clip_by_rect(geom, x0, y0, x1, y1)) if p.geom_type == "Polygon" and not p.is_empty]
    for p in sorted(polys, key=lambda q: -q.area):      # a polygon inside the hole of a larger one is drawn after the hole
        d.polygon([((x - x0) * k, (y1 - y) * k) for x, y in p.exterior.coords], fill=255)
        for r in p.interiors:
            d.polygon([((x - x0) * k, (y1 - y) * k) for x, y in r.coords], fill=0)
    a = np.asarray(im, np.float32).reshape(ny, ss, nx, ss).mean((1, 3))
    return a / 255.0


COVER_MAX_PX = 8192       # the longest side of the cover texture (the common limit of a GPU texture): a wider scene takes a coarser pixel (scene contract v2.38)


def cover_mpp(hx, hy, mpp=COVER_MPP):
    """The ground metres for one pixel of the cover texture: `mpp`, doubled until the long side has at most COVER_MAX_PX pixels. A scene up to 32 km keeps 4 m."""
    while 2 * max(hx, hy) / mpp > COVER_MAX_PX:
        mpp *= 2
    return mpp


def cover_texture(terrain, cover, flat, seed, mpp=COVER_MPP, ss=COVER_SUPERSAMPLE, canopy=None):
    """The land cover of an area overview as an RGBA image over the whole scene square (brief T07). RGB: the colour that a loaded tile shows from above
    (the bare ground colour of `scene.ground_colour`, covered by the palette colour of green, forest, water and the flat surfaces `flat`, in the order of
    the tile). Alpha: the wooded share, 255 = forest ground, 0 = anything else, antialiased. Return {"png": bytes, "box": (x0, y0, x1, y1), "mpp": mpp,
    "wooded_share": share of the square}."""
    import io
    from PIL import Image
    hx, hy = terrain.hx, terrain.hy
    mpp = cover_mpp(hx, hy, mpp)
    nx, ny = int(round(2 * hx / mpp)), int(round(2 * hy / mpp))
    box = (-hx, -hy, hx, hy)
    acc, acc_a, wood = np.zeros((ny, nx, 3), np.float32), np.zeros((ny, nx), np.float32), np.zeros((ny, nx), np.float32)
    layers = [(k, cover.get(k)) for k in ("green", "forest", "water")] + [(k, g) for k, g in flat if k != "water"]
    for key, geom in layers:
        if geom is None or geom.is_empty:
            continue
        m = _mask(geom, box, (nx, ny), ss)
        acc = acc * (1 - m)[..., None] + np.asarray(PALETTE[key], np.float32) * m[..., None]
        acc_a = acc_a * (1 - m) + m
        wood = wood * (1 - m) + (m if key == "forest" else 0)
    bare = np.argwhere(acc_a < 0.999)
    if len(bare):
        x = -hx + (bare[:, 1] + 0.5) * mpp
        y = hy - (bare[:, 0] + 0.5) * mpp
        g = ground_colour(terrain, x, y, seed).astype(np.float32)
        acc[bare[:, 0], bare[:, 1]] += g * (1 - acc_a[bare[:, 0], bare[:, 1]])[:, None]
    if canopy is not None:       # v2.62: the far view shows the share of canopy of each pixel as a tint; the alpha stays the wooded share
        share = np.asarray(Image.fromarray(canopy.astype(np.float32), "F").resize((nx, ny), Image.BOX))
        k = np.clip(share * CANOPY_TINT_GAIN, 0.0, 1.0)[..., None]
        acc = acc * (1 - k) + np.asarray(PALETTE["tree"], np.float32) * k
    rgba = np.dstack([np.clip(np.round(acc), 0, 255), np.round(wood * 255)]).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(rgba, "RGBA").save(buf, "PNG", optimize=True)
    return {"png": buf.getvalue(), "box": box, "mpp": mpp, "size": nx if nx == ny else [nx, ny], "wooded_share": float(wood.mean())}


def build_overview(buildings, terrain, tiling: Tiling, cover, seed, surfaces=(), main_roads=None, walls=None, sea=None, decks=(), forest_points=None, area=False, cover_mpp_m=COVER_MPP, min_area_m2=OVERVIEW_MIN_AREA_M2, cranes=(), objects=(), canopy=None, paths=False):
    """The overview, one piece for each tile: a node `ovt_<tile>` with the coarse terrain coloured by land cover
    (`cover`: {"forest": geom, "green": geom, "water": geom}), a node `ovs_<tile>` with main roads and water draped
    on it (`surfaces` as in `build_tiles`), a node `ovl_<tile>` with the landmark models at full detail, and a node
    `ov_<tile>` with plain volumes of the other buildings, and, with `walls`, a node `ovw_<tile>` with the town walls.
    The viewer hides all of them when the tile itself has loaded. `main_roads`: the geometry of the roads of the main
    classes (`features.MAIN_ROADS`); without it the width rule applies. `area` (an area scene): each node takes the mean colour of a 3 x 3 stencil
    over the coarse cell round it, so that the land cover edges blend over one cell, not in stairs of one cell; and water narrower than
    `OVERVIEW_AREA_WATER_MIN_M` drops out (a stream of 2.5 m draped on 40 m cells breaks into dashes). An area has no `ovt_` nodes: the coarse terrain
    leaves as `out["grid"]` (the heights, see `overview_grid`) and the land cover as `out["cover"]`. Return ({"layers", "normals"[, "cover", "grid"]}, stats)."""
    from .terrain import Terrain
    coarse = Terrain((terrain.hx, terrain.hy), terrain.cell * OVERVIEW_STEP,
                     terrain.h[np.ix_(np.arange(0, terrain.ny + 1, OVERVIEW_STEP), np.arange(0, terrain.nx + 1, OVERVIEW_STEP))], 0.0)

    def colour_at(x, y):
        cols = ground_colour(terrain, x, y, seed)
        for key in ("green", "forest", "water"):
            g = cover.get(key)
            if g is not None and not g.is_empty:
                inside = shapely.contains_xy(g, x, y)
                cols[inside] = PALETTE[key]
                if key == "forest" and inside.any():
                    cols[inside] = np.clip(cols[inside] * forest_tone(x[inside], y[inside], seed)[:, None], 0, 255).astype(np.uint8)
        return cols

    layers, normals = {}, {}
    trees = overview_trees(forest_points, coarse, seed, tiling)
    flat = overview_surfaces(surfaces, main_roads, OVERVIEW_AREA_WATER_MIN_M if area else None, paths)
    cover_tex = cover_texture(terrain, cover, flat, seed, mpp=cover_mpp_m, canopy=canopy) if area else None
    for i, j in tiling.all():
        x0, y0, x1, y1 = tiling.local_box(i, j)
        tid = tiling.id(i, j)
        if not area:      # an area carries its overview terrain as a height grid, and the viewer builds the pieces (scene contract v2.36)
            v, f, c, n = coarse.tile_mesh(x0, y0, x1, y1, PALETTE["terrain"], "SENW", colour_at)
            layer = Layer(False)
            layer.add(v, f, c)
            layers[f"ovt_{tid}"] = layer
            normals[f"ovt_{tid}"] = n
        if (i, j) in trees:       # static forest cones in the `ovb_` node (flat shaded, no NORMAL, gives way to the loaded tile)
            layers.setdefault(f"ovb_{tid}", Layer(False)).add(*trees[(i, j)])
        roads = Layer(False)
        for key, geom in flat:
            part = shapely.clip_by_rect(geom, x0, y0, x1, y1)
            if not part.is_empty:
                dv, df = coarse.drape(part, OVERVIEW_SURFACE_DY_M)
                roads.add(dv, df, PALETTE[key])
        if sea:     # the sea at its own level, not draped: the coarse terrain under it lies below
            part = shapely.clip_by_rect(sea["geom"], x0, y0, x1, y1)
            if not part.is_empty:
                roads.add(*sea_mod.sea_surface(part, sea["y"], sea["half"]), PALETTE["water"])
        layers[f"ovs_{tid}"] = roads
        if walls and walls["lines"]:
            v, f, c = walls_mod.tile_mesh(walls, terrain, shapely.box(x0, y0, x1, y1))
            wl = Layer(False)
            wl.add(v, f, c)
            layers[f"ovw_{tid}"] = wl
    kept = 0
    if sea:
        for h, poly in sea["piers"]:
            p = poly.representative_point()
            layers.setdefault(f"ovb_{tiling.id(*tiling.index(p.x, p.y))}", Layer(False)).add(
                *sea_mod.prism(poly, sea["y"] - sea_mod.PIER_DEPTH_M, sea["y"] + h))
    if sea and sea.get("body"):      # coarser and welded; in `ovs_`, which the viewer flat-shades and which takes the photo
        tris, cols = sea_mod.body_mesh(*sea["body"], sea["y"], step_m=30.0, levels=(0.0, 0.4, 1.0), seed=seed, vary=0)
        for tid, mesh in sea_mod.body_by_tile(tris, cols, tiling, weld=True).items():
            layers[f"ovs_{tid}"].add(*mesh)
    # the tall cranes, in `ovw_`: no NORMAL, flat-shaded, no picking, hidden with the loaded tile
    cranes_mod.add_to(cranes, terrain, sea, tiling, lambda tid: layers.setdefault(f"ovw_{tid}", Layer(False)), far=True)
    industry.add_to(objects, terrain, tiling, lambda tid: layers.setdefault(f"ovw_{tid}", Layer(False)), far=True)
    for d in decks:
        if d["main"]:          # the overview draws the decks of main roads and railways only
            layers.setdefault(f"ovb_{tiling.id(*tiling.index(*d['mid']))}", Layer(False)).add(*d["mesh"])
    for b in buildings:
        if b.model is not None:      # a landmark keeps its model: the skyline stays right from afar
            if b.model.has_unlit:
                layers.setdefault(f"ovu_{b.tile}", Layer()).add(*b.model.arrays(unlit=True), fid=b.fid)
            lit = b.model.arrays(unlit=False, overview=True)
            if lit is not None:
                layers.setdefault(f"ovl_{b.tile}", Layer()).add(*lit, fid=b.fid)
            kept += 1
            continue
        ring = Polygon(b.poly.exterior).simplify(OVERVIEW_SIMPLIFY_M, preserve_topology=True)
        if ring.geom_type != "Polygon" or not ring.is_valid or ring.area < min_area_m2:
            continue
        eave = b.eave_m if b.eave_m is not None else b.height_m
        h = max(eave + OVERVIEW_ROOF_SHARE * (b.height_m - eave), 2.5)
        low, floor, _ = terrain.floor_levels(ring)
        v, f, c = extrude(ring, floor - (floor - low) - OVERVIEW_BASE_DROP_M, floor + h, building_wall_color(b, seed), building_roof_color(b, seed, b.roof_shape))
        layer = layers.setdefault(f"ov_{b.tile}", Layer())
        layer.add(np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]), f, c, b.fid)
        kept += 1
    arrays = {k: l.arrays() for k, l in layers.items()}
    out = {"layers": {k: v for k, v in arrays.items() if v is not None}, "normals": normals}
    if cover_tex:
        out["cover"] = cover_tex
    if area:      # the same nodes and the same skirt drop as `Terrain.tile_mesh` made (the skirt reaches SKIRT_DROP_M under the lowest coarse node)
        from .terrain import SKIRT_DROP_M
        out["grid"] = {"h": coarse.h, "half": coarse.hx if coarse.hx == coarse.hy else (coarse.hx, coarse.hy), "cell": coarse.cell, "skirt_bottom": float(coarse.h.min()) - SKIRT_DROP_M}
    return out, {"buildings": kept}
