"""Retarget the owned Domingo clips to all modular body and attachment slots."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
from string import ascii_uppercase
import sys
import numpy as np

from character_mesh_frames import ROOT, SAMPLES, read_model
from held_pose_rig import apply, fit, carry_track, bend_track, relative_motion
from held_weapon_geometry import DESIGN, WEAPONS
from player_iqm import encode_iqm
from held_pose_rig import between, unit

SRC = ROOT / "src"
ART = ROOT / "assets/source/art"
STUDY = ROOT / "assets/validation_creature_surfaces"
sys.path.extend([str(STUDY), str(ROOT / "assets/validation_v5_18_27")])
from tailoring import cloth_mesh

MODELS = SRC / "models/caelum"
OUT = MODELS / "rig"
PILOT = MODELS / "characters"
PARTS = json.loads((ART / "character_modules_458/EXPORT.json").read_bytes())["modules"]
ACTIONS = json.loads((ART / "domingo_3d_pilot/DESIGN.json").read_bytes())[
    "export_actions"
]
MODULES = {
    "head": "Head",
    "chest": "Breastplate",
    "pelvis": "Hip armor",
    "spine": "Waistcoat",
    "neck": "Scarf collar",
    "shield": "Shield boss",
}
for side in ["L", "R"]:
    for bone, mesh in zip(
        ["arm", "fore", "hand", "thigh", "shin", "foot"],
        ["Upper sleeve", "Bracer", "Gauntlet", "Trouser thigh", "Greave", "Boot"],
        strict=True,
    ):
        MODULES[bone + side] = mesh + " " + side


@lru_cache(None)
def module(name):
    folders = ["domingo", "rest_motion/eat/domingo", "rest_motion/drink/domingo"]
    banks = [
        read_model((PILOT / f / (name + ".md3")).read_bytes())[0].positions
        for f in folders
    ]
    if not all(np.array_equal(s[0], banks[0][122]) for s in banks[1:]):
        raise ValueError("Meal correspondence changed: " + name)
    return np.concatenate(banks).astype("d")


def low_stride(tracks, steps, crouch):
    """Plant the walk's feet, solve each knee from the original bone lengths."""
    bones = {
        row[0]: np.array(row[2], dtype=float)
        for row in json.loads((ART / "domingo_3d_pilot/DESIGN.json").read_bytes())[
            "bones"
        ]
    }
    result = {}
    for side in ("L", "R"):
        chain = ["thigh", "shin", "foot"]
        hip, knee, ankle = [bones[j + "." + side] for j in chain]
        thigh, shin, foot = [tracks[j + side] for j in chain]

        def anchor(track, point):
            return track[0][crouch] @ point + track[1][crouch]

        origin = anchor(thigh, hip)
        pole = anchor(shin, knee)
        target = apply(foot[0][steps], foot[1][steps], ankle[None])[:, 0]
        axis = target - origin
        dist = np.linalg.norm(axis, axis=1)
        axis /= dist[:, None]
        upper = np.linalg.norm(knee - hip)
        lower = np.linalg.norm(ankle - knee)
        assert np.all(dist < upper + lower)
        along = (upper**2 - lower**2 + dist**2) / (2 * dist)
        out = unit(pole - origin - axis * ((pole - origin) @ axis.T)[:, None])
        middle = (
            origin + along[:, None] * axis + np.sqrt(upper**2 - along**2)[:, None] * out
        )
        for key, track, root, old, position, vector in [
            ("thigh", thigh, hip, knee - hip, origin, middle - origin),
            ("shin", shin, knee, ankle - knee, middle, target - middle),
        ]:
            rot = between(track[0][crouch] @ old, vector) @ track[0][crouch]
            result[key + side] = (rot, position - rot @ root)
            assert np.max(abs(rot @ old - vector)) < 1e-6
        result["foot" + side] = (foot[0][steps], foot[1][steps])
    return result


def skeleton():
    # Each reference piece is bound rigidly to a single authored bone.
    # Recover its complete transform from corresponding vertices, including
    # the two retained meal exports. No new animation timings are authored.
    tracks = {}
    for joint, object_name in MODULES.items():
        mod, part = next(
            (key, part)
            for key, m in PARTS.items()
            for part in m["objects"]
            if part["name"] == object_name
        )
        index = part["module_vertex_start"]
        v = module(mod)[:, index : index + part["vertices"]]
        m, t = fit(v[0], v)
        if np.abs(apply(m, t, v[0]) - v).max() > 2 / 64:
            raise ValueError("Non-rigid source: " + object_name)
        tracks[joint] = m, t
    # Retain the existing contact constraints of each #1022 hand socket.
    motion = relative_motion(*tracks["chest"], *tracks["handR"])
    for style, meta in DESIGN["styles"].items():
        if style == "pair":
            continue
        carried = carry_track(motion, style)
        key = style if "right" in meta else "single"
        for side in [-1, 1] if key != "single" else [-1]:
            arm = bend_track(*tracks["chest"], carried, style, side, 1, False)
            for joint, (r, center, _) in zip(["arm", "fore", "hand"], arm, strict=True):
                m = r @ r[0].T
                t = center - np.einsum("fij,j->fi", m, center[0])
                tracks[key + joint + ("L" if side > 0 else "R")] = m, t
    # An additive stride on the already crouched legs. The pilot provides a
    # crouch pose and a walk cycle but no separate crouched stride.
    start = len(tracks["head"][0])
    walk = sum(len(a["frames"]) for name, a in list(ACTIONS.items())[:1])
    steps = np.arange(walk, walk + len(ACTIONS["Walk"]["frames"]))
    crouch = SAMPLES[6]
    lower = low_stride(tracks, steps, crouch)
    for joint, (m, t) in tracks.items():
        r = np.repeat(m[[crouch]], len(steps), axis=0)
        v = np.repeat(t[[crouch]], len(steps), axis=0)
        if joint in lower:
            r, v = lower[joint]
        tracks[joint] = np.concatenate([m, r]), np.concatenate([t, v])
    r = np.stack([x[0] for x in tracks.values()], axis=1)
    t = np.stack([x[1] for x in tracks.values()], axis=1)
    return list(tracks), (r, t), start


def fit_weights(vertices, bank, eligible):
    # Pick the best joint, then fit a second by convex least squares on the
    # original sparse movement bank. A rigid accessory never bends.
    xy = vertices[0].astype("d")
    n = len(xy)
    picked = np.zeros((n, 4), dtype="u1")
    weights = np.zeros_like(picked)
    weights[:, 0] = 255
    if len(eligible) == 1:
        picked[:, 0] = eligible[0]
        return picked, weights
    r, t = bank
    valid = np.asarray(eligible)
    r = r[SAMPLES][:, valid].transpose(1, 0, 2, 3)
    t = t[SAMPLES][:, valid].transpose(1, 0, 2)
    for offset in range(0, n, 512):
        at = slice(offset, offset + 512)
        rest = xy[at]
        errors = (
            rest @ r.transpose(0, 1, 3, 2) + t[:, :, None, :] - vertices[None, :, at, :]
        )
        errors = errors.transpose(2, 0, 1, 3).reshape(len(rest), len(valid), -1)
        j = (errors**2).sum(-1).argmin(1)
        ix = np.arange(len(rest))
        base = errors[ix, j]
        delta = errors - base[:, None]
        numer = -np.einsum("ijk,ik->ij", delta, base)
        denom = np.einsum("ijk,ijk->ij", delta, delta)
        w = (numer / np.maximum(denom, 1e-9)).clip(0, 1)
        gain = w * (2 * numer - w * denom)
        k = gain.argmax(1)
        blend = np.rint(255 * w[ix, k]).astype("u1")
        picked[at, 0], picked[at, 1] = valid[j], valid[k]
        weights[at, 0], weights[at, 1] = 255 - blend, blend
    return picked, weights


@lru_cache(None)
def body_groups(identity):
    from generate_player_families import FAMILIES
    from sculpted_humanoid import figure

    model = figure(FAMILIES[identity // 2], bool(identity % 2))
    return {
        slot: [(part.joint, len(part.vertices)) for part in model[slot].parts]
        for slot in ("trousers", "boots", "shirt")
    }


@lru_cache(None)
def armour_groups(identity, kind):
    from fitted_armour_rig import Body
    from fitted_armour_sculpt import Garment

    garment = Garment(Body(identity), kind)
    if kind:
        garment.body_armour()
    else:
        garment.robe()
    return [(part.driver, len(part.points)) for part in garment.parts]


def liner(parts, identity):
    """Tuck the shirt under the outer garment, keeping its neckline and cuffs."""
    groups = body_groups(identity)["shirt"]
    points = np.concatenate([s.positions[0] for s in parts]).copy()
    # Use each original panel's axis, including the shoulder-to-wrist curve.
    offset = 0
    axes = {}
    for joint, size in groups:
        panel = points[offset : offset + size]
        offset += size
        if joint not in axes:
            z, rows = np.unique(panel[:, 2], return_inverse=True)
            centers = np.stack(
                [np.mean(panel[rows == i, :2], axis=0) for i in range(len(z))]
            )
            axes[joint] = z, centers
        z, centers = axes[joint]
        axis = np.column_stack(
            [np.interp(panel[:, 2], z, centers[:, i]) for i in range(2)]
        )
        # The last ring meets the exposed collar or shoulder cap.
        taper = np.interp(panel[:, 2], z[[-2, -1]], [0.75, 1])
        panel[:, :2] = axis + (panel[:, :2] - axis) * taper[:, None]
    offset = 0
    for part in parts:
        n = len(part.positions[0])
        part.positions[0] = points[offset : offset + n]
        offset += n


def body_weights(rel, vertices, joints, bank):
    if rel.stem.startswith("a1_"):
        match = re.fullmatch(r"a1_(\d+)(?:_b(\d+))?", rel.stem)
        groups = armour_groups(int(match[2] or 0), int(match[1]))
    else:
        identity = int(rel.stem.split("_")[0][1:])
        groups = body_groups(identity)[rel.stem.split("_")[1]]
    offset = 0
    ids = []
    weights = []
    for joint, size in groups:
        part = vertices[:, offset : offset + size]
        offset += size
        side = "R" if "-1" in joint else "L"
        if joint.startswith("shin"):
            keys = ["shin" + side]
        elif joint.startswith("foot"):
            keys = ["foot" + side]
        elif joint.startswith("thigh"):
            keys = ["thigh" + side, "pelvis"]
        elif joint.startswith(("leg", "skirt")):
            keys = ["thigh" + side, "shin" + side, "pelvis", "spine"]
        elif joint == "torso":
            keys = ["pelvis", "spine", "chest", "neck"]
        else:
            style = rel.parts[2] if rel.parts[0] == "held" else ""
            if side == "L" and style == "single":
                style = ""
            keys = [style + k + side for k in ("arm", "fore", "hand")] + ["chest"]
        i, w = fit_weights(part, bank, [joints.index(k) for k in keys])
        ids.append(i)
        weights.append(w)
    assert offset == vertices.shape[1], rel
    return np.concatenate(ids), np.concatenate(weights)


def bindings(path, vertices, joints, bank):
    name = path.stem
    stance = path.parts[2] if path.parts[0] == "held" and len(path.parts) > 3 else ""
    if name.startswith("a1_") or name.endswith(("_trousers", "_boots", "_shirt")):
        return body_weights(path, vertices, joints, bank)
    if name.startswith(("head", "mane", "hair", "a0_")):
        keys = ["head"]
    elif name.startswith("s") and name[1:].isdigit():
        keys = ["shield"]
    elif name.startswith("w") and not name.startswith("w13_"):
        kind = int(name.split("_")[0][1:])
        style = DESIGN["weapons"][WEAPONS[kind]][0]
        keys = [(style if "right" in DESIGN["styles"][style] else "single") + "handR"]
    elif name.startswith("a3_") or name.endswith("_ankles"):
        keys = ["shinL", "footL", "shinR", "footR"]
    elif name.endswith("_belt"):
        keys = ["pelvis"]
    else:
        if stance in DESIGN["styles"] and "right" not in DESIGN["styles"][stance]:
            stance = "single"
        left = "" if stance == "single" else stance
        keys = [left + "handL", stance + "handR"]
        if not name.endswith(("_hands", "_gloves")) and not name.startswith(
            ("a2_", "w13_")
        ):
            keys += [
                left + "armL",
                left + "foreL",
                stance + "armR",
                stance + "foreR",
                "neck",
                "chest",
                "pelvis",
                "spine",
                "thighL",
                "thighR",
            ]
    return fit_weights(vertices, bank, [joints.index(k) for k in keys])


def garment(path):
    return re.fullmatch(r"b(\d+)_(shirt|belt|trousers|gloves|boots)", path.stem)


def sources():
    for prefix in ("players", "held/players", "portraits/players"):
        for path in sorted((MODELS / prefix).rglob("*.md3")):
            if path.name == "conceal.md3":
                continue
            if prefix == "players" and (
                re.match(r"w(?!13_)\d+_", path.stem)
                or re.fullmatch(r"head[01]_\d+", path.stem)
            ):
                continue
            yield path.relative_to(MODELS)


def fabric(rel, raw, identity):
    # Use the same undeformed garment coordinates in every motion bank.
    neutral = MODELS / "players" / rel.name
    fitted = cloth_mesh(neutral.read_bytes(), 4, heights()[identity])[0]
    out = bytearray(raw)
    import struct

    a = struct.unpack_from("<I", raw, 100)[0]
    for part in read_model(fitted):
        n, st, end = struct.unpack_from("<I12xI4xI", raw, a + 80)
        if len(part.uv) != n:
            raise ValueError(rel)
        out[a + st : a + st + 8 * n] = part.uv.astype("<f4").tobytes()
        a += end
    return bytes(out)


@lru_cache(None)
def heights():
    data = (SRC / "caelum/character/CaelumAppearanceRegistry.zs").read_text("utf8")
    return [int(x) for x in re.search(r"heights\[\] = \{([^}]+)", data)[1].split(",")][
        ::2
    ]


def generate(check=False):
    hashes = {}

    def emit(target, raw):
        is_text = isinstance(raw, str)
        if is_text:
            raw = raw.encode("utf8")
        key = target.relative_to(SRC).as_posix()
        current = target.read_bytes() if target.is_file() else None
        if is_text and current:
            current = current.replace(b"\r\n", b"\n")
        if current == raw:
            pass
        elif check:
            raise ValueError("Stale file: " + key)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        hashes[key] = hashlib.sha256(raw).hexdigest()

    joints, bank, low_walk = skeleton()
    total = len(bank[0])
    print(len(joints), "joints,", total, "frames", flush=True)
    defs = [
        "Model CaelumPlayer",
        "{",
        '    Path "models/caelum/rig"',
        "    CorrectPixelStretch",
        "    ModelsAreAttachments",
        "    DontCullBackFaces",
        "    NoInterpolation",
    ]
    for slot in range(14):
        defs.append(f'    Model {slot} "players/b0_shirt.iqm"')
    defs += ['    Animation 0 "motion.iqm"']
    registry = [
        "// Generado a partir de los bancos del piloto y las comidas.",
        "class CaelumMotionFrames : Actor",
        "{",
        f"    const EATING={len(module('clothing')) - 2 * len(read_model((PILOT / 'rest_motion/eat/domingo/clothing.md3').read_bytes())[0].positions)};",
        f"    const DRINKING={(low_walk + sum(len(a['frames']) for a in ACTIONS.values())) // 2};",
        f"    const CROUCHWALK={low_walk};",
        f"    const COUNT={total};",
        "    States",
        "    {",
    ]
    empty = (SRC / "sprites/caelum/player_actions/J9PAA0.png").read_bytes()
    for i in range(total):
        sprite = f"J5{ascii_uppercase[i // 26]}M"
        frame = ascii_uppercase[i % 26]
        if i % 26 == 0:
            registry += [
                f"    Bank{i // 26}:",
                f"        {sprite} A -1;",
                "        Stop;",
            ]
        emit(SRC / f"sprites/caelum/player_motion/{sprite}{frame}0.png", empty)
        # The parent supplies frame zero for the slots sharing its bone buffer.
        if i == 0:
            for slot in range(1, 14):
                defs.append(f"    FrameIndex {sprite} {frame} {slot} 0")
        defs.append(f"    FrameIndex {sprite} {frame} 0 {i}")
    emit(SRC / "caelum/data/player_motion.modeldef", "\n".join(defs + ["}"]) + "\n")
    emit(
        SRC / "caelum/character/CaelumMotionFrames.zs",
        "\n".join(registry + ["    }", "}"]) + "\n",
    )
    cloth_defs = []
    for profile in ["SHIRT", "RUSTIC"]:
        emit(
            SRC / f"shaders/caelum/cloth_{profile.lower()}.fp",
            f"#define {profile} 1\n#define ROWS 4.0\n"
            + (STUDY / "weave.fp").read_text("utf8"),
        )
    emit(
        SRC / "models/caelum/rig/weave46.png",
        (ART / "character_clothing_1046/weaves.png").read_bytes(),
    )
    for i in range(len(heights())):
        profile = "rustic" if i in (4, 5) else "shirt"
        name = f"b{i}.png"
        filtered = SRC / "filter/game-doom/models/caelum/players" / name
        emit(
            OUT / name,
            (
                filtered if filtered.is_file() else MODELS / "players" / name
            ).read_bytes(),
        )
        cloth_defs.append(
            f'material texture "models/caelum/rig/{name}" {{ brightmap "models/caelum/rig/weave46.png" shader "shaders/caelum/cloth_{profile}.fp" }}'
        )
    emit(SRC / "caelum/data/player_cloth.gldefs", "\n".join(cloth_defs) + "\n")
    for num, rel in enumerate(sources()):
        raw = (MODELS / rel).read_bytes()
        match = garment(rel)
        if match:
            identity = int(match[1])
            raw = fabric(rel, raw, identity)
            other = Path(*["actions" if p == "players" else p for p in rel.parts])
            emit(OUT / other, fabric(rel, (MODELS / other).read_bytes(), identity))
        parts = read_model(raw)
        verts = np.concatenate([s.positions for s in parts], axis=1)
        ids, weights = bindings(rel, verts, joints, bank)
        emit(OUT / rel.with_suffix(".iqm"), encode_iqm(parts, ids, weights, joints))
        if rel.as_posix() == "players/b0_shirt.md3":
            emit(OUT / "motion.iqm", encode_iqm(parts, ids, weights, joints, bank))
        if rel.stem.endswith("_shirt"):
            liner(parts, int(rel.stem.split("_")[0][1:]))
            emit(
                OUT / rel.with_name(rel.stem.replace("_shirt", "_liner") + ".iqm"),
                encode_iqm(parts, ids, weights, joints),
            )
        if num % 250 == 0:
            print(num, rel, flush=True)
    manifest = ART / "player_motion_1054/EXPORT.json"
    report = {
        "issue": 1054,
        "source": "Owned Domingo modules #458, rest and meal clips #460, player forms #903, contacts #1022, face and hair variants #1031 and clothing study #1046. Original attributions apply.",
        "frames": total,
        "joints": joints,
        "hashes": hashes,
    }
    result = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    if check:
        if manifest.read_text("utf8").encode() != result:
            raise ValueError("Stale motion manifest")
    else:
        manifest.parent.mkdir(exist_ok=True)
        manifest.write_bytes(result)
    print("Verified" if check else "Generated", len(hashes), "members")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
