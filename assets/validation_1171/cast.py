"""Editable portrait studies from the author's meeting scene, 00:07.75."""

from pathlib import Path
from math import pi, tau, cos, sin, radians, exp, sqrt
import sys
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_1169"))
import studio
import captain as c
from captain import X, Y, Z, material, bead, cable, smooth, rings, path, rim, bodypiece, band, U

out = HERE.parents[1] / "build/cast1171"
out.mkdir(parents=True, exist_ok=True)
studio.OUT = out
for obj in studio.body:
    obj.hide_render = True
    obj.hide_set(True)
c.arm = studio.rig
c.palette()
for name, color in {
    "Porcelain": "c18260",
    "Violet": "8b5b90",
    "VioletShadow": "472044",
    "Ochre": "99654c",
    "Wine": "621222",
    "Scarlet": "ab1724",
    "Copper": "65101e",
    "SilverHair": "d1c4bc",
    "Frost": "f4eadd",
    "Shadow": "6b605f",
    "Cream": "ead8b1",
    "Teal": "0e4050",
    "Petrol": "092936",
    "Habit": "241f25",
    "Leaf": "36502e",
    "Fur": "53301e",
    "Fawn": "815233",
    "Muzzle": "a3724b",
    "DarkFur": "321f18",
    "EyeGold": "db913d",
    "Nose": "241716",
}.items():
    material(
        name,
        color,
        0.01,
        0.58,
        4.7,
        0.15,
        0.124 if name in ("Ochre", "Violet", "Porcelain", "Cream") else 0.34,
    )
material("Quartz", "56d4ff", 0.38, 0.19, 2.6, 0.13)
p = c.materials["Quartz"].node_tree.nodes.get("Principled BSDF")
p.inputs["Emission Color"].default_value = (0.032, 0.43, 0.92, 1)
p.inputs["Emission Strength"].default_value = 1.3


def k(mat):
    return ("chest", mat)


def line(mat, pts, r, width=1, steps=4, axis=None):
    cable(k(mat), smooth(pts, steps), r, 9, wide=width, axis=axis)


def lock(pts, r, mat, hi):
    p = smooth(pts, 5)

    def shape(t):
        return r * (0.57 + 0.58 * sin(pi * t) ** 0.6) * (1.0 - t**3) ** 0.8

    cable(k(mat), p, shape, 12, axis=X)
    for j in range(9):
        a = tau * j / 9
        curve = []
        for i, v in enumerate(p):
            t = i / (len(p) - 1)
            direction = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
            u = (X - X.dot(direction) * direction).normalized()
            w = direction.cross(u)
            angle = a + 0.29 * sin(6 * t)
            curve.append(v + (u * cos(angle) + w * sin(angle)) * (1.02 * shape(t) + U(-0.05, 0.05)))
        cable(k(hi if j % 3 == 1 else mat), curve, lambda t: 0.055 + 0.033 * sin(pi * t), 5)


def portrait(role):
    mage = role == "Caella"
    old = role == "Argento"
    exile = role == "Ronnie"
    tone = "Violet" if exile else ("Ochre" if old else "Porcelain")
    crease = "VioletShadow" if exile else "Lid"
    head = studio.head.copy()
    head.data = studio.head.data.copy()
    head.data.materials.clear()
    head.data.materials.append(c.materials[tone])
    bpy.context.scene.collection.objects.link(head)
    head.hide_render = False
    head.hide_set(False)
    for v in head.data.vertices:
        x, y, z = v.co

        def g(d, h, a, b):
            return exp(-(((abs(y) - d) / a) ** 2) - ((z - h) / b) ** 2) * max(0, min(1, (x - 1.6) / 4.5))

        v.co.x += (0.18 if mage else 0.67) * g(3, 157.3, 2.55, 1.18) + (0.2 if mage else 0.58) * g(
            4.1, 153.6, 1.6, 1.2
        )
        v.co.x += (0.58 if old else (-0.46 if mage else 0.19)) * g(0, 151.5, 1.2, 2)
        v.co.x -= (1.04 if old else (0.56 if exile else 0.034)) * g(4.2, 150.2, 1.63, 1.8)
        v.co.y *= 1 - (0.144 if mage else 0.135) * g(3.4, 146.5, 4.9, 3.91)
        v.co.z -= (0.043 if mage else 0.43) * g(1.57, 157.4, 1.22, 0.92)
        v.co.z -= (0.46 if old else 0.11) * g(2.26, 147.8, 0.89, 0.78)
        if old:
            v.co.z -= 0.28 * g(0.5, 151.6, 1.36, 1.36)
        if mage:
            v.co.z += 1.62 * g(0.06, 143.2, 4.8, 2.7)
        if mage:
            v.co.x -= 0.47 * g(0, 149.8, 1.49, 3.18)
            v.co.y *= 1 - 0.038 * g(3.7, 150, 3.4, 4)
        if old:
            v.co.x += 0.28 * g(0, 153, 1.06, 2.73)
    sub = head.modifiers.new("Portrait", "SUBSURF")
    sub.levels = sub.render_levels = 2
    head.data.polygons.foreach_set("use_smooth", [True] * len(head.data.polygons))
    bpy.context.view_layer.update()
    tree = BVHTree.FromObject(head, bpy.context.evaluated_depsgraph_get())
    c.objects.append(head)

    def pt(y, z, o=0.0):
        p = tree.ray_cast(V((24, y, z)), -X)[0]
        return V(((p.x if p else 3) + o, y, z))

    bodypiece("chest", tone, [(135, 7.3, 7.4), (143, 5.47, 5.86), (152, 5.2, 5.8)])
    for s in (-1, 1):
        eye = V((6.39, s * 3.14, 155.91))
        bead(k("Enamel"), eye, (1.52, 1.61, 1.59), X, 32, 20)
        p = eye + V((1.56, -s * 0.062, 0.061))
        bead(k("Sable"), p, (0.624, 0.624, 0.082), X, 24, 9)
        bead(k("EyeGold" if exile else "Amber"), p + 0.041 * X, (0.483, 0.484, 0.071), X, 24, 9)
        bead(k("Pupil"), p + 0.09 * X, (0.253, 0.253, 0.055), X, 24, 9)
        for sign in (-1, 1):

            def eyelid(t):
                y = 2.0 + 2.29 * t
                z = 155.79 + 0.248 * t + (0.378 if sign > 0 else -0.391) * sin(pi * t)
                return V((6.39 + sqrt(2.56 - (y - 3.14) ** 2 - (z - 155.89) ** 2), s * y, z))

            cable(
                k("Sable" if sign == 1 else crease),
                path(eyelid, 24),
                lambda t: 0.027 + (0.092 if sign == 1 else 0.037) * sin(pi * t),
                7,
            )

        def brow(t):
            y = s * (1.05 + 4.49 * t)
            z = (157.32 if mage else 156.71) + (0.3 if mage else 1.07) * t + 0.34 * sin(pi * t)
            return pt(y, z, 0.114)

        cable(
            k("Shadow" if old else "Sable"),
            path(brow, 20),
            lambda t: (0.148 if mage else 0.328) * (1 - t) ** 0.39,
            10,
            wide=1.38,
            axis=X,
        )
        for i in range(20):
            start = i / 22
            cable(
                k("SilverHair" if old else "Umber"),
                [brow(start) + X * 0.19 - Z * 0.12, brow(start + 0.07) + X * 0.19 + Z * 0.12],
                0.028,
                5,
            )
        if not mage:
            for y, z, d, h in [
                (1.61, 155.17, 2.63, -0.48),
                (0.26, 159.3, 0.67, -1.68),
                (4.52, 155.79, 1.18, -0.24),
            ] + (
                [
                    (0.04, 160.27, 3.86, 0.14),
                    (0.05, 161.28, 3.4, 0.25),
                    (0.02, 162.15, 2.37, 0.16),
                    (1.38, 150.81, 1.62, -3.51),
                    (1.99, 154.56, 2.22, -0.53),
                    (4.29, 153.47, 1.13, -2.62),
                    (1.79, 147.96, 0.81, -1.81),
                    (4.18, 155.37, 1.61, -0.7),
                ]
                if old
                else []
            ):
                curve = path(lambda t: pt(s * (y + d * t), z + h * t - 0.15 * sin(t * pi), -0.014), 16)
                cable(k("Line" if old else crease), curve, lambda t: 0.048 * sin(t * pi) ** 0.49, 6)
                if old:
                    cable(k(tone), [p - Z * 0.162 for p in curve], lambda t: 0.107 * sin(t * pi) ** 0.51, 7)
        if not old:
            # A helix, recessed concha and tapered tip remain visible outside hair or hood.
            base = V((2.71 if exile else 5.54, (6.91 if exile else 6.15) * s, 153.41))
            tip = V((-0.76 if exile else 4.17, (14.34 if exile else 15.99) * s, 160.26))
            if mage:
                base += V((0.83, 1.04 * s, 0.41))

            def ear(t, a):
                center = base.lerp(tip, t) + V((0.66 if exile else 1.86 * sin(pi * t), 0, 0.64 * sin(t * pi)))
                r = (1.74 if exile else 1.43) * (1 - t**1.45)
                return center + r * (V((0.66, 0, 0)) * cos(a) + V((0, -0.77 * s, 0.81)) * sin(a))

            rings(k(tone), [[ear(j / 26, i * tau / 20) for i in range(20)] for j in range(27)])
            for a in [-0.88, 0.88]:
                cable(k(tone), path(lambda t: ear(t, a), 25), lambda t: 0.34 * (1 - t) ** 0.6, 9)
            cable(
                k(crease),
                path(lambda t: ear(0.061 + 0.75 * t, 0), 22),
                lambda t: 0.48 * (1 - t) ** 0.88,
                10,
                wide=1.54,
                axis=X,
            )
        if mage:
            lock(
                [
                    (8, s * 0.3, 164.27),
                    (9.11, s * 3.2, 162.43),
                    (8.74, s * 5.43, 158.52),
                    (7.16, s * 5.77, 151.45),
                ],
                1.06,
                "Chestnut",
                "Umber",
            )
    if not mage:
        hair(old)
    lip = path(lambda t: pt(4.71 * t - 2.355, 148.06 - 0.18 * abs(2 * t - 1) ** 1.8, 0.05), 37)
    cable(k(crease if mage else "Line"), lip, lambda t: 0.074 * sin(t * pi) ** 0.4, 7)
    if mage:
        for h in [-0.144, 0.151]:
            cable(
                k("Lid"),
                path(lambda t: pt(4.1 * t - 2.05, 148.03 + h - 0.13 * abs(2 * t - 1) ** 1.8, 0.032), 27),
                lambda t: 0.144 * sin(t * pi) ** 0.73,
                8,
            )


def hair(old):
    mat = "SilverHair" if old else "Scarlet"
    shade = "Shadow" if old else "Copper"

    def cap(a, t):
        b = t * (1.107 + 0.43 * (1 - cos(a)) + 0.32 * sin(a) ** 2)
        return V((-1.55 + 10.57 * cos(a) * sin(b), 9.1 * sin(a) * sin(b), 158.35 + 11.66 * cos(b)))

    rings(k(shade), [[cap(i * tau / 64, j / 25) for i in range(64)] for j in range(1, 26)])
    bead(k(shade), (-7.18, 0, 150.54), (6.46, 9.64, 14.31), n=28, m=16)
    for s in (-1, 1):
        for i in range(18):
            t = i / 17
            x = 8.58 - 16.43 * t
            z = 158.67 + 11.61 * sqrt(max(0, 1 - ((x + 1.31) / 10.69) ** 2))
            y = (9.18 + U(-0.76, 0.76)) * s
            p = U(-0.66, 0.69)
            if old:
                pts = [
                    (x, 0, z - 0.67),
                    (x + 0.47, s * 3, z + 0.12 + p),
                    (x + 0.65, s * 6.77, z - 2.76),
                    (x - 1.22, y, 158.4 + p),
                    (x - 1.65, y, 152.36),
                    (x - 0.36 + p * 1.14, y * 1.12, 146.48 + p),
                    (x + 2.59, y * (1.24 + 0.16 * p), 141 + p),
                    (x + 3.86 + p, y * 1.02, U(126.48, 137.31)),
                ]
            else:
                pts = [
                    (x, -0.9, z - 0.92),
                    (x + 0.35, s * 2.96, z + 0.36),
                    (x - 0.37, s * 6.41, z - 1.08),
                    (x - 4.26, y, 161.4),
                    (x - 7.14, y, 155.4),
                    (x - 9.74, y, 147.73),
                    (x - 11.69, y * 1.24, 139.71),
                    (x - 15.23, y * 0.92, U(127.71, 136.79)),
                ]
            lock(pts, U(0.78, 1.36), mat if i % 4 else shade, shade if i % 4 else mat)
        if not old:
            for i in range(6):
                h = U(-0.86, 0.72)
                lock(
                    [
                        (7.51, 6 * s, 159 + h),
                        (4.14, 8.55 * s, 158.39 + h),
                        (0.96, s * 9.28, 155.16 + h),
                        (1.11, s * 9.79, 150.53 + h),
                        (5.61, s * 8.87, 144.78 + h),
                        (12.7, s * (8.68 + h), 137.88),
                        (11.92, s * (7.68 + h), U(123, 130)),
                    ],
                    1.079,
                    "SilverHair" if i % 3 else "Shadow",
                    "Frost",
                )
    if not old:
        lock(
            [
                (8.47, -0.12, 164.2),
                (10.43, -3.36, 164.13),
                (9.46, -6.31, 160.12),
                (8.88, -6.51, 154.76),
                (8.14, -5.24, 147.31),
            ],
            1.19,
            "Scarlet",
            "Copper",
        )


def coat(role, articulated=False):
    mat = {"Caella": "Cream", "Argento": "Habit", "Ronnie": "Wine", "Rulo": "Steel"}[role]
    r = {"Caella": 0.79, "Argento": 0.94, "Ronnie": 0.91, "Rulo": 1.18}[role]
    bodypiece(
        "chest",
        mat,
        [
            (109, 10.87 * r, 16.96 * r),
            (120, 12.48 * r, 19.27 * r),
            (129, 13.6 * r, (17.1 if role == "Caella" else 21.68) * r),
            (136, 11.4 * r, (16.3 if role == "Caella" else 22.51) * r),
            (139, 8.54 * r, (14.5 if role == "Caella" else 20.42) * r),
            (144, 7.03 * r, 8.57 * r),
        ],
        n=88,
        flute=0.018,
        number=17,
    )
    for s in (-1, 1):
        if articulated:
            continue
        if role == "Caella":
            bead(k("Cream"), (0.5, s * 12.47, 118.6), (4.25, 3.85, 10.21), n=27, m=14)
            continue
        bodypiece(
            "chest",
            mat,
            [
                (109, 6.89 * r, 6.2 * r),
                (115, 7.25 * r, 6.82 * r),
                (125, 8.21 * r, 7.81 * r),
                (131, 8.43 * r, 8.13 * r),
                (136, 7.72 * r, 7.16 * r),
                (139, 4.11 * r, 4.34 * r),
            ],
            (1.82, 23.84 * s * r),
            (-0.081, -0.137 * s * r),
            n=52,
            flute=0.038,
        )
    if role == "Argento":
        band("chest", "Habit", 143, 6.24, 7.41, 7.65, trim="Cord")
        for s in (-1, 1):

            def panel(u, t):
                return V(
                    (
                        11.35 + 2.86 * sin(pi * t) - 3.62 * t**7 - 1.45 * u * u + 0.31 * sin(u * 3 * pi),
                        s * u * (9.71 + 1.2 * t),
                        109 + 30.92 * t + 3.58 * t * u * u,
                    )
                )

            rings(
                k("Cream"),
                [path(lambda t: panel(i / 25, t), 44) for i in range(26)],
                caps=False,
                periodic=False,
            )
            for u in [0.88, 0.99]:
                cable(k("Cord"), path(lambda t: panel(u, t) + 0.14 * X), 0.19)
        c.sun("chest", (14.35, 0, 123), X, 7.37, "Brass", 12)
        for z in (138.1, 136.44):
            line(
                "Brass",
                [
                    (6.38, -8.2, 143),
                    (12.13, -5.2, 139.82),
                    (13.48, 0, z - 3.49),
                    (12.13, 5.2, 139.82),
                    (6.38, 8.2, 143),
                ],
                0.146,
            )
    if role == "Ronnie":

        def collar(a, t):
            return V(
                (
                    (7.99 + 1.39 * t) * cos(a),
                    (8.13 + 1.48 * t) * sin(a),
                    139.74 + t * (8.91 - 5.43 * max(0, cos(a)) ** 9),
                )
            )

        rings(k("Wine"), [[collar(i * tau / 68, j / 13) for i in range(68)] for j in range(14)], caps=False)
        for t in [0.96, 0.856]:
            rim(k("Cord"), lambda a: collar(a, t), 0.127)
        line(
            "Copper",
            [
                (10.29, 1.41, 109),
                (11.82, 1.41, 120),
                (12.76, 1.41, 129),
                (10.61, 1.41, 136),
                (8.13, 1.41, 143.5),
            ],
            0.21,
        )
        for z, x in [(111, 10.42), (117, 11.27), (123, 11.96), (129, 12.72), (135, 11.08), (141, 8.77)]:
            bead(k("Brass"), (x, 0, z), (0.87, 0.93, 0.62), X, 20, 10)
            bead(k("Gilt"), (x + 0.53, 0, z), 0.31)
    if role == "Caella":
        hood(articulated)


def hood(articulated=False):
    # The opening pulls forward at the brow and sweeps behind the nape.
    def opening(a, t):
        b = cos(a)
        w = sin(a)
        front = V((7.39 + 5.86 * b * b + 1.49 * b, 8.36 * w * (1.06 - 0.08 * b), 152.94 + 15.18 * b))
        peak = V((-21.04, 0, 168.14))
        t0 = t**1.78
        p = front.lerp(peak, t0)
        p.x -= 13.43 * t * (1 - t0)
        p.y += w * ((3.64 + 1.11 * sin(5 * a + t)) * sin(t * pi) + 1.12 * t)
        p.z += (5.67 * b - 1.74) * sin(t * pi) + 1.89 * sin(3 * a) * t * (1 - t)
        p.z -= 14.72 * max(0, t - 0.64) * (1 - b)
        if articulated:
            # Close the hood at the nape when viewed from the back.
            p.y -= 1.12 * w * t**4
            p.z -= 5.2992 * b * t**4
        return p

    def cloth(mat):
        return ("head", mat) if articulated else k(mat)

    rings(cloth("Teal"), [[opening(i * tau / 92, j / 40) for i in range(92)] for j in range(41)], caps=False)
    for t, m, r in [(0, "Cord", 0.26), (0.042, "Petrol", 0.264), (0.064, "Teal", 0.29)]:
        rim(cloth(m), lambda a: opening(a, t), r, 96)
    bead(cloth("Petrol"), (-3.42, 0, 154.1), (9.7, 9.35, 14.8), n=32, m=24)
    for s in [] if articulated else [-1, 1]:

        def fall(u, t):
            a = s * (0.32 + 0.36 * t + u * 2.54)
            w = 1 + 0.044 * cos(18 * u + 1.3 * t) + 0.033 * sin(29 * u - t)
            return V(
                (
                    (8.33 + 6.31 * sin(pi * t) ** 1.53) * cos(a) * w,
                    (10.22 + 16.24 * t**0.87) * sin(a) * w,
                    142.53 - 33.53 * t,
                )
            )

        rings(k("Teal"), [path(lambda u: fall(u, i / 39), 76) for i in range(40)], caps=False, periodic=False)
        cable(k("Cord"), path(lambda t: fall(0, t)), 0.23)

    def shawl(a, t):
        w = 1 + 0.075 * sin(21 * t + 2 * sin(2 * a)) + 0.028 * cos(9 * a + 7 * t)
        return V(
            (
                (15.51 - 2.78 * t) * cos(a) * w,
                (18.71 - 5.86 * t) * sin(a) * w,
                134.33 + 11.87 * t - 4.18 * cos(a) + 1.46 * sin(2 * a + 3 * t),
            )
        )

    rings(k("Teal"), [[shawl(i * tau / 92, j / 39) for i in range(92)] for j in range(40)], caps=False)
    for t in [0, 1]:
        rim(k("Cord"), lambda a: shawl(a, t), 0.177, 84)
    c.rosette("chest", (16.26, 0, 133.84), X, 2.31)
    if not articulated:
        wand()


def wand():
    p = V((16.55, -15.96, 143))
    line("Oak", [p - Z * 34, p - Z * 14 + X, p - Z * 7, p - Z * 3], 0.97)
    for s in [-1, 1]:
        cable(
            k("Brass"), path(lambda t: p + V((1.21 * cos(t * 9), 1.54 * s * sin(t * 9), -17 + 13 * t))), 0.29
        )
        line(
            "Oak",
            [p - Z * 7, p + V((0.54, 2.56 * s, -3.71)), p + V((0.12, 3.06 * s, 0.12))],
            lambda t: 0.84 * (1 - t) ** 0.54,
        )
    c.lathe(k("Quartz"), p, Z, [(-5.33, 0.04), (0.63, 3.19), (1.13, 3.05), (7.76, 0.04)], 6)


def ucumar(articulated=False):
    def fur(color, center, size, ax=Z):
        bead(k(color), center, size, ax, 32, 17)

    fur("DarkFur", (-4, 0, 147), (16.49, 17.47, 15))
    fur("Fur", (1.46, 0, 156), (14.79, 14.38, 14.07))
    fur("Fur", (6.74, 0, 152.65), (10.42, 12.58, 10.64))
    fur("DarkFur", (11.68, 0, 148.42), (9.02, 7.86, 5.18))
    fur("Muzzle", (14.86, 0, 151.43), (9.71, 6.66, 5.49))
    fur("Fawn", (14.71, 0, 153.69), (8.78, 5.31, 4.62))
    fur("Nose", (23.09, 0, 153.36), (2.61, 4.12, 2.49))
    for s in [-1, 1]:
        fur("Sable", (25.19, s * 1.87, 153.61), (0.57, 1.12, 0.56))
        line(
            "Nose",
            [
                (22.91, 0, 148.8),
                (21.68, s * 3.17, 148.61),
                (18.21, s * 5.74, 148.33),
                (14.01, s * 7.36, 149.64),
            ],
            0.29,
        )
        fur("DarkFur", (1.43, s * 11.76, 166.91), (3.47, 4.19, 4.48))
        fur("Fawn", (3.06, s * 12.41, 167.53), (2.53, 3.89, 4.09))
        fur("Nose", (4.49, s * 12.85, 167.54), (1.64, 2.69, 2.82))
        fur("DarkFur", (12.24, s * 7.68, 157.75), (2.74, 3.01, 2.26))
        fur("Nose", (14.46, s * 7.37, 157.41), (1.34, 2.04, 1.37))
        fur("EyeGold", (15.59, s * 7.18, 157.34), (0.39, 0.93, 0.68))
        fur("Pupil", (15.94, s * 7.19, 157.32), (0.21, 0.42, 0.52))
        line(
            "Fur",
            [
                (15.57, s * 3.91, 157.81),
                (15.26, s * 6.82, 159.12),
                (13.51, s * 9.9, 160.57),
                (9.37, s * 12.49, 160.63),
            ],
            lambda t: 0.34 + sin(pi * t) ** 0.5,
            1.11,
        )

        def tuft(start, finish, radius, tone):
            d = finish - start
            line(
                tone,
                [start, start + d * 0.37 + V((0.28, s * 0.16, 0.34)), finish],
                lambda t: radius * (1 - t**1.29),
                0.68,
                2,
            )

        for j in range(1750):
            a = U(-1.33, 1.36)
            h = U(-0.81, 1.47)
            p = V((1.46 + 14.79 * sin(a) * cos(h), s * 14.38 * cos(a) * cos(h), 156 + 14.07 * sin(h)))
            if p.x > 10.36 and p.z < 159.61:
                continue
            n = (p - V((1.46, 0, 156))).normalized()
            length = U(0.82, 1.41)
            vec = (V((-3, s * 1.03, -3.34 + 2.75 * sin(h))) + n * 1.62) * length
            m = c.rand.choice(["Fur"] * 9 + ["Fawn"] * 2 + ["DarkFur"] * 3)
            tuft(p - 0.95 * n, p + vec, 0.425, m)
        for j in range(670):
            a = U(-1.27, 1.49)
            h = U(-1.33, 0.59)
            n = V((sin(a) * cos(h), s * cos(a) * cos(h), sin(h)))
            p = V((-4, 0, 147)) + n * 16.48
            m = c.rand.choice(["Fur", "DarkFur", "DarkFur", "DarkFur"])
            tuft(p - 1.13 * n, p + V((-3, 1.58 * s, -4.77)) + n * 1.23, 0.56, m)
        for j in range(560):
            t = U(0, 1)
            h = U(0, 1)
            p = V((13.33 + 2.85 * cos(t * pi * 0.57), s * (3.33 + t * 8.17), 157.27 + 3.13 * t + h * 1.27))
            m = c.rand.choice(["Fur", "DarkFur", "Fur"])
            tuft(p - V((1, 0, 0)), p + V((-1.36, 2.44 * s, 0.96)), 0.252, m)
        for j in range(1610):
            a = U(0.09, 1.83)
            h = U(-0.21, 1.57)
            n = V((sin(a) * cos(h), s * cos(a) * cos(h), sin(h)))
            p = V((1.46, 0, 156)) + V((n.x * 14.79, n.y * 14.38, n.z * 14.07))
            if p.z < 160:
                continue
            m = c.rand.choice(["Fur"] * 10 + ["DarkFur"] * 4 + ["Fawn"])
            tuft(p - 0.32 * n, p + 0.6 * n + V((-1.44, 1.03 * s, 0.57)), 0.186, m)
        for j in range(1030):
            a = U(0.19, 1.41)
            h = U(-1.51, 0.53)
            n = V((sin(a) * cos(h), s * cos(a) * cos(h), sin(h)))
            p = V((6.74, 0, 152.65)) + V((n.x * 10.42, n.y * 12.58, n.z * 10.64))
            m = c.rand.choice(["Fur"] * 10 + ["DarkFur"] * 4 + ["Fawn"])
            tuft(p - 0.5 * n, p + n * 0.76 + V((-2.26, 1.46 * s, -1.36)), 0.294, m)
        for j in range(3):

            def shell(a, t):
                r = (12.19 + 0.94 * j) * sqrt(max(0.04, 1 - 0.95 * t * t)) * (1 + 0.021 * cos(9 * a))
                return V(
                    (
                        r * cos(a),
                        s * (28.11 - 1.34 * j) + r * sin(a),
                        116.72 + 5.14 * j + 14.7 * t - s * 2.61 * sin(a) * (1 - t),
                    )
                )

            def shoulder(label):
                if not articulated:
                    return k(label)
                return ("upper_arm.L" if s > 0 else "upper_arm.R", label)

            rings(shoulder("Steel"), [path(lambda u: shell(u * tau, i / 20), 72, True) for i in range(21)])
            for t, m, b in [(0, "Brass", 0.46), (0.051, "Edge", 0.231), (0.14, "Gunmetal", 0.216)]:
                rim(shoulder(m), lambda a: shell(a, t), b, 72)
            for i in range(15):
                bead(shoulder("Brass"), shell(i * tau / 15, 0.235), 0.362)

    def sash(t, u):
        return V(
            (
                15.72 + 1.35 * sin(pi * t) - 4.17 * (2 * t - 1) ** 2 - 0.44 * cos(4 * pi * u),
                -18.28 + 35.58 * t,
                138.79 - 28.71 * t + 6.74 * (u - 0.5),
            )
        )

    rings(k("Leaf"), [path(lambda t: sash(t, i / 24), 52) for i in range(25)], caps=False, periodic=False)
    for i in [0, 1]:
        cable(k("Cord"), path(lambda t: sash(t, i)), 0.184)
    if not articulated:
        poleaxe()


def poleaxe():
    staff = V((-11, 26.1, 145))
    shaft = V((-0.15, 0.39, 1)).normalized()
    c.lathe(k("Oak"), staff, shaft, [(-35, 1.6), (18, 1.49)], 18)
    c.lathe(k("Steel"), staff, shaft, [(12, 2.34), (22, 2.46), (25, 1.68), (33, 1.83), (40, 0.014)], 24)
    for i in [13, 21, 31]:
        c.loop(k("Brass"), staff + shaft * i, 2.23, 0.29, shaft)
    for j in range(2):

        def axe(t, u):
            return (
                staff
                + shaft * (13.11 + u * 8.69 + (u - 0.5) * t * t * 10)
                + Y * (16.74 * t - 1.51 * (2 * u - 1) ** 2)
                + X * ((1 - t * 0.87) * (-1 if j else 1))
            )

        rings(k("Steel"), [path(lambda t: axe(t, u / 20), 25) for u in range(21)], caps=False, periodic=False)
        for t in [0.87, 0.99]:
            cable(k("Edge"), path(lambda u: axe(t, u)), 0.212)


def make(name):
    first = len(c.objects)
    if name != "Rulo":
        portrait(name)
    coat(name)
    if name == "Rulo":
        ucumar()
    c.assemble()
    batch = c.objects[first:]
    for ob in batch:
        ob.name = name + " | " + ob.name
        for mod in list(ob.modifiers):
            if mod.type == "ARMATURE":
                ob.modifiers.remove(mod)
        if ob.data.materials[0].name == "Quartz":
            ob.data.polygons.foreach_set("use_smooth", [False] * len(ob.data.polygons))
    return batch


names = ["Caella", "Argento", "Ronnie", "Rulo"]
cast = {}
for name in names:
    if name in studio.args or "all" in studio.args:
        cast[name] = make(name)
        for ob in cast[name]:
            ob.hide_render = True
pixel = 680 if "draft" in studio.args else 1250
for name, batch in cast.items():
    for ob in batch:
        ob.hide_render = False
    studio.picture(
        name,
        {"Caella": -29, "Argento": -16, "Ronnie": 26, "Rulo": 39}[name],
        145 if name != "Rulo" else 147,
        72 if name != "Rulo" else 78,
        73 if name != "Rulo" else 93,
        pixel,
        0.066,
        2,
    )
    for ob in batch:
        ob.hide_render = True
if len(cast) == 4:
    for name, y, a in zip(names, [-99, -43, 16, 79], [53, 17, -24, -42]):
        for ob in cast[name]:
            ob.hide_render = False
            ob.location.y += y
            ob.rotation_euler.z = radians(a)
    studio.lamp("Side fill", (74, 114, 213), 241000, 134, (0.93, 0.69, 0.49), (1, 91, 148))
    studio.picture("Meeting", 0, 145, 86, 293, pixel, 0.058, 3)
    if "save" in studio.args:
        import exchange

        exchange.editable(out, c.objects, studio.rig, studio.cam, "Residentes")
