"""The light model for the town scene: the parts of build.py, moved onto the scan by scan-fit.json. build_scan.py <work folder>
Writes site/cetatuia-light.glb (to look at) and light.npz in the work folder: triangles, colours and parts, the ground heights of the scan, the outline of the site."""
import sys, json, numpy as np, shapely
from scipy.ndimage import distance_transform_edt, grey_opening, gaussian_filter
import build, kit
from kit import parts, export, floating
from fit_scan import move
W = sys.argv[1]; FIT = {k: (np.array(c), np.array(q)) for k, (c, q) in json.load(open("scan-fit.json")).items()}


def relief(step=.5):
    """Ground heights from the scan, rows = y: the lowest surface that looks up in each cell; under the buildings, the nearest known ground. NaN outside the scan."""
    z = np.load(W + "/scan.npz"); v = z["X"].astype(float)[z["F"]]; n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); u = n[:, 2] > .75 * np.linalg.norm(n, axis=1); c = v[u].mean(1); x0, y0 = -64., -52.; nx, ny = 250, 232
    i, j = ((c[:, 0] - x0) / step).astype(int), ((c[:, 1] - y0) / step).astype(int); G = np.full((ny, nx), 99.); np.minimum.at(G, (j, i), c[:, 2]); G[G > 90] = np.nan; return x0, y0, step, G


if __name__ == "__main__":
    build.main_block(); build.towers(); build.annex(); build.long_house(); build.ring_houses(); [build.bastion(k) for k in build.BAST]; build.terraces()
    c0, g = FIT["all"]
    for k in list(parts):
        c, q = FIT.get(k, (np.zeros(3), np.zeros(10))); parts[k] = [(move(q, move(g, np.asarray(t, float).reshape(-1, 3), c0), c).reshape(-1, 3, 3), h) for t, h in parts[k]]
    export("site/cetatuia-light.glb")
