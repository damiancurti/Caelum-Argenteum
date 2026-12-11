"""Verify the automatic fitting-room tour and its manual controls in GZDoom."""
import argparse
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_fitting_controls"))
from studio import prepare, run


def verify(game, output):
    wardrobe, sockets = prepare(game, output)
    kinds = sorted({kind for slot, kind, tier in sockets if slot == 0})
    first = sockets.index((0, kinds[0], 1))
    commands = [
        ["netevent outfit_still", f"netevent outfit_select 0 {first} 1", "wait 12",
         "echo TOUR_BEGIN", "netevent outfit_showcase", f"wait {len(kinds) * 140 + 40}",
         "netevent outfit_showcase", "wait 10", "echo TOUR_END"],
        ["netevent outfit_weapon -1", "wait 12", "netevent outfit_next_tier", "wait 10",
         "netevent outfit_next_tier", "wait 10", "netevent outfit_weapon 1", "wait 150"],
    ]
    log = run(game, output, wardrobe, [], commands, seconds=370)
    tour, manual = log.split("TOUR_BEGIN", 1)[1].split("TOUR_END", 1)
    pattern = r"EQUIPMENT slot=0 kind=(\d+) tier=(\d+) floor=0"
    observed = [(int(k), int(t)) for k, t in re.findall(pattern, tour)]
    # Entering pause reports the currently visible model once more.
    assert observed == [(k, 1) for k in [*kinds, kinds[0], kinds[0]]], observed
    observed = [(int(k), int(t)) for k, t in re.findall(pattern, manual)]
    assert observed == [(kinds[-1], 1), (kinds[-1], 2), (kinds[-1], 3), (kinds[0], 3)], observed
    print(f"{len(kinds)} equipped weapons, full wrap, pause, manual navigation and three tiers verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    verify(args.game.resolve(strict=True), args.output.resolve())
