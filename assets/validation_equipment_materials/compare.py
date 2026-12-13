"""Lay out matched crops of the two native capture directories for the artist."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PANELS = (
    ("Espada", "Acero y guarda", "sword", (310, 240, 649, 519)),
    ("Carabina", "Hierro y nogal", "carbine", (545, 225, 809, 515)),
    ("Armadura ligera", "Cuero", "leather", (600, 281, 915, 577)),
    ("Armadura pesada", "Acero", "plate", (594, 282, 923, 578)),
    ("Túnica", "Tejido", "robe", (604, 280, 914, 562)),
    ("Armadura pesada", "Incrustaciones de nivel III", "gilded", (599, 282, 918, 573)),
)


def font(size, bold=False):
    return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)


def compare(previous, current, destination):
    sheet = Image.new("RGB", (1440, 1102), (28, 30, 31))
    draw = ImageDraw.Draw(sheet)
    draw.text((22, 12), "Armas y armaduras", font=font(34, True), fill="#f0eadc")
    draw.text((25, 61), "Capturas de GZDoom 4.14.2 con la misma luz, pose y cámara",
              font=font(20), fill="#c7c7bc")
    for index, (title, material, name, box) in enumerate(PANELS):
        x = 24 + index % 2 * 710
        y = 107 + index // 2 * 329
        draw.text((x, y), title + "  /  " + material, font=font(22, True), fill="#e7ddcb")
        for column, (folder, label, color) in enumerate(((previous, "Prueba anterior", "#bcbcb0"),
                                                          (current, "Acabado actual", "#e5c994"))):
            with Image.open(folder / (name + ".png")) as source:
                if source.size != (1520, 825):
                    raise ValueError(f"The capture area for {name} requires a 1520 by 825 frame")
                crop = source.convert("RGB").crop(box)
            crop.thumbnail((331, 244), Image.Resampling.LANCZOS)
            left = x + column*343 + (331-crop.width)//2
            sheet.paste(crop, (left, y+59))
            draw.text((left, y+33), label, font=font(17), fill=color)
    sheet.save(destination, quality=93, subsampling=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("previous", "current", "destination"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    compare(args.previous, args.current, args.destination)
