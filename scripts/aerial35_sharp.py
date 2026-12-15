"""Estimate the effective resolution of an image sample. For factor k: downsample by k (box), upsample back (bicubic),
RMS difference of luminance against the original, over the whole image. A flat curve up to k means the detail finer than
k pixels is absent. Also print the median gradient magnitude. Usage: sharp.py image.png pixel_m"""
import sys
import numpy as np
from PIL import Image
im = Image.open(sys.argv[1]).convert("L")
px = float(sys.argv[2])
a = np.asarray(im, float)
w, h = im.size
print(f"{sys.argv[1]}: {w}x{h} px at {px} m; mean L {a.mean():.1f}, std {a.std():.1f}")
for k in (1.5, 2, 3, 4, 6, 8):
    sw, sh = int(w / k), int(h / k)
    b = np.asarray(im.resize((sw, sh), Image.BOX).resize((w, h), Image.BICUBIC), float)
    print(f"  k={k:<4} ({px*k:.2f} m): RMS diff {np.sqrt(((a-b)**2).mean()):.2f}")
