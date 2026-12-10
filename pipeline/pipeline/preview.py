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


def render(tris, cols, bearing, pitch, path, title="", cull=True, size=(14, 10), focus=None):
    # `title` is kept for the log only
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
        zoom = (np.abs(centre[:, 0]) <= focus) & (np.abs(centre[:, 2]) <= focus)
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
    plt.imsave(path, img)
    log.info("preview %s (%d of %d faces)", path, len(t), len(tris))


def render_release(release_dir, out_dir, bearings=(30, 120, 210, 300), pitch=50):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tris, cols, _ = load_triangles(Path(release_dir) / "scene.glb")
    for b in bearings:
        render(tris, cols, b, pitch, out / f"view-{b:03d}.png", f"bearing {b}, pitch {pitch}")
    render(tris, cols, 0, 0, out / "plan.png", "plan view", size=(10, 10))
    for b in (30, 210):
        render(tris, cols, b, 40, out / f"zoom-{b:03d}.png", "zoom", focus=130)
