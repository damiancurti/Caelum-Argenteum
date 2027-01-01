"""Isolated Domingo design study. Run with Blender in background mode from the checkout root."""

from pathlib import Path
import sys
from math import radians, sin, cos
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
SOURCE = ROOT / "assets/source/art/domingo_3d_pilot/domingo.blend"
OUT = ROOT / "build/domingo1169"
OUT.mkdir(parents=True, exist_ok=True)
args = set(sys.argv[sys.argv.index("--") + 1 :]) if "--" in sys.argv else set()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False)
scene = bpy.context.scene
scene.frame_set(0)
rig = bpy.data.objects["Domingo_Rig"]
body = [o for o in scene.objects if o.type == "MESH"]
head = bpy.data.objects["Head"]
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.01
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.get_devices()
if any(x.type == "OPTIX" for x in prefs.devices):
    prefs.compute_device_type = "OPTIX"
    for x in prefs.devices:
        x.use = x.type == "OPTIX"
    scene.cycles.device = "GPU"
scene.cycles.samples = 8 if "draft" in args else 32
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 3
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -1.04
scene.world = bpy.data.worlds.new("Dusk")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.101, 0.13, 0.18, 1)
bg.inputs[1].default_value = 0.68


def look(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def lamp(name, loc, power, size, color, point):
    light = bpy.data.lights.new(name, "AREA")
    light.energy, light.size, light.color = power, size, color
    obj = bpy.data.objects.new(name, light)
    scene.collection.objects.link(obj)
    obj.location = loc
    look(obj, point)
    return obj


lamp("Window", (118, -93, 222), 470000, 103, (1, 0.80, 0.62), (2, 0, 118))
lamp("Sky", (87, 167, 151), 285000, 144, (0.55, 0.72, 1), (0, 0, 102))
lamp("Back light", (-117, 54, 213), 620000, 85, (0.97, 0.73, 0.51), (0, 0, 119))
lamp("Edge", (-77, -138, 119), 280000, 89, (0.48, 0.7, 1), (0, 0, 94))
lamp("Eyes", (88, 0, 142), 19500, 40, (1, 0.89, 0.78), (4, 0, 155))
cam = bpy.data.objects.new("Review lens", bpy.data.cameras.new("Portrait"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_start = 0.1
cam.data.clip_end = 5000
bpy.ops.mesh.primitive_plane_add(size=12000, location=(0, 0, -0.12))
ground = bpy.context.object
ground.name = "Studio floor"
mat = bpy.data.materials.new("Slate")
mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.015, 0.019, 0.025, 1)
mat.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.059, 0.078, 0.102, 1)
mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1
ground.data.materials.append(mat)


def view(angle, z, height, width, pixels, tilt=0, focus=0):
    a = radians(angle)
    dist = height * 3.5
    cam.data.lens = 36 * dist / max(width, height)
    cam.data.type = "PERSP"
    target = Vector((focus, 0, z))
    cam.location = target + Vector((dist * cos(a), dist * sin(a), dist * tilt))
    look(cam, target)
    scene.render.resolution_x, scene.render.resolution_y = int(pixels * width / height), pixels


def picture(name, *params):
    view(*params)
    scene.render.filepath = str(OUT / (name + ".png"))
    bpy.ops.render.render(write_still=True)


if "before" in args:
    picture("before", -27, 86, 189, 151, 1536, 0.048)
    picture("before-portrait", -23, 148, 57, 57, 1200, 0.055, 3)

if "new" in args:
    for item in body:
        item.hide_render = True
        item.hide_set(True)
    import captain

    items = captain.build(rig, head, "bust" in args)
    if "pose" in args:
        captain.stance(rig)
    if "save" in args:
        import exchange

        exchange.save(OUT, items, captain.materials)
    if "bust" in args:
        picture("face", -19, 155.2, 36, 36, 770, 0.012, 3)
        picture("side", 69, 155.2, 38, 38, 630, 0.08)
    else:
        picture("close", -17, 135, 83, 83, 1300, 0.035, 2)
        if "torso" in args:
            sys.exit(0)
        picture("front", 0, 86, 189, 151, 1440, 0.048)
        picture("profile", 90, 86, 189, 151, 1440, 0.048)
        picture("after", -27, 86, 189, 151, 1536, 0.048)
        picture("portrait", -23, 148, 57, 57, 1200, 0.055, 3)
        picture("hero", 22, 86, 188, 148, 1940, 0.02)
        picture("shield", 43, 86, 189, 151, 1440, 0.048)
        picture("rear", 166, 86, 189, 151, 1440, 0.048)
    if "save" in args:
        view(19, 86, 189, 151, 1700, 0.048)
        exchange.editable(OUT, items, rig, cam)
