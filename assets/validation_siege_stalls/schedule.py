"""Compare saved NPC deadlines with the observed exposure calls in Barracas."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import zipfile

TICS = 35
HERE = Path(__file__).resolve().parent


def phases(save):
    with zipfile.ZipFile(save) as z:
        state = json.loads(z.read("map03.map.json"))
    now = state["maptime"]
    ready = [
        o["class:CaelumThermalState"]
        for o in state["objects"]
        if o.get("classtype") == "CaelumThermalState"
        and o["class:CaelumThermalState"]["RuntimeReady"]
    ]
    due = Counter()
    for entry in ready:
        tick = entry["NextUpdateTic"]
        if not now <= tick < now + TICS or entry["RuntimeMap"].upper() != "MAP03":
            raise ValueError((now, tick, entry["RuntimeMap"]))
        due[tick % TICS] += 1
    return dict(maptime=now, phase_counts=[due[i] for i in range(TICS)])


def check(source, thermal):
    with thermal.open() as stream:
        rows = list(csv.DictReader(stream))
    checks = {}
    for size, label in ((190, "fixed190"), (500, "fixed500"), (1590, "fixedfull")):
        folder = source / label
        before = phases(folder / "in.zds")
        after = phases(folder / "advanced.zds")
        if (
            after["maptime"] <= before["maptime"]
            or before["phase_counts"] != after["phase_counts"]
        ):
            raise ValueError(("Changed saved phases", size, before, after))
        if sum(before["phase_counts"]) != size - 1:
            raise ValueError(("NPC count", size))
        samples = [
            row
            for row in rows
            if row["session"] == "fixedheat" + ("full" if size == 1590 else str(size))
        ]
        if len(samples) != 160:
            raise ValueError("Expected 160 tics")
        for row in samples:
            due = before["phase_counts"][int(row["tic"]) % TICS]
            if int(row["CaelumContaminationNPC.Step.calls"]) != due:
                raise ValueError(
                    (
                        "Exposure cadence differs",
                        size,
                        row["tic"],
                        due,
                        row["CaelumContaminationNPC.Step.calls"],
                    )
                )
        checks[size] = dict(before=before, after=after, verified_tics=len(samples))
        print(
            size,
            before["maptime"],
            after["maptime"],
            min(before["phase_counts"]),
            max(before["phase_counts"]),
        )
    return checks


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "source", type=Path, help="Native profile folders from benchmark.py --save"
    )
    p.add_argument("--evidence", type=Path, default=HERE)
    args = p.parse_args()
    result = check(args.source, args.evidence / "thermal.csv")
    (args.evidence / "deadlines.json").write_bytes(
        (json.dumps(result, indent=2) + "\n").encode("ascii")
    )
