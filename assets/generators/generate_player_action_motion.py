"""Bake the authored action silhouettes onto every existing modular body and attachment."""
import hashlib
import json
from pathlib import Path
import re
from string import ascii_uppercase

import numpy as np
from PIL import Image

from character_mesh_frames import ROOT, Surface, read_model, encode

SRC = ROOT / "src"
MODELS = SRC / "models/caelum/players"
OUT = SRC / "models/caelum/actions"
ART = ROOT / "assets/source/art/player_action_motion"
# Each hand has a shoulder lift, an elbow bend and an inward shoulder turn,
# in degrees. The trunk pitches forward and rolls sideways around the hips.
# Each pair authors the windup and release. Recovery returns toward rest.
CLIPS = {
    "instinct": ((34, 45, -17, 28, 52, -19, 8, -3), (48, 67, -27, 50, 65, -27, -11, 0)),
    "reach": ((23, 39, 10, 44, 34, 5, -4, 2), (67, 13, 8, 83, 12, 4, 10, 1)),
    "resolve": ((16, 68, 27, 28, 54, 18, 4, -7), (37, 80, 24, 48, 38, 12, -9, 3)),
    "trick": ((6, 45, 19, 21, 62, 16, 14, 11), (17, 44, 7, 66, 19, -11, 7, -18)),
    "invoke": ((25, 49, 20, 26, 54, 23, 3, 0), (76, 37, -20, 80, 35, -20, -8, 0)),
    "release": ((45, 67, 20, 8, 60, -9, -7, 11), (53, 35, 6, 91, 4, 8, 13, -8)),
    "seal": ((24, 61, 35, 26, 63, 33, 4, 0), (55, 32, -27, 56, 34, -29, 1, 0)),
    "tarot": ((16, 63, 24, 4, 57, 35, 10, 4), (11, 62, 15, 58, 46, 24, -5, -5)),
    "stagger": ((10, 20, -14, 12, 25, -17, -9, -12), (13, 32, 7, 2, 35, 21, 24, 14)),
    "evade": ((24, 39, 14, 10, 52, 12, 12, -9), (44, 51, -9, 24, 63, 22, 24, 28)),
    "draw": ((4, 36, 2, -19, 40, 19, 7, -8), (15, 32, 0, 46, 42, 7, -3, 4)),
    "reload": ((29, 43, 16, -8, 56, 10, 6, 5), (50, 18, 12, 38, 66, 38, 14, -4)),
}
SAMPLES = (0.40, 1.0, 0.46, 0.02)
SPRITES = ("J9PA", "J9PB", "J9PC")

def turn(points, pivot, angle, axis):
    delta = points - pivot
    a, b = (0, 2) if axis == "pitch" else (1, 2) if axis == "roll" else (0, 1)
    t = np.radians(angle)
    out = points.copy()
    out[:, a] = pivot[a] + delta[:, a] * np.cos(t) - delta[:, b] * np.sin(t)
    out[:, b] = pivot[b] + delta[:, a] * np.sin(t) + delta[:, b] * np.cos(t)
    return out

def smooth(v):
    v = np.clip(v, 0, 1)
    return v*v*(3-2*v)

def pose(points, part, params, joints=None, step=False):
    result = points.copy()
    lateral, z = points[:, 1], points[:, 2]
    head = part.startswith(("head", "hair", "mane", "a0_"))
    cloth = part.endswith("_shirt") or part.startswith("a1_")
    hand = part.endswith(("_gloves", "_hands")) or part.startswith("a2_")
    weapon = part.startswith("w") or part == "tarot"
    shield = bool(re.fullmatch(r"s\d+", part))
    # Grip and shield surfaces stay rigid, including vertices crossing the sternum.
    for i, side in enumerate((1, -1)):
        lift, elbow, inward = params[i*3:i*3+3]
        shoulder = (0, side*19.4, 131)
        if weapon or shield:
            if side != (-1 if weapon else 1):
                continue
            fore = arm = 1
        elif hand:
            arm = (lateral*side > 0)[:, None]
            fore = 1
        elif cloth:
            if joints is not None:
                arm = (joints == side)[:,None]
            else:
                arm = (smooth((side*lateral-13)/12)*smooth((146-z)/12))[:,None]
            fore = smooth((119-z)/17)[:, None]
        else:
            continue
        moved = points + (turn(points, (1, side*27, 108), elbow, "pitch")-points)*fore
        moved = turn(moved, shoulder, lift, "pitch")
        moved = turn(moved, shoulder, -side*inward, "yaw")
        result += (moved-points)*arm
    rigid = head or hand or weapon or shield
    # Move sleeves and fitted gloves through exactly the same trunk rotation.
    weight = 1 if rigid else smooth((z-75)/30)[:, None]
    if joints is not None:
        weight = np.where(joints[:,None] != 0, 1, weight)
    bent = turn(result, (0, 0, 85), -params[6], "pitch")
    bent = turn(bent, (0, 0, 85), params[7], "roll")
    result = result + (bent-result)*weight
    if step:
        crouch = abs(params[7])/28
        leg_weight = np.ones(len(z)) if rigid else smooth((z-12)/68)
        knee = np.zeros(len(z)) if rigid else np.sin(np.pi*np.clip((z-6)/76,0,1))
        result[:,2] -= 18*crouch*leg_weight
        result[:,1] -= 9*crouch*leg_weight
        result[:,0] += (12 + 3*np.sign(lateral))*crouch*knee
    return result

def main(heads_only=False, hair_only=False, additions_only=False, species_only=False):
    heights = re.search(r"heights\[\] = \{([^}]+)", (SRC/"caelum/character/CaelumAppearanceRegistry.zs").read_text()).group(1)
    heights = [int(x) for x in heights.split(",")][::2]
    hashes = {}
    frames = []
    for windup, apex in CLIPS.values():
        windup, apex = np.array(windup), np.array(apex)
        frames.extend((windup*SAMPLES[0], windup, apex, apex*SAMPLES[2], apex*SAMPLES[3]))
    for source in sorted(MODELS.rglob("*.md3")):
        if species_only and not re.fullmatch(r"(?:head|mane)(?:[2-9]|1[0-3])_[0-7]", source.stem):
            continue
        if additions_only and not re.fullmatch(r"(?:hair|head)[0-5]_[4-7]|(?:head|mane)(?:[6-9]|1[0-3])_[1-7]", source.stem):
            continue
        if hair_only and not re.fullmatch(r"hair[0-5]_[0-7]", source.stem):
            continue
        if heads_only and not re.fullmatch(r"head[0-5]_\d", source.stem):
            continue
        # Fitted armour and bare ankles bind to the exported body triangles after
        # the body bank has finished. Their recorded motion is regenerated below.
        if re.fullmatch(r"(?:a[1-3]_[0-3]|w13_1)(?:_b\d+)?|b\d+_ankles",source.stem):
            continue
        if source.name == "conceal.md3":
            continue
        identity = re.match(r"(?:b|head|hair|mane)(\d+)_", source.stem)
        factor = heights[int(identity[1])]/170 if identity else 1
        surfaces = []
        joints = None
        if source.stem.endswith("_shirt"):
            from generate_player_families import FAMILIES
            from sculpted_humanoid import figure
            identity_number=int(identity[1])
            original=figure(FAMILIES[identity_number//2],bool(identity_number%2))["shirt"].parts
            joints=np.concatenate([np.full(len(piece.vertices), -1 if piece.joint.endswith("-1") else
                                  1 if piece.joint.endswith("1") else 0) for piece in original])
        start=0
        for surf in read_model(source.read_bytes()):
            neutral = surf.positions[0] / factor
            joint_slice=None if joints is None else joints[start:start+len(neutral)]
            start+=len(neutral)
            animated = [pose(neutral, source.stem, params, joint_slice, list(CLIPS)[i//5]=="evade")*factor
                        for i, params in enumerate(frames)]
            surfaces.append(Surface(np.asarray(animated), surf.faces, surf.uv, surf.shader))
        assert joints is None or start==len(joints),source
        rel = source.relative_to(MODELS)
        output = OUT/rel
        output.parent.mkdir(parents=True, exist_ok=True)
        data = encode(source.stem, surfaces)
        output.write_bytes(data)
        hashes[rel.as_posix()] = hashlib.sha256(data).hexdigest()
    if heads_only or hair_only or additions_only or species_only:
        path = ART / "PROVENANCE.json"
        data = json.loads(path.read_bytes())
        data["models"].update(hashes)
        path.write_bytes((json.dumps(data,indent=2)+"\n").encode())
        print(len(hashes), "animated hairstyles" if hair_only else "animated heads and coats")
        return
    # The card back is the original deck illustration. Crop its transparent
    # margin in UV space, so the card reaches the fingers at its base.
    corners=np.asarray([(7,-30,83),(23,-30,83),(23,-20,83),(7,-20,83)],dtype=float)
    uv=np.asarray([(0.23,0.86),(0.23,0.17),(0.74,0.17),(0.74,0.86)])
    card=Surface(np.asarray([pose(corners,"tarot",params) for params in frames]),
                 np.asarray([(0,1,2),(0,2,3)]),uv,"graphics/caelum/icons/ca_tarot_back.png")
    (OUT/"tarot.md3").write_bytes(encode("tarot",[card]))
    base=(SRC/"caelum/data/player_families.modeldef").read_text().split("    FrameIndex",1)[0]
    base=re.sub(r'(?m)^    Model ', '    Path "models/caelum/actions"\n    Model ', base)
    base=re.sub(r'(?m)^    Skin ', '    Path "models/caelum/players"\n    Skin ', base)
    base=base.replace('Model 13 "b0_shirt.md3"', 'Model 13 "tarot.md3"')
    base=base.replace('Path "models/caelum/players"\n    Skin 13 "invisible.png"',
                      'Path "graphics/caelum/icons"\n    Skin 13 "ca_tarot_back.png"')
    mapping=[base.rstrip()]
    registry=["class CaelumPlayerActionFrames : Actor", "{", "    States (Actor, Weapon, Overlay)", "    {", "    Card:", "        CTAR A -1;", "        Stop;"]
    spritedir=SRC/"sprites/caelum/player_actions"
    spritedir.mkdir(parents=True,exist_ok=True)
    for i in range(len(frames)):
        sprite, letter = SPRITES[i//26], ascii_uppercase[i%26]
        if i%26==0:
            registry += [f"    Bank{i//26}:", f"        {sprite} A -1;", "        Stop;"]
        for slot in (*range(13), 14):
            mapping.append(f"    FrameIndex {sprite} {letter} {slot} {i}")
        if i//5==list(CLIPS).index("tarot"):
            mapping.append(f"    FrameIndex {sprite} {letter} 13 {i}")
        Image.new("RGBA",(1,1)).save(spritedir/(sprite+letter+"0.png"))
    (SRC/"caelum/data/player_actions.modeldef").write_text("\n".join(mapping+["}", ""]), encoding="utf8")
    (SRC/"caelum/character/CaelumPlayerActionFrames.zs").write_text("\n".join(registry+["    }","}",""]), encoding="utf8")
    ART.mkdir(exist_ok=True,parents=True)
    (ART/"PROVENANCE.json").write_text(json.dumps({"issue":960,"source":"Original modular sculpts and gear, rest sample zero. Poses and rig in assets/generators/generate_player_action_motion.py.", "clips":list(CLIPS),"samples":5,"models":hashes},indent=2)+"\n",encoding="utf8")
    from generate_fitted_armour import generate as fit_armour
    fit_armour()
    print(len(hashes), "modular attachments;", len(frames), "action frames")
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--heads-only", action="store_true")
    group.add_argument("--hair-only", action="store_true")
    group.add_argument("--additions-only", action="store_true")
    group.add_argument("--species-only", action="store_true")
    args = parser.parse_args()
    main(args.heads_only, args.hair_only, args.additions_only, args.species_only)
