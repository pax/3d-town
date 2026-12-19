"""Town walls: stone wall volumes along the OSM lines `barrier=city_wall` and `historic=citywalls|castle_wall`.

A wall is a ribbon of a fixed thickness and height that follows the ground: a station every `STEP_M` metres, the top at
the ground of the centre line plus `height_m`, the bottom `SINK_M` below the lower side. Three faces for each segment
(left side, top, right side), each with its own vertices so that the viewer shades the edges sharp. Closed at the ends of
a line, open where a tile cuts it. Numbers come from the `walls:` key of `town.yaml` (height, thickness, colour).
"""
import numpy as np
import shapely
import shapely.geometry
from shapely.geometry import LineString

STEP_M = 6.0        # distance between stations along the wall
SINK_M = 0.6        # the bottom lies this far under the lower side, so that no gap opens on a slope
MITRE_MAX = 2.0     # limit for the stretch of the offset at a bend
MIN_PIECE_M = 1.0
THIN_MAX_M = 4.0    # a closed ring or polygon with a mean width (2 A / P) up to this is a wall; a wider one stays a building


def is_thin(geom, max_width_m=THIN_MAX_M):
    """True when the polygon `geom` has a mean width 2 A / P of at most `max_width_m` (and more than 0)."""
    return geom.length > 0 and 0 < 2 * geom.area / geom.length <= max_width_m


def centreline(ring_line, max_width_m=THIN_MAX_M):
    """A wall mapped as a thin closed ring (two parallel lines and two end caps) becomes one line along its middle, so that the
    wall is not drawn twice (brief 22). `ring_line`: a closed LineString. Return it unchanged when it is not a thin ring."""
    c = np.asarray(ring_line.coords)
    if len(c) < 5 or not np.allclose(c[0], c[-1]):
        return ring_line
    pts = c[:-1]
    n = len(pts)
    width = 2 * shapely.geometry.Polygon(pts).area / ring_line.length
    if not 0 < width <= max_width_m:
        return ring_line
    seg = np.linalg.norm(np.roll(pts, -1, axis=0) - pts, axis=1)               # edge k joins pts[k] and pts[k + 1]
    mid = (pts + np.roll(pts, -1, axis=0)) / 2
    cand = [k for k in range(n) if seg[k] <= 2.5 * width]
    pairs = [(np.linalg.norm(mid[a] - mid[b]), a, b) for i, a in enumerate(cand) for b in cand[i + 1:]]
    if not pairs:
        return ring_line
    _d, a, b = max(pairs)
    chain_a = pts[a + 1:b + 1]
    chain_b = np.concatenate([pts[b + 1:], pts[:a + 1]])[::-1]
    def resample(ch, m):
        ln = LineString(ch)
        return np.array([ln.interpolate(f, normalized=True).coords[0] for f in np.linspace(0, 1, m)])
    m = 3 * max(len(chain_a), len(chain_b))
    mid_pts = (resample(chain_a, m) + resample(chain_b, m)) / 2
    return LineString(mid_pts).simplify(0.2)


def wall_lines(items, clip_box, blockers=None):
    """Lines of the walls inside `clip_box` (a shapely box), without the stretches that run through `blockers`
    (building footprints: a wall volume inside a house adds nothing). `items`: [(osm id, tags, LineString)]."""
    out = []
    for _oid, _tags, ln in items:
        g = ln.intersection(clip_box)
        if blockers is not None and not g.is_empty:
            g = g.difference(blockers)
        for part in shapely.get_parts(g):
            if part.geom_type == "LineString" and part.length >= MIN_PIECE_M:
                out.append(part)
    return out


def _stations(line):
    n = max(int(np.ceil(line.length / STEP_M)), 1)
    return np.array([line.interpolate(d).coords[0] for d in np.linspace(0, line.length, n + 1)])


def wall_mesh(lines, terrain, height_m, thickness_m, rgb, caps_of=None):
    """Scene vertices (N, 3), faces (M, 3) and colours (N, 3) of the walls. `lines`: LineStrings in local metres.
    `caps_of`: the uncut lines; an end that is also an end of one of them gets an end cap, a cut end stays open."""
    verts, faces = [], []
    ends = set()
    for ln in caps_of or lines:
        c = ln.coords
        ends |= {tuple(np.round(c[0], 3)), tuple(np.round(c[-1], 3))}

    def add(quad):
        k = len(verts)
        verts.extend(quad)
        faces.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])

    for ln in lines:
        p = _stations(ln)
        if len(p) < 2:
            continue
        t = np.gradient(p, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
        nl = np.column_stack([-t[:, 1], t[:, 0]])           # left normal
        # at a bend the offset stretches by 1 / cos(half angle), up to MITRE_MAX
        seg = np.diff(p, axis=0)
        seg /= np.linalg.norm(seg, axis=1, keepdims=True) + 1e-12
        stretch = np.ones(len(p))
        if len(p) > 2:
            cos_half = np.clip((seg[:-1] * seg[1:]).sum(1), -1, 1)
            stretch[1:-1] = np.minimum(1 / np.sqrt(np.clip((1 + cos_half) / 2, 1e-6, 1)), MITRE_MAX)
        half = thickness_m / 2 * stretch[:, None]
        L, R = p + nl * half, p - nl * half
        gl, gr = terrain.height(L[:, 0], L[:, 1]), terrain.height(R[:, 0], R[:, 1])
        top = terrain.height(p[:, 0], p[:, 1]) + height_m
        bottom = np.minimum(gl, gr) - SINK_M
        def v(xy, y):      # local (x, north) -> scene (x, up, -north)
            return (xy[0], y, -xy[1])
        for k in range(len(p) - 1):
            a, b = k, k + 1
            add([v(L[a], bottom[a]), v(L[a], top[a]), v(L[b], top[b]), v(L[b], bottom[b])])     # left side, faces left
            add([v(L[a], top[a]), v(R[a], top[a]), v(R[b], top[b]), v(L[b], top[b])])           # top, faces up
            add([v(R[a], bottom[a]), v(R[b], bottom[b]), v(R[b], top[b]), v(R[a], top[a])])     # right side, faces right
        for k, sign in ((0, -1), (len(p) - 1, 1)):                                              # end caps
            if tuple(np.round(p[k], 3)) in ends:
                a = [v(L[k], bottom[k]), v(L[k], top[k]), v(R[k], top[k]), v(R[k], bottom[k])]
                add(a if sign > 0 else a[::-1])
    if not verts:
        return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3), np.uint8)
    verts = np.array(verts, float)
    return verts, np.array(faces, np.int64), np.tile(np.array(rgb, np.uint8), (len(verts), 1))


RAMPART_DEFAULTS = {"top_m": 6.0, "slope_m": 10.0}
RAMPART_STEP_M = 6.0     # station step of a rampart line (`step_m` of the `walls:` block overrides it)


def _closed(ln):
    return len(ln.coords) > 3 and np.allclose(ln.coords[0], ln.coords[-1])


def _stations_step(line, step, corners=False):
    """Stations every `step` m. With `corners`, a vertex of the line that turns by more than 15 degrees is a station too,
    so that a bastion tip stays sharp instead of being cut between two stations."""
    n = max(int(np.ceil(line.length / step)), 1)
    d = list(np.linspace(0, line.length, n + 1))
    if corners:
        cd = []
        c = np.asarray(line.coords)
        cl = _closed(line)
        for k in range(0 if cl else 1, len(c) - 1 if not cl else len(c) - 1):
            a, b, e = c[k - 1 if k else len(c) - 2], c[k], c[k + 1]
            u, w = b - a, e - b
            nu, nw = np.linalg.norm(u), np.linalg.norm(w)
            if nu > 1e-9 and nw > 1e-9 and np.dot(u, w) / (nu * nw) < np.cos(np.radians(15.0)):
                dk = line.project(shapely.geometry.Point(b))
                cd.append(dk)
        # a step station close to a corner would get a skewed tangent: the corner replaces it
        d = [x for i, x in enumerate(d) if i in (0, len(d) - 1) or all(abs(x - k) > 0.4 * step for k in cd)]
        d = sorted(d + [k for k in cd if 0.5 < k < line.length - 0.5])
    if _closed(line):
        d = d[:-1]          # the seam station is not repeated
    return np.array([line.interpolate(x).coords[0] for x in d])


def outer_sign(parent, centre):
    """+1 when the left side of `parent` (a LineString) faces away from `centre` (x, y), else -1. The sign is the
    sum over the stations of (point - centre) . left normal, so that a bend round a bastion tip is judged as a whole (brief 90)."""
    p = _stations_step(parent, 2.0)
    if _closed(parent):
        t = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
    else:
        t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    nl = np.column_stack([-t[:, 1], t[:, 0]])
    return 1.0 if float(((p - np.asarray(centre)) * nl).sum()) >= 0 else -1.0


def _piece_sign(piece, parents, signs):
    """Outer sign of a (possibly cut) piece: the sign of its parent line, flipped when the piece runs against the parent."""
    mid = piece.interpolate(0.5, normalized=True)
    k = int(np.argmin([pl.distance(mid) for pl in parents]))
    par = parents[k]
    d = par.project(mid)
    if _closed(par):
        a = par.interpolate((d + 0.5) % par.length).coords[0]
        b = par.interpolate((d - 0.5) % par.length).coords[0]
    else:
        a = par.interpolate(min(d + 0.5, par.length)).coords[0]
        b = par.interpolate(max(d - 0.5, 0.0)).coords[0]
    dm = piece.project(mid)
    pa = piece.interpolate(min(dm + 0.5, piece.length)).coords[0]
    pb = piece.interpolate(max(dm - 0.5, 0.0)).coords[0]
    dot = (a[0] - b[0]) * (pa[0] - pb[0]) + (a[1] - b[1]) * (pa[1] - pb[1])
    return signs[k] * (1.0 if dot >= 0 else -1.0)


def rampart_mesh(lines, terrain, height_m, top_m, slope_m, face_rgb, earth_rgb, centre, caps_of=None, step_m=RAMPART_STEP_M):
    """Rampart profile (brief 90): at each station four points, the outer foot, the outer top, the inner top and the inner foot.
    The face is vertical (colour `face_rgb`), the top is flat at ground + `height_m` and `top_m` wide, the inner slope falls
    to the ground over `slope_m` (`earth_rgb`). The outer side is the side away from `centre`. A closed ring has no seam and no
    caps; an open end that is also an end of a line of `caps_of` gets an end cap. The bottom stays open (it lies in the ground)."""
    parents = list(caps_of or lines)
    signs = [outer_sign(pl, centre) for pl in parents]
    ends = set()
    for ln in parents:
        if not _closed(ln):
            c = ln.coords
            ends |= {tuple(np.round(c[0], 3)), tuple(np.round(c[-1], 3))}
    verts, cols, faces = [], [], []

    flip = False

    def add(quad, rgb):
        k = len(verts)
        verts.extend(quad)
        cols.extend([rgb] * len(quad))
        faces.extend([(k, k + 2, k + 1), (k, k + 3, k + 2)] if flip else [(k, k + 1, k + 2), (k, k + 2, k + 3)])

    for ln in lines:
        closed = _closed(ln)
        p = _stations_step(ln, step_m, corners=True)
        if len(p) < 2:
            continue
        q = np.vstack([p, p[:1]]) if closed else p
        seg = np.diff(q, axis=0)
        seg /= np.linalg.norm(seg, axis=1, keepdims=True) + 1e-12
        if closed:                                           # the tangent is the mean of the two unit segment directions
            t = np.roll(seg, 1, axis=0) + seg
        else:
            t = np.vstack([seg[:1], seg[:-1] + seg[1:], seg[-1:]])
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
        nl = np.column_stack([-t[:, 1], t[:, 0]])
        stretch = np.ones(len(p))
        if closed:
            cos_half = np.clip((np.roll(seg, 1, axis=0) * seg).sum(1), -1, 1)
            stretch = np.minimum(1 / np.sqrt(np.clip((1 + cos_half) / 2, 1e-6, 1)), MITRE_MAX)
        elif len(p) > 2:
            cos_half = np.clip((seg[:-1] * seg[1:]).sum(1), -1, 1)
            stretch[1:-1] = np.minimum(1 / np.sqrt(np.clip((1 + cos_half) / 2, 1e-6, 1)), MITRE_MAX)
        side = _piece_sign(ln, parents, signs)               # +1: the outer side is the left one
        inn = -(side * nl)                                   # inward normal
        flip = side > 0                                      # the quads below are wound to face right (south of an east line)
        ground = terrain.height(p[:, 0], p[:, 1])
        top = ground + height_m
        P_c = p + inn * (top_m * stretch)[:, None]
        P_d = p + inn * ((top_m + slope_m) * stretch)[:, None]
        foot = ground - SINK_M
        gd = terrain.height(P_d[:, 0], P_d[:, 1]) - SINK_M

        def v(xy, y):
            return (xy[0], y, -xy[1])
        n = len(p)
        for k in range(n if closed else n - 1):
            a, b = k, (k + 1) % n
            add([v(p[a], foot[a]), v(p[b], foot[b]), v(p[b], top[b]), v(p[a], top[a])], face_rgb)    # face, faces out
            add([v(p[a], top[a]), v(p[b], top[b]), v(P_c[b], top[b]), v(P_c[a], top[a])], earth_rgb)        # top, faces up
            add([v(P_c[a], top[a]), v(P_c[b], top[b]), v(P_d[b], gd[b]), v(P_d[a], gd[a])], earth_rgb)       # inner slope
        if not closed:
            for k, sign in ((0, -1), (n - 1, 1)):
                if tuple(np.round(p[k], 3)) in ends:
                    a = [v(p[k], foot[k]), v(p[k], top[k]), v(P_c[k], top[k]), v(P_d[k], gd[k])]
                    add(a if sign > 0 else a[::-1], earth_rgb)
    if not verts:
        return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3), np.uint8)
    return np.array(verts, float), np.array(faces, np.int64), np.array(cols, np.uint8)


def tile_mesh(walls, terrain, clip_box):
    """Wall mesh of one tile or overview cell. `walls`: the dict of `build.wall_setup`; its `groups` are
    [(lines, height_m, thickness_m)], one for each pair of values (a way can have its own, brief 22)."""
    vs, fs, cs, k = [], [], [], 0
    for lines, h, t in walls.get("groups") or [(walls["lines"], walls["height_m"], walls["thickness_m"])]:
        pieces = wall_lines([(None, None, ln) for ln in lines], clip_box)
        if walls.get("profile") == "rampart":
            v, f, c = rampart_mesh(pieces, terrain, h, walls["top_m"], walls["slope_m"], walls["rgb"], walls["earth_rgb"], walls["centre"],
                                   lines, walls["step_m"])
        else:
            v, f, c = wall_mesh(pieces, terrain, h, t, walls["rgb"], lines)
        vs.append(v), fs.append(f + k), cs.append(c)
        k += len(v)
    return np.concatenate(vs), np.concatenate(fs), np.concatenate(cs)
