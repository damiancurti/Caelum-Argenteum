"""Recheck the observed 720p boundary cohorts at 1080p and on the final release."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from measure import DEFAULT_OUT, HERE, ROOT, digest


def check_low_fullscreen(out):
    measured = [json.loads(p.read_bytes()) for p in out.glob("1080-*/summary.json")]
    if not {60, 100}.issubset({row["target"] for row in measured}):
        return
    if any(row["p95_ms"] <= 1000 / 60 for row in measured):
        return
    if (out / "1080-24/summary.json").is_file():
        return
    subprocess.run(
        [
            sys.executable,
            str(HERE / "measure.py"),
            "1080-24",
            "--out",
            str(out),
            "--target",
            "24",
            "--height",
            "1080",
        ],
        check=True,
    )


def narrow_fullscreen(out):
    # Fill the 150-body gap at desktop resolution using equally spaced fielded rosters.
    low = out / "1080-500/summary.json"
    high = out / "1080-650/summary.json"
    if not low.is_file() or not high.is_file():
        return
    if not (
        json.loads(low.read_bytes())["p95_ms"]
        <= 1000 / 30
        < json.loads(high.read_bytes())["p95_ms"]
    ):
        return
    for target in (550, 600):
        label = f"matched-{target}"
        source = out / label / "mature.zds"
        if not source.is_file():
            subprocess.run(
                [
                    sys.executable,
                    str(HERE / "measure.py"),
                    label,
                    "--out",
                    str(out),
                    "--target",
                    str(target),
                ],
                check=True,
            )
        label = f"1080-{target}"
        previous = list(out.glob(f"{label}*/summary.json"))
        if any(json.loads(path.read_bytes())["target"] == target for path in previous):
            continue
        retry = (out / label).exists()
        if retry:
            label += "-restored"
            while (out / label).exists():
                label += "-retry"
        command = [
            sys.executable,
            str(HERE / "measure.py"),
            label,
            "--out",
            str(out),
            "--height",
            "1080",
            "--target",
            str(target),
            "--save",
            str(source),
        ]
        if retry:
            command.append("--foreground")
        subprocess.run(command, check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=DEFAULT_OUT)
    p.add_argument(
        "--release",
        type=Path,
        default=ROOT / "build/CaelumArgenteum-5.18.30-ciudades/caelum_argenteum.ipk3",
    )
    p.add_argument(
        "--fullscreen-middle",
        action="store_true",
        help="Refine the 1080p p95 bracket between 500 and 650 active bodies",
    )
    args = p.parse_args()
    out = args.out.resolve()
    if args.fullscreen_middle:
        narrow_fullscreen(out)
        return
    release = args.release.resolve()
    brackets = json.loads((out / "brackets.json").read_bytes())
    incomplete = any(
        not pair
        or pair[1] - pair[0] > 25
        or any(not (out / f"matched-{n}-r3" / "summary.json").is_file() for n in pair)
        for pair in brackets.values()
    )
    if incomplete:
        subprocess.run(
            [
                sys.executable,
                str(HERE / "refine.py"),
                "--out",
                str(out),
                "--only-curves",
            ],
            check=True,
        )
        brackets = json.loads((out / "brackets.json").read_bytes())
    endpoints = sorted(
        {60, 100, 190, 400, 500, 725}
        | {n for pair in brackets.values() if pair for n in pair}
    )

    def run(label, extra):
        if (out / label / "summary.json").is_file():
            return
        print("BEGIN", label, flush=True)
        subprocess.run(
            [
                sys.executable,
                str(HERE / "measure.py"),
                label,
                "--out",
                str(out),
                *extra,
            ],
            check=True,
        )

    for n in endpoints:
        save = out / f"matched-{n}" / "mature.zds"
        if not save.is_file():
            save = out / f"n{n}" / "mature.zds"
        if not save.is_file():
            raise ValueError(n)
        run(f"1080-{n}", ["--height", "1080", "--target", str(n), "--save", str(save)])
    check_low_fullscreen(out)
    narrow_fullscreen(out)
    n = brackets["60_mean"][0]
    for target in (160, 725):
        run(f"fresh-recheck-{target}", ["--target", str(target)])
    run(f"release30-{n}", ["--game", str(release), "--target", str(n)])
    smoke = out / "manual-100/summary.json"
    if smoke.is_file() and json.loads(smoke.read_bytes())["game_sha256"] == digest(
        release
    ):
        return
    run(
        "manual-release-100",
        [
            "--mode",
            "manual",
            "--game",
            str(release),
            "--target",
            "100",
            "--attackers",
            "62",
            "--tics",
            "175",
        ],
    )


if __name__ == "__main__":
    main()
