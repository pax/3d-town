"""Bridges (brief 24, rule 3): a deck for each way with `bridge=*`, a road, a rail or a tram line.

The deck is a ribbon 0.6 m thick with side faces and an underside. Its top rises where something passes under it: water 1.5 m
(also the ground at mid-span when nothing else passes), a road or rail on a lower layer 4.5 m. From the end of the way the deck
climbs at no more than DECK_GRADE to the clear height, so the way ends higher than the ground where the crossing lies close to it.
An approach ramp then carries the deck on, along the direction of the way, down to the ground at RAMP_GRADE, at most RAMP_MAX_M
long; the ramp is a solid embankment (it reaches under the ground), so that the road beneath it is hidden and the road outside
meets the ramp without a step. The top is never lower than the ground plus the surface offset. The way draws no surface on the
ground: the deck is the surface. No piers.
"""
import numpy as np
import shapely

STEP_M = 4.0
THICKNESS_M = 0.6
CLEAR_WATER_M = 1.5       # over water, and over the ground at mid-span when nothing else passes under
CLEAR_ROAD_M = 4.5        # over a road or a rail
CROSS_MARGIN_M = 1.5      # the clear stretch reaches this far beside the width of what passes under
END_MARGIN_M = 1.0        # a crossing that touches an end of the deck where another way passes is a junction, not a crossing
DECK_DY = {"road": 0.10, "rail": 0.14, "tram": 0.16}      # surface offsets of the draped roads and rails
TOP_RGB = {"road": (150, 148, 142), "rail": (128, 122, 112), "tram": (96, 94, 96)}
SIDE_RGB = (176, 172, 164)
UNDER_RGB = (140, 136, 130)
MITRE_MAX = 2.0
FOOTPRINT_GROW_M = 0.3    # the ground surface under a deck is cut out this much wider than the deck
DECK_GRADE = 0.08         # the deck climbs at most this steeply between the end of the way and the clear stretch
RAMP_GRADE = 0.08         # approach ramp: slope of the extension of the deck beyond the end of the way
RAMP_MAX_M = 60.0
EMBANKMENT_BELOW_M = 0.3  # a solid stretch reaches this far under the ground


def _intervals(line, geom):
    """(start, end) distances along `line` of the stretches that lie inside `geom`."""
    out = []
    inter = line.intersection(geom)
    for g in shapely.get_parts(inter):
        if g.geom_type != "LineString" or g.length < 0.5:
            continue
        a, b = sorted((line.project(shapely.Point(g.coords[0])), line.project(shapely.Point(g.coords[-1]))))
        out.append((a, b))
    return out


def plan_deck(br, terrain, water=None, under=(), region=None):
    """Plan the deck of one bridge dict (`features.split_features` `bridges`). Return a dict: `pts` (N, 2) stations, `top` (N,)
    scene Y of the deck top, `clear` (list of (start, end, height above ground, what)), `grade` (largest slope). `region`: a
    shapely box; an approach ramp stops at its border (the terrain ends there)."""
    line, kind = br["line"], br["kind"]
    L = line.length
    n = max(int(np.ceil(L / STEP_M)), 1)
    s = np.linspace(0, L, n + 1)
    pts = np.array([line.interpolate(d).coords[0] for d in s])
    ground = terrain.height(pts[:, 0], pts[:, 1])
    dy = DECK_DY[kind]
    clear = []
    if water is not None and not water.is_empty:
        clear += [(a, b, CLEAR_WATER_M, "water") for a, b in _intervals(line, water)]
    start, end = shapely.Point(line.coords[0]), shapely.Point(line.coords[-1])
    for ukind, ul, w, layer in under:
        if layer >= br["layer"] or ul.distance(line) > w / 2 + CROSS_MARGIN_M:
            continue
        for a, b in _intervals(line, ul.buffer(w / 2 + CROSS_MARGIN_M)):
            # a way that passes within 2 m of an end of the deck and touches the deck there is a junction, not a crossing
            junction = (a < END_MARGIN_M and ul.distance(start) < 2.0) or (b > L - END_MARGIN_M and ul.distance(end) < 2.0)
            if not junction:
                clear.append((a, b, CLEAR_ROAD_M, ukind))
    if not clear and L >= 4.0:
        clear.append((0.4 * L, 0.6 * L, CLEAR_WATER_M, "ground"))
    spans = []
    for a, b, h, _ in clear:
        a, b = max(a, END_MARGIN_M), min(b, L - END_MARGIN_M)
        if b < a:
            continue
        inside = (s >= a) & (s <= b)
        g = ground[inside].max() if inside.any() else float(terrain.height(*line.interpolate((a + b) / 2).coords[0]))
        spans.append((a, b, float(g) + h + dy))
    spans.sort()
    g0, g1 = float(ground[0]) + dy, float(ground[-1]) + dy
    # the deck stands at least at the clear height over each crossing and falls away from it at DECK_GRADE; elsewhere it follows
    # the straight line between the ground heights at the two ends, and never lies below the ground
    top = g0 + (g1 - g0) * s / max(L, 1e-9)
    for a, b, h in spans:
        dist = np.maximum(np.maximum(a - s, s - b), 0.0)
        top = np.maximum(top, h - DECK_GRADE * dist)
    top = np.maximum(top, ground + dy)
    h0, h1 = min(float(top[0]), g0 + RAMP_GRADE * RAMP_MAX_M), min(float(top[-1]), g1 + RAMP_GRADE * RAMP_MAX_M)
    top[0], top[-1] = h0, h1
    grade = float(np.max(np.abs(np.diff(top)) / np.maximum(np.diff(s), 1e-6))) if len(s) > 1 else 0.0
    # approach ramps: a straight extension of each end, rising from the ground to the height of the end
    ramp = []
    for rise, end_pt, tang in ((h0 - g0, line.coords[0], np.array(line.coords[0]) - np.array(line.coords[1])),
                               (h1 - g1, line.coords[-1], np.array(line.coords[-1]) - np.array(line.coords[-2]))):
        n_r = int(np.ceil(rise / RAMP_GRADE / STEP_M)) if rise > 0.05 else 0
        if n_r == 0:
            ramp.append(None)
            continue
        tang = tang / (np.linalg.norm(tang) + 1e-12)
        d = np.linspace(0, n_r * STEP_M, n_r + 1)[1:]
        rp = np.array(end_pt) + d[:, None] * tang
        if region is not None:
            inside = shapely.contains_xy(region, rp[:, 0], rp[:, 1])
            cut = int(np.argmin(inside)) if not inside.all() else len(rp)
            rp, d = rp[:cut], d[:cut]
            if not len(rp):
                ramp.append(None)
                continue
        rg = terrain.height(rp[:, 0], rp[:, 1])
        rt = np.maximum(np.interp(d, [0, d[-1]], [rise, 0.0]) + rg + dy, rg + dy)
        ramp.append((rp, rt, rg))
    return {"pts": pts, "top": top, "ground": ground, "ramps": ramp, "clear": clear, "grade": grade, "length": L,
            "ramp_m": [0.0 if r is None else len(r[0]) * STEP_M for r in ramp]}


def deck_mesh(pl, width, kind):
    """Scene vertices, faces and colours of the deck of a plan: top, two sides, underside and two end caps."""
    p, top, ground = pl["pts"], pl["top"], pl["ground"]
    r0, r1 = pl["ramps"]
    if r0 is not None:
        p, top, ground = np.concatenate([r0[0][::-1], p]), np.concatenate([r0[1][::-1], top]), np.concatenate([r0[2][::-1], ground])
    if r1 is not None:
        p, top, ground = np.concatenate([p, r1[0]]), np.concatenate([top, r1[1]]), np.concatenate([ground, r1[2]])
    if len(p) < 2:
        return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3), np.uint8)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    nl = np.column_stack([-t[:, 1], t[:, 0]])
    seg = np.diff(p, axis=0)
    seg /= np.linalg.norm(seg, axis=1, keepdims=True) + 1e-12
    stretch = np.ones(len(p))
    if len(p) > 2:
        cos_half = np.clip((seg[:-1] * seg[1:]).sum(1), -1, 1)
        stretch[1:-1] = np.minimum(1 / np.sqrt(np.clip((1 + cos_half) / 2, 1e-6, 1)), MITRE_MAX)
    half = width / 2 * stretch[:, None]
    L_, R_ = p + nl * half, p - nl * half
    # open underside where the deck stands clear of the ground, a solid embankment where it lies low (blend over 0.6 m of height)
    solid = np.clip((1.2 - (top - ground)) / 0.6, 0.0, 1.0)
    bottom = (top - THICKNESS_M) * (1 - solid) + (ground - EMBANKMENT_BELOW_M) * solid
    verts, faces, cols = [], [], []

    def v(xy, y):
        return (xy[0], y, -xy[1])

    def add(quad, rgb):
        k = len(verts)
        verts.extend(quad)
        faces.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])
        cols.extend([rgb] * 4)

    for k in range(len(p) - 1):
        a, b = k, k + 1
        add([v(L_[a], bottom[a]), v(L_[a], top[a]), v(L_[b], top[b]), v(L_[b], bottom[b])], SIDE_RGB)       # left side
        add([v(L_[a], top[a]), v(R_[a], top[a]), v(R_[b], top[b]), v(L_[b], top[b])], TOP_RGB[kind])        # top
        add([v(R_[a], bottom[a]), v(R_[b], bottom[b]), v(R_[b], top[b]), v(R_[a], top[a])], SIDE_RGB)       # right side
        add([v(L_[b], bottom[b]), v(R_[b], bottom[b]), v(R_[a], bottom[a]), v(L_[a], bottom[a])], UNDER_RGB)  # underside
    for k, sign in ((0, -1), (len(p) - 1, 1)):
        q = [v(L_[k], bottom[k]), v(L_[k], top[k]), v(R_[k], top[k]), v(R_[k], bottom[k])]
        add(q if sign > 0 else q[::-1], SIDE_RGB)
    return np.array(verts, float), np.array(faces, np.int64), np.array(cols, np.uint8)


def build_decks(bridges, terrain, water, under, region=None):
    """Plans and meshes of all bridges: a list of dicts (`id`, `kind`, `main`, `mid` local point, `mesh`, `plan`). A bridge
    that lies wholly outside `region` (a shapely box) is left out; one that crosses its border is cut at the border."""
    out = []
    for br in bridges:
        if region is not None:
            part = br["line"].intersection(region)
            parts = [g for g in shapely.get_parts(part) if g.geom_type == "LineString" and g.length >= 4.0]
            if not parts:
                continue
            br = {**br, "line": max(parts, key=lambda g: g.length)}
        pl = plan_deck(br, terrain, water, under, region)
        mid = br["line"].interpolate(0.5, normalized=True)
        out.append({"id": br["id"], "kind": br["kind"], "main": br["main"], "mid": (mid.x, mid.y), "plan": pl,
                    "footprint": br["line"].buffer(br["width"] / 2 + FOOTPRINT_GROW_M, cap_style="flat", join_style="round"),
                    "mesh": deck_mesh(pl, br["width"], br["kind"])})
    return out
