"""Run independent checks against the actual public fitting-room controls on a silent private desktop."""

from collections import namedtuple
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(ROOT / "assets/validation_v5_18_15"),
    str(ROOT / "assets/validation_urban_door_visibility"),
]
from fitting_room import binding, controls, fixture
from check_street_views import run_private

HERE = Path(__file__).resolve().parent
ENGINE = Path("C:/Program Files (x86)/GZDoom/gzdoom.exe")
FIELDS = "number form item combined weapon_on weapon weapon_tier shield_on shield shield_tier head chest hands feet head_tier chest_tier hands_tier feet_tier weapon_key shield_key head_key chest_key hands_key feet_key compatible floor"
Snapshot = namedtuple("Snapshot", FIELDS)


def catalogue():
    rows = json.loads(
        (ROOT / "assets/source/art/worn_equipment_904/MODULES.json").read_bytes()
    )
    return [(-1, 0, 1)] + [binding(row["module"]) for row in rows]


def prepare(game, out, gallery=None):
    out.mkdir(exist_ok=True, parents=True)
    if gallery is None:
        gallery, sockets = fixture(out, game)
    else:
        sockets = catalogue()
    return gallery, sockets


def probe(path, handler, source):
    with ZipFile(path, "w", ZIP_DEFLATED) as z:
        z.writestr("MAPINFO", 'gameinfo {AddEventHandlers="' + handler + '"}')
        z.writestr("ZSCRIPT", source)


def run(game, out, gallery, observers, commands, seconds=180):
    cfg = controls(out, [])

    def following(file):
        return f'exec "{(out/file).as_posix()}"'

    with cfg.open("a", encoding="utf8") as f:
        f.write(
            "\nwait 90; crosshair 0; con_notifytime 0; r_drawplayersprites false; "
            + following("qa0.cfg")
            + "\n"
        )
    # Short files also work with the command queue limit in GZDoom 4.14.2.
    for i, command in enumerate(commands):
        tail = "quit" if i + 1 == len(commands) else following(f"qa{i+1}.cfg")
        (out / f"qa{i}.cfg").write_text("; ".join(command + [tail]), encoding="ascii")
    ini = out / "silent.ini"
    ini.write_text(
        "[GlobalSettings]\nsnd_mastervolume=0\nsnd_musicvolume=0\nsnd_sfxvolume=0\nvid_preferbackend=1\n"
        "vid_fullscreen=false\ni_pauseinbackground=false\nvid_activeinbackground=true\n",
        encoding="ascii",
    )
    log = out / "engine.log"
    args = [
        str(ENGINE),
        "-noautoload",
        "-nosound",
        "-iwad",
        str(game),
        "-file",
        str(gallery),
        *(str(o) for o in observers),
        "-config",
        str(ini),
        "-shotdir",
        str(out),
        "-window",
        "-rngseed",
        "993",
        "+logfile",
        str(log),
        "+map",
        "VESTIDOR",
        "+exec",
        str(cfg),
    ]
    status = run_private(args, out, log, time.monotonic() + seconds)
    raw = log.read_text("utf8", errors="replace")
    if (
        status
        or "Vulkan device:" not in raw
        or "FIT_CHECK_FAIL" in raw
        or "Execution could not continue" in raw
    ):
        raise RuntimeError(raw[-1800:])
    return raw


def read_states(raw):
    return [
        Snapshot(*map(int, line.split()[1:]))
        for line in raw.splitlines()
        if line.startswith("FIT_CHECK ")
    ]
