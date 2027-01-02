"""Launch a private smoke test or an interactive GZDoom rehearsal for the full cast."""

from pathlib import Path
import argparse
import sys, time, subprocess

source = Path(__file__).resolve().parent
root = source.parents[1]
here = root / "build/atelier1186"
here.mkdir(exist_ok=True, parents=True)
overlay = here / "elenco.pk3"
sys.path[:0] = [str(root), str(root / "assets/validation_urban_door_visibility")]

from check_street_views import run_private
from wardrobe import OUTFITS

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--check", action="store_true")
cli.add_argument("--engine", type=Path, default=Path("C:/Program Files (x86)/GZDoom/gzdoom.exe"))
cli.add_argument("--game", type=Path, default=root / "build/final/caelum_argenteum.ipk3")
cli.add_argument("--slot", type=int, default=5, choices=range(1, max(OUTFITS) + 1))
cli.add_argument("--quick", action="store_true")
route_args = cli.add_mutually_exclusive_group()
route_args.add_argument("--fauna", action="store_true")
route_args.add_argument("--wardrobe", action="store_true")
cli.add_argument(
    "--only", type=int, nargs="+", choices=range(1, max(OUTFITS) + 1), help="Test a subset of the cast"
)
cli.add_argument("--overlay", type=Path, default=overlay)
flags = cli.parse_args()
engine, game, test = (
    flags.engine.resolve(),
    flags.game.resolve(),
    flags.check or flags.quick or bool(flags.only),
)
overlay = flags.overlay.resolve()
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
keys = {str((i + 1) % 10): "role " + str(n) for i, n in enumerate([1, 15, 74, 78, 82, 92, 106, 107, 109, 75])}
keys.update({"pgup": "cycle -1", "pgdn": "cycle 1", "[": "cycle -1", "]": "cycle 1"})
keys.update(
    {
        "9": "fauna",
        "v": "dress",
        "b": "armor",
        "z": "zupay",
        "t": "item",
        "f": "face",
        "m": "pair",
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
import json

records = json.loads((here / "cast.json").read_bytes())
checks = []
expected = set()
cfg += [
    "wait 6",
    "netevent stage_fauna"
    if flags.fauna
    else "netevent stage_zupay"
    if flags.wardrobe
    else f"netevent stage_role {flags.slot}",
    "wait 5",
]
if flags.fauna and not test:
    cfg += ["netevent stage_face", "wait 3"]
if test:
    import re

    selection = (
        [5, 6, 33, 61, 67, 75, 94, 106, 107, 109, 139] if flags.quick else list(range(1, len(records) + 1))
    )
    if flags.only:
        selection = flags.only
    for n in selection:
        for clip in range(len(records[n - 1]["clips"])):
            if flags.quick and clip not in [0, 1, 3]:
                continue
            expected.add((n - 1, clip))
            cfg += [f"netevent stage_test {n} {clip} 0", "wait 1"]
            if clip == 0:
                cfg += ["wait 21", f"screenshot pose{n:03}.png", "wait 5"]
                checks.append(f"pose{n:03}")
        for phase in (0, 8):
            cfg += [
                f"netevent stage_test {n} 3 {phase}",
                "wait 14",
                f"screenshot strike{n:03}-{phase}.png",
                "wait 3",
            ]
            checks.append(f"strike{n:03}-{phase}")
        if n == 91:
            cfg += ["netevent stage_test 91 18 0", "wait 15", "screenshot guard091.png", "wait 4"]
            checks.append("guard091")
    if flags.fauna:
        route = [row["id"] for row in records if row["fauna"]]
        cfg += [
            "netevent stage_fauna",
            "wait 3",
            "netevent stage_face",
            "wait 18",
            "screenshot face073.png",
            "wait 4",
            "netevent stage_pair",
            "wait 19",
            "screenshot face043.png",
            "wait 4",
            "netevent stage_pair",
            "wait 4",
            "netevent stage_face",
            "wait 3",
            "netevent stage_fauna",
            "wait 2",
        ]
        checks += ["face073", "face043"]
        cfg += ["netevent stage_cycle 1", "wait 2"] * len(route)
        cfg += ["netevent stage_cycle -1", "wait 2"]
    if flags.wardrobe:
        cfg += [
            "netevent stage_zupay",
            "wait 20",
            "screenshot cover033.png",
            "wait 6",
            "netevent stage_dress",
            "wait 4",
        ]
        checks.append("cover033")
        for n in OUTFITS:
            cfg += ["netevent stage_cycle 1", "wait 3"]
        cfg += ["netevent stage_cycle -1", "wait 6"]
        for part in range(1, 5):
            cfg += ["netevent stage_item", "wait 17", f"screenshot item{part}.png", "wait 5"]
            checks.append(f"item{part}")
        cfg += ["netevent stage_armor", "wait 6"]
    samples = (
        [73, 43, 61, 117]
        if flags.fauna
        else [33, 147, 151, 162]
        if flags.wardrobe
        else [6, 33, 61, 67, 106, 107]
    )
    # A single-model inspection should time the model it actually tests.
    if flags.only and len(selection) == 1:
        samples = selection
    for n in samples:
        cfg += [
            "netevent stage_home",
            f"netevent stage_role {n}",
            "netevent stage_clip 2",
            "netevent stage_spin",
            "wait 20",
            "netevent stage_measure",
            "wait 106",
            "netevent stage_measure",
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
    code = run_private(args, out, out / "engine.log", time.monotonic() + 690)
    log = (out / "engine.log").read_text("utf8", errors="replace")
    print(code, log[-238:], flush=True)
    if code or any(
        error in log
        for error in ("Script error", "VM execution aborted", "Shader compilation failed", "Unknown command")
    ):
        raise RuntimeError(f"GZDoom failed, see {out / 'engine.log'}")
    visits = re.findall(r"CA1186 VIEW (\d+) (\d+) (\d+) (-?\d+)", log)
    missing = expected - {(int(i), int(j)) for i, j, _, b in visits if int(b) > 0}
    if missing:
        raise ValueError(sorted(missing)[:8])
    for name in checks:
        assert (out / (name + ".png")).stat().st_size > 0
    for n in selection:
        assert (out / f"strike{n:03}-0.png").read_bytes() != (out / f"strike{n:03}-8.png").read_bytes(), n
    import numpy as np

    if flags.fauna:
        faces = re.findall(r"CA1188 FACE (\d+) ([-.\d]+) ([-.\d]+) ([-.\d]+)", log)
        assert [int(row[0]) for row in faces] == [73, 43, 73]
        angle = np.radians(-49)
        for n, x, y, z in faces:
            cx, cy, cz, distance = records[int(n) - 1]["focus"]
            expected_camera = [
                cx * np.cos(angle) + cy * np.sin(angle) + distance,
                cy * np.cos(angle) - cx * np.sin(angle),
                cz / 1.2,
            ]
            assert np.allclose(expected_camera, np.array([x, y, z], float), atol=0.01), n
        steps = [int(v[0]) + 1 for v in visits]
        circuit = [73, 73, 43, 73, 73, *route, 73, route[-1]]
        assert any(steps[j : j + len(circuit)] == circuit for j in range(len(steps)))
    if flags.wardrobe:
        steps = [int(v[0]) + 1 for v in visits]
        circuit = [
            33,
            *OUTFITS,
            min(OUTFITS),
            max(OUTFITS),
            *([max(OUTFITS)] * 4),
            min(n for n, o in OUTFITS.items() if o["tier"]),
        ]
        assert any(steps[j : j + len(circuit)] == circuit for j in range(len(steps))), steps[-60:]
        cameras = re.findall(r"CA1190 ITEM (\d+) (\d+) ([-.\d]+) ([-.\d]+) ([-.\d]+)", log)
        detail_views = [(n, mode) for n, mode, *_ in cameras]
        for n, mode, x, y, z in cameras:
            h = records[int(n) - 1]["eye"] / 1.2
            index = int(mode)
            angle = np.radians(-41 if index == 5 else -22)
            lateral = -0.19 * h if index == 3 else 0.0
            distance = [0, 28, 49, 22, 29, 48][index]
            aim = [0, 0.89, 0.59, 0.51, 0.145, 0.765][index]
            target = [distance + lateral * np.sin(angle), lateral * np.cos(angle), h * aim]
            assert np.allclose(np.array([x, y, z], float), target, atol=0.01), (n, mode, x, y, z, target)
        assert detail_views[-5:] == [("33", "5")] + [(str(max(OUTFITS)), str(n)) for n in range(1, 5)], (
            detail_views
        )
    for i in [n - 1 for n in samples]:
        t = np.array(re.findall(rf"CA1186 RENDER {i} (\d+) ([\d.]+)", log), float)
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
    print(len(checks), "captures,", len(expected), "selections")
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
