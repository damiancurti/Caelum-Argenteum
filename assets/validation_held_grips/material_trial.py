"""Build the optional fitting-room material study from the original player and folklore art."""

from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
from character_mesh_frames import read_model, encode
from human_skin import exposed_skin, face_texture, project
from package_model_art import write_member
from refine_model_materials import MODELS, OUTPUT, SRC

PLAYERS = MODELS / "players"
DEFAULT = ROOT / "build/held-material-trial.pk3"


def png(image):
    buffer = BytesIO()
    image.save(buffer, "PNG", compress_level=6)
    return buffer.getvalue()


def packed_skin(name):
    return Image.open(OUTPUT / name.relative_to(SRC)).convert("RGBA")


def build(destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, "w") as archive:
        # Equipment now uses the production finishes in both review modes.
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
