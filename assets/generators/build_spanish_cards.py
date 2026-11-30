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
    # Clubs and swords in the two are vertical. Cups and coins are stacked.
    box = (17, 32, 100, 282) if row >= 2 else (34, 15, 175, 151)
    motif = ImageOps.contain(pair.crop(box), (65, 48), Image.Resampling.LANCZOS)
    for line in range(5):
        for x in (66, 142):
            card.paste(motif, (x - motif.width // 2, 18 + line * 57))
    return card


def queen(sheet, row, blank):
    card = blank.copy()
    draw = ImageDraw.Draw(card)
    ink, gold = "#3c3129", "#ffcc23"
    cloth = ("#e8ae28", "#bd2830", "#3d7daf", "#639543")[row]
    # The heraldic dress, hair and diadem distinguish this extra Trucazo court.
    draw.polygon([(88, 77), (74, 121), (80, 163), (43, 285), (165, 285),
                  (124, 161), (132, 118), (118, 77)], fill=cloth, outline=ink, width=3)
    draw.polygon([(97, 99), (112, 99), (119, 271), (89, 271)], fill=gold, outline=ink)
    draw.ellipse((77, 47, 128, 112), fill="#55382b", outline=ink, width=3)
    draw.ellipse((85, 51, 119, 91), fill="#e8b988", outline=ink, width=2)
    draw.line([(91, 67), (97, 66), (102, 76), (107, 76)], fill=ink, width=2)
    draw.line([(108, 66), (114, 67)], fill=ink, width=2)
    draw.line([(99, 82), (108, 82)], fill="#ae3937", width=2)
    draw.polygon([(82, 55), (78, 30), (92, 42), (101, 23), (111, 42),
                  (126, 29), (121, 55)], fill=gold, outline=ink, width=2)
    emblem = cell(sheet, row, 9).crop((132, 19, 187, 84))
    card.paste(emblem, (140, 18))
    draw.line([(76, 116), (65, 145), (97, 165), (110, 154)], fill=ink, width=9)
    draw.line([(76, 116), (65, 145), (97, 165), (109, 155)], fill=gold, width=5)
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
        queen(sheet, row, blank).save(OUTPUT / f"{suit}_queen.png")
    joker(blank).save(OUTPUT / "joker.png")
    cell(sheet, 4, 1).save(OUTPUT / "back.png")


if __name__ == "__main__":
    main()
