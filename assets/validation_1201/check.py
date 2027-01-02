"""Check the viewer against the creator's real layered assets and Spanish labels."""

from pathlib import Path
import ast
import re
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "src"


def verify(path):
    with Image.open(path) as image:
        image.verify()


def main():
    page = (HERE / "hair.html").read_text("utf8")
    language = (SRC / "LANGUAGE").read_text("utf8").split("[es]", 1)[1]
    config = (SRC / "caelum/character/CaelumAppearance.zs").read_text("utf8")
    names = dict(re.findall(r'CA_APPEARANCE_(\w+_\d+)\s*=\s*"([^"]+)"', language))

    def array(key):
        return ast.literal_eval(re.search(rf"const {key} = (\[.*?\]);", page, re.S).group(1))

    def count(key):
        return int(re.search(rf"const {key}_COUNT=(\d+)", config).group(1))

    styles = count("HAIR")
    assert array("styles") == [names[f"HAIR_{i}"] for i in range(styles)]
    assert array("coats") == [names[f"COAT_{i}"] for i in range(styles)]
    assert array("families")[3:] == [names[f"FORM_{i}"] for i in range(4)]
    for i in range(styles * 2):
        for angle in range(4):
            verify(HERE / "views" / f"{i}-{angle}.jpg")
    for _, station in array("before"):
        pair = [HERE / "changes" / f"{station}-{side}.jpg" for side in (0, 1)]
        for item in pair:
            verify(item)
        assert pair[0].read_bytes() != pair[1].read_bytes()
    layers = 0
    for identity in range(len(array("families")) * 2):
        folder = SRC / "graphics/caelum/creator" / str(identity)
        animal = identity >= 6
        parts = ["shoulders"]
        parts.extend(f"f{face}_{tone}" for face in range(count("FACE")) for tone in range(count("TONE")))
        colors = count("TONE" if animal else "HAIR_COLOR")
        parts.extend(f"h{cut}_{color}" for cut in range(int(animal), styles) for color in range(colors))
        for part in parts:
            for angle in range(8):
                verify(folder / f"{part}_{angle}.png")
                layers += 1
    print(layers, "creator layers verified, studio views and comparison pairs verified")


if __name__ == "__main__":
    main()
