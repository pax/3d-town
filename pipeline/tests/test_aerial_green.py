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
