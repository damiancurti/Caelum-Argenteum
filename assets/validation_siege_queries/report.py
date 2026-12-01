"""Export #1010 native frame intervals, individual switches and matched release comparisons."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
import math
from pathlib import Path
import re
import statistics

HERE = Path(__file__).resolve().parent
VERSIONS = ("v56", "v57")


def quantile(values, fraction):
    return sorted(values)[math.ceil(len(values) * fraction) - 1]


def write_table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def read_trials(root):
    for path in sorted(root.glob("*/summary.json")):
        summary = json.loads(path.read_bytes())
        yield path.parent, summary


def read_trace(folder, summary):
    with (folder / "presentation.csv").open(newline="") as stream:
        data = csv.DictReader(line for line in stream if not line.startswith("#"))
        frames = [float(row["EntryQPCms"]) for row in data if row["Result"] == "0"]
    trace = {}
    for view, sample in summary["views"].items():
        start, end = sample["marker_qpc_ms"]
        points = [point for point in frames if start + 150 < point < end - 150]
        intervals = [round(b - a, 4) for a, b in zip(points, points[1:]) if b > a]
        if len(intervals) != sample["frames"]:
            raise ValueError(f"Frame count mismatch in {folder}/{view}")
        trace[view] = intervals
    return trace


def read_counts(folder, metrics):
    log = (folder / "engine.log").read_text(encoding="utf-8", errors="replace")
    rows = {int(index): int(count) for index, count in re.findall(r"^Q1010 (\d+) (\d+)$", log, re.M)}
    if set(rows) != set(range(len(metrics))):
        raise ValueError(f"Incomplete instrumented interval in {folder}")
    return [rows[i] for i in range(len(metrics))]


def signed_delta(after, before):
    return round(100 * (after / before - 1), 2) if before else None


def packed(path, data):
    encoded = json.dumps(data, ensure_ascii=True, separators=(",", ":"), sort_keys=True).encode()
    path.write_bytes(gzip.compress(encoded, mtime=0))


def native_thinkers(folder):
    log = (folder / "engine.log").read_text(encoding="utf-8", errors="replace")
    rows = defaultdict(list)
    for section in re.split(r"^Q1010_PROFILE_\d+\s*$", log, flags=re.M)[1:]:
        for total, _, calls, name in re.findall(r"^\s*([\d.]+)\s+([\d.]+)\s+(\d+)\s+(\w+)\s*$", section, re.M):
            rows[name].append((float(total), int(calls)))
    return [{"class": name, "observed_samples": len(values),
             "median_ms_per_sampled_tic": round(statistics.median(v[0] for v in values), 6),
             "median_calls_per_sampled_tic": statistics.median(v[1] for v in values)}
            for name, values in sorted(rows.items(), key=lambda pair: -sum(v[0] for v in pair[1]))]


def comparison(before, after, partial=False):
    if not partial and set(before) != set(after):
        raise ValueError("The release measurements cover different cohorts or cameras")
    result = []
    for (case, view), old in before.items():
        new = after.get((case, view), {})
        if not partial and set(old) != set(new):
            raise ValueError(f"Missing matched repetition for {case}/{view}")
        repeats = sorted(set(old) & set(new))
        for repeat in repeats:
            for marker in ("begin", "end"):
                first, second = (group[repeat][0][marker] for group in (old, new))
                differences = [k for k in first if k != "ms" and first[k] != second[k]]
                if differences:
                    raise ValueError(f"Different battlefield at {case}/{view}/{repeat}/{marker}: {differences}")
        if not repeats:
            continue
        row = {"map_or_cohort": case, "view": view, "matched_runs": len(repeats)}
        for label, cohort in (("before", old), ("after", new)):
            intervals = [dt for rep in repeats for dt in cohort[rep][1]]
            samples = [cohort[rep][0] for rep in repeats]
            rates = [sample["fps"] for sample in samples]
            row[label + "_fps"] = round(statistics.median(rates), 3)
            row[label + "_min_fps"] = round(min(rates), 3)
            row[label + "_max_fps"] = round(max(rates), 3)
            row[label + "_p95_ms"] = round(quantile(intervals, 0.95), 3)
            row[label + "_p99_ms"] = round(quantile(intervals, 0.99), 3)
            row[label + "_worst_ms"] = round(max(intervals), 3)
            row[label + "_tics_s"] = round(statistics.median(s["tics_s"] for s in samples), 3)
            row[label + "_frames"] = len(intervals)
        row["fps_change_percent"] = signed_delta(row["after_fps"], row["before_fps"])
        result.append(row)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("screens", type=Path)
    parser.add_argument("pairs", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--partial", action="store_true", help="Export only completed conditions during an ongoing sweep")
    args = parser.parse_args()
    experiments = json.loads((HERE / "experiments.json").read_bytes())
    metrics = json.loads((HERE / "metrics.json").read_bytes())
    args.output.mkdir(parents=True, exist_ok=True)
    screens = defaultdict(list)
    paired = {version: defaultdict(dict) for version in VERSIONS}
    counts = {}
    raw = {}
    for tag, root in (("screen", args.screens), ("release", args.pairs)):
        for folder, summary in read_trials(root):
            label = summary["release"]
            if "counts" in label:
                if tag == "release":
                    counts[label] = read_counts(folder, metrics)
                continue
            if "slow" in label or "-state" in label or (tag == "screen" and label not in experiments):
                continue
            trace = read_trace(folder, summary)
            raw[tag + "/" + folder.name] = {"summary": summary, "interval_ms": trace}
            if tag == "screen":
                screens[label].append((summary["views"]["gate_front"], trace["gate_front"]))
            else:
                version = label.removeprefix("control-")
                if version not in paired:
                    continue
                for view, sample in summary["views"].items():
                    view_name = "player_start" if summary["case"] in ("mansion","sewers") else view
                    paired[version][summary["case"], view_name][summary["repeat"]] = (sample, trace[view])
    control = statistics.median(v["fps"] for v, _ in screens["control"])
    initial = screens["control"][0][0]["begin"]
    ending = screens["control"][0][0]["end"]
    fields = ("tic","census","attackers","defenders","machines","health","sum_x","sum_y","camera_active","x","y","z","yaw","pitch")
    def matches(a,b):
        return all(a[k]==b[k] for k in fields)
    rows = []
    for name in experiments:
        cases = screens.get(name, [])
        if not cases:
            if args.partial:
                continue
            raise ValueError(f"No valid native capture for {name}")
        samples = [s for s, _ in cases]
        points = [dt for _, times in cases for dt in times]
        fps = statistics.median(s["fps"] for s in samples)
        if not all(matches(sample["begin"],initial) for sample in samples):
            raise ValueError(f"Different initial battlefield in {name}")
        spec = experiments[name]
        responsibility = " + ".join(row[1]+"."+row[2] for row in spec.get("methods",[]))
        if not responsibility:
            responsibility = spec.get("commands") or spec.get("park_thinkers") or {
                "held_inventory":"Park carried Inventory", "control":"All normal systems",
                "audio_engine":"OpenAL and music enabled, master volume zero"}[name]
        rows.append({"experiment": name, "responsibility":responsibility, "runs": len(cases), "fps": round(fps, 3),
                     "fps_change_percent": signed_delta(fps, control),
                     "p95_ms": round(quantile(points, .95), 3), "p99_ms": round(quantile(points, .99), 3),
                     "worst_ms": round(max(points), 3),
                     "tics_s": round(statistics.median(s["tics_s"] for s in samples), 3),
                     "frames": len(points), "census_at_start": int(samples[0]["begin"]["census"]),
                     "census_at_end_min": int(min(s["end"]["census"] for s in samples)),
                     "census_at_end_max": int(max(s["end"]["census"] for s in samples)),
                     "matched_control_endpoints":all(matches(s["end"],ending) for s in samples)})
    write_table(args.output / "ablation.csv", sorted(rows, key=lambda x: -x["fps"]))
    write_table(args.output / "release-comparison.csv", comparison(paired["v56"], paired["v57"], args.partial))
    old, new = (counts["control-" + version + "-counts"] for version in VERSIONS)
    write_table(args.output / "queries.csv", [
        {"owner": spec[1], "query": spec[2], "before": a, "after": b,
         "calls_saved": a - b, "change_percent": signed_delta(b, a)}
        for spec, a, b in zip(metrics, old, new)])
    packed(args.output / "frame-evidence.json.gz", raw)
    if args.profile:
        write_table(args.output / "native-thinkers.csv", native_thinkers(args.profile))
    print(f"{len(rows)} screen conditions, {len(raw)} native timing runs")

if __name__ == "__main__":
    main()
