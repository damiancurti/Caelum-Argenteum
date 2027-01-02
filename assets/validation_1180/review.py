"""Run the project's animated hall, with optional per-stage telemetry and individual captures."""

import argparse
import json
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from catalog import HERE, OUT, ROOT, index, room, stations

sys.path.insert(0, str(HERE.parent / "validation_urban_door_visibility"))
from check_street_views import run_private


def instrument(source):
    tags = sorted({key[0] for *_, frames in stations(index()) for key in frames})
    trace = """if(testing && clockTics<StepCount(i)*BEATS && (t==0 || prevFrame[i]!=fig.frame || prevSprite[i]!=fig.sprite))
                Console.Printf("SAMPLE %d %d %d %d %d",i+1,step,t,fig.sprite,fig.frame);
            """
    assert "seen[i]|=" in source
    source = source.replace("seen[i]|=", trace + "seen[i]|=")
    lookup = (
        """static const String knownKeys[]={"""
        + ",".join(map(json.dumps, tags))
        + """};
        for(int k=0;k<knownKeys.Size();k++)
            Console.Printf("LOOKUP %s %d",knownKeys[k],Actor.GetSpriteIndex(knownKeys[k]));
        """
    )
    lookup = lookup.replace("knownKeys.Size()", str(len(tags)))
    return source.replace("ready=true;", lookup + "ready=true;")


def start(args):
    game = args.game.resolve(strict=True)
    out = OUT / (args.mode + "-" + str(time.time_ns()))
    out.mkdir(parents=True)
    print(out, flush=True)
    current = room.build(out, game)
    cfg = room.controls(out, False, False)
    data = cfg.read_text("ascii")
    if args.mode != "visit":
        with zipfile.ZipFile(current) as z:
            files = {name: z.read(name) for name in z.namelist()}
        current = out / "tracked.pk3"
        with zipfile.ZipFile(current, "w") as z:
            for name, payload in files.items():
                if name == "ZSCRIPT":
                    payload = instrument(payload.decode("utf8")).encode("utf8")
                z.writestr(zipfile.ZipInfo(name), payload)
        seq = ["fov 76", "wait 85", "netevent hall_test", "wait 26", "screenshot general.png", "wait 965"]
        if args.mode == "quick":
            order = [1, 18, 32, 33, 41, 61, 67, 74, 75, 77, 82, 106, 107]
        else:
            order = list(range(1, len(room.roster()) + 1))
        seq += ["netevent hall_sample 0 31", "wait 5", "exec frame0.cfg"]
        for idx, slot in enumerate(order):
            cmds = [f"netevent hall_focus {slot}", "wait 12", f"screenshot pose{slot:03}.png", "wait 3"]
            if args.mode == "after":
                cmds += [
                    "netevent hall_hide 1",
                    "wait 10",
                    f"screenshot hidden{slot:03}.png",
                    "wait 3",
                    "netevent hall_hide 0",
                    "wait 5",
                ]
            cmds.append(f"exec frame{idx + 1}.cfg" if idx + 1 < len(order) else "quit")
            (out / f"frame{idx}.cfg").write_text("; ".join(cmds) + "\n", "ascii")
        data += "\n" + "; ".join(seq) + "\n"
    cfg.write_text(data, "ascii")
    ini = out / "review.ini"
    ini.write_text(
        "[GlobalSettings]\nvid_preferbackend=1\nvid_activeinbackground=true\ni_pauseinbackground=false\nvid_lowerinbackground=false\nsnd_mastervolume=0.05\nsnd_musicvolume=0\nlanguage=es\nr_models=true\n"
    )
    log = out / "motor.log"
    files = [] if args.mode == "before" else [str((OUT / "overlay").resolve(strict=True))]
    command = [
        str(args.engine.resolve(strict=True)),
        "-nosound",
        "-noautoload",
        "-iwad",
        str(game),
        "-file",
        *files,
        str(current),
        "-config",
        str(ini),
        "-savedir",
        str(out),
        "-shotdir",
        str(out),
        "-window",
        "-width",
        "1280",
        "-height",
        "720",
        "+logfile",
        str(log),
        "+map",
        "SALA976",
        "+exec",
        str(cfg),
    ]
    if args.mode == "visit":
        proc = subprocess.Popen(
            command,
            cwd=out,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
        )
        print("GZDoom", proc.pid)
        return
    status = run_private(command, out, log, time.monotonic() + 390)
    s = log.read_text("utf8", errors="replace")
    errors = re.findall(
        r"(?im)^.*(?:script error|VM execution aborted|unknown identifier|execution could not continue|model not found|invalid frame index|unknown texture|unknown command|failed to compile|shader error).*$",
        s,
    )
    if errors or status or s.count("HALL audit ") != len(room.roster()):
        raise ValueError((status, errors[:10], s[-520:]))
    events = re.findall(r"(?:HALL station (\d+)|Captured pose(\d+).png)", s)
    assert [int(i or j) for i, j in events] == [k for k in order for _ in range(2)], "Camera lag"
    for slot in order:
        for prefix in ["pose", "hidden"] if args.mode == "after" else ["pose"]:
            if not (out / f"{prefix}{slot:03}.png").is_file():
                raise ValueError((slot, prefix))
    print("Completed", len(order), "views and", s.count("HALL audit "), "tracks")
    (OUT / f"{args.mode}.txt").write_text(out.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["before", "after", "quick", "visit"])
    parser.add_argument("--engine", type=Path, default=Path("C:/Program Files (x86)/GZDoom/gzdoom.exe"))
    parser.add_argument("--game", type=Path, default=ROOT / "build/final/caelum_argenteum.ipk3")
    start(parser.parse_args())
