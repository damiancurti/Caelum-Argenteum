"""Check that a mixed-tier loadout survives importing and resaving a legacy campaign."""

import argparse
import json
from pathlib import Path
import re
import shutil
import sys
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_animal_jaws"))
from campaign import play


def run(old, game, out, baseline_only=False):
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "save-probe.pk3"
    with ZipFile(probe, "w") as archive:
        archive.writestr(ZipInfo("ZSCRIPT"), (HERE / "save.zs").read_bytes())
        archive.writestr(ZipInfo("MAPINFO"), 'gameinfo { AddEventHandlers="EquipmentFinishSaveCheck" }')

    stages = [
        ("original", old, None, "legacy"),
        ("imported", game, "legacy", "current"),
        ("reloaded", game, "current", None),
    ]
    records = {}
    previous_directory = None
    for label, release, source, target in stages[:1] if baseline_only else stages:
        directory = out / label
        directory.mkdir(exist_ok=True)
        if source:
            name = source + ".zds"
            shutil.copyfile(previous_directory / name, directory / name)
            entry = ["-loadgame", name]
        else:
            entry = ["+map", "MAP01"]
        commands = ["wait 90"]
        if not source:
            commands.extend(["netevent finish994_make", "wait 35"])
        commands.extend(["netevent finish994_read", "wait 10"])
        if target:
            commands.extend(["save " + target, "wait 45"])
        log = play(release, directory, probe, entry, commands)
        match = re.search(r"FINISH_SAVE ([\d -]+)", log)
        assert match and "FINISH_FAIL" not in log, f"{label}: see {directory / 'engine.log'}"
        row = list(map(int, match[1].split()))
        assert all(n > 0 for n in row[:3]) and row[3:6] == [3, 2, 3], (label, row)
        assert row[6:] == ([12, 5, 10] if source else [10, 1, 2]), (label, row)
        if records:
            assert records["original"][:6] == row[:6], (label, row)
        records[label] = row
        previous_directory = directory
    print(json.dumps(records, indent=2))
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("game", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--baseline-only", action="store_true")
    args = parser.parse_args()
    run(args.previous.resolve(), args.game.resolve(), args.folder.resolve(), args.baseline_only)
