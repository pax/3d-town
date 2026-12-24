"""Card pictures of the start page: the clay look, with COLOUR percent of the colour view at half saturation mixed in (default 0; owner, 2026-12-24).
Usage: uv run --no-project --with 'pillow>=11.3' python scripts/atlas-pack.py <folder with ID~clay.png and ID~col.png> [COLOUR] [output folder]
Two files for each card: ID.avif (at rest) and ID-c.avif (the full colour view, loaded on hover only).
A folder with `icons` in its name holds the cut-out miniatures of the country map (scripts/atlas-icons.mjs): they go to <output>/icons with their transparency.
"""
import sys
from pathlib import Path

from PIL import Image, ImageEnhance

src, share = Path(sys.argv[1]), int(sys.argv[2]) / 100 if len(sys.argv) > 2 else 0
out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).parent.parent / "public" / "atlas"
total = 0
if "icons" in src.name:
    (out / "icons").mkdir(exist_ok=True)
    for shot in sorted(src.glob("*~*.png")):
        name, look = shot.stem.split("~")
        pic = Image.open(shot).convert("RGBA")
        pic.thumbnail((320, 320), Image.LANCZOS)
        f = out / "icons" / (f"{name}.avif" if look == "clay" else f"{name}-c.avif")
        pic.save(f, quality=55, speed=3)
        total += f.stat().st_size
    print(f"{total // 1024} KB")
    sys.exit()
for clay in sorted(src.glob("*~clay.png")):
    name = clay.name.removesuffix("~clay.png")
    colour = ImageEnhance.Color(Image.open(src / f"{name}~col.png").convert("RGB")).enhance(0.5)
    for pic, f in ((Image.blend(Image.open(clay).convert("RGB"), colour, share), f"{name}.avif"), (Image.open(src / f"{name}~col.png").convert("RGB"), f"{name}-c.avif")):
        pic = pic.resize((round(pic.width / 1.5), round(pic.height / 1.5)), Image.LANCZOS)  # the shots have 1.5 pixels for each CSS pixel
        pic.save(out / f, quality=40, speed=3)
        total += (out / f).stat().st_size
print(f"{total // 1024} KB")
