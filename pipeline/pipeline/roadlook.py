"""Brief 107 (experiment): the detailed road look, behind `town.yaml` `roads: {style: detailed}`.

Three surface tones for the carriageway (asphalt, paved stone, earth), a pavement rim and thin white markings.
OSM holds no markings (1 to 3 % of the road km carry `lane_markings`): the lines are a DRAWING CONVENTION from the class,
`lanes` and `oneway`, not data. `MARKING_RULES` is the rule table; `marking_kind` applies it.
"""
from __future__ import annotations

import logging
from collections import Counter

import numpy as np
import shapely
from shapely.geometry import LineString
from shapely.ops import substring, unary_union

log = logging.getLogger("pipeline")

STONE = {"sett", "cobblestone", "paving_stones", "unhewn_cobblestone", "cobblestone:flattened", "stone"}
EARTH = {"gravel", "unpaved", "dirt", "compacted", "ground", "earth", "grass", "fine_gravel", "mud", "sand", "pebblestone"}
PAVEMENT_CLASSES = {"primary", "secondary", "tertiary", "unclassified", "residential"}   # "residential and above"; a trunk or motorway has none; a link, service and living street have none (assumed)
PAVEMENT_W_M = 1.5
LINE_W_M = 0.25          # stylised: a real 0.12 m line disappears from the air
DASH_ON_M, DASH_OFF_M = 3.0, 6.0
JUNCTION_GAP_M = 8.0
MIN_DASH_M = 1.5
DOUBLE_GAP_M = 0.25      # between the two lines of a double line (edge to edge)
ONEWAY_YES = {"yes", "1", "true", "-1"}
NO_MARKS_CLASSES = {"service", "living_street", "pedestrian", "track", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}

# class -> centre line of a two-way road: (needs `lanes` >= 2 tagged, kind)
MARKING_RULES = {
    "motorway": (False, "double"), "trunk": (False, "double"), "primary": (False, "solid"),
    "secondary": (False, "dashed"), "tertiary": (False, "dashed"),
    "residential": (True, "dashed"), "unclassified": (True, "dashed"),
}


def surface_class(way) -> str:
    """'stone', 'earth' or 'asphalt' from the `surface` tag."""
    s = (way.get("surface") or "").split(";")[0].strip()
    if s in STONE:
        return "stone"
    if s in EARTH or way["hw"] == "track":
        return "earth"
    return "asphalt"


def marking_kind(way):
    """The marking of one carriageway way: None, 'dashed', 'solid', 'double' (centre line) or 'lanes' (dashed lane lines of a one-way road).
    The rule table of brief 107, applied in this order: no mark on a class without marks, on stone or earth, where `lane_markings=no`;
    a one-way road with `lanes` >= 2 gets lane lines; a two-way road gets the centre line of `MARKING_RULES`; `lanes` >= 4 makes it double."""
    hw, lanes = way["hw"], way.get("lanes")
    if hw in NO_MARKS_CLASSES or way.get("lane_markings") == "no" or surface_class(way) != "asphalt":
        return None
    if way.get("oneway") in ONEWAY_YES:
        return "lanes" if lanes and lanes >= 2 else None
    if lanes is not None and lanes < 2:      # a single-lane road: no centre line
        return None
    if lanes is not None and lanes >= 4:
        return "double"
    rule = MARKING_RULES.get(hw)
    if rule is None:
        return None
    need_lanes, kind = rule
    if need_lanes and not (lanes and lanes >= 2):
        return None
    return kind


def intervals(length, cuts, gap=JUNCTION_GAP_M):
    """The parts of [0, length] that lie at least `gap` from every cut position. A cut at an end removes only that end."""
    spans, start = [], 0.0
    for c in sorted(cuts):
        end = c - gap
        if end - start > 0:
            spans.append((start, end))
        start = max(start, c + gap)
    if length - start > 0:
        spans.append((start, length))
    return spans


def dashes(a, b, on=DASH_ON_M, off=DASH_OFF_M, min_len=MIN_DASH_M):
    """Dash intervals inside [a, b]: `on` metres of line and `off` metres of gap, from `a`. The last dash is cut at `b` and kept when it is at least `min_len` long."""
    out, s = [], a
    while s < b:
        e = min(s + on, b)
        if e - s >= min_len:
            out.append((s, e))
        s += on + off
    return out


def junction_cuts(ways):
    """For each way: the distances along its line of the nodes that another carriageway also uses (a junction). A node is the rounded position (0.05 m)
    of a vertex. Two ways of one class that meet end to end are one street cut in two, not a junction."""
    keys, ends = [], []
    for w in ways:
        coords = np.round(np.asarray(w["line"].coords)[:, :2] / 0.05).astype(np.int64)
        ks = [tuple(c) for c in coords]
        keys.append(ks)
        ends.append((ks[0], ks[-1]))
    users = {}
    for i, ks in enumerate(keys):
        for k in set(ks):
            users.setdefault(k, []).append(i)
    junction = set()
    for k, idx in users.items():
        if len(idx) < 2:
            continue
        if len(idx) == 2 and all(k in ends[i] and k != (ends[i][0] if k == ends[i][1] else ends[i][1]) for i in idx) \
                and ways[idx[0]]["hw"] == ways[idx[1]]["hw"]:
            continue
        junction.add(k)
    cuts = []
    for w, ks in zip(ways, keys):
        pts = np.asarray(w["line"].coords)[:, :2]
        cum = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        cuts.append([float(cum[i]) for i, k in enumerate(ks) if k in junction])
    return cuts


def _offset(line, o):
    if abs(o) < 1e-6:
        return line
    try:
        g = line.offset_curve(o)
    except Exception:
        return None
    if g is None or g.is_empty:
        return None
    if g.geom_type == "MultiLineString":
        g = max(g.geoms, key=lambda x: x.length)
    return g if g.geom_type == "LineString" else None


def _strip(line, a, b, o):
    part = substring(line, a, b)
    if part.geom_type != "LineString" or part.length < 0.3:
        return None
    g = _offset(part, o)
    return g.buffer(LINE_W_M / 2, cap_style="flat", join_style="round") if g is not None else None


def way_marks(way, cuts):
    """The mark polygons (a list) of one way, or []."""
    kind = marking_kind(way)
    if kind is None:
        return []
    line = way["line"]
    spans = intervals(line.length, cuts)
    if kind == "lanes":
        lanes = int(way["lanes"])
        lw = way["width"] / lanes
        offs = [(k - lanes / 2) * lw for k in range(1, lanes)]
        solid = False
    elif kind == "double":
        d = (LINE_W_M + DOUBLE_GAP_M) / 2
        offs, solid = [-d, d], True
    else:
        offs, solid = [0.0], kind == "solid"
    out = []
    for a, b in spans:
        parts = [(a, b)] if solid else dashes(a, b)
        for s0, s1 in parts:
            for o in offs:
                g = _strip(line, s0, s1, o)
                if g is not None:
                    out.append(g)
    return out


def build(ways, road, terrain_box, buildings_union, other_cut, area=False):
    """Return the surfaces of the detailed look and a stats dict.

    `ways`: `features["road_ways"]`; `road`: the final merged ground road geometry (after the decks, sea and plaza cuts);
    `buildings_union`, `other_cut`: geometries that a pavement must not cover. Return ({key: geometry}, stats)."""
    stone = unary_union([w["line"].buffer(w["width"] / 2, cap_style="flat", join_style="round") for w in ways if surface_class(w) == "stone"])
    earth = unary_union([w["line"].buffer(w["width"] / 2, cap_style="flat", join_style="round") for w in ways if surface_class(w) == "earth"])
    earth_g = shapely.make_valid(earth).intersection(road) if not earth.is_empty else earth
    stone_g = shapely.make_valid(stone).intersection(road).difference(earth_g) if not stone.is_empty else stone
    asphalt = road.difference(unary_union([g for g in (stone_g, earth_g) if not g.is_empty])) if not (stone_g.is_empty and earth_g.is_empty) else road
    out = {"road_asphalt": asphalt, "road_sett": stone_g, "road_earth": earth_g}
    stats = {"ways": len(ways), "by_surface": dict(Counter(surface_class(w) for w in ways))}
    if not area:
        rims = []
        for w in ways:
            if w["hw"] not in PAVEMENT_CLASSES or w.get("sidewalk") in ("no", "none") or w.get("sidewalk_both") == "no" or surface_class(w) == "earth":
                continue
            rims.append(w["line"].buffer(w["width"] / 2 + PAVEMENT_W_M, cap_style="flat", join_style="round"))
        if rims:
            rim = shapely.make_valid(unary_union(rims)).intersection(terrain_box).difference(road)
            cut = [g for g in (buildings_union, other_cut) if g is not None and not g.is_empty]
            if cut:
                rim = rim.difference(unary_union(cut))
            rim = rim.simplify(0.1)
            out["pavement"] = rim
    cuts = junction_cuts(ways)
    marks, kinds = [], Counter()
    for w, c in zip(ways, cuts):
        m = way_marks(w, c)
        if m:
            kinds[marking_kind(w)] += 1
            mid = w["line"].interpolate(0.5, normalized=True)
            log.debug("marked way %s %s %s lanes %s width %.1f at (%.0f, %.0f) length %.0f m", w["id"], w["hw"], marking_kind(w), w["lanes"], w["width"], mid.x, -mid.y, w["line"].length)
            marks.extend(m)
    if marks:
        g = shapely.make_valid(unary_union(marks)).intersection(road).intersection(terrain_box)
        out["road_mark"] = g.simplify(0.03)
    stats["marked_ways"] = dict(kinds)
    return {k: v for k, v in out.items() if v is not None and not v.is_empty}, stats
