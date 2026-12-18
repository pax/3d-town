"""T03: profile pictures of lifts: the cable (routes.json) over the ground (the terrain layer of the tiles).
Usage (in pipeline/, shared environment): python ../scripts/trails/lift_profile.py RELEASE_DIR OUT_DIR [way/ID ...]
Without ids it draws every lift. The ground is read back from the tile meshes (20 m nodes, bilinear): a picture, not a measurement; the clearance
numbers of the record come from the terrain object of the build."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh

rel, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
manifest = json.loads((rel / "manifest.json").read_text(encoding="utf-8"))
routes = json.loads((rel / "routes.json").read_text(encoding="utf-8"))
cell = 20.0
grid = {}
for t in manifest["tiles"]["list"]:
    g = trimesh.load(rel / t["path"]).geometry.get("terrain")
    for x, y, z in np.asarray(g.vertices):
        k = (int(round(x / cell)), int(round(z / cell)))
        grid[k] = max(grid.get(k, -1e9), float(y))      # a skirt vertex lies under its border node: keep the highest


def ground(x, z):
    gx, gz = x / cell, z / cell
    i, j = np.floor(gx).astype(int), np.floor(gz).astype(int)
    fx, fz = gx - i, gz - j
    h = lambda a, b: np.array([grid.get((p, q), np.nan) for p, q in zip(a, b)])
    return (h(i, j) * (1 - fx) * (1 - fz) + h(i + 1, j) * fx * (1 - fz) + h(i, j + 1) * (1 - fx) * fz + h(i + 1, j + 1) * fx * fz)


wanted = sys.argv[3:] or [k for k, r in routes["routes"].items() if r["kind"] == "lift"]
for key in wanted:
    rec = routes["routes"][key]
    xyz = np.array(routes["lines"][str(rec["lines"][0])]["xyz"]).reshape(-1, 3)
    seg = np.hypot(np.diff(xyz[:, 0]), np.diff(xyz[:, 2]))
    s = np.concatenate([[0], np.cumsum(seg)])
    d = np.arange(0, s[-1] + 1, 5.0)
    gx, gz = np.interp(d, s, xyz[:, 0]), np.interp(d, s, xyz[:, 2])
    gy = ground(gx, gz)
    cy = np.interp(d, s, xyz[:, 1])
    fig, ax = plt.subplots(figsize=(11, 3.6))
    ax.fill_between(d, gy.min() - 30, gy, color="#7a8a5a", label="ground (tile mesh, 20 m)")
    ax.plot(d, cy, color="#c01ec0", lw=1.6, label="cable")
    ax.vlines(s, np.interp(s, d, gy), xyz[:, 1], color="#444", lw=1.2)
    ax.plot(s, xyz[:, 1], "o", color="#444", ms=3)
    k = int(np.nanargmin(cy - gy))
    ax.annotate(f"lowest {cy[k] - gy[k]:.1f} m (picture); record {rec['clearance_min_m']} m", (d[k], cy[k]), xytext=(0, 28), textcoords="offset points", arrowprops={"arrowstyle": "->"})
    ax.set_title(f"{key} {rec['lift']} {rec.get('name')}: {rec['len_m']} m, rise {rec['rise_m']} m, {len(s) - 2} supports; scene metres (y over origin)")
    ax.set_xlabel("distance along the cable (m)")
    ax.set_ylabel("height (m)")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(out / f"lift-{key.replace('/', '-')}.png", dpi=110)
    plt.close(fig)
    print(key, rec.get("name"), "ok")
