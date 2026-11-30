"""Check the three real finishes on body and floor. Each native capture contains a rendered state stamp."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_fitting_controls"))
from studio import catalogue, prepare, probe, run

SOCKETS = catalogue()
BASE = {
    (slot, kind): i
    for i, (slot, kind, tier) in enumerate(SOCKETS)
    if tier == 1 and slot >= 0
}
assert len(BASE) == 47 and len(SOCKETS) == 60


@dataclass(frozen=True)
class Case:
    form: int
    slot: int
    kind: int
    tier: int
    floor: int

    @property
    def item(self):
        return BASE[self.slot, self.kind]

    @property
    def serial(self):
        return (
            1
            + ((self.form * len(SOCKETS) + self.item) * 3 + self.tier - 1) * 2
            + self.floor
        )

    @property
    def filename(self):
        return f"f{self.form}-s{self.slot}-k{self.kind}-t{self.tier}-g{self.floor}.png"


def jobs(mode):
    if mode == "legacy":
        rows = [
            (0, 0, 0),
            (1, 1, 0),
            (2, 1, 0),
            (2, 1, 1),
            (3, 1, 0),
            (4, 1, 0),
            (5, 1, 0),
        ]
        return [Case(0, s, k, t, g) for s, k, g in rows for t in (1, 2, 3)]
    if mode == "heads":
        return [
            Case(form, 2, k, t, 0)
            for form in range(1, 14)
            for k in range(4)
            for t in (1, 2, 3)
        ]
    floor = int(mode == "ground")
    return [Case(0, s, k, t, floor) for s, k in BASE for t in (1, 2, 3)]


def build_probe(path, legacy):
    source = (HERE / "observer.zs").read_text(encoding="utf-8-sig")
    columns = list(zip(*SOCKETS))
    source = source.replace("SLOTS", ",".join(map(str, columns[0]))).replace(
        "KINDS", ",".join(map(str, columns[1]))
    )
    if legacy:
        source = source.replace(
            "CHECK_TIER", "if(slot==2 && actualTier!=tier){signature=0;return;}"
        ).replace("GROUND", "room.groundHelmet")
    else:
        source = source.replace(
            "CHECK_TIER",
            "if(room.selectedTiers[slot]!=tier || actualTier!=tier){signature=0;return;}",
        )
        source = source.replace("GROUND", "room.groundItem")
    probe(path, "EquipmentTierObserver", source)


def image_stamp(path):
    with Image.open(path) as im:
        im = im.convert("RGB")
        r, g, b = im.getpixel((3, 5))
        if r < 180 or g > 50 or b < 180:
            return -1
        return sum((im.getpixel((12 + 8 * i, 5))[0] > 125) << i for i in range(15))


def photograph(game, out, wardrobe, cases, legacy=False, slow=False):
    wardrobe, _ = prepare(game, out, wardrobe)
    inspector = out / "tier-observer.pk3"
    build_probe(inspector, legacy)
    commands = []
    prep = [
        "netevent outfit_still",
        "wait 5",
        "netevent outfit_hud 0",
        "wait 5",
        "netevent outfit_detail "
        + ("0" if all(c.floor for c in cases) and not legacy else "1"),
        "wait 5",
    ]
    for i, case in enumerate(cases):
        # Worn right-hand weapon and left-hand shield need opposing three-quarter views; feet and armour use the front.
        angle = (
            1
            if case.slot == 0 and not case.floor
            else -1 if case.slot == 1 and not case.floor else 0
        )
        if (
            case.slot == 0
            and not case.floor
            and case.kind in (17, 18, 19, 23, 24, 25, 26)
        ):
            # These objects sit next to the wrist. This side keeps the palm from covering the finish.
            angle = -3
        cmds = prep.copy() if i == 0 else []
        cmds += [
            f"netevent outfit_select {case.form} {case.item} {case.tier}",
            "wait 3",
            f"netevent outfit_floor {case.floor}",
            "wait 3",
            f"netevent outfit_angle {angle}",
            "wait 4",
            f"netevent tier_photo {case.serial}",
            "wait " + ("34" if slow else "12"),
            f"screenshot {case.filename}",
            "wait " + ("8" if slow else "4"),
        ]
        commands.append(cmds)
    if not legacy:
        commands[-1].extend(
            ["map MAP03", "wait 65", "netevent tier_campaign", "wait 12"]
        )
    text = run(
        game, out, wardrobe, [inspector], commands, seconds=100 + len(cases) * 1.8
    )
    observed = {}
    for line in text.splitlines():
        if line.startswith("TIER_RENDER "):
            row = list(map(int, line.split()[1:]))
            observed[row[0]] = row
    missed = []
    valid = {}
    for case in cases:
        path = out / case.filename
        if (
            not path.exists()
            or image_stamp(path) != case.serial
            or case.serial not in observed
        ):
            missed.append(case)
        else:
            row = observed[case.serial]
            assert row[1:7] == [
                case.form,
                case.item,
                case.slot,
                case.kind,
                case.tier,
                case.floor,
            ], (case, row)
            valid[case.serial] = row
    if not legacy:
        singles = [
            list(map(int, l.split()[1:]))
            for l in text.splitlines()
            if l.startswith("SINGLE_CAMPAIGN ")
        ]
        assert sorted(singles) == [
            [k, t, 1, 1] for k in range(20, 23) for t in range(1, 4)
        ], singles
    return missed, valid


def capture(game, out, wardrobe, mode, only=None):
    cases = jobs(mode)
    if only:
        cases = [case for case in cases if case.serial in only]
    missed, observed = photograph(game, out, wardrobe, cases, legacy=mode == "legacy")
    for attempt in range(1, 3):
        if not missed:
            break
        chosen = list(missed)
        retry = out / f"retry{attempt}"
        missed, recovered = photograph(
            game, retry, wardrobe, chosen, legacy=mode == "legacy", slow=True
        )
        for case in chosen:
            if case.serial in recovered:
                shutil.copyfile(retry / case.filename, out / case.filename)
        observed.update(recovered)
    if missed:
        raise ValueError(
            ("Missing rendered case stamps", [(c.serial, c.filename) for c in missed])
        )
    (out / "frames.json").write_text(
        json.dumps(observed, indent=2) + "\n", encoding="utf8"
    )
    print(f"{len(cases)} verified {mode} frames")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("game", "wardrobe", "out"):
        p.add_argument(name, type=Path)
    p.add_argument(
        "--mode", choices=("worn", "ground", "heads", "legacy"), required=True
    )
    p.add_argument("--only", nargs="+", type=int)
    a = p.parse_args()
    capture(a.game.resolve(), a.out.resolve(), a.wardrobe.resolve(), a.mode, a.only)
