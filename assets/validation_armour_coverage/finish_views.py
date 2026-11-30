"""Record all twelve armour entries on the body and floor at three tiers using the fitting room's real pickups and model slots."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_equipment_tiers"))
from tiers import jobs, capture

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("game", "fixture", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--mode", choices=("worn", "ground"), required=True)
    args = p.parse_args()
    allowed = [c.serial for c in jobs(args.mode) if c.slot in (3, 4, 5)]
    assert len(allowed) == 36
    capture(
        args.game.resolve(),
        args.out.resolve(),
        args.fixture.resolve(),
        args.mode,
        allowed,
    )
