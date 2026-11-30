"""Recheck the geometry and native capture stamps and publish the compact #988 evidence."""

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
from zipfile import ZipFile
from PIL import Image

from anatomy import ears, feet
from geometry import audit
from native import inspect, sheets
from water import inspect as inspect_water


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def build(package, gallery_dir, water_dir, destination):
    destination.mkdir(exist_ok=True, parents=True)
    subjects = list(range(1, 13))
    captures = inspect(gallery_dir, subjects)
    sheets(gallery_dir, subjects)
    inspect_water(water_dir)
    with ZipFile(package) as game, ZipFile(gallery_dir / "faunario.pk3") as gallery:
        geometry = audit(game, gallery)
        ear_report = ears(game)
        foot_report = feet(game)
    with Image.open(gallery_dir / "s01-closed-profile.png") as frame:
        resolution = list(frame.size)
    log = (gallery_dir / "engine.log").read_text(errors="replace")
    gpu = re.search(r"(?m)^Vulkan device: (.+)$", log)[1].strip()
    raw_plates = (
        "jaws-01-06.jpg",
        "jaws-07-12.jpg",
        "ears-and-limbs.jpg",
        "caiman-feet.jpg",
        "caiman-water.jpg",
    )
    for name in raw_plates:
        shutil.copyfile(
            (water_dir if name == "caiman-water.jpg" else gallery_dir) / name,
            destination / name,
        )
    result = dict(
        issue=988,
        version="5.18.47",
        game_sha256=sha(package),
        engine="GZDoom 4.14.2",
        renderer="Vulkan",
        device=gpu,
        resolution=resolution,
        audio="-nosound, master 0",
        gallery=dict(
            map="FAUNARIO",
            sha256=sha(gallery_dir / "faunario.pk3"),
            subjects=12,
            stamped_native_captures=captures,
            returns_to_animation=12,
            native_method="Selected each real review actor with fauna_ver and fauna_giro. "
            "fauna_boca selected each closed/open state and resumed its timed loop. "
            "The camera checked the actor state and encoded species, pose and view into each screenshot.",
            views="Paired fixed profile and three-quarter for all twelve, additional head, front, body, dorsal and foot views for anatomy.",
        ),
        export_method="Quantized MD3 vertices at actual actor and MODELDEF scale. Compare gaps in the lateral triangle projection across the distal muzzle or beak, before the renderer pixel-aspect transform. Units are scaled model units.",
        subjects=geometry,
        maned_wolf_ears=ear_report,
        caiman_feet=foot_report,
        water=json.loads((water_dir / "water.json").read_text(encoding="utf8")),
        water_method="The naturally placed CaelumWildCaiman on CAAT24 stayed at the same origin in the same swimmable volume. "
        "Held the native Spawn A and C frames at their initial elapsed time. Cameras were above and below the waterline. "
        "The uncropped captures contain the water surface and production HUD.",
        plates={name: sha(destination / name) for name in raw_plates},
    )
    output = destination / "results.json"
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print(output, result["game_sha256"], captures)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("game", "gallery_dir", "water_dir", "destination"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    build(a.game, a.gallery_dir, a.water_dir, a.destination)
