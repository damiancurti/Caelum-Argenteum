"""Read the real model slots, family, sex and frame while photographing individual pieces, the fitted outfit and the bare reference."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_equipment_tiers"))
from tiers import image_stamp
from studio import prepare, probe, run


@dataclass(frozen=True)
class Case:
    form: int
    group: int
    kind: int
    pose: int
    mixed: bool = False

    @property
    def serial(self):
        return (
            1000 * self.mixed
            + 1
            + 60 * self.form
            + 12 * self.group
            + 3 * self.kind
            + self.pose
        )

    @property
    def filename(self):
        return f"f{self.form}-g{self.group}-k{self.kind}-p{self.pose}.png"


def jobs(forms):
    return [
        Case(f, g, k, p)
        for f in forms
        for g in range(5)
        for k in (range(4) if g < 4 else (0,))
        for p in range(3)
    ]


def capture(game, wardrobe, out, forms, mixed=False, overlay=None):
    prepare(game, out, wardrobe)
    inspector = out / "coverage.pk3"
    probe(
        inspector,
        "ArmourCoverageCamera",
        (HERE / "native.zs").read_text(encoding="utf-8-sig"),
    )
    cases = (
        [Case(f, 3, k, p, True) for f in forms for k in range(4) for p in range(3)]
        if mixed
        else jobs(forms)
    )
    observed = {}
    for attempt in range(2):
        unverified = [c for c in cases if c.serial not in observed]
        if not unverified:
            break
        where = out if not attempt else out / "retry"
        prepare(game, where, wardrobe)
        cmds = [
            [
                f"netevent armour_photo {c.serial}",
                "wait " + ("18" if attempt else "8"),
                f"screenshot {c.filename}",
                "wait 3",
            ]
            for c in unverified
        ]
        log = run(
            game,
            where,
            wardrobe,
            ([overlay] if overlay else []) + [inspector],
            cmds,
            seconds=75 + len(cmds) * 1.1,
        )
        rows = {}
        for line in log.splitlines():
            if line.startswith("ARMOUR_PHOTO "):
                r = list(map(int, line.split()[1:]))
                rows[r[0]] = r[1:]
        for c in unverified:
            f = where / c.filename
            if c.serial in rows and f.is_file() and image_stamp(f) == c.serial:
                r = rows[c.serial]
                assert r[:4] == [c.form, c.group, c.kind, c.pose], r
                assert r[-3:] == [
                    (
                        1 + ((c.kind + g) % 4 if c.mixed else c.kind)
                        if c.group in (g, 3)
                        else -1
                    )
                    for g in range(3)
                ]
                observed[c.serial] = r
                if attempt:
                    (out / c.filename).write_bytes(f.read_bytes())
        if not rows:
            raise AssertionError(log[-1800:])
    missing = [c for c in cases if c.serial not in observed]
    assert not missing, missing[:8]
    (out / "frames.json").write_text(
        json.dumps(observed, separators=(",", ":")) + "\n", encoding="utf8"
    )
    print(len(cases), "stamped native views")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("game", "wardrobe", "out"):
        p.add_argument(n, type=Path)
    p.add_argument("--forms", nargs="+", type=int, required=True, choices=range(14))
    p.add_argument("--mixed", action="store_true")
    p.add_argument("--overlay", type=Path)
    a = p.parse_args()
    capture(
        a.game.resolve(),
        a.wardrobe.resolve(),
        a.out.resolve(),
        a.forms,
        a.mixed,
        a.overlay.resolve() if a.overlay else None,
    )
