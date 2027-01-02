"""Build one editable Blender study and sample its evaluated skeleton for the native rehearsal."""

import hashlib, sys, json
from pathlib import Path
import bpy
import numpy as np
from math import radians, sin, pi
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent / ("validation_" + str(i))) for i in (1177, 1176, 1174, 1171, 1169)] + [
    str(HERE)
]
import finish
import bodies, studio, grip
import captain as c

role = next(x.split("=")[1] for x in studio.args if x.startswith("role="))
out = ROOT / "build/rehearsal1182" / role
out.mkdir(parents=True, exist_ok=True)
rig = studio.rig
scene = studio.scene
clips = json.loads((studio.SOURCE.parent / "DESIGN.json").read_text("utf8"))["export_actions"]
aliases = {
    "Skin": "Ochre Violet VioletShadow Porcelain Sienna Terra Snout Ox",
    "Sable": "Ruff Russet Coal SilverHair Frost Shadow Copper Fur Fawn DarkFur Muzzle",
    "Broadcloth": "Leaf Habit Cream Teal Petrol",
    "Velvet": "Wine Scarlet",
    "Brass": "Gold Bronze",
    "Hide": "HideRed Horn Striae",
    "Steel": "Iron",
}


def paint():
    paints = {}
    for key, (_, _, path, expected) in finish.atlases.items():
        src = ROOT / path
        assert hashlib.sha256(src.read_bytes()).hexdigest() == expected
        img = bpy.data.images.load(str(src))
        img.colorspace_settings.name = "Non-Color"
        img.pack()
        paints[key] = img
    recipe = {}
    used = {ob.data.materials[0] for ob in c.objects}
    for labels, atlas, *args in finish.library["finishes"]:
        for name in labels.split():
            for target in [name] + aliases.get(name, "").split():
                if c.materials.get(target) in used:
                    finish.surface(c.materials[target], paints[atlas], finish.atlases[atlas][:2], *args)
                    recipe[target] = [atlas, *args]
    return {
        key: [list(mat.diffuse_color[:3]), recipe.get(key)] for key, mat in c.materials.items() if mat in used
    }


def prepare():
    if role == "Domingo":
        # Keep the palm, knuckles and vertical bar together when the wrist turns.
        grip.prepare(c.V((3, 29, 81.9)), -c.Z, c.X, c.Y)
    elif role == "Minotauro":
        bodies.brute()
    else:
        bodies.residents(role)
    studio.OUT = out
    for ob in c.objects:
        if len(ob.vertex_groups) == 1:
            g = ob.vertex_groups[0]
            g.name = {"sword": "hand.R", "shield": "hand.L"}.get(g.name, g.name)
        else:
            print("PORTRAIT", ob.name, len(ob.vertex_groups), list(ob.modifiers.keys()))
    for a in bpy.data.actions:
        a.use_fake_user = True
    rig.animation_data_create()
    scene.render.fps = 35
    scene.frame_start = 0
    scene.frame_end = clips["IdleBreathing"]["tics"] - 1
    return paint()


def pose(name, frame):
    if rig.animation_data.action != bpy.data.actions[name]:
        rig.animation_data.action = bpy.data.actions[name]
    scene.frame_set(frame)


def swing(name, degrees, axis="Y"):
    b = rig.pose.bones[name]
    p = Matrix.Translation(b.head)
    b.matrix = p @ Matrix.Rotation(radians(degrees), 4, axis) @ p.inverted() @ b.matrix
    bpy.context.view_layer.update()


def tailor():
    # Bake overrides only in this study. Read every key from the unaltered action first.
    changes = {}
    for name in ("IdleBreathing", "Walk", "Run", "Melee"):
        original = bpy.data.actions[name]
        rig.animation_data.action = original
        edited = {}
        for f in range(clips[name]["tics"]):
            scene.frame_set(f)
            if role == "Minotauro":
                charge = sin(pi * max(0, min(1, (f - 3) / 10))) ** 2 if name == "Melee" else 0
                wind = sin(pi * f / 4) ** 2 if name == "Melee" and f < 4 else 0
                edits = [
                    ("spine", "Y", 6 + 26 * charge - 11 * wind),
                    ("head", "Y", -4 + 24 * charge),
                    ("upper_arm.R", "X", -10),
                    ("upper_arm.L", "X", 10),
                    ("upper_arm.R", "Y", -9 + 72 * charge),
                    ("upper_arm.L", "Y", -8 - 62 * charge),
                    ("forearm.R", "Y", -13),
                    ("forearm.L", "Y", -12),
                ]
            else:
                release = 1 - sin(pi * f / (clips[name]["tics"] - 1)) ** 2 if name == "Melee" else 1
                bend = {"Caella": -23, "Ronnie": -9, "Argento": -12, "Rulo": -14, "Domingo": -5}[role]
                edits = [
                    ("forearm.R", "Y", bend * release),
                    # Preserve the original elbow keys before baking the shield grip.
                    ("forearm.L", "Y", (-51 if role == "Domingo" else -11) * release),
                    ("head", "Z", -4 * release),
                ]
            for joint, axis, angle in edits:
                swing(joint, angle, axis)
            edited[f] = {joint: rig.pose.bones[joint].matrix_basis.copy() for joint, _, _ in edits}
        changes[name] = edited
    for name, keys in changes.items():
        rig.animation_data.action = bpy.data.actions[name]
        for f, values in keys.items():
            for joint, matrix in values.items():
                b = rig.pose.bones[joint]
                b.matrix_basis = matrix
                key_rotation(b, f)


def key_rotation(b, f):
    path = {"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(
        b.rotation_mode, "rotation_euler"
    )
    b.keyframe_insert(data_path=path, frame=f, group=b.name)


def clearance():
    # Fit the weapon and shield to the floor by flexing the elbow. Keep each
    # complete grip rigid, including the palm, fingers and handle.
    cloud = {}
    for ob in c.objects:
        joint = ob.vertex_groups[0].name
        if joint not in ("hand.L", "hand.R", "flail"):
            continue
        pts = np.empty((len(ob.data.vertices), 3), np.float32)
        ob.data.vertices.foreach_get("co", pts.ravel())
        cloud.setdefault(joint, []).append(pts)
    cloud = {k: np.concatenate(v) for k, v in cloud.items()}

    def lowest(joint):
        b = rig.pose.bones[joint]
        m = np.array(b.matrix @ b.bone.matrix_local.inverted())
        points = cloud[joint]
        return c.V(m[:3, :3] @ points[(points @ m[2, :3]).argmin()] + m[:3, 3])

    def pendulum(name, f):
        b = rig.pose.bones["flail"]
        # Let the weighted head trail the grip, spreading out on a swing.
        phase = f / max(clips[name]["frames"][-1], 1)
        forward = sin(phase * 2 * pi) * 0.27 if name in ("Walk", "Run", "GuardWalk", "GuardRun") else 0.0
        attack = sin(pi * phase) ** 2 if name == "Melee" else 0.0
        target = c.V((0.24 + forward + 1.39 * attack, -0.23 - 0.39 * attack, -1 + 1.57 * attack))
        if b.head.z < 30:
            target = c.V((1, -0.71, -max(0, b.head.z - 10) / 19))
        b.matrix = Matrix.LocRotScale(b.head, c.Y.rotation_difference(target.normalized()), (1, 1, 1))
        bpy.context.view_layer.update()

    for name, clip in clips.items():
        fit = name in ("Death", "Raise", "Crouch", "Sleeping", "GetUp", "LieDown")
        if not fit and "flail" not in cloud:
            continue
        edits = {}
        for f in clip["frames"]:
            pose(name, f)
            keys = []
            if fit:
                for side in (".R", ".L"):
                    arm = "forearm" + side
                    keys.append(arm)
                    for _ in range(6):
                        pt = lowest("hand" + side)
                        if pt.z >= 0.04:
                            break
                        axis = (pt - rig.pose.bones[arm].head).cross(c.Z)
                        if axis.length < 0.001:
                            break
                        swing(arm, min(30, (0.24 - pt.z) * 57.3 / axis.length), axis.normalized())
            if "flail" in cloud:
                pendulum(name, f)
                keys.append("flail")
            edits[f] = {k: rig.pose.bones[k].matrix_basis.copy() for k in keys}
        for f, values in edits.items():
            for k, matrix in values.items():
                b = rig.pose.bones[k]
                b.matrix_basis = matrix
                key_rotation(b, f)


def sample(palette):
    # The head has a smoothing modifier. Sample it at rest, along with the
    # decorative meshes. No viewport transforms enter the exported tracks.
    rig.data.pose_position = "REST"
    names = {m: n for n, m in c.materials.items()}
    joints = []
    parts = []
    full = 0
    for ob in c.objects:
        full += sum(len(p.vertices) - 2 for p in ob.data.polygons)
        count = len(ob.data.vertices)
        if count > 1700:
            dec = ob.modifiers.new("Review reduction", "DECIMATE")
            dec.ratio = max(0.16, min(0.68, 3300 / count))
            dec.use_collapse_triangulate = True
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    for ob in c.objects:
        obj = ob.evaluated_get(graph)
        mesh = obj.data
        mesh.calc_loop_triangles()
        p = np.empty((len(mesh.vertices), 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", p.ravel())
        world = np.asarray(obj.matrix_world, dtype=np.float32)
        p = p @ world[:3, :3].T + world[:3, 3]
        faces = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", faces.ravel())
        joint = ob.vertex_groups[0].name if len(ob.vertex_groups) == 1 else "head"
        assert joint in rig.pose.bones
        if joint not in joints:
            joints.append(joint)
        mat = list(palette).index(names[ob.data.materials[0]])
        parts.append(
            (p, faces, np.full(len(p), joints.index(joint), np.uint8), np.full(len(p), mat, np.uint8))
        )
    for ob in c.objects:
        ob.hide_set(True)
        for mod in ob.modifiers:
            mod.show_viewport = False
    rig.data.pose_position = "POSE"
    bpy.context.view_layer.update()
    # Matrices below are global deltas from bind pose. IQM stores flat joints.
    samples = []
    for name, track in clips.items():
        for frame in track["frames"]:
            pose(name, frame)
            samples.append(
                [
                    np.array(rig.pose.bones[j].matrix @ rig.data.bones[j].matrix_local.inverted())
                    for j in joints
                ]
            )
    offset = 0
    for p, tri, *_ in parts:
        tri += offset
        offset += len(p)
    p, tri, links, dye = [np.concatenate(x) for x in zip(*parts)]
    matrices = np.asarray(samples, np.float32)
    # Fall and rest poses have different contact surfaces on each body.
    # Only lift penetrations. Never pull an airborne foot down to the floor.
    offset = 0
    for name, clip in clips.items():
        stop = offset + len(clip["frames"])
        if name in ("Death", "Raise", "Sleeping", "GetUp", "LieDown", "Crouch"):
            low = np.zeros(stop - offset)
            for index in range(len(joints)):
                pts = p[links == index]
                m = matrices[offset:stop, index, 2]
                low = np.minimum(low, (m[:, :3] @ pts.T + m[:, 3:]).min(1))
            matrices[offset:stop, :, 2, 3] -= low[:, None]
            print("FLOOR", name, round(float(-low.min()), 2))
        offset = stop
    assert np.isfinite(p).all() and np.isfinite(matrices).all()
    print("EXPORTED", role, len(joints), len(p), len(tri), matrices.shape, flush=True)
    import io

    buffer = io.BytesIO()
    np.savez(
        buffer,
        position=p,
        faces=tri,
        bone=links,
        material=dye,
        joints=joints,
        matrices=matrices,
        full=full,
        palette=json.dumps(palette),
    )
    path = out / "motion.npz"
    if "check" in studio.args:
        assert path.read_bytes() == buffer.getvalue(), role
        print("IDENTICAL", role)
    else:
        path.write_bytes(buffer.getvalue())


def rehearsal():
    palette = prepare()
    tailor()
    if role == "Domingo":
        import guard

        guard.fit(rig, scene, clips, key_rotation)
    clearance()
    pose("IdleBreathing", 0)
    print("MADE", role, len(c.objects), len(palette), sum(len(ob.data.vertices) for ob in c.objects))
    pixels = 710 if "draft" in studio.args else 1390
    if "skipviews" not in studio.args:
        if role in ("Caella", "Domingo"):
            if role == "Caella":
                studio.picture("Rostro", -12, 154, 37, 46, pixels, 0.017, 4)
                studio.picture("Perfil", -66, 154, 42, 50, pixels, 0.018, 1)
            else:
                pose("GuardIdleBreathing", 0)
                studio.picture("Guardia", 0, 93, 209, 164, pixels, 0.02, 6)
                studio.picture("Agarre", 79, 122, 84, 104, pixels, 0.128, 20)
                pose("IdleBreathing", 0)
            studio.picture("Frente", 0, 93, 207, 143, pixels, 0.018, 4)
            if role == "Caella":
                studio.picture("Costado", 90, 93, 207, 163, pixels, 0.02, 4)
                studio.picture("Espalda", 180, 93, 207, 163, pixels, 0.02, 4)
        studio.picture(role, -25, 94, 215, 182, pixels, 0.045, 4)
        pose("Melee", 8)
        studio.picture("Ataque", -52, 122, 272, 261, pixels, 0.08, 11)
        pose("IdleBreathing", 0)
    if "save" in studio.args:
        studio.view(-25, 94, 215, 182, pixels, 0.045, 4)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(out / (role + ".blend")), compress=True, relative_remap=False
        )
    if "native" in studio.args:
        sample(palette)


rehearsal()
