"""Build the release comparison and retained core district sheets from native street captures."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


SAMPLES = [
    ("Northwest", 24, (-15552, 10586, 90)),
    ("Northeast", 296, (11264, 13606, 270)),
    ("Southwest", 106, (-5280, -10214, 90)),
    ("Southeast", 288, (10656, -5530, 270)),
]
DISTRICTS = [
    "East residential", "Rail residential", "South residential west", "West lower",
    "South residential east", "West residential", "South residential centre", "North residential",
]


def crop_frame(path, dimensions):
    with Image.open(path) as frame:
        width, height = frame.size
        crop = frame.crop((width * .16, height * .20, width * .84, height * .82))
        return crop.resize(dimensions, Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--core", type=Path, help="Native captures of one representative house per retained MAP03 district")
    args = parser.parse_args()
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    bold = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 20)
    w, h = 420, 208
    size = (2 * w + 18, 44 + 4 * (h + 28))
    comparison = Image.new("RGB", size, "#202222")
    draw = ImageDraw.Draw(comparison)
    draw.text((8, 7), "Published 5.18.30", font=bold, fill="white")
    draw.text((w + 12, 7), "Restored house entrances", font=bold, fill="white")
    for i, (label, unit, point) in enumerate(SAMPLES):
        y = 42 + i * (h + 28)
        before = args.before / ("point-" + "-".join(map(str, point)) + ".png")
        after = args.after / f"view-{unit}-222-0.png"
        for j, path in enumerate((before, after)):
            comparison.paste(crop_frame(path, (w, h)), (6 + j * (w + 6), y))
        draw.text((8, y + h + 2), f"{label} neighbourhood    UH03{unit:03}", font=font, fill="white")
    comparison.save(args.output, quality=88, optimize=True)
    if args.core:
        sheet = Image.new("RGB", size, "#202222")
        draw = ImageDraw.Draw(sheet)
        draw.text((8, 7), "Barracas al Sud    MAP03 residential districts", font=bold, fill="white")
        for unit, district in enumerate(DISTRICTS):
            x, y = 6 + (unit % 2) * (w + 6), 42 + (unit // 2) * (h + 28)
            sheet.paste(crop_frame(args.core / f"view-{unit}-205-0.png", (w, h)), (x, y))
            draw.text((x + 2, y + h + 2), f"{district}    CAH{unit:03}", font=font, fill="white")
        sheet.save(args.output.with_name("map03-street-views.jpg"), quality=88, optimize=True)


if __name__ == "__main__":
    main()
