"""Validate independent wrist motion, face profiles and modeled corneas in the exported banks."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
from character_mesh_frames import read_model
from generate_fitted_armour import ART, MODELS, rest_key
from sculpted_character_art import MATERIALS


def positions(path):
    return np.concatenate([s.positions for s in read_model(path.read_bytes())], axis=1)


def check_hands():
    catalog = json.loads((ART / "MODULES.json").read_bytes())
    pair = next(r for r in catalog if r["item"] == "giant_gauntlets")
    samples = 0
    max_error = 0.
    for identity in range(14):
        key = rest_key(pair["module"], identity)
        for bank, field in (("players", "body_fit_sha256"), ("actions", "action_body_fit_sha256")):
            path = MODELS / bank / "gear" / (key + ".md3")
            assert sha256(path.read_bytes()).hexdigest() == pair[field][identity]
            shells = positions(path)
            hands = positions(MODELS / bank / f"b{identity}_hands.md3")
            if bank == "players":
                original_hands = hands[0]
                original_shells = shells[0]
            for side in (-1, 1):
                mask = side*original_hands[:, 1] > 0
                tips = (side*original_shells[:, 1] > 0) & (original_shells[:, 2] < original_hands[mask, 2].min())
                # The fingertips extend past the native fingers and follow their own palm, even when arms cross.
                assert tips.any(), (identity, side)
                center = hands[:, mask].mean(axis=1)
                distance = np.linalg.norm(shells[:, tips].mean(axis=1)-center, axis=1)
                neutral = np.linalg.norm(original_shells[tips].mean(0) - original_hands[mask].mean(0))
                deviation = np.max(abs(distance-neutral))
                assert deviation < .25, (identity, side, bank, deviation)
                max_error = max(max_error, float(deviation))
                samples += len(distance)
    return {"hand_samples": samples, "max_fingertip_to_hand_distance_change_cm": round(max_error, 4)}


def material_mask(surface, material):
    return (np.floor(surface.uv * [8, 4]) @ [1, 8]) == MATERIALS.index(material)


def check_relief(face, eye, neutral):
    # Pick the corners in the upright pose. Use those vertices in every animation,
    # including frames where the head has turned or fallen to the ground.
    rim = material_mask(eye, "dark")
    edge = neutral.positions[0, rim]
    corners = [edge[:, 1].argmin(), edge[:, 1].argmax()]
    lids = [edge[:, 2].argmin(), edge[:, 2].argmax()]
    ring = eye.positions[:, rim]
    inner, outer = ring[:, corners].transpose(1, 0, 2)
    low, high = ring[:, lids].transpose(1, 0, 2)
    forward = np.cross(outer - inner, high - low)
    forward /= np.linalg.norm(forward, axis=1, keepdims=True)
    center = eye.positions[:, material_mask(eye, "pupil")].mean(axis=1)
    relief = np.sum((center - (inner + outer) / 2) * forward, axis=1)
    assert np.all(relief > 0), "The pupil must sit forward of the line between the two corners"
    # The outer ring shares a closed boundary with the lids in the skin surface.
    skin = {tuple(v): i for i, v in enumerate(face.positions[0])}
    shared = [(i, skin[tuple(v)]) for i, v in enumerate(ring[0]) if tuple(v) in skin]
    assert len(shared) == len(edge) // 2
    eye_ids, lid_ids = zip(*shared)
    assert np.array_equal(ring[:, eye_ids], face.positions[:, lid_ids])
    return relief


def check_heads():
    count = 0
    tips = {}
    relief = []
    for identity in range(6):
        projections = []
        for variant in range(8):
            name = f"head{identity}_{variant}.md3"
            neutral = read_model((MODELS / "players" / name).read_bytes())
            for bank, frames in (("players", 33), ("actions", 60)):
                for cut in ("", "open", "tuck"):
                    surfaces = read_model((MODELS / bank / cut / name).read_bytes())
                    face, left, right = surfaces[0], surfaces[-2], surfaces[-1]
                    assert all(len(s.positions) == frames for s in surfaces)
                    if bank == "players" and not cut:
                        # The goblin cheeks can project beyond a short nose.
                        front = face.positions[0]
                        projections.append(float(front[front[:, 1] == 0, 0].max()))
                    for side, eye, rest in ((-1, left, neutral[-2]), (1, right, neutral[-1])):
                        relief.extend(check_relief(face, eye, rest))
                        if bank == "players" and not cut:
                            assert np.all(side*eye.positions[0, :, 1] > 0)
                    count += 1
        assert len(set(projections)) == 8
        tips[str(identity)] = projections
    return {"head_meshes": count, "eye_frame_samples": len(relief),
            "pupil_projection_from_corner_chord_cm": [round(float(f(relief)), 4) for f in (min, max)],
            "neutral_nose_tip_x_by_body_cm": tips}


if __name__ == "__main__":
    print(json.dumps({**check_hands(), **check_heads()}, indent=2))
