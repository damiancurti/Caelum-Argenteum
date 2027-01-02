"""Build creature-specific rest meshes, joint chains and independent rehearsal tracks."""

from sculpt import Mesh, defaults, V, X, Y, Z, tilt, unit, np, sin, cos, tau, pi
from heads import horn
from orbits import socket
from anatomy import animal_head, animal_palette, section

# Hip height, trunk length and depth, neck reach, head height and head scale.
BODY = {
    "horse": (78, 85, 26, 35, 41, 1.37),
    "wolf": (59, 71, 17, 28, 15, 1.21),
    "cat": (46, 76, 16, 21, 11, 1.19),
    "bovine": (69, 93, 32, 27, 11, 1.83),
    "pig": (40, 68, 23, 22, 4, 1.34),
    "rat": (22, 65, 17, 16, 4, 1.01),
    "lizard": (23, 77, 20, 31, 8, 1.18),
    "sheep": (48, 74, 26, 25, 14, 1.24),
}


def joint(s, name, point, kind, parent="body", direction=1):
    s.sites[name] = (V(point, dtype=float), kind, parent, direction)
    s.set(name)


def crown(s, k, scale, center):
    s.offset = V(center, dtype=float)
    s.axes = np.eye(3) * scale
    if animal_head(s, k):
        return
    if k in ("monai", "nahuel", "fire", "peuchen"):
        length = 17
        start = len(s.parts)
        s.oval("Coat", (0, 0, 0), (13, 10, 8), n=64, h=42)
        s.path("Light", [(1, 0, -4), (length * 0.65, 0, -5), (length, 0, -4)], [8, 6, 4.67], 24, 22, 0.39, Y)
        s.path("Coat", [(1, 0, 0), (length * 0.64, 0, -1), (length, 0, -1)], [10, 7.3, 4.74], 24, 20, 0.48, Y)
        shells = s.parts[start:]
        for a in (-1, 1):
            socket(s, shells, V([6.7, 6.98 * a, 4.01]), V([0.4, 0.7 * a, 0.62]),
                   2, 1.32, slit=True, iris="Eye")
            s.oval("Dark", (length - 1, 2 * a, 1.1), (1.23, 0.91, 0.51))
            s.path(
                "Dark",
                [(1, a * 8, -3), (length * 0.54, a * 7, -3), (length, a * 4.62, -3)],
                [0.74, 0.61, 0.24],
            )
            for j in range(10):
                p = V([5 + (length - 5) * j / 10, (8.27 - j * 0.32) * a, -2.47])
                s.path("Bone", [p, p + [1, 0, -2.86]], [0.72, 0.02], 10)
            if k in ("monai", "fire", "peuchen"):
                horn(s, (1, 6 * a, 4), [(-4, 8 * a, 10), (-14, 11 * a, 15), (-24, a * 9, 17)], 2.78)
            if k == "peuchen":
                s.path("Bone", [(length - 3, a * 4, -2), (length - 4, a * 5, -10)], [1.38, 0.14])
        if k == "fire":
            for i in range(10):
                s.path(
                    "Light",
                    [(3 - i * 1.6, 0, 4), (-3 - i, 0, 11), (-6 - i * 1.9, 0, 16 + 4 * cos(i))],
                    [1.8, 2, 0.1],
                )
    else:
        raise ValueError(k)


def plume(s, start, end, width, material):
    a = V(start)
    b = V(end)
    u = unit(b - a)
    center = 0.47 * a + 0.53 * b + Z * 1.4
    s.path(
        material,
        [a, center, 0.23 * a + 0.77 * b, b],
        [width * 0.45, width, width * 0.81, 0.031],
        10,
        9,
        0.17,
        np.cross(u, Z) if abs(u[2]) < 0.97 else Y,
    )
    s.path("Light", [a + Z * 0.51, center + Z * 0.58, 0.1 * a + 0.9 * b], [0.19, 0.16, 0.035], 6, 6)


def wings(s, p, length, bat=False):
    for side in (-1, 1):
        root = V(p) + Y * side * 7
        joint(s, "wing" + str(side), root, "wing", "body", side)
        tip = root + V([-length * 0.56, side * length, 0.22 * length])
        elbow = root + V([3, 0.43 * length * side, 0.25 * length])
        s.path("Coat", [root, elbow, tip], [5, 3.11, 0.37], 15, 23)
        if bat:
            a = [root, elbow]
            for j in range(7):
                edge = tip - V([length * 0.49 * j / 6, side * length * 0.139 * j, 3 * j])
                a.append(edge)
                s.path("Dark", [elbow, edge], [1.34, 0.28])
            a.append(root - X * 17)
            q = np.array(
                [
                    [(1 - t) * elbow + t * v - Z * sin(pi * t) * 4 for v in a[2:]]
                    for t in np.linspace(0, 1, 16)
                ]
            )
            s.grid("Coat", q, False)
        else:
            for layer in range(3):
                for j in range(18):
                    t = j / 17
                    start = (
                        root * (1 - t)
                        + tip * t
                        + X * sin(t * pi) * length * 0.22
                        + Z * (sin(t * pi) * 5 + layer)
                    )
                    end = start + V(
                        [
                            -length * (0.64 - 0.16 * layer),
                            side * (0.26 * t - 0.085) * length,
                            -8 - 7 * t + layer * 4,
                        ]
                    )
                    plume(s, start, end, length * 0.052, ["Dark", "Light", "Coat"][layer])
        s.set("body")


def leg(s, a, front, p, height, kind, style):
    ox = style in ("horse", "bovine", "sheep", "pig")
    bird = style == "bird"
    name = ("fore" if front else "hind") + str(a)
    h = height
    p = V(p)
    knee = p + V([(-0.02 if front else 0.13) * h, 0, -0.43 * h])
    heel = p + V([(-0.013 if front else -0.14) * h, 0, -0.78 * h])
    r = (6.1 if ox else 4.4) if not bird else (2.44 if kind in ("rhea", "kelenken") else 1.71)
    if kind == "rat":
        knee[0] += -3 if front else 5
        heel[0] += -1 if front else -4
        r = 2.48 if front else 3.5
    if kind in ("hound", "maned", "guanaco"):
        r *= 0.78
    if style == "lizard":
        knee += Y * a * 15
        heel += Y * a * 13
        r = 5.26
    joint(s, name, p, "upper", "body", a if front else -a)
    s.path(
        "Dark" if kind == "maned" else "Coat",
        [p + Z * r, knee + Z * h * 0.16, knee],
        [r * 1.59, r * 1.62, r * 0.96],
        22,
        15,
    )
    s.oval("Coat", p, (r * 1.98, r * 1.57, r * 2.43))
    j = name + "hock"
    joint(s, j, knee, "lower", name, a if front else -a)
    foot = [heel[0] + h * 0.08, heel[1], max(2.68, r * 0.65)]
    m = "VelvetNose" if bird else "Dark" if kind in ("maned", "horse", "ram") else "Coat"
    s.path(m, [knee, (knee + heel) / 2, heel, foot], [r, r * 0.73, r * 0.69, r * 0.61], 16, 16)
    s.oval(m, knee, (r * 0.97, r * 0.95, r * 1.18))
    s.oval(m, heel, (r * 0.89, r * 0.79, r * 0.82))
    if kind in ("horse", "mule"):
        x, y, z = foot
        s.loft(
            "HornTip",
            [
                (x + 2, y, 0, 0.01, 0.01),
                (x + 2, y, 0, 7.51, 5.89),
                (x + 2, y, 0.72, 7.77, 6.05),
                (x + 0.71, y, z + 1.42, 6.42, 5.32),
                (x, y, z + 2.53, 5.1, 4.49),
                (x, y, z + 3.1, 0.1, 0.1),
            ],
            36,
        )
        s.oval("Dark", (x, y, z + 1.64), (5.49, 4.91, 2.69))
    elif kind == "rat":
        palm = V(foot) - Z * 1.08
        s.oval("Paw", palm + X * 2.56, (2.47, 2.17, 1.68))
        s.path("Paw", [heel, palm, palm + X * 3], [r * 0.71, r * 0.81, 1.52], 12, 9)
        count = 4 if front else 5
        for i in range(count):
            t = i - (count - 1) * 0.5
            tip = palm + V([9 - 1.27 * t * t, t * 2.44, -0.92])
            s.path(
                "Shell",
                [palm, palm + V([3, t * 1.48, -0.56]), tip - X + Z * 0.48, tip],
                [1.05, 0.81, 0.58, 0.39],
                9,
                11,
            )
            s.path("Tooth", [tip, tip + X * 0.82, tip + X * 1.61 - Z * 0.6], [0.42, 0.32, 0.017], 9, 6)
    elif ox:
        for d in (-1, 1):
            s.oval(
                "HornTip",
                V(foot) + [r * 0.54, d * r * 0.43, 0.01],
                (r * 1.27, r * 0.56, foot[2]),
                tilt(y=3, z=d * 4),
            )
    else:
        s.oval(m, foot, (r * 1.59, r * 1.04, foot[2]))
        for i in range(-1, 3):
            tip = V(foot) + V([r * (1.81 - 0.21 * (i - 0.5) ** 2), r * 0.61 * (i - 0.5), -0.32 * foot[2]])
            if bird:
                tip[0] += 4 if i < 2 else -15
            s.path(m, [foot, tip], [r * 0.51, r * 0.32], 10)
            s.path(
                "HornTip" if bird else "Bone",
                [tip, tip + [1.34, 0, 0.1], tip + [2.81, 0, -1.28]],
                [r * 0.31, r * 0.22, 0.014],
                9,
                6,
            )
    s.set("body")


def tail(s, coords, radii, k, parent="body"):
    for j, (a, b) in enumerate(zip(coords, coords[1:])):
        name = "tail" + str(j)
        joint(s, name, a, "tail", parent, j)
        s.path("Flesh" if k == "rat" else "Dark" if k == "horse" else "Coat", [a, b], radii[j : j + 2], 18)
        s.oval("Flesh" if k == "rat" else "Dark" if k == "horse" else "Coat", a, radii[j], n=16, h=10)
        if k == "rat":
            for t in np.linspace(0.06, 0.97, 9):
                p = a * (1 - t) + b * t
                radius = radii[j] * (1 - t) + radii[j + 1] * t
                s.path("Paw", [p, p + unit(b - a) * 0.19], radius * 1.023, 15)
        if k == "mule":
            for i in range(7):
                p = a + V([cos(i) * 2, sin(i) * 4, 0])
                s.path(
                    "Heat" if i % 3 else "Core",
                    [p + Z, p - X * 3 - Z * 3, p - X * (8 + 5 * sin(i + j)) - Z * 9],
                    [1.53, 2.46, 0.04],
                    10,
                    9,
                )
        if k in ("wolf", "maned", "horse", "angora", "dragon", "wolfman"):
            for r in range(7):
                q = V([0, radii[j] * cos(r), radii[j] * sin(r)])
                s.path(
                    "Light" if r == 2 and k != "horse" else "Dark",
                    [a + q * 0.74, b + q, b + q - X * 6 - Z * 5],
                    [radii[j] * 0.51, 1.12, 0.02],
                    8,
                )
        parent = name


def quadruped(s, k, f, shape):
    h, l, r, d, n, scale = BODY[f]
    if k == "maned":
        h *= 1.3
    if k == "mule":
        n = 27
    if k == "guanaco":
        n = 56
    r *= shape
    q = l * 0.5
    torso = None
    if k in ("dragon", "xalpen", "teju"):
        s.oval("Coat", (0, 0, h + 3), (q + r * 0.8, r * 0.89, r), n=44, h=30)
        s.oval("Light", (3, 0, h - r * 0.31), (q * 0.94, r * 0.75, r * 0.65), n=34, h=22)
    else:
        rear = q + r * 0.72
        tucked = k in ("hound", "maned", "dog", "puma")
        arch = 1.29 if k == "rat" else 1.12
        torso = section(
            s,
            "Coat",
            [
                (-rear, 0.33, h, h + 1),
                (-q - 0.44 * r, r * 0.65, h - r * 0.46, h + r * 0.89),
                (-q * 0.84, r * 0.89, h - r * 0.61, h + r * arch),
                (-q * 0.41, r * 0.82, h - r * (0.35 if tucked else 0.74), h + r * arch),
                (q * 0.23, 0.91 * r, h - 0.93 * r, h + r),
                (q * 0.78, 0.86 * r, h - 0.84 * r, h + r * 1.13),
                (q + 0.49 * r, r * 0.58, h - r * 0.51, h + r * 0.66),
                (rear, 0.43, h - 0.91, h + 0.31),
            ],
            78,
            48,
        )
    for a in (-1, 1):
        for front in (False, True):
            leg(s, a, front, [q * (0.83 if front else -0.86), r * 0.59 * a, h], h, k, f)
    start = V([q * 0.72, 0, h + 6])
    end = V([q + d, 0, h + n])
    if k == "dragon":
        end = V([q + 29, 0, h + 71])
    if k == "xalpen":
        end = V([q + 12, 0, h + 78])
    joint(s, "neck", start, "neck")
    if k == "xalpen":
        s.path("Coat", [start, start + [4, 0, 8], end - [0, 0, 43]], [r * 1.04, r * 0.86, 12.77], 29, 18)
        s.path("Coat", [end - [0, 0, 26], end - [0, 0, 11], end], [12.31, 6.41, 6.23], 20, 12)
    else:
        s.path("Coat", [start, (start + end) / 2 + Z * 4, end], [r * 0.96, r * 0.67, scale * 7], 26, 19)
    if k in ("horse", "mule"):
        for j in range(24):
            t = j / 24
            pt = start * (1 - t) + end * t + V([-7, 0, r * (0.8 - 0.37 * t) + sin(t * pi) * 6])
            if k == "mule":
                for side in (-1, 0, 1):
                    base = pt + Y * side * 2.33
                    s.path(
                        "Heat" if side == 0 or j % 4 == 0 else "Core",
                        [
                            base - Z * 6,
                            base + Z * 3,
                            base - X * 3 + Z * (6 + sin(j) * 3),
                            base - X * (9 + 3 * cos(j)) + Z * (10 + 6 * cos(j * 0.82)),
                        ],
                        [2.6, 2.71, 1.38, 0.04],
                        9,
                        12,
                    )
            else:
                s.path("Dark", [pt - Z * 6, pt + Z * 3, pt - X * 9 - Y * 7 - Z * 8], [2.3, 3.6, 0.1], 9, 12)
    if k in ("dragon", "xalpen"):
        from people import splits

        joint(s, "head", end, "head", "neck")
        s.set("head", end - Z * 155 * 0.97, np.eye(3) * 0.97)
        for (bone, mat), (p, tri, color) in splits("Caella").items():
            if bone != "head" or mat in ("Teal", "Petrol", "Cord", "Terra"):
                continue
            s.colors.setdefault(mat, color)
            s.add(mat, p, tri)
        s.paint("Chestnut", "231b21", "Sable")
        s.paint("Umber", "19151b", "Umber")
        s.paint("Sienna", "96847c" if k == "dragon" else "887776", "Skin")
        s.paint("Hazel", "daa549", "Brass")
        from people import scalp

        s.paint("HairLight", "584739", "Umber")
        scalp(s, True, True)
        for a in [-1, 1]:
            if k == "dragon":
                horn(s, (-2, 6 * a, 161), [(-5, 10 * a, 167), (-18, a * 13, 173)], 2.41)
            else:
                s.set("neck")
                s.path(
                    "Coat",
                    [end + V([0, 19 * a, -21]), end + V([2, 22 * a, -41]), end + V([14, 21 * a, -60])],
                    [6, 4.88, 3.56],
                    16,
                    18,
                )
                s.oval("Coat", end + [15, 21 * a, -61], (4.94, 3.41, 5.4))
                s.oval("Coat", end + [0, 19 * a, -21], (6.3, 6.32, 6.33))
                for j in range(4):
                    p = end + [13 + j * 1.72, 21 * a, -63]
                    s.path("Coat", [p, p + [2, 0, -3], p + [2.5, -a, -5.5]], [1.21, 1.05, 0.37], 9, 7)
                for j in range(3):
                    s.oval("GoldTrim", end + [11 + j, 21 * a, -52 - 1.6 * j], (4.81, 4.02, 0.97), tilt(y=-22))
        if k == "xalpen":
            s.set("neck")
            s.loft(
                "Braid",
                [
                    (q + 6, 0, h + 18, 20, 19),
                    (q + 10, 0, h + 38, 13, 14),
                    (q + 12, 0, h + 53, 15, 22),
                    (q + 12, 0, h + 61, 8, 10),
                ],
                30,
                17,
                9,
            )
            for j in range(4):
                s.ring("GoldTrim", h + 34 + j * 1.69, 14.81, 15.9, 0.52, x=q + 10)
        else:
            wings(s, (4, 0, h + 15), 72)
    else:
        for j in range(7 if k == "teju" else 1):
            at = end
            if k == "teju":
                at = end + V([5 - abs(j - 3) * 3, (j - 3) * 19, 12 + 10 * (j % 2)])
                s.set("neck")
                s.path("Coat", [start, end - X * 12 + Y * (j - 3) * 7, at], [8, 7.01, 6.94], 15, 12)
                scale = 0.9
            joint(s, "head" + str(j), at, "head", "neck", j)
            crown(s, k, scale, at)
    s.set("body")
    if f == "lizard" or k == "boar":
        for j in range(17):
            p = V([(j - 8) * q / 8, 0, h + 1 + r * (1 - 0.39 * ((j - 8) / 8) ** 2)])
            for a in (-1, 0, 1):
                pt = p + Y * a * r * 0.48 - Z * abs(a) * 1.4
                s.path(
                    "SteelTrim" if k == "boar" else "Dark",
                    [pt - Z * 3, pt, pt + V([-5, 0, 6])],
                    [3.32, 3.11, 0.027],
                    7,
                    6,
                )
    for j in range(158):
        t = 2.4 * j
        x = (j / 157 - 0.5) * 1.87
        v = (1 - x * x) ** 0.5
        pt = V([x * (q + r * 0.8), r * 0.89 * v * cos(t), h + 3 + r * v * sin(t)])
        if torso is not None:
            xx = x * rear
            width, bottom, top = torso(xx)
            pt = V([xx, width * cos(t), (top + bottom) * 0.5 + (top - bottom) * 0.5 * sin(t)])
        rot = tilt(x=np.degrees(t) - 90, y=np.degrees(np.arcsin(x)))
        if k in ("jaguar", "cat", "cow", "mastiff") and (j % 3 == 0 or k == "jaguar"):
            # Fit irregular markings to the same cross sections as the coat.
            theta = np.arange(22) * tau / 22
            rad = np.linspace(0.41 if k == "jaguar" and j % 4 else 0.015, 1, 5)[:, None]
            rad = rad * (1 + 0.16 * np.sin(3 * theta + j) + 0.12 * np.cos(5 * theta - j))
            size = 0.85 + 0.25 * sin(31 * j)
            if k == "cow":
                size *= 2.6
            xx = np.clip(x * rear + rad * np.cos(theta) * size * 3.55, -0.97 * rear, 0.97 * rear)
            angle = t + rad * np.sin(theta) * size * 0.15
            w, lo, hi = torso(xx).transpose(2, 0, 1)
            s.grid(
                "Dark",
                np.stack(
                    [
                        xx,
                        (w + 0.084) * np.cos(angle),
                        (lo + hi) * 0.5 + ((hi - lo) * 0.5 + 0.084) * np.sin(angle),
                    ],
                    2,
                ),
            )
        elif f == "sheep" or k in ("angora", "kasogonaga"):
            s.oval("Light" if j % 7 == 1 else "Coat", pt, (5.1, 3.72, 3.8), rot, 12, 8)
        elif k in ("dragon", "teju", "xalpen") and sin(t) > -0.32:
            s.path(
                "Dark" if j % 8 == 0 else "Coat",
                [pt - Z * 1.3, pt, pt - X * 8 - Z * 2.1],
                [1.45, 2.42, 0.04],
                6,
                5,
                0.55,
            )
    length = 94 if k == "rat" or f in ("lizard", "horse") else 21 if f == "pig" else 58
    t = np.linspace(0, 1, 10)
    pos = [
        V(
            [
                -q - u * length * (0.37 if f == "horse" else 0.89),
                12 * sin(u * pi),
                h + 4 - min(h - 4, length * 0.76) * sin(u * 1.9),
            ]
        )
        for u in t
    ]
    radius = 2.41 if k == "rat" else 13.41 if f == "lizard" else 6.1
    if k == "rat":
        pos = [
            V([-q - r * 0.41 - u * 112, 17 * sin(u * pi * 1.5), h + 4 - 23 * sin(1.57 * u) ** 0.78])
            for u in t
        ]
    elif k in ("horse", "mule"):
        pos = [
            V([-q - 0.51 * r - 28 * u**0.67, 3 * sin(5 * u), h + 0.53 * r - (h + 0.42 * r) * u]) for u in t
        ]
        if k == "mule":
            radius = 3.81
    elif k == "pig":
        pos = [V([-q - 0.52 * r - 16 * u, 5 * sin(u * 11), h + 11 - 5 * cos(u * 11)]) for u in t]
        radius = 2.06
    elif k in ("capybara", "guanaco", "ram", "ewe", "ao"):
        pos = [V([-q - 0.52 * r - 9 * u, 1.1 * sin(5 * u), h + 4 - 13 * u]) for u in t]
    tail(s, pos, radius * (1 - t) ** 0.67 + 0.18, k)


def bird(s, k, w):
    tall = k in ("rhea", "kelenken")
    z = 56 if tall else 25
    s.oval("Coat", (0, 0, z), (27, 15 * w, 18 * w), tilt(y=-17), 40, 22)
    s.oval("Light", (8, 0, z - 5), (17, 13 * w, 12 * w))
    for a in [-1, 1]:
        leg(s, a, False, [0, a * 7, z], z, k, "bird")
        for i in range(11):
            t = i / 10
            if tall:
                plume(
                    s,
                    (-9, a * 7, z + 11),
                    (-29 - 6 * sin(t * pi), a * 14 * t, z - 10 - t * 6),
                    4.33,
                    "Coat" if i % 3 else "Light",
                )
                continue
            if k == "fan":
                end = V([-38, 39 * (t - 0.5), z + 23 + 19 * sin(pi * t)])
            else:
                end = V([-47 - 8 * sin(pi * t), 18 * (t - 0.5), z + 1])
            plume(s, (-14, a * 4, z), end, 3.8, "Coat" if i % 3 else "Dark")
    neck = V([12, 0, z + 4])
    end = V([26, 0, z + (56 if tall else 23)])
    joint(s, "neck", neck, "neck")
    s.path(
        "Coat",
        [neck, neck + [6, 0, 16], end + [-7, 0, -16], end - X * 3]
        if tall
        else [neck, neck + [6, 0, 9], end + [-5, 0, -5], end],
        [11, 7, 4.7, 4.32] if tall else [15 if k == "cropper" else 12, 15 if k == "cropper" else 9, 8, 7],
        24,
        20,
    )
    if k == "cropper":
        s.oval("Coat", neck + [9, 0, 5], (18, 16, 19 if w > 1.13 else 17.3))
    if k == "condor":
        s.oval("Light", neck + [3, 0, 7], (16, 14, 8))
        s.paint("Coat", "392d32", "Sable")
    joint(s, "head", end, "head", "neck")
    crown(s, k, 1.11 if k == "kelenken" else 0.87, end)
    if k == "condor":
        wings(s, [8, 0, z + 10], 68)
    else:
        for a in (-1, 1):
            root = V([9, 9 * a, z + 7])
            joint(s, "wing" + str(a), root, "wing", "body", a)
            s.oval("Coat", root + V([-12, 3 * a, -3]), (19, 5, 11), tilt(y=-19))
            for layer in range(3):
                for j in range(14):
                    t = j / 13
                    p = root + V([-layer * 3, 4 * a, 4 - 11 * t])
                    tip = V(
                        [
                            -36 + layer * 9 + 13 * t,
                            a * (7 + layer * 4 + sin(t * pi) * 5),
                            z - 13 * t + layer * 3,
                        ]
                    )
                    plume(s, p, tip, 2.6, "Dark" if layer == 0 or (j in (4, 8) and k == "dove") else "Coat")


def serpent(s, k, w):
    # Each pair of sections meets at a rounded joint. The ripple travels back
    # from the raised head through the body to the tail.
    count = 28
    points = []
    for j in range(count + 1):
        u = j / count
        points.append(
            V(
                [
                    39 - 170 * u + 36 * sin(2 * pi * u),
                    23 * sin(u * 3 * pi),
                    14 + 74 * max(0, 1 - u * 2.78) ** 1.73,
                ]
            )
        )
    r = np.linspace(0, 1, count + 1)
    r = (8 + 5 * np.sin(r * tau * 0.81)) * w * (1 - r**6) + 0.54
    for j, (a, b) in enumerate(zip(points, points[1:])):
        joint(s, "link" + str(j), a, "wave", "body" if j == 0 else "link" + str(j - 1), j)
        s.oval("Coat", a, r[j], n=20, h=12)
        s.path("Coat", [a, b], [r[j], r[j + 1]], 22)
        d = unit(b - a)
        y = unit(np.cross(d, X if abs(d[0]) < 0.9 else Z))
        if y[1] < 0:
            y = -y
        x = unit(np.cross(d, y))
        for m in range(12):
            angle = m * tau / 12
            q = cos(angle) * x + sin(angle) * y
            p = a + q * r[j]
            rot = np.stack([q, np.cross(d, q), d], axis=1)
            mat = "Light" if cos(angle) > 0.49 else "Dark" if (m + j) % 4 == 0 else "Coat"
            s.oval(mat, p, (r[j] * 0.074, r[j] * 0.26, np.linalg.norm(b - a) * 0.69), rot, 10, 6)
        if k in ("fire", "monai"):
            s.path("Light", [a - x * r[j] * 0.77, a - x * r[j] * 1.78 + d * 2], [r[j] * 0.33, 0.04])
    pt = points[0]
    joint(s, "head", pt, "head", "link0")
    crown(s, k, 1.3 if k != "yagua" else 1.21, pt)
    if k in ("peuchen", "basilisk"):
        wings(s, points[3], 61, k == "peuchen")
    if k == "nahuel":
        for a in [-1, 1]:
            for j in [10, 16]:
                p = points[j]
                joint(s, "flipper" + str(j) + str(a), p, "wing", "link" + str(j), a)
                s.path(
                    "Coat",
                    [p, p + V([-8, 21 * a, 0]), p + V([-34, 39 * a, -6])],
                    [6, 11.3, 0.22],
                    20,
                    11,
                    0.29,
                    X,
                )
    s.set("body")
    s.oval("Coat", points[0] - Z * 4, 6.3)


def apparition(s, k):
    from people import splits, scalp

    c = V([0, 0, 51])
    joint(s, "head", c, "head")
    if k == "skull":
        s.paint("Core", "afffd4")
        s.oval("Coat", c, (17, 18, 20), n=36, h=23)
        s.oval("Light", c + [7, 0, -11], (12, 13, 12))
        for a in (-1, 1):
            s.oval("Dark", c + [14, 7 * a, 1], (3.8, 6.5, 6.4))
            s.oval("Core", c + [17, 7 * a, 1], (2.4, 4.5, 4.58))
            s.oval("Dark", c + [17, 1.41 * a, -7], (2, 1.25, 2.91))
            for j in range(4):
                s.oval("Bone", c + [17 - j * 0.55, a * (1.16 + j * 2.21), -14], (1.51, 1.12, 3.15))
        for j in range(17):
            a = j * tau / 17
            u = V([cos(a), sin(a), 0])
            p = c + u * 13
            direction = 1 if j % 5 else -1
            s.path(
                "Core" if j % 3 else "Coat",
                [
                    p,
                    p + u * 5 + Z * 11 * direction,
                    p + u * 9 - X * 6 + Z * 21 * direction,
                    p - X * 13 + Z * (33 + 9 * sin(j)) * direction,
                ],
                [4.3, 3.21, 2.01, 0.1],
                14,
                17,
            )
    else:
        s.set("head", c - Z * 155 * 1.6, np.eye(3) * 1.6)
        for (b, m), (p, f, color) in splits("Argento").items():
            if b == "head":
                s.colors[m] = color
                s.add(m, p, f)
        s.paint("SilverHair", "372524", "Umber")
        s.paint("HairLight", "564036", "Umber")
        scalp(s, True, False)
    if k == "chonchon":
        wings(s, c, 58, True)
    s.set("body")
    s.oval("Dark", c - X * 4, 6)


def ray(s):
    z = 15
    s.oval("Dark", (0, 0, z), (57, 23, 8), n=110, h=68)
    shell = s.parts[-1]
    for a in [-1, 1]:
        socket(s, [shell], V([47, 6 * a, 19]), V([0.23, 0.18 * a, 1]),
               2.9, 1.93, skin="Dark", iris="Eye")
        for j in range(10):
            x = (j - 4.5) * 10
            w = 60 - abs(x) * 0.59
            joint(s, "rib" + str(j) + str(a), [x, 8 * a, z], "rib", "body", j * a)
            q = np.linspace(0, 1, 14)[:, None]
            t = np.linspace(-1, 1, 9)[None, :]
            p = np.stack(
                np.broadcast_arrays(
                    x + t * (7.61 - 2 * q),
                    a * q * w,
                    z + 5 * (1 - q * q) + 2 * np.cos(t * pi / 2) + 3 * np.sin(q * 4 + j * 0.57),
                ),
                axis=2,
            )
            s.grid("Coat", p, False, flip=a > 0)
            s.grid("Dark", p - Z * 1.68, False, flip=a < 0)
            for v in range(1, 8, 2):
                pt = p[-1, v]
                s.path("Bone", [pt, pt + [0, 4 * a, 3], pt + [0, 2 * a, 9]], [1.45, 1, 0.06], 11, 10)
            s.path("Dark", p[:, -2], 0.46, 7)
    s.set("body")
    for j in range(17):
        t = tau * j / 17
        p = V([52, 17 * cos(t), z + 5 * sin(t)])
        s.path("Bone", [p, p + X * 8, p + X * 8 - Y * cos(t) * 4 - Z * sin(t) * 3], [1.63, 1.05, 0.01], 10, 9)


def pose(s, f, action, t):
    a = t * tau
    hit = sin(pi * t) ** 2
    move = action in (1, 2)
    run = action == 2
    thrust = hit if action in (3, 4) else 0
    pain = hit if action == 5 else 0
    fallen = t * t * (3 - 2 * t) if action == 6 else 1 if action == 7 else 0
    root = np.eye(4)
    root[:3, :3] = tilt(69 * fallen + thrust * (14 if action == 4 else 0), 9 * pain - 6 * thrust, 2 * sin(a))
    root[:3, 3] = [
        14 * thrust - 5 * pain,
        0,
        (2.14 if move else 0.91) * sin(a * (2 if move else 1)) - 10 * fallen,
    ]
    mats = {"body": root}
    for name, (p, kind, parent, sign) in s.sites.items():
        m = np.eye(4)
        stride = sin(a) * sign * (1.43 if run else 1) if move else 0
        if kind == "upper":
            r = tilt(0, 24 * stride + 28 * thrust + 43 * fallen, 0)
        elif kind == "lower":
            r = tilt(0, -max(0, cos(a) * sign) * 38 * move - 32 * thrust - 64 * fallen, 0)
        elif kind == "head":
            r = tilt(
                3 * cos(a + sign),
                4 * sin(a + sign * 0.63) + 29 * thrust - 19 * pain,
                6 * sin(a + sign) + 27 * thrust * (action == 4),
            )
        elif kind == "mandible":
            r = tilt(0, 1.4 + 1.37 * sin(a * 2) + 18 * thrust + 8 * pain + 5 * fallen)
        elif kind == "neck":
            r = tilt(0, 3 * cos(a) + 12 * thrust + 28 * fallen, 2 * sin(a))
        elif kind == "tail":
            r = tilt(0, 2 * cos(a - 0.49 * sign), sin(a - 0.51 * sign) * (8 if move else 4))
        elif kind == "wave":
            r = tilt(
                0,
                cos(a - 0.37 * sign) * 1.72,
                3.1 * sin(a - 0.48 * sign) * (1.56 if move else 0.77) + 1.13 * thrust,
            )
        elif kind == "wing":
            r = tilt(sign * ((31 if move else 5) * sin(a) + thrust * 43 - 6 * fallen), 0, sign * 18 * thrust)
        elif kind == "rib":
            r = tilt((12 if move else 5) * sin(a + abs(sign) * 0.61) + np.sign(sign) * 36 * thrust)
        m[:3, :3] = r
        m[:3, 3] = p - r @ p
        mats[name] = mats[parent] @ m
    return mats


def creature(i, row):
    s = Mesh()
    defaults(s, row["coat"], row["light"], row["dark"])
    k = row["kind"]
    animal_palette(s, k)
    f = row["frame"]
    w = float(row["shape"])
    if f in BODY:
        quadruped(s, k, f, w)
    elif f == "bird":
        bird(s, k, w)
    elif f == "serpent":
        serpent(s, k, w)
    elif f == "float":
        apparition(s, k)
    elif f == "ray":
        ray(s)
    data = s.arrays()
    lengths = [18, 16, 14, 16, 18, 10, 16, 1]
    labels = ["Reposo", "Desplazarse", "Acelerar", "Ataque", "Alternativa", "Dolor", "Caída", "En el suelo"]
    mats = []
    for action, n in enumerate(lengths):
        for j in range(n):
            poses = pose(s, f, action, j / (n if action < 3 else max(1, n - 1)))
            mats.append([poses[b] for b in data["joints"]])
    data.update(
        matrices=np.array(mats, "f4"), length=lengths, label=labels, tics=[63, 24, 14, 19, 22, 13, 26, 1]
    )
    return data
