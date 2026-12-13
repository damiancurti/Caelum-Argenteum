"""Overlay #1046 on native idle models. Only garment texture coordinates change."""

from pathlib import Path
import hashlib
import json
import re
import struct
from zipfile import ZipFile

import numpy as np
from character_mesh_frames import read_model
from finishes import ART as PORTRAITS

HERE = Path(__file__).resolve().parent
ART = HERE.parent / "source/art/character_clothing_1046"
ROOT = "models/caelum/"
FAMILIES = ["Humano", "Caelith", "Duende", "Lobo", "Oso", "Puma", "Jaguar"]
RESIDENTS = {
    "palomo": "Palomo",
    "caella": "Caella",
    "argento": "Argento",
    "rulo": "Rulo",
    "ronnie": "Ronnie",
    "prisonerfederal": "Prisionero federal",
    "prisonerunitario": "Prisionero unitario",
    "prisonerbestia": "Prisionero bestia",
    "prisonertarot": "Prisionero del tarot",
}
TROOPS = {
    "uniform0": "Guardia I",
    "uniform1": "Guardia II",
    "uniform2": "Guardia III",
    "uniform3": "Guardia IV",
    "subcaptain0": "Subcapitán",
    "bandit0": "Bandido",
}
SUBJECTS = [
    "Mandinga",
    "Zupay",
    *(family + " · " + sex for family in FAMILIES for sex in ["Masculino", "Femenino"]),
    *RESIDENTS.values(),
    *TROOPS.values(),
]


def skin(game, path):
    filtered = "filter/game-doom/" + path
    return game.read(filtered if filtered in game.NameToInfo else path)


def cloth_mesh(raw, rows, height, split=False):
    """Keep every pose and packed normal intact. Separate #1044 on the two demons."""
    prepared = bytearray(raw)
    top = struct.unpack_from("<I", raw, 100)[0]
    body = bytearray(raw)
    base = bytearray(raw)
    changes = 0
    for part in read_model(raw):
        triangles, st, end = struct.unpack_from("<I4xI4xI", raw, top + 88)
        uv = part.uv
        cell = np.floor(uv * [8, rows]).astype(int)
        material = cell[:, 0] + 8 * cell[:, 1]
        cloth = (material >= 10) & (material <= 16)
        face_mask = cloth[part.faces]
        if (face_mask.min(1) != face_mask.max(1)).any():
            raise ValueError("Cross-material triangle")
        if split:
            # Replace only the face list and count. MD3 offsets stay relative to the surface.
            for output, keep in (
                (body, ~face_mask[:, 0]),
                (base, face_mask[:, 0]),
                (prepared, face_mask[:, 0]),
            ):
                faces = part.faces[keep].astype("<i4")
                struct.pack_into("<I", output, top + 84, len(faces))
                start = top + triangles
                output[start : start + faces.nbytes] = faces.tobytes()
        # Align the grain on adjoining front and back panels. A small depth
        # contribution gives the side seams and underside of the hem some area.
        x, y, z = part.positions[0].T / height
        u = 0.5 + y + 0.36 * x
        v = 0.04 + 0.91 * z + 0.17 * x
        if np.any((v[cloth] < 0) | (v[cloth] > 1) | (u[cloth] < 0) | (u[cloth] > 1)):
            raise ValueError("Garment outside rest bounds")
        uv[cloth, 0] = (cell[cloth, 0] + 0.035 + 0.93 * u[cloth]) / 8
        uv[cloth, 1] = (cell[cloth, 1] + 0.04 + 0.92 * v[cloth]) / rows
        prepared[top + st : top + st + uv.nbytes] = uv.astype("<f4").tobytes()
        changes += int(cloth.sum())
        top += end
    if not changes:
        raise ValueError("Garment selection is empty")
    return bytes(prepared), bytes(base), bytes(body)


def subject(i, game):
    """Read the installed body parts and the active painted skin layer."""
    if 2 <= i < 16:
        identity = i - 2
        clothing = [
            (f"players/b{identity}_{slot}.md3", f"players/b{identity}.png")
            for slot in ("shirt", "trousers", "belt", "boots", "gloves")
        ]
        heads = "portraits/players" if identity < 2 else "players"
        head = f"{heads}/head{identity}_0"
        style = (
            f"players/hair{identity}_0" if identity < 6 else f"players/mane{identity}_1"
        )
        tint = style + "_0.png" if identity < 6 else head + "_0.png"
        extra = [(head + ".md3", head + "_0.png"), (style + ".md3", tint)]
        return clothing, extra, 1.0
    if i < 2:
        folder = "creatures/mandinga" if i == 0 else "creatures/zupay"
        model = "miida" if i == 0 else "zuida"
        return [(folder + "/" + model + ".md3", folder + "/" + model + ".png")], [], 1.0
    if i < 16 + len(RESIDENTS):
        folder, definition = "residents", "resident_models"
        model = list(RESIDENTS)[i - 16]
    else:
        folder, definition = "troops", "port_troops"
        model = list(TROOPS)[i - 16 - len(RESIDENTS)] + "_blade"
    text = game.read("caelum/data/" + definition + ".modeldef").decode("utf8")
    binding = next(
        b
        for b in re.findall(r"(?mi)^Model\s+\w+\s*\{[^}]+\}", text)
        if f'Model 0 "{model}.md3"' in b
    )
    scale = float(re.search(r"Scale\s+([\d.]+)", binding)[1])
    tex = re.search(r'Skin\s+0\s+"([^"]+)"', binding)[1]
    return [(folder + "/" + model + ".md3", folder + "/" + tex)], [], scale


def height_of(raw):
    return max(float(s.positions[0, :, 2].max()) for s in read_model(raw))


def clothing_cases(overlay, game, selection, expressions=False):
    manifest = json.loads((ART / "STUDY.json").read_bytes())
    study = (ART / manifest["file"]).read_bytes()
    if hashlib.sha256(study).hexdigest() != manifest["sha256"]:
        raise ValueError("Unexpected textile source")
    overlay.writestr("textures/weave46.png", study)
    overlay.writestr("textures/faces44.png", (PORTRAITS / "faces.png").read_bytes())
    fp = (HERE / "weave.fp").read_text(encoding="utf8")
    stages = []
    scripts = []
    models = []
    defs = []
    if expressions:
        import expression

        expression.install(overlay)
        selection = selection or [0, 1]
        if not set(selection) <= {0, 1}:
            raise ValueError("Select Mandinga (0) or Zupay (1)")
    with ZipFile(Path(game.filename).with_name("caelum_appearance.pk3")) as appearance:
        for i in selection or range(len(SUBJECTS)):
            clothes, extra, scale = subject(i, game)
            contents = [game.read(ROOT + mesh) for mesh, _ in clothes]
            heads = [
                (appearance.read(ROOT + mesh), skin(appearance, ROOT + tex))
                for mesh, tex in extra
            ]
            height = max(height_of(raw) for raw in contents + [p[0] for p in heads])
            h = height * scale / 1.2
            folder = f"models/caelum/fitting46/c{i}"
            rows = 8 if i >= 16 + len(RESIDENTS) else 4
            shader = f"shaders/caelum/weave{i}.fp"
            overlay.writestr(folder + "/cloth.png", skin(game, ROOT + clothes[0][1]))
            overlay.writestr(
                folder + "/reference.png", skin(game, ROOT + clothes[0][1])
            )
            profiles = ["WAISTCOAT", "MANTLE"]
            profile = (
                profiles[i]
                if i < 2
                else "UNIFORM"
                if rows == 8
                else "RUSTIC"
                if i >= 21 or i in (6, 7)
                else "SHIRT"
            )
            overlay.writestr(
                shader, f"#define {profile} 1\n#define ROWS {rows}.0\n" + fp
            )
            defs.append(
                f'material texture "{folder}/cloth.png" {{ brightmap "textures/weave46.png" shader "{shader}" }}'
            )
            if i < 2:
                # Both columns use the identical prior face study. The garment has its own skin.
                head_shader = f"shaders/caelum/portrait46_{i}.fp"
                portrait_type = "DEVIL" if i == 0 else "KING"
                overlay.writestr(
                    head_shader,
                    f"#define TYPE_{portrait_type} 1\n#define BODY_HEIGHT {h:.6f}\n"
                    + (HERE / "surface.fp").read_text(encoding="utf8"),
                )
                defs.append(
                    f'material texture "{folder}/head0.png" {{ brightmap "textures/faces44.png" shader "{head_shader}" }}'
                )
            for j, raw in enumerate(contents):
                new, old, other = cloth_mesh(raw, rows, height, i < 2)
                overlay.writestr(folder + f"/ref{j}.md3", old)
                overlay.writestr(folder + f"/test{j}.md3", new)
                if i < 2:
                    heads.append((other, skin(game, ROOT + clothes[0][1])))
            for j, (mesh, tex) in enumerate(heads):
                overlay.writestr(folder + f"/head{j}.md3", mesh)
                overlay.writestr(folder + f"/head{j}.png", tex)
            if expressions:
                expression.detail(overlay, defs, folder, *heads[0], i, h)
            aliases = []
            for side, stem in enumerate(["ref", "test"]):
                alias = f"Clothes46_{i}_{side}"
                aliases.append(alias)
                scripts.append(
                    f"class {alias} : Actor {{ Default {{ +NOGRAVITY +NOINTERACTION }} States {{ Spawn: P000 A -1; Stop; }} }}"
                )
                lines = [
                    f'Model {alias} {{ Path "{folder}" CorrectPixelStretch DontCullBackFaces Scale {scale} {scale} {scale}'
                ]
                parts = [
                    (stem + str(j), "cloth" if side else "reference")
                    for j in range(len(contents))
                ]
                parts.extend((f"head{j}", f"head{j}") for j in range(len(heads)))
                if expressions:
                    parts = [("test0", "cloth")]
                    parts.extend(
                        [("stern", "stern"), ("hands", "hands")]
                        if side
                        else [("head0", "head0")]
                    )
                for j, (mesh, tex) in enumerate(parts):
                    lines.append(
                        f' Model {j} "{mesh}.md3" Skin {j} "{tex}.png" FrameIndex P000 A {j} 0'
                    )
                models.append("\n".join(lines) + "\n}")
            for view, shot in enumerate(
                expression.cameras(i, h) if expressions else cameras(i, h)
            ):
                for side, alias in enumerate(aliases):
                    stages.append((f"{i}-{view}-{side}", alias, alias, shot))
    overlay.writestr("MODELDEF", "\n".join(models))
    return "\n".join(scripts) + "\n", stages, "\n".join(defs)


def cameras(i, h):
    center = 0.644 if i != 1 else 0.626
    return [
        (0, h * 0.5, h * 1.095, -20, 0),
        (0, h * center, h * 0.387, -12, 9),
        (0, h * 0.632, h * 0.575, 154, 3),
        (0, h * 0.388, h * 0.568, -38, 1),
    ]
