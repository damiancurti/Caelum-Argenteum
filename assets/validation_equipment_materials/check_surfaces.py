"""Check registered material coverage, tier inlays, source alpha and portrait-pack isolation."""
import argparse
from collections import Counter
from pathlib import Path
import re
from zipfile import ZipFile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
FILTER = SRC / "filter/game-doom"
GEAR = Path("models/caelum/players/gear")


def check(trial):
    declarations = (SRC / "GLDEFS").read_text() + (SRC / "caelum/data/equipment_surface_response.gldefs").read_text()
    bindings = Counter(re.findall(r'material texture "([^"]+)"', declarations))
    pairs = re.findall(r'material texture "([^"]+)"\s*\{\s*specular "([^"]+)"', declarations)
    spec_paths = dict(pairs)
    covered = 0
    inlays = 0
    for source in sorted((SRC / GEAR).glob("*.png")):
        if source.name.startswith("s") or source.stem.endswith("_spec"):
            continue
        key = source.relative_to(SRC).as_posix()
        if bindings[key] != 1:
            raise ValueError(f"{bindings[key]} material bindings for {key}")
        diffuse = FILTER / key
        with Image.open(source) as original, Image.open(diffuse) as current, Image.open(FILTER / spec_paths[key]) as shine:
            scale = 4 if source.stem.split("_t")[0] == "a1_0" else 1
            expected = (original.width * scale, original.height * scale)
            if current.size != expected or shine.size != current.size:
                raise ValueError(f"UV size changed for {key}")
            if original.convert("RGBA").getchannel("A").resize(expected, Image.Resampling.NEAREST).tobytes() != current.getchannel("A").tobytes():
                raise ValueError(f"Coverage changed for {key}")
            if not shine.getbbox():
                raise ValueError(f"Empty reflection map for {key}")
            old_mask = SRC / spec_paths[key]
            if old_mask.exists():
                with Image.open(old_mask) as mask:
                    if np.any(np.asarray(shine) < np.asarray(mask.convert("L").resize(expected, Image.Resampling.NEAREST))):
                        raise ValueError(f"Tier finish lost reflection for {key}")
                inlays += 1
        covered += 1
    if trial:
        with ZipFile(trial) as archive:
            if any(name.startswith(GEAR.as_posix() + "/") for name in archive.namelist()):
                raise ValueError("The optional portrait pack overrides the production equipment")
    print(f"{covered} single material registrations and matching alpha masks; {inlays} preserved tier reflection masks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--portraits", type=Path)
    check(parser.parse_args().portraits)
