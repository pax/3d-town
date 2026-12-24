"""Card pictures of the start page: 75 % clay look + 25 % of the colour view at half saturation (owner, 2026-12-24).
Usage: uv run --no-project --with 'pillow>=11.3' python scripts/atlas-pack.py <folder with ID~clay.png and ID~col.png>
"""
import sys
from pathlib import Path

from PIL import Image, ImageEnhance

src, out = Path(sys.argv[1]), Path(__file__).parent.parent / "public" / "atlas"
total = 0
for clay in sorted(src.glob("*~clay.png")):
    name = clay.name.removesuffix("~clay.png")
    colour = ImageEnhance.Color(Image.open(src / f"{name}~col.png").convert("RGB")).enhance(0.5)
    pic = Image.blend(Image.open(clay).convert("RGB"), colour, 0.25)
    pic = pic.resize((round(pic.width / 1.5), round(pic.height / 1.5)), Image.LANCZOS)  # the shots have 1.5 pixels for each CSS pixel
    pic.save(out / f"{name}.avif", quality=40, speed=3)
    total += (out / f"{name}.avif").stat().st_size
print(f"{total // 1024} KB")
