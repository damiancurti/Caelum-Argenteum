"""Check the installed hair models, skins and fallback strips in the review checkout."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
import generate_player_action_motion as actions
import generate_player_families as families
from bake_player_sprites import HEAD_CELL, OUT, head_poses
from character_mesh_frames import read_model


def reproduce():
    # Compare exporter output to the checked-in bytes without rewriting the checkout.
    seen = set()

    def compare(path, blob):
        if path.read_bytes() != blob:
            raise AssertionError(f"Different bytes for {path.relative_to(ROOT)}")
        seen.add(path)

    with patch.object(Path, "write_bytes", compare):
        families.main(hair_only=True)
        actions.main(hair_only=True)
    return len(seen)


def check():
    meshes = textures = strips = 0
    largest = 0
    for identity in range(6):
        _, poses, _ = head_poses(identity)
        for style in range(4):
            key = f"hair{identity}_{style}"
            reference = None
            for bank, frames in ((families.OUT, 33), (actions.OUT, 60)):
                for cover in ("", "tuck"):
                    path = bank / cover / (key + ".md3")
                    [surface] = read_model(path.read_bytes())
                    count = surface.positions.shape[1]
                    assert len(surface.positions) == frames
                    assert count <= 4096 and len(surface.faces) <= 8192
                    assert np.isfinite(surface.positions).all()
                    assert np.all((surface.uv >= 0) & (surface.uv <= 1))
                    if reference is None:
                        reference = surface
                    assert np.array_equal(reference.uv, surface.uv)
                    assert np.array_equal(reference.faces, surface.faces)
                    largest = max(largest, count)
                    meshes += 1
            colors = set()
            for tint in range(len(families.CAT["hair_colors"])):
                skin = families.OUT / f"{key}_{tint}.png"
                colors.add(sha256(skin.read_bytes()).digest())
                with Image.open(skin) as image:
                    assert image.size == (1024, 512)
                    image.verify()
                textures += 1
                for pose in range(len(poses)):
                    sheet = OUT / f"head{identity}/h{pose}_{style}_{tint}.png"
                    with Image.open(sheet) as image:
                        assert image.size == (8*HEAD_CELL, HEAD_CELL)
                        assert image.getbbox(), sheet
                    strips += 1
            assert len(colors) == 6
    return {"reproduced_files_including_manifests": reproduce(), "animated_meshes": meshes,
            "max_vertices_per_hair_mesh": largest, "skins": textures, "eight_angle_sprite_strips": strips}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
