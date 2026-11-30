"""Create matching floor displays from the neutral frame of each fitted armour piece."""

import argparse
import json
from pathlib import Path

import numpy as np

from character_mesh_frames import ROOT, Surface, encode, read_model

SRC = ROOT / "src"
GEAR = Path("models/caelum/players/gear")
DESIGNS = ROOT / "assets/source/art/inventory_models_647"
# Match the neutral wearer's 56 map units / 170 model units on a 0.25 scale pickup.
PICKUP_SCALE = 56 / 170 / 0.25


def grounded(meshes, pair):
    positions = [mesh.positions[0].copy() for mesh in meshes]
    cloud = np.concatenate(positions)
    if pair:
        # Arrange both gloves or boots together, keeping their complete silhouettes and UVs.
        offsets = {}
        for side in (-1, 1):
            lateral = side * cloud[:, 1]
            part = lateral[lateral > 0]
            if not len(part):
                raise ValueError("The neutral model is missing one side of a pair")
            offsets[side] = side * (part.min() - np.ptp(part) / 16)
        for mesh, points in zip(meshes, positions):
            signs = np.sign(points[:, 1])
            if np.any(signs[mesh.faces] != signs[mesh.faces[:, :1]]) or np.any(signs == 0):
                raise ValueError("Paired equipment crosses the body centre")
            for side in (-1, 1):
                points[signs == side, 1] -= offsets[side]
        cloud = np.concatenate(positions)
    origin = (cloud.min(0) + cloud.max(0)) / 2
    origin[2] = cloud[:, 2].min()
    surfaces = []
    for mesh, points in zip(meshes, positions):
        points -= origin
        # Fitted models face +X. The established inventory displays face -Y.
        rotated = np.column_stack((points[:, 1], -points[:, 0], points[:, 2]))
        surfaces.append(Surface(rotated[None], mesh.faces, mesh.uv, mesh.shader))
    return surfaces


def displays():
    lines = []
    for slot, family in enumerate(("torso", "hands", "feet"), 1):
        design = json.loads((DESIGNS / ("armor_" + family) / "DESIGN.json").read_bytes())
        for item in design["variants"].values():
            stem = f"a{slot}_{item['item_type']}"
            meshes = read_model((SRC / GEAR / (stem + ".md3")).read_bytes())
            yield GEAR / "ground" / (stem + ".md3"), encode(stem, grounded(meshes, slot != 1))
            for tier, frame in enumerate("AYZ", 1):
                skin = stem if tier == 1 else f"{stem}_t{tier}"
                scale = " ".join([f"{PICKUP_SCALE:.8f}"] * 3)
                lines.append(
                    f'Model CaelumArmorPickup {{ Path "{GEAR.as_posix()}" Model 0 "ground/{stem}.md3" '
                    f'Skin 0 "{skin}.png" Scale {scale} CorrectPixelStretch DontCullBackFaces '
                    f'FrameIndex {item["sprite"]} {frame} 0 0 }}'
                )
    yield Path("caelum/data/fitted_armour_drops.modeldef"), ("\n".join(lines) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for member, data in displays():
        path = SRC / member
        if args.check:
            if not path.is_file() or path.read_bytes() != data:
                raise ValueError(f"Stale fitted armour drop: {member}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
