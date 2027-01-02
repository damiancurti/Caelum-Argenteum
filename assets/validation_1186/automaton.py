"""Bind the full-detail mechanical modules to the existing 24 rehearsal clips."""
import json
import sys
import numpy as np
from scipy.spatial.transform import Rotation
from sculpt import ROOT, Mesh, pilot, pack

sys.path.insert(0, str(ROOT / "assets/generators"))
from automaton_forge import PALETTE, create_parts


def build():
    design = json.loads((ROOT / "assets/source/art/tarot_automaton/DESIGN.json").read_bytes())
    g = design["geometry"]
    scale = 185 / design["height"]
    model = Mesh()
    for key, (color, finish) in PALETTE.items():
        model.paint(key, color, finish)
    for name, module in create_parts(design, detail=True).items():
        bone = dict(torso="chest", shield="hand.L", mace="hand.R").get(name, name)
        if "_" in name:
            side, limb = name.split("_")
            bone = ("upper_arm" if limb == "arm" else limb) + (".L" if side == "left" else ".R")
        model.set(bone)
        points = np.array(module.vertices)[:, [2, 0, 1]] * scale
        for material in PALETTE:
            faces = [(f[0], f[k], f[k+1]) for m, f in module.faces if m == material
                     for k in range(1, len(f)-1)]
            if not faces:
                continue
            idx, tri = np.unique(np.array(faces)-1, return_inverse=True)
            model.add(material, points[idx], tri.reshape(-1, 3).astype("i4"))
    data = model.arrays()
    src = pilot("Rulo")
    src_ids = list(src["joints"])
    ids = data["joints"]
    matrices = src["matrices"][:, [src_ids.index(j) for j in ids]].copy()

    def track(name):
        return matrices[:, ids.index(name)]

    # Realign the bearing centres to the machine's proportions. A child uses
    # the parent's transformed joint as its anchor, including during a fall.
    def connect(parent, child, pivot):
        upper, lower = track(parent), track(child)
        delta = upper[:, :3, :3] - lower[:, :3, :3]
        lower[:, :3, 3] = upper[:, :3, 3] + delta @ (scale*np.array(pivot))

    guard = design["motion"]["guard"]
    attack = design["motion"]["attack"]
    start = 0
    for name, clip in pack.clips.items():
        count = len(clip["frames"])
        sel = slice(start, start+count)
        chest = track("chest")[sel, :3, :3]
        # The original unarmed running cycle folds a forearm over the shoulder.
        # Drive the heavy gear opposite the leg as in the campaign walk.
        ordinary = name.removeprefix("Guard")
        if ordinary in ("Walk", "Run"):
            for side in (".R", ".L"):
                leg = track("thigh"+side)[sel, :3, :3]
                pitch = np.arctan2(leg[:, 0, 2], leg[:, 0, 0])
                pitch = -.5*(pitch-pitch.mean())
                arm = chest @ Rotation.from_euler("y", pitch[:, None]).as_matrix()
                for segment in ("upper_arm", "forearm", "hand"):
                    track(segment+side)[sel, :3, :3] = arm
        if name.startswith("Guard"):
            upper = Rotation.from_euler("y", guard["shoulder_degrees"], degrees=True).as_matrix()
            elbow = Rotation.from_euler("x", guard["elbow_degrees"], degrees=True).as_matrix()
            track("upper_arm.L")[sel, :3, :3] = chest @ upper
            track("forearm.L")[sel, :3, :3] = chest @ upper @ elbow
            track("hand.L")[sel, :3, :3] = np.eye(3)
        if name == "Melee":
            steps = np.arange(attack["frames"])
            def swing(key):
                angles = np.interp(np.linspace(0, steps[-1], count), steps, attack[key])
                return Rotation.from_euler("y", angles[:, None], degrees=True).as_matrix()
            arm = chest @ swing("arm_degrees")
            track("upper_arm.R")[sel, :3, :3] = arm
            track("forearm.R")[sel, :3, :3] = arm
            track("hand.R")[sel, :3, :3] = arm @ swing("wrist_degrees")
        start += count
    connect("pelvis", "spine", (0,0,48))
    connect("spine", "chest", (0,0,58))
    connect("chest", "head", (0,0,78))
    for side, sign in ((".L", 1), (".R", -1)):
        leg = sign*g["leg_x"]
        arm = sign*g["shoulder_x"]
        connect("pelvis", "thigh"+side, (0,leg,g["hip_y"]))
        connect("thigh"+side, "shin"+side, (0,leg,g["knee_y"]))
        connect("shin"+side, "foot"+side, (0,leg,g["ankle_y"]))
        connect("chest", "upper_arm"+side, (0,arm,g["shoulder_y"]))
        connect("upper_arm"+side, "forearm"+side, (0,arm,g["elbow_y"]))
        wrist = (g["shield_grip_depth"],arm) if sign > 0 else (g["mace_bottom"][2],g["mace_bottom"][0])
        connect("forearm"+side, "hand"+side, (*wrist,g["hand_y"]))
    data["matrices"] = matrices
    return data
