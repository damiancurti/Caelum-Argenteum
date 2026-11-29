"""Measure static rendering while the native pause actually stops MAP03 game tics."""

import argparse
import csv
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import time
from zipfile import ZipFile
from measure import (
    DEFAULT_GAME,
    DEFAULT_LAYER,
    DEFAULT_OUT,
    ENGINE,
    FATAL,
    HERE,
    digest,
)
from cohort import write_member


def sample(out, mode, save, game, layer):
    while (out / "pause-native").exists():
        time.sleep(1)
    folder = out / ("paused-" + mode)
    folder.mkdir(parents=True, exist_ok=False)
    log = folder / "engine.log"
    trace = folder / "presents.csv"
    cfg = folder / "commands.cfg"
    flags = {
        "visible": "",
        "nothings": "gl_render_things false; ",
        "noscene": "gl_render_things false; gl_render_walls false; gl_render_flats false; ",
    }[mode]
    cfg.write_text(
        flags + "wait 110; echo CA953_PAUSING; pause; wait 550; pause; wait 15; quit\n"
    )
    ini = folder / "native.ini"
    ini.write_text(
        "[GlobalSettings]\nvid_vsync=false\nvid_maxfps=0\ncl_capfps=false\nvid_preferbackend=1\nvid_fullscreen=false\nvid_activeinbackground=true\nvid_lowerinbackground=false\ni_pauseinbackground=false\nwin_w=1296\nwin_h=759\nsnd_mastervolume=0\nuse_mouse=false\n"
    )
    with ZipFile(folder / "pause.pk3", "w") as z:
        write_member(
            z, "ZSCRIPT", 'version "4.14.2"\n' + (HERE / "paused.zs").read_text()
        )
        write_member(
            z, "MAPINFO", 'gameinfo { AddEventHandlers="Caelum953PauseProbe" }\n'
        )
    cmd = [
        str(ENGINE),
        "-iwad",
        str(game),
        "-file",
        str(save.parent / "bootstrap.pk3"),
        str(folder / "pause.pk3"),
        "-noautoload",
        "-nosound",
        "-nomouse",
        "-rngseed",
        "428",
        "-window",
        "-width",
        "1280",
        "-height",
        "720",
        "-config",
        str(ini),
        "-savedir",
        str(save.parent),
        "-loadgame",
        save.name,
        "+logfile",
        str(log),
        "+exec",
        str(cfg),
    ]
    env = os.environ.copy()
    env.update(
        VK_LAYER_PATH=str(layer),
        VK_INSTANCE_LAYERS="VK_LAYER_CA_presentation",
        CA_PRESENT_TRACE=str(trace),
    )
    markers = {}
    lines = ""
    stop = time.monotonic() + 95
    with (folder / "process.log").open("wb") as stream:
        p = subprocess.Popen(cmd, cwd=folder, env=env, stdout=stream, stderr=stream)
        try:
            while p.poll() is None:
                lines = log.read_text(errors="replace") if log.exists() else ""
                for side, tic, age, things, walls, flats in re.findall(
                    r"CA953_PAUSE (BEGIN|END) tic=(\d+) age=(\d+) things=(\d+) walls=(\d+) flats=(\d+)",
                    lines,
                ):
                    markers.setdefault(
                        side,
                        (
                            time.perf_counter() * 1000,
                            int(tic),
                            int(age),
                            int(things),
                            int(walls),
                            int(flats),
                        ),
                    )
                if any(msg.lower() in lines.lower() for msg in FATAL):
                    raise ValueError(str(log))
                if time.monotonic() > stop:
                    raise TimeoutError(str(log))
                time.sleep(0.015)
        finally:
            if p.poll() is None:
                p.terminate()
                p.wait()
    if (
        p.returncode
        or set(markers) != {"BEGIN", "END"}
        or "Resolution: 1280 x 720" not in lines
    ):
        raise ValueError(f"Missing pause control in {log}")
    a, b = markers["BEGIN"], markers["END"]
    expected = (int(mode == "visible"), int(mode != "noscene"), int(mode != "noscene"))
    if a[1:] != b[1:] or a[3:] != expected:
        raise ValueError(f"Simulation advanced or wrong draw layers: {markers}")
    with trace.open() as stream:
        presents = [
            float(r["EntryQPCms"])
            for r in csv.DictReader(line for line in stream if not line.startswith("#"))
            if int(r["PID"]) == p.pid
            and r["Result"] == "0"
            and a[0] + 150 < float(r["EntryQPCms"]) < b[0] - 150
        ]
    deltas = sorted(y - x for x, y in zip(presents, presents[1:]) if y > x)
    if len(deltas) < 15:
        raise ValueError(f"Too few pause presents in {log}")
    result = {
        "mode": mode,
        "fps": 1000 / statistics.mean(deltas),
        "p95_ms": deltas[math.ceil(0.95 * len(deltas)) - 1],
        "p99_ms": deltas[math.ceil(0.99 * len(deltas)) - 1],
        "observations": len(deltas),
        "map_tic": a[1],
        "world_ticks_since_load": a[2],
        "elapsed_qpc_ms": b[0] - a[0],
        "save_sha256": digest(save),
        "game_sha256": digest(game),
        "intervals_ms": [
            round(y - x, 4) for x, y in zip(presents, presents[1:]) if y > x
        ],
    }
    (folder / "paused.json").write_text(json.dumps(result, indent=2) + "\n")
    print(mode, "FPS", round(result["fps"], 2), "fixed tic", a[1], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("visible", "nothings", "noscene"))
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = parser.parse_args()
    sample(
        a.out.resolve(),
        a.mode,
        a.out.resolve() / "full/mature.zds",
        DEFAULT_GAME,
        DEFAULT_LAYER,
    )
