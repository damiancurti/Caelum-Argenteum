"""Private, muted MAP03 roster/control measurements on the released independent IPK3."""

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "assets/validation_v5_18_22"))
from run_layouts import ENGINE, FATAL
from cohort import build_cohort, write_admissions
from native_window import keep_display_on, release_display, restore_game

DEFAULT_GAME = ROOT / "build/CaelumArgenteum-5.18.28-animales/caelum_argenteum.ipk3"
DEFAULT_LAYER = ROOT / "build/issue840-rebuild-layer06"
DEFAULT_OUT = ROOT / "build/city-doors-siege/perf"
MARK = re.compile(
    r"CA953 (BEGIN|END) t=(\d+) ms=([\d.]+) census=(\d+) a=(\d+) d=(\d+) machines=(\d+) guns=(\d+) actors=(\d+) inventory=(\d+)"
)
OBSERVATIONS = (
    "census",
    "attackers",
    "defenders",
    "machines",
    "guns",
    "actors",
    "inventory",
)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def patch_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(old)
    return source.replace(old, new)


def overlay(game, path, target, mode, begin, length, attack_budget=None):
    with zipfile.ZipFile(game) as base, zipfile.ZipFile(path, "w") as addon:
        names = {n.lower(): n for n in base.namelist()}

        def read(name):
            return base.read(names[name.lower()]).decode("utf8").replace("\r\n", "\n")

        if target:
            attackers = (
                round((target - 1) * 0.625) if attack_budget is None else attack_budget
            )
            defenders = target - 1 - attackers
            write_admissions(read, addon, attackers, defenders)
        if mode in ("bodytick", "bodytick_nothings", "bodytick_freeze"):
            name = "caelum/actors/CaelumCombatActor.zs"
            s = read(name)
            anchor = "override void Tick()\n    {"
            addon.writestr(name, patch_once(s, anchor, anchor + "\n        return;"))
        if mode == "siege_ai":
            name = "caelum/world/CaelumPortSiege.zs"
            s = read(name)
            m = re.search(r"static bool Pulse\(CaelumCombatActor body\)\s*\{", s)
            if m is None:
                raise ValueError("missing siege pulse")
            addon.writestr(name, s[: m.end()] + "\n        return true;" + s[m.end() :])
        if mode == "npc_thermal":
            name = next(n for n in names if n.endswith("/caelumthermalruntime.zs"))
            s = read(name)
            m = re.search(r"static void NPCStep\([^)]*\)\s*\{", s)
            if m is None:
                raise ValueError("missing NPC thermal step")
            addon.writestr(name, s[: m.end()] + "\n        return;" + s[m.end() :])
        if mode == "contamination_thinkers":
            for name in (
                "caelum/survival/CaelumContaminationObject.zs",
                "caelum/survival/CaelumContaminationContact.zs",
            ):
                s = read(name)
                anchor = "override void Tick()\n    {"
                addon.writestr(
                    name, patch_once(s, anchor, anchor + "\n        return;")
                )
        auxiliary = (
            """if(Age==2){int amount=0;let it=ThinkerIterator.Create("Inventory");Array<Inventory> carried;Inventory item;
            while((item=Inventory(it.Next()))!=null){if(item.Owner!=null)carried.Push(item);}
            for(int i=0;i<carried.Size();i++){carried[i].ChangeStatNum(Thinker.STAT_FIRST_THINKING-2);amount++;}
            Console.Printf("CA953_HELD_PAUSED %d",amount);}"""
            if mode == "held_inventory"
            else ""
        )
        profile = (
            """ui int PreviousRenderTic;
            override void RenderOverlay(RenderEvent e){if(Age>=BEGIN_TIC && Age<END_TIC){if(PreviousRenderTic>0)Console.Printf("CA953_FRAME t=%d grouped=%d",level.time,level.time-PreviousRenderTic);PreviousRenderTic=level.time;}}"""
            if mode == "profile"
            else ""
        )
        marks = (
            'if(Age>BEGIN_TIC && Age<END_TIC && (Age-BEGIN_TIC)%100==0)Report("STEP");'
            if mode == "deployment"
            else ""
        )
        observer = (
            (HERE / "observer.zs")
            .read_text()
            .replace("PROFILE_OVERLAY", profile)
            .replace("DEPLOY_MARKS", marks)
            .replace("BEGIN_TIC", str(begin))
            .replace("END_TIC", str(begin + length))
            .replace("AUX_CONTROL", auxiliary)
        )
        addon.writestr("ZSCRIPT", 'version "4.14.2"\n' + observer)
        addon.writestr("MAPINFO", 'gameinfo { AddEventHandlers="Caelum953Probe" }')


def run(args):
    # Cooperate with another authorized native suite between independent runs.
    while (args.out / "pause-native").is_file():
        time.sleep(1)
    folder = args.out.resolve() / args.label
    folder.mkdir(parents=True, exist_ok=False)
    release = ROOT / "build/CaelumArgenteum-5.18.30-ciudades/caelum_argenteum.ipk3"
    game = (args.game or (release if args.mode == "manual" else DEFAULT_GAME)).resolve()
    layer = args.layer.resolve()
    save = args.save.resolve() if args.save else None
    if save and not save.is_file():
        raise ValueError(save)
    if save is None and args.mode not in ("normal", "deployment", "manual"):
        raise ValueError("A subsystem comparison requires a common native save")
    # Let the final native reinforcement group move before saving the comparison state.
    begin = (
        110
        if save
        else (
            1650
            if args.screen and args.target <= 400
            else 2700
            if args.screen and args.target <= 800
            else 3920
        )
    )
    if save and args.target:
        with (
            zipfile.ZipFile(save) as checkpoint,
            checkpoint.open("map03.map.json") as level,
        ):
            saved_time = re.search(rb'"maptime"\s*:\s*(\d+)', level.read(65536))
        if not saved_time:
            raise ValueError("Checkpoint has no MAP03 tic")
        begin = 3920 - int(saved_time.group(1))
        if begin < 35:
            raise ValueError("Insufficient warm-up before the matched cohort window")
    if args.mode == "deployment":
        begin = 650
    if args.mode == "manual":
        # Even a small admitted cohort retains the production cursor over all homes.
        begin = 1000
    length = args.tics
    with zipfile.ZipFile(folder / "bootstrap.pk3", "w") as z:
        z.writestr(
            "ZSCRIPT", 'version "4.14.2"\n' + (HERE / "bootstrap.zs").read_text()
        )
        z.writestr("MAPINFO", 'gameinfo { AddEventHandlers="CaelumSiege953Bootstrap" }')
    if args.mode == "manual":
        attackers = (
            args.attackers
            if args.attackers is not None
            else round((args.target - 1) * 0.625)
        )
        build_cohort(
            game, folder / "bootstrap.pk3", attackers, args.target - 1 - attackers
        )
    overlay(
        game,
        folder / "diagnostic.pk3",
        0 if args.mode == "manual" else args.target,
        args.mode,
        begin,
        length,
        args.attackers,
    )
    ini = folder / "native.ini"
    width, height = (1920, 1080) if args.height == 1080 else (1280, 720)
    fullscreen = height == 1080
    ini.write_text(
        f"[GlobalSettings]\nvid_vsync=false\nvid_maxfps=0\ncl_capfps=false\nvid_preferbackend=1\nvid_fullscreen={str(fullscreen).lower()}\nvid_activeinbackground=true\nvid_lowerinbackground=false\ni_pauseinbackground=false\nwin_w={width + 16}\nwin_h={height + 39}\nvid_defwidth={width}\nvid_defheight={height}\nsnd_mastervolume=0\nuse_mouse=false\n"
    )
    flags = {
        "nothings": "gl_render_things false",
        "bodytick_nothings": "gl_render_things false",
        "freeze_nothings": "gl_render_things false; freeze",
        "noterrain": "gl_render_walls false; gl_render_flats false",
        "no_scene_layers": "gl_render_walls false; gl_render_flats false; gl_render_things false",
        "freeze": "freeze",
        "bodytick_freeze": "freeze",
        "profile": "stat think",
    }.get(args.mode, "")
    cfg = folder / "run.cfg"
    if save:
        commands = (
            f"{flags}; wait {begin + length + 35}; quit"
            if flags
            else f"wait {begin + length + 35}; quit"
        )
    else:
        commands = f"wait 30; i_timescale {args.warm_speed}; wait {begin - 280}; i_timescale 1; wait 80; save mature; wait {length + 205}; quit"
    if args.mode in ("deployment", "manual"):
        commands = f"wait {begin + length + 35}; quit"
    if args.mode == "profile":
        commands = (
            "stat think; wait 45; bench; wait 65; "
            + (
                "; wait 19; ".join(
                    f"echo CA953T{i}; profilethinkers -t" for i in range(35)
                )
            )
            + "; wait 80; quit"
        )
    cfg.write_text(commands + "\n")
    trace = folder / "presents.csv"
    log = folder / "engine.log"
    env = os.environ.copy()
    env.update(
        VK_LAYER_PATH=str(layer),
        VK_INSTANCE_LAYERS="VK_LAYER_CA_presentation",
        CA_PRESENT_TRACE=str(trace),
    )
    cmd = [
        str(ENGINE),
        "-iwad",
        str(game),
        "-file",
        str(folder / "bootstrap.pk3"),
        str(folder / "diagnostic.pk3"),
        "-noautoload",
        "-nosound",
        "-nomouse",
        "-rngseed",
        "428",
        "-fullscreen" if fullscreen else "-window",
        "-width",
        str(width),
        "-height",
        str(height),
        "-config",
        str(ini),
        "-savedir",
        str(save.parent if save else folder),
    ]
    if save:
        cmd += ["-loadgame", save.name]
    else:
        cmd += ["+map", "MAP03"]
    cmd += ["+logfile", str(log), "+exec", str(cfg)]
    meta = {
        "resolution": [width, height],
        "window_mode": "fullscreen" if fullscreen else "windowed",
        "label": args.label,
        "target": args.target,
        "mode": args.mode,
        "save": str(save) if save else None,
        "save_sha256": digest(save) if save else None,
        "game_sha256": digest(game),
        "survey_sha256": digest(folder / "diagnostic.pk3"),
        "layer_sha256": digest(layer / "ca_presentation.dll"),
        "engine_sha256": digest(ENGINE),
        "observer_sha256": digest(HERE / "observer.zs"),
    }
    (folder / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    stamps = {}
    text = ""
    last_size = 0
    deadline = time.monotonic() + 410
    if args.foreground:
        meta["display_request"] = keep_display_on()
    with (folder / "process.log").open("wb") as stream:
        proc = subprocess.Popen(cmd, cwd=folder, env=env, stdout=stream, stderr=stream)
        try:
            while proc.poll() is None:
                if log.exists() and log.stat().st_size != last_size:
                    raw = log.read_bytes()
                    last_size = len(raw)
                    text = raw.decode("utf8", errors="replace")
                    if (
                        args.foreground
                        and not meta.get("window_restoration")
                        and "MAP03 -" in text
                    ):
                        meta["window_restoration"] = restore_game(proc.pid)
                        (folder / "window.json").write_text(
                            json.dumps(meta["window_restoration"])
                        )
                    for m in MARK.finditer(text):
                        side, tic, ms, *counts = m.groups()
                        stamps.setdefault(
                            side,
                            (
                                time.perf_counter() * 1000,
                                int(tic),
                                float(ms),
                                dict(zip(OBSERVATIONS, map(int, counts))),
                            ),
                        )
                    fatal = next((x for x in FATAL if x.lower() in text.lower()), None)
                    if fatal:
                        raise RuntimeError(f"{fatal}: {log}")
                if time.monotonic() > deadline:
                    raise TimeoutError(str(log))
                time.sleep(0.012)
            if proc.returncode != 0 or set(stamps) != {"BEGIN", "END"}:
                raise RuntimeError(
                    f"Markers {list(stamps)}, status {proc.returncode}: {log}"
                )
        finally:
            if args.foreground:
                release_display()
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
    if f"Resolution: {width} x {height}" not in text:
        raise ValueError("unverified resolution")
    if any(
        s in text for s in ("Unknown command", "Can't find map", "Unknown identifier")
    ):
        raise ValueError("Unrecognized diagnostic command")
    a, b = (stamps[which] for which in ("BEGIN", "END"))
    state_pattern = r"CA953_STATE (BEGIN|END) x=([-\d.]+) y=([-\d.]+) hp=(\d+) things=(\d+) walls=(\d+) flats=(\d+) timescale=([\d.]+)"
    states = {
        side: {
            "sum_x": float(x),
            "sum_y": float(y),
            "sum_health": int(hp),
            "things": int(things),
            "walls": int(walls),
            "flats": int(flats),
            "timescale": float(scale),
        }
        for side, x, y, hp, things, walls, flats, scale in re.findall(
            state_pattern, text
        )
    }
    if len(states) != 2 or any(
        state["timescale"] != 1
        or state["things"]
        != int(
            args.mode
            not in (
                "nothings",
                "no_scene_layers",
                "bodytick_nothings",
                "freeze_nothings",
            )
        )
        or state["walls"] != int(args.mode not in ("noterrain", "no_scene_layers"))
        or state["flats"] != state["walls"]
        for state in states.values()
    ):
        raise ValueError(f"Unverified render/simulation controls: {states}")
    if args.target and (a[3]["census"] != args.target or b[3]["census"] != args.target):
        raise ValueError(
            f"Unstable cohort: requested {args.target}, observed {a[3]}, {b[3]}"
        )
    meta["state"] = states
    rows = (x for x in trace.read_text().splitlines() if not x.startswith("#"))
    points = [
        float(r["EntryQPCms"])
        for r in csv.DictReader(rows)
        if r["Result"] == "0" and int(r["PID"]) == proc.pid
    ]
    times = [t for t in points if a[0] + 150 < t < b[0] - 150]
    intervals = sorted(y - x for x, y in zip(times, times[1:]) if y > x)
    if len(intervals) < 10:
        raise ValueError(f"Only {len(intervals)} present intervals")
    meta.update(
        start=a[3],
        end=b[3],
        elapsed_ms=b[2] - a[2],
        marker_qpc=[a[0], b[0]],
        map_tics=[a[1], b[1]],
        frames=len(intervals),
        fps=1000 / statistics.mean(intervals),
        tics_per_second=1000 * (b[1] - a[1]) / (b[2] - a[2]),
    )
    meta.update(
        {
            f"p{p}_ms": intervals[math.ceil(p / 100 * len(intervals)) - 1]
            for p in (50, 95, 99, 100)
        }
    )
    (folder / "summary.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(
        args.label,
        meta["start"],
        round(meta["fps"], 2),
        round(meta["p95_ms"], 2),
        round(meta["tics_per_second"], 2),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("--target", type=int, default=0)
    parser.add_argument(
        "--mode",
        choices=(
            "normal",
            "deployment",
            "manual",
            "nothings",
            "noterrain",
            "no_scene_layers",
            "freeze",
            "freeze_nothings",
            "bodytick",
            "bodytick_nothings",
            "bodytick_freeze",
            "siege_ai",
            "npc_thermal",
            "held_inventory",
            "contamination_thinkers",
            "profile",
        ),
        default="normal",
    )
    parser.add_argument(
        "--attackers",
        type=int,
        help="Override the default five-eighths allocation at this diagnostic total",
    )
    parser.add_argument("--tics", type=int, default=350)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--warm-speed", type=float, default=12)
    parser.add_argument(
        "--screen",
        action="store_true",
        help="Sample the shorter post-admission reconnaissance window. Final comparisons use the common mature clock.",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--game",
        type=Path,
        help="Override the reference release (manual smoke defaults to the final 5.18.30 package)",
    )
    parser.add_argument("--height", type=int, choices=(720, 1080), default=720)
    parser.add_argument(
        "--foreground",
        action="store_true",
        help="Restore the owned test window before sampling if Windows suppressed fullscreen presentation",
    )
    parser.add_argument("--layer", type=Path, default=DEFAULT_LAYER)
    run(parser.parse_args())
