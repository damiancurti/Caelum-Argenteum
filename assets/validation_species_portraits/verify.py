"""Prove the species rewrap only changes texture coordinates on animated models."""
from pathlib import Path
import argparse
import json
import re
import struct
import sys
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT / "assets/generators"))
from species_portraits import texture
from refine_model_materials import png

MATCH = re.compile(r"models/caelum/(players|actions)/(?:open/|tuck/)?(head|mane)([2-9]|1[0-3])_[0-7]\.md3")


def geometry(data):
    # Compare everything except UVs, including frame bounds, normals, triangle
    # indices and every animated point, without relying on a rendered angle.
    result = bytearray(data)
    offset = struct.unpack_from("<I", data, 100)[0]
    for _ in range(struct.unpack_from("<I", data, 84)[0]):
        _, _, _, frames, _, count, _, _, _, st, _, size = struct.unpack_from("<4s64s10I",data,offset)
        start = offset+st
        uv = np.frombuffer(data, dtype="<f4", count=2*count, offset=start)
        assert np.isfinite(uv).all() and uv.max()<=1 and uv.min()>=0
        result[start:start+count*8] = bytes(count*8)
        offset += size
    return result, frames


def check(previous):
    heads = coats = samples = 0
    with ZipFile(previous) as archive:
        for path in archive.namelist():
            match = MATCH.fullmatch(path)
            if not match:
                continue
            old, new = archive.read(path), (SRC/path).read_bytes()
            before, frames = geometry(old)
            after, _ = geometry(new)
            assert old != new and before == after, path
            heads += match[2]=="head"
            coats += match[2]=="mane"
            samples += frames
        for path in archive.namelist():
            if path.startswith("models/caelum/portraits/") and not path.endswith("/"):
                assert archive.read(path)==(SRC/path).read_bytes(), path
    assert (heads, coats)==(576,224)
    checked = 0
    for i in range(2,14):
        for face in range(8):
            for tone in range(3):
                key = f"head{i}_{face}_{tone}"
                path = SRC/"filter/game-doom/models/caelum/players"/(key+".png")
                assert png(texture(key))==path.read_bytes(), key
                checked += 1
    print(json.dumps(dict(heads=heads, coats=coats, unchanged_geometry_samples=samples,
                          deterministic_skins=checked, human_portrait_bank="unchanged"), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous",type=Path,help="5.18.67 caelum_appearance.pk3")
    check(parser.parse_args().previous)
