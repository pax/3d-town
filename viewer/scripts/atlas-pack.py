"""Card pictures of the start page: the clay look, with COLOUR percent of the colour view at half saturation mixed in (default 0; owner, 2026-12-24).
Usage: uv run --no-project --with 'pillow>=11.3' python scripts/atlas-pack.py <folder with ID~clay.png and ID~col.png> [COLOUR] [output folder]
"""
import sys
from pathlib import Path

from PIL import Image, ImageEnhance

src, share = Path(sys.argv[1]), int(sys.argv[2]) / 100 if len(sys.argv) > 2 else 0
out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).parent.parent / "public" / "atlas"
total = 0
for clay in sorted(src.glob("*~clay.png")):
    name = clay.name.removesuffix("~clay.png")
    colour = ImageEnhance.Color(Image.open(src / f"{name}~col.png").convert("RGB")).enhance(0.5)
    pic = Image.blend(Image.open(clay).convert("RGB"), colour, share)
    pic = pic.resize((round(pic.width / 1.5), round(pic.height / 1.5)), Image.LANCZOS)  # the shots have 1.5 pixels for each CSS pixel
    pic.save(out / f"{name}.avif", quality=40, speed=3)
    total += (out / f"{name}.avif").stat().st_size
print(f"{total // 1024} KB")
