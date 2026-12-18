"""Brief 60: the ridge estimates on a synthetic roof (two slopes of different brightness)."""
import numpy as np
from pipeline import aerial_ridge as ar


def window(angle_deg, n=60, px=0.5):
    """A roof whose ridge runs at `angle_deg` (east = 0, counter-clockwise): one slope bright, one dark, plus a little noise."""
    c = (np.arange(n) + 0.5) * px
    X, Y = np.meshgrid(c - c.mean(), c.mean() - c)      # rows run south, as in the photo
    t = np.radians(angle_deg)
    side = -X * np.sin(t) + Y * np.cos(t)
    rng = np.random.default_rng(1)
    lum = np.where(side > 0, 170.0, 90.0) + rng.normal(0, 3, X.shape)
    mask = (np.abs(X) < 12) & (np.abs(Y) < 8)
    return dict(lum=lum.astype(np.float32), mask=mask, X=X, Y=Y, green=np.zeros_like(mask), px=px)


def test_axis_diff():
    assert ar.axis_diff(10, 170) == 20
    assert ar.axis_diff(0, 90) == 90
    assert ar.axis_diff(5, 5) == 0


def test_tensor_and_split_find_the_ridge():
    for a in (0, 35, 90, 140):
        w = window(a)
        t, s = ar.tensor_estimate(w), ar.split_estimate(w)
        assert ar.axis_diff(t["angle"], a) < 10 and t["coh"] > 0.6
        assert ar.axis_diff(s["angle"], a) <= 5


def test_generated_ridge_length_weighted():
    g = ar.generated_ridge([(0, 0, 10, 0, 5.0), (0, 0, 0, 1, 5.0)])
    assert ar.axis_diff(g["angle"], 0) < 10 and g["n"] == 2 and abs(g["length"] - 11) < 1e-9
    assert ar.generated_ridge([]) is None
