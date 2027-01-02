"""Launch a private smoke test or an interactive GZDoom rehearsal for the opening cast."""

from pathlib import Path
import argparse
import sys, time, subprocess

source = Path(__file__).resolve().parent
root = source.parents[1]
here = root / "build/rehearsal1182"
here.mkdir(exist_ok=True, parents=True)
overlay = here / "rehearsal.pk3"
sys.path[:0] = [str(root), str(root / "assets/validation_urban_door_visibility")]

from check_street_views import run_private

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--check", action="store_true")
cli.add_argument("--engine", type=Path, default=Path("C:/Program Files (x86)/GZDoom/gzdoom.exe"))
cli.add_argument("--game", type=Path, default=root / "build/final/caelum_argenteum.ipk3")
flags = cli.parse_args()
engine, game, test = flags.engine.resolve(), flags.game.resolve(), flags.check
for f in [engine, game, overlay]:
    if not f.is_file():
        raise FileNotFoundError(f)
out = here / (("test-" if test else "view-") + str(time.time_ns()))
out.mkdir()
print(out, flush=True)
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
keys = {str(i + 1): "role " + str(i) for i in range(6)}
keys.update(
    {
        "leftarrow": "clip -1",
        "rightarrow": "clip 1",
        "a": "turn -1",
        "d": "turn 1",
        "uparrow": "zoom 1",
        "downarrow": "zoom -1",
        "h": "hud",
        "g": "guard",
        "r": "spin",
        "home": "home",
        "space": "pause",
        "n": "next",
    }
)
cfg = [
    "disableautosave 2",
    "wait 78",
    "event stage_close",
    "netevent stage_start",
    "wait 10",
    "event stage_close",
    "r_drawplayersprites 0",
    "crosshair 0",
    "fov 75",
    "show_messages 0",
    "screenblocks 12",
]
cfg += ["bind " + key + ' "netevent stage_' + value + '"' for key, value in keys.items()]
checks = []
if test:
    import re

    cfg += ["wait 8"]
    for i in range(6):
        for clip in range(24):
            cfg += [f"netevent stage_test {i} {clip} 0", "wait 2"]
            if clip in (0, 1, 3, 6, 10, 18):
                for sample in [0] if clip in (0, 10, 18) else [0, 4 if clip == 1 else 8 if clip == 3 else 48]:
                    n = f"role{i}-clip{clip}-{sample}"
                    checks.append(n)
                    cfg += [
                        f"netevent stage_test {i} {clip} {sample}",
                        "wait 11",
                        "screenshot " + n + ".png",
                        "wait 6",
                    ]
    cfg += ["netevent stage_home", "wait 2"]
    # Repeat the author's inspection from the front and the side.
    for name, events in [
        ("guard", ["role 0", "guard"]),
        ("guard-side", ["turn -6"]),
        ("guard-hand", ["zoom 1"]),
        ("guard-run", ["home", "role 0", "clip 2", "guard"]),
        ("face", ["home", "role 1", "zoom 1", "zoom 1"]),
        ("profile", ["turn 4"]),
        ("fit", ["home", "role 1"]),
        ("fit-side", ["turn 6"]),
        ("fit-back", ["turn 6"]),
    ]:
        for event in events:
            cfg += ["netevent stage_" + event, "wait 3"]
        checks.append(name)
        cfg += ["wait 10", "screenshot " + name + ".png", "wait 6"]
    cfg += ["netevent stage_home", "wait 3"]
    for command in keys.values():
        cfg += ["netevent stage_" + command, "wait 2"]
    for i in range(6):
        cfg += [
            "netevent stage_home",
            f"netevent stage_role {i}",
            "netevent stage_clip 2",
            "netevent stage_spin",
            "wait 16",
            "netevent stage_measure",
            "wait 140",
            "netevent stage_measure",
            "wait 3",
        ]
    cfg += ["quit"]
# GZDoom reads bounded command lines. Chain short groups without breaking the waits.
for i in range(0, len(cfg), 48):
    group = cfg[i : i + 48]
    if i + 48 < len(cfg):
        group.append(f"exec part{i + 48}.cfg")
    (out / ("stage.cfg" if i == 0 else f"part{i}.cfg")).write_text("; ".join(group) + "\n")
args = [
    str(engine),
    "-nosound",
    "-noerrordialog",
    "-noautoload",
    "-iwad",
    str(game),
    "-file",
    str(overlay),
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
    str(out / "stage.cfg"),
]
if test:
    code = run_private(args, out, out / "engine.log", time.monotonic() + 165)
    log = (out / "engine.log").read_text("utf8", errors="replace")
    print(code, log[-238:], flush=True)
    if code or any(
        error in log
        for error in ("Script error", "VM execution aborted", "Shader compilation failed", "Unknown command")
    ):
        raise RuntimeError(f"GZDoom failed, see {out / 'engine.log'}")
    visits = re.findall(r"CA1182 VIEW (\d+) (\d+) (\d+) (-?\d+)", log)
    if len({(i, j) for i, j, _, b in visits if int(b) > 0}) != 144:
        raise ValueError("Missing sprite or clip")
    for name in checks:
        path = out / (name + ".png")
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError(f"Missing capture: {path}")
    for i in range(6):
        for j, k in [(1, 4), (3, 8), (6, 48)]:
            assert (out / f"role{i}-clip{j}-0.png").read_bytes() != (
                out / f"role{i}-clip{j}-{k}.png"
            ).read_bytes()
    import numpy as np

    for i in range(6):
        t = np.array(re.findall(rf"CA1182 RENDER {i} (\d+) ([\d.]+)", log), float)
        assert len(t) > 1
        dt = np.diff(t[:, 1])
        print(
            i,
            "callbacks/s",
            round(1000 / dt.mean(), 2),
            "p95 p99 ms",
            np.percentile(dt, [95, 99]).round(2),
            "tics/s",
            round(1000 * np.ptp(t[:, 0]) / dt.sum(), 2),
        )
    print(len(checks), "captures, 144 selections")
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
