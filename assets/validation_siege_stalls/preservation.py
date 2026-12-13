"""Check decoded pixels and registration metadata directly inside two game packages."""

import argparse
import io
from pathlib import Path
import re
import zipfile

from PIL import Image


def check(original, candidate):
    old = {name.lower(): name for name in original.namelist()}
    new = {name.lower(): name for name in candidate.namelist()}
    skin = "models/caelum/projectiles/breath.png"
    folder = "graphics/caelum/vfx/"

    def decoded(package, key):
        with Image.open(io.BytesIO(package.read(key))) as im:
            return im.convert("RGBA")

    def compare(a, b, label):
        if a.size != b.size or a.tobytes() != b.tobytes():
            raise ValueError(("RGBA changed", label))

    compare(decoded(original, old[skin]), decoded(candidate, new[skin]), skin)
    clips = set()
    changed = 0
    for group in ("elemental", "breath"):
        key = folder + group + ".textures"
        before = original.read(old[key]).decode().splitlines()
        after = candidate.read(new[key]).decode().splitlines()
        for line, replacement in zip(before, after, strict=True):
            if line == replacement:
                continue
            meta, patch = line.split(" Patch ")
            match = re.fullmatch(r'Sprite "(\w+)", (\d+), (\d+) \{ .*', meta)
            sprite, w, h = match.groups()
            atlas, dx, dy = re.fullmatch(
                r'"([^"]+)", (-?\d+), (-?\d+) \}', patch
            ).groups()
            if atlas not in (folder + "statuses.png", folder + "projectiles.png"):
                raise ValueError(("Unexpected binding", sprite))
            target = re.fullmatch(
                re.escape(meta) + r' Patch "([^"]+)", 0, 0 \}', replacement
            )[1]
            target = target.lower()
            x, y = -int(dx), -int(dy)
            source = decoded(original, old[atlas])
            compare(
                source.crop((x, y, x + int(w), y + int(h))),
                decoded(candidate, new[target]),
                sprite,
            )
            clips.add(target)
            changed += 1
    if (
        (changed, len(clips)) != (32, 20)
        or old.keys() - new.keys()
        or new.keys() - old.keys() != clips
    ):
        raise ValueError("Unexpected changes to package resources")
    for key in old.keys():
        if (
            key.startswith(folder)
            and key not in (folder + "elemental.textures", folder + "breath.textures")
            and original.read(old[key]) != candidate.read(new[key])
        ):
            raise ValueError(("Unexpected VFX change", key))
    size = (
        sum(candidate.getinfo(new[p]).compress_size for p in clips | {skin})
        - original.getinfo(old[skin]).compress_size
    )
    print(
        f"Identical RGBA for 32 clip bindings and the model skin. Added image payload: {size:,} bytes."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.reference) as a, zipfile.ZipFile(args.candidate) as b:
        check(a, b)
