"""Compose unoutlined ink for the gazette from the licensed project type (#1072)."""
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = "src/fonts/caelumpress"
SOURCE = "assets/source/ui/typography_465/DejaVuSerif-Bold.ttf"


def generate(root=ROOT):
    font = ImageFont.truetype(str(root / SOURCE), 36)
    result = {}
    for path in sorted((root / "src/fonts/caelumsmall").glob("*.png")):
        letter = chr(int(path.stem, 16))
        left, _, right, _ = font.getbbox(letter)
        x = max(0, -left)
        width = max(round(font.getlength(letter)), right) + x
        image = Image.new("RGBA", (width, 48))
        ImageDraw.Draw(image).text((x, 36), letter, font=font, anchor="ls", fill="#371e11")
        buffer = BytesIO()
        image.save(buffer, format="PNG", compress_level=9)
        result[f"{OUT}/{path.name}"] = buffer.getvalue()
    result[f"{OUT}/font.inf"] = b"FontHeight 12\nSpaceWidth 4\nKerning 0\nScale 4\n"
    return result


if __name__ == "__main__":
    (ROOT / OUT).mkdir(parents=True, exist_ok=True)
    for name, data in generate().items():
        (ROOT / name).write_bytes(data)
