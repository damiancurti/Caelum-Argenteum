"""Build the optional fitting-room material study from the original player and folklore art."""

from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
from character_mesh_frames import Surface, read_model, encode
from generate_enemy_textiles import bounds
from package_model_art import write_member
from refine_model_materials import (
    ART,
    MODELS,
    OUTPUT,
    SRC,
    cell_boxes,
    gear_cells,
    role,
    surface_sample,
)

STUDY = ART / "held_grips_1022/human-face-study.png"
PLAYERS = MODELS / "players"
DEFAULT = ROOT / "build/held-material-trial.pk3"


def png(image):
    buffer = BytesIO()
    image.save(buffer, "PNG", compress_level=6)
    return buffer.getvalue()


def packed_skin(name):
    return Image.open(OUTPUT / name.relative_to(SRC)).convert("RGBA")


@lru_cache(maxsize=4)
def swatch(kind):
    if kind in ("leather", "weave"):
        design = json.loads((ART / "pombero_455/DESIGN.json").read_bytes())
        with Image.open(MODELS / "folklore/pombero461/materials.png") as original:
            box = bounds(
                design, "leather" if kind == "leather" else "linen", original.size
            )
            return original.crop(box).convert("L")
    return surface_sample(kind)


def equipment(archive):
    for row in json.loads((ART / "worn_equipment_904/MODULES.json").read_bytes()):
        if row["category"] not in ("armor", "weapon"):
            continue
        base = PLAYERS / "gear" / (row["module"] + ".png")
        for path in [base, *sorted(base.parent.glob(base.stem + "_t[23].png"))]:
            image = packed_skin(path)
            cells = (
                cell_boxes(*image.size) if image.size == (384, 192) else gear_cells(row)
            )
            changed = False
            for name, box in cells:
                kind = role(name)
                if kind not in ("leather", "weave", "chased", "wood"):
                    continue
                tile = np.asarray(image.crop(box)).copy()
                width, height = tile.shape[1], tile.shape[0]
                layer = swatch(kind).resize((width, height), Image.Resampling.LANCZOS)
                tone = np.asarray(layer, dtype=float)
                contrast = max(1, np.percentile(tone, 92) - np.percentile(tone, 8))
                grain = np.clip((tone - np.median(tone)) / contrast, -0.85, 0.85)
                rgb = tile[:, :, :3].astype(float)
                value = rgb.mean(axis=2, keepdims=True)
                amplitude = {"chased": 105, "wood": 84, "leather": 82, "weave": 75}[
                    kind
                ]
                rgb += amplitude * grain[:, :, None] * (0.45 + value / 255)
                if kind == "chased":
                    rgb += (value - 96) * 0.16 + np.array([-3, 0, 3])
                tile[:, :, :3] = np.clip(np.rint(rgb), 0, 255)
                image.paste(Image.fromarray(tile), box)
                changed = True
            if changed:
                write_member(archive, path.relative_to(SRC).as_posix(), png(image))


def face_texture(form, tone):
    base = packed_skin(PLAYERS / f"head{form}_0_{tone}.png")
    with Image.open(STUDY) as sheet:
        half = sheet.width // 2
        portrait = sheet.crop((half * form, 0, half * (form + 1), sheet.height))
    size = 512
    colors = np.array(
        portrait.convert("RGB").resize((size, size), Image.Resampling.LANCZOS),
        dtype=float,
    )
    tint = np.asarray(base.crop((0, 0, 48, 48))).mean(axis=(0, 1))[:3]
    cheek = colors[260:273, 104:122].mean(axis=(0, 1))
    colors *= (tint * 1.24 / cheek).clip(0.45, 1.9)
    # Blend the facial plate into the original skin at the temples, hairline and jaw.
    y, x = np.mgrid[0:size, 0:size] / (size - 1)
    edges = np.minimum.reduce(
        [x / 0.16, (1 - x) / 0.16, (y - 0.15) / 0.12, (0.91 - y) / 0.075]
    )
    blend = np.clip(edges, 0, 1)[:, :, None]
    colors = colors * blend + tint * (1 - blend)
    atlas = Image.new("RGBA", (size * 2, size))
    atlas.paste(base.resize((size, size), Image.Resampling.BILINEAR))
    atlas.paste(Image.fromarray(np.uint8(np.clip(colors, 0, 255))), (size, 0))
    return png(atlas)


def project(mesh, neutral, form):
    result = []
    scale = max(s.positions[0, :, 2].max() for s in neutral) / 170.1
    for surface, registration in zip(mesh, neutral, strict=True):
        xyz = registration.positions[0] / scale
        centers = xyz[surface.faces].mean(axis=1)
        front = (centers[:, 0] > 2.3) & (centers[:, 2] > 144.5)
        for mapped in (False, True):
            faces = surface.faces[front == mapped]
            if not len(faces):
                continue
            ids, triangles = np.unique(faces, return_inverse=True)
            uv = surface.uv[ids].copy()
            if mapped:
                y, z = xyz[ids, 1], xyz[ids, 2]
                # Match the painted pupils, nostrils and lip line to the sculpt at rest.
                center, eye_dx = (0.526, 0.218) if form == 0 else (0.507, 0.211)
                uv[:, 0] = 0.5 + 0.5 * np.clip(
                    center + y * eye_dx / (4.6 if form == 0 else 4.3), 0.008, 0.992
                )
                uv[:, 1] = np.interp(
                    z,
                    [144.5, 149.95, 152.8, 157.85 + form * 0.3, 165, 170.1],
                    [
                        0.87,
                        0.699 if form == 0 else 0.708,
                        0.616,
                        0.445 if form == 0 else 0.462,
                        0.245,
                        0.12,
                    ],
                )
            else:
                uv[:, 0] *= 0.5
            result.append(
                Surface(
                    surface.positions[:, ids],
                    triangles.reshape(-1, 3),
                    uv,
                    surface.shader,
                )
            )
    return result


def build(destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, "w") as archive:
        equipment(archive)
        for form in (0, 1):
            head = f"head{form}_0"
            for tone in (0, 1, 2):
                write_member(
                    archive,
                    f"models/caelum/players/{head}_{tone}.png",
                    face_texture(form, tone),
                )
            neutral = read_model((PLAYERS / (head + ".md3")).read_bytes())
            for bank in ("players", "actions"):
                for cut in ("", "open", "tuck"):
                    path = MODELS / bank / cut / (head + ".md3")
                    mesh = read_model(path.read_bytes())
                    result = project(mesh, neutral, form)
                    write_member(
                        archive, path.relative_to(SRC).as_posix(), encode(head, result)
                    )
    print(destination)


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT)
