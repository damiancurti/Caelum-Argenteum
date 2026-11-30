"""Inspect the candidate's shipped neutral, attack and death models with audio disabled on a private desktop."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_bestiary_eyes"))
from gallery import gallery
from animation import take_group


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for n in ("game", "measurements", "out"):
        ap.add_argument(n, type=Path)
    ap.add_argument("--packed", action="store_true")
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--stage", choices=("rest", "strike", "fall"), default="rest")
    a = ap.parse_args()
    values = json.loads(a.measurements.read_bytes())
    groups = take_group(values)
    and_stage = a.stage
    scenes = {n: r for n, r in groups[and_stage].items() if not a.only or n in a.only}
    for k in range(0, len(scenes), 12):
        batch = dict(list(scenes.items())[k : k + 12])
        members = set()
        if not a.packed:
            for r in batch.values():
                asset = ROOT / "src" / r["model"]
                members.add(r["model"])
                import struct

                blob = asset.read_bytes()
                header = struct.unpack_from("<4sI64s9I", blob)
                offset = header[10]
                for _ in range(header[6]):
                    h = struct.unpack_from("<4s64s10I", blob, offset)
                    members.add(
                        blob[offset + h[8] : offset + h[8] + 64]
                        .split(b"\0")[0]
                        .decode()
                    )
                    offset += h[-1]
        gallery(
            a.game.resolve(),
            batch,
            (a.out / and_stage / f"batch-{k // 12}").resolve(),
            False,
            include_teju=False,
            archive_members=members,
            angles=(0, 1) if and_stage == "rest" else (0,),
            wait_ticks=(25, 13),
        )
