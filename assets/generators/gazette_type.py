"""Compose unoutlined ink for the gazette from the licensed project type (#1072)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "src/fonts/caelumpress"
SOURCE = ROOT / "assets/source/ui/typography_465/DejaVuSerif-Bold.ttf"


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(SOURCE), 36)
    for path in sorted((ROOT / "src/fonts/caelumsmall").glob("*.png")):
        letter = chr(int(path.stem, 16))
        left, _, right, _ = font.getbbox(letter)
        x = max(0, -left)
        width = max(round(font.getlength(letter)), right) + x
        image = Image.new("RGBA", (width, 48))
        ImageDraw.Draw(image).text((x, 36), letter, font=font, anchor="ls", fill="#371e11")
        image.save(OUT / path.name, compress_level=9)
    (OUT / "font.inf").write_bytes(b"FontHeight 12\nSpaceWidth 4\nKerning 0\nScale 4\n")


if __name__ == "__main__":
    build()
