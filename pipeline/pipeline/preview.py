"""Offscreen preview of a release: numpy z-buffer rasteriser, back faces culled.

Culling is deliberate: a face with a wrong winding shows as a hole, so inverted faces are visible.
"""
import logging
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh

log = logging.getLogger("pipeline")
logging.getLogger("matplotlib").setLevel(logging.WARNING)
LIGHT = np.array([-0.45, 0.8, 0.35])
LIGHT /= np.linalg.norm(LIGHT)


def load_triangles(glb):
    scene = trimesh.load(glb)
    tris, cols, names = [], [], []
    for name, g in scene.geometry.items():
        v, f = np.asarray(g.vertices), np.asarray(g.faces)
        c = np.asarray(g.visual.vertex_colors)[:, :3] / 255.0
        c = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)   # COLOR_0 is linear: show sRGB
        tris.append(v[f])
        cols.append(c[f].mean(axis=1))
        names += [name] * len(f)
    return np.concatenate(tris), np.concatenate(cols), np.array(names)


def render(tris, cols, bearing, pitch, path, title="", cull=True, size=(14, 10), focus=None, focus_at=(0.0, 0.0), lines=None, line_px=3):
    # `title` is kept for the log only. `focus_at` (x, z): the centre of the `focus` window. `lines`: [(points (N, 3) in scene axes, rgb)], drawn over the
    # picture on the terrain, hidden where a ridge stands before them (a depth test against the triangles, with a bias that covers the coarse terrain).
    b, p = np.radians(bearing), np.radians(pitch)
    up = np.array([0, 1.0, 0])
    fwd = np.sin(p) * np.array([np.sin(b), 0, -np.cos(b)]) - np.cos(p) * up
    right = np.cross(fwd, up)
    if np.linalg.norm(right) < 1e-6:
        right = np.array([np.sin(b + np.pi / 2), 0, -np.cos(b + np.pi / 2)])
    right /= np.linalg.norm(right)
    cam_up = np.cross(right, fwd)
    zoom = None
    if focus:     # frame the view on triangles within +-focus metres of the origin (x, z)
        centre = tris.mean(axis=1)
        zoom = (np.abs(centre[:, 0] - focus_at[0]) <= focus) & (np.abs(centre[:, 2] - focus_at[1]) <= focus)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1)
    ok = ln > 1e-9
    n[ok] /= ln[ok, None]
    visible = ok & ((n @ fwd) < 0 if cull else True)
    shade = 0.5 + 0.5 * np.clip(n @ LIGHT, 0, 1)
    t, c = tris[visible], cols[visible] * shade[visible, None]
    sx, sy, dz = t @ right, t @ cam_up, t @ fwd
    W, H = int(size[0] * 100), int(size[1] * 100)
    fr = zoom[visible] if zoom is not None else slice(None)
    x0, x1, y0, y1 = sx[fr].min(), sx[fr].max(), sy[fr].min(), sy[fr].max()
    k = min(W / (x1 - x0), H / (y1 - y0)) * 0.98
    px = (sx - (x0 + x1) / 2) * k + W / 2
    py = H / 2 - (sy - (y0 + y1) / 2) * k
    img = np.zeros((H, W, 3), np.float32) + np.array([0.957, 0.945, 0.918], np.float32)
    zbuf = np.full((H, W), np.inf, np.float32)
    for i in range(len(t)):
        X, Y, Z = px[i], py[i], dz[i]
        ax0, ax1 = max(int(np.floor(X.min())), 0), min(int(np.ceil(X.max())), W - 1)
        ay0, ay1 = max(int(np.floor(Y.min())), 0), min(int(np.ceil(Y.max())), H - 1)
        if ax1 < ax0 or ay1 < ay0:
            continue
        gx, gy = np.meshgrid(np.arange(ax0, ax1 + 1) + 0.5, np.arange(ay0, ay1 + 1) + 0.5)
        den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
        if abs(den) < 1e-9:
            continue
        l0 = ((Y[1] - Y[2]) * (gx - X[2]) + (X[2] - X[1]) * (gy - Y[2])) / den
        l1 = ((Y[2] - Y[0]) * (gx - X[2]) + (X[0] - X[2]) * (gy - Y[2])) / den
        l2 = 1 - l0 - l1
        inside = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
        z = l0 * Z[0] + l1 * Z[1] + l2 * Z[2]
        sub = zbuf[ay0:ay1 + 1, ax0:ax1 + 1]
        win = inside & (z < sub)
        sub[win] = z[win]
        img[ay0:ay1 + 1, ax0:ax1 + 1][win] = np.clip(c[i], 0, 1)
    for pts, rgb in lines or []:
        draw_line(img, zbuf, pts, rgb, (right, cam_up, fwd), (x0, x1, y0, y1, k, W, H), line_px)
    plt.imsave(path, img)
    log.info("preview %s (%d of %d faces)", path, len(t), len(tris))


LINE_DEPTH_BIAS_M = 12.0        # a line lies on the 20 m terrain; the overview terrain has 40 m cells and can stand this far above it


def draw_line(img, zbuf, pts, rgb, axes, frame, width):
    """Draw a polyline (points in scene axes) as `width` pixel squares, every 2 px, where its depth is not behind the triangles."""
    right, cam_up, fwd = axes
    x0, x1, y0, y1, k, W, H = frame
    pts = np.asarray(pts, float)
    dense = np.concatenate([a + (b - a) * np.linspace(0, 1, max(int(np.linalg.norm((b - a) @ np.array([right, cam_up]).T) * k / 2) + 1, 2), endpoint=False)[:, None]
                            for a, b in zip(pts[:-1], pts[1:])] + [pts[-1:]])
    px = ((dense @ right) - (x0 + x1) / 2) * k + W / 2
    py = H / 2 - ((dense @ cam_up) - (y0 + y1) / 2) * k
    dz = dense @ fwd
    r = width // 2
    for ix, iy, z in zip(px.astype(int), py.astype(int), dz):
        if r <= ix < W - r and r <= iy < H - r and z <= zbuf[iy, ix] + LINE_DEPTH_BIAS_M:
            img[iy - r:iy + r + 1, ix - r:ix + r + 1] = np.asarray(rgb, np.float32)


def render_release(release_dir, out_dir, bearings=(30, 120, 210, 300), pitch=50):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tris, cols, _ = load_triangles(Path(release_dir) / "scene.glb")
    for b in bearings:
        render(tris, cols, b, pitch, out / f"view-{b:03d}.png", f"bearing {b}, pitch {pitch}")
    render(tris, cols, 0, 0, out / "plan.png", "plan view", size=(10, 10))
    for b in (30, 210):
        render(tris, cols, b, 40, out / f"zoom-{b:03d}.png", "zoom", focus=130)


MARK_RGB = {"red": (0.85, 0.1, 0.1), "blue": (0.1, 0.25, 0.9), "yellow": (0.95, 0.8, 0.05), "orange": (0.95, 0.5, 0.05), "green": (0.1, 0.6, 0.2),
            "white": (1.0, 1.0, 1.0), "black": (0.05, 0.05, 0.05)}
PISTE_RGB = {"novice": (0.1, 0.25, 0.9), "easy": (0.1, 0.25, 0.9), "intermediate": (0.85, 0.1, 0.1), "advanced": (0.05, 0.05, 0.05),
             "expert": (0.05, 0.05, 0.05), "freeride": (0.05, 0.05, 0.05)}
LIFT_RGB = (0.75, 0.1, 0.75)
SLOPES_WINDOW_M = 1100.0


def route_lines(routes):
    """The lines of `routes.json` as [(points (N, 3) scene axes, rgb)]: a hiking line in the mark colour of its first route, a piste line
    in the colour of its difficulty, a lift cable in magenta (the viewer draws them differently; this is a check picture). Hiking first, so that a piste lies over it."""
    out = []
    for kind in ("hiking", "bike", "piste", "lift"):
        for line in routes["lines"].values():
            if line["kind"] != kind:
                continue
            first = routes["routes"][line["routes"][0]]
            if kind in ("hiking", "bike"):
                rgb = MARK_RGB.get((first.get("mark") or {}).get("colour"), (0.4, 0.4, 0.4))
            else:
                rgb = PISTE_RGB.get(first.get("difficulty"), (0.4, 0.4, 0.4)) if kind == "piste" else LIFT_RGB
            out.append((np.array(line["xyz"], float).reshape(-1, 3), rgb))
    return out


def render_area(release_dir, out_dir, bearings=(180, 0), pitch=60):
    """Previews of an area release (schema 2 with `routes.json`): the overview, with the route lines drawn over it. Pictures: `plan.png`
    (from above), `view-<bearing>.png` (oblique), and `resort.png` (the window round the resort of the `routes.json` lifts)."""
    import json
    rel, out = Path(release_dir), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tris, cols, _ = load_triangles(rel / "overview.glb")
    if (rel / "overview-terrain.bin").exists():      # scene contract v2.36: the terrain is a height grid, white as the overview pieces were
        from .overview_grid import unpack
        from .terrain import Terrain
        g = unpack((rel / "overview-terrain.bin").read_bytes())
        v, f, _c = Terrain((g["half"], g["half_y"]), g["cell"], g["h"], 0.0).mesh((255, 255, 255))
        tris, cols = np.concatenate([v[f], tris]), np.concatenate([np.ones((len(f), 3)), cols])
    routes = json.loads((rel / "routes.json").read_text(encoding="utf-8"))
    lines = route_lines(routes)
    render(tris, cols, 0, 0, out / "plan.png", "plan view", size=(12, 12), lines=lines)
    for b in bearings:
        render(tris, cols, b, pitch, out / f"view-{b:03d}.png", f"bearing {b}, pitch {pitch}", lines=lines)
    piste = np.concatenate([p[:, [0, 2]] for p, c in lines if c in PISTE_RGB.values()] or [np.zeros((1, 2))])
    at = (float(piste[:, 0].mean()), float(piste[:, 1].mean()))      # the slopes: a window round the middle of the piste lines
    render(tris, cols, 180, pitch, out / "slopes.png", "slopes with lines", focus=SLOPES_WINDOW_M, focus_at=at, lines=lines)
    render(tris, cols, 180, pitch, out / "slopes-bare.png", "slopes, no lines", focus=SLOPES_WINDOW_M, focus_at=at)
    return out
