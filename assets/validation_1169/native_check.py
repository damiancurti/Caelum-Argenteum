"""Run a static model review on an isolated desktop using an existing standalone build."""

from pathlib import Path
import sys
import time
import zipfile
import argparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "build/domingo1169"
sys.path[:0] = [str(ROOT), str(ROOT / "assets/validation_urban_door_visibility")]
from check_street_views import run_private
from assets.validation_1117.terminal import room


def run(level, game, engine):
    folder = OUT / (level + "-" + str(time.time_ns()))
    folder.mkdir()
    print(folder, flush=True)
    with zipfile.ZipFile(folder / "review.pk3", "w") as pk:
        for name in ["guard.md3", "swatches.png"]:
            pk.writestr("models/trial/" + name, (OUT / name).read_bytes())
        pk.writestr("maps/MAROOM.wad", room().replace(b"lightlevel=208", b"lightlevel=240"))
        pk.writestr("ZSCRIPT", 'version "4.14.2"\n#include "probe.zs"\n')
        pk.writestr(
            "MAPINFO",
            'gameinfo { AddEventHandlers="CAProbe1169" }\nmap MAROOM "Domingo" { nointermission }\n',
        )
        pk.writestr(
            "MODELDEF",
            """Model CAStudy1169
{
    Path "models/trial"
    DontCullBackFaces
    Model 0 "guard.md3"
    Skin 0 "swatches.png"
    FrameIndex QD69 A 0 0
}
""",
        )
        pk.writestr("probe.zs", (HERE / "probe.zs").read_bytes())
    (folder / "session.ini").write_text("""[GlobalSettings]
vid_preferbackend=1
r_models=true
vid_fullscreen=false
vid_activeinbackground=true
i_pauseinbackground=false
vid_lowerinbackground=false
snd_mastervolume=0.05
snd_musicvolume=0
vid_maxfps=60
language=es
show_messages=false
use_mouse=false
""")
    shots = [
        ("front", 0, 96, 0),
        ("shield", 38, 98, 0),
        ("profile", 90, 116, 0),
        ("rear", 175, 98, 0),
        ("face", -18, 40, 0),
        ("distance", -19, 235, 0),
    ]
    if level != "MAROOM":
        shots = [("gate", 22, 132, 0), ("street", 18, 195, 90), ("reverse", -23, 141, 122)]
    cmd = "wait 86; event study_close; r_drawplayersprites 0; crosshair 0; fov 75; show_messages 0; screenblocks 12; "
    for name, angle, dist, view in shots:
        cmd += f"netevent study_shot {angle} {dist} {view}; wait 17; event study_close; wait 6; screenshot {name}.png; wait 5; "
    (folder / "review.cfg").write_text(cmd + "quit\n")
    log = folder / "engine.log"
    args = [
        str(engine),
        "-nosound",
        "-noautoload",
        "-iwad",
        str(game),
        "-file",
        str(folder / "review.pk3"),
        "-config",
        str(folder / "session.ini"),
        "-savedir",
        str(folder),
        "-window",
        "-width",
        "1280",
        "-height",
        "720",
        "+logfile",
        str(log),
        "+map",
        level,
        "+exec",
        str(folder / "review.cfg"),
    ]
    code = run_private(args, folder, log, time.monotonic() + 135)
    report = log.read_text("utf8", errors="replace") if log.exists() else ""
    if (
        code
        or report.count("STUDY1169 ") != len(shots)
        or any(not (folder / (s[0] + ".png")).is_file() for s in shots)
    ):
        print(report[-1600:])
        raise RuntimeError(f"Cannot verify all {level} views (exit {code}).")
    print(level, len(shots), "captures", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, default=Path("C:/Program Files (x86)/GZDoom/gzdoom.exe"))
    parser.add_argument("--game", type=Path, default=ROOT / "build/final/caelum_argenteum.ipk3")
    parser.add_argument("maps", nargs="*", default=["MAROOM", "MAP03"])
    opts = parser.parse_args()
    for level in opts.maps:
        run(level, opts.game.resolve(), opts.engine.resolve())
