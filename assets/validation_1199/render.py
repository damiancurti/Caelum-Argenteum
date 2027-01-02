"""Render the existing studio geometry at selected gallery frames in Blender."""
from math import cos, sin
from pathlib import Path
import sys
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'assets/validation_1186'))
import studio

target = root / 'build/palomo1199'
target.mkdir(exist_ok=True, parents=True)


def camera(label, angle):
    def setup(scene, cam, obj, vertices):
        scene.render.resolution_x = 1224
        scene.render.resolution_y = 1400
        scene.render.image_settings.file_format = 'PNG'
        scene.render.filepath = str(target / f'{label}.png')
        scene.cycles.samples = 24
        side = np.array([-sin(angle), cos(angle), 0])
        horizontal = vertices @ side
        height = vertices[:, 2].max()
        span = max(height*1.16, np.ptp(horizontal)*1.39)
        obj.scale = (193/span,)*3
        center = Vector((0,0,height*96.5/span))
        # Rotate the figure on the stage so the camera stays in front of the sweep.
        obj.rotation_euler.z = -angle
        obj.location = Vector((0, -.5*(horizontal.min()+horizontal.max())*193/span, 0))
        cam.location = center+Vector((680, 0, 45))
        studio.aim(cam, center)
        cam.data.lens = 36*680/193
    return setup


for label, frame, angle in [("Frente",0,-.22), ("Dorso",0,2.82), ("Paso",16,-.65), ("Perfil",0,1.18)]:
    studio.render(107, sample=frame, setup=camera(label, angle))
