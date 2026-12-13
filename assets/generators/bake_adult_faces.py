"""Project approved and additional adult portraits onto the native animated heads."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

from PIL import Image

from character_mesh_frames import ROOT, encode, read_model
from generate_player_families import FACE_PROFILES
from refine_model_materials import SRC, MODELS, OUTPUT, png

sys.path.insert(0, str(ROOT / "assets/validation_held_grips"))
from human_skin import face_texture, project, exposed_skin

OUT = MODELS / "portraits"


def bake(args):
    form, face = args
    stem = f"head{form}_{face}"
    base = MODELS / "players"
    for tone in range(3):
        path = base / f"{stem}_{tone}.png"
        with Image.open(OUTPUT / path.relative_to(SRC)) as skin:
            (OUT / "players" / path.name).write_bytes(png(face_texture(skin.convert("RGBA"), form, face)))
    neutral = read_model((base / (stem + ".md3")).read_bytes())
    for bank in ("players", "actions"):
        for cut in ("", "open", "tuck"):
            path = MODELS / bank / cut / (stem + ".md3")
            projected = project(read_model(path.read_bytes()), neutral, form, face)
            (OUT / bank / cut / path.name).write_bytes(encode(stem, projected))
    return stem


if __name__ == "__main__":
    for bank in ("players","actions"):
        for cut in ("", "open", "tuck"):
            (OUT / bank / cut).mkdir(exist_ok=True, parents=True)
    for tone in range(3):
        path = MODELS / "players" / f"hskin{tone}.png"
        with Image.open(path) as image:
            (OUT / "players" / path.name).write_bytes(png(exposed_skin(image)))
    with ProcessPoolExecutor(max_workers=3) as pool:
        for name in pool.map(bake, [(form, face) for form in range(2)
                                   for face in range(len(FACE_PROFILES["proportions"]))]):
            print(name, flush=True)
