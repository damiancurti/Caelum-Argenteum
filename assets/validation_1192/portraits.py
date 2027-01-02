"""Render the #1192 fitted meshes and packed motion studies in Blender."""

from pathlib import Path
import sys, json, math
import numpy as np
from mathutils import Matrix, Vector

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "validation_1186"))
import studio

studio.folder = here.parents[1] / "build/armory1192"
studio.target = studio.folder / "renders"
studio.target.mkdir(exist_ok=True)
items = json.loads((studio.folder / "catalogue.json").read_bytes())
args = sys.argv[sys.argv.index("--") + 1 :]
studio.save = "editable" in args
views = [v for v in args if not v.isdigit()]
studio.s.cycles.samples = 8


def selection(a):
    names = ["weapon", "chain"] if item["hands"] != 3 else ["hand.R", "hand.L"]
    return np.isin(a["joints"], names)[a["bone"]]


def arrange(scene, cam, obj, v):
    scene.render.filepath = str(studio.target / f"{i:02}-{view}.jpg")
    cam.data.type = "ORTHO"
    obj.scale = (1, 1, 1)
    obj.location = (0, 0, 0)
    aim = (0.54, -1, 0.15)
    if item["hands"] == 2:
        aim = (0.38, -1, 0.16)
    if view.startswith("detail") or view == "reverse":
        aim = (0.1, -1, 0.28) if item["hands"] == 2 else (0.55, -1, 0.19)
        if view == "reverse":
            aim = (0.42, 1, 0.23) if item["hands"] == 2 else (-0.27, -1, 0.46)
        center = contacts.mean(axis=0)
        span = 77 if item["hands"] > 1 else 44
        if item["style"] == "palm":
            aim = (0.49, -0.93, 0.45) if view != "reverse" else (-0.04, -1, -0.06)
            center[2] += 6
        scene.render.resolution_x = 960
        scene.render.resolution_y = 750
    else:
        ratio = 1 if view in ("wear", "ready", "use", "editable") else 1.52
        scene.render.resolution_x = 988
        scene.render.resolution_y = int(988 / ratio)
        if view.startswith("solo"):
            aim = (0.09, -1, 0.18)
            if item["hands"] != 3:
                angle = (
                    -19
                    if item["key"]
                    not in ("scepter", "effigy", "staff", "utility_staff", "bell", "bolas", "flail")
                    else -52
                )
                axis = Matrix.Rotation(math.radians(angle), 3, "Y") @ Matrix(
                    ((0, 0, 1), (0, -1, 0), (1, 0, 0))
                )
                if item["style"] == "palm" or item["key"] in ("longbow", "effigy", "bell", "bolas"):
                    axis = Matrix.Identity(3)
                    aim = (0.39, -1, 0.48)
                    if item["key"] == "book":
                        aim = (0.44, -0.56, 1)
                rot = axis @ Matrix(base[:3, :3].T)
                obj.rotation_euler = rot.to_euler()
                v = v @ np.asarray(rot).T
            shift = Vector((0, 0, 90)) - Vector((v.min(0) + v.max(0)) * 0.5)
            obj.location = shift
            v = v + np.asarray(shift)
        w = Vector(aim).normalized()
        right = Vector((0, 0, 1)).cross(w).normalized()
        axes = np.asarray([right, w.cross(right), w])
        projected = v @ axes.T
        center = ((projected.max(0) + projected.min(0)) * 0.5) @ axes
        width, height, _ = np.ptp(projected, axis=0)
        span = max(width, height * ratio) * (1.12 if view.startswith("solo") else 1.09)
    cam.location = Vector(center) + Vector(aim).normalized() * 540
    studio.aim(cam, Vector(center))
    cam.data.ortho_scale = float(span)


for n in args:
    if not n.isdigit():
        continue
    i = int(n)
    item = items[i - 1]
    with np.load(studio.folder / "actors" / f"{i}.npz") as a:
        matrices = a["matrices"]
        joints = list(a["joints"])
    for view in views:
        if view == "editable":
            studio.render(i)
            continue
        tier = int(view[-1]) if view.startswith("solo") else 1
        if tier > item["levels"]:
            continue
        sample = {"ready": 32, "use": 72, "detailReady": 32}.get(view, 0)
        base = matrices[sample, joints.index("weapon")] if "weapon" in joints else None
        contacts = matrices[
            sample, [joints.index("hand." + c) for c in ("RL" if item["hands"] > 1 else "R")], :3, 3
        ]
        studio.render(
            i,
            sample=sample,
            setup=arrange,
            isolate=selection if view.startswith("solo") else None,
            finish=lambda p: item["paints"][tier - 1],
        )
