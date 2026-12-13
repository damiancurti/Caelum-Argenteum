"""Photograph the equipment on the same body at fixed camera angles in GZDoom."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_fitting_controls"))
from studio import prepare, run

# Name, equipment slot, catalogue kind, tier and camera angle.
VIEWS = (
    ("sword", 0, 0, 1, 0), ("carbine", 0, 2, 1, 0),
    ("shotgun", 0, 14, 2, 0), ("robe", 3, 0, 1, 0),
    ("leather", 3, 1, 1, 0), ("mail", 3, 2, 2, 0),
    ("plate", 3, 3, 1, 0), ("gilded", 3, 3, 3, 0),
    ("gauntlet", 4, 3, 2, -1), ("boot", 5, 1, 1, -1),
)


def capture(game, out, skin):
    wardrobe, rows = prepare(game, out)
    commands = [["netevent outfit_still", "netevent outfit_hud 0", "netevent outfit_detail 1"]]
    for name, slot, kind, tier, angle in VIEWS:
        index = rows.index((slot, kind, 1))
        commands.append([f"netevent outfit_select 0 {index} {tier}", f"netevent outfit_angle {angle}",
                         "wait 16", f"screenshot {name}.png", "wait 5"])
    raw = run(game, out, wardrobe, [skin] if skin else [], commands)
    state = None
    seen = {}
    for line in raw.splitlines():
        if line.startswith("EQUIPMENT "):
            state = line
        elif line.startswith("Captured "):
            seen[Path(line.split()[-1]).stem] = state
    for name, slot, kind, tier, _ in VIEWS:
        if seen.get(name) != f"EQUIPMENT slot={slot} kind={kind} tier={tier} floor=0" or not (out/f"{name}.png").is_file():
            raise ValueError(f"Missing synchronized {name} view")
    print(f"{len(VIEWS)} matched native views in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--skin", type=Path)
    args = parser.parse_args()
    capture(args.game.resolve(), args.out.resolve(), args.skin.resolve() if args.skin else None)
