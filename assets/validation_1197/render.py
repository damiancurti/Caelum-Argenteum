"""Render the existing studio geometry at selected gallery frames in Blender."""
from math import cos, sin
from pathlib import Path
import sys
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'assets/validation_1186'))
import studio

target = root / 'build/clock1197'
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
        obj.location = Vector(side)*(-.5*(horizontal.min()+horizontal.max())*193/span)
        center = Vector((0,0,height*96.5/span))
        cam.location = center+Vector((cos(angle)*680, sin(angle)*680, 45))
        studio.aim(cam, center)
        cam.data.lens = 36*680/193
    return setup


for label, frame, angle in [('Frente', 0, -.43), ('Guardia', 268, -.35),
                            ('Golpe', 42, -1.08), ('Dorso', 0, 2.66)]:
    studio.render(91, sample=frame, setup=camera(label, angle))
