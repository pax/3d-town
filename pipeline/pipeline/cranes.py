"""Harbour cranes (brief 110): a reviewed list `overrides/cranes.yaml` and one parametric box model for each kind.

A crane is not a building. It has no `_FEATURE_ID`, no record in `buildings.json` and no height count. All heights are
estimates (no surveyed height exists for a crane of the scene): `HEIGHT_M` holds one default for each kind, a record can
override it.

Local frame of a model: `u` along the bearing (the direction of the boom or of the main beam), `v` to the right of it,
`h` up from the base. `bearing` is in degrees, clockwise from north."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml

KINDS = ("sts", "portal", "gantry", "yard")
HEIGHT_M = {"sts": 40.0, "portal": 38.0, "gantry": 30.0, "yard": 22.0}   # sts: top of the legs; portal: jib tip; gantry, yard: beam
SPAN_M = {"sts": 30.0, "portal": 10.0, "gantry": 30.0, "yard": 25.0}
COLOURS = {"blue": (46, 96, 170), "yellow": (212, 168, 40), "red": (168, 62, 48), "orange": (206, 112, 42), "grey": (138, 138, 132)}
HOUSE = (222, 222, 216)
OVERVIEW_MIN_HEIGHT_M = 30.0      # a lower crane is in the tile only
QUAY_M = 0.8                      # the base is at least this far above the sea (the quay prism of sea.py)
FOOT_M = 2.0                      # the legs reach this far under the base, so that no crane floats
KEYS = {"kind", "at", "bearing", "boom", "colour", "span_m", "height_m", "reach_m", "back_m", "source"}

# corners of a beam: 0-3 at the start, 4-7 at the end, each ring counter-clockwise seen from the end
_FACES = np.array([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)])


def load_cranes(path, half=None):
    """The list of the file at `path`, checked. An absent file gives []. A bad record raises ValueError with the file, the
    record number and the reason. `half`: (half width, half depth) of the scene; `at` must lie in it."""
    path = Path(path)
    if not path.exists():
        return []
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    records = doc.get("cranes") if isinstance(doc, dict) else None
    if not isinstance(records, list):
        raise ValueError(f"{path}: the file needs a list `cranes:`")
    for n, r in enumerate(records, 1):
        def bad(reason):
            raise ValueError(f"{path}: crane {n}: {reason}")
        if not isinstance(r, dict):
            bad("the record is not a mapping")
        if set(r) - KEYS:
            bad(f"unknown key {sorted(set(r) - KEYS)}")
        if r.get("kind") not in KINDS:
            bad(f"kind must be one of {', '.join(KINDS)}, not {r.get('kind')!r}")
        at = r.get("at")
        if not (isinstance(at, list) and len(at) == 2 and all(_number(v) for v in at)):
            bad(f"at must be [x, y] in local metres, not {at!r}")
        if half is not None and (abs(at[0]) > half[0] or abs(at[1]) > half[1]):
            bad(f"at {at} lies outside the scene")
        if not (_number(r.get("bearing")) and 0 <= r["bearing"] < 360):
            bad(f"bearing must be 0 to 359, not {r.get('bearing')!r}")
        if r.get("colour") not in COLOURS:
            bad(f"colour must be one of {', '.join(COLOURS)}, not {r.get('colour')!r}")
        if "boom" in r and (r["kind"] != "sts" or r["boom"] not in ("up", "down")):
            bad("boom is `up` or `down`, for the kind sts only")
        for key in ("span_m", "height_m", "reach_m", "back_m"):
            if key in r and not (_number(r[key]) and r[key] > 0):
                bad(f"{key} must be a positive number, not {r[key]!r}")
        if ("reach_m" in r or "back_m" in r) and r["kind"] != "gantry":
            bad("reach_m and back_m are for the kind gantry only")
    return records


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(v)


def height_of(rec):
    return float(rec.get("height_m", HEIGHT_M[rec["kind"]]))


def _parts(rec, far):
    """The struts of one crane: (start, end, width across, depth, colour), points (u, v, h). `far`: the overview keeps
    the main struts only."""
    kind, H = rec["kind"], height_of(rec)
    span = float(rec.get("span_m", SPAN_M[kind]))
    c = COLOURS[rec["colour"]]
    s = span / 2
    out = []

    def add(a, b, w, d=None, rgb=c, detail=False):
        if not (far and detail):
            out.append((a, b, w, w if d is None else d, rgb))

    if kind == "sts":
        v = 9.0
        for u in (-s, s):
            for side in (-v, v):
                add((u, side, -FOOT_M), (u, side, H), 1.6)
        add((-s - 14, 0, H + 1), (s, 0, H + 1), 5, 2)                                 # girder and back reach
        if rec.get("boom") == "up":
            tip = (s + 45 * 0.17, 0, H + 1 + 45 * 0.98)
        else:
            tip = (s + 45, 0, H + 1)
        add((s, 0, H + 1), tip, 4, 1.6)
        apex = (s, 0, H + 20)
        add((s, 0, H), apex, 1.5)
        add((-s - 9, 0, H + 4.5), (-s + 1, 0, H + 4.5), 8, 5, HOUSE)                  # machine house
        mid = tuple((p + q) / 2 for p, q in zip((s, 0, H + 1), tip))
        add(apex, mid, 0.6, detail=True)
        add(apex, (-s - 14, 0, H + 2), 0.6, detail=True)
        for side in (-v, v):
            add((-s, side, H), (s, side, H), 1.2, detail=True)
        for u in (-s, s):
            add((u, -v, H * 0.35), (u, v, H * 0.35), 1.2, detail=True)
    elif kind == "portal":
        k = H / HEIGHT_M["portal"]
        if far:
            add((0, 0, -FOOT_M), (0, 0, 12 * k), 6)
        else:
            for u in (-s / 2, s / 2):
                for side in (-s / 2, s / 2):
                    add((u, side, -FOOT_M), (u * 0.7, side * 0.7, 11 * k), 1.0)
            add((0, 0, 11 * k), (0, 0, 12.5 * k), s, s)                               # deck
        add((-6 * k, 0, 15.2 * k), (3 * k, 0, 15.2 * k), 7 * k, 5.5 * k, HOUSE)       # slewing house
        top = (-1 * k, 0, 27 * k)
        tip = (22 * k, 0, H)
        add((0, 0, 17 * k), top, 1.4 * k)
        add((2 * k, 0, 16 * k), tip, 1.6 * k)
        add(top, tip, 0.6 * k, detail=True)
        add((-9 * k, 0, 15 * k), (-6 * k, 0, 15 * k), 5 * k, 3.5 * k, detail=True)    # counterweight
    elif kind == "gantry":
        reach, back = float(rec.get("reach_m", s + 6)), float(rec.get("back_m", s + 6))
        w = max(3.0, min(0.12 * H, 9.0))
        for u in (-s, s):
            if far:
                add((u, 0, -FOOT_M), (u, 0, H), 3.0)
            else:
                add((u, -w, -FOOT_M), (u, 0, H), 1.6)
                add((u, w, -FOOT_M), (u, 0, H), 1.6)
                add((u, -w - 1, 0.8), (u, w + 1, 0.8), 1.4, detail=True)              # bogie beam
        add((-back, 0, H + 1), (reach, 0, H + 1), 4.0, 2.5)
        add((-2, 0, H + 3.8), (4, 0, H + 3.8), 5.5, 3, HOUSE, detail=True)            # trolley
    else:       # yard
        v = 6.0
        for u in (-s, s):
            for side in (-v, v):
                add((u, side, -FOOT_M), (u, side, H), 0.9)
            add((u, -v, 1.2), (u, v, 1.2), 1.0, detail=True)
        for side in (-v, v):
            add((-s, side, H), (s, side, H), 1.3, 1.6)
        add((-2.5, 0, H - 1.5), (2.5, 0, H - 1.5), 4, 2.4, HOUSE, detail=True)
    return out


def _corners(a, b, w, d):
    """The 8 corners of a square-cut beam from `a` to `b` (u, v, h): `w` across, `d` in the plane of the beam."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    axis = (b - a) / np.linalg.norm(b - a)
    ref = np.array((0.0, 1.0, 0.0)) if abs(axis[1]) < 0.9 else np.array((1.0, 0.0, 0.0))
    side = ref - axis * (ref @ axis)
    side /= np.linalg.norm(side)
    up = np.cross(axis, side)
    ring = np.array([-side * w - up * d, side * w - up * d, side * w + up * d, -side * w + up * d]) / 2
    return np.concatenate([a + ring, b + ring])


def mesh(rec, base_y, far=False):
    """One crane: scene vertices (x east, y up, -north), faces and colours. The near mesh has its own vertices for each
    face, so that the computed normals stay flat. The `far` mesh (overview, flat-shaded by the viewer, no NORMAL) shares
    8 vertices for each strut."""
    b = np.radians(float(rec["bearing"]))
    x0, n0 = rec["at"]
    verts, faces, cols = [], [], []
    count = 0
    for a, z, w, d, rgb in _parts(rec, far):
        p = _corners(a, z, w, d)
        u, v, h = p[:, 0], p[:, 1], p[:, 2]
        east = x0 + u * np.sin(b) + v * np.cos(b)
        north = n0 + u * np.cos(b) - v * np.sin(b)
        xyz = np.column_stack([east, base_y + h, -north])
        quads = _FACES
        if np.dot(np.cross(xyz[1] - xyz[0], xyz[5] - xyz[0]), xyz[0] + xyz[5] - 2 * xyz.mean(0)) < 0:      # wind outwards
            quads = _FACES[:, ::-1]
        if not far:
            xyz = xyz[quads.ravel()]
            quads = np.arange(24).reshape(6, 4)
        verts.append(xyz)
        faces.append(np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]]) + count)
        cols.append(np.tile(rgb, (len(xyz), 1)))
        count += len(xyz)
    return np.concatenate(verts), np.concatenate(faces), np.concatenate(cols).astype(np.uint8)


def base_height(rec, terrain, sea):
    """The scene height of the base: the ground, but never under the quay level of the sea (a dock or a pier that the
    scene does not hold as ground)."""
    y = float(terrain.height(*rec["at"]))
    return max(y, sea["y"] + QUAY_M) if sea else y


def add_to(cranes, terrain, sea, tiling, layer_of, far=False):
    """Draw each crane into the layer `layer_of(tile_id)` of the tile of its base point. `far`: the overview, the tall
    cranes only. Return the number drawn."""
    n = 0
    for rec in cranes:
        if far and height_of(rec) <= OVERVIEW_MIN_HEIGHT_M:
            continue
        layer_of(tiling.id(*tiling.index(*rec["at"]))).add(*mesh(rec, base_height(rec, terrain, sea), far))
        n += 1
    return n
