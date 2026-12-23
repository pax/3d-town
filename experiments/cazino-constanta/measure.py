"""Rectify a solved photo onto an upright plane of the building: measure.py <picture folder> <view> <x|y> <plane value> <from> <to> <z0> <z1> <px per m> <out.png>. The grid gives metres of the frame of fit.py.
Heights and widths in build.py were read from these pictures. Measuring only: do not publish them."""
import sys, numpy as np, fit
Z = np.load("fit.npz"); C, X, V, N, SZ = Z["C"], Z["X"], list(Z["views"]), list(Z["names"]), Z["size"]


def pix(v, p): i = V.index(v); return fit.project(C[i], np.asarray(p, float), SZ[i])


def ray(v, uv):
    """Camera point and direction of a pixel (the small lens term is left out)."""
    i = V.index(v); c = C[i]; x, y = (uv[0] - SZ[i][0] / 2) / SZ[i][0], (uv[1] - SZ[i][1] / 2) / SZ[i][0]; x, y = (x - c[7]) / c[6], (y - c[8]) / c[6]; r = c[5]; x, y = x * np.cos(r) + y * np.sin(r), -x * np.sin(r) + y * np.cos(r); a, p = c[3], c[4]; h = np.cos(p) - y * np.sin(p); z = -np.sin(p) - y * np.cos(p); return c[:3], np.array([x * np.cos(a) + h * np.sin(a), -x * np.sin(a) + h * np.cos(a), z])


def level(v, uv, z): o, d = ray(v, uv); return (o + d * (z - o[2]) / d[2])[:2]


def rectify(folder, v, ax, c, a, b, z0, z1, k, out, n=None):
    from PIL import Image, ImageDraw
    from scipy.ndimage import map_coordinates
    im = np.array(Image.open("%s/%s.png" % (folder, v[1:])).convert("RGB"), float); A, B = np.meshgrid(np.linspace(a, b, int(abs(b - a) * k)), np.linspace(z1, z0, int((z1 - z0) * k)))
    p = np.stack([np.full_like(A, c), A, B] if ax == "x" else [A, np.full_like(A, c), B], -1); q, _ = pix(v, p); o = np.stack([map_coordinates(im[..., j], [q[..., 1], q[..., 0]], order=1) for j in range(3)], -1); im = Image.fromarray(np.uint8(o)); d = ImageDraw.Draw(im, "RGBA"); s = np.sign(b - a)
    for m in np.arange(np.ceil(min(a, b)), max(a, b) + .01): u = (m - a) * k * s; d.line([(u, 0), (u, im.height)], fill=(255, 0, 0, 170 if m % 5 == 0 else 60)); d.text((u + 2, im.height - 14), "%g" % m, fill=(255, 0, 0), font_size=13)
    for m in np.arange(np.ceil(z0), z1 + .01): u = (z1 - m) * k; d.line([(0, u), (im.width, u)], fill=(255, 0, 0, 170 if m % 5 == 0 else 60)); d.text((2, u), "%g" % m, fill=(255, 0, 0), font_size=13)
    im.save(out)


if __name__ == "__main__": a = sys.argv; rectify(a[1], a[2], a[3], *map(float, a[4:10]), a[10])
