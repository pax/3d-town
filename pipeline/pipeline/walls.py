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


def tile_mesh(walls, terrain, clip_box):
    """Wall mesh of one tile or overview cell. `walls`: the dict of `build.wall_setup`; its `groups` are
    [(lines, height_m, thickness_m)], one for each pair of values (a way can have its own, brief 22)."""
    vs, fs, cs, k = [], [], [], 0
    for lines, h, t in walls.get("groups") or [(walls["lines"], walls["height_m"], walls["thickness_m"])]:
        pieces = wall_lines([(None, None, ln) for ln in lines], clip_box)
        v, f, c = wall_mesh(pieces, terrain, h, t, walls["rgb"], lines)
        vs.append(v), fs.append(f + k), cs.append(c)
        k += len(v)
    return np.concatenate(vs), np.concatenate(fs), np.concatenate(cs)
