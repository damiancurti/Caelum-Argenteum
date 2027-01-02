"""Render both fitted human studies in Blender with the existing cast lighting."""

from pathlib import Path
import sys
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "assets/validation_1186"))
import studio

studio.folder = root / "build/heads1201/study"
studio.target = studio.folder / "views"
studio.target.mkdir(exist_ok=True, parents=True)


def camera(name, angle):
    def setup(scene, cam, obj, vertices):
        scene.render.resolution_x = scene.render.resolution_y = 560
        scene.render.filepath = str(studio.target / f"{name}.jpg")
        scene.cycles.samples = 12
        obj.rotation_euler.z = -angle
        obj.location = Vector((0, 0, 0))
        center = Vector((0, 0, 156)) * obj.scale.x
        cam.location = center + Vector((640, 0, 60))
        studio.aim(cam, center)
        cam.data.lens = 36 * 640 / (47 * obj.scale.x)
    return setup


args = sys.argv[sys.argv.index("--") + 1:]
indices = [int(arg) for arg in args if arg.isdigit()] or range(16)
for view, angle in enumerate((-0.57, -1.46, -2.82, 0)):
    for i in indices:
        studio.render(i, setup=camera(f"{i}-{view}", angle))
