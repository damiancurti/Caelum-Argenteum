"""Measure native frame intervals from a fixed Barracas checkpoint or a peaceful reference."""

import argparse
from pathlib import Path
from prepare import native, CONFIG

MAPS = {"mansion": "MAP01", "sewers": "MAP02", "peace": "MAP03"}


def measure(game, layer, fixtures, out, case, repeat, tag, window):
    native.CONFIG = CONFIG
    native.DEFAULT_LAYER = layer
    native.FIXTURES = fixtures
    native.CASES[case] = str(case) if case.isdecimal() else None
    order = [0, 1, 2] if case.isdecimal() else [0, 1] if case == "peace" else [0]

    def observer(text):
        if case in ("mansion", "sewers"):
            start = text.index("        int gate = 3;")
            end = text.index("        players[0].camera = View;", start)
            text = (
                text[:start]
                + "        View.SetOrigin(user.Pos+(0,0,user.player.viewheight),false);View.Angle=user.Angle;View.Pitch=0;\n"
                + text[end:]
            )
        return text

    if (out / f"{tag}-{case}-r{repeat}").exists():
        raise ValueError("Choose a fresh run label or output directory")
    if native.active_engines():
        raise RuntimeError("Wait until GZDoom is idle")
    print("Begin", case, repeat, flush=True)
    native.run_case(
        game,
        tag,
        case,
        repeat,
        out,
        window,
        observer=observer,
        camera_order=order,
        sound=True,
        map_name=MAPS.get(case, "MAP03"),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("game", "layer", "fixtures", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("cases", nargs="+")
    parser.add_argument("--tag", default="release")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--window", type=int, default=300)
    args = parser.parse_args()
    if args.window < 2 or args.repeat < 1 or not args.tag.replace("-", "").isalnum():
        parser.error("Use a positive repeat, a sample window and an alphanumeric tag")
    for c in args.cases:
        if c not in MAPS and (not c.isdecimal() or not 3 <= int(c) <= 500):
            parser.error("Invalid reference or siege cohort")
        measure(
            args.game.resolve(),
            args.layer.resolve(),
            args.fixtures.resolve(),
            args.output.resolve(),
            c,
            args.repeat,
            args.tag,
            args.window,
        )
