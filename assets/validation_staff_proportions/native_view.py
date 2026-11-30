"""Capture the same live held/dropped projections with and without each rod or reference blade."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_equipment_tiers"))
from tiers import BASE, image_stamp
from studio import prepare, probe, run

TYPES = (3, 1, 21, 18)
LABELS = ("Daga", "Varita", "Bastón", "Cetro")


def capture(game, wardrobe, out, action=False, overlay=None, only=None):
    prepare(game, out, wardrobe)
    observer = out / "camera.pk3"
    probe(
        observer,
        "StaffScaleCamera",
        (HERE / "native_view.zs").read_text(encoding="utf-8-sig"),
    )
    commands = []
    expected = {}
    for i, kind in enumerate(TYPES):
        if only and kind not in only:
            continue
        for tier in (1, 2, 3):
            for floor in ((0,) if action else (0, 1)):
                for blank in (1, 0):
                    serial = (
                        2 * (1 + (i * 3 + tier - 1) * 2 + floor) + blank + 1000 * action
                    )
                    name = f"k{kind}-t{tier}-floor{floor}-blank{blank}.png"
                    steps = []
                    if not commands:
                        steps.extend(
                            ["netevent outfit_still", "netevent outfit_hud 0", "wait 6"]
                        )
                    if blank:
                        steps.extend(
                            [
                                f"netevent outfit_select 0 {BASE[0,kind]} {tier}",
                                "wait 5",
                                f"netevent outfit_floor {floor}",
                                "wait 5",
                                f"netevent outfit_detail {int(not floor)}",
                                f"netevent outfit_angle {-3 if not floor else 0}",
                                "wait 5",
                            ]
                        )
                    steps.extend(
                        [
                            f"netevent staff_photo {serial}",
                            "wait 12",
                            f"screenshot {name}",
                            "wait 4",
                        ]
                    )
                    commands.append(steps)
                    expected[serial] = (name, kind, tier, floor, blank)
    log = run(
        game, out, wardrobe, ([overlay] if overlay else []) + [observer], commands
    )
    observed = {
        int(line.split()[1]): list(map(int, line.split()[2:]))
        for line in log.splitlines()
        if line.startswith("STAFF_PHOTO ")
    }
    assert set(observed) == set(expected), set(expected) - set(observed)
    for n, (name, kind, tier, floor, blank) in expected.items():
        assert observed[n] == [kind, tier, floor, blank, kind * 3 + tier], (
            n,
            observed[n],
        )
        assert image_stamp(out / name) == n, (n, name)
    (out / "native.json").write_text(
        json.dumps(
            {
                "observations": observed,
                "camera": "Identical fitting-room three-quarter angle, same camera and frozen actor for each visible/hidden pair.",
            },
            indent=2,
        )
        + "\n",
        encoding="utf8",
    )
    print(len(expected), "stamped native frames")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("wardrobe", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--action", action="store_true")
    p.add_argument("--overlay", type=Path)
    p.add_argument("--only", nargs="+", type=int, choices=TYPES)
    a = p.parse_args()
    capture(
        a.game.resolve(),
        a.wardrobe.resolve(),
        a.out.resolve(),
        a.action,
        a.overlay.resolve() if a.overlay else None,
        a.only,
    )
