"""Link preview pictures: <folder>/ID.png (scripts/og-pics.mjs) to public/og/ID.jpg, 1200 x 630. JPEG, because the chat applications do not read AVIF.
Usage: uv run --no-project --with pillow python scripts/og-pack.py <folder>
"""
import sys
from pathlib import Path

from PIL import Image

out = Path(__file__).parent.parent / "public" / "og"
out.mkdir(exist_ok=True)
for f in sorted(Path(sys.argv[1]).glob("*.png")):
    Image.open(f).convert("RGB").resize((1200, 630), Image.LANCZOS).save(out / f"{f.stem}.jpg", quality=80, optimize=True, progressive=True)
print(len(list(out.glob("*.jpg"))), "pictures,", sum(f.stat().st_size for f in out.glob("*.jpg")) // 1024, "KB, largest", max(f.stat().st_size for f in out.glob("*.jpg")) // 1024, "KB")
