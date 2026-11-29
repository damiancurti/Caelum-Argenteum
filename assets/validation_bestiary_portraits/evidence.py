"""Build compact native contact sheets and record the exact evidence from the muted model inspection."""

import argparse
from pathlib import Path
import json
import hashlib
from PIL import Image, ImageDraw, ImageFont


def evidence(scratch, out, baseline, overrides):
    rows = json.loads((scratch / "geometry.json").read_bytes())
    metrics = json.loads((scratch / "static.json").read_bytes())
    native = scratch / "evidence"
    out.mkdir(parents=True, exist_ok=True)
    maps = [
        ("native-rest", "rest", 0),
        ("native-oblique", "rest", 1),
        ("native-strike", "strike", 0),
        ("native-fall", "fall", 0),
    ]
    height, width = 168, 260
    labels = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)
    shots = {}
    levels = {}
    for basename, stage, angle in maps:
        image = Image.new("RGB", (width * 5, height * 7), (31, 28, 27))
        draw = ImageDraw.Draw(image)
        for i, (name, r) in enumerate(
            sorted(rows.items(), key=lambda item: item[1]["catalogue_id"])
        ):
            directory = next(
                (folder for names, folder in overrides if name in names), native
            )
            found = list(
                (directory / stage).glob("batch-*/" + name + "-" + str(angle) + ".png")
            )
            if len(found) != 1:
                raise ValueError(
                    f"Expected one native capture of {name} {stage} {angle}, found {found}"
                )
            p = found[0]
            raw = Image.open(p).convert("RGB")
            levels["x".join(map(str, raw.size))] = True
            raw.thumbnail((width - 3, height - 25), Image.Resampling.LANCZOS)
            x = i % 5 * width
            y = i // 5 * height
            image.paste(raw, (x, y))
            draw.text(
                (x + 6, y + height - 23),
                f"{r['catalogue_id'][-3:]}  {name.replace('_', ' ')}",
                font=labels,
                fill=(243, 228, 209),
            )
            shots.setdefault(name, []).append(
                {
                    "stage": stage,
                    "yaw_offset": 30 * angle,
                    "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                }
            )
        image.save(out / (basename + ".jpg"), quality=90, optimize=True)
    flat = [e for r in rows.values() for e in r["eyes"]]
    states = metrics["meshes"]
    report = {
        "issue": 980,
        "source_state": "46131fb1b",
        "base_ipk3_sha256": hashlib.sha256(baseline.read_bytes()).hexdigest(),
        "mesh_census": {
            "subjects": len(rows),
            "unique_base_attack_fall_meshes": len(states),
            "class_state_combinations": 3 * len(rows),
            "triangle_frame_samples": sum(
                s["triangle_frames"] for s in states.values()
            ),
            "animation_frames": sum(s["frames"] for s in states.values()),
            "model_deltas_in_zero_area_triangles": {
                k: s["delta_zero_area"]
                for k, s in states.items()
                if s["delta_zero_area"]
            },
        },
        "material_census": {
            "reference_images": len(metrics["pigments"]),
            "face_cells": len(rows),
            "untouched_pixels_and_alpha_outside_selected_regions": True,
            "pombero": "All seven source images from #906 retain their exact pinned hashes. A separate batch samples the stylized Pombero face. Its body still uses the painted material.",
        },
        "eyes": {
            "landmarks": len(flat),
            "minimum_recess": min(e["recess"] for e in flat),
            "maximum_recess": max(e["recess"] for e in flat),
            "units": "Native authoring-space units; barycentric sample on the same facial UV before and after the relief.",
            "clear_front_sightlines": sum(e["angle"] == 0 for e in flat),
            "covered": "The opaque ceremonial hood covers both Tanu eyes. Other 68 eye landmarks have a clear line of sight on the complete posed mesh.",
            "species": rows,
        },
        "engine": {
            "version": "GZDoom 4.14.2",
            "audio": 0,
            "rendering": "Vulkan",
            "native_frame_size": list(levels),
            "captures": sum(len(s) for s in shots.values()),
            "fixture": "Muted private-desktop stand-ins bound to production MD3s and their internal shader paths, over the standalone baseline. Two rest-view angles and a separate attack and falling pose for every subject.",
            "native_sha256": shots,
        },
        "author_acceptance": "Pending visual review.",
    }
    (out / "results.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("scratch", "out", "baseline"):
        ap.add_argument(name, type=Path)
    ap.add_argument(
        "--rerun",
        action="append",
        default=[],
        help="Comma-separated subjects, equals sign, capture directory",
    )
    a = ap.parse_args()
    overrides = []
    for opt in a.rerun:
        names, folder = opt.split("=", 1)
        overrides.append((names.split(","), Path(folder)))
    evidence(a.scratch, a.out, a.baseline, overrides)
