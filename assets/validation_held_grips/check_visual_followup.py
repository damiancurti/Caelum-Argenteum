"""Check the registered review faces and the lateral silhouette of the animated shotgun."""

import argparse
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
from character_mesh_frames import read_model
from held_pose_rig import carry
from held_weapon_geometry import ART, MODELS, SRC, obj_groups


def faces(trial):
    checked = 0
    with ZipFile(trial) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate review asset path")
        for form in (0, 1):
            for face in range(4):
                stem = f"head{form}_{face}"
                for tone in range(3):
                    archive.getinfo(f"models/caelum/players/{stem}_{tone}.png")
                for bank in ("players", "actions"):
                    for cut in ("", "open", "tuck"):
                        path = MODELS / bank / cut / (stem + ".md3")
                        original = read_model(path.read_bytes())
                        wrapped = read_model(
                            archive.read(path.relative_to(SRC).as_posix())
                        )
                        for base, new in zip(original, wrapped, strict=True):
                            if np.min(new.uv) < 0 or np.max(new.uv) > 1:
                                raise ValueError(
                                    f"UV coordinates exceed the atlas for {path.name}"
                                )
                            for start in range(0, len(base.positions), 8):
                                end = start + 8
                                # Compare all triangle corners, including duplicated UV seam vertices.
                                if not np.array_equal(
                                    base.positions[start:end, base.faces],
                                    new.positions[start:end, new.faces],
                                ):
                                    raise ValueError(
                                        f"Geometry changed during texture wrapping: {path.name}"
                                    )
                        checked += 1
    return checked


def shotgun():
    groups = obj_groups(
        ART.parent / "inventory_models_647/ranged_weapons/editable/shotgun.obj"
    )

    def vertices(path):
        return np.concatenate(
            [s.positions for s in read_model(path.read_bytes())], axis=1
        )

    rest = vertices(MODELS / "inventory/ranged_weapons/shotgun.md3")[0]
    # Match each visible tube in the source art to the same vertex indices in the exported rig.
    masks = [
        cKDTree(groups[key].reshape(-1, 3)).query(rest)[0] < 0.015
        for key in ("barrel0", "barrel1")
    ]
    # The decorative tubes touch at their common edge. Only independent vertices identify a side.
    left, right = masks
    masks = [left & ~right, right & ~left]
    if not all(np.any(mask) for mask in masks):
        raise ValueError("Cannot distinguish the two painted tubes")
    if not np.allclose(
        rest[masks[0]].mean(0)[[0, 2]], rest[masks[1]].mean(0)[[0, 2]], atol=0.02
    ):
        raise ValueError(
            "The two tube centers are vertically staggered in the source art"
        )
    frames = 0
    for bank in ("players", "actions"):
        posed = vertices(MODELS / "held" / bank / "w14_1.md3")
        spread = posed[:, masks[1]].mean(1) - posed[:, masks[0]].mean(1)
        matrix, _ = carry(bank, "wide")
        local = np.einsum("fji,fj->fi", matrix, spread)
        if np.any(abs(local[:, 2]) > 0.15 * np.linalg.norm(local[:, :2], axis=1)):
            raise ValueError(f"Stacked silhouette in the {bank} bank")
        frames += len(posed)
    return frames


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path)
    args = parser.parse_args()
    print(
        f"{faces(args.trial)} wrapped head meshes and {shotgun()} shotgun frames verified."
    )
