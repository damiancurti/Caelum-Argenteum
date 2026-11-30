"""Record the set before and after browsing head and shield with one- and two-handed weapons."""

import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from studio import HERE, prepare, probe, read_states, run


def run_photos(game, wardrobe, out):
    wardrobe, sockets = prepare(game, out, wardrobe)
    observer = out / "observer.pk3"
    probe(
        observer,
        "FittingControlsObserver",
        (HERE / "observe.zs").read_text("utf-8-sig"),
    )
    two = sockets.index((0, 10, 1))
    one = sockets.index((0, 0, 1))
    setup = [
        "netevent outfit_still",
        "netevent outfit_hud 0",
        "netevent outfit_detail 0",
        "wait 15",
    ]
    jobs = [
        ("Greatsword", [f"outfit_select 0 {two}", "outfit_set"]),
        ("Browse shields", ["outfit_shield"]),
        ("Browse helmets", ["outfit_helm"]),
        ("Sword", [f"outfit_select 0 {one}", "outfit_set"]),
        ("Browse shields", ["outfit_shield"]),
        ("Browse helmets", ["outfit_helm"]),
    ]
    cmds = []
    for i, (_, steps) in enumerate(jobs):
        command = setup.copy() if i == 0 else []
        for item in steps:
            command.extend(["netevent " + item, "wait 15"])
        cmds.append(
            command
            + [
                f"netevent fit_observe {i}",
                "wait 10",
                f"screenshot look{i}.png",
                "wait 6",
            ]
        )
    raw = run(game, out, wardrobe, [observer], cmds)
    states = read_states(raw)
    assert len(states) == 6
    sheet = Image.new("RGB", (930, 568), (36, 35, 31))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 17)
    for i, (label, _) in enumerate(jobs):
        row = states[i]
        assert (
            row.number == i
            and row.combined
            and row.weapon_on
            and row.weapon == (10 if i < 3 else 0)
        )
        assert bool(row.shield_on) == (i >= 3)
        with Image.open(out / f"look{i}.png") as im:
            w, h = im.size
            cut = im.convert("RGB").crop(
                (int(w * 0.30), int(h * 0.055), int(w * 0.70), int(h * 0.87))
            )
            cut.thumbnail((310, 253))
        x = (i % 3) * 310
        y = (i // 3) * 284
        sheet.paste(cut, (x + (310 - cut.width) // 2, y))
        draw.text((x + 7, y + 253), label, fill="white", font=font)
    sheet.save(out / "loadout.jpg", quality=92)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for a in ("game", "wardrobe", "out"):
        p.add_argument(a, type=Path)
    a = p.parse_args()
    run_photos(a.game.resolve(), a.wardrobe.resolve(), a.out.resolve())
