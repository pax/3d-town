"""Landmarks of brief 124 (docs/specs/landmarks-ten-places.md section 10)."""
import pytest

from pipeline import landmarks as lm

from test_landmarks import assert_closed_outward


def test_frustum_piece_is_closed():
    ring = [[0, 0], [20, 0], [26, 8], [10, 14], [0, 10]]
    top = [[3, 3], [18, 3], [21, 7], [10, 10], [3, 8]]
    P = {"name": "x", "foot": 0.5, "pieces": [{"type": "frustum", "color": "#000000", "ring": ring, "top": top, "h": [10.0, 14.0]}]}
    (_, m, _), = lm.composed(P, None).items
    assert_closed_outward(m, "frustum")
    assert m[..., 2].min() == 10.0 and m[..., 2].max() == 14.0
