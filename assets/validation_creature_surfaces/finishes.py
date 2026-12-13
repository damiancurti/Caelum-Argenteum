"""Attach a separate Vulkan material to the original MD3 scene in the review room."""

import hashlib
from pathlib import Path
import json
import re
import numpy as np
from character_mesh_frames import read_model
from exhibit import ANIMALS, FRAMING

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1] / "assets/source/art/creature_surfaces_1044"
CREATURES = "caelum/data/native_creatures.modeldef"
SUBJECTS = [
    ("Mandinga", "CaelumMandinga", "MIID", "A", CREATURES, 1),
    ("Zupay", "CaelumZupayColossus", "ZUID", "A", CREATURES, 1),
    *ANIMALS,
]
STYLES = [
    "devil",
    "king",
    "rough",
    "rhea",
    "long",
    "bull",
    "rat",
    "horse",
    "wolf",
    "caiman",
    "bird",
    "short",
    "jaguar",
    "condor",
    "short",
    "short",
    "short",
    "short",
    "short",
    "short",
    "short",
    "short",
    "long",
    "long",
    "pigeon",
    "pigeon",
    "pigeon",
    "pigeon",
    "pigeon",
    "pigeon",
    "wool",
    "wool",
    "cow",
    "pig",
]


def cameras(i):
    if i < 2:
        h = [177, 302.5][i]
        return [
            (0, h * 0.5, h * 1.13, -19, 0),
            (0, h * 0.845, h * 0.306, 0, 0),
            (0, h * 0.829, h * 0.39, -46, 1),
        ]
    x, z, near, bx, bz, far = FRAMING[i - 1]
    zfix = 1 if i == 5 else 1.2
    angle = -72 if i != 13 else -17
    return [
        (bx, bz / zfix, far * 0.73, angle, 9 if i != 13 else 29),
        (x, z / zfix, near * 0.74, -48, 4),
        (bx, bz / zfix, far * 0.72, -34 if i != 13 else -57, 21 if i != 13 else 55),
    ]


def sockets(i, game, names, folder, block):
    """Recover iris bounds from the fixed eye UVs written by animal_eye_socket."""
    if i in (0, 1, 5, 6, 7):
        return ""
    model = re.search(r'Model\s+0\s+"([^"]+)"', block, re.I)[1]
    surfaces = read_model(game.read(names[(folder + "/" + model).lower()]))
    points = np.vstack([s.positions[0] for s in surfaces])
    uv = np.vstack([s.uv for s in surfaces])
    iris = 2 if i in (2, 8, 10, 11, 12, 13) else 5 if i in (3, 4) else 4
    center_u = (iris * 16 + 2 + 12 * 0.48) / 144
    eye = points[(abs(uv[:, 0] - center_u) < 0.00005) & (points[:, 1] > 0)]
    if not len(eye) or "CorrectPixelStretch" not in block:
        raise ValueError("Check eye binding for " + SUBJECTS[i][0])
    xz = eye[:, [0, 2]] / [1.0, 1.2]
    lo = xz.min(0)
    hi = xz.max(0)
    if (lo >= hi).any():
        raise ValueError("Empty iris")
    cx, cz = (lo + hi) / 2
    rx, rz = (hi - lo) / 2
    return f"#define IRIS_SWATCH {iris}.0\n#define IRIS_BOUNDS vec4({cx:.7f},{cz:.7f},{rx:.7f},{rz:.7f})\n"


def material_cases(overlay, game, selection):
    source = (HERE / "surface.fp").read_text(encoding="utf8")
    study = (ART / "study.png").read_bytes()
    if (
        hashlib.sha256(study).hexdigest()
        != json.loads((ART / "STUDY.json").read_bytes())["sha256"]
    ):
        raise ValueError("Unexpected surface reference")
    overlay.writestr("textures/study44.png", study)
    faces = (ART / "faces.png").read_bytes()
    if (
        hashlib.sha256(faces).hexdigest()
        != json.loads((ART / "STUDY.json").read_bytes())["portraits"]["sha256"]
    ):
        raise ValueError("Unexpected portrait reference")
    overlay.writestr("textures/faces44.png", faces)
    defs = []
    blocks = []
    script = []
    cases = []
    names = {n.lower(): n for n in game.namelist()}
    for i in selection or range(len(SUBJECTS)):
        label, cls, sprite, _, binding, scale = SUBJECTS[i]
        text = game.read(names[binding.lower()]).decode("utf8")
        candidates = re.findall(r"(?mi)^Model\s+" + cls + r"\s*\{[^}]+\}", text)
        block = next(
            b
            for b in candidates
            if re.search(r"(?mi)^\s*FrameIndex\s+" + sprite + r"\s+A\s", b)
        )
        folder = re.search(r'Path\s+"([^"]+)"', block, re.I)[1]
        skin = re.search(r'Skin\s+0\s+"([^"]+)"', block, re.I)[1]
        path = (folder + "/" + skin).lower()
        variants = ["filter/game-doom/" + path, path]
        raw = next((game.read(names[p]) for p in variants if p in names), None)
        if raw is None:
            raw = next(
                (HERE.parents[1] / "src" / p).read_bytes()
                for p in variants
                if (HERE.parents[1] / "src" / p).exists()
            )
        alias = "Swatch" + str(i)
        name = "Original" + str(i)
        script.append(
            f"class {name} : Actor {{ Default {{ +NOINTERACTION +NOGRAVITY Scale {scale}; }} States {{ Spawn: {sprite} A -1; Stop; }} }}\n"
        )
        script.append(f"class {alias} : Actor {{}}\n")
        filename = f"sample{i}.png"
        overlay.writestr(folder + "/" + filename, raw)
        blocks.append(
            block.replace(cls, alias, 1).replace('"' + skin + '"', '"' + filename + '"')
        )
        shader = f"shaders/caelum/study{i}.fp"
        plate = "faces44" if i < 2 else "study44"
        defs.append(
            f'material texture "{folder}/{filename}" {{ brightmap "textures/{plate}.png" shader "{shader}" }}'
        )
        bounds = cameras(i)
        height = bounds[0][1] * 2
        config = (
            f"#define TYPE_{STYLES[i].upper()} 1\n#define BODY_HEIGHT {height:.6f}\n"
        )
        overlay.writestr(
            shader, config + sockets(i, game, names, folder, block) + source
        )
        for view, shot in enumerate(bounds):
            for side, model in enumerate([cls, alias]):
                cases.append((f"{i}-{view}-{side}", name, model, shot))
    overlay.writestr("MODELDEF", "\n".join(blocks))
    return "".join(script), cases, "\n".join(defs)
