"""Publish only numerical evidence, native parameters and bounded diagnosis from the private run folders."""

import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
import re
import statistics
import zipfile
from pathlib import Path
from measure import DEFAULT_OUT, HERE

STATE = re.compile(
    r"CA953_STATE (BEGIN|END) x=([-\d.]+) y=([-\d.]+) hp=(\d+) things=(\d+) walls=(\d+) flats=(\d+) timescale=([\d.]+)"
)


def public_sample(folder):
    s = json.loads((folder / "summary.json").read_bytes())
    a, b = s["marker_qpc"]
    with (folder / "presents.csv").open() as stream:
        points = [
            float(r["EntryQPCms"])
            for r in csv.DictReader(x for x in stream if not x.startswith("#"))
            if r["Result"] == "0" and a + 150 < float(r["EntryQPCms"]) < b - 150
        ]
    intervals = [round(y - x, 4) for x, y in zip(points, points[1:]) if y > x]
    if len(intervals) != s["frames"]:
        raise ValueError(folder)
    log = (folder / "engine.log").read_text(errors="replace")
    observed = re.search(r"Resolution: (\d+) x (\d+)", log)
    if not observed:
        raise ValueError(f"Missing observed resolution in {folder}")
    resolution = list(map(int, observed.groups()))
    if "resolution" in s and s["resolution"] != resolution:
        raise ValueError(folder)
    s["resolution"] = resolution
    s["window_mode"] = "fullscreen" if resolution[1] == 1080 else "windowed"
    state = {
        side: {
            "sum_x": float(x),
            "sum_y": float(y),
            "sum_health": int(hp),
            "things": int(things),
            "walls": int(walls),
            "flats": int(flats),
            "timescale": float(scale),
        }
        for side, x, y, hp, things, walls, flats, scale in STATE.findall(log)
    }
    s["state"] = state
    s["deployment"] = [
        dict(
            marker=k,
            tic=int(t),
            admitted=int(admitted),
            pending=int(pending),
            remaining=int(remaining),
            opportunities=int(opp),
            unresolved_residents=int(unresolved),
            deploying=bool(int(active)),
        )
        for k, t, admitted, pending, remaining, opp, unresolved, active in re.findall(
            r"CA953_DEPLOY (\w+) tic=(\d+) admitted=(\d+) pending=(\d+) remaining=(\d+) opportunities=(\d+) unresolved=(\d+) emitting=(\d+)",
            log,
        )
    ]
    s["high_density"] = {
        side: bool(int(flag))
        for side, flag in re.findall(r"CA953_DENSITY (BEGIN|END) (\d+)", log)
    }
    if s["mode"] == "deployment":
        s["population_by_tic"] = [
            dict(tic=int(t), census=int(c), attackers=int(a), defenders=int(d))
            for t, c, a, d in re.findall(
                r"CA953 (?:BEGIN|STEP|END) t=(\d+) ms=[\d.]+ census=(\d+) a=(\d+) d=(\d+)",
                log,
            )
        ]
    if s["mode"] == "freeze" and "Freeze mode on" not in log:
        raise ValueError("Freeze failed")
    changed = re.search(r"CA953_HELD_PAUSED (\d+)", log)
    if changed:
        s["paused_held_inventories"] = int(changed.group(1))
    # Keep machine-local path names and QPC epochs private.
    s.pop("marker_qpc")
    if s["save"]:
        s["save_source"] = Path(s.pop("save")).parent.name
    else:
        s.pop("save")
    return s, intervals


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", nargs="?", type=Path, default=DEFAULT_OUT)
    p.add_argument("--out", type=Path, default=HERE)
    a = p.parse_args()
    a.out.mkdir(exist_ok=True, parents=True)
    runs = {}
    intervals = {}
    actual_observers = {}
    for f in sorted(a.source.glob("*/summary.json")):
        s, i = public_sample(f.parent)
        with zipfile.ZipFile(f.parent / "diagnostic.pk3") as z:
            s["diagnostic_member_sha256"] = {
                name: hashlib.sha256(z.read(name)).hexdigest()
                for name in sorted(z.namelist())
            }
            actual_observers[s["diagnostic_member_sha256"]["ZSCRIPT"]] = z.read(
                "ZSCRIPT"
            ).decode("utf8")
        s["native_console_commands"] = (f.parent / "run.cfg").read_text().strip()
        runs[f.parent.name] = s
        intervals[f.parent.name] = i
    brackets = a.source / "brackets.json"
    profile = a.source / "full-profile/engine.log"
    grouping = {}
    if profile.exists():
        profiled = profile.read_text(errors="replace")
        groups = [
            int(n) for n in re.findall(r"CA953_FRAME t=\d+ grouped=(\d+)", profiled)
        ]
        if groups:
            grouping = {
                "frames": len(groups),
                "median_tics": statistics.median(groups),
                "histogram": dict(sorted(Counter(groups).items())),
            }
        snapshots = {}
        for marker, lines in re.findall(
            r"(?ms)^CA953T(\d+)\s*$(.*?)(?=^CA953T\d+\s*$|\Z)", profiled
        ):
            snapshots[int(marker)] = {
                actor: {"ms": float(ms), "count": int(count)}
                for ms, count, actor in re.findall(
                    r"(?m)^\s*(\d+\.\d+)\s+\d+\.\d+\s+(\d+)\s+(\w+)\s*$", lines
                )
            }
        if len(snapshots) != 35 or any(not s for s in snapshots.values()):
            raise ValueError("Incomplete native thinker snapshots")
        actors = set().union(*(s.keys() for s in snapshots.values()))
        costs = {
            actor: {
                "mean_ms_per_snapshot": round(
                    statistics.mean(
                        s.get(actor, {"ms": 0})["ms"] for s in snapshots.values()
                    ),
                    5,
                ),
                "mean_count": round(
                    statistics.mean(
                        s.get(actor, {"count": 0})["count"] for s in snapshots.values()
                    ),
                    2,
                ),
            }
            for actor in actors
        }
        grouping["thinker_profiles"] = {
            "snapshots": 35,
            "stride_tics": 19,
            "top_classes": dict(
                sorted(
                    costs.items(), key=lambda entry: -entry[1]["mean_ms_per_snapshot"]
                )[:15]
            ),
            "raw": snapshots,
        }
        grouping["native_renderer_snapshot"] = (
            (profile.parent / "benchmarks.txt").read_text(errors="replace").splitlines()
        )
    curve = {}
    for name, sample in runs.items():
        if (
            sample["mode"] != "normal"
            or sample["map_tics"] != [3919, 4269]
            or not sample["target"]
        ):
            continue
        if name.startswith("side-"):
            continue
        height = sample["resolution"][1]
        build = sample["game_sha256"]
        target = sample["target"]
        cell = (
            curve.setdefault(build, {})
            .setdefault(str(height), {})
            .setdefault(str(target), [])
        )
        cell.append(sample)
    for by_size in curve.values():
        for totals in by_size.values():
            for target, samples in list(totals.items()):
                positions = {
                    tuple(
                        (
                            state.get(phase, {}).get("sum_x"),
                            state.get(phase, {}).get("sum_y"),
                            state.get(phase, {}).get("sum_health"),
                        )
                        for phase in ("BEGIN", "END")
                    )
                    for s in samples
                    if (state := s.get("state"))
                }
                roster = {
                    (
                        s["start"]["attackers"],
                        s["start"]["defenders"],
                        s["end"]["attackers"],
                        s["end"]["defenders"],
                    )
                    for s in samples
                }
                if len(roster) != 1 or len(positions) > 1:
                    raise ValueError(
                        f"Unmatched native cohort at {target}: {roster}, {positions}"
                    )

                def metric(key):
                    return [round(s[key], 3) for s in samples]

                totals[target] = {
                    "runs": [s["label"] for s in samples],
                    "fresh_fps": {
                        s["label"]: round(s["fps"], 3)
                        for s in samples
                        if not s.get("save_source")
                    },
                    "replayed_fps": {
                        s["label"]: round(s["fps"], 3)
                        for s in samples
                        if s.get("save_source")
                    },
                    "fresh_p95_ms": {
                        s["label"]: round(s["p95_ms"], 3)
                        for s in samples
                        if not s.get("save_source")
                    },
                    "replayed_p95_ms": {
                        s["label"]: round(s["p95_ms"], 3)
                        for s in samples
                        if s.get("save_source")
                    },
                    "attackers": samples[0]["start"]["attackers"],
                    "defenders": samples[0]["start"]["defenders"],
                    "median_fps": round(statistics.median(metric("fps")), 3),
                    "median_p95_ms": round(statistics.median(metric("p95_ms")), 3),
                    "median_p99_ms": round(statistics.median(metric("p99_ms")), 3),
                    "fps_range": [min(metric("fps")), max(metric("fps"))],
                    "p95_range_ms": [min(metric("p95_ms")), max(metric("p95_ms"))],
                    "verified_matching_aggregate_state_samples": sum(
                        bool(s.get("state")) for s in samples
                    ),
                }
    fullscreen = sorted(
        (s["target"], s)
        for s in runs.values()
        if s["resolution"] == [1920, 1080] and s["mode"] == "normal"
    )
    fullscreen_brackets = {}
    for rate in (60, 30):
        for criterion in ("mean", "p95"):
            passing = [
                n
                for n, s in fullscreen
                if (
                    s["fps"] >= rate
                    if criterion == "mean"
                    else s["p95_ms"] <= 1000 / rate
                )
            ]
            if passing:
                lo = max(passing)
                hi = next((n for n, s in fullscreen if n > lo), None)
                if hi is not None:
                    fullscreen_brackets[f"{rate}_{criterion}"] = [lo, hi]
    report = {
        "engine": "GZDoom 4.14.2",
        "platform": "Windows 11 build 26200, Ryzen 9 5950X, RTX 3070 Ti, Vulkan",
        "resolution_by_run": True,
        "audio": "disabled",
        "seed": 428,
        "reproduction": [
            "checkpoint.py",
            "queue.py",
            "refine.py --only-curves",
            "postcheck.py",
            "paused.py visible",
            "paused.py nothings",
            "paused.py noscene",
            "summarize.py",
        ],
        "native_source": [
            "https://github.com/ZDoom/gzdoom/blob/g4.14.2/src/rendering/hwrenderer/scene/hw_bsp.cpp#L232-L236",
            "https://github.com/ZDoom/gzdoom/blob/g4.14.2/src/d_main.cpp#L210-L224",
            "https://github.com/ZDoom/gzdoom/blob/g4.14.2/src/p_tick.cpp#L86-L113",
            "https://github.com/ZDoom/gzdoom/blob/g4.14.2/src/d_net.cpp#L1886-L1891",
        ],
        "method": {
            "background": "Native GZDoom processes ran one at a time. The normal Windows desktop remained active, including low-priority repository file checks during part of the series. The machine was not an isolated performance laboratory.",
            "native_pause": "During actual pause both level.time and the probe's WorldTick count stay fixed for ten real seconds. P_Ticker sets r_NoInterpolate before returning on pause, and TryRunTics waits for the next tic when interpolation is inactive without an animated menu. The approximately 35 Hz cadence documents paused drawing, not a standalone hardware rendering ceiling.",
            "scene": "MAP03 southern gate, outward camera at the same coordinates and pitch as the #940 front_south scene. Every measured gameplay window uses native timescale 1.",
            "cohorts": "The private overlay limits initial admission. The ordinary campaign clock, house deployment, reinforcement batches, equipment, director, targeting, physics and rendering continue. Residents are sampled across the ordered 600 home identities. The total includes the player plus active shootable bodies. Machines and guns have separate registry counts.",
            "mature_window": "Fresh and replayed matched cohorts run at map tics 3919–4269. Early screening for n220/n400 used 1649–1999 and has separate labels. Controls restore one byte-identical, unrestricted mature snapshot. Match level.time and the two aggregate position coordinates/health to compare rendering-only interventions.",
            "boundary": "For each ordered roster, compare median run-level mean FPS to 60 or 30, and separately compare median run-level p95 interval to 16.667 or 33.333 ms. Brackets describe observed populations at the chosen side ratio, view and hardware. Reservoir size, auxiliary objects, simulation tics/s and monitor scanout are separate quantities.",
            "presentation": "Successful process-matched vkQueuePresentKHR entry-to-entry intervals. Trim 150 ms at each polled phase boundary. Mean FPS is 1000 divided by mean frame interval. p95/p99 use nearest rank per run. At low FPS p99 may be the single maximum.",
            "signed_state_limits": "Roster, total X/Y and health are simple diagnostic summaries. They do not establish identity-by-identity equivalence. Logic ablations change behavior and their deltas include interactions.",
            "profiling": "Independent instrumented run, 35 one-tic profilethinkers snapshots spaced 19 tics to cover the 35-tic phase. Costs include native/script calls within each thinker. Bench is a later renderer CPU snapshot; QueuePresent timing is application cadence rather than GPU execution or monitor scanout.",
        },
        "runs": runs,
        "excluded_attempts": {
            "manual-100": "The first final-package probe sampled the ordinary staged departure too early. At tics 399 and 574 it observed 85 and 96 active bodies. Four enlisted residents still awaited their home turn at tic 574. It is excluded from steady-state FPS figures. The later smoke checks the completed roster."
        }
        if (a.source / "manual-100/run.json").exists()
        and not (a.source / "manual-100/summary.json").exists()
        else {},
        "matched_population_curve_by_package_and_height": curve,
        "native_frame_grouping": grouping,
        "native_pause_controls": {
            f.parent.name: json.loads(f.read_bytes())
            for f in sorted(a.source.glob("paused-*/paused.json"))
        },
        "brackets": json.loads(brackets.read_bytes()) if brackets.exists() else {},
        "fullscreen_single_pass_brackets": fullscreen_brackets,
    }
    for excluded in ("1080-600", "1080-600-rerun"):
        directory = a.source / excluded
        if (directory / "run.json").is_file() and not (
            directory / "summary.json"
        ).is_file():
            rows = [
                line
                for line in (directory / "presents.csv").read_text().splitlines()
                if line and not line.startswith(("PID", "#"))
            ]
            report["excluded_attempts"][excluded] = {
                "reason": "The native census and clocks reached both valid boundaries, but there were zero successful presentation intervals inside the window. Keep the matched restored-window capture for the FPS result.",
                "total_trace_rows_including_startup": len(rows),
            }
    (a.out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    raw = (json.dumps(intervals, separators=(",", ":")) + "\n").encode()
    (a.out / "presentation-intervals-ms.json.gz").write_bytes(
        gzip.compress(raw, mtime=0)
    )
    observed = (
        json.dumps(actual_observers, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode()
    (a.out / "observer-revisions.json.gz").write_bytes(gzip.compress(observed, mtime=0))
    print(len(runs), "verified run windows")


if __name__ == "__main__":
    main()
