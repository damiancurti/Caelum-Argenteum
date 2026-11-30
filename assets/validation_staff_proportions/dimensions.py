"""Compare both animated banks, the physical handle and the five dropped meshes against release 5.18.50."""

import argparse
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.distance import pdist

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT / "assets/generators"))
from character_mesh_frames import read_model
from generate_worn_equipment import load_obj
from generate_ground_equipment_tiers import surfaces

TARGETS = {
    "w1_1": ("magic_bases/staff", 0.74),
    "w21_1": ("polearms/utility_staff", 0.62),
    **{f"w18_{t}": ("magic_bases/scepter" + (f"_t{t}" if t > 1 else ""), 0.65) for t in (1, 2, 3)},
}
HAND = np.array([7.0, -31.0, 82.0])


def positions(parts):
    return np.concatenate([p.positions for p in parts], axis=1).astype(float)


def same_surfaces(previous, current):
    assert len(previous) == len(current)
    for before, after in zip(previous, current):
        assert before.shader == after.shader
        assert np.array_equal(before.faces, after.faces) and np.array_equal(before.uv, after.uv)


def grip_center(pieces, materials, center, axes):
    # Slice the actual shaft triangle-by-triangle at the authored hand height.
    # The grip must lie inside its cross section; a matching length alone can
    # conceal an upside-down fitting or a floating handle.
    cuts = []
    for s, material in zip(pieces, materials):
        if not material.startswith("wood"):
            continue
        tri = ((s.positions[0] - center) @ axes)[s.faces]
        for ia, ib in ((0, 1), (1, 2), (2, 0)):
            a, b = tri[:, ia, :], tri[:, ib, :]
            mask = (a[:, 2] < 0) != (b[:, 2] < 0)
            a, b = a[mask], b[mask]
            delta = b - a
            cuts.extend(a[:, :2] - delta[:, :2] * a[:, 2:3] / delta[:, 2:3])
    points = np.array(cuts)
    hull = ConvexHull(points)
    assert np.max(hull.equations[:, 2]) <= 0.02
    return np.ptp(points, axis=0)


def diameter(coords):
    hull = coords[ConvexHull(coords).vertices]
    i, j = np.triu_indices(len(hull), 1)
    distances = pdist(hull)
    index = distances.argmax()
    return float(distances[index]), (hull[j[index]] - hull[i[index]]) / distances[index]


def check(previous, game=None):
    read = game.read if game else lambda path: (SRC / path).read_bytes()
    result = {"equipment": {}, "floor": {}}
    human = positions(read_model(read("models/caelum/players/b0_hands.md3")))[0]
    right = human[:, 1] < 0
    wrist = right & (human[:, 2] > 86)
    fingertips = right & (human[:, 2] < 78)
    dagger = "models/caelum/players/gear/w3_1.md3"
    assert previous.read(dagger) == read(dagger)
    dagger_span = np.ptp(positions(read_model(read(dagger)))[0, :, 2])
    for module, (floor_source, width) in TARGETS.items():
        neutral_path = f"models/caelum/players/gear/{module}.md3"
        before = read_model(previous.read(neutral_path))
        after = read_model(read(neutral_path))
        old_rest, rest = positions(before)[0], positions(after)[0]
        reference_length = np.ptp(old_rest[:, 2])
        length = dagger_span if module == "w1_1" else reference_length
        center = HAND
        axes = np.eye(3)
        if module == "w1_1":
            center = np.array([6.8, -27.2, 80.8])
            tilt = np.radians(154)
            cos, sin = np.cos(tilt), np.sin(tilt)
            axes = np.array([[cos, 0, sin], [0, 1, 0], [-sin, 0, cos]])
        aligned = (rest - center) @ axes
        new_bounds = np.ptp(aligned, axis=0)
        ratio = length / reference_length
        assert abs(new_bounds[2] - length) < 0.04
        assert np.max(np.abs(new_bounds[:2] - np.ptp(old_rest, axis=0)[:2] * width * ratio)) < 0.04
        labels = [s[0] for s in surfaces("models/caelum/inventory/" + floor_source + ".md3")]
        if module.startswith("w18"):
            source = SRC / f"models/caelum/equipment/support_implements/scepter_t{module[-1]}.obj"
            labels = [Path(surface.shader).stem for surface in load_obj(source)]
        grip = grip_center(after, labels, center, axes)
        if module == "w1_1":
            precious = [s for s, label in zip(after, labels) if label == "gem"]
            assert (
                precious
                and min(((s.positions[0] - center) @ axes)[:, 2].min() for s in precious)
                > 0.5 * length
            )
            dagger_reach = positions(read_model(read(dagger)))[0, :, 2].max() - HAND[2]
            assert abs(aligned[:, 2].max() - dagger_reach) < 0.04
        max_error = 0.0
        least_pointing_dot = 1.0
        for folder, count in (("players", 33), ("actions", 60)):
            path = f"models/caelum/{folder}/gear/{module}.md3"
            original, fitted = read_model(previous.read(path)), read_model(read(path))
            hands = positions(read_model(read(f"models/caelum/{folder}/b0_hands.md3")))
            same_surfaces(original, fitted)
            old_frames, frames = positions(original), positions(fitted)
            assert len(frames) == count, (path, len(frames))
            # Recover each frame's rigid motion from the released original.
            # Test every new vertex against that transform, including the length
            # above and below the hand while running, sitting or attacking.
            sample = np.linspace(0, len(rest) - 1, min(128, len(rest)), dtype=int)
            p = old_rest[sample]
            q0 = p - p.mean(0)
            for original_frame, frame, hands_frame in zip(old_frames, frames, hands):
                q = original_frame[sample]
                u, _, vt = np.linalg.svd(q0.T @ (q - q.mean(0)))
                rotation = u @ vt
                assert np.linalg.det(rotation) > 0.99
                predicted = (rest - p.mean(0)) @ rotation + q.mean(0)
                max_error = max(max_error, np.linalg.norm(predicted - frame, axis=1).max())
                if module == "w1_1":
                    palm = (center - p.mean(0)) @ rotation + q.mean(0)
                    hull = ConvexHull(hands_frame[right])
                    assert np.max(hull.equations[:, :3] @ palm + hull.equations[:, 3]) < 0
                    pointed = axes[:, 2] @ rotation
                    outward = hands_frame[fingertips].mean(0) - hands_frame[wrist].mean(0)
                    cosine = (outward @ pointed) / np.linalg.norm(outward)
                    assert cosine > 0.7, (folder, cosine)
                    least_pointing_dot = min(least_pointing_dot, cosine)
        assert max_error < 0.06, (module, max_error)
        result["equipment"][module] = {
            "length_cm": round(float(new_bounds[2]), 3),
            "width_depth_cm": list(np.round(new_bounds[:2], 3)),
            "wood_at_hand_width_depth_cm": list(np.round(grip, 3).astype(float)),
            "checked_poses": 93,
            "maximum_vertex_motion_error_cm": round(float(max_error), 4),
        }
        if module == "w1_1":
            result["equipment"][module]["minimum_tip_to_fingertip_direction_cosine"] = round(
                float(least_pointing_dot), 3
            )
            result["equipment"][module]["handle_inside_right_hand_in_all_poses"] = True

        prefix = "models/caelum/inventory/"
        original_floor = read_model(previous.read(prefix + floor_source + ".md3"))
        derived = read_model(read(prefix + "staff_proportions/" + Path(floor_source).name + ".md3"))
        same_surfaces(original_floor, derived)
        old = positions(original_floor)[0]
        now = positions(derived)[0]
        old_diameter, axis = diameter(old)
        new_diameter, _ = diameter(now)
        target = old_diameter
        if module == "w1_1":
            dag = positions(read_model(read(prefix + "bladed_weapons/dagger.md3")))[0]
            target, _ = diameter(dag)
        assert abs(target - new_diameter) < 0.025 and abs(now[:, 2].min()) < 0.01
        # Compare every transverse component in a centered basis, stripping the
        # translation required to place the new lower rim on the actual floor.
        delta = now - now.mean(0)
        offset = old - old.mean(0)
        axial = np.outer(offset @ axis, axis)
        expected = (axial + width * (offset - axial)) * target / old_diameter
        assert abs(delta - expected).max() < 0.02
        result["floor"][module] = {
            "raw_diameter": round(new_diameter, 3),
            "previous_raw_diameter": round(old_diameter, 3),
            "width_factor": width,
        }
    scale_defs = read("caelum/data/ground_staff_proportions.modeldef").decode()
    actor = read("caelum/equipment/CaelumEquipmentPickups.zs").decode()
    actor_scale = float(re.search(r"\bScale (\d+\.\d+);", actor)[1])
    expected = {"CDAG": 33, "CSTF": 33, "CUST": 153, "S479": 66}
    floor_frames = {}
    for line in scale_defs.splitlines():
        m = re.fullmatch(
            r'Model (\w+) \{ Path "([^"]+)" Model 0 "([^"]+)" .*?Scale ([\d.]+) ([\d.]+) ([\d.]+) CorrectPixelStretch FrameIndex (\w+) ([A-Z]) 0 0 \}',
            line,
        )
        assert m and m[4] == m[5] == m[6], line
        cls, folder, mesh, scalar, _, _, sprite, frame = m.groups()
        vertex = positions(read_model(read(folder + "/" + mesh)))[0]
        rendered_span = diameter(vertex)[0] * float(scalar) * actor_scale
        assert abs(rendered_span - expected[sprite] * 56 / 170) < 0.00001
        floor_frames.setdefault(sprite, {})[cls + ":" + frame] = round(rendered_span, 5)
    for sprite, bank in floor_frames.items():
        assert len(bank) == (6 if sprite in {"CSTF", "S479"} else 3), sprite
    assert floor_frames.keys() == expected.keys()
    result["floor_map_units_by_binding"] = floor_frames
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous_release", type=Path)
    parser.add_argument("--game", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with ZipFile(args.previous_release) as original:
        if args.game:
            with ZipFile(args.game) as candidate:
                evidence = check(original, candidate)
        else:
            evidence = check(original)
    data = json.dumps(evidence, indent=2) + "\n"
    if args.output:
        args.output.write_text(data, encoding="utf8", newline="\n")
    else:
        print(data, end="")
