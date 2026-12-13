"""Check both support contacts against the exported hand meshes across both animation banks."""

from pathlib import Path
import sys
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
from character_mesh_frames import read_model
from held_pose_rig import apply, carry
from held_weapon_geometry import DESIGN, MODELS, geometry, weapon


def vertices(path):
    return np.concatenate([s.positions for s in read_model(path.read_bytes())], axis=1)


def measure():
    combinations, max_distance = 0, 0.0
    for style in ("close", "wide", "bow"):
        _, _, palms, _ = geometry(style)
        for bank in ("players", "actions"):
            matrix, offset = carry(bank, style)
            contacts = apply(matrix, offset, np.array(palms))
            for form in range(14):
                for part in ("hands", "gloves"):
                    mesh = f"b{form}_{part}.md3"
                    original = vertices(MODELS / "players" / mesh)[0]
                    posed = vertices(MODELS / "held" / bank / style / mesh)
                    if len(contacts) != len(posed):
                        raise ValueError(f"Incomplete animation for {bank}/{mesh}")
                    for index, sign in enumerate((-1, 1)):
                        hand = posed[:, sign * original[:, 1] > 0]
                        delta = hand - contacts[:, index, None]
                        nearest = np.linalg.norm(delta, axis=2).min(axis=1)
                        max_distance = max(max_distance, float(nearest.max()))
                        combinations += len(nearest)
                        if nearest.max() > 3:
                            raise ValueError((style, bank, mesh, index, nearest.max()))
    gaps = {}
    for name, spec in DESIGN["weapons"].items():
        if spec[0] not in ("wide", "bow", "close"):
            continue
        actual = weapon(name)[1]
        _, _, palms, _ = geometry(spec[0])
        goal = np.linalg.norm(palms[1] - palms[0])
        gaps[name] = round(float(abs(actual - goal)), 4)
        if abs(actual - goal) > 0.65:
            raise ValueError(f"Registration mismatch for {name}")
    return {
        "animated_hand_samples": combinations,
        "max_nearest_hand_vertex_cm": round(max_distance, 3),
        "secondary_landmark_registration_error_cm": gaps,
    }


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
