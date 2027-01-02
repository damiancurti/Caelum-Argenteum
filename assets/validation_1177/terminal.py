"""Launch a private smoke test or an interactive GZDoom comparison of Domingo's finishes."""

from pathlib import Path
import argparse, json, hashlib
import sys, time, zipfile, subprocess

source = Path(__file__).resolve().parent
root = source.parents[1]
here = root / "build/domingo1169/terminal"
here.mkdir(exist_ok=True, parents=True)
pose = root / "build/grip1176"
finish = root / "build/finish1177"
sys.path[:0] = [str(root), str(root / "assets/validation_urban_door_visibility")]
from assets.validation_1117.terminal import room
from check_street_views import run_private

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--check", action="store_true")
cli.add_argument("--engine", type=Path, default=Path("C:/Program Files (x86)/GZDoom/gzdoom.exe"))
cli.add_argument("--game", type=Path, default=root / "build/final/caelum_argenteum.ipk3")
flags = cli.parse_args()
engine, game, test = flags.engine.resolve(), flags.game.resolve(), flags.check
for f in [engine, game, pose / "guard.md3", pose / "swatches.png", finish / "GLDEFS", finish / "finish.fp"]:
    if not f.is_file():
        raise FileNotFoundError(f)
out = here / (("test-" if test else "view-") + str(time.time_ns()))
out.mkdir()
print(out, flush=True)
model = (root / "src/caelum/data/domingo_modules.modeldef").read_text("utf8").split("    FrameIndex D300 B")[
    0
].replace("CaelumDomingoPilotBody", "CAOld1169").replace("FrameIndex D300 A", "FrameIndex QO69 A") + "}\n"
plain = """Model CAPlain1169
{
    Path "models/trial"
    DontCullBackFaces
    Model 0 "guard.md3"
    Skin 0 "swatches.png"
    FrameIndex QP69 A 0 0
}
"""
model += plain + plain.replace("CAPlain1169", "CANew1169").replace("QP69", "QD69").replace(
    "swatches.png", "real.png"
)
with zipfile.ZipFile(out / "pair.pk3", "w") as pk:

    def put(name, data):
        pk.writestr(zipfile.ZipInfo(name), data)

    put("maps/MAROOM.wad", room().replace(b"lightlevel=208", b"lightlevel=240"))
    for name in ["guard.md3", "swatches.png"]:
        put("models/trial/" + name, (pose / name).read_bytes())
    put("models/trial/real.png", (pose / "swatches.png").read_bytes())
    put("GLDEFS", (finish / "GLDEFS").read_bytes())
    put("shaders/caelum/finish1177.fp", (finish / "finish.fp").read_bytes())
    for key, (_, _, path, expected) in json.loads((source / "surfaces.json").read_text("utf8"))[
        "atlases"
    ].items():
        data = (root / path).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected source: {path}")
        put("models/trial/" + key + ".png", data)
    put("MODELDEF", model)
    put("ZSCRIPT", 'version "4.14.2"\n#include "compare.zs"\n')
    put("compare.zs", (source / "compare.zs").read_bytes())
    put(
        "MAPINFO",
        'gameinfo { AddEventHandlers="CACompare1169" }\nmap MAROOM "Domingo - Materiales" { nointermission }\n',
    )
ini = """[GlobalSettings]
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
"""
(out / "session.ini").write_text(ini)
keys = {
    "4": "pilot",
    "1": "mode 0",
    "2": "mode 1",
    "3": "mode 2",
    "leftarrow": "angle -1",
    "rightarrow": "angle 1",
    "uparrow": "zoom 1",
    "downarrow": "zoom -1",
    "enter": "zoom 1",
    "home": "reset",
    "h": "hud",
    "space": "rotate",
    "a": "angle -1",
    "d": "angle 1",
    "w": "zoom 1",
    "s": "zoom -1",
}
cfg = [
    "disableautosave 2",
    "wait 78",
    "event pair_close",
    "netevent pair_start",
    "wait 10",
    "event pair_close",
    "r_drawplayersprites 0",
    "crosshair 0",
    "fov 75",
    "show_messages 0",
    "screenblocks 12",
]
cfg += ["bind " + key + ' "netevent pair_' + value + '"' for key, value in keys.items()]
cfg += ["wait 12", "screenshot pair.png", "wait 5"]
if test:
    checks = [
        ("reset", "front"),
        ("zoom 1", "torso"),
        ("zoom 1", "faces"),
        ("mode 1", "old"),
        ("mode 2", "new"),
        ("mode 0", "both"),
        ("reset", "rest"),
        ("pilot", "pilot"),
        ("pilot", "return"),
        ("angle 12", "back"),
        ("angle 6", "profile"),
        ("zoom -1", "wide"),
        ("hud", "clean"),
    ]
    for c, n in checks:
        cfg += ["netevent pair_" + c, "wait 6", "screenshot " + n + ".png", "wait 2"]
    cfg += ["netevent pair_rotate", "wait 17", "netevent pair_rotate", "wait 3", "quit"]
(out / "pair.cfg").write_text("; ".join(cfg) + "\n")
args = [
    str(engine),
    "-nosound",
    "-noautoload",
    "-iwad",
    str(game),
    "-file",
    str(out / "pair.pk3"),
    "-config",
    str(out / "session.ini"),
    "-savedir",
    str(out),
    "-window",
    "-width",
    "1280",
    "-height",
    "720",
    "+logfile",
    str(out / "engine.log"),
    "+map",
    "MAROOM",
    "+exec",
    str(out / "pair.cfg"),
]
if test:
    code = run_private(args, out, out / "engine.log", time.monotonic() + 85)
    log = (out / "engine.log").read_text("utf8", errors="replace")
    print(code, log[-880:], flush=True)
    if code or any(
        error in log for error in ("Script error", "VM execution aborted", "Shader compilation failed")
    ):
        raise RuntimeError(f"GZDoom failed, see {out / 'engine.log'}")
    for name in ["pair"] + [name for _, name in checks]:
        path = out / (name + ".png")
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError(f"Missing capture: {path}")
else:
    proc = subprocess.Popen(
        args,
        cwd=out,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
    )
    print("GZDoom", proc.pid, flush=True)
