"""Refine overlapping roster brackets with native repeats from identical cohort checkpoints."""

import argparse
import json
import statistics
import subprocess
import sys
from pathlib import Path
from measure import DEFAULT_OUT, HERE


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=DEFAULT_OUT)
    p.add_argument("--precision", type=int, default=25)
    p.add_argument("--only-curves", action="store_true")
    args = p.parse_args()
    out = args.out.resolve()

    def run(label, arguments):
        if (out / label / "summary.json").exists():
            return
        print("BEGIN", label, flush=True)
        subprocess.run(
            [
                sys.executable,
                str(HERE / "measure.py"),
                label,
                "--out",
                str(out),
                *arguments,
            ],
            check=True,
        )

    def load(label):
        return json.loads((out / label / "summary.json").read_bytes())

    def fresh(target):
        label = f"matched-{target}"
        if target in (60, 100, 800) and (out / f"n{target}" / "summary.json").is_file():
            label = f"n{target}"
        run(label, ["--target", str(target)])
        return label

    def values(target):
        label = fresh(target)
        records = [load(label)]
        for repeat in (2, 3):
            name = f"matched-{target}-r{repeat}"
            if (out / name / "summary.json").exists():
                records.append(load(name))
        return records

    def repeat(target):
        label = fresh(target)
        for index in (2, 3):
            name = f"matched-{target}-r{index}"
            run(
                name,
                ["--target", str(target), "--save", str(out / label / "mature.zds")],
            )

    # The live dispatch at 500 changes with the actual whole-map census.
    tested = {60, 100, 160, 220, 400, 499, 500, 650, 800}
    for target in (160, 650, 220, 499, 500, 400, 60, 100, 800):
        fresh(target)
    if values(60)[0]["p95_ms"] > 1000 / 60:
        fresh(24)
        tested.add(24)
    if values(800)[0]["fps"] >= 30:
        fresh(1200)
        tested.add(1200)

    def bracket(rate, tail):
        def passes(n):
            samples = values(n)
            metric = "p95_ms" if tail else "fps"
            m = statistics.median(s[metric] for s in samples)
            return m <= 1000 / rate if tail else m >= rate

        ordered = sorted(tested)
        passing = [n for n in ordered if passes(n)]
        if not passing:
            return None
        lower = max(passing)
        upper = next((n for n in ordered if n > lower), None)
        if upper is None:
            return None
        return lower, upper

    for _ in range(20):
        pairs = [bracket(rate, tail) for rate in (60, 30) for tail in (False, True)]
        wide = [q for q in pairs if q and q[1] - q[0] > args.precision]
        if not wide:
            break
        lo, hi = max(wide, key=lambda q: q[1] - q[0])
        target = round((lo + hi) / 2)
        fresh(target)
        tested.add(target)
    while True:
        brackets = [bracket(rate, tail) for rate in (60, 30) for tail in (False, True)]
        if any(pair is None for pair in brackets):
            next_target = min(1450, max(tested) + 100)
            if next_target in tested:
                raise ValueError(f"Missing measured boundary: {brackets}")
            fresh(next_target)
            tested.add(next_target)
            continue
        wide = [pair for pair in brackets if pair[1] - pair[0] > args.precision]
        if wide:
            lo, hi = max(wide, key=lambda pair: pair[1] - pair[0])
            mid = round((lo + hi) / 2)
            fresh(mid)
            tested.add(mid)
            continue
        endpoints = {n for pair in brackets for n in pair}
        incomplete = [n for n in sorted(endpoints) if len(values(n)) < 3]
        if not incomplete:
            break
        for n in incomplete:
            repeat(n)
    report = {
        f"{rate}_{'p95' if tail else 'mean'}": bracket(rate, tail)
        for rate in (60, 30)
        for tail in (False, True)
    }
    (out / "brackets.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report, flush=True)
    if args.only_curves:
        return
    run(
        "full-contamination",
        [
            "--mode",
            "contamination_thinkers",
            "--save",
            str(out / "full/mature.zds"),
            "--tics",
            "700",
        ],
    )
    run(
        "manual-100",
        ["--mode", "manual", "--target", "100", "--attackers", "62", "--tics", "175"],
    )
    deferred = out / "queue2.json"
    if deferred.is_file():
        subprocess.run(
            [sys.executable, str(HERE / "queue.py"), str(deferred)], check=True
        )
    for mode in ("visible", "nothings", "noscene"):
        if (out / ("paused-" + mode) / "paused.json").exists():
            continue
        result = subprocess.run(
            [sys.executable, str(HERE / "paused.py"), mode, "--out", str(out)]
        )
        if result.returncode:
            # Subsequent comparisons require a working native pause at this view.
            break


if __name__ == "__main__":
    main()
