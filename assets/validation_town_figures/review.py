"""Render the A/B/C cast or run the native regression checks on a local IPK3."""

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "assets/validation_v5_18_13"))
from check_slam import stage_wad

sys.path.insert(0, str(ROOT / "assets/validation_urban_door_visibility"))
from check_street_views import run_private


def stage(dest, tests):
    with ZipFile(dest, "w") as package:

        def put(name, data):
            package.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)

        put("maps/VESTIDOR.wad", stage_wad("CXADOQUI", "CXTABMUE", "CXREVOQU"))
        put("ZSCRIPT", (HERE / ("check.zs" if tests else "screening.zs")).read_bytes())
        handler = (
            'AddEventHandlers="TownCheck"'
            if tests
            else 'PlayerClasses="CaelumPlayer" EventHandlers="TownScreening","CaelumCharacterSettings"'
        )
        put(
            "MAPINFO",
            "gameinfo { " + handler + ' }\nmap VESTIDOR "Oficios" { nointermission }\n',
        )


def tests():
    commands = [
        "wait 100",
        "netevent town_setup",
        "wait 12",
        "netevent town_log",
        "wait 10",
        "netevent town_log",
        "netevent town_pain",
        "wait 2",
        "netevent town_log",
        "wait 9",
        "netevent town_die",
        "wait 4",
        "netevent town_log",
        "wait 55",
        "netevent town_log",
        "wait 7",
    ]
    layouts = json.loads((ROOT / "assets/campaign/ATLAS_LAYOUTS.json").read_bytes())
    for name in ["CABAIRES", "MAP03", *sorted(layouts)]:
        wait = (
            170
            if name in ("MAP03", "CABAIRES")
            else 80
            if name in ("CAAT15", "CABAPLAN")
            else 24
        )
        commands += ["map " + name, f"wait {wait}", "netevent town_log", "wait 9"]
        if name in ("MAP03", "CABAIRES"):
            commands += [
                "netevent town_log",
                "wait 4",
                "save trade",
                "wait 12",
                "load trade",
                "wait 48",
                "netevent town_log",
                "wait 10",
            ]
    return commands + ["quit"]


def audit(log):
    if re.search(
        r"VM execution|ORPHAN|Script error|Unknown command|Unable to resolve|Could not find model",
        log,
        re.IGNORECASE,
    ):
        raise RuntimeError("Check the engine log for errors")
    panels = {}
    for name, records in re.findall(r"CHECKPOINT (\w+)\s+((?:FIG .*\n)*)", log):
        panels.setdefault(name, []).append(
            [line.split() for line in records.splitlines()]
        )
    for m in ("CABAIRES", "MAP03"):
        initial, animated, loaded = panels[m]
        assert sorted(q[:7] for q in initial) == sorted(q[:7] for q in loaded)
        assert any(a[8] != b[8] for a, b in zip(initial, animated))
    moon = panels.pop("VESTIDOR")
    assert len(moon) == 5
    assert {q[2] for q in moon[0]} == {
        "CaelumHuntInformativeSpirit",
        "CaelumTarotExampleSpirit",
        "CaelumTarotClone",
    }
    assert any(q[2] == "CaelumMoonDeathImage" for q in moon[3])
    assert not any(
        q[2] in ("CaelumTarotClone", "CaelumMoonDeathImage") for q in moon[-1]
    )
    rows = [r for batch in panels.values() for r in batch[-1]]
    assert len(rows) == len({(r[2], r[3]) for r in rows}) == 151
    assert sum(r[2] == "CaelumCityMerchant" for r in rows) == 72
    assert sum(r[2] == "CaelumAtlasWitness" for r in rows) == 77
    for row in rows:
        assert row[9:11] == ["2", "1"] and int(row[5]) // 3 == int(row[4])
        if row[2] == "CaelumCityMerchant":
            assert row[4] == row[11]
    print(
        "151 distinct service characters. All categories, restore and spirit checks passed."
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--engine", type=Path, required=True)
    cli.add_argument("--game", type=Path, required=True)
    cli.add_argument("--overlay", type=Path)
    cli.add_argument(
        "--mode", choices=("view", "check", "capture", "smoke"), default="view"
    )
    args = cli.parse_args()
    out = ROOT / "build/town-review" / str(time.time_ns())
    out.mkdir(parents=True)
    package = out / "stage.pk3"
    stage(package, args.mode == "check")
    (out / "review.ini").write_text(
        "[GlobalSettings]\nvid_fullscreen=false\ni_pauseinbackground=false\nvid_activeinbackground=true\n"
        "vid_lowerinbackground=false\nsnd_mastervolume=0.05\nvid_preferbackend=1\n"
        "vid_vsync=false\nvid_maxfps=60\nlanguage=es\nr_models=true\n",
        encoding="ascii",
    )
    commands = [
        "screenblocks 12",
        "crosshair 0",
        "r_drawplayersprites false",
        "show_messages false",
        "con_notifytime 0",
        "vid_maxfps 60",
        "wait 70",
        "fov 90",
        "wait 28",
    ]
    if args.mode == "check":
        commands += tests()
    elif args.mode == "capture":
        for i in range(14):
            for a in [0, 42, 180]:
                for j in range(1, 4):
                    commands += [
                        f"netevent town_show {i} {a} {j}",
                        "wait 5",
                        f"screenshot row{i}-{a}-{j}.png",
                        "wait 2",
                    ]
        commands += ["quit"]
    else:
        for key, choice in {
            "rightarrow": "next",
            "leftarrow": "back",
            "r": "spin",
            "v": "turn",
            "z": "close",
            "f": "face",
            "h": "labels",
        }.items():
            commands += [f'bind {key} "netevent town_{choice}"']
        commands += ["netevent town_labels"]
        if args.mode == "smoke":
            commands += [
                "wait 10",
                "netevent town_next",
                "netevent town_spin",
                "wait 20",
                "netevent town_close",
                "wait 10",
                "screenshot sample.png",
                "wait 5",
                "quit",
            ]
    blocks = [commands[i : i + 25] for i in range(0, len(commands), 25)]
    for i, block in enumerate(blocks):
        if i + 1 < len(blocks):
            block += ["wait 1", f"exec step{i + 1}.cfg"]
        (out / f"step{i}.cfg").write_text("; ".join(block) + "\n", encoding="ascii")
    overlay = [str(args.overlay.resolve())] if args.overlay else []
    cmd = [
        str(args.engine.resolve()),
        "-nosound",
        "-noautoload",
        "-iwad",
        str(args.game.resolve()),
        "-file",
        *overlay,
        str(package),
        "-config",
        "review.ini",
        "-savedir",
        ".",
        "-shotdir",
        ".",
        "-window",
        "-width",
        "1280",
        "-height",
        "720",
        "+logfile",
        "engine.log",
        "+map",
        "VESTIDOR",
        "+exec",
        "step0.cfg",
    ]
    print(out, flush=True)
    if args.mode == "view":
        return subprocess.run(cmd, cwd=out, check=False).returncode
    log = out / "engine.log"
    result = run_private(cmd, out, log, time.monotonic() + 900)
    if result:
        raise RuntimeError(f"Native session failed, see {out}")
    if args.mode == "check":
        audit(log.read_text("utf8", errors="replace"))
    elif args.mode == "capture":
        assert len(list(out.glob("row*.png"))) == 126
    else:
        assert (out / "sample.png").is_file()
    return 0


if __name__ == "__main__":
    sys.exit(main())
