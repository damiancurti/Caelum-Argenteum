"""Check the released fourteen-body armour meshes, action hashes, protection lengths and UVs."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import zlib

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
from character_mesh_frames import read_model
from generate_fitted_armour import ACTION_SOURCE, ART, MODELS, rest_key
from fitted_armour_rig import Body
from fitted_armour_sculpt import Garment


def byte_counts(data):
    zipper = zlib.compressobj(6, zlib.DEFLATED, -15)
    return np.array([len(data), len(zipper.compress(data) + zipper.flush())], dtype="int64")


def check(out, baseline):
    records = json.loads((ART / "MODULES.json").read_bytes())
    torso_gloves_boots = {row["module"]: row for row in records
                          if row["category"] == "armor" and "body_fit_sha256" in row}
    assert len(torso_gloves_boots) == 12
    action_models = json.loads(ACTION_SOURCE.read_bytes())["models"]
    ankles = json.loads((ART / "FITTED_ARMOUR.json").read_bytes())["ankles"]
    vertices, triangles, motion, static_frames = [], [], [], []
    size = np.zeros(2, dtype="int64")
    previous_size = size.copy()
    skin_comparisons = 0
    count = 0
    dimensions = defaultdict(dict)
    seat_clearance = []
    torso_clearance = []
    changed_trousers = {}
    for identity in range(14):
        body = Body(identity)
        palms = []
        for side in (-1, 1):
            palm = body.groups["hands", f"hand{side}"][0][0][16]
            thigh = body.groups["trousers", f"thigh{side}"][0][0]
            upper = (thigh[0, :, 2] > 79 * body.scale) & (thigh[0, :, 2] < 90 * body.scale)
            separation = palm.min(0)[[0, 2]] - thigh[16, upper].max(0)[[0, 2]]
            assert all(separation > 0), (identity, side, separation)
            seat_clearance.append(separation.tolist())
            palms.append(float(palm[:, 0].min()))
        if baseline:
            path = Path(f"players/b{identity}_trousers.md3")
            prior = np.concatenate([s.positions for s in read_model((baseline/path).read_bytes())], axis=1)
            current = np.concatenate([s.positions for s in read_model((MODELS/path).read_bytes())], axis=1)
            assert np.array_equal(prior[0], current[0])
            changed_trousers[str(identity)] = int(np.count_nonzero(np.any(prior != current, axis=(0, 2))))
        torso = read_model((MODELS / "players" / f"b{identity}_shirt.md3").read_bytes())
        neutral = np.concatenate([s.positions[0] for s in torso])
        assert neutral[:, 2].max() > 100
        names = [(Path("gear") / rest_key(key, identity), key) for key in torso_gloves_boots]
        names.append((Path(f"b{identity}_ankles"), "ankles"))
        for rel, key in names:
            gear = key != "ankles"
            if gear and identity == 0:
                row = torso_gloves_boots[key]
                assert row["sha256"] == row["body_fit_sha256"][0]
                for ext in ["", "_t2", "_t3", "_t2_spec", "_t3_spec"]:
                    skin = Path("players/gear") / (key + ext + ".png")
                    packed = (MODELS / skin).read_bytes()
                    if ext in ("", "_t2", "_t3"):
                        digest = row["base_skin_sha256"] if not ext else row["finish_sha256"][ext[-1]]
                        assert sha256(packed).hexdigest() == digest
                    if baseline:
                        assert (baseline / skin).read_bytes() == packed, skin
                        skin_comparisons += 1
            banks = []
            for bank_index, (bank, frames) in enumerate([("players", 33), ("actions", 60)]):
                relative = rel.with_suffix(".md3")
                data = (MODELS / bank / relative).read_bytes()
                size += byte_counts(data)
                digest = sha256(data).hexdigest()
                if gear:
                    field = ["body_fit_sha256", "action_body_fit_sha256"][bank_index]
                    assert torso_gloves_boots[key][field][identity] == digest
                    if baseline and identity == 0:
                        previous_size += byte_counts((baseline / bank / relative).read_bytes())
                else:
                    assert digest == ankles[str(identity)][bank_index]
                if bank == "actions":
                    assert action_models[relative.as_posix()] == digest
                surfaces = read_model(data)
                assert len(surfaces) == 1
                mesh, = surfaces
                assert len(mesh.positions) == frames
                assert mesh.faces.min() >= 0 and mesh.faces.max() < len(mesh.uv)
                assert np.min(mesh.uv) >= 0 and np.max(mesh.uv) <= 1
                assert mesh.shader == (f"models/caelum/players/gear/{key}.png"
                                       if gear else "models/caelum/players/hskin0.png")
                travel = np.linalg.norm(mesh.positions - mesh.positions[:1], axis=2)
                motion.append(float(np.max(travel)))
                if gear:
                    assert np.max(travel) > .5, (identity, key, bank)
                elif np.max(travel) < .1:
                    static_frames.append([identity, key, bank])
                vertices.append(len(mesh.uv))
                triangles.append(len(mesh.faces))
                count += 1
                banks.append(mesh)
            assert np.array_equal(banks[0].faces, banks[1].faces)
            assert np.array_equal(banks[0].uv, banks[1].uv)
            if key.startswith("a1_"):
                kind = int(key[-1])
                garment = Garment(body, kind)
                if kind == 0:
                    garment.robe()
                else:
                    garment.body_armour()
                index = np.concatenate([np.full(len(part.points), part.driver == "torso")
                                        for part in garment.parts])
                # Sleeves naturally reach the wrist; the actual breastplate and
                # belt must stay on the trunk while the hands stretch forward.
                front = float(banks[0].positions[16, index, 0].max())
                clearance = min(palms) - front
                assert clearance > 0, (identity, key, clearance)
                torso_clearance.append(clearance)
            rest = banks[0].positions[0]
            dimensions[identity][key] = np.round(
                [rest[:, 2].min(), rest[:, 2].max(), np.ptp(rest[:, 0]), np.ptp(rest[:, 1])], 3).tolist()
        d = dimensions[identity]
        assert d["a1_0"][0] < d["a1_2"][0] < d["a1_1"][0], identity
        assert d["a1_3"][3] > d["a1_2"][3] > d["a1_1"][3]
        for slot in (2, 3):
            name = f"a{slot}_"
            assert d[name+"0"][1] < d[name+"1"][1] < d[name+"2"][1] == d[name+"3"][1]
            assert d[name+"3"][2] > d[name+"2"][2] and d[name+"3"][3] > d[name+"2"][3]
        assert d["ankles"][0] < d["a3_0"][1] < d["a3_1"][1] < d["ankles"][1]
    report = {
        "issue": 998,
        "evidence": "Static inspection of shipped MD3 frames; native renderer evidence is separate.",
        "identities": len(dimensions), "banks": {"players": 33, "actions": 60},
        "files": count, "equipped_models": 336, "independent_ankles": 28,
        "render_surfaces_per_model": 1, "vertices_range": [min(vertices), max(vertices)],
        "triangles_range": [min(triangles), max(triangles)],
        "raw_and_deflate6_bytes": size.tolist(),
        "motion_min_and_max_over_files": [round(min(motion), 3), round(max(motion), 3)],
        "static_worn_ankle_banks": static_frames,
        "seated_upper_thigh_to_palm_min_gap_x_z": np.round(np.min(seat_clearance, axis=0), 3).tolist(),
        "seated_chest_or_belt_to_palm_min_gap_x": round(min(torso_clearance), 3),
        "rest_bounds_fields": ["lowest_z", "highest_z", "front_to_back", "side_to_side"],
        "rest_bounds_by_identity": dimensions
    }
    if baseline:
        report["previous_12_generic_items_in_both_banks_raw_and_deflate6"] = previous_size.tolist()
        report["embedded_size_increase_raw_and_deflate6"] = (size - previous_size).tolist()
        report["diffuse_and_specular_images_identical_to_baseline"] = skin_comparisons
        report["changed_trouser_vertices_by_identity_of_426"] = changed_trousers
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(count, "mesh files checked;", size.tolist(), "raw and compressed bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--baseline-models", type=Path, help="Earlier release's src/models/caelum tree")
    args = parser.parse_args()
    check(args.out, args.baseline_models)
