#!/usr/bin/env python3
"""Brief 19, task A: three orthographic views of a sampled scan (.npz from check_landmark_scans.py sample).
  $PY -I scripts/scan_views.py <scan.npz> <out.png>
Panels: top view (x, z), side view (x, y), side view (z, y), and the histogram of the height y of the points."""
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = np.load(sys.argv[1])
p = d["pts"][::6]
fig, ax = plt.subplots(2, 2, figsize=(14, 12))
for a, (i, j, t) in zip(ax.ravel()[:3], [(0, 2, "top: x, z"), (0, 1, "side: x, y"), (2, 1, "side: z, y")]):
    a.hist2d(p[:, i], p[:, j], bins=400, cmap="gray_r", norm=matplotlib.colors.PowerNorm(0.4))
    a.set_aspect("equal")
    a.set_title(t)
ax[1, 1].hist(p[:, 1], bins=300)
ax[1, 1].set_title("histogram of y (up axis)")
ax[1, 1].set_yscale("log")
fig.tight_layout()
fig.savefig(sys.argv[2], dpi=60)
