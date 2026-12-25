"""Area scenes: routes, piste bands, lift cables and supports, places (docs/specs/trails.md sections 5 to 8).

Two steps. `collect(raw, half)` reads the crop and needs no terrain: it sorts the ways into hiking and bike lines, piste lines,
lift lines, and builds the piste bands. `build(coll, terrain, elevation0)` drapes the lines on the terrain and writes the records
of `routes.json` and `places.json`, and the supports of the lifts. Coordinates in `routes.json` are scene coordinates
(x east, y up, z south). Inside this module the arrays are local: (x east, north, height above the origin elevation).
"""
from collections import Counter
import logging
import math

import numpy as np
import shapely
from shapely import LineString, Point, box
from shapely.ops import unary_union

from .features import parse_number
from .tiles import halves

log = logging.getLogger("pipeline")

KIND_ORDER = {"hiking": 0, "bike": 1, "piste": 2, "lift": 3}
ROUTE_KINDS = {"hiking": "hiking", "foot": "hiking", "mtb": "bike", "bicycle": "bike"}   # route= value to line kind (section 5.1)
SKI_ROUTES = ("ski", "piste")
PISTE_TYPES = ("downhill", "connection")
DIFFICULTY = ("novice", "easy", "intermediate", "advanced", "expert", "freeride")
LIFTS = ("cable_car", "gondola", "mixed_lift", "chair_lift", "drag_lift", "t-bar", "j-bar", "platter", "rope_tow", "magic_carpet")
PYLON_M = {"cable_car": 25.0, "gondola": 12.0, "mixed_lift": 12.0, "chair_lift": 10.0}       # section 5.2 (assumed); a surface lift: SURFACE_PYLON_M
SURFACE_PYLON_M = 5.0
STATION_M = 4.0                  # the cable at a station: ground plus this
SUPPORT_EVERY_M = 150.0          # a lift way without pylon nodes gets a support at this spacing (a surface lift: below)
SURFACE_SUPPORT_EVERY_M = 60.0
SUPPORT_SIDE_M = {"cable_car": 0.8, "gondola": 0.8}      # section 7: the other lifts have 0.4 m
SUPPORT_SIDE_DEFAULT_M = 0.4
SAMPLE_M = 10.0                  # a vertex at least every 10 m on a route line (section 5.2)
SIMPLIFY_M = 0.5                 # 3D tolerance
MIN_PIECE_M = 1.0                # a piece of a way shorter than this inside the scene is dropped (a clip sliver)
PISTE_HALF_WIDTH_M = {"downhill": 15.0, "connection": 5.0}      # section 6 (assumed: OSM has no width)
BAND_SIMPLIFY_M = 0.2
TREE_MARGIN_M = 2.0              # a forest tree whose centre lies within this of a band is removed (a crown is 2.6 to 3.8 m wide; assumed)
CHAIN_SHARE = 0.9                # a chain must cover this share of the route length (section 5.3)
RUNNING_MEAN_M = 50.0            # climb and descent: running mean of the profile over this length
CLEARANCE_STEP_M = 5.0
MIN_CLEARANCE_M = 3.0            # brief T05: a span with a lower clearance gets added supports (trails.md section 11)
MIN_SPAN_M = 60.0                # ... unless the span is shorter than this
NETWORK_RANK = {"lwn": 0, "rwn": 1, "nwn": 2, "iwn": 3}      # display order of routes on one line: a local route before E8
PLACE_KINDS = ("peak", "saddle", "hut", "shelter", "spring", "viewpoint", "cave", "station", "parking")
LABEL_KINDS = ("sight", "quarter")      # from `labels` in town.yaml only
PLACE_DUPLICATE_M = 60.0         # two places of one kind with the same name within this distance are one (a station way and its node)
SHAPES = {"bar": "stripe", "stripe": "stripe", "cross": "cross", "triangle": "triangle", "dot": "dot", "circle": "circle"}


def parse_osmc(symbol):
    """`osmc:symbol` is `waycolour:background:foreground[:text[:textcolour]]`; the foreground is `colour_shape`
    (`red_cross`, `blue_bar`, `yellow_triangle_turned`). Return {"colour", "shape", "osmc"}, or None for an empty symbol. The colour is
    the foreground colour (the waycolour when the foreground is missing). A bar is a stripe."""
    if not symbol or not symbol.strip():
        return None
    parts = [p.strip() for p in symbol.strip().split(":")]
    fg = parts[2] if len(parts) > 2 and parts[2] else ""
    if not fg and len(parts) > 1 and "_" in parts[1]:       # `orange:orange_circle::T:orange` (Via Transilvanica): the symbol sits in the background field
        fg = parts[1]
    colour, _, rest = fg.partition("_")
    if not fg:
        colour = parts[0]
    shape = SHAPES.get(rest.split("_")[0], rest) if rest else None
    return {"colour": colour or None, "shape": shape, "osmc": symbol.strip()}


# ---------------------------------------------------------------------------------------------- step 1: the crop, no terrain

def _length(xy):
    return float(np.hypot(*np.diff(np.asarray(xy, float), axis=0).T).sum()) if len(xy) > 1 else 0.0


def collect(raw, half):
    """Sort the ways of the crop. Return a dict:
    `items`: [{"kind", "wid", "tags", "refs", "routes": [route key]}] (one for each way and line kind, in a fixed order),
    `meta`: {route key: {"kind", "tags", "members": [way ids in relation order], "complete": bool}},
    `bands`: the piste bands as one (Multi)Polygon clipped to the scene square (empty when there is none),
    `half`, `raw`."""
    ways, xy = raw["ways"], raw["xy"]
    items = {}      # (kind, wid) -> item

    def item(kind, wid):
        it = items.get((kind, wid))
        if it is None:
            refs, tags = ways[wid]
            it = items[(kind, wid)] = {"kind": kind, "wid": wid, "tags": tags, "refs": refs, "routes": []}
        return it

    def usable(wid):
        return wid in ways and sum(r in xy for r in ways[wid][0]) >= 2

    meta = {}
    for rid, tags, members in raw.get("route_relations", []):
        route = tags.get("route")
        key = f"relation/{rid}"
        wids = [ref for typ, ref, _role in members if typ == "way"]
        if route in ROUTE_KINDS:
            kind = ROUTE_KINDS[route]
            have = [w for w in wids if usable(w)]
            if not have:
                continue
            meta[key] = {"kind": kind, "tags": tags, "members": wids,
                         "complete": len(have) == len(wids) and not any(t == "relation" for t, _, _ in members)}
            for w in have:
                if key not in item(kind, w)["routes"]:
                    item(kind, w)["routes"].append(key)
        elif route in SKI_ROUTES:
            have = [w for w in wids if usable(w)]      # all member ways belong to the run (section 5.1); only a way with `piste:type` gets a band
            if not have:
                continue
            meta[key] = {"kind": "piste", "tags": tags, "members": wids, "complete": False}
            for w in have:
                if key not in item("piste", w)["routes"]:
                    item("piste", w)["routes"].append(key)
    for wid in sorted(ways):
        refs, tags = ways[wid]
        if not usable(wid):
            continue
        if tags.get("piste:type") in PISTE_TYPES and tags.get("area") != "yes":
            it = item("piste", wid)
            if not it["routes"]:
                it["routes"].append(f"way/{wid}")
                meta[f"way/{wid}"] = {"kind": "piste", "tags": tags, "members": [wid], "complete": False}
        if tags.get("aerialway") in LIFTS:
            it = item("lift", wid)
            it["routes"] = [f"way/{wid}"]
            meta[f"way/{wid}"] = {"kind": "lift", "tags": tags, "members": [wid], "complete": False}
    # bands (section 6): a flat buffer round each piste line; a mapped piste area is added as it is
    hx, hy = halves(half)
    scene = box(-hx, -hy, hx, hy)
    parts = []
    for (kind, wid), it in sorted(items.items()):
        if kind == "piste" and it["tags"].get("piste:type") in PISTE_TYPES:
            pts = [xy[r] for r in it["refs"] if r in xy]
            parts.append(LineString(pts).buffer(PISTE_HALF_WIDTH_M[it["tags"]["piste:type"]], cap_style="flat", join_style="round"))
    for _oid, tags, geom, src in raw["polys"]:
        if tags.get("piste:type") in PISTE_TYPES and (src == "relation" or tags.get("area") == "yes"):
            parts.append(geom)
    bands = shapely.Polygon()
    if parts:
        bands = shapely.make_valid(unary_union(parts)).intersection(scene).simplify(BAND_SIMPLIFY_M)
        bands = bands if not bands.is_empty else shapely.Polygon()
    return {"items": [items[k] for k in sorted(items, key=lambda k: (KIND_ORDER[k[0]], k[1]))], "meta": meta, "bands": bands, "half": half, "raw": raw}


# ---------------------------------------------------------------------------------------------- geometry helpers

def simplify3(pts, tol):
    """Douglas-Peucker in 3D on an (N, 3) array. Return the kept indices (the ends stay)."""
    n = len(pts)
    keep = np.zeros(n, bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        seg = pts[j] - pts[i]
        d = pts[i + 1:j] - pts[i]
        l2 = float(seg @ seg)
        if l2 > 0:
            t = np.clip(d @ seg / l2, 0.0, 1.0)
            d = d - t[:, None] * seg
        dist = np.linalg.norm(d, axis=1)
        k = int(np.argmax(dist))
        if dist[k] > tol:
            m = i + 1 + k
            keep[m] = True
            stack += [(i, m), (m, j)]
    return np.nonzero(keep)[0]


def _pieces(coords, scene):
    """The parts of a way inside the scene square, in the direction of the way, in order along the way."""
    line = LineString(coords)
    out = []
    for p in shapely.get_parts(line.intersection(scene)):
        if p.geom_type != "LineString" or p.length < MIN_PIECE_M:
            continue
        c = np.array(p.coords)
        s0, s1 = line.project(Point(c[0])), line.project(Point(c[-1]))
        if s0 > s1:
            c, s0 = c[::-1], s1
        out.append((s0, c))
    return [c for _s, c in sorted(out, key=lambda t: t[0])]


def _densify(c, step=SAMPLE_M):
    """A vertex at every vertex of `c` and a sample at least every `step` metres between them."""
    out = [c[0]]
    for a, b in zip(c[:-1], c[1:]):
        k = max(int(math.ceil(float(np.hypot(*(b - a))) / step)), 1)
        for i in range(1, k + 1):
            out.append(a + (b - a) * (i / k))
    return np.array(out)


def _profile(c, terrain):
    """Local (x, north, height) samples of a piece, and the distance along it."""
    d = _densify(c)
    pts = np.column_stack([d, terrain.height(d[:, 0], d[:, 1])])
    dist = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(d, axis=0).T))])
    return pts, dist


def _flat(pts):
    """Scene coordinates, rounded to 0.1 m, as one flat list (x, y up, z south). `+ 0.0` turns -0.0 into 0.0."""
    a = np.round(np.column_stack([pts[:, 0], pts[:, 2], -pts[:, 1]]), 1) + 0.0
    return [float(v) for v in a.ravel()]


def _key(p):
    return (int(round(p[0] * 20)), int(round(p[1] * 20)))       # an endpoint, to 0.05 m


# ---------------------------------------------------------------------------------------------- chains

def chain_of(lines, total_m):
    """The walking order of the lines of one route. `lines`: [{"id", "a", "b", "len", "rank"}] (a, b: endpoint keys of the stored
    vertex order; rank: position of the way in the relation). Return [[line id, 0 or 1]] (1: walked against the stored order), or
    None when no chain covers CHAIN_SHARE of `total_m`. The chain is an Euler trail of the largest connected group when one exists,
    else the longest shortest path between two endpoints. The chain starts at the end that belongs to the earlier way of the relation."""
    if not lines:
        return None
    adj = {}
    for e, ln in enumerate(lines):
        adj.setdefault(ln["a"], []).append((e, ln["b"]))
        if ln["b"] != ln["a"]:
            adj.setdefault(ln["b"], []).append((e, ln["a"]))
    seen, groups = set(), []
    for start in sorted(adj):
        if start in seen:
            continue
        comp, stack = set(), [start]
        while stack:
            v = stack.pop()
            if v not in comp:
                comp.add(v)
                stack += [w for _e, w in adj[v]]
        seen |= comp
        groups.append(comp)
    edges_of = [{e for v in g for e, _ in adj[v]} for g in groups]
    glen = [sum(lines[e]["len"] for e in es) for es in edges_of]
    best = max(range(len(groups)), key=lambda k: (glen[k], [-c for c in min(groups[k])]))
    comp, es = groups[best], edges_of[best]
    if glen[best] < CHAIN_SHARE * total_m:
        return None

    def rank_of(v):       # the earlier way of the relation first; at a tie, the end that is the first vertex of a line
        return min((lines[e]["rank"], 0 if lines[e]["a"] == v else 1) for e, _ in adj[v])
    deg = {v: sum(2 if lines[e]["a"] == lines[e]["b"] else 1 for e, _ in adj[v]) for v in comp}      # a loop edge counts twice
    odd = sorted(v for v in comp if deg[v] % 2 == 1)
    path = None
    if len(odd) in (0, 2):
        path = _euler(adj, min(odd or comp, key=lambda v: (rank_of(v), v)))
        if len(path) != len(es):
            path = None
    if path is None:
        path = _longest_path(lines, adj, comp)
        if not path or sum(lines[e]["len"] for e, _, _ in path) < CHAIN_SHARE * total_m:
            return None
    if path[0][1] != path[-1][2] and rank_of(path[-1][2]) < rank_of(path[0][1]):
        path = [(e, b, a) for e, a, b in reversed(path)]
    return [[lines[e]["id"], 0 if lines[e]["a"] == a else 1] for e, a, _b in path]


def _euler(adj, start):
    """Hierholzer's walk from `start`: [(edge, from node, to node)]. Deterministic: the lowest edge first."""
    ptr = {v: sorted(adj[v]) for v in adj}
    used, stack, circuit = set(), [(start, None)], []
    while stack:
        v, via = stack[-1]
        while ptr[v] and ptr[v][0][0] in used:
            ptr[v].pop(0)
        if ptr[v]:
            e, w = ptr[v].pop(0)
            used.add(e)
            stack.append((w, (e, v, w)))
        else:
            stack.pop()
            if via is not None:
                circuit.append(via)
    circuit.reverse()
    return circuit


def _longest_path(lines, adj, comp):
    """Two sweeps of shortest paths: from the lowest node to the farthest node v, from v to the farthest node w; the path v to w."""
    def dijkstra(src):
        dist, prev, todo, done = {src: 0.0}, {}, [src], set()
        while todo:
            todo.sort(key=lambda v: (dist[v], v))
            v = todo.pop(0)
            if v in done:
                continue
            done.add(v)
            for e, w in sorted(adj[v]):
                nd = dist[v] + lines[e]["len"]
                if w not in dist or nd < dist[w] - 1e-9:
                    dist[w], prev[w] = nd, (e, v)
                    todo.append(w)
        return dist, prev
    d0, _ = dijkstra(min(comp))
    v = max(sorted(d0), key=lambda k: d0[k])
    d1, prev = dijkstra(v)
    w = max(sorted(d1), key=lambda k: d1[k])
    out = []
    while w != v:
        e, p = prev[w]
        out.append((e, p, w))
        w = p
    out.reverse()
    return out


def climb_descent(profiles):
    """Climb and descent (metres) along a chain. `profiles`: [(dist, height)] arrays of the lines in walking order. The profile is
    resampled every 10 m and smoothed with a running mean over RUNNING_MEAN_M (the terrain is a 30 m model); the sums are those of
    the positive and the negative steps."""
    ds, hs, base = [], [], 0.0
    for d, h in profiles:
        ds.append(d + base)
        hs.append(h)
        base += float(d[-1])
    d, h = np.concatenate(ds), np.concatenate(hs)
    if d[-1] < SAMPLE_M:
        return 0.0, 0.0
    z = np.interp(np.arange(0.0, d[-1] + 1e-9, SAMPLE_M), d, h)
    w = int(round(RUNNING_MEAN_M / SAMPLE_M))
    step = np.diff(np.convolve(np.pad(z, w // 2, mode="edge"), np.ones(w) / w, mode="valid"))
    return float(step[step > 0].sum()), float(-step[step < 0].sum())


# ---------------------------------------------------------------------------------------------- lifts

def _lift(it, terrain, raw, half):
    """One lift way: the cable vertices, the supports and the clearance. None when fewer than two vertices lie in the scene.
    Cable vertices (section 5.2): the stations (the ends and every `aerialway=station` node) at ground + 4 m, each `aerialway=pylon` node at
    ground + the pylon height. A way without pylon nodes gets generated supports at an even spacing near 150 m (a surface lift: 60 m)."""
    xy, node_tags = raw["xy"], raw["node_tags"]
    aw = it["tags"]["aerialway"]
    pylon_h = PYLON_M.get(aw, SURFACE_PYLON_M)
    pts = [(r, xy[r]) for r in it["refs"] if r in xy]
    arc = np.concatenate([[0.0], np.cumsum([math.hypot(b[1][0] - a[1][0], b[1][1] - a[1][1]) for a, b in zip(pts[:-1], pts[1:])])])
    total = float(arc[-1])
    verts = []      # (arc, x, y, cable height over the ground, is a support)
    for i, (r, (x, y)) in enumerate(pts):
        role = node_tags.get(r, {}).get("aerialway")
        if i in (0, len(pts) - 1) or role == "station":
            verts.append((float(arc[i]), x, y, STATION_M, False))
        elif role == "pylon":
            verts.append((float(arc[i]), x, y, pylon_h, True))
    n_pylon = sum(v[4] for v in verts)
    n_gen = 0
    if n_pylon == 0 and total > 0:
        line = LineString([p for _, p in pts])
        n = max(int(round(total / (SUPPORT_EVERY_M if aw in PYLON_M else SURFACE_SUPPORT_EVERY_M))), 1)
        for k in range(1, n):
            q = line.interpolate(total * k / n)
            verts.append((total * k / n, q.x, q.y, pylon_h, True))
            n_gen += 1
    hx, hy = halves(half)
    verts = sorted(v for v in verts if abs(v[1]) <= hx and abs(v[2]) <= hy)
    if len(verts) < 2:
        return None

    def span_clearance(a, b):
        """The clearance of the straight cable between two vertices, every CLEARANCE_STEP_M: (lowest value, x, y, ground at that point)."""
        seg = math.hypot(b[1] - a[1], b[2] - a[2])
        k = max(int(math.ceil(seg / CLEARANCE_STEP_M)), 1)
        t = np.arange(k + 1) / k
        px, py = a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
        g = terrain.height(px, py)
        c = a[5] + (b[5] - a[5]) * t - g
        j = int(np.argmin(c))
        return seg, c, t, float(px[j]), float(py[j]), float(g[j]), j

    # a vertex: (arc, x, y, height over the ground, is a support, cable height, added)
    verts = [(v[0], v[1], v[2], v[3], v[4], float(terrain.height(v[1], v[2])) + v[3], False) for v in verts]
    n_added = 0
    i = 0
    while i < len(verts) - 1:     # a span under MIN_CLEARANCE_M and at least MIN_SPAN_M long gets a support at its lowest point, then the two halves are tested again
        a, b = verts[i], verts[i + 1]
        seg, c, t, qx, qy, qg, j = span_clearance(a, b)
        if float(c[j]) < MIN_CLEARANCE_M and seg >= MIN_SPAN_M and 0 < j < len(c) - 1:
            verts.insert(i + 1, (a[0] + (b[0] - a[0]) * float(t[j]), qx, qy, pylon_h, True, qg + pylon_h, True))
            n_added += 1
            continue
        i += 1
    x, y = np.array([v[1] for v in verts]), np.array([v[2] for v in verts])
    ground = terrain.height(x, y)
    cable = ground + np.array([v[3] for v in verts])
    low, low_at, under, span_max, run = math.inf, 0.0, 0, 0.0, 0.0
    for i in range(len(verts) - 1):       # the straight cable between two vertices against the ground, every CLEARANCE_STEP_M
        seg, c, t, _qx, _qy, _qg, j = span_clearance(verts[i], verts[i + 1])
        span_max = max(span_max, seg)
        if c[j] < low:
            low, low_at = float(c[j]), run + seg * float(t[j])
        under += int((c < 0).sum())
        run += seg
    side = SUPPORT_SIDE_M.get(aw, SUPPORT_SIDE_DEFAULT_M)
    supports = [(float(x[i]), float(y[i]), side, float(ground[i]), float(cable[i])) for i, v in enumerate(verts) if v[4]]
    return {"pts": np.column_stack([x, y, cable]), "ground": ground, "supports": supports, "clearance_min": low, "clearance_at": low_at,
            "samples_under": under, "span_max": span_max, "n_pylon": n_pylon, "n_generated": n_gen, "n_added": n_added, "len": _length(np.column_stack([x, y]))}


# ---------------------------------------------------------------------------------------------- places

def _place_kind(tg):
    if tg.get("natural") == "peak":
        return "peak"
    if tg.get("natural") == "saddle":
        return "saddle"
    if tg.get("tourism") in ("alpine_hut", "wilderness_hut"):
        return "hut"
    if tg.get("amenity") == "shelter":
        return "shelter"
    if tg.get("natural") == "spring":
        return "spring"
    if tg.get("tourism") == "viewpoint":
        return "viewpoint"
    if tg.get("natural") == "cave_entrance":
        return "cave"
    if tg.get("aerialway") == "station":
        return "station"
    if tg.get("amenity") == "parking":
        return "parking"
    return None


def with_labels(places, labels, to_local, half, terrain):
    """The list of `labels` of town.yaml (contract v2.60) before the places of OSM. A city that names its sights shows no car parks."""
    hx, hy = halves(half)
    out = []
    for k, lb in enumerate(labels, 1):
        if lb["kind"] not in LABEL_KINDS:
            raise ValueError(f"labels: kind {lb['kind']!r} is not one of {', '.join(LABEL_KINDS)}")
        x, y = to_local(lb["lon"], lb["lat"])
        if abs(x) > hx or abs(y) > hy:
            raise ValueError(f"labels: {lb['name']} lies outside the scene")
        out.append({"kind": lb["kind"], "name": lb["name"], "osm": f"label/{k:02d}",
                    "xyz": [round(float(x), 1) + 0.0, round(float(terrain.height(x, y)), 1) + 0.0, round(-float(y), 1) + 0.0]})
    return out + [p for p in places if p["kind"] != "parking"]


def places_of(raw, half, terrain):
    """The point features for labels (section 8): named only, inside the scene, sorted by kind and name, a station way and its node merged."""
    found = []      # (kind rank, name, node before way, osm, record)
    hx, hy = halves(half)

    def add(osm, tg, x, y, order):
        kind, name = _place_kind(tg), tg.get("name")
        if kind is None or not name or abs(x) > hx or abs(y) > hy:
            return
        rec = {"kind": kind, "name": name, "osm": osm}
        ele = parse_number(tg.get("ele"))
        if ele is not None:
            rec["ele_m"] = int(ele) if float(ele).is_integer() else round(ele, 1)
        rec["xyz"] = [round(float(x), 1) + 0.0, round(float(terrain.height(x, y)), 1) + 0.0, round(-float(y), 1) + 0.0]
        found.append((PLACE_KINDS.index(kind), name, order, osm, rec))

    for nid, tg in raw["node_tags"].items():
        if nid in raw["xy"]:
            add(f"node/{nid}", tg, *raw["xy"][nid], 0)
    for oid, tg, geom, _src in raw["polys"]:
        p = geom.representative_point()
        add(oid, tg, p.x, p.y, 1)
    out, kept = [], []
    for _k, name, _o, _osm, rec in sorted(found, key=lambda t: t[:4]):
        if any(k == rec["kind"] and n == name and math.hypot(rec["xyz"][0] - q[0], rec["xyz"][2] - q[2]) < PLACE_DUPLICATE_M for k, n, q in kept):
            continue
        kept.append((rec["kind"], name, rec["xyz"]))
        out.append(rec)
    return out


# ---------------------------------------------------------------------------------------------- step 2: with the terrain

def build(coll, terrain, elevation0):
    """Return {"routes": content of routes.json, "places": content of places.json, "supports": [(x, north, side, ground, top)],
    "stats": {...}, "lifts": [(item, numbers)] for the log, "lines": the line objects with their profiles (tests, preview)}."""
    raw, half, meta = coll["raw"], coll["half"], coll["meta"]
    hx, hy = halves(half)
    scene = box(-hx, -hy, hx, hy)
    lines, lifts_info, supports = [], [], []
    for it in coll["items"]:
        if it["kind"] == "lift":
            lf = _lift(it, terrain, raw, half)
            if lf is not None:
                supports += lf["supports"]
                lifts_info.append((it, lf))
                lines.append({"kind": "lift", "wid": it["wid"], "piece": 0, "it": it, "pts": lf["pts"], "prof": None, "len": lf["len"], "lift": lf})
            continue
        coords = [raw["xy"][r] for r in it["refs"] if r in raw["xy"]]
        for k, c in enumerate(_pieces(coords, scene)):
            pts, dist = _profile(c, terrain)
            lines.append({"kind": it["kind"], "wid": it["wid"], "piece": k, "it": it, "pts": pts[simplify3(pts, SIMPLIFY_M)], "prof": (dist, pts[:, 2]),
                          "len": float(dist[-1]), "ends": (_key(c[0]), _key(c[-1]))})
    lines.sort(key=lambda ln: (KIND_ORDER[ln["kind"]], ln["wid"], ln["piece"]))
    by_route = {}
    for i, ln in enumerate(lines):
        ln["id"] = i
        for key in ln["it"]["routes"]:
            by_route.setdefault(key, []).append(ln)

    def number(key):
        return key.split("/")[0] != "relation", int(key.split("/")[1])

    def route_rank(key):       # a route with a mark first, a local network before E8
        tg = meta[key]["tags"]
        return (0 if parse_osmc(tg.get("osmc:symbol")) else 1, NETWORK_RANK.get(tg.get("network"), 4), number(key))
    routes = {}
    for key in sorted(by_route, key=lambda k: (KIND_ORDER[meta[k]["kind"]], number(k))):
        m, ls = meta[key], by_route[key]
        tg, kind = m["tags"], m["kind"]
        rec = {"kind": kind, "name": tg.get("name") or tg.get("piste:name")}
        ref = tg.get("ref") or tg.get("piste:ref")
        if ref:
            rec["ref"] = ref
        total = sum(ln["len"] for ln in ls)
        if kind in ("hiking", "bike"):
            rec["network"] = tg.get("network")
            mark = parse_osmc(tg.get("osmc:symbol"))
            if mark:
                rec["mark"] = mark
        if kind == "piste":
            d = tg.get("piste:difficulty")
            if d is None:       # a relation without the tag: the difficulty that holds the most length
                votes = Counter()
                for ln in ls:
                    votes[ln["it"]["tags"].get("piste:difficulty")] += ln["len"]
                votes.pop(None, None)
                d = max(sorted(votes), key=votes.get) if votes else None
            rec["difficulty"] = d if d in DIFFICULTY else None
        if kind == "lift":
            lf = ls[0]["lift"]
            rec.update(lift=tg["aerialway"], len_m=int(round(lf["len"])), rise_m=int(round(abs(float(lf["ground"][-1] - lf["ground"][0])))),
                       clearance_min_m=round(lf["clearance_min"], 1))
        else:
            h = np.concatenate([ln["prof"][1] for ln in ls]) + elevation0
            rec.update(len_m=int(round(total)), min_m=int(round(float(h.min()))), max_m=int(round(float(h.max()))))
        if kind in ("hiking", "bike") and m["complete"]:        # the crop holds every member way: the full length is known
            rec["len_full_m"] = int(round(sum(_length([raw["xy"][r] for r in raw["ways"][w][0] if r in raw["xy"]]) for w in sorted(set(m["members"])))))
        if kind != "lift":
            order = {w: i for i, w in enumerate(m["members"])}
            ch = chain_of([{"id": ln["id"], "a": ln["ends"][0], "b": ln["ends"][1], "len": ln["len"], "rank": order.get(ln["wid"], 0)} for ln in ls], total)
            if ch:
                byid = {ln["id"]: ln for ln in ls}
                prof = []
                for i, rev in ch:
                    d, z = byid[i]["prof"]
                    prof.append((d[-1] - d[::-1], z[::-1]) if rev else (d, z))
                up, down = climb_descent(prof)
                rec.update(chain=ch, climb_m=int(round(up)), descent_m=int(round(down)))
        rec["lines"] = sorted(ln["id"] for ln in ls)
        routes[key] = rec
    out_lines = {str(ln["id"]): {"kind": ln["kind"], "osm": f"way/{ln['wid']}", "xyz": _flat(ln["pts"]), "len_m": round(ln["len"], 1),
                                 "routes": sorted(ln["it"]["routes"], key=route_rank)} for ln in lines}
    n, km = Counter(ln["kind"] for ln in lines), Counter()
    for ln in lines:
        km[ln["kind"]] += ln["len"] / 1000
    stats = {"lines": len(lines), "line_km": round(sum(ln["len"] for ln in lines) / 1000, 2),
             "by_kind": {k: n.get(k, 0) for k in KIND_ORDER}, "line_km_by_kind": {k: round(km.get(k, 0.0), 2) for k in KIND_ORDER},
             "supports_added": sum(lf["n_added"] for _it, lf in lifts_info)}
    return {"routes": {"schema": 1, "lines": out_lines, "routes": routes}, "places": {"schema": 1, "places": places_of(raw, half, terrain)},
            "supports": supports, "stats": stats, "lifts": lifts_info, "lines": lines}


def cut_trees(points, bands):
    """Drop the forest trees whose centre lies within TREE_MARGIN_M of a piste band (section 6). Return (kept points, number removed)."""
    if bands is None or bands.is_empty or not len(points):
        return points, 0
    zone = bands.buffer(TREE_MARGIN_M)
    shapely.prepare(zone)
    inside = shapely.contains_xy(zone, points[:, 0], points[:, 1])
    return points[~inside], int(inside.sum())
