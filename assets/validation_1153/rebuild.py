"""Rebuild only the Mikilo motion derivatives after the #690 export."""
from pathlib import Path
import hashlib
import json
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
import generate_enemy_attack_motion as motion
import bake_world_figures as figures


def rebuild():
    conf = json.loads((motion.SOURCE / "MOTION.json").read_bytes())
    actor = "CaelumBestiary009"
    _, name, model, (idle, wind, hit), options, profile, source = next(
        row for row in motion.actors(conf) if row[0] == actor)
    neutral = np.concatenate(idle)
    shape = neutral.min(0), neutral.max(0)
    keys = [(cast, row) for cast in (False, True)
            for row in conf["cast" if cast else "melee"]]
    frames = [motion.track(a, b, c, shape, profile, keys, False)
              for a, b, c in zip(idle, wind, hit)]
    blob = motion.encode(name, model, frames)
    path = motion.OUT / (name + ".md3")
    path.write_bytes(blob)
    report = motion.SOURCE / "PROVENANCE.json"
    records = json.loads(report.read_bytes())
    records[actor] = {"model": path.relative_to(ROOT).as_posix(), "source": source,
                      "profile": profile, "frames": len(keys),
                      "sha256": hashlib.sha256(blob).hexdigest()}
    report.write_bytes((json.dumps(records, indent=2, sort_keys=True) + "\n").encode())
    data = motion.SRC / "caelum/data"
    attack = data / "enemy_attacks.modeldef"
    block = motion.block_for(actor, name, options, False)
    s, count = re.subn(r"Model " + actor + r"\s*\{[^{}]+\}", block.rstrip(),
                       attack.read_text("utf8"))
    assert count == 1
    attack.write_bytes(s.encode())
    painted = data / "painted_figures.modeldef"
    scale = re.search(r"Scale [^\n]+", block)[0]
    s, count = re.subn(r"(Model " + actor + r"\s*\{[^{}]+?)Scale [^\n]+",
                       lambda m: m[1] + scale, painted.read_text("utf8"))
    assert count == 2
    painted.write_bytes(s.encode())
    print(figures.bake(actor))


if __name__ == "__main__":
    rebuild()
