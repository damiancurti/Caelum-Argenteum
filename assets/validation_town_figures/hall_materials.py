"""Procedural woodwork and lettering for the local wardrobe exhibition."""

from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[1] / "source/ui/typography_465"
TITLES = [
    "ALMACÉN",
    "ARMAS BLANCAS",
    "ARMAS DE FUEGO",
    "JOYERÍA",
    "ARMADURAS",
    "ARCANOS",
    "BIBLIOTECA",
    "SASTRERÍA",
    "TESTIGOS",
    "ALQUILERES",
    "ARENA",
    "ESPÍRITU",
    "GUÍA ESPIRITUAL",
    "LA LUNA",
]
CUTS = [
    ["Delantal crudo", "Poncho terracota", "Blusón verde"],
    ["Cuero curtido", "Chaleco granate", "Coleto oscuro"],
    ["Abrigo de campaña", "Chaleco azul", "Coleto de suela"],
    ["Verde petróleo", "Vestido ciruela", "Levita violeta"],
    ["Jubón acolchado", "Delantal reforzado", "Coleto de armero"],
    ["Manto índigo", "Túnica de jade", "Levita bordó"],
    ["Levita azul tinta", "Chal de lana", "Chaleco oliva"],
    ["Chaleco de paño", "Delantal frambuesa", "Vestido añil"],
    ["Poncho colorado", "Blusón de camino", "Abrigo de viaje"],
    ["Levita azul", "Vestido berenjena", "Chaleco verde"],
    ["Coleto colorado", "Jubón de gala", "Levita de gala"],
    ["Manto celeste", "Túnica lila", "Poncho de agua"],
    ["Abrigo de noche", "Manto de salvia", "Morral violeta"],
    ["Media luna", "Diadema de rayos", "Eclipse doble"],
]
STYLES = ["Filete porteño", "Nogal y bronce", "Luna de plata"]
TAU = 2 * pi


@lru_cache(None)
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("DejaVuSerif-Bold.ttf" if bold else "DejaVuSerif.ttf")), size
    )


def text(d, p, label, size, limit, ink, bold=False, shadow="#100902"):
    while font(size, bold).getlength(label) > limit:
        size -= 1
    f = font(size, bold)
    x, y = p
    bounds = d.textbbox((0, 0), label, font=f)
    xx = x - (bounds[0] + bounds[2]) / 2
    yy = y - (bounds[1] + bounds[3]) / 2
    if shadow:
        d.text((xx + 1, yy + 2), label, font=f, fill=shadow)
    d.text((xx, yy), label, font=f, fill=ink)


def surface(size, base, grain=0, glow=0, seed=1060):
    # Generate materials at native resolution. No screenshots or external art.
    w, h = size
    y, x = np.indices((h, w))
    rng = np.random.default_rng(seed)
    wave = y + 0.9 * np.sin(0.035 * x + 0.14 * y) + 0.7 * np.sin(0.053 * x)
    shade = 1 + grain * (
        0.06 * np.sin(0.48 * wave)
        + 0.04 * np.cos(1.7 * wave)
        + 0.12 * np.sin(0.119 * wave)
    )
    shade += glow * (1 - ((x - w / 2) / (w / 2)) ** 2 - ((y - h / 2) / (h / 2)) ** 2)
    shade += rng.normal(0, 0.037, (h, w))
    return Image.fromarray(np.clip(shade[..., None] * base, 0, 255).astype("uint8"))


def star(d, x, y, r, c, n=4, inner=0.28):
    d.polygon(
        [
            (
                x + cos(i * pi / n) * r * (inner if i % 2 else 1),
                y + sin(i * pi / n) * r * (inner if i % 2 else 1),
            )
            for i in range(n * 2)
        ],
        fill=c,
    )


def disk(d, x, y, r, c, stroke=None, width=1):
    d.ellipse((x - r, y - r, x + r, y + r), fill=c, outline=stroke, width=width)


def curl(d, x, y, dx, dy, c, light):
    for i in range(2):
        a = x + dx * (15 + 24 * i)
        b = y + dy * (6 if i == 0 else 0)
        t = np.linspace(-pi / 2, pi * 1.85, 40)
        d.line(
            [
                (a + dx * r * cos(u), b + dy * r * sin(u))
                for r, u in zip(np.linspace(10, 1, len(t)), t)
            ],
            fill=c,
            width=3,
        )
    d.line(
        [
            (x, y + dy * 16),
            (x + dx * 14, y + dy * 18),
            (x + dx * 34, y + dy * 14),
            (x + dx * 58, y),
        ],
        fill=light,
        width=2,
    )
    d.polygon(
        [
            (x + dx * 38, y + dy * 13),
            (x + dx * 49, y + dy * 4),
            (x + dx * 78, y - dy * 3),
            (x + dx * 62, y + dy * 6),
        ],
        fill=c,
    )


@lru_cache(None)
def blank(style):
    ink, trim, light, face = [
        ("#fff1bb", "#c38d42", "#ffe3a1", "#822b20"),
        ("#ffeac0", "#bc8544", "#ffcd75", "#392015"),
        ("#eaf6ff", "#94b8cb", "#e2f6ff", "#273653"),
    ][style]
    panel = surface(
        (512, 176),
        [(12, 55, 53), (76, 38, 18), (21, 30, 58)][style],
        int(style == 1),
        0.28,
    ).convert("RGBA")
    d = ImageDraw.Draw(panel)
    if style == 0:
        for k, c in [
            (0, "#130e09"),
            (4, "#93622b"),
            (7, "#fbce78"),
            (10, "#792e1d"),
            (14, trim),
            (18, "#0e2928"),
            (23, trim),
        ]:
            d.rounded_rectangle(
                (k, k, 511 - k, 175 - k),
                radius=25 - k // 2,
                outline=c,
                width=4 if k < 15 else 2,
            )
        for x, dx in [(26, 1), (485, -1)]:
            for y, dy in [(26, 1), (149, -1)]:
                curl(d, x, y, dx, dy, trim, light)
        for y in [24, 151]:
            d.line((125, y, 384, y), fill=light, width=2)
            star(d, 255, y, 12, trim)
            disk(d, 255, y, 4, face)
    if style == 1:
        for k, c in [
            (0, "#100a04"),
            (5, "#c19251"),
            (8, "#4a2510"),
            (11, "#86552c"),
            (17, "#23150c"),
            (22, trim),
        ]:
            d.rectangle((k, k, 511 - k, 175 - k), outline=c, width=5 if k < 17 else 2)
        for x in (29, 482):
            for y in (30, 145):
                disk(d, x, y, 14, "#372012", trim, 2)
                disk(d, x, y, 8, trim, "#794020", 2)
                disk(d, x - 2, y - 3, 3, light)
        for y in [30, 145]:
            for x in [142, 166, 190, 214, 238, 262, 286, 310, 334, 358, 382]:
                d.polygon([(x - 7, y), (x, y - 4), (x + 7, y), (x, y + 4)], fill=trim)
    if style == 2:
        for k, c in [
            (0, "#080e23"),
            (4, trim),
            (7, "#45557b"),
            (13, light),
            (19, trim),
        ]:
            d.rounded_rectangle(
                (k, k, 511 - k, 175 - k),
                radius=41 - k,
                outline=c,
                width=4 if k < 10 else 2,
            )
        for x in [41, 67, 100, 130, 164, 202, 247, 295, 330, 378, 410, 449, 470]:
            for y in [29, 146]:
                star(d, x, y, 7 if x % 2 else 4, light)
        d.arc((274, 15, 496, 160), -69, 69, fill=trim, width=3)
    for x in [13, 498]:
        disk(d, x, 88, 5, light, "#523b20", 2)
    return panel, ink, trim, light, face


def plaque(style, role, cut, palomo=False):
    stock, ink, trim, light, face = blank(style)
    panel = stock.copy()
    d = ImageDraw.Draw(panel)
    if style == 2:
        disk(d, 84, 88, 52, light)
        disk(d, 95, 81, 50, face)
    elif style == 1:
        star(d, 88, 88, 63, trim, 20, 0.71)
        disk(d, 88, 88, 48, face, light, 3)
    else:
        disk(d, 86, 88, 49, "#291b12", light, 3)
        disk(d, 86, 88, 43, face, trim, 3)
    text(d, (90, 87), "P" if palomo else "ABC"[cut], 65, 75, ink, True)
    d.line((151, 42, 151, 134), fill=trim, width=2)
    text(d, (313, 66), "PALOMO" if palomo else TITLES[role], 40, 308, ink, True)
    d.line((200, 93, 427, 93), fill=trim, width=2)
    star(d, 313, 93, 7, light)
    text(
        d, (313, 118), "Morral de viaje" if palomo else CUTS[role][cut], 26, 307, light
    )
    return panel


def wall():
    im = surface((512, 672), (54, 32, 23), 0.97, 0.3)
    d = ImageDraw.Draw(im)
    # Recessed tobacco-brown wood frame with a central bottle-green textile.
    d.rectangle((25, 26, 486, 613), fill="#25160f")
    d.rectangle((36, 41, 475, 607), outline="#906336", width=3)
    d.rectangle((42, 55, 469, 601), outline="#654025", width=4)
    inset = surface((412, 503), (28, 53, 48), 0, 0.39)
    im.paste(inset, (50, 87))
    for x in range(61, 461, 37):
        for y in range(205, 585, 48):
            u = x + (18 if (y // 48) % 2 else 0)
            if u > 445:
                continue
            d.polygon(
                [(u - 13, y), (u, y - 19), (u + 13, y), (u, y + 19)], outline="#27443b"
            )
            star(d, u, y, 5, "#425041")
    d.rounded_rectangle((63, 113, 448, 579), radius=53, outline="#936938", width=3)
    d.rounded_rectangle((70, 128, 441, 572), radius=47, outline="#73512c", width=1)
    for x in (0, 478):
        for k, c in [
            (0, "#1b120c"),
            (4, "#63361e"),
            (8, "#905734"),
            (12, "#492819"),
            (19, "#341e14"),
            (25, "#805034"),
            (30, "#5a2d19"),
        ]:
            d.rectangle((x + k, 22, x + k + 4, 624), fill=c)
        for y in (29, 211, 561, 604):
            d.rectangle(
                (x, y, x + 34, y + 11), fill="#af7539", outline="#412510", width=2
            )
            d.line((x, y + 2, x + 34, y + 2), fill="#dcaa62", width=2)
    for y, h in [(0, 28), (607, 65)]:
        for k, c in [
            (0, "#120e09"),
            (4, "#87542c"),
            (8, "#ce994b"),
            (10, "#452b1a"),
            (15, "#2b180f"),
        ]:
            d.rectangle((0, y + k, 511, y + h - k // 2), fill=c)
    for y in [624, 649, 659]:
        d.line((0, y, 511, y), fill="#9e6533", width=3)
    d.rounded_rectangle(
        (13, 35, 497, 205), radius=18, fill="#1f130c", outline="#533523", width=3
    )
    d.rounded_rectangle(
        (27, 46, 484, 191), radius=14, fill="#3a221a", outline="#97602d", width=2
    )
    for x in [75, 435]:
        disk(d, x, 119, 8, "#c69752", "#643c21", 3)
    for x in [137, 375]:
        d.line((x, 119, 255, 119), fill="#8f622e", width=3)
        star(d, x, 119, 10, "#c69752")
    star(d, 256, 119, 47, "#b88643", 8, 0.46)
    disk(d, 256, 119, 18, "#56331c", "#e0ab5a", 2)
    return im


def timber():
    im = surface((512, 512), (94, 51, 32), 1.3, 0.12)
    d = ImageDraw.Draw(im)
    for i in range(8):
        y = i * 64
        d.line((0, y, 511, y), fill="#28190d", width=3)
        d.line((0, y + 2, 511, y + 2), fill="#986246", width=1)
        x = (i * 173 + 29) % 512
        d.line((x, y, x, y + 63), fill="#382111", width=2)
        for off in [-7, 7]:
            for v in [11, 52]:
                disk(d, x + off, y + v, 2, "#372014")
    return im


def runner():
    im = surface((512, 1088), (108, 32, 31), 0.13, 0.22)
    d = ImageDraw.Draw(im)
    for y in range(30, 1080, 64):
        for x in range(0, 540, 64):
            star(d, x, y, 18, "#88362d", 8, 0.52)
            star(d, x, y, 10, "#60231e")
    for y in [0, 1087]:
        s = 1 if y == 0 else -1
        for off in (10, 15, 38, 53):
            d.line((0, y + s * off, 511, y + s * off), fill="#cb9253", width=3)
        for x in range(0, 530, 32):
            star(d, x, y + s * 27, 10, "#d4a665")
    return im


def crown():
    im = surface((2048, 384), (16, 32, 38), 0, 0.48)
    d = ImageDraw.Draw(im)
    for y in [12, 22, 360, 372]:
        d.line((0, y, 2047, y), fill="#bc8745", width=5)
    for x in (258, 1790):
        for r in [118, 126, 146]:
            disk(d, x, 194, r, None, "#b58a46", 3)
        if x < 1000:
            star(d, x, 194, 113, "#dea64b", 24, 0.55)
            disk(d, x, 194, 63, "#d39a43", "#ffdb83", 7)
            for side in [-1, 1]:
                d.arc(
                    (x + side * 24 - 14, 170, x + side * 24 + 14, 188),
                    180,
                    355,
                    fill="#60301a",
                    width=4,
                )
                disk(d, x + side * 24, 186, 5, "#60301a")
            d.arc((x - 24, 192, x + 24, 223), 20, 160, fill="#60301a", width=4)
        else:
            disk(d, x, 194, 93, "#e0d5b1")
            disk(d, x + 32, 176, 82, "#172d35")
            star(d, x + 35, 182, 35, "#ffe7a8", 8)
    text(d, (1024, 149), "CAELUM ARGENTEUM", 99, 1170, "#f5d496", True)
    text(d, (1024, 263), "S A L Ó N   D E   O F I C I O S", 51, 1110, "#fff0cb")
    for x in range(432, 1660, 27):
        disk(d, x, 207, 3, "#ac844a")
    for x in (71, 1976, 472, 1576):
        star(d, x, 260 if x in (472, 1576) else 190, 24, "#e9bc75")
    return im


def shadow():
    y, x = np.indices((128, 256))
    alpha = np.clip(1 - ((x - 128) / 128) ** 2 - ((y - 64) / 64) ** 2, 0, 1) ** 2
    pixels = np.zeros((128, 256, 4), "u1")
    pixels[:, :, 3] = (alpha * 172).astype("u1")
    return Image.fromarray(pixels)
