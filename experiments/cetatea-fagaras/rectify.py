"""Pictures of the reference views laid on a plane of the plan, in metres: for reading paths and windows.
rectify.py ground <picture folder> <out folder> <view>...   the ground (z = 0), 5 px a metre, north up, with a 20 m grid
The pictures are for measuring only: do not publish the results."""
import os, sys, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates
from fit import project
from measure import CAM


def sample(src, view, ref, X):
    """X: (h, w, 3) points in the model -> the colours of the picture there. src: folder of the full pictures and their names (ref/index.txt)."""
    full, k = src[view]; a = np.asarray(Image.open(full).convert("RGB")); small = Image.open(os.path.join(ref, view + ".jpg")).size; s = a.shape[1] / small[0]
    q = project(CAM[view], X.reshape(-1, 3)) * s
    return np.stack([map_coordinates(a[..., c].astype(float), [q[:, 1], q[:, 0]], order=1, cval=255) for c in range(3)], 1).reshape(X.shape).astype(np.uint8)


def sources(ref, pictures):
    out = {}
    for line in open(os.path.join(ref, "index.txt")):
        i, _, name = line.rstrip("\n").split("\t"); out[i] = (os.path.join(pictures, name), i)
    return out


PICTURES = "/Users/pax/xdev/l/3d-town/tmp/images/cetatea-fagaras"


def ground(ref, out, view, x0=-130, x1=140, y0=-115, y1=130, k=5):
    X, Y = np.meshgrid(np.arange(x0, x1, 1 / k), np.arange(y1, y0, -1 / k)); im = Image.fromarray(sample(sources(ref, PICTURES), view, ref, np.stack([X, Y, 0 * X], -1))); d = ImageDraw.Draw(im)
    for x in range(-120, 141, 20): d.line([((x - x0) * k, 0), ((x - x0) * k, 10)], fill=(255, 255, 0), width=2); d.text(((x - x0) * k - 8, 14), str(x), fill=(255, 255, 0))
    for y in range(-100, 131, 20): d.line([(0, (y1 - y) * k), (10, (y1 - y) * k)], fill=(255, 255, 0), width=2); d.text((14, (y1 - y) * k - 5), str(y), fill=(255, 255, 0))
    im.save(os.path.join(out, "ground-%s.jpg" % view), quality=90)


if __name__ == "__main__":
    if sys.argv[1] == "ground":
        for v in sys.argv[4:]: ground(sys.argv[2], sys.argv[3], v)
