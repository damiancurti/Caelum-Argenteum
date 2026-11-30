"""Export the traditional table deck from Basquetteur's licensed sheet."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]
SHEET = ROOT / "assets/source/spanish_cards/baraja.png"
OUTPUT = ROOT / "src/graphics/caelum/naipes"
WIDTH, HEIGHT = 208, 319
SUITS = ("coins", "cups", "swords", "clubs")


def cell(sheet, row, column):
    x, y = column * WIDTH, row * HEIGHT
    return sheet.crop((x, y, x + WIDTH, y + HEIGHT))


def pip_ten(sheet, row, blank):
    card = blank.copy()
    pair = cell(sheet, row, 1)
    boxes = ((49, 32, 157, 137), (59, 30, 149, 133),
             (27, 26, 87, 293), (30, 26, 87, 292))
    motif = pair.crop(boxes[row])
    # Drop the paper around each pip so the extended pattern has no seams.
    for y in range(motif.height):
        for x in range(motif.width):
            r, g, b, alpha = motif.getpixel((x, y))
            if min(r, g, b) > 198 and max(r, g, b) - min(r, g, b) < 12:
                motif.putpixel((x, y), (r, g, b, 0))
    motif = ImageOps.contain(motif, (66, 51), Image.Resampling.LANCZOS)
    for line in range(5):
        for x in (65, 143):
            card.alpha_composite(motif, (x - motif.width // 2, 17 + line * 57))
    label(card, "10")
    return card


def label(card, title):
    tag = Image.new("RGBA", (43, 20), (249, 249, 249, 255))
    ImageDraw.Draw(tag).text((2, 1), title, fill="#232121", font_size=14)
    card.alpha_composite(tag, (18, 17))
    card.alpha_composite(tag.rotate(180), (WIDTH - 61, HEIGHT - 37))


def queen(sheet, row):
    # Keep the source court's printed robes, crown, hands and suit device.
    card = cell(sheet, row, 11)
    x = (84, 89, 101, 102)[row]
    pen = ImageDraw.Draw(card)
    skin, shadow, hair = "#edc29c", "#c28c68", "#725140"
    pen.polygon([(x-16,42),(x-17,58),(x-11,70),(x-2,74),
                 (x+9,69),(x+15,55),(x+12,40)], fill=hair)
    pen.polygon([(x-11,43),(x-2,40),(x+9,43),(x+11,54),
                 (x+6,65),(x,68),(x-7,64),(x-12,54)], fill=skin)
    pen.line([(x-10,49),(x-6,48),(x-3,49)], fill=hair)
    pen.line([(x+2,49),(x+6,48),(x+9,49)], fill=hair)
    pen.line([(x-8,51),(x-4,51)], fill="#302627")
    pen.line([(x+3,51),(x+7,51)], fill="#302627")
    pen.line([(x,51),(x-1,57),(x+2,57)], fill=shadow)
    pen.line([(x-3,61),(x+1,62),(x+5,60)], fill="#a1403c")
    for dx in (-14, 14):
        pen.ellipse((x+dx-2,59,x+dx+2,64), fill="#edc645", outline="#775b34")
    # A pearl collar and embroidered gown distinguish the two royals at table scale.
    for dx in range(-21, 22, 6):
        y = 76 + (21-abs(dx))//3
        pen.ellipse((x+dx-2,y-2,x+dx+2,y+2), fill="#f6e4b1", outline="#a57b35")
    for px in range(57, 132, 12):
        pen.polygon([(px,248),(px+3,255),(px,262),(px-3,255)],fill="#ddbd63",outline="#8e7037")
    label(card, "REINA")
    return card


def joker(blank):
    card = blank.copy()
    d = ImageDraw.Draw(card)
    for x, y, size in [(103, 174, 68), (30, 40, 13), (178, 279, 13)]:
        for direction, color in [(-1, "#b13236"), (1, "#35548d")]:
            d.polygon([(x, y - size), (x + direction * size, y),
                       (x, y + size)], fill=color, outline="#332a28", width=2)
    for flipped in (False, True):
        label = Image.new("RGBA", (152, 32))
        ImageDraw.Draw(label).text((76, 16), "COMODIN", fill="#262b40", anchor="mm",
                                   font_size=22, stroke_width=1)
        card.alpha_composite(label.rotate(180) if flipped else label, (28, 246 if flipped else 36))
    return card


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    sheet = Image.open(SHEET).convert("RGBA")
    assert sheet.size == (12 * WIDTH, 5 * HEIGHT)
    blank = cell(sheet, 4, 0)
    for row, suit in enumerate(SUITS):
        for rank in range(1, 13):
            cell(sheet, row, rank - 1).save(OUTPUT / f"{suit}_{rank:02}.png")
        pip_ten(sheet, row, blank).save(OUTPUT / f"{suit}_pips10.png")
        queen(sheet, row).save(OUTPUT / f"{suit}_queen.png")
    joker(blank).save(OUTPUT / "joker.png")
    cell(sheet, 4, 1).save(OUTPUT / "back.png")


if __name__ == "__main__":
    main()
