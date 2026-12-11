#!/usr/bin/env python3
"""Brief 19, task A: plan height map of a sampled scan, in scan units (no fit). Max y per cell, and the slice at a chosen y.
  $PY -I scripts/scan_heightmap.py <scan.npz> <out.png> [cell]"""
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = np.load(sys.argv[1])
cell = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25
p = d["pts"]
a, b = p[:, 0], -p[:, 2]
a0, b0 = a.min(), b.min()
nx, ny = int((a.max() - a0) / cell) + 1, int((b.max() - b0) / cell) + 1
H = np.full((ny, nx), np.nan)
np.fmax.at(H, (((b - b0) / cell).astype(int), ((a - a0) / cell).astype(int)), p[:, 1])
fig, ax = plt.subplots(figsize=(13, 13 * ny / nx))
im = ax.imshow(H, origin="lower", extent=[a0, a.max(), b0, b.max()], cmap="turbo")
fig.colorbar(im, shrink=0.6, label="max y per cell (scan units)")
ax.set_xlabel("x (scan units)")
ax.set_ylabel("-z (scan units)")
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(sys.argv[2], dpi=70)
