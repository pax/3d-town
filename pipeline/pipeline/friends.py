"""Step 1 of the friends layer (brief 108, scene contract v2.44): clip and drape the popular segments of `trackheat`.

`python -m pipeline friends <town.yaml> --segments F [F ...] --out <private folder>` reads `segments.geojson` files made with
`trackheat segments --friends`, cuts them to the scene, drapes them on the terrain and writes `<out>/<id>.json` (plain, private).
`viewer/scripts/friends-pack.mjs` encrypts that file. No step of the public build reads it.
"""
import json
import logging
from pathlib import Path

import numpy as np

from . import trails
from .tiles import halves
from .tracks import DENSIFY_M, MIN_PIECE_M, load_terrain_of

log = logging.getLogger("pipeline")

SCENES = ("brasov-mtb", "poiana-brasov", "mamaia", "piatra-craiului", "bucegi", "bucegi-sud", "bucegi-nord",
          "fagaras-mountains")   # never `brasov`
TYPES = ("run", "ride", "hike", "ski", "other")


def read_segments(path, scene):
    """The features of one `segments.geojson` as [(array (n, 2) of lon, lat, counts by type)]. Refuse a file that is not for friends
    or that is for another scene."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("audience") != "friends":
        raise ValueError(f"{path}: no \"audience\": \"friends\". Make the file with trackheat segments --friends.")
    area = (data.get("parameters") or {}).get("area")
    if area != scene:
        raise ValueError(f"{path}: the file is for the area {area!r}, not for {scene!r}")
    out = []
    for f in data["features"]:
        counts = {}
        for kind, n in f["properties"]["kinds"].items():
            t = kind if kind in TYPES else "other"
            counts[t] = counts.get(t, 0) + int(n)
        g = f["geometry"]
        for line in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]):
            out.append((np.array(line, float)[:, :2], counts))
    return out


def clip_line(line, hx, hy):
    """Cut a polyline to the box |x| <= hx, |y| <= hy. Return the pieces in line order. Each step is cut alone (Liang-Barsky),
    so a line that crosses itself stays one piece."""
    pieces, cur = [], []
    for a, b in zip(line[:-1], line[1:]):
        d = b - a
        t0, t1 = 0.0, 1.0
        for p, q in ((-d[0], a[0] + hx), (d[0], hx - a[0]), (-d[1], a[1] + hy), (d[1], hy - a[1])):
            if p == 0:
                if q < 0:
                    t0, t1 = 1.0, 0.0
            elif p < 0:
                t0 = max(t0, q / p)
            else:
                t1 = min(t1, q / p)
        if t0 >= t1:      # the step is outside
            if cur:
                pieces.append(np.array(cur))
                cur = []
            continue
        if t0 > 0 and cur:
            pieces.append(np.array(cur))
            cur = []
        if not cur:
            cur.append(a + d * t0)
        cur.append(a + d * t1)
        if t1 < 1:
            pieces.append(np.array(cur))
            cur = []
    if cur:
        pieces.append(np.array(cur))
    return pieces


def build_segments(features, fwd, e0, n0, half, terrain):
    """The plain content: each piece inside the scene, draped, in scene coordinates like `routes.json`. The order is fixed."""
    hx, hy = halves(half)
    segments = []
    for lonlat, counts in features:
        e, n = fwd.transform(lonlat[:, 0], lonlat[:, 1])
        local = np.column_stack([np.asarray(e) - e0, np.asarray(n) - n0])
        for piece in clip_line(local, hx, hy):
            if np.hypot(*np.diff(piece, axis=0).T).sum() < MIN_PIECE_M:
                continue
            d = trails._densify(piece, DENSIFY_M)
            segments.append({"n": counts, "xyz": trails._flat(np.column_stack([d, terrain.height(d[:, 0], d[:, 1])]))})
    segments.sort(key=lambda s: (s["xyz"], sorted(s["n"].items())))
    return {"schema": 1, "segments": segments}


def _in_git(path):
    return any((p / ".git").exists() for p in (path, *path.parents))


def run(town_yaml, inputs, out):
    """The `friends` command. Return the path of the plain file."""
    import yaml
    scene = yaml.safe_load(Path(town_yaml).read_text(encoding="utf-8"))["id"]
    if scene not in SCENES:
        raise ValueError(f"{scene}: not a scene of the friends layer ({', '.join(SCENES)})")
    out = Path(out).resolve()
    if _in_git(out):
        raise ValueError(f"{out} is inside a git repository. The plain file is private: use a folder outside the repository.")
    features = [f for p in inputs for f in read_segments(p, scene)]      # refusals before the terrain loads
    fwd, e0, n0, half, terrain = load_terrain_of(town_yaml, None)
    content = build_segments(features, fwd, e0, n0, half, terrain)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{scene}.json"
    path.write_text(json.dumps(content, separators=(",", ":")), encoding="utf-8")
    path.chmod(0o600)
    log.info("friends: %s written (%d bytes)", path, path.stat().st_size)
    return path
