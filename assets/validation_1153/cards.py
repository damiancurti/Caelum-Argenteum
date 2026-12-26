"""Typeset private Spanish review panels using local Windows fonts only."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import os

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
INK, MUTED, GOLD, PAPER = "#f5e6ca", "#b2c8c5", "#e6b975", "#142022"


@lru_cache(None)
def font(face, size):
    return ImageFont.truetype(str(FONTS / (face + ".ttf")), size)


def png(image):
    buf = BytesIO()
    image.save(buf, format="PNG", compress_level=2)
    return buf.getvalue()


def fit(draw, xy, text, width, face, size, color):
    while size > 15 and font(face, size).getlength(text) > width:
        size -= 1
    assert font(face, size).getlength(text) <= width, text
    draw.text(xy, text, font=font(face, size), fill=color, anchor="lt")


def paragraph(draw, y, text, height, color=INK):
    for size in range(27, 20, -1):
        face = font("georgia", size)
        lines = [""]
        for word in text.split():
            candidate = (lines[-1]+" "+word).strip()
            if face.getlength(candidate) > 618:
                lines.append(word)
            else:
                lines[-1] = candidate
        if len(lines) * (size+8) <= height:
            break
    else:
        raise ValueError("Panel overflow: " + text)
    for line in lines:
        draw.text((50, y), line, font=face, fill=color, anchor="la")
        y += size+8


def card(number, title, entry):
    image = Image.new("RGB", (720, 820), PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 3, 820), fill="#ab8554")
    draw.line((13, 0, 13, 820), fill="#58472f")
    draw.line((50, 74, 670, 74), fill="#876b44")
    draw.polygon([(351, 74), (360, 68), (369, 74), (360, 80)], fill=GOLD)
    label = 9 if number == 59 else number
    fit(draw, (50, 34), "C A E L U M    /    B E S T I A R I O", 450, "segoeuib", 18, GOLD)
    fit(draw, (566, 30), f"{label:02}   /   58", 105, "georgia", 23, GOLD)
    fit(draw, (48, 102), title, 620, "georgiab", 46, INK)
    fit(draw, (50, 164), entry["tradition"], 620, "georgiai", 24, MUTED)
    fit(draw, (50, 224), entry["label"].upper(), 620, "segoeuib", 20, GOLD)
    paragraph(draw, 254, entry["description"], 175)
    draw.line((50, 450, 670, 450), fill="#5a5a42")
    fit(draw, (50, 476), "MODELO ANTERIOR" if number == 59 else "EN EL MODELO 3D", 620, "segoeuib", 20, GOLD)
    paragraph(draw, 506, entry["prior"] if number == 59 else entry["comparison"], 140)
    draw.line((50, 666, 670, 666), fill="#5a5a42")
    fit(draw, (50, 688), entry["credit"], 620, "segoeui", 21, MUTED)
    fit(draw, (50, 748), "V    Comparar los dos Mikilos" if label == 9 else "M    Volver al Mikilo", 420, "segoeuib", 21, GOLD)
    fit(draw, (512, 748), "H    Ocultar ficha", 158, "segoeui", 21, INK)
    return png(image)


def legend():
    image = Image.new("RGB", (780, 100), PAPER)
    draw = ImageDraw.Draw(image)
    draw.line((0, 1, 780, 1), fill="#ab8554", width=2)
    for i, (key, label) in enumerate([("↑ ↓", "Ficha"), ("← →", "Girar"), ("Enter", "Acercar"),
                                      ("Espacio", "Pose"), ("T", "Giro continuo"), ("R", "Restaurar")]):
        x, y = 32+(i%3)*245, 18+40*(i//3)
        fit(draw, (x, y), key, 90, "segoeuib", 22, GOLD)
        fit(draw, (x+99, y), label, 145, "segoeui", 22, INK)
    return png(image)
