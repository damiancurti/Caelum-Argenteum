"""Publish the offline gallery from one successful private run."""

from pathlib import Path
import argparse
import os
import re
import shutil
from pack import roles, OUT, HERE
from PIL import Image, ImageChops

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("session", type=Path)
cli.add_argument("--destination", type=Path, default=OUT / "Ensayo")
args = cli.parse_args()
target = args.destination.resolve()
log = (args.session / "engine.log").read_text("utf8", errors="replace")
if len(re.findall("Captured role", log)) != 54 or "CA1182 RENDER 5" not in log:
    raise RuntimeError("Incomplete engine run")
angles = {
    "Caella": ["Rostro", "Perfil", "Frente", "Costado", "Espalda"],
    "Domingo": ["Guardia", "Agarre", "Frente"],
}
live = {
    "Caella": ["face", "profile", "fit", "fit-side", "fit-back"],
    "Domingo": ["guard", "guard-side", "guard-hand", "guard-run"],
}
for index, role in enumerate(roles):
    folder = target / role
    folder.mkdir(parents=True, exist_ok=True)
    for action, length in [("Walk", 8), ("Melee", 14)]:
        for i in range(length):
            source = OUT / role / (action + str(i) + ".jpg")
            with Image.open(source) as im:
                im.verify()
            shutil.copyfile(source, folder / source.name)
    for name in [role + ".png", "Ataque.png", role + ".blend"]:
        shutil.copyfile(OUT / role / name, folder / name)
    for name in angles.get(role, []):
        shutil.copyfile(OUT / role / (name + ".png"), folder / (name + ".png"))
    for name in live.get(role, []):
        shutil.copyfile(args.session / (name + ".png"), folder / (name + ".png"))
    for clip, end in [(1, 4), (3, 8), (6, 48)]:

        def pose(t):
            with Image.open(args.session / f"role{index}-clip{clip}-{t}.png") as image:
                w, h = image.size
                return image.convert("RGB").crop((w // 5, h // 8, w * 4 // 5, h * 7 // 8))

        if not ImageChops.difference(pose(0), pose(end)).getbbox():
            raise ValueError(f"No motion in {role} clip {clip}")
    shutil.copyfile(args.session / f"role{index}-clip0-0.png", folder / "GZDoom.png")
    print(role, "OK")
launcher = os.path.relpath(HERE / "terminal.py", target)
(target / "Ensayo.cmd").write_text(
    f'@echo off\npython -B "%~dp0{launcher}"\nif errorlevel 1 pause\n', encoding="ascii"
)
shutil.copyfile(HERE / "viewer.html", target / "index.html")
print(target)
