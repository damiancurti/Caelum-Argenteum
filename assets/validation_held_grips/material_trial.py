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
from character_mesh_frames import read_model, encode
from human_skin import exposed_skin, face_texture, project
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


def build(destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, "w") as archive:
        equipment(archive)
        for tone in range(3):
            path = PLAYERS / f"hskin{tone}.png"
            with Image.open(path) as original:
                write_member(
                    archive,
                    path.relative_to(SRC).as_posix(),
                    png(exposed_skin(original)),
                )
        for form in (0, 1):
            for variant in range(4):
                head = f"head{form}_{variant}"
                for tone in range(3):
                    path = PLAYERS / f"{head}_{tone}.png"
                    skin = face_texture(packed_skin(path), form, variant)
                    write_member(archive, path.relative_to(SRC).as_posix(), png(skin))
                neutral = read_model((PLAYERS / (head + ".md3")).read_bytes())
                for bank in ("players", "actions"):
                    for cut in ("", "open", "tuck"):
                        path = MODELS / bank / cut / (head + ".md3")
                        mesh = read_model(path.read_bytes())
                        result = project(mesh, neutral, form, variant)
                        write_member(
                            archive,
                            path.relative_to(SRC).as_posix(),
                            encode(head, result),
                        )
    print(destination)


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT)
