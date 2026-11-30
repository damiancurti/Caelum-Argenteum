"""Re-export the three native carnivores and check the ground anchor and tail margin of each sprite."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import struct
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "assets/generators"), str(ROOT / "build/atlas-lib")]
from generate_native_wildlife import DATASET, build_model


def verify():
    results = {}
    with TemporaryDirectory() as name:
        scratch = Path(name)
        for species in ("ManedWolf", "Puma", "Jaguar"):
            design = DATASET[species]
            model, coat = build_model(species, scratch, design)
            stem = ROOT / "src/models/caelum/fauna" / species.lower()
            assert model == stem.with_suffix(".md3").read_bytes()
            assert coat == stem.with_suffix(".png").read_bytes()
            offsets = set()
            margins = []
            for letter in "ABCDEFGHIJKL":
                sprite = scratch / f"{design['sprite']}{letter}0.png"
                data = sprite.read_bytes()
                assert data == (ROOT / "src/sprites/caelum/fauna" / sprite.name).read_bytes()
                offset = data.index(b"grAb") + 4
                offsets.add(struct.unpack_from(">ii", data, offset))
                with Image.open(sprite) as bitmap:
                    left, top, right, bottom = bitmap.getchannel("A").getbbox()
                    margins.append(min(left, top, bitmap.width - right, bitmap.height - bottom))
            assert len(offsets) == 1 and min(margins) >= 1
            results[species] = dict(
                md3_sha256=sha256(model).hexdigest(),
                identical_files=14,
                fallback_frames=12,
                ground_anchor=next(iter(offsets)),
                minimum_transparent_margin_px=min(margins),
            )
    return results


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
