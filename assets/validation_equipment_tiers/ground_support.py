"""Render every support implement after switching from a shield to a fresh floor actor."""

import argparse
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image

from tiers import BASE, Case, build_probe, image_stamp, prepare, run

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_animal_jaws"))
from campaign import play


def campaign(game, out):
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "ground-campaign.pk3"
    with ZipFile(probe, "w") as package:
        package.writestr("ZSCRIPT", (HERE / "ground_campaign.zs").read_bytes())
        package.writestr("MAPINFO", 'gameinfo { AddEventHandlers="GroundFinishCampaignCheck" }')
    log = play(game, out, probe, ["+map", "MAP03"], [
        "wait 80", "netevent ground_campaign", "wait 10",
        "map MAP02", "wait 90", "netevent ground_campaign", "wait 10",
    ])
    assert "FLOOR994_FAIL" not in log
    for game_map in ("MAP03", "MAP02"):
        assert f"FLOOR994_COMPLETE {game_map} 141" in log
    print("282 native campaign floor checks passed.")


def verify(game, out):
    wardrobe, _ = prepare(game, out)
    observer = out / "ground-observer.pk3"
    build_probe(observer, False)
    shield = BASE[1, 1]
    cases = [Case(0, 0, kind, tier, 1) for kind in range(23, 27) for tier in (1, 2, 3)]
    commands = []
    for i, case in enumerate(cases):
        steps = (
            []
            if i
            else [
                "netevent outfit_still",
                "wait 5",
                "netevent outfit_hud 0",
                "wait 5",
                "netevent outfit_detail 1",
                "wait 5",
            ]
        )
        steps.extend(
            [
                f"netevent outfit_select 0 {shield} 1",
                "wait 6",
                "netevent outfit_floor 1",
                "wait 8",
                f"netevent outfit_select 0 {case.item} {case.tier}",
                "wait 8",
                f"netevent tier_photo {case.serial}",
                "wait 22",
                f"screenshot {case.filename}",
                "wait 7",
            ]
        )
        commands.append(steps)
    log = run(game, out, wardrobe, [observer], commands)
    records = {
        values[0]: values
        for line in log.splitlines()
        if line.startswith("TIER_RENDER ")
        for values in [list(map(int, line.split()[1:]))]
    }
    frames = {23: [0, 24, 25], 24: [9, 10, 11], 25: [0, 24, 25], 26: [15, 16, 17]}
    views = {}
    for case in cases:
        image = out / case.filename
        assert image_stamp(image) == case.serial, case
        row = records[case.serial]
        assert row[3:7] == [0, case.kind, case.tier, 1], row
        assert row[-2:] == [frames[case.kind][case.tier - 1], case.tier], row
        # Exclude the render stamp and the outer margins from material comparisons.
        with Image.open(image) as frame:
            width, height = frame.size
            crop = frame.convert("RGB").crop(
                (width // 16, height // 14, width * 15 // 16, height * 13 // 14)
            )
            views[case.kind, case.tier] = np.asarray(crop, dtype=np.int16)
    changes = {}
    for kind in frames:
        changes[kind] = []
        for before, after in ((1, 2), (1, 3), (2, 3)):
            delta = np.abs(views[kind, before] - views[kind, after]).max(axis=2)
            different = int(np.count_nonzero(delta > 10))
            assert different >= 30, (kind, before, after, different)
            changes[kind].append(different)
    (out / "support-ground-result.json").write_text(
        json.dumps(changes, indent=2) + "\n", encoding="utf8"
    )
    print(json.dumps(changes))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("game", type=Path)
    args.add_argument("out", type=Path)
    args.add_argument("--campaign-only", action="store_true")
    parsed = args.parse_args()
    game, out = parsed.game.resolve(), parsed.out.resolve()
    campaign(game, out / "campaign")
    if not parsed.campaign_only:
        verify(game, out)
