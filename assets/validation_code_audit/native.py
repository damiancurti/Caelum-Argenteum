"""Exercise the same case-insensitive field bindings in an isolated MAP02 game."""

import argparse
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_troop_performance"))
import compare as native


def run(game, out):
    out.mkdir(parents=True, exist_ok=False)
    log = out / "engine.log"
    cfg = out / "native.ini"
    cfg.write_text(native.CONFIG.replace("snd_mastervolume=0", "snd_mastervolume=0.05"))
    command = out / "run.cfg"
    command.write_text("wait 80; quit\n")
    probe = out / "probe.pk3"
    with native.FixtureArchive(probe, "w") as archive:
        archive.writestr("MAPINFO", 'gameinfo { AddEventHandlers="Audit1036" }')
        archive.writestr(
            "ZSCRIPT", b'version "4.14.2"\n' + (HERE / "fields.zs").read_bytes()
        )
    args = [
        str(native.ENGINE),
        "-iwad",
        str(game),
        "-file",
        str(probe),
        "-noautoload",
        "-nomouse",
        "-window",
        "-width",
        "1280",
        "-height",
        "720",
        "-config",
        str(cfg),
        "-savedir",
        str(out),
        "+logfile",
        str(log),
        "+map",
        "MAP02",
        "+exec",
        str(command),
    ]
    rc = native.run_private(args, out, log, time.monotonic() + 100)
    text = log.read_text("utf8", errors="replace")
    rows = [line for line in text.splitlines() if line.startswith("AUDIT ")]
    print(*rows, sep="\n")
    expected = [
        "AUDIT batch=1 recipe=176",
        "AUDIT legacy=1 cleared=1 reused=1",
        "AUDIT leader=1 trail=1",
        "AUDIT same=1",
        "AUDIT cleared=1 trail=0",
        "AUDIT sleep=1 chair=0",
        "AUDIT awake=1",
        "AUDIT duration=1",
        "AUDIT end",
    ]
    if rc or any(line not in rows for line in expected):
        raise RuntimeError(text[-1000:])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.game.resolve(), args.output.resolve())
