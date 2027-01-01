"""Render the walk and attack from each packed study for the offline viewer."""

from pathlib import Path
from math import radians, cos, sin
import sys
import bpy
from mathutils import Vector

out = Path(__file__).resolve().parents[2] / "build/rehearsal1182"
for role in sys.argv[sys.argv.index("--") + 1 :]:
    path = out / role
    bpy.ops.wm.open_mainfile(filepath=str(path / (role + ".blend")), load_ui=False)
    scene = bpy.context.scene
    rig = bpy.data.objects["Domingo_Rig"]
    assert len(bpy.data.actions) >= 24
    for image in bpy.data.images:
        if image.users and image.type == "IMAGE" and image.source == "FILE" and not image.packed_file:
            print("External image", image.name)
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.get_devices()
    if any(d.type == "OPTIX" for d in prefs.devices):
        prefs.compute_device_type = "OPTIX"
        for d in prefs.devices:
            d.use = d.type == "OPTIX"
        scene.cycles.device = "GPU"
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    scene.render.resolution_x = 544
    scene.render.resolution_y = 686
    scene.cycles.samples = 5
    scene.cycles.use_denoising = True
    for action, frames in [("Walk", 8), ("Melee", 14)]:
        rig.animation_data.action = bpy.data.actions[action]
        wide = action == "Melee" and role != "Minotauro"
        angle = radians(-53 if wide else -42)
        aim = Vector((14 if wide else 5, 0, 119 if wide else 93))
        cam = scene.camera
        cam.location = aim + Vector((cos(angle), sin(angle), 0.057)) * 750
        cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 36 * 750 / (276 if wide else 222)
        for f in range(frames):
            scene.frame_set(f)
            scene.render.filepath = str(path / (action + str(f) + ".jpg"))
            bpy.ops.render.render(write_still=True)
