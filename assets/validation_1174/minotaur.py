"""The original project trailer at 00:15.25 guides this standalone portrait study."""

from pathlib import Path
from math import sin, cos, pi, tau, exp
import sys
from mathutils import Vector as V

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_1169"))
import studio
import captain as c
from captain import X, Z, bead, bodypiece, cable, path, rim, rings, smooth, U

out = HERE.parents[1] / "build/minotaur1174"
out.mkdir(parents=True, exist_ok=True)
studio.OUT = out
for obj in studio.body:
    obj.hide_render = True
    obj.hide_set(True)
c.arm = studio.rig
c.palette()
for name, color, metal, rough in [
    ("Coal", "1a1214", 0.01, 0.61),
    ("Ruff", "271921", 0.03, 0.59),
    ("Russet", "482527", 0.01, 0.62),
    ("Ox", "522c2a", 0.01, 0.65),
    ("HideRed", "46171d", 0.08, 0.41),
    ("Snout", "322126", 0.05, 0.39),
    ("Horn", "594344", 0.13, 0.37),
    ("Striae", "261b21", 0.19, 0.41),
    ("Iron", "302631", 0.84, 0.39),
    ("Bronze", "955135", 0.78, 0.37),
    ("Gold", "e28e46", 0.79, 0.34),
    ("Heat", "fa2903", 0, 0.25),
    ("Core", "ffbc3f", 0, 0.2),
    ("Depth", "0d0709", 0, 0.69),
]:
    m = c.material(name, color, metal, rough, 2.4, 0.24, 0.47)
    if name in ("Heat", "Core"):
        bs = m.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Emission Color"].default_value = (
            (1, 0.024, 0.001, 1) if name == "Heat" else (1, 0.49, 0.045, 1)
        )
        bs.inputs["Emission Strength"].default_value = 8 if name == "Heat" else 15


def key(m):
    return ("chest", m)


def oval(m, p, r, w=Z):
    bead(key(m), p, r, w, 32, 18)


def curve(m, points, r, w=1.0):
    cable(key(m), smooth(points, 6), r, 12, wide=w, axis=X)


def tuft(p, q, w, m):
    d = q - p
    a = V((U(-0.4, 0.4), U(-0.4, 0.4), U(-0.45, 0.52)))
    cable(
        key(m),
        [p, p + d * 0.29 + a, p + d * 0.64 + a * 0.96 + X * 0.74, q],
        lambda t: w * (1 - t**1.4),
        6,
        wide=1.28,
    )


def horn(s):
    knots = [
        (-1, 10, 166),
        (-1.7, 17, 168),
        (-1.32, 25, 166.8),
        (-0.91, 32, 164.8),
        (1.82, 38.14, 165.91),
        (4.16, 40.92, 171),
        (5.8, 40.15, 177.9),
        (7.47, 37.11, 184.21),
        (9.31, 33.12, 188.1),
    ]
    centers = smooth([(x, y * s, z) for x, y, z in knots], 12)

    def radius(t):
        return 6.56 * (1 - t) ** 1.11 + 0.025

    def section(i, a):
        p = centers[i]
        tangent = (centers[min(i + 1, 96)] - centers[max(i - 1, 0)]).normalized()
        v = tangent.cross(X).normalized()
        u = v.cross(tangent)
        t = i / 96
        r = radius(t) * (
            1 + 0.026 * cos(9 * a + t * 4) + 0.021 * cos(16 * a + t * 9) + 0.038 * sin(t * 153 + a * 1.5)
        )
        return p + r * (u * cos(a) + v * sin(a))

    rings(key("Horn"), [[section(i, tau * j / 40) for j in range(40)] for i in range(97)])
    for i in range(4, 78, 3):
        rim(key("Striae"), lambda a: section(i, a), 0.17 * (1 - i / 96), 42)
    for j in range(16):
        cable(key("Striae"), [section(i, j * pi / 8 + 0.09 * sin(i / 18)) for i in range(4, 87)], 0.046, 5)
    for i in [8, 10]:
        rim(key("Bronze"), lambda a: section(i, a), 0.41, 46)
    for a in range(10):
        bead(key("Gold"), section(9, tau * a / 10), 0.34)
    for j in range(72):
        a = U(-2.62, 2.64)
        p = V((5.9 * cos(a), s * 13.58, 166 + 6.72 * sin(a)))
        tuft(p, p + V((U(0.23, 1.71), s * U(3, 5), U(-1.7, 2.1))), 0.93, "Ruff")


def muzzle():
    oval("Ruff", (-1.9, 0, 155), (17, 17.36, 20.17))
    oval("Russet", (6.59, 0, 154.14), (12.14, 13.12, 17.06))
    oval("Coal", (15.06, 0, 139.31), (9.55, 9.74, 7.34))
    oval("Ox", (15.92, 0, 150.94), (6.36, 7.73, 14.61), (-0.51, 0, 1))
    oval("Snout", (22.04, 0, 144.82), (6.61, 9.14, 4.96))
    oval("Coal", (21.23, 0, 139.35), (4.16, 8.07, 2.82))
    for s in [-1, 1]:
        oval("Snout", (23.63, s * 6.01, 144.44), (4.51, 4.02, 4.04))
        oval("Depth", (27.58, s * 5.26, 145.13), (1.39, 2.31, 1.67), (0, s * 0.44, 1))
        curve(
            "Ox",
            [
                (27.64, 2.63 * s, 143.19),
                (28.38, 4.13 * s, 146.04),
                (27.94, 6.48 * s, 146.86),
                (26.66, 8.76 * s, 144.56),
            ],
            lambda t: 0.62 * sin(t * pi) ** 0.52,
        )
        curve(
            "Depth",
            [
                (25.27, 0.03 * s, 139.76),
                (24.96, 4.84 * s, 139.38),
                (22.76, 7.13 * s, 139.21),
                (18.29, 8.46 * s, 141.04),
            ],
            0.39,
        )
        curve(
            "Russet", [(25.19, 0.04 * s, 139.15), (24.34, 4.83 * s, 138.96), (21.61, 7.24 * s, 139.05)], 0.31
        )
        c.lathe(key("Horn"), (23.11, s * 6.76, 138), Z, [(-0.2, 0.85), (0.7, 0.81), (3.23, 0.02)], 14)
        curve(
            "Ox",
            [
                (11.16, 13.61 * s, 157.83),
                (14.27, 10.61 * s, 154.21),
                (16.73, 8.06 * s, 148.02),
                (19.92, 7.54 * s, 143.84),
            ],
            lambda t: 2.65 * (1 - 0.51 * t),
        )
        # The emissive slits are enclosed by dark sockets and slanted bony brows.
        eye = V((16.13, 7.31 * s, 158.48))
        long = V((-0.39, 0.82 * s, 0.47)).normalized()
        oval("Depth", eye, (2.14, 2.17, 4.97), long)
        oval("Heat", eye + X * 1.94, (0.78, 0.83, 2.83), long)
        oval("Core", eye + X * 2.83, (0.24, 0.32, 1.07), long)
        curve(
            "Russet",
            [
                (17.34, 1.48 * s, 158.02),
                (17.04, 6.41 * s, 161.32),
                (13.03, 11.18 * s, 164.52),
                (6.84, 15.61 * s, 165.41),
            ],
            lambda t: 0.61 + 2.16 * sin(pi * t) ** 0.56,
        )
        curve(
            "Ox",
            [
                (16.86, 2.15 * s, 165.78),
                (18.34, 2.94 * s, 158.47),
                (20.61, 3.87 * s, 151.65),
                (23.76, 5.89 * s, 147.91),
            ],
            lambda t: 0.95 * sin(pi * t) ** 0.34,
        )
        curve(
            "Ruff",
            [(1.03, 13.05 * s, 158.31), (1.46, 19.44 * s, 160.22), (1.25, 27.67 * s, 158.99)],
            lambda t: 3.41 * (1 - t**2),
            1.31,
        )
        curve(
            "HideRed",
            [(4.23, 14.43 * s, 158.67), (4.14, 19.66 * s, 160.28), (2.42, 25.25 * s, 159.35)],
            lambda t: 1.09 * (1 - t),
            2,
        )
        for j in range(780):
            z = U(138, 161)
            a = U(0.62, 1.95)
            r = 16.54 * (1 - 0.21 * ((z - 155) / 16) ** 2)
            p = V((4.33 + r * cos(a), s * r * sin(a), z))
            if z > 154 and p.x > 12:
                continue
            tuft(
                p,
                p + V((U(-0.86, 2.77), s * U(2, 6.11), U(-8, -2.23))),
                U(0.48, 1.26),
                c.rand.choice(["Ruff", "Coal", "Russet", "Ruff"]),
            )
        for j in range(230):
            p = V((U(11, 21), s * U(0, 8.23), U(135, 138.83)))
            tuft(
                p,
                p + V((1.7, s * U(-1.3, 1.3), U(-14.63, -8.11) + abs(p.y) * 0.69)),
                0.91,
                c.rand.choice(["Coal", "Ruff", "Russet"]),
            )
        for j in range(340):
            x = U(-10, 13.6)
            p = V((x, s * U(0, 10.71), 171.67 - 0.029 * x * x + U(-1.71, 1.8)))
            tuft(
                p,
                p + V((-4.3, s * U(0.34, 3.79), U(2.4, 7.3))),
                U(0.73, 1.56),
                c.rand.choice(["Ruff", "Coal", "Ruff", "Russet"]),
            )
        horn(s)


def regalia(articulated=False):
    bodypiece(
        "chest",
        "Ox",
        [(95, 16, 23), (103, 17, 24), (114, 19, 28), (127, 20, 33), (135, 18, 29), (142, 11, 15)],
        n=80,
        flute=0.022,
    )
    for s in [-1, 1]:
        oval("Russet", (7.33, 12.41 * s, 119.88), (12.13, 15.78, 11.34))
        oval("Ruff", (-4, s * 22.46, 136), (18.76, 22.64, 12.62))
        bodypiece(
            ("upper_arm.L" if s > 0 else "upper_arm.R") if articulated else "chest",
            "Ox",
            [(107, 9.46, 9.57), (113, 10.64, 10.48), (127, 10.01, 9.79), (135, 10.31, 9.86)]
            if articulated
            else [(94.92, 9.46, 9.57), (104, 10.68, 10.29), (113, 10.64, 10.48), (127, 10.01, 9.79)],
            (1, s * 33.61),
            flute=0.031,
        )
        for j in range(3):

            def pos(a, t):
                r = (13.69 + j * 0.86) * (1 - 0.74 * t * t) * (1 + 0.033 * cos(a * 9))
                return V(
                    (
                        r * cos(a),
                        s * (35.19 - 1.14 * j) + r * sin(a),
                        112.38 + 4.14 * j + 14 * t - s * 2.34 * sin(a) * (1 - t),
                    )
                )

            def shoulder(label):
                if not articulated:
                    return key(label)
                return ("upper_arm.L" if s > 0 else "upper_arm.R", label)

            rings(shoulder("Iron"), [path(lambda t: pos(t * tau, i / 18), 62, True) for i in range(19)])
            for t, r in [(0, 0.44), (0.12, 0.21)]:
                rim(shoulder("Bronze"), lambda a: pos(a, t), r, 62)
            for i in range(15):
                bead(shoulder("Bronze"), pos(i * tau / 15, 0.22), 0.421)
        for j in range(1420):
            a = U(-0.71, 1.77)
            t = U(-0.52, 1.57)
            p = V(
                (-1.42 + 18.84 * cos(a) * cos(t), s * (22.46 + 22.34 * sin(a) * cos(t)), 136 + 13.11 * sin(t))
            )
            tuft(
                p,
                p + V((U(0.3, 3.8), s * U(3, 9), U(-10.89, -1.4))),
                U(0.6, 1.72),
                c.rand.choice(["Ruff", "Ruff", "Coal", "Coal", "Russet"]),
            )
        c.strap(
            "chest",
            lambda t: V(
                (
                    12.63
                    + 8.43 * sin(t * pi)
                    + 2.34 * exp(-(((t - 0.3) / 0.22) ** 2))
                    + 1.31 * s * exp(-(((t - 0.5) / 0.142) ** 2))
                    - 7.53 * t**6,
                    25 * s * (1 - 2 * t),
                    130.36 - 31.49 * t,
                )
            ),
            6.87,
            0.51,
        )
    c.band("chest", "HideRed", 99.3, 9.1, 19.7, 27.12, trim="Bronze")
    c.lathe(key("Iron"), (20.11, 0, 99.54), X, [(-1.61, 5.2), (-0.73, 6.31), (0.14, 6.32), (0.55, 5.71)], 8)
    rim(key("Bronze"), lambda a: V((20.76, 5.84 * cos(a), 99.54 + 5.84 * sin(a))), 0.39, 8)
    for s in [-1, 1]:
        curve(
            "Bronze",
            [(20.86, 0, 96.14), (21.12, 2.37 * s, 100.96), (21.16, 4.13 * s, 101.67), (21.12, 3 * s, 103.24)],
            0.48,
        )
        curve("Gold", [(20.91, 0, 97.36), (21.09, 1.06 * s, 100.06), (21.12, 0.11 * s, 100.73)], 0.189)
        for i in range(1040):
            a = U(1.58, 3.09)
            h = U(-0.59, 1.43)
            p = V((-4 + 18.76 * cos(a) * cos(h), s * (22.46 + 22.64 * sin(a) * cos(h)), 136 + 12.62 * sin(h)))
            tuft(
                p,
                p + V((-4.13, s * U(0.74, 5.12), U(-8.42, -3.4))),
                U(0.71, 1.26),
                c.rand.choice(["Ruff", "Coal", "Coal", "Russet"]),
            )
        for i in range(640):
            a = U(1.21, 3.14)
            h = U(-0.44, 1.44)
            p = V((-1.9 + 17 * cos(a) * cos(h), s * 17.36 * sin(a) * cos(h), 155 + 20.17 * sin(h)))
            tuft(
                p,
                p + V((-3.57, s * U(1.1, 3.3), U(-6.61, -3.2))),
                U(0.47, 1.06),
                c.rand.choice(["Ruff", "Coal", "Ruff", "Russet"]),
            )
        for i in range(108):
            a = U(0, 1)
            p = V((17.42 - 3.72 * a, 2.84 * s + 8.76 * s * a, 159.86 + 5.39 * a + U(0.04, 1.44)))
            tuft(
                p,
                p + V((0.12, s * U(2.33, 4.46), U(0.41, 2.37))),
                U(0.24, 0.46),
                c.rand.choice(["Ox", "Russet", "Russet"]),
            )


if __name__ == "__main__":
    muzzle()
    regalia()
    c.assemble()
    for obj in c.objects:
        obj.name = "Minotaur | " + obj.name
        obj.modifiers.clear()
    studio.scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.058, 0.043, 0.068, 1)
    studio.lamp("Embers", (59, 3, 87), 165000, 43, (1, 0.114, 0.039), (12, 0, 149))
    studio.lamp("Night", (-22, -83, 213), 335000, 41, (0.34, 0.55, 1), (6, 0, 157))
    studio.scene.view_settings.exposure = -1.49
    px = 756 if "draft" in studio.args else 1480
    studio.picture("Minotauro", -14, 141, 109, 123, px, 0.017, 4)
    studio.picture("Frente", 0, 141, 109, 123, px, 0.061, 4)
    studio.picture("Perfil", 61, 141, 109, 123, px, 0.062)
    if "save" in studio.args:
        import exchange

        studio.view(-14, 141, 109, 123, px, 0.017, 4)
        exchange.editable(out, c.objects, studio.rig, studio.cam, "Minotauro")
