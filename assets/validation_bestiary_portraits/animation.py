"""Map the fitted face through the base, attack and fall keyframes without altering state routing."""

import json
from pathlib import Path
import numpy as np
from rebuild import ROOT
from generate_enemy_attack_motion import read_mesh


def take_group(measurements):
    attacks = json.loads(
        (ROOT / "assets/source/art/enemy_attacks_961/PROVENANCE.json").read_bytes()
    )
    falls = json.loads(
        (ROOT / "assets/source/art/articulated_deaths_921/PROVENANCE.json").read_bytes()
    )
    face_data = json.loads(
        (ROOT / "assets/source/art/bestiary_portraits_980/DESIGN.json").read_bytes()
    )["species"]
    batches = {k: {} for k in ("rest", "strike", "fall")}
    for name, r in measurements.items():
        actor = "CaelumBestiary" + r["catalogue_id"][-3:]
        eyes = np.array([eye["rest_md3"] for eye in r["eyes"]])
        target = eyes.mean(0)
        span = np.linalg.norm(eyes[1] - eyes[0])
        original = r["model"]
        base = read_mesh((ROOT / "src" / original).read_bytes())
        texture = (
            "portrait.png"
            if name == "pombero"
            else Path(face_data[name]["base_texture"]).name
        )
        relevant = [
            i
            for i, s in enumerate(base)
            if s[1].split(b"\0")[0].decode().endswith("/" + texture)
        ]
        if not relevant:
            raise ValueError(f"No facial pigment on {name}")
        basecoords = np.concatenate([base[i][4][0] for i in relevant])
        chosen = np.argsort(np.linalg.norm(basecoords - target, axis=1))[
            : min(90, len(basecoords))
        ]
        nearest = basecoords[chosen]
        pivot = nearest.mean(0)
        for stage, asset, frame in (
            ("rest", original, 0),
            ("strike", attacks[actor]["model"], 5),
            (
                "fall",
                falls[actor]["model"] if actor in falls else original,
                2 if actor in falls else 14,
            ),
        ):
            path = asset.removeprefix("src/")
            surfaces = (
                base
                if path == original
                else read_mesh((ROOT / "src" / path).read_bytes())
            )
            for i in relevant:
                if (
                    surfaces[i][1] != base[i][1]
                    or surfaces[i][2] != base[i][2]
                    or not np.array_equal(surfaces[i][3], base[i][3])
                ):
                    raise ValueError(
                        f"Facial topology or source shader changed on {name} {stage}"
                    )
            moved = np.concatenate([surfaces[i][4][frame] for i in relevant])[chosen]
            next_pivot = moved.mean(0)
            u, _, vt = np.linalg.svd((nearest - pivot).T @ (moved - next_pivot))
            rot = u @ vt
            if np.linalg.det(rot) < 0:
                u[:, -1] *= -1
                rot = u @ vt
            normal = np.array([1.0, 0.0, 0.0]) @ rot
            anchor = (target - pivot) @ rot + next_pivot
            batches[stage][name] = dict(
                model=path,
                frame=frame,
                camera_anchor=anchor.tolist(),
                normal=normal.tolist(),
                distance=max(15, span * 3.1),
                eye_radius_md3=1,
            )
    return batches
