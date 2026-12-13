"""Record hairstyle, tint, body and helmet changes using the public fitting room."""

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_fitting_controls"))
from studio import prepare, run


def capture(game, out, trial):
    wardrobe, rows = prepare(game, out)
    commands = [["netevent outfit_still", "netevent outfit_hud 0", "netevent outfit_portrait", "wait 15"]]
    expected = {}

    def shot(name, state, *events):
        expected[name] = state
        commands.append([*events, "wait 16", f"screenshot {name}.png", "wait 5"])

    for race in range(3):
        for sex in range(2):
            form = race * 2 + sex
            for style in range(8):
                for angle in ((0, 1, 3, 6) if race == 0 else (1, 6)):
                    shot(f"hair{form}-{style}-{angle}",
                         f"HAIR form={form} style={style} color=1 turn={angle}",
                         f"netevent outfit_angle {angle}")
                commands.append(["netevent outfit_hair", "wait 4"])
            commands.append(["netevent outfit_form 1", "wait 4"])
        commands.append(["netevent outfit_race", "wait 4"])

    commands.append(["netevent outfit_select 0 0 1", "wait 4"])
    for step in range(6):
        color = (step + 1) % 6
        shot(f"color{color}", f"HAIR form=0 style=0 color={color} turn=1", "netevent outfit_angle 1")
        commands.append(["netevent outfit_hair_tint", "wait 4"])
    commands.append(["netevent outfit_portrait", "netevent outfit_detail 1", "wait 8"])
    for kind in range(4):
        item = rows.index((2, kind, 1))
        shot(f"helmet{kind}", f"EQUIPMENT slot=2 kind={kind} tier=1 floor=0",
             f"netevent outfit_select 0 {item} 1", "netevent outfit_angle 1")
        commands.append(["netevent outfit_hair", "wait 5"])

    log = run(game, out, wardrobe, [trial] if trial else [], commands, seconds=360)
    visible = None
    for line in log.splitlines():
        if line.startswith(("HAIR ", "EQUIPMENT ")):
            visible = line
        elif line.startswith("Captured "):
            path = out / Path(line.split()[-1]).name
            if visible != expected.pop(path.stem) or not path.is_file():
                raise ValueError(f"Unexpected state in {path.name}: {visible}")
    if expected:
        raise ValueError(f"Missing frames: {list(expected)}")
    print("128 hairstyle views, six tints and four fitted helmets")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--portraits", type=Path)
    args = parser.parse_args()
    capture(args.game.resolve(), args.out.resolve(), args.portraits.resolve() if args.portraits else None)
