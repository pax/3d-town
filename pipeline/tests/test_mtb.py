import numpy as np

from pipeline.mtb import add_trails


class Flat:
    def height(self, x, y):
        return np.asarray(x) * 0.1


def feat(coords, **p):
    return {"properties": {"name": "T", **p}, "geometry": {"coordinates": coords}}


def test_add_trails_clips_numbers_and_marks_the_source():
    routes = {"schema": 1, "lines": {"4": {"kind": "piste"}}, "routes": {}}
    fs = [feat([[0, 0], [300, 0]], tf_id=7, difficulty=9, color="#dc1313"),      # leaves the square at x = 100
          feat([[500, 500], [600, 600]], tf_id=8),                              # outside
          feat([[0, 10], [50, 10]], color="red;x")]                             # no id, bad colour
    assert add_trails(routes, fs, lambda lon, lat: (lon, lat), 100, Flat(), 1000.0) == 2
    r = routes["routes"]["trailforks/7"]
    assert (r["lines"], r["len_m"], r["difficulty"], r["colour"], r["source"]) == ([5], 100, "advanced", "#dc1313", "Trailforks")
    assert (r["min_m"], r["max_m"]) == (1000, 1010)
    assert "colour" not in routes["routes"]["trailforks/x2"] and "trailforks/8" not in routes["routes"]
    assert routes["lines"]["5"]["xyz"][-3:] == [100.0, 10.0, 0.0]
