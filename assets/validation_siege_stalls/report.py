"""Recompute #1040 measurements. Pass --source and session names to import local runs."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import re
import statistics

HERE = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def capture(folder):
    run = json.loads((folder / "record.json").read_bytes())
    run["name"] = folder.name
    run["save_sha256"] = digest(folder / "in.zds")
    run["diagnostic_sha256"] = digest(folder / "diag.pk3")
    log = (folder / "engine.log").read_text(errors="replace").splitlines()
    if [l for l in log if l.startswith("M40 ")] != [l[1] for l in run["markers"]]:
        raise ValueError(("Incomplete markers", folder))
    if any(
        re.search(r"unknown command|script error|VM execution aborted", line, re.I)
        for line in log
    ):
        raise ValueError(("Review engine log", folder))
    config = (folder / "native.ini").read_text(errors="replace").lower().splitlines()
    for value in (
        "vid_vsync=false",
        "vid_maxfps=0",
        "snd_mastervolume=0.05",
        "i_pauseinbackground=false",
        "vid_defheight=720",
        "vid_defwidth=1280",
    ):
        if value not in config:
            raise ValueError((folder, value))
    if (folder / "labels.txt").exists():
        labels = (folder / "labels.txt").read_text().splitlines()
        entries = [line.split() for line in log if line.startswith("MEASURE40 ")]
        if [int(e[1]) for e in entries] != list(range(len(labels))):
            raise ValueError("Incomplete timings")
        run["scopes"] = [
            [label, int(e[2]), float(e[3])]
            for label, e in zip(labels, entries, strict=True)
        ]
        series = [l.split() for l in log if l.startswith("HEAT40 ")]
        if series:
            duration = int(run["markers"][1][1].split()[3]) - int(
                run["markers"][0][1].split()[3]
            )
            if [int(e[1]) for e in series] != list(range(duration * len(labels))):
                raise ValueError("Partial thermal profile")
            run["per_tic"] = [[int(e[2]), float(e[3])] for e in series]
    run["hidden"] = [line for line in log if line.startswith("HIDDEN40 ")]
    if run.get("front") or run.get("formation"):
        run["sight"] = [
            int(line.split()[1]) for line in log if line.startswith("SIGHT42 ")
        ]
    if run.get("troop_detail"):
        run["tiers"] = [line for line in log if line.startswith("TIERS42 ")]
    checks = [line for line in log if line.startswith("CHECK42 ")]
    if checks:
        if any(not line.startswith("CHECK42 PASS ") for line in checks):
            raise ValueError(("Group checks failed", folder))
        run["checks"] = checks
    with (folder / "presentation.csv").open() as f:
        trace = [
            (float(r["EntryQPCms"]), r["PID"], r["Swapchain"], r["Result"])
            for r in csv.DictReader(l for l in f if not l.startswith("#"))
        ]
    run["qpc_100ns"] = []
    for i in range(len(run["tests"])):
        left, right = run["markers"][i * 2 : i * 2 + 2]
        trimmed = [v for v in trace if left[0] + 75 < v[0] < right[0] - 75]
        if len({v[1:3] for v in trimmed}) != 1 or any(v[3] != "0" for v in trimmed):
            raise ValueError(("Invalid Vulkan window", folder, i))
        run["qpc_100ns"].append([round(v[0] * 10000) for v in trimmed])
    return run


def analyze(runs):
    rows = []
    methods = []
    saves = {}
    controls = {}
    formation_cameras = {}
    visible_counts = {}
    for run in runs:
        n = run["count"]
        if saves.setdefault(n, run["save_sha256"]) != run["save_sha256"]:
            raise ValueError("Changed checkpoint")
        if len(run["markers"]) != 2 * len(run["tests"]):
            raise ValueError("Incomplete markers")
        street = n == 40
        expected = (4770, 4888) if street else (3830, 3990)
        delta = expected[1] - expected[0]
        attackers = 988 if n == 1590 else round((n - 1) * 0.625)
        if run.get("troop_detail"):
            tiers = run["tiers"]
            if len(tiers) != len(run["markers"]) or any(
                sum(map(int, row.split()[1:])) != n - 1 for row in tiers
            ):
                raise ValueError(("Missing tier assignments", run["name"]))
        for label, calls, elapsed in run.get("scopes", []):
            methods.append(
                dict(
                    session=run["name"],
                    census=n,
                    scope=label,
                    calls_or_visits=calls,
                    per_tic=round(calls / delta, 3),
                    inclusive_ms_per_tic=round(elapsed / delta, 4)
                    if "." in label
                    else "",
                )
            )
        for i, (mode, points) in enumerate(
            zip(run["tests"], run["qpc_100ns"], strict=True), 1
        ):
            left, right = run["markers"][2 * i - 2 : 2 * i]
            a, b = [q[1].split() for q in (left, right)]
            if (
                int(a[1]) != i
                or a[1] != b[1]
                or (a[2], b[2]) != ("1", "0")
                or (int(a[3]), int(b[3])) != expected
            ):
                raise ValueError(("Wrong case", a, b))
            camera = (
                [-4365.25, -13888.61, 41, 180, 0]
                if street
                else [-4352, -14016, 41, 270, 0 if run.get("front") else 89]
            )
            if run.get("formation"):
                camera = formation_cameras.setdefault(n, list(map(float, a[14:])))
                if int(a[12]) <= 0 or int(b[12]) <= 0 or camera[-1] != 0:
                    raise ValueError(("No visible defenders", run["name"]))
            for m in (a, b):
                if (
                    [int(v) for v in m[5:9]] != [n, attackers, n - 1 - attackers, 12]
                    or int(m[13]) != 1
                    or list(map(float, m[14:])) != camera
                ):
                    raise ValueError(("Camera or census", run["name"], m))
            # Visible defenders vary by camera. Match the census, HP and motion across views.
            state = (a[9:12], b[9:12])
            view = (n, tuple(camera))
            visible = (a[12], b[12])
            matched = (
                controls.setdefault(n, state) == state
                and visible_counts.setdefault(view, visible) == visible
            )
            if mode == "control" and not matched:
                raise ValueError(("Changed control state", run["name"]))
            if (
                not points
                or points[0] / 10000 <= left[0] + 75
                or points[-1] / 10000 >= right[0] - 75
            ):
                raise ValueError("Bad trimming")
            vals = sorted(
                (y - x) / 10000 for x, y in zip(points, points[1:], strict=False)
            )
            if len(vals) < 3 or vals[0] <= 0:
                raise ValueError("Invalid intervals")

            def percentile(p, vals=vals):
                return round(vals[math.ceil(p * len(vals)) - 1], 2)

            rows.append(
                dict(
                    session=run["name"],
                    step=i,
                    census=n,
                    mode=mode,
                    frames_overlay=run.get("frames", "original"),
                    skin_overlay=run.get("skin", "original"),
                    intervals=len(vals),
                    fps=round(1000 / statistics.mean(vals), 2),
                    p95_ms=percentile(0.95),
                    p99_ms=percentile(0.99),
                    max_ms=round(max(vals), 2),
                    over_40_ms=sum(v > 40 for v in vals),
                    tics_s=round(1000 * delta / (float(b[4]) - float(a[4])), 2),
                    end_health=b[9],
                    end_x_sum=b[10],
                    end_y_sum=b[11],
                    both_markers_match=matched,
                )
            )
    return rows, methods


def heat_rows(runs):
    for run in runs:
        if not run.get("per_tic"):
            continue
        start = int(run["markers"][0][1].split()[3])
        scopes = run["scopes"]
        count = len(scopes)
        for j, (name, total, ms) in enumerate(scopes):
            samples = run["per_tic"][j::count]
            if (
                sum(n for n, _ in samples) != total
                or abs(sum(t for _, t in samples) - ms) > 0.001
            ):
                raise ValueError(("Per-tic totals", name))
        for i in range(0, len(run["per_tic"]), count):
            r = dict(session=run["name"], tic=start + i // count)
            for j, (name, _, _) in enumerate(scopes):
                calls, elapsed = run["per_tic"][i + j]
                r[name + ".calls"] = calls
                r[name + ".ms"] = elapsed
            yield r


def table(path, records, write):
    if not records:
        raise ValueError("Empty table")
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    if write:
        path.write_bytes(stream.getvalue().encode("ascii"))
    elif path.read_text(encoding="ascii") != stream.getvalue():
        raise ValueError(("Stale evidence", path))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path)
    p.add_argument("--output", type=Path, default=HERE)
    p.add_argument("sessions", nargs="*")
    args = p.parse_args()
    packed = args.output / "windows.json.gz"
    if args.source:
        if not args.sessions:
            p.error("Specify the session folder names in capture order")
        runs = [capture(args.source / name) for name in args.sessions]
    else:
        if args.sessions:
            p.error("Specify --source to import sessions")
        runs = json.loads(gzip.decompress(packed.read_bytes()))
    rows, methods = analyze(runs)
    if args.source:
        args.output.mkdir(parents=True, exist_ok=True)
        packed.write_bytes(
            gzip.compress(
                json.dumps(runs, sort_keys=True, separators=(",", ":")).encode("ascii"),
                mtime=0,
            )
        )
    table(args.output / "ablation.csv", rows, bool(args.source))
    table(args.output / "timings.csv", methods, bool(args.source))
    heat = list(heat_rows(runs))
    if heat:
        table(args.output / "thermal.csv", heat, bool(args.source))
    print(
        len(runs),
        "sessions,",
        len(rows),
        "windows,",
        sum(r["intervals"] for r in rows),
        "intervals,",
        len(methods),
        "timing and counter rows",
    )
