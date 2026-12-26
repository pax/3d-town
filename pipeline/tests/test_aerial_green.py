"""Aerial module 2 (brief 43): crowns, yard green and the gzip budget on synthetic images."""
import numpy as np
import shapely

from pipeline import aerial_green as ag


def _image():
    img = np.full((200, 200, 3), (160, 165, 160), np.uint8)          # pavement
    yy, xx = np.mgrid[:200, :200]
    crown = np.hypot(yy - 60, xx - 60) <= 8                           # a 4 m crown at 0.5 m
    img[crown] = (60, 82, 70)
    img[(yy > 120) & (yy < 170) & (xx > 100) & (xx < 180)] = (50, 64, 90)    # building shadow: blue, no crown
    return img


def test_crown_found_and_shadow_ignored():
    veg, lum = ag.vegetation(_image())
    found = ag.crowns(veg, lum)
    assert len(found) == 1
    c, r, rad = found[0]
    assert abs(c - 60) <= 2 and abs(r - 60) <= 2 and 3.0 <= rad <= 4.5
    assert not veg[120:170, 100:180].any()


def test_lawn_is_not_a_crown():
    img = np.full((120, 120, 3), (160, 165, 160), np.uint8)
    img[20:80, 20:80] = (120, 170, 110)                               # bright lawn
    veg, lum = ag.vegetation(img)
    assert veg.any() and ag.crowns(veg, lum) == []


def test_simplify_limits_vertices():
    ring = shapely.Point(0, 0).buffer(20, 64).exterior
    g = shapely.Polygon([(p[0] + 0.3 * np.sin(i * 7), p[1]) for i, p in enumerate(ring.coords)])
    s = ag._simplify(g)
    assert shapely.get_num_coordinates(s) <= max(8, ag.GREEN_VERTEX_PER_M * (s.length + 4))


class _Grid:
    """A grid of 0.5 m pixels, 100 px square, centred on the origin: just what `extract` needs."""

    def __init__(self, rgb):
        self.rgb, self.h, self.w = rgb, rgb.shape[0], rgb.shape[1]

    def to_local(self, col, row):
        return (np.asarray(col) - self.w / 2) * 0.5, (self.h / 2 - np.asarray(row)) * 0.5

    def to_px(self, x, y):
        return np.asarray(x) / 0.5 + self.w / 2, self.h / 2 - np.asarray(y) / 0.5

    def raster(self, geom):
        from PIL import Image, ImageDraw
        img = Image.new("L", (self.w, self.h), 0)
        for p in ag._parts(geom):
            ImageDraw.Draw(img).polygon(list(zip(*self.to_px(*np.asarray(p.exterior.coords).T))), fill=1)
        return np.asarray(img, bool)


def _crown_image():
    rng = np.random.default_rng(3)
    img = np.full((100, 100, 3), (160, 165, 160), np.uint8)
    yy, xx = np.mgrid[:100, :100]
    disc = np.hypot(yy - 50, xx - 50) <= 8
    img[disc] = np.clip(np.array((60, 82, 70)) + rng.normal(0, 9, (int(disc.sum()), 3)).mean(1, keepdims=True), 0, 255).astype(np.uint8)
    return img


def _extract(img, no_crown):
    empty = shapely.Polygon()
    grid = _Grid(img)
    masks = {k: np.zeros(img.shape[:2], bool) for k in ("building", "road", "mapped", "forest")}
    masks["no_crown"] = no_crown
    return ag.extract(grid, masks, [], 25.0, True, True)


def test_crown_inside_a_no_crown_zone_is_dropped():
    img = _crown_image()
    trees, _, stats = _extract(img, shapely.Polygon())
    assert len(trees) == 1 and stats["trees_removed_no_crown_zone"] == 0
    pitch = shapely.box(-8, -8, 8, 8)        # a pitch around the crown; the crown is at the centre
    trees, green, stats = _extract(img, pitch)
    assert trees == [] and stats["trees_removed_no_crown_zone"] == 1
    # the yard green of the crown is gone too
    assert green.is_empty or green.area < 1.0


def test_smooth_weakly_green_disc_is_a_roof_not_a_crown():
    img = np.full((100, 100, 3), (160, 165, 160), np.uint8)
    yy, xx = np.mgrid[:100, :100]
    img[np.hypot(yy - 50, xx - 50) <= 15] = (86, 96, 90)      # slate roof with a green cast: smooth (texture 0), index about 0.1
    veg, lum = ag.vegetation(img)
    assert len(ag.crowns(veg, lum)) == 1                      # the colour test alone takes it for a crown
    trees, _, stats = _extract(img, shapely.Polygon())
    assert trees == [] and stats["trees_removed_roof"] == 1


def test_crown_on_a_plaza_needs_both_parts_of_the_roof_score():
    def plaza_crowns(img, plaza):
        masks = {k: np.zeros(img.shape[:2], bool) for k in ("building", "mapped", "forest")}
        masks.update(road=np.ones(img.shape[:2], bool), plaza=np.full(img.shape[:2], plaza), no_crown=shapely.Polygon())
        found = []
        trees, _, _ = ag.extract(_Grid(img), masks, [], 25.0, True, True, plaza_out=found)
        assert trees == []                                # a road or a square takes no ordinary crown
        return found

    rng = np.random.default_rng(3)
    rough = np.full((100, 100, 3), (160, 165, 160), np.uint8)
    yy, xx = np.mgrid[:100, :100]
    disc = np.hypot(yy - 50, xx - 50) <= 8
    rough[disc] = np.clip(np.array((60, 100, 70)) + rng.integers(-25, 26, (int(disc.sum()), 1)), 0, 255)      # leaf texture
    assert len(plaza_crowns(rough, True)) == 1
    assert plaza_crowns(rough, False) == []               # a carriageway
    weak = rough.copy()
    weak[disc] = np.clip(np.array((86, 96, 90)) + rng.integers(-25, 26, (int(disc.sum()), 1)), 0, 255)         # weakly green, with texture
    assert plaza_crowns(weak, True) == []                 # on unmapped ground the same disc stays a crown (the roof test needs both signs)
    assert len(_extract(weak, shapely.Polygon())[0]) == 1

class _Flat:
    def height(self, x, y):
        return np.full(np.shape(x), 12.3)

    def drape(self, g, dy):
        return np.array([(0, 0, 0), (1, 0, 0), (0, 0, 1)], float), np.array([(0, 1, 2)])


def test_crowns_are_instances_of_the_unit_crown_and_fit_the_budget():
    import json
    import struct
    from pipeline.export import _glb_v2
    from pipeline.scene import Layer, tree_mesh
    layers = {"terrain": Layer(False), "green": Layer(False), "trees": Layer(False)}
    rng = np.random.default_rng(5)
    layers["terrain"].add(rng.normal(size=(3000, 3)) * 100, np.array([(i, i + 1, i + 2) for i in range(0, 2997, 3)]), (90, 120, 70))
    trees = [(float(x), float(y), 3.0 + (i % 5)) for i, (x, y) in enumerate(rng.uniform(-100, 100, (300, 2)))]
    aerial = {"trees": trees, "yard": None, "stats": {}}
    inst = {"forest_trees": (np.zeros((3, 3)), np.array([(0, 1, 2)]), np.zeros((3, 3), np.uint8), np.zeros((1, 3), np.float32), np.ones((1, 3), np.float32))}
    ag.fit_layers(layers, _Flat(), aerial, _glb_v2, None, None, inst)
    v, f, c, trans, scale = inst["aerial_trees"]
    assert len(trans) == aerial["stats"]["trees_kept"] == 300 and set(inst) == {"forest_trees", "aerial_trees"}
    assert layers["trees"].arrays() is None                                   # the crowns are not in the mesh layer
    # one instance = the mesh crown of the `trees` layer for the same radius
    x, y, r = trees[0]
    k = int(np.argmax(np.isclose(scale[:, 0], r) & (abs(trans[:, 0] - x) < 0.1)))
    mv, _ = tree_mesh(x, y, 12.3, min(max(2.7 * r, 4.0), 16.0), r)
    got = v * scale[k] + trans[k]
    assert np.allclose(np.sort(got, axis=0), np.sort(mv, axis=0), atol=0.15)
    glb = _glb_v2({"terrain": layers["terrain"].arrays()}, None, inst)
    gltf = json.loads(glb[20:20 + struct.unpack("<I", glb[12:16])[0]])
    node = next(n for n in gltf["nodes"] if n.get("name") == "aerial_trees")
    assert set(node["extensions"]["EXT_mesh_gpu_instancing"]["attributes"]) == {"TRANSLATION", "SCALE"}


def test_yard_green_is_a_terrain_tint_texture_with_texcoords():
    """Brief 48: the kept yard patches become a palette PNG on the terrain layer; the ratio texel times the terrain colour gives the green."""
    import io
    import json
    import struct
    from PIL import Image
    from pipeline.export import _glb_v2
    from pipeline.scene import PALETTE, Layer
    layers = {"terrain": Layer(False), "green": Layer(False)}
    n = 51      # a 10 m grid over 500 m with rough heights, as a tile: the 8 % gzip budget of the tile must hold the texture
    x, y = np.meshgrid(np.linspace(-250, 250, n), np.linspace(-250, 250, n))
    h = np.random.default_rng(5).normal(size=x.size) * 3
    verts = np.column_stack([x.ravel(), h, -y.ravel()])
    faces = np.array([(r * n + c, r * n + c + 1, (r + 1) * n + c) for r in range(n - 1) for c in range(n - 1)])
    layers["terrain"].add(verts, faces, PALETTE["terrain"])
    layers["roofs"] = Layer(False)       # rough roofs make the tile large enough: the texture coordinates cost about 8 KB gzip
    layers["roofs"].add(np.random.default_rng(6).normal(size=(8000, 3)) * 100, np.array([(i, i + 1, i + 2) for i in range(0, 7997, 3)]), (150, 90, 60))
    yard = shapely.box(10, 20, 30, 40)       # x 10..30, north 20..40
    aerial = {"trees": [], "yard": yard, "stats": {}}
    tint = {}
    ag.fit_layers(layers, _Flat(), aerial, _glb_v2, (-250, -250, 250, 250), None, {}, tint)
    assert aerial["stats"]["green_m2_kept"] == 400.0 and layers["green"].arrays() is None
    im = Image.open(io.BytesIO(tint["png"]))
    a = np.array(im)
    assert a.shape == (500, 500) and a[250 - 30, 250 + 20] == 1 and a[0, 0] == 0 and a.sum() == 400   # row 0 is the north edge
    glb = _glb_v2({"terrain": layers["terrain"].arrays()}, None, {}, tint)
    gltf = json.loads(glb[20:20 + struct.unpack("<I", glb[12:16])[0]])
    prim = gltf["meshes"][0]["primitives"][0]
    assert "TEXCOORD_0" in prim["attributes"] and gltf["images"][0]["mimeType"] == "image/png"
    assert gltf["accessors"][prim["attributes"]["TEXCOORD_0"]]["count"] == len(verts)
    palette = im.getpalette()[:6]
    assert palette[:3] == [255, 255, 255] and all(0 < t <= 255 for t in palette[3:])


def test_ground_classes_are_calm_patches_of_paved_and_bare():
    """Brief 49: grey ground is paved, warm light ground is bare, deep shadow stays unknown; no patch below 20 m2; the tint palette has the class colours."""
    import io
    from PIL import Image
    from pipeline.scene import PALETTE
    rgb = np.zeros((200, 200, 3), np.uint8)
    rgb[:] = (120, 122, 118)                    # paved
    rgb[:, 100:] = (185, 180, 140)              # bare: warm and light
    rgb[:40] = (30, 30, 34)                     # deep shadow: unknown
    rgb[150:154, 20:24] = (185, 180, 140)       # a 2 m x 2 m = 4 m2 hole in the paved ground: it fills
    rgb[10:14, 20:24] = (185, 180, 140)         # a 4 m2 speck in the shadow: below 20 m2, it goes
    paved, bare = ag.ground_classes(rgb, np.ones((200, 200), bool))
    assert paved[100, 50] and bare[100, 150] and not paved[100, 150] and not bare[100, 50]
    assert not paved[10, 50] and not bare[10, 150]
    assert paved[152, 22] and not bare[152, 22] and not bare[12, 22]
    png = ag.render_tint(shapely.box(0, 0, 5, 5), (-10, -10, 10, 10), {"paved": shapely.box(-8, -8, -4, -4), "bare": shapely.box(4, 4, 8, 8)})
    im = Image.open(io.BytesIO(png))
    a, pal = np.array(im), im.getpalette()
    assert a[16, 4] == 2 and a[4, 16] == 3 and a[7, 12] == 1 and a[0, 0] == 0
    base = np.array(PALETTE["terrain"], float)
    assert all(base[i] >= ag.GROUND_PALETTE[k][i] for k in ag.GROUND_CLASSES for i in range(3))    # the texel is a multiplier of the base
    assert all(0 < t <= 255 for t in pal[9:12]) and len(pal) >= 12
    assert len(Image.open(io.BytesIO(ag.render_tint(shapely.box(0, 0, 5, 5), (-10, -10, 10, 10)))).getpalette()) == 6      # off: two colours as before
