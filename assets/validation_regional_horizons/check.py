"""Check the packaged sky pairs and the geometry assumptions of issue 1095."""
from pathlib import Path
import json
import re
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
import regional_horizons as skies


def check():
    files = dict(skies.outputs())
    assert files == dict(skies.outputs())
    for path, content in files.items():
        assert (ROOT / path).read_text("utf8") == content, path
    definitions = files["src/caelum/data/regional_skies.textures"]
    textures = re.findall(r'^Texture "(\w+)"', definitions, re.M)
    assert len(textures) == len(set(textures))
    assert all("CC"+name in textures for name in skies.ART["clouds"])
    for i, (sheet, start, baseline) in enumerate(skies.ART["layers"], 1):
        with Image.open(ROOT / f"src/graphics/ca_horizon/{sheet}.png") as image:
            assert image.width == skies.ART["width"] and image.mode == "RGBA"
            assert 0 <= start < start+baseline+12 <= image.height
            assert image.getpixel((0, start+baseline))[3] > 0
        assert all(f"CAH{i:02}{kind}" in textures for kind in skies.ART["light"])
    assert all((ROOT / row["file"]).is_file() and row["prompt"]
               for row in json.loads((ROOT / "assets/source/art/horizons_1095/origins.json").read_bytes())["artwork"])

    blocks = {}
    for filename, data in files.items():
        if filename.endswith(".mapinfo") or filename == "src/MAPINFO":
            for name, body in re.findall(r'^map (\w+) [^{}]*\{([^{}]*)\}', data, re.M):
                assert name not in blocks
                blocks[name] = body

    def verify(name, view):
        body = blocks[name]
        assert ("doublesky" in body) == (view > 0), name
        if view > 0:
            assert f'sky1 = "CAH{view:02d}D", 0' in body and 'sky2 = "CCFAIR", 0' in body, name

    for i in range(1, len(skies.ROWS)+1):
        name = {1:"MAP01", 2:"MAP02", 3:"CABARRAS", 4:"CABAPLAN"}.get(i, f"CAAT{i:02d}")
        view = skies.landscape(i)
        verify(name, view)
        if i <= 2:
            continue
        wad = (ROOT / "src/maps" / (name+".wad")).read_bytes()
        if view < 0:
            sides = [line for line in re.findall(rb'linedef\s*\{[^}]*\}', wad) if b"sideback" not in line]
            assert len(sides) == 4
            assert all(b"blocking=true" in a and (b"special=" not in a or b"special=9;" in a) for a in sides)
        elif str(i) in skies.FIELD["night_skies"]:
            assert skies.FIELD["night_skies"][str(i)] in blocks[name]
        else:
            assert (b"F_SKY1" in wad) == (view > 0), name
    verify("MAP03", skies.landscape(3))
    verify("CABAIRES", skies.landscape(4))
    scenes = json.loads((ROOT / "assets/transport/scenes.json").read_bytes())
    network = json.loads((ROOT / "assets/transport/network.json").read_bytes())
    corridor = ["TCOAST"] + [f"CAR{i:02}" for i in range(scenes["rural_count"])]
    corridor += [f'CAT{mode}{route["id"]:02}' for route in network["routes"] for mode in scenes["stages"]]
    for name in corridor:
        verify(name, skies.corridor(name))
    print(f"{len(skies.ROWS)} atlas sheets, both city cores and {len(corridor)} corridor scenes checked")
    print(f'{sum("doublesky" in b for b in blocks.values())} double skies, {len(skies.ART["layers"])} landscapes')


if __name__ == "__main__":
    check()
