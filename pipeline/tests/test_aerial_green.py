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
