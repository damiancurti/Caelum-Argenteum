"""Compare actual Vulkan presentation on matched #953 checkpoints, on a private desktop."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import sys
import time
import zipfile

import psutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REFERENCE = ROOT / "assets/validation_v5_18_30"
sys.path[:0] = [str(REFERENCE), str(ROOT / "assets/validation_urban_door_visibility")]
from check_street_views import run_private
from cohort import write_admissions
from measure import DEFAULT_LAYER, ENGINE, digest
from formation import arena
from native_window import keep_display_on, release_display

FIXTURES = ROOT / "build/city-doors-siege/perf"
CASES = {"formation": None, "peace": None, "60": "n60", "100": "n100", "160": "matched-160", "400": "matched-400", "650": "matched-650", "800": "n800", "full": "full"}
VIEWS = ("gate_front", "gate_ground", "defender_street", "formation_64")
FIELDS = ("tic", "ms", "census", "attackers", "defenders", "machines", "health", "sum_x", "sum_y",
          "nearby_defenders_in_view_and_los", "camera_active", "x", "y", "z", "yaw", "pitch")
CONFIG = """[GlobalSettings]
vid_vsync=false
vid_maxfps=0
cl_capfps=false
vid_preferbackend=1
r_models=true
vid_fullscreen=false
vid_activeinbackground=true
vid_lowerinbackground=false
i_pauseinbackground=false
win_w=1296
win_h=759
vid_defwidth=1280
vid_defheight=720
snd_mastervolume=0
use_mouse=false
"""
MARKER = re.compile(r"^T985 (\d) ([01]) (.+)$", re.MULTILINE)


class FixtureArchive(zipfile.ZipFile):
    """Keep generated diagnostics identical across independent runs."""
    def writestr(self, member, data, *args, **kwargs):
        if isinstance(member, str):
            member = zipfile.ZipInfo(member, (2000, 1, 1, 0, 0, 0))
        super().writestr(member, data, *args, **kwargs)


def active_engines():
    return {p.info["pid"] for p in psutil.process_iter(["pid", "name"])
            if (p.info["name"] or "").lower() == "gzdoom.exe"}


def quantile(sorted_values, fraction):
    return sorted_values[math.ceil(fraction * len(sorted_values)) - 1]


def run_case(game, stage, case, repeat, output, window, *, patches=None, camera_order=None, render_commands="", after_commands="", allow_drift=False, observer=None, sound=False, map_name="MAP03", expected_resolution="1280 x 720", renderer_samples=False, camera_captures=False):
    folder = output / f"{stage}-{case}-r{repeat}"
    if (folder / "summary.json").exists():
        data = json.loads((folder / "summary.json").read_bytes())
        if data["game_sha256"] != digest(game) or data["window_tics"] != window:
            raise ValueError(f"Output occupied by a different run: {folder}")
        return
    if active_engines():
        raise RuntimeError("GZDoom is already running. Wait for exclusive GPU access.")
    folder.mkdir(parents=True, exist_ok=True)
    trace, logfile = folder / "presentation.csv", folder / "engine.log"
    if trace.exists() or logfile.exists():
        raise ValueError(f"Choose a fresh output directory for a retry: {folder}")
    source = FIXTURES / CASES[case] / "mature.zds" if CASES[case] else None
    begin = 104
    entry = ["+map", "TRPFORM" if case == "formation" else map_name]
    save_hash = None
    if source:
        with zipfile.ZipFile(source) as z:
            with z.open("map03.map.json") as m:
                start_tic = int(re.search(rb'"maptime"\s*:\s*(\d+)', m.read(65536)).group(1))
        begin = 3920 - start_tic
        if begin <= 40:
            raise ValueError("Checkpoint is too late for a matched window")
        shutil.copyfile(source, folder / "comparison.zds")
        save_hash = digest(source)
        entry = ["-loadgame", "comparison.zds"]
    order = [3] if case == "formation" else ([0, 1] if case == "peace" else [0, 1, 2])
    if case in ("60", "100", "400", "800"):
        order = [0]
    if camera_order is not None:
        order = list(camera_order)
    probe = folder / "diagnostic.pk3"
    with zipfile.ZipFile(game) as base, FixtureArchive(probe, "w") as z:
        names = {n.lower(): n for n in base.namelist()}
        map_sha = hashlib.sha256(base.read(names["maps/map03.wad"])).hexdigest()
        meshes = sorted(n for n in names if n.startswith("models/caelum/") and "troop" in n and n.endswith(".md3"))
        def read(name):
            return base.read(names[name.lower()]).decode("utf8").replace("\r\n", "\n")
        if case.isdecimal():
            attackers = round((int(case) - 1) * 0.625)
            write_admissions(read, z, attackers, int(case) - 1 - attackers)
        script = (HERE / ("formation.zs" if case == "formation" else "views.zs")).read_text().replace("BEGIN_TIC", str(begin))
        script = script.replace("SAMPLE_TICS", str(window)).replace("VIEW_COUNT", str(len(order)))
        script = script.replace("VIEW_ORDER", ",".join(map(str, order)))
        if observer is not None:
            script = observer(script)
        z.writestr("ZSCRIPT", 'version "4.14.2"\n' + script)
        mapping = 'gameinfo { AddEventHandlers="Troop985Probe" }'
        if case == "formation":
            body_name = "caelum/world/CaelumPortDefender.zs"
            body = read(body_name)
            anchor = "override void Tick()\n    {"
            if body.count(anchor) != 1:
                raise ValueError("Unknown defender tick source")
            z.writestr(body_name, body.replace(anchor, anchor+'\n        if(level.MapName=="TRPFORM")return;'))
            z.writestr("maps/TRPFORM.wad", arena())
            mapping += '\nmap TRPFORM "Troop formation" { nointermission }'
        if patches is not None:
            patches(read, z)
        z.writestr("MAPINFO", mapping)
    bootstrap = folder / "bootstrap.pk3"
    original = (REFERENCE / "bootstrap.zs").read_text()
    # Keep the saved handler type intact. The peaceful control stays on its ordinary date.
    if not source:
        original = original.replace("if(Age==520)", "if(false && Age==520)")
        if map_name != "MAP03":
            # The Barracas gate coordinates do not belong to other maps.
            if original.count("Camera(0);") != 1:
                raise ValueError("Unknown bootstrap camera initialization")
            original = original.replace("Camera(0);", "")
    if case == "formation":
        original = original.replace("Age++;let user=", "return; Age++;let user=")
    with FixtureArchive(bootstrap, "w") as z:
        z.writestr("ZSCRIPT", 'version "4.14.2"\n' + original)
        z.writestr("MAPINFO", 'gameinfo { AddEventHandlers="CaelumSiege953Bootstrap" }')
    config = folder / "native.ini"
    config.write_text(CONFIG)
    commands = folder / "run.cfg"
    finish = 'screenshot formation.png; wait 6; netevent hide985; wait 8; screenshot empty.png; wait 6; quit' if case == 'formation' else 'quit'
    if after_commands:
        finish = after_commands + '; ' + finish
    prefix = render_commands + '; ' if render_commands else ''
    if renderer_samples:
        if window < 250:
            raise ValueError("GZDoom bench requires five seconds in each view")
        if camera_captures:
            prefix += f'vid_fps 1; wait {begin-20}; '
            for view in order:
                prefix += f'screenshot view{view}.png; wait 20; bench; wait {window+15}; '
            prefix += 'wait 20; '
        else:
            prefix += f'vid_fps 1; wait {begin}; ' + f'bench; wait {window+35}; '*len(order)
        commands.write_text(f'{prefix}wait 25; {finish}\n')
    else:
        commands.write_text(f'{prefix}wait {begin + len(order) * (window + 35) + 25}; {finish}\n')
    os.environ.update(VK_LAYER_PATH=str(DEFAULT_LAYER), VK_INSTANCE_LAYERS="VK_LAYER_CA_presentation",
                      CA_PRESENT_TRACE=str(trace))
    cmd = [str(ENGINE), "-iwad", str(game), "-file", str(bootstrap), str(probe),
           "-noautoload", *([] if sound else ["-nosound"]), "-nomouse", "-rngseed", "428", "-window",
           "-width", "1280", "-height", "720", "-config", str(config), "-savedir", str(folder),
           "-shotdir", str(folder), "+logfile", str(logfile), *entry, "+exec", str(commands)]
    markers = {}
    others = set()
    next_poll = 0
    load_samples = []
    psutil.cpu_percent()
    last_size = 0
    keep_display_on()
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(run_private, cmd, folder, logfile, time.monotonic() + 360)
            while not future.done():
                if time.monotonic() >= next_poll:
                    active = active_engines()
                    load_samples.append((time.perf_counter()*1000, psutil.cpu_percent()))
                    if len(active) > 1:
                        others.update(active)
                    next_poll = time.monotonic() + 2
                if logfile.exists() and logfile.stat().st_size != last_size:
                    text = logfile.read_text("utf8", errors="replace")
                    last_size = logfile.stat().st_size
                    for match in MARKER.finditer(text):
                        view, edge, values = match.groups()
                        row = dict(zip(FIELDS, map(float, values.split()), strict=True))
                        markers.setdefault((int(view), int(edge)), (time.perf_counter() * 1000, row))
                time.sleep(0.012)
            rc = future.result()
    finally:
        release_display()
    log = logfile.read_text("utf8", errors="replace")
    if rc or len(markers) != 2 * len(order) or f"Resolution: {expected_resolution}" not in log:
        raise RuntimeError(f"{folder}: exit={rc}, {len(markers)} markers. {log[-520:]}")
    if case == "formation":
        checks = re.findall(r"F985 count=(\d+) faces=(\d+/\d+/\d+/\d+) visible=(\d+) invalid=(\d+)",log)
        if checks != [("64","16/16/16/16","64","0")]*2 or not (folder/"formation.png").is_file():
            raise ValueError(f"Formation layout, poses or image is invalid: {checks}")
        from PIL import Image, ImageChops
        filled = Image.open(folder/"formation.png").convert("RGB")
        empty = Image.open(folder/"empty.png").convert("RGB")
        delta = ImageChops.difference(filled, empty).crop((180,65,1100,550))
        r,g,b = delta.split()
        max_channel = ImageChops.lighter(ImageChops.lighter(r,g),b)
        pixels = sum(max_channel.histogram()[25:])
        if pixels < 5000:
            raise ValueError(f"Formation absent from native image: {pixels} changed pixels")
    if others:
        raise RuntimeError(f"Another GZDoom session overlapped: {others}. Repeat this case.")
    with trace.open() as stream:
        rows = list(csv.DictReader(l for l in stream if not l.startswith("#")))
    pids = Counter(r["PID"] for r in rows)
    if len(pids) != 1:
        raise ValueError(f"Expected one measured renderer: {pids}")
    times = [(float(r["EntryQPCms"]), r["Result"], r["Swapchain"]) for r in rows]
    if "r_models false" not in render_commands and "r_models=true" not in config.read_text(errors="replace").lower():
        raise ValueError("Model rendering was not enabled")
    observations = {}
    for view in order:
        left, a = markers[view, 1]
        right, b = markers[view, 0]
        samples = [row for row in times if left + 150 < row[0] < right - 150]
        if any(r != "0" for _, r, _ in samples) or len({s for _, _, s in samples}) != 1:
            raise ValueError(("Invalid Vulkan presentation window", case, view))
        points = [t for t, _, _ in samples]
        if any(v <= u for u, v in zip(points, points[1:], strict=False)):
            raise ValueError(("Non-monotonic presentation times", case, view))
        intervals = [v-u for u,v in zip(points, points[1:], strict=False) if v > u]
        if len(intervals) < 10 or not a["camera_active"] or not b["camera_active"]:
            raise ValueError((case, view, len(intervals), a, b))
        required = int(case) if case.isdecimal() else 1590 if case == "full" else None
        if required and (a["census"] != required or (b["census"] != required and not allow_drift)):
            raise ValueError(("unstable cohort", case, a, b))
        if case == "peace" and any(a[k] or b[k] for k in ("attackers", "defenders", "machines")):
            raise ValueError(("siege started in peaceful control", a, b))
        sorted_ms = sorted(intervals)
        cpu = [percent for stamp,percent in load_samples if left < stamp < right]
        observations[VIEWS[view]] = {
            "system_cpu_percent_median": statistics.median(cpu) if cpu else None,
            "marker_qpc_ms": [left, right], "frames": len(intervals), "fps": round(1000/statistics.mean(intervals), 3),
            "p95_ms": round(quantile(sorted_ms, 0.95),3), "p99_ms": round(quantile(sorted_ms, 0.99),3),
            "max_ms": round(max(sorted_ms),3), "tics_s": round((b["tic"]-a["tic"])*1000/(b["ms"]-a["ms"]),3),
            "begin": a, "end": b}
    summary = {"release": stage, "case": case, "repeat": repeat, "window_tics": window,
               "game_sha256": digest(game), "checkpoint_sha256": save_hash,
               "map03_sha256": map_sha, "troop_meshes_in_package": len(meshes),
               "engine_sha256": digest(ENGINE), "layer_sha256": digest(DEFAULT_LAYER/"ca_presentation.dll"),
               "views": observations}
    if case == "formation":
        summary["visible_changed_pixels"] = pixels
    (folder / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(stage, case, repeat, {k:v["fps"] for k,v in observations.items()}, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("stage", choices=["sprites", "models"])
    p.add_argument("output", type=Path)
    p.add_argument("--cases", nargs="+", choices=CASES, default=list(CASES))
    p.add_argument("--pair-with", type=Path, help="Second package; alternate release order between cohorts")
    p.add_argument("--repeat", type=int, default=1)
    p.add_argument("--tics", type=int, default=350)
    a = p.parse_args()
    other = "models" if a.stage == "sprites" else "sprites"
    for i, case in enumerate(a.cases):
        pair = [(a.stage, a.game)]
        if a.pair_with:
            pair.append((other, a.pair_with))
            if (i+a.repeat) % 2:
                pair.reverse()
        for stage, game in pair:
            run_case(game.resolve(), stage, case, a.repeat, a.output.resolve(), a.tics)


if __name__ == "__main__":
    main()
