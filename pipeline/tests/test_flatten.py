"""Brief 140: no false hill under a large building (docs/specs/terrain.md section 13)."""
import numpy as np
import pytest
from shapely.geometry import box

from pipeline.flatten import flatten, harmonic

HALF, CELL = 200.0, 10.0
AXIS = -HALF + CELL * np.arange(41)
X, Y = np.meshgrid(AXIS, AXIS)
HOUSE = box(-30, -30, 30, 30)      # 3,600 m2


def dome(height, sigma=30.0):
    return height * np.exp(-(X ** 2 + Y ** 2) / (2 * sigma ** 2))


def run(z, **kw):
    return flatten(z, HALF, CELL, [HOUSE], **kw)


def test_a_bump_on_level_ground_goes_away():
    z = 100.0 + dome(8.0)
    out = run(z)
    assert out[20, 20] < 101.5 < z[20, 20]
    assert (out <= z).all()                          # the rule only lowers
    far = np.hypot(X, Y) > 110
    assert np.array_equal(out[far], z[far])


def test_a_bump_on_a_gentle_slope_leaves_the_slope():
    plane = 100.0 + 0.03 * X
    out = run(plane + dome(8.0))
    assert abs(out[20, 20] - plane[20, 20]) < 1.5


def test_a_hill_with_a_steep_ring_stays():
    z = 100.0 + 0.12 * X + dome(8.0)
    assert run(z) is z


def test_a_hill_with_an_uneven_ring_stays():
    z = 100.0 + dome(30.0, sigma=60.0)               # the hill goes on far outside the building
    assert run(z) is z


def test_a_hollow_stays():
    z = 100.0 - dome(8.0)
    assert run(z) is z


def test_a_small_house_is_not_judged():
    z = 100.0 + dome(8.0)
    assert flatten(z, HALF, CELL, [box(-10, -10, 10, 10)]) is z


def test_water_nodes_and_a_relief_of_its_own_stay():
    z = 100.0 + dome(8.0)
    water = box(15, -60, 60, 60)
    out = run(z, water=water)
    wet = (X > 15) & (X < 60) & (np.abs(Y) < 60)
    assert np.array_equal(out[wet], z[wet]) and out[20, 19] < z[20, 19]
    assert run(z, keep=box(40, 40, 50, 50)) is z     # inside the 30 m margin


def test_the_same_input_gives_the_same_values():
    z = 100.0 + dome(8.0)
    assert run(z).tobytes() == run(z).tobytes()


def test_harmonic_of_a_plane_is_the_plane():
    z = 3.0 + 0.1 * X + 0.2 * Y
    free = (np.abs(X) < 50) & (np.abs(Y) < 50)
    assert np.allclose(harmonic(np.where(free, 99.0, z), free), z)


def test_a_reviewed_outline_is_flattened_when_the_gate_rejects_its_group():
    """Brief 148, `terrain.flatten_also`: the ring is steep, the gate says no, the reviewed list says yes. The rule still only lowers."""
    z = 100.0 + 0.12 * X + dome(8.0)
    out = run(z, also=[HOUSE])
    assert out[20, 20] < z[20, 20] - 4 and (out <= z).all()
    with pytest.raises(ValueError):
        run(z, also=[box(150, 150, 160, 160)])
