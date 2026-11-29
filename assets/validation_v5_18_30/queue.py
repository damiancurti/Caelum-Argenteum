"""Run non-overlapping independent samples. Restore the same save for controls and boundary repeats."""

from pathlib import Path
import argparse
import json
import subprocess
import sys
import time
from measure import DEFAULT_OUT, HERE
from postcheck import check_low_fullscreen


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "queue",
        type=Path,
        nargs="?",
        help="Optional explicit case list. By default run the canonical paired controls.",
    )
    p.add_argument("--after", type=Path)
    a = p.parse_args()
    if a.after:
        while not a.after.exists():
            time.sleep(1)
    if a.queue:
        cases = json.loads(a.queue.read_bytes())
    else:
        save = str(DEFAULT_OUT / "full/mature.zds")
        modes = (
            ("full-normal", "normal", 700),
            ("full-normal-r2", "normal", 700),
            ("full-nothings", "nothings", 700),
            ("full-noterrain", "noterrain", 700),
            ("full-noscene", "no_scene_layers", 700),
            ("full-freeze", "freeze", 350),
            ("full-freeze-nothings", "freeze_nothings", 350),
            ("full-bodytick", "bodytick", 350),
            ("full-bodytick-r2", "bodytick", 350),
            ("full-bodytick-nothings", "bodytick_nothings", 350),
            ("full-siegeai", "siege_ai", 700),
            ("full-thermal", "npc_thermal", 700),
            ("full-contamination", "contamination_thinkers", 700),
            ("full-held", "held_inventory", 700),
            ("full-profile", "profile", 650),
        )
        cases = [
            [label, "--mode", mode, "--save", save, "--tics", str(tics)]
            for label, mode, tics in modes
        ]
        cases += [
            ["onset", "--mode", "deployment", "--tics", "700"],
            ["side-100-299", "--target", "400", "--attackers", "100"],
            ["side-300-99", "--target", "400", "--attackers", "300"],
        ]
    failed = []
    for args in cases:
        output = DEFAULT_OUT / args[0]
        if (output / "summary.json").is_file():
            continue
        print("BEGIN", args, flush=True)
        result = subprocess.run([sys.executable, str(HERE / "measure.py"), *args])
        print("END", args[0], result.returncode, flush=True)
        if args[0] == "1080-100" and not result.returncode:
            check_low_fullscreen(DEFAULT_OUT)
        if result.returncode:
            failed.append(args[0])
    print("QUEUE_FINISHED", flush=True)
    if failed:
        raise RuntimeError(f"Incomplete cases: {failed}")


if __name__ == "__main__":
    main()
