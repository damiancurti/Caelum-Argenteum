"""Open the Argentine weapon room or check every fit in a private engine session."""

from pathlib import Path
import argparse, json, re, subprocess, sys, time

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0, str(here.parent / "validation_urban_door_visibility"))
from check_street_views import run_private

folder = root / "build/armory1192"
items = json.loads((folder / "catalogue.json").read_bytes())
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--check", action="store_true")
cli.add_argument("--engine", type=Path, default=Path("C:/Program Files (x86)/GZDoom/gzdoom.exe"))
cli.add_argument("--game", type=Path, default=root / "build/final/caelum_argenteum.ipk3")
cli.add_argument("--tour", action="store_true")
opt = cli.parse_args()
out = folder / (("test-" if opt.check else "view-") + str(time.time_ns()))
out.mkdir()
print(out, flush=True)
(out / "review.ini").write_text("""[GlobalSettings]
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
keys = {
    "a": "cycle -1",
    "d": "cycle 1",
    "pgup": "cycle -1",
    "pgdn": "cycle 1",
    "leftarrow": "turn -1",
    "rightarrow": "turn 1",
    "z": "camera 1",
    "i": "camera 2",
    "space": "pause",
    "n": "next",
    "r": "rotate",
    "v": "tour",
    "h": "panel",
    "q": "motion 0",
    "g": "motion 1",
    "e": "motion 2",
    "t": "level",
}
keys.update({str(i): "group " + str(i) for i in range(4)})
cfg = [
    "disableautosave 2",
    "wait 78",
    "event arms_close",
    "netevent arms_start",
    "wait 10",
    "event arms_close",
    "r_drawplayersprites 0",
    "crosshair 0",
    "fov 75",
    "show_messages 0",
    "screenblocks 12",
]
cfg += ["bind " + key + ' "netevent arms_' + value + '"' for key, value in keys.items()]
cfg += ["wait 7"]
if opt.check:
    expected = []

    def action(name, delay=2):
        cfg.extend(["netevent arms_" + name, f"wait {delay}"])

    def shot(stem):
        cfg.extend(["wait 8", f"screenshot {stem}.png", "wait 4"])

    action("group 0")
    for row in items:
        i = row["id"]
        expected.append((i, 1))
        action("motion 0")
        shot(f"weapon{i:02}")
        action("camera 1")
        action("motion 1")
        if i in [1, 3, 7, 11, 13, 14, 15, 16, 17, 20, 24]:
            shot(f"grip{i:02}")
        action("camera 2")
        action("motion 2")
        if i in [3, 11, 16]:
            shot(f"other{i:02}")
        action("camera 2")
        for k in range(row["levels"]):
            action("level", 4)
            expected.append((i, (k + 1) % row["levels"] + 1))
        action("cycle 1", 3)
    expected.append((1, 1))
    for g in (1, 2, 3):
        route = [r["id"] for r in items if r["hands"] == g]
        action("group " + str(g))
        for n in route:
            action("cycle 1")
        action("cycle -1")
        expected.extend((i, 1) for i in [*route, route[0], route[-1]])
    action("pause")
    action("next")
    action("turn 1")
    action("rotate")
    action("group 0")
    action("tour", 190)
    expected.extend([(1, 1), (2, 1)])
    cfg += ["quit"]
elif opt.tour:
    cfg += ["netevent arms_tour"]
for i in range(0, len(cfg), 40):
    block = cfg[i : i + 40]
    if i + 40 < len(cfg):
        block.append(f"exec run{i + 40}.cfg")
    (out / f"run{i}.cfg").write_text("; ".join(block) + "\n", encoding="ascii")
log = out / "engine.log"
args = [
    str(opt.engine.resolve(strict=True)),
    "-nosound",
    "-noerrordialog",
    "-noautoload",
    "-iwad",
    str(opt.game.resolve(strict=True)),
    "-file",
    str((folder / "armory.pk3").resolve(strict=True)),
    "-config",
    str(out / "review.ini"),
    "-savedir",
    str(out),
    "-window",
    "-width",
    "1280",
    "-height",
    "720",
    "+logfile",
    str(log),
    "+map",
    "MAROOM",
    "+exec",
    str(out / "run0.cfg"),
]
if opt.check:
    rc = run_private(args, out, log, time.monotonic() + 280)
    raw = log.read_text("utf8", errors="replace")
    if rc or any(
        s in raw
        for s in [
            "Script error",
            "VM execution aborted",
            "Shader compilation failed",
            "Unknown command",
            "not found in models/",
        ]
    ):
        raise RuntimeError(raw[-1100:])
    changes = [tuple(map(int, m)) for m in re.findall(r"^ARMORY (\d+) (\d+) ", raw, re.M)]
    assert changes[1:] == expected, (changes, expected)
    poses = [
        tuple(map(int, m)) for m in re.findall(r"^ARMPOSE (\d+) (\d+) (\d+) (\d+) (\d+) ", raw, re.M)
    ]
    assert all(
        (r["id"], 1, motion, camera) in {(i, t, m, c) for i, t, m, f, c in poses}
        for r in items
        for motion, camera in [(0, 0), (1, 1), (2, 2)]
    )
    for x in cfg:
        if x.startswith("screenshot "):
            file = x.split()[1]
            assert (out / file).is_file() and "Captured " + file in raw, file
    print(
        len(changes), "selections,", len(poses), "events,", len(list(out.glob("*.png"))), "native views"
    )
else:
    print(
        "GZDoom",
        subprocess.Popen(
            args,
            cwd=out,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
        ).pid,
    )
