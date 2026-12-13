"""Bake the two runtime banks of held-only weapon, arm and hand models for #1022."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
from character_mesh_frames import Surface, encode, read_model
from fitted_armour_rig import Body
from fitted_armour_sculpt import Garment
from generate_player_families import FAMILIES
from held_pose_rig import apply, carry, deform
from held_weapon_geometry import (
    CATALOGUE,
    DESIGN,
    MODELS,
    SRC,
    WEAPONS,
    geometry,
    weapon,
)
from sculpted_humanoid import figure

DEST = MODELS / "held"
STYLES = [k for k in DESIGN["styles"] if k != "pair"]


def install(path, blob, check):
    if path.is_file() and path.read_bytes() == blob:
        return
    if check:
        raise ValueError("Stale held model: " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)


def arms(style):
    return style if "right" in DESIGN["styles"][style] else "single"


def labels(parts):
    result = []
    for name, count in parts:
        if name.startswith(("digit", "hand", "arm", "fore")):
            side = -1 if "-1" in name.split(":")[0] else 1
            tag = side * (2 if name.startswith(("digit", "hand")) else 1)
        else:
            tag = 0
        result.append(np.full(count, tag, dtype="b"))
    return np.concatenate(result)


def body_models(job):
    identity, check = job
    body = Body(identity)
    parts = figure(FAMILIES[identity // 2], bool(identity % 2))
    prefix = f"b{identity}_"
    exports = []
    for slot in ("shirt", "hands", "gloves"):
        tags = labels([(p.joint, len(p.vertices)) for p in parts[slot].parts])
        exports.append((prefix + slot, tags, slot == "shirt", slot == "gloves"))
    for slot in (1, 2):
        for material in range(4):
            g = Garment(body, material)
            if slot == 2:
                g.gloves()
            elif material:
                g.body_armour()
            else:
                g.robe()
            tags = labels([(p.driver, len(p.points)) for p in g.parts])
            key = f"a{slot}_{material}" + (f"_b{identity}" if identity else "")
            exports.append(("gear/" + key, tags, slot == 1, False))
    for name, tags, sleeve, gloved in exports:
        neutral = read_model((MODELS / "players" / (name + ".md3")).read_bytes())
        if len(tags) != sum(s.positions.shape[1] for s in neutral):
            raise ValueError("Piece order changed: " + name)
        for bank in ("players", "actions"):
            original = (
                neutral
                if bank == "players"
                else read_model((MODELS / bank / (name + ".md3")).read_bytes())
            )
            for style in STYLES:
                if sleeve and arms(style) == "single" and style != "edge":
                    continue
                offset = 0
                output = []
                for base, s in zip(neutral, original, strict=True):
                    count = s.positions.shape[1]
                    frames = deform(
                        base.positions[0],
                        s.positions,
                        tags[offset : offset + count],
                        bank,
                        style,
                        identity,
                        body.scale,
                        gloved,
                    )
                    output.append(Surface(frames, s.faces, s.uv, s.shader))
                    offset += count
                path = (
                    DEST / bank / (arms(style) if sleeve else style) / (name + ".md3")
                )
                install(path, encode(path.stem, output), check)
    return identity


def weapons(check):
    for r in CATALOGUE:
        if r["category"] != "weapon":
            continue
        item = r["item"]
        style = DESIGN["weapons"][item][0]
        key = r["module"]
        if style == "pair":
            continue  # The existing paired shells each follow their own native hand.
        surfaces, _ = weapon(item, int(key.split("_")[1]))
        forward, _, palms, _ = geometry(style)
        center = palms[0].copy()
        if style == "palm":
            center[2] += 3 if item == "orb" else 0.8
        for bank in ("players", "actions"):
            m, t = carry(bank, style)
            pieces = []
            for s in surfaces:
                neutral = s.positions[0] @ forward.T + center
                pieces.append(Surface(apply(m, t, neutral), s.faces, s.uv, s.shader))
            install(DEST / bank / (key + ".md3"), encode(key, pieces), check)
    keys = ",".join('"' + DESIGN["weapons"][w][0] + '"' for w in WEAPONS)
    table = (
        "// Poses de presentación exportadas desde el catálogo de agarres.\nclass CaelumHeldPoses : Object\n{\n    static String ForWeapon(int kind)\n    {\n        static const String poses[]={"
        + keys
        + '};\n        return kind>=0 && kind<poses.Size()?poses[kind]:"";\n    }\n}\n'
    )
    install(SRC / "caelum/data/CaelumHeldPoses.zs", table.encode("utf8"), check)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    p.add_argument(
        "--bodies", type=int, nargs="+", choices=range(14), default=range(14)
    )
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args()
    weapons(a.check)
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for i in pool.map(body_models, [(i, a.check) for i in a.bodies]):
            print("Verified" if a.check else "Baked", "held body", i, flush=True)
