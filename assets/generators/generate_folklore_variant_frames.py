"""Copy the authoritative model/frame tables to the exact runtime classes that share their bodies."""

import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
TARGET = "caelum/data/folklore_variant_frames.modeldef"
SHARED = {
    "CaelumZupayColossus": "CaelumPortCommander",
    "CaelumMandinga": "CaelumRamTrialOperator",
}
BLOCK = re.compile(r"(?im)^Model\s+(\w+)\s*\{([^{}]*)\}")


def expand(root, path):
    source = path.read_text(encoding="utf-8")
    include = re.compile(r'(?im)^#include\s+"([^"]+)"')

    def included(match):
        name = match.group(1)
        return "" if name == TARGET else expand(root, root / "src" / name)

    return include.sub(included, source)


def generate(root=ROOT):
    source = expand(root, root / "src/MODELDEF")
    outputs = [
        f"Model {SHARED[parent]}\n{{{body}}}"
        for parent, body in BLOCK.findall(source)
        if parent in SHARED
    ]
    return ("\n\n".join(outputs) + "\n").encode("ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    target = ROOT / "src" / TARGET
    data = generate()
    if check:
        if target.read_text(encoding="ascii") != data.decode("ascii"):
            raise SystemExit("Stale folklore variant frame bindings")
    else:
        target.write_bytes(data)
