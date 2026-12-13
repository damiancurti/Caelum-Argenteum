"""Check front, profile and neck alignment with each tone in the native fitting room."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_fitting_controls"))
from studio import prepare, run


def capture(game, out):
    overlay, _ = prepare(game, out)
    events = [["netevent outfit_still", "netevent outfit_hud 0", "netevent outfit_portrait", "wait 15"]]
    checks = {}
    for form in range(2,14):
        events.append([f"netevent outfit_select {form} 0 1", "wait 6"])
        for tone, turn in enumerate((0,3,6)):
            name = f"face{form}-{tone}"
            events.append([f"netevent outfit_angle {turn}", "wait 12",
                           f"screenshot {name}.png", "wait 4", "netevent outfit_skin"])
            checks[name] = f"PORTRAIT form={form} face=0 tone={tone} turn={turn}"
    log = run(game, out, overlay, [], events)
    current = None
    for line in log.splitlines():
        if line.startswith("PORTRAIT "):
            current = line
        elif line.startswith("Captured "):
            path = out / Path(line.split()[-1]).name
            assert current == checks.pop(path.stem) and path.is_file(), (current,path)
    assert not checks
    print("36 matched front, profile and nape captures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    capture(args.game.resolve(), args.out.resolve())
