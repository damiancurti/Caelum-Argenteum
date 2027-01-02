"""Independent low guard for the #1169 review rig, in authoring centimetres."""

from pathlib import Path
import sys
from math import sin, cos
from mathutils import Vector as V
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "validation_1169"))
import studio
import captain as c
from captain import Y, Z, cable, bead, loop, smooth, lathe

OUT = studio.ROOT / "build/grip1176"
SWORD = V((2.19, -30.91, 81.86))
EDGE = V((0.696, -0.33, -0.69)).normalized()
SHIELD = V((6.21, 30.31, 81.84))
NORMAL = V((0.494, 0.742, -0.455)).normalized()
HANDLE = V((-0.773, 0, 0.634)).normalized()
HANDLE = (HANDLE - NORMAL * HANDLE.dot(NORMAL)).normalized()


def glove(side, centre, along, dorsal):
    # Each finger curls around the same local axis as its handle.
    bone = "hand.L" if side > 0 else "hand.R"
    u = (dorsal - along * along.dot(dorsal)).normalized()
    t = (along.cross(u) if side < 0 else u.cross(along)).normalized()
    if side > 0 and t.z > 0:
        t = -t

    def point(h, a, b):
        return centre + h * along + a * u + b * t

    def key(mat):
        return (bone, mat)

    wrist = V((3, 29 * side, 90.6))
    rear = point(-0.37, 2.38, -2.11)
    cable(key("Glove"), smooth([wrist, wrist.lerp(rear, 0.58), rear]), lambda x: 4.41 - 0.61 * x, 16)
    bead(key("Glove"), rear, (3.68, 3.68, 4.71), along, 22, 14)
    for i in range(4):
        h = 3.43 - i * 2.29
        radius = [1.19, 1.25, 1.15, 1.02][i]
        d = 2.52 - (0.12 if side > 0 else 0) - i * 0.033

        def arc(a):
            return point(h - 0.105 * a, d * cos(a), d * sin(a))

        finger = [point(h, 2.17, -2.32), arc(0.02), arc(0.77), arc(1.41), arc(2.04), arc(2.69), arc(3.31)]
        cable(key("Hide"), smooth(finger, 3), lambda f: radius * (1 - 0.19 * f**3), 12)
        bead(key("Glove"), finger[-1], radius * 0.83)
        for j in [1, 2, 3, 4]:
            cable(
                key("Steel" if j < 4 else "Gunmetal"),
                [finger[j].lerp(finger[j + 1], 0.055), finger[j].lerp(finger[j + 1], 0.92)],
                radius * 1.064,
                12,
            )
        bead(key("Gunmetal"), arc(0.43) + 0.32 * u, 1.32 * radius)
        bead(key("Brass"), arc(0.43) + 1.68 * u, 0.25)
    cable(
        key("Hide"),
        smooth(
            [
                wrist.lerp(centre, 0.5),
                point(3.3, -2.15, -2.88),
                point(4.21, -3.07, -0.41),
                point(2.79, -3.7, 1.98),
                point(1.02, -2.48, 3.01),
            ]
        ),
        lambda f: 1.53 - 0.45 * f,
        14,
    )
    bead(key("Hide"), point(1.08, -2.44, 3.02), 1.13)
    cable(
        key("Gunmetal"),
        smooth([point(3.33, -2.18, -3.1), point(4.18, -3.1, -0.5), point(3.52, -3.5, 1.13)]),
        1.51,
        14,
    )
    bead(key("Gunmetal"), point(0, 5.48, -3.12), (2.81, 2.29, 4.54), along, 20, 12)
    for h in [-2.87, -0.94, 0.99, 2.92]:
        cable(
            key("Gunmetal"),
            smooth([point(h, 2.27, -5.14), point(h, 5.66, -4.62), point(h, 5.11, -1.4)]),
            1.08,
            12,
        )
    bead(key("Glove"), wrist, (4.68, 4.4, 2.34), Z, 20, 12)


def align_group(bone, old, new, rotation):
    for (label, mat), (verts, faces) in c.geometry.items():
        if label != bone:
            continue
        verts[:] = [tuple(new + rotation @ (V(p) - old)) for p in verts]


def armament(grip_center=SHIELD, outward=NORMAL, handle=HANDLE, dorsal=NORMAL):
    # Keep shield and blade designs. Construct the new fittings in grip space.
    c.weapons(with_handle=False)
    old = V((0.287, -0.322, -1)).normalized()
    rot = old.rotation_difference(EDGE).to_matrix()
    align_group("sword", V((5.84, -29.03, 86.28)), SWORD, rot)
    n0 = V((0.509, 0.86, 0.037)).normalized()
    oldcenter = V((5, 29, 86.34)) + 10.81 * n0
    centre = grip_center + 10.54 * outward
    align_group("shield", oldcenter, centre, n0.rotation_difference(outward).to_matrix())
    lathe(("shield", "Oak"), centre, outward, [(-2.53, 19.85), (-2.46, 20.13), (-2.13, 20.27)], 80)
    loop(("shield", "Brass"), centre - outward * 2.49, 19.54, 0.26, outward, 72)
    lathe(("shield", "Hide"), grip_center, handle, [(-6.75, 1.23), (6.75, 1.23)], 20)
    for s in [-1, 1]:
        p = grip_center + handle * 6.01 * s
        loop(("shield", "Gilt"), p, 1.29, 0.23, handle)
        cable(
            ("shield", "Brass"),
            smooth([p, p + outward * 3.07 + handle * 0.97 * s, p + outward * 9.48 + handle * 1.36 * s]),
            0.96,
            12,
        )
        bead(("shield", "Brass"), p + outward * 8.38 + handle * 1.36 * s, (2.32, 2.32, 0.79), outward)
    glove(-1, SWORD, EDGE, -Y)
    glove(1, grip_center, handle, dorsal)


def prepare(*shield_fit):
    rig = studio.rig
    for obj in studio.body:
        obj.hide_render = True
        obj.hide_set(True)
    c.arm = rig
    c.palette()
    c.face(studio.head)
    c.torso()
    for side in [-1, 1]:
        c.arms(side, with_hands=False)
        c.legs(side)
    c.skirt()
    c.cloak()
    armament(*shield_fit)
    c.assemble()
    c.groom()
    c.stance(rig, low_guard=True)
    return c.objects


def closeup(name, bone, point, angle):
    p = studio.rig.pose.bones[bone]
    center = p.matrix @ p.bone.matrix_local.inverted() @ point
    studio.view(angle, center.z, 31, 43, 650 if "draft" in studio.args else 970, -0.24, center.x)
    studio.cam.location.y += center.y
    studio.scene.render.filepath = str(studio.OUT / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def views(out):
    out.mkdir(parents=True, exist_ok=True)
    studio.OUT = out
    draft = "draft" in studio.args
    studio.picture("Domingo", 13, 86, 189, 182, 960 if draft else 1610, 0.04)
    closeup("Espada", "hand.R", SWORD, -122)
    closeup("Escudo", "hand.L", SHIELD, 174)
    studio.picture("Guardia", -57, 86, 196, 196, 820 if draft else 1300, 0.046, 9)


if __name__ == "__main__":
    items = prepare()
    views(OUT)
    if "save" in studio.args:
        import exchange

        exchange.save(OUT, items, c.materials)
