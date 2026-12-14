"""Pack trimmed Vulkan call timestamps and reproduce each observed result from them."""

import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPAWNS = {"mansion": "MAP01", "sewers": "MAP02"}
LIMIT = 1000 / 60


def capture(folder):
    data = json.loads((folder / "summary.json").read_bytes())
    config = (folder / "native.ini").read_text(errors="replace").lower().splitlines()
    for value in (
        "vid_vsync=false",
        "vid_maxfps=0",
        "r_models=true",
        "snd_mastervolume=0.05",
        "i_pauseinbackground=false",
        "vid_defwidth=1280",
        "vid_defheight=720",
    ):
        if value not in config:
            raise ValueError((folder, value))
    with (folder / "presentation.csv").open() as stream:
        trace = list(
            csv.DictReader(line for line in stream if not line.startswith("#"))
        )
    for view in data["views"].values():
        left, right = view["marker_qpc_ms"]
        calls = [r for r in trace if left + 150 < float(r["EntryQPCms"]) < right - 150]
        if len({(r["PID"], r["Swapchain"]) for r in calls}) != 1 or any(
            r["Result"] != "0" for r in calls
        ):
            raise ValueError(("Invalid Vulkan window", folder))
        view["qpc_100ns"] = [round(float(r["EntryQPCms"]) * 10000) for r in calls]
        # Preserve selected API timings around long gaps without assigning a cause.
        if view["max_ms"] > 40:
            with (folder / "presentation.csv.api.csv").open() as stream:
                api = [
                    r
                    for r in csv.DictReader(l for l in stream if not l.startswith("#"))
                    if left < float(r["EntryQPCms"]) < right
                ]
            gaps = []
            for index, (u, v) in enumerate(zip(calls, calls[1:], strict=False)):
                start, end = float(u["EntryQPCms"]), float(v["EntryQPCms"])
                if end - start <= 40:
                    continue
                durations = {}
                for r in api:
                    if start <= float(r["EntryQPCms"]) < end:
                        durations.setdefault(r["API"], []).append(
                            float(r["Durationms"])
                        )
                gaps.append(
                    dict(
                        index=index,
                        present_call_ms=round(float(u["ReturnQPCms"]) - start, 4),
                        instrumented_calls_ms=durations,
                    )
                )
            view["gaps_over_40ms"] = gaps
    return data


def rows(runs):
    seen, checkpoints = set(), {}
    builds = set()
    for run in runs:
        case, repeat = run["case"], run["repeat"]
        if (case, repeat) in seen:
            raise ValueError("Repeated run label")
        seen.add((case, repeat))
        builds.add(
            tuple(run[k + "_sha256"] for k in ("game", "engine", "map03", "layer"))
        )
        if (
            len(builds) != 1
            or checkpoints.setdefault(case, run["checkpoint_sha256"])
            != run["checkpoint_sha256"]
        ):
            raise ValueError("Changed package, renderer or starting checkpoint")
        expected = 3 if case.isdecimal() else 2 if case == "peace" else 1
        if len(run["views"]) != expected:
            raise ValueError(("Incomplete views", case))
        names = ("gate_front", "gate_ground", "defender_street")[:expected]
        for name in names:
            view = run["views"][name]
            a, b = view["begin"], view["end"]
            if any(a[k] != b[k] for k in ("x", "y", "z", "pitch", "yaw")):
                raise ValueError(("Camera moved during observation", case, name))
            if case.isdecimal():
                attackers = round((int(case) - 1) * 0.625)
                for marker in (a, b):
                    if [
                        marker[k]
                        for k in ("census", "attackers", "defenders", "machines")
                    ] != [int(case), attackers, int(case) - 1 - attackers, 12]:
                        raise ValueError(("Invalid population", case, marker))
            if case in SPAWNS and (a["x"], a["y"]) == (-4352, -14016):
                raise ValueError("Gate camera used on a different map")
            if (
                not a["camera_active"]
                or not b["camera_active"]
                or b["tic"] - a["tic"] != run["window_tics"] - 1
            ):
                raise ValueError(("Invalid marker span", case, name))
            if not case.isdecimal() and any(
                marker[k]
                for marker in (a, b)
                for k in ("attackers", "defenders", "machines")
            ):
                raise ValueError("A peaceful control entered the siege")
            times = view["qpc_100ns"]
            left, right = view["marker_qpc_ms"]
            if (
                not times
                or times[0] / 10000 <= left + 150
                or times[-1] / 10000 >= right - 150
            ):
                raise ValueError("Timestamp lies outside the scored window")
            intervals = sorted(
                (v - u) / 10000 for u, v in zip(times, times[1:], strict=False)
            )
            n = len(intervals)
            if n < 60 or n != view["frames"] or intervals[0] <= 0:
                raise ValueError(("Bad frame count", case, n))
            fps = n * 1e7 / (times[-1] - times[0])
            p95 = intervals[math.ceil(n * 0.95) - 1]
            p99 = intervals[math.ceil(n * 0.99) - 1]
            for key, value in (
                ("fps", fps),
                ("p95_ms", p95),
                ("p99_ms", p99),
                ("max_ms", intervals[-1]),
            ):
                if abs(view[key] - value) > 0.00051:
                    raise ValueError(("Mismatch", case, key, value, view[key]))
            worst = max(t - u for u, t in zip(times, times[60:], strict=False))
            yield dict(
                case=case,
                repeat=repeat,
                map=SPAWNS.get(case, "MAP03"),
                view="spawn" if case in SPAWNS else name,
                attackers=int(a["attackers"]),
                defenders=int(a["defenders"]),
                machines=int(a["machines"]),
                census=int(a["census"]),
                intervals=n,
                mean_fps=round(fps, 3),
                p95_ms=round(p95, 3),
                p99_ms=round(p99, 3),
                max_ms=round(intervals[-1], 3),
                over_budget_pct=round(100 * sum(v > LIMIT for v in intervals) / n, 2),
                slowest_60_frame_fps=round(6e8 / worst, 3),
                tics_s=view["tics_s"],
                system_cpu_median_pct=round(view["system_cpu_percent_median"], 2),
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        help="Parent of native run folders. Omit to check existing evidence.",
    )
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    packed = args.output / "traces.json.gz"
    table = args.output / "views.csv"
    if args.source:
        runs = [capture(p.parent) for p in sorted(args.source.glob("*/summary.json"))]
    else:
        runs = json.loads(gzip.decompress(packed.read_bytes()))
    if not runs:
        parser.error("No native summaries in the specified directory")
    entries = list(rows(runs))
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(entries[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(entries)
    if args.source:
        args.output.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(runs, sort_keys=True, separators=(",", ":")).encode(
            "ascii"
        )
        packed.write_bytes(gzip.compress(payload, mtime=0))
        table.write_bytes(out.getvalue().encode("ascii"))
    elif table.read_text(encoding="ascii") != out.getvalue():
        raise ValueError("Stored results disagree with presentation timestamps")
    print(
        len(runs),
        "runs",
        len(entries),
        "views",
        sum(r["intervals"] for r in entries),
        "intervals",
    )


if __name__ == "__main__":
    main()
