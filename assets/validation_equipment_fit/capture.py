"""Record equipped giant gauntlets and face profiles through the normal viewer controls."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_fitting_controls"))
from studio import prepare, run


def capture(game, out, portraits):
    wardrobe, rows = prepare(game, out)
    commands = [["netevent outfit_still", "netevent outfit_hud 0", "netevent outfit_detail 1"]]
    expected = {}

    def photograph(name, state, *events):
        expected[name] = state
        commands.append([*events, "wait 15", f"screenshot {name}.png", "wait 5"])

    def equipped(name, form, slot, kind, tier, angle=0, outfit=False):
        events = [f"netevent outfit_select {form} {rows.index((slot, kind, 1))} {tier}",
                  f"netevent outfit_angle {angle}"]
        if outfit:
            events.append("netevent outfit_set")
        photograph(name, f"EQUIPMENT slot={slot} kind={kind} tier={tier} floor=0", *events)

    for form in range(14):
        equipped(f"pair{form}", form, 0, 13, 1)
    for tier in range(1, 4):
        equipped(f"cuffs{tier}", 0, 0, 13, tier, 1)
        equipped(f"chest{tier}", 0, 3, 3, tier)
        equipped(f"sword{tier}", 0, 0, 0, tier)
    equipped("armored", 0, 0, 13, 2, outfit=True)
    equipped("restored", 0, 0, 0, 2, outfit=True)
    commands.append(["netevent outfit_portrait", "wait 8"])
    for form in range(2):
        if form:
            commands.append(["netevent outfit_form 1", "netevent outfit_hair", "wait 5"])
        for face in range(4):
            for angle in (0, 1, 3):
                photograph(f"face{form}-{face}-{angle}",
                           f"PORTRAIT form={form} face={face} tone=0 turn={angle}",
                           f"netevent outfit_angle {angle}")
            photograph(f"eyes{form}-{face}", f"PORTRAIT form={form} face={face} tone=0 turn=1",
                       "netevent outfit_zoom", "netevent outfit_angle 1")
            commands.append(["netevent outfit_zoom", "netevent outfit_face", "wait 4"])
    photograph("shortcut", "EQUIPMENT slot=0 kind=13 tier=2 floor=0", "netevent outfit_gauntlets")
    log = run(game, out, wardrobe, [portraits] if portraits else [], commands, seconds=250)
    state = None
    for line in log.splitlines():
        if line.startswith(("EQUIPMENT ", "PORTRAIT ")):
            state = line
        if line.startswith("Captured "):
            name = Path(line.split()[-1]).stem
            if expected.pop(name) != state or not (out / (name + ".png")).is_file():
                raise ValueError(f"Unexpected visible state for {name}: {state}")
    if expected:
        raise ValueError(f"Missing views: {list(expected)}")
    for form in range(2):
        for face in range(4):
            detail = out / f"eyes{form}-{face}.png"
            normal = out / f"face{form}-{face}-1.png"
            if detail.read_bytes() == normal.read_bytes():
                raise ValueError(f"Eye zoom did not change the portrait of {form}/{face}")
    print("14 paired fittings, nine tier examples, two outfit changes, 24 face views, eight eye close-ups and the gauntlet shortcut")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--portraits", type=Path)
    args = parser.parse_args()
    capture(args.game.resolve(), args.out.resolve(), args.portraits.resolve() if args.portraits else None)
