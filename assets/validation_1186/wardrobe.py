"""Map the rehearsal outfits to the existing clothing and armor catalogue."""

import csv, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LANG = dict(
    re.findall(
        r'^(CA_(?:CLOTHING|EQUIPMENT_NAME_ARMOR|ARMOR_SLOT)_\w+)\s*=\s*"([^"]+)";',
        (ROOT / "src/LANGUAGE").read_text("utf8"),
        re.M,
    )
)
CODES = re.findall(
    r"const ([A-Z]{1,2})=\d+;", (ROOT / "src/caelum/data/CaelumClothingData.zs").read_text("utf8")
)
SLOTS = ("body", "head", "hands", "feet")
FAMILIES = ("MAGIC", "LIGHT", "MEDIUM", "HEAVY")
STYLES = {
    r["body"]: r
    for r in csv.DictReader((HERE / "wardrobe.tsv").read_text("utf8").splitlines(), delimiter="\t")
}
OUTFITS = {}
PIECES = []
for style, r in STYLES.items():
    armor = style in FAMILIES
    for level in range(1, 4) if armor else (0,):
        number = 140 + len(OUTFITS)
        title = (
            LANG["CA_EQUIPMENT_NAME_ARMOR_" + style].capitalize() + " · T" + str(level)
            if armor
            else LANG["CA_CLOTHING_" + style]
        )
        OUTFITS[number] = dict(style=style, tier=level, name=title)
        for slot in SLOTS:
            code = style + "-" + slot + "-" + str(level) if armor else r[slot]
            if any(p["code"] == code for p in PIECES):
                continue
            name = (
                LANG["CA_ARMOR_SLOT_" + slot.upper()].capitalize() + " · " + title
                if armor
                else LANG["CA_CLOTHING_" + code]
            )
            PIECES.append(dict(code=code, name=name, slot=slot, station=number, tier=level))
assert {p["code"] for p in PIECES if not p["tier"]} == set(CODES) and len(CODES) == 25
assert len(PIECES) == 73 and len(OUTFITS) == 23
# Clothing assignments apply only to the showcase. Keep existing faces and weapons.
COSTUME = {
    1: "RW",
    2: "urban",
    3: "F",
    4: "visiting",
    5: "RE",
    6: "rustic",
    7: "RS",
    8: "rustic",
    9: "RE",
    10: "visiting",
    11: "RW",
    12: "rustic",
    13: "CW",
    14: "urban",
    33: "Zupay",
    82: "uniform",
    83: "RE",
    84: "RS",
    85: "uniform",
    86: "uniform",
    138: "apron",
}
WRAPS = (15, 16, 23, 24, 29, 30, 46, 51)
UPDATED = sorted([*COSTUME, *WRAPS, *OUTFITS])
