"""Validate the dual-renderer state tables, weapon semantics and inherited guard compositions."""

import argparse
import json
from pathlib import Path
import re
import string
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]


def sprites(source):
    blocks = {}
    for match in re.finditer(r'(?m)^Sprite "([^"]+)"', source):
        start = source.index("{", match.end())
        depth = 0
        for index in range(start, len(source)):
            if source[index] == "{":
                depth += 1
            if source[index] == "}":
                depth -= 1
            if not depth:
                break
        if depth:
            raise ValueError("Unclosed sprite " + match[1])
        block = source[match.start() : index + 1]
        if re.search(r"\nSprite ", block):
            raise ValueError("Nested Sprite in " + match[1])
        blocks[match[1]] = block
    return blocks


def check(read):
    owner = sprites(read("graphics/caelum/port-wardrobe.textures").decode())
    fallback = sprites(read("graphics/caelum/troop-death.textures").decode())
    assert len(fallback) == 96
    for alias, block in fallback.items():
        reference = alias[:-2] + {"R": "H", "S": "I", "T": "I"}[alias[-2]] + alias[-1]
        assert owner[reference].replace(reference, alias, 1) == block, alias
    source = read("caelum/data/port_troops.modeldef").decode()
    blocks = re.findall(r"(?ms)^Model (\w+)\s*\{([^}]*)\}", source)
    frames = {}
    for actor, body in blocks:
        name = re.search(r'(?m)^\s*Model 0 "(.*?)"', body)[1]
        for sprite, letter, index in re.findall(
            r"FrameIndex (\w+) ([A-Z]) 0 (\d+)", body
        ):
            key = (actor, sprite, letter)
            assert key not in frames
            frames[key] = (name, int(index))
    group = [
        "CaelumPortDefender",
        "CaelumTravelBandit",
        "CaelumTravelCarbineBandit",
        "CaelumCompanionSubcaptain",
    ]
    for actor in group:
        for sp, letters in [
            ("DOID", "AB"),
            ("DOWK", "AB"),
            ("DOMI", string.ascii_uppercase),
            ("CAGN", "ABCDEFGH"),
            ("CAGC", "ABCDE"),
        ]:
            for letter in letters:
                model, index = frames[actor, sp, letter]
                assert model.endswith("_rifle.md3") == (
                    actor == group[2] or sp in ("CAGN", "CAGC")
                )
        assert frames[actor, "CAGC", "C"][1] == frames[actor, "CAGC", "D"][1] == 28
    for side in range(4):
        for letter in string.ascii_uppercase[:20]:
            model, index = frames[group[0], f"V9G{side}", letter]
            assert model.startswith(f"uniform{side}_")
            assert model.endswith("_rifle.md3") == (letter in "JKLMNOPQ")
        assert [frames[group[0], f"V9G{side}", l][1] for l in "GHRSTI"] == [
            12,
            13,
            33,
            14,
            34,
            15,
        ]
    return {f"{a}/{s}/{c}": v for (a, s, c), v in frames.items()}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game", type=Path)
    p.add_argument("--overlay", type=Path)
    a = p.parse_args()
    if a.game:
        with ZipFile(a.game) as game:
            replacement = {}
            if a.overlay:
                with ZipFile(a.overlay) as z:
                    replacement = {n: z.read(n) for n in z.namelist()}
            result = check(
                lambda n: replacement[n] if n in replacement else game.read(n)
            )
    else:
        result = check(lambda n: (ROOT / "src" / n).read_bytes())
    print(
        json.dumps(
            {
                "bindings": len(result),
                "complete_software_aliases": 96,
                "actors": len({k.split("/")[0] for k in result}),
            }
        )
    )
