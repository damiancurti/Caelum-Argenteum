"""Render the same indexed triangles, palettes and decoded pose sources as the room."""

import bpy, sys, json
import numpy as np
from pathlib import Path
from mathutils import Vector

folder = Path(__file__).resolve().parents[2] / "build/atelier1186"
target = folder / "portraits"
target.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
s.cycles.device = "CPU"
try:
    prefs.get_devices()
    prefs.compute_device_type = "OPTIX"
    if any(x.type == "OPTIX" for x in prefs.devices):
        for x in prefs.devices:
            x.use = x.type == "OPTIX"
        s.cycles.device = "GPU"
except (TypeError, RuntimeError):
    s.cycles.device = "CPU"
s.cycles.samples = 8
s.cycles.use_denoising = True
s.cycles.max_bounces = 4
s.cycles.diffuse_bounces = 2
s.render.resolution_percentage = 100
s.render.resolution_x = 684
s.render.resolution_y = 788
s.render.image_settings.file_format = "JPEG"
s.render.image_settings.color_mode = "RGB"
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.view_settings.exposure = -0.65
s.world = bpy.data.worlds.new("Dusk")
s.world.use_nodes = True
s.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.052, 0.073, 0.106, 1)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def light(name, pt, target, power, size, color):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = power
    d.shape = "DISK"
    d.size = size
    d.color = color
    o = bpy.data.objects.new(name, d)
    s.collection.objects.link(o)
    o.location = pt
    aim(o, target)


light("Window", (200, -180, 305), (0, 0, 95), 1470000, 166, (1, 0.82, 0.66))
light("Ceiling", (165, 240, 228), (0, 0, 85), 1060000, 172, (0.76, 0.84, 1))
light("Edge", (-120, 25, 224), (0, 0, 134), 1420000, 141, (0.53, 0.73, 1))
light("Rim", (-83, -166, 131), (0, 0, 133), 620000, 118, (1, 0.68, 0.42))
from math import pi, sin, cos

profile = (
    [(4300, -0.18)]
    + [(-98 - 205 * sin(i * pi / 80), 204.82 - 205 * cos(i * pi / 80)) for i in range(41)]
    + [(-303, 3450)]
)
verts = [(x, y, z) for x, z in profile for y in (-6000, 6000)]
mesh = bpy.data.meshes.new("Sweep")
mesh.from_pydata(verts, [], [(i, i + 1, i + 3, i + 2) for i in range(0, len(verts) - 2, 2)])
mesh.update()
for f in mesh.polygons:
    f.use_smooth = True
floor = bpy.data.objects.new("Backdrop", mesh)
s.collection.objects.link(floor)
material = bpy.data.materials.new("Slate")
material.use_nodes = True
bs = material.node_tree.nodes.get("Principled BSDF")
bs.inputs["Base Color"].default_value = (0.028, 0.043, 0.063, 1)
bs.inputs["Roughness"].default_value = 0.52
floor.data.materials.append(material)
cam = bpy.data.objects.new("Opening", bpy.data.cameras.new("Opening"))
s.collection.objects.link(cam)
s.camera = cam

cam.data.clip_end = 4300
s.render.image_settings.quality = 92
s.render.use_persistent_data = True
atlases = json.loads((Path(__file__).resolve().parents[1] / "validation_1177/surfaces.json").read_bytes())[
    "atlases"
]
maps = {}
for key, (_, _, src, _) in atlases.items():
    maps[key] = bpy.data.images.load(str(folder.parents[1] / src))
    maps[key].colorspace_settings.name = "Non-Color"


def cloth(mat, bs, rgb, recipe):
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    sheet, x, y, mean, span, contrast, relief, kind = recipe
    nx, ny = atlases[sheet][:2]
    channels = nodes.new("ShaderNodeCombineXYZ")
    coord = nodes.new("ShaderNodeTexCoord")
    for i, (axis, cell, count) in enumerate(
        [((0.41, 1, 0), x, nx), ((-0.24, 0.09, 0.67 if kind == "hair" else 1), ny - 1 - y, ny)]
    ):
        dot = nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        link(coord.outputs["Object"], dot.inputs[0])
        dot.inputs[1].default_value = tuple(q / span for q in axis)
        ping = nodes.new("ShaderNodeMath")
        ping.operation = "PINGPONG"
        link(dot.outputs["Value"], ping.inputs[0])
        ping.inputs[1].default_value = 1
        ma = nodes.new("ShaderNodeMath")
        ma.operation = "MULTIPLY_ADD"
        link(ping.outputs[0], ma.inputs[0])
        ma.inputs[1].default_value = 0.914 / count
        ma.inputs[2].default_value = (cell + 0.043) / count
        link(ma.outputs[0], channels.inputs[i])
    img = nodes.new("ShaderNodeTexImage")
    img.image = maps[sheet]
    link(channels.outputs[0], img.inputs[0])
    blend = nodes.new("ShaderNodeMixRGB")
    blend.blend_type = "MULTIPLY"
    blend.inputs[0].default_value = 1
    blend.inputs[1].default_value = (*rgb, 1)
    ma = nodes.new("ShaderNodeMath")
    ma.operation = "MULTIPLY_ADD"
    link(img.outputs[0], ma.inputs[0])
    ma.inputs[1].default_value = contrast / mean
    ma.inputs[2].default_value = 1 - contrast
    link(ma.outputs[0], blend.inputs[2])
    link(blend.outputs[0], bs.inputs["Base Color"])


def editable(i, obj):
    """Reconstruct the flat IQM bones, moving each pivot to its mesh centroid."""
    from mathutils import Matrix

    with np.load(folder / "actors" / f"{i}.npz") as a:
        points = a["position"]
        groups = a["bone"]
        tracks = a["matrices"]
        joints = a["joints"]
        names = a["label"]
        lengths = a["length"]
    obj.data.vertices.foreach_set("co", np.ascontiguousarray(points.ravel(), dtype="f4"))
    arm = bpy.data.armatures.new("Skeleton")
    rig = bpy.data.objects.new("Caelum", arm)
    s.collection.objects.link(rig)
    rig.location = obj.location
    rig.scale = obj.scale
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    arm.display_type = "STICK"
    pivots = []
    for j, name in enumerate(joints):
        idx = np.flatnonzero(groups == j)
        obj.vertex_groups.new(name=str(name)).add(idx.tolist(), 1, "REPLACE")
        pivots.append(points[idx].mean(0))
    bpy.ops.object.mode_set(mode="EDIT")
    for name, c in zip(joints, pivots):
        b = arm.edit_bones.new(str(name))
        b.head = c
        b.tail = c + np.array([0, 6, 0])
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.modifiers.new("Motion", "ARMATURE").object = rig
    s.render.fps = 35
    s.frame_start = 1
    s.frame_end = len(tracks)
    s.timeline_markers.clear()
    for name, at in zip(names, np.cumsum([0, *lengths[:-1]])):
        s.timeline_markers.new(str(name), frame=1 + int(at))
    for j, name in enumerate(joints):
        b = rig.pose.bones[str(name)]
        b.rotation_mode = "QUATERNION"
        c = pivots[j]
        prev = None
        for frame, d in enumerate(tracks[:, j], 1):
            q = Matrix(d[:3, :3]).to_quaternion()
            if prev and prev.dot(q) < 0:
                q.negate()
            b.rotation_quaternion = q
            b.location = d[:3, :3] @ c + d[:3, 3] - c
            b.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=b.name)
            b.keyframe_insert(data_path="location", frame=frame, group=b.name)
            prev = q
    # The weapon rehearsal has three clips and ends with the use gesture.
    sample = int(sum(lengths[:3])) + 8 if len(lengths) > 3 else len(tracks) - 1 - int(lengths[-1]) // 2
    for frame in [min(len(tracks), sample + 1), 1]:
        s.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        tested = obj.evaluated_get(graph)
        actual = np.empty_like(points)
        tested.data.vertices.foreach_get("co", actual.ravel())
        m = tracks[frame - 1, groups]
        check = np.einsum("nij,nj->ni", m[:, :3, :3], points) + m[:, :3, 3]
        assert np.abs(actual - check).max() < 0.005, (i, frame, np.abs(actual - check).max())
    rig.select_set(False)
    bpy.context.view_layer.objects.active = obj
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
    action = rig.animation_data.action
    dest = folder / "editable"
    dest.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(dest / f"{i:03}.blend"), compress=True, copy=True, relative_remap=False
    )
    bpy.data.objects.remove(rig, do_unlink=True)
    bpy.data.armatures.remove(arm)
    bpy.data.actions.remove(action)


def render(i, *, sample=0, setup=None, isolate=None, finish=None):
    with np.load(folder / "actors" / f"{i}.npz") as a:
        v, f = a["position"], a["faces"]
        if shot:
            prefix = "head3" if i == 61 else "head"
            mask = np.array([str(name).startswith(prefix) for name in a["joints"]])[a["bone"]]
        m = a["matrices"][sample, a["bone"]]
        v = (m[:, :3, :3] @ v[:, :, None])[:, :, 0] + m[:, :3, 3]
        dye = a["material"][f[:, 0]]
        palette = json.loads(str(a["palette"]))
        if finish:
            palette = finish(palette)
        if isolate:
            keep = isolate(a)
            subset = keep[f[:, 0]]
            idx, remap = np.unique(f[subset], return_inverse=True)
            v, f, dye = v[idx], remap.reshape(-1, 3).astype("i4"), dye[subset]
    mesh = bpy.data.meshes.new("Exhibit")
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set("co", np.ascontiguousarray(v.ravel(), dtype="f4"))
    mesh.loops.add(3 * len(f))
    mesh.loops.foreach_set("vertex_index", np.ascontiguousarray(f.ravel(), dtype="i4"))
    mesh.polygons.add(len(f))
    mesh.polygons.foreach_set("loop_start", np.arange(len(f), dtype="i4") * 3)
    mesh.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    mesh.update()
    mats = []
    for key, (rgb, recipe) in palette.items():
        mat = bpy.data.materials.new(key)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        bs = nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value = (*rgb, 1)
        kind = recipe[-1] if recipe else ""
        bs.inputs["Metallic"].default_value = 0.82 if kind in ("brass", "metal") else 0
        bs.inputs["Roughness"].default_value = (
            0.32 if kind in ("metal", "brass") else 0.21 if key in ("Eye", "Pupil", "Hazel") else 0.62
        )
        if kind:
            cloth(mat, bs, rgb, recipe)
            noise = nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 125 if kind in ("wood", "hair", "hide") else 258
            bump = nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.34 if kind in ("fabric", "hair", "hide") else 0.18
            bump.inputs["Distance"].default_value = 0.17
            mat.node_tree.links.new(noise.outputs[0], bump.inputs["Height"])
            mat.node_tree.links.new(bump.outputs[0], bs.inputs["Normal"])
        mesh.materials.append(mat)
        mats.append(mat)
    mesh.polygons.foreach_set("material_index", dye.astype("i4"))
    obj = bpy.data.objects.new("Cast", mesh)
    s.collection.objects.link(obj)
    angle = -0.54 if i not in animal_ids else -1.06
    z = v[:, 2].max()
    u = v @ np.array([-sin(angle), cos(angle), 0])
    fit = max(z * 1.19, np.ptp(u) * 1.39)
    obj.scale = (193 / fit,) * 3
    obj.location = Vector((-sin(angle), cos(angle), 0)) * (-(u.min() + u.max()) * 0.5 * 193 / fit)
    cam.location = (cos(angle) * 640, sin(angle) * 640, z * 96.5 / fit + 52)
    aim(cam, (0, 0, z * 96.5 / fit))
    cam.data.lens = 36 * 640 / 193
    if shot in ("faces", "profiles"):
        head = v[mask]
        center = Vector((head.min(0) + head.max(0)) * 0.5) * obj.scale.x + obj.location
        direction = -0.56 if shot == "faces" else -1.52
        width = np.ptp(head @ np.array([-sin(direction), cos(direction), 0]))
        distance = max(np.ptp(head[:, 2]) * 1.38, width * 1.55, np.ptp(head[:, 0]) * 1.06) * obj.scale.x
        cam.location = center + Vector((cos(direction) * 640, sin(direction) * 640, 36))
        aim(cam, center)
        cam.data.lens = 36 * 640 / distance
    if shot in ("rear", "cover", "head", "hands", "feet", "bodypiece"):
        # Use the same idle pose and lights for all product views.
        point, span, angle, elevation = {
            "cover": ((2, 0, 169), 137, -0.78, 92),
            "rear": ((0, 0, z * 0.51), z * 1.2, -2.89, 32),
            "head": ((0, 0, 159), 52, -0.65, 75),
            "hands": ((2, -28, 94), 49, -1.04, 52),
            "feet": ((3, 0, 25), 70, -0.68, 116),
            "bodypiece": ((1, 0, 106), 110, -0.4, 54),
        }[shot]
        center = Vector(point) * obj.scale.x + obj.location
        cam.location = center + Vector((640 * cos(angle), 640 * sin(angle), elevation))
        aim(cam, center)
        cam.data.lens = 36 * 640 / (span * obj.scale.x)
    s.render.filepath = str(target / f"{i:03}.jpg")
    if setup:
        setup(s, cam, obj, v)
    if save:
        editable(i, obj)
    else:
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    for mat in mats:
        bpy.data.materials.remove(mat)


animal_ids = {
    int(line.split()[0])
    for line in Path(__file__).with_name("animals.tsv").read_text("utf8").splitlines()[1:]
}
args = sys.argv[sys.argv.index("--") + 1 :]
save = "editable" in args
shot = next(
    (
        view
        for view in ("faces", "profiles", "rear", "cover", "head", "hands", "feet", "bodypiece")
        if view in args
    ),
    None,
)
if shot:
    target = folder / shot
    target.mkdir(exist_ok=True)
if save:
    bpy.context.preferences.filepaths.save_version = 0
    for img in maps.values():
        img.pack()
if __name__ == "__main__":
    for n in args:
        if n.isdigit():
            render(int(n))
