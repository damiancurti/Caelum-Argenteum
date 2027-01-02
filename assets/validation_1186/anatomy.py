"""Continuous animal heads with fitted eye contours and mobile lower jaws."""

from scipy.interpolate import PchipInterpolator
from sculpt import X, Y, Z, V, tilt, unit, cos, sin, pi, tau, np
from profiles import SKULL, EYES, BIRDS
from heads import horn

CATS = ("cat", "puma", "jaguar")
EQUINES = ("horse", "mule")
DOGS = ("maned", "hound", "dog", "mastiff")
GRAZERS = ("cow", "bull", "ewe", "ram", "guanaco")
IDENTITY = {"angora": "cat", "ao": "ram", "teju": "dog", "yagua": "maned", "familiar": "mastiff"}


def section(s, m, rows, resolution=58, sides=42):
    # The sagittal outline and the width at each landmark are independent.
    rows = V(rows)
    along = PchipInterpolator(rows[:, 0], rows[:, 1:])
    x = np.linspace(rows[0, 0], rows[-1, 0], resolution)[:, None]
    r, b, t = along(x).transpose(2, 0, 1)
    theta = tau * np.arange(sides) / sides
    grid = np.stack(
        np.broadcast_arrays(x, r * np.cos(theta), (t + b) * 0.5 + (t - b) * 0.5 * np.sin(theta)), 2
    )
    s.grid(m, grid)
    for i in (0, -1):
        ring = grid[i]
        s.grid(m, np.stack((ring, ring * 0.0001 + ring.mean(0) * 0.9999)), flip=i == 0)
    return along


def side(f, x, z, a):
    w, lo, hi = f(x)
    v = 2 * (z - lo) / (hi - lo) - 1
    return V([x, a * w * max(0, 1 - v * v) ** 0.5, z])


def socket(s, p, n, w, h, slit=False, round_eye=False):
    n = unit(n)
    e = unit(np.cross(Z, n))
    up = np.cross(n, e)
    # Lens and orbital rims overlap the cheeks, including their inner corners.
    frame = np.stack([n, e, up], 1)
    s.oval("Pitch", p - 0.21 * n, (w * 0.51, w * 1.09, h * 1.06), frame, 32, 18)
    s.oval("Iris", p + n * w * 0.19, (w * 0.26, w * 0.86, h * 0.89), frame, 32, 19)
    s.oval(
        "Pupil",
        p + 0.38 * w * n,
        (w * 0.105, w * (0.22 if slit else 0.59), h * (0.78 if slit or round_eye else 0.67)),
        frame,
        24,
        16,
    )
    s.oval("Glint", p + 0.46 * w * n + up * h * 0.33 + e * w * 0.13, (0.08, 0.125, 0.105), frame, 10, 7)
    for sign in (-1, 1):
        theta = np.linspace(0, pi, 32)
        rows = []
        for j in range(9):
            t = j / 8
            r = 1 + 0.71 * t
            depth = 0.24 + 0.04 * sin(t * pi) - 0.83 * t * t
            rows.append(
                [
                    p
                    + n * w * depth
                    + e * cos(q) * w * r
                    + up * sign * h * (r * (sin(q) ** (0.94 if round_eye else 1.31)) + 0.46 * t)
                    for q in theta
                ]
            )
        s.grid("Coat", rows, False, flip=sign == 1)
        s.path("Liner", rows[0], h * (0.08 if sign == -1 else 0.122), 8)
        if not round_eye:
            s.path("Coat", rows[2], h * 0.165, 9)


def ear(s, base, tip, width, spread, droop=0, front=0.82, material="Coat"):
    # A concave pinna with the reverse skin, helix and antihelix joined at its base.
    base, tip = V(base), V(tip)
    a = np.sign(base[1])
    normal = unit(V([front, (1 - front) * a, 0]))
    rim = unit(np.cross(tip - base, normal))
    normal = unit(np.cross(rim, tip - base))

    def point(t, v):
        w = width * max(0.022, sin(t * pi)) ** spread * (0.65 + 0.35 * t)
        return (
            base
            + (tip - base) * t
            + Z * droop * sin(t * pi)
            + rim * v * w
            + normal * w * (0.39 * v * v - 0.18)
        )

    ts = np.linspace(0, 1, 31)
    rows = np.array([[point(t, v) for v in np.linspace(-1, 1, 17)] for t in ts])
    s.grid(material, rows, False)
    s.grid(material, rows - normal * 0.32, False, flip=True)
    s.grid(
        "Inner",
        [
            [point(t, v) + normal * 0.033 for v in np.linspace(-0.73, 0.73, 13)]
            for t in np.linspace(0.085, 0.89, 22)
        ],
        False,
    )
    for d in (0, -1):
        s.path(material, rows[:, d] - 0.13 * normal, 0.14 + 0.36 * np.sin(ts * pi) ** 0.55, 9)
    s.path(
        material,
        [point(t, -0.38 + sin(t * 4.8) * 0.43) + normal * 0.13 for t in np.linspace(0.11, 0.68, 22)],
        np.linspace(0.45, 0.046, 22),
        9,
    )


def fan(s, a, pt, length, count=15, white="Whisker"):
    p = V(pt)
    for j in range(count):
        t = j / (count - 1)
        origin = p + V([0.82 * cos(3 * j), a * 0.23 * sin(j), 1.46 * (t - 0.5)])
        end = origin + V(
            [
                (sin(j * 2.4) * 0.47 - 0.21) * length,
                a * (1 - 0.23 * cos(j * 2.3)) * length,
                (0.7 * t - 0.44) * length,
            ]
        )
        s.path(
            white,
            [origin, origin * 0.63 + end * 0.37 + Z * 1.26, end],
            [0.094, 0.072, 0.026] if count == 18 else [0.056, 0.036, 0.008],
            5,
            11,
        )
        s.oval("Liner", origin, 0.086, n=8, h=5)


def lower(s, rows, coat="Coat", incisors=False, fangs=False):
    # Attach the jaw as a child of the skull in world bind space.
    parent = s.bone
    name = parent + "_jaw"
    pivot = V([rows[0][0], 0, rows[0][-1]])
    s.sites[name] = (s.offset + s.axes @ pivot, "mandible", parent, 1)
    s.bone = name
    section(s, coat, rows, 39, 30)
    x, w, z1, z2 = rows[-2]
    p = V([x - 1, 0, z2 - 0.12])
    s.oval("Mouth", p, (w * 1.11, w * 0.75, 0.42))
    for a in [-1, 1]:
        if incisors:
            s.path(
                "Tooth",
                [p + [1, 0.54 * a, -0.58], p + [1.89, 0.54 * a, 0.44], p + [1.82, 0.54 * a, 1.93]],
                [0.54, 0.53, 0.45],
                11,
                7,
            )
        if fangs:
            s.path(
                "Bone",
                [p + [0, a * w * 0.9, -0.4], p + [0.61, a * w * 0.97, 1], p + [0.59, a * w, 2.81]],
                [0.61, 0.4, 0.035],
                12,
                9,
            )
    s.bone = parent


def mouse(s, k, f):
    for a in (-1, 1):
        if k == "rat":
            ear(s, (-0.88, 5.88 * a, 2.12), (-6, 12.28 * a, 13.1), 6.23, 0.54, 0.76, 0.69, "Shell")
            fan(s, a, (13.02, a * 3.61, -3.31), 17, 18)
            s.oval("Paw", (14.73, a * 1.82, -3.7), (2.63, 2.01, 1.85))
            s.oval("Shell", (17.18, 0.67 * a, -2.41), (1.37, 1.19, 1.01))
            s.oval("Liner", (18.17, 0.88 * a, -2.32), (0.34, 0.52, 0.31), tilt(y=-29, z=23 * a))
            s.path(
                "Tooth",
                [(16.42, 0.64 * a, -4.4), (16.78, 0.64 * a, -5.64), (16.57, 0.64 * a, -7.17)],
                [0.66, 0.67, 0.59],
                14,
                10,
            )
            s.path(
                "Liner",
                [(10, 4.13 * a, -5.52), (13.3, 3.31 * a, -5.58), (16, 0.98 * a, -5.38)],
                [0.06, 0.16, 0.11],
                8,
                10,
            )
        else:
            ear(s, (-5, 6 * a, 4), (-7.9, 9 * a, 12.1), 3.14, 0.58, 0.33, 0.6, "Dark")
            s.oval("Dark", (18.49, a * 3.46, 3.33), (1.41, 1.01, 0.68), tilt(y=28, z=a * 9))
            s.oval("Pitch", (19.42, a * 3.41, 3.51), (0.62, 0.69, 0.37))
            fan(s, a, (18.51, a * 6.67, -3.3), 6, 11, "Dark")
    if k == "rat":
        lower(
            s,
            [(3, 3, -6.91, -3.68), (8, 4.28, -8.3, -5.34), (14, 2.09, -7.74, -5.94), (15, 0.28, -7.1, -6.87)],
            "Paw",
            True,
        )
    else:
        lower(
            s, [(4, 6, -10, -6), (11, 7, -11.54, -8), (17, 5, -11.61, -8), (19, 1, -10, -9.21)], "Dark", True
        )
        s.path(
            "Liner",
            [(18, -5, -7.9), (20.23, -3, -7.2), (20.34, 0, -7), (20.23, 3, -7.2), (18, 5, -7.9)],
            0.19,
            9,
            17,
        )


def horse(s, k, f):
    mule = k == "mule"
    end = V([20.71, 0, -16.5] if mule else [20.2, 0, -13.71])
    s.oval("VelvetNose", end, (4.62, 5.71, 4.47), tilt(y=23), 36, 22)
    s.oval("VelvetNose", end + X * 2.1 - Z * 1.34, (3.18, 5.07, 3.03), tilt(y=25))
    for a in [-1, 1]:
        ear(
            s,
            (-4.9, 3.46 * a, 6.26),
            (-9.1 if mule else -5.6, (7.77 if mule else 6.7) * a, 25.82 if mule else 17.74),
            3.84 if mule else 3.13,
            0.84,
            1.41,
            0.78,
            "Dark",
        )
        cheek = V([0, 6.89 * a, -4.66])
        s.oval("Coat", cheek, (5.89, 2.04, 7.34), tilt(y=-21, z=-9 * a), 32, 20)
        s.path(
            "Coat",
            [
                (2, 7.88 * a, -1.61),
                (7, 6.48 * a, -3.44),
                (12, 5.21 * a, -7.84),
                (16, 4.38 * a, end[2] + 2.12),
            ],
            [0.6, 1.11, 0.81, 0.13],
            13,
            26,
        )
        rot = tilt(y=-24, z=49 * a)
        p = end + V([2.62, 3.59 * a, 1.44])
        s.oval("Liner", p, (1.12, 1.37, 2.12), rot, 22, 16)
        s.oval("Pitch", p + rot[:, 0] * 0.71, (0.51, 1.04, 1.72), rot, 20, 13)
        s.path(
            "VelvetNose",
            [p + rot @ V([0.61, 1.26 * cos(t), 2.03 * sin(t)]) for t in np.linspace(-0.62, pi + 0.29, 21)],
            0.34,
            8,
        )
        s.path(
            "Liner",
            [
                end + V([4.7, 0, -2.73]),
                end + V([3.67, 3.01 * a, -3.26]),
                end + V([0.54, 4.93 * a, -2.51]),
                end + V([-4.52, 4.01 * a, -0.63]),
            ],
            [0.16, 0.16, 0.29, 0.04],
            9,
            16,
        )
    z = end[2]
    lower(
        s,
        [
            (0, 4, -11, -6),
            (6, 5.42, -14.16, -9.41),
            (15, 4.11, z - 2.3, z + 3.01),
            (20, 4.53, z - 5.96, z - 2.58),
            (23.5, 0.67, z - 4.3, z - 3.31),
        ],
        "VelvetNose",
    )
    for j in range(27):
        y = 4.6 * sin(j * 2.39)
        s.path(
            "Dark" if j % 4 else "Hair",
            [(-6, y, 7.57), (-2, y, 10.93), (3, y - 0.7, 10.16), (7, y + 1.2, 6.06 + 1.34 * cos(j))],
            [0.8, 0.94, 0.51, 0.02],
            7,
            11,
        )
    if mule:
        for j in range(19):
            x = -5.6 + 0.43 * j
            y = 3.4 * cos(j * 2.4)
            s.path(
                "Heat" if j % 3 else "Core",
                [(x, y, 8), (x - 2, y, 12), (x - 6, y, 13 + 1.5 * cos(j)), (x - 8, y, 16 + 2 * sin(j))],
                [1.3, 1.06, 0.74, 0.03],
                8,
                12,
            )


def animal_palette(s, k):
    kind = IDENTITY.get(k, k)
    if kind in BIRDS:
        color = BIRDS[kind][6]
    elif kind == "caiman":
        color = "ae8433"
    elif kind in SKULL:
        color = EYES[kind][-1]
    else:
        return False
    for mat, col, texture in [
        ("Pupil", "100d0c", ""),
        ("Iris", color, ""),
        ("Liner", "37201c", ""),
        ("Whisker", "dbcfb9", ""),
        ("Inner", "a86056", "Skin"),
        ("Shell", "b0796f", "Skin"),
        ("Paw", "85675e", "Skin"),
        ("Tooth", "e6c182", "Hide"),
        ("VelvetNose", "5b4942", "Hide"),
        ("Hair", "654136", "Umber"),
    ]:
        s.paint(mat, col, texture)
    if k == "mule":
        s.paint("Heat", "be3214")
        s.paint("Core", "ffac31")


def animal_head(s, k):
    kind = IDENTITY.get(k, k)
    if kind in BIRDS:
        avian(s, k)
        return True
    if kind == "caiman":
        caiman(s)
        return True
    if kind not in SKULL:
        return False
    x, z, w, h, _ = EYES[kind]
    shape = section(s, "Coat", SKULL[kind])
    for a in [-1, 1]:
        pt = side(shape, x, z, a)
        dx = side(shape, x + 0.02, z, a) - pt
        dz = side(shape, x, z + 0.02, a) - pt
        n = unit(np.cross(dz, dx)) * a
        n = unit(n + X * (0.33 if kind in CATS else 0.16 if kind in DOGS else 0.05))
        inset = 0.29 if kind in DOGS + CATS else -0.09
        socket(s, pt - n * inset, n, w, h, kind == "cat", kind in ("rat", "cat"))
        if kind in CATS + DOGS:
            inner = pt + X * 1.51 - Y * a * 1.44
            outer = pt - X * 2.56 + Y * a * 1.19
            ridge = 1.31 if kind in ("puma", "jaguar", "mastiff") else 0.86
            s.path(
                "Coat",
                [
                    inner + Z * (h * 0.69),
                    pt + n * 0.23 + Z * (h + 0.54),
                    outer + Z * (h + 1.27),
                    outer - X * 2 + Z * (h + 0.27),
                ],
                [0.41, ridge, ridge * 0.92, 0.09],
                14,
                22,
            )
            if kind in ("puma", "jaguar"):
                s.path(
                    "Dark",
                    [inner, inner + X * 0.84 - Z * 1.2, inner + X * 1.24 - Z * 2.6],
                    [0.43, 0.39, 0.08],
                    9,
                    11,
                )
    if kind in EQUINES:
        horse(s, k, shape)
    elif kind in ("rat", "capybara"):
        mouse(s, k, shape)
    elif kind in GRAZERS:
        grazers(s, k, kind, shape)
    elif kind in ("pig", "boar"):
        swine(s, k)
    elif kind in CATS or kind in DOGS:
        hunter(s, k, kind, shape)
    elif kind == "kasogonaga":
        burrower(s, shape)
    return True


def grazers(s, k, kind, f):
    cattle = kind in ("cow", "bull")
    camelid = k == "guanaco"
    x, z, w = {
        "ram": (18, -7, 4.1),
        "ewe": (16, -6, 3.14),
        "bull": (18, -9, 6.47),
        "cow": (18, -8.8, 6.42),
        "guanaco": (14, -2.44, 4.14),
    }[kind]
    s.oval("VelvetNose" if cattle else "Light", (x, 0, z - 1), (3.34, w, 3.97 if cattle else 3.14))
    for a in [-1, 1]:
        if camelid:
            ear(s, (-3, 4 * a, 6), (-5, 9 * a, 19), 3.34, 0.86, 1, 0.78)
        elif cattle:
            reach = 24 if kind == "bull" else 16
            horn(
                s,
                (-2, 7 * a, 6.6),
                [(-1, 13 * a, 8.4), (1, reach * a, 12), (5, (reach + 1) * a, 17), (8, reach * a, 20)],
                3.51 if kind == "bull" else 2.21,
            )
            ear(s, (-3, 7 * a, 4), (-6, 22 * a, 0.32), 4.67, 0.87, 1)
        else:
            ear(s, (-1, 6 * a, 3), (-5, 18 * a, -2), 3.44, 0.85, 1.8)
            if kind == "ram":
                path = [
                    (3 - 10 * sin(t), a * (9 + 1.44 * t), 3.5 + (10 - t) * cos(t))
                    for t in np.linspace(0.41, 5.45, 19)
                ]
                horn(s, (2, 5 * a, 7), path, 4.33)
        p = V([x + 2.54, w * a * 0.53, z])
        rot = tilt(y=-18, z=29 * a)
        s.oval("Pitch", p, (0.58, 0.22 * w, 0.83 if cattle else 0.57), rot)
        s.path(
            "VelvetNose",
            [p + Z * 0.45, p + Y * a * 0.96 + Z * 0.33, p + Y * a * 1.32 - Z * 0.41],
            [0.19, 0.37, 0.13],
            10,
            11,
        )
        s.path(
            "Liner",
            [(x + 3, 0, z - 2.49), (x + 1, a * w * 0.84, z - 3.02), (x - 3.35, a * w * 0.83, z - 3.23)],
            [0.09, 0.19, 0.08],
            9,
            10,
        )
    if not cattle:
        s.path("Liner", [(x + 3.33, 0, z - 1), (x + 3, 0, z - 2.6)], 0.13)
    lower(
        s,
        [
            (3, 3, -8, -5),
            (x - 6, w, -w * 0.2 + z - 5, z - 0.3),
            (x, 0.81 * w, z - 5.7, z - 2.8),
            (x + 2, 0.3, z - 4.31, z - 3.92),
        ],
        "Light" if camelid else "Coat",
    )


def swine(s, k):
    iron = k == "boar"
    x = 21 if iron else 19
    s.oval("SteelTrim" if iron else "Shell", (x, 0, -3), (2, 5.69, 4.47), tilt(y=-14), 36, 22)
    for a in [-1, 1]:
        ear(s, (-3, 6 * a, 4), (1, 16 * a, 13 if iron else 7), 6, 0.9, 2 if iron else 6, 0.88)
        s.oval("Liner", (x + 1.79, 2.42 * a, -2.81), (0.54, 1.04, 1.56), tilt(y=-14, z=14 * a))
        s.path("Liner", [(x, 3.5 * a, -6.68), (x - 4, 5 * a, -7.69), (x - 9, 7 * a, -8.55)], 0.17, 9, 10)
        if iron:
            horn(
                s,
                (12, 4 * a, -8),
                [(15, 9 * a, -7), (17, 12 * a, -3), (16, 14 * a, 3), (13, 15 * a, 6)],
                2.71,
            )
            s.oval("SteelTrim", (-2, 9.6 * a, -1.7), (7, 2.24, 7.4))
            for j in range(6):
                s.oval("GoldTrim", (-2 + 4.87 * cos(j), 11.35 * a, -1.7 + 4.87 * sin(j)), 0.61)
    lower(s, [(5, 5, -10, -6), (10, 6.68, -11.38, -6.31), (x - 3, 4.37, -10.06, -7), (x - 1, 1, -8.7, -7.3)])


def hunter(s, k, kind, f):
    cat = kind in CATS
    heavy = kind == "mastiff"
    x, z, w = {
        "cat": (11.3, -2, 1.85),
        "jaguar": (16, -2, 2.76),
        "puma": (15, -2, 2.27),
        "dog": (18.6, -1.44, 2.86),
        "mastiff": (16, 0, 4.22),
        "hound": (22.6, -1.43, 2.42),
        "maned": (20.4, -2, 2.21),
    }[kind]
    s.oval("Shell" if cat else "Pitch", (x, 0, z), (1.71, w, 1.34 if cat else 1.93), tilt(y=14))
    for a in [-1, 1]:
        if kind in ("cat", "maned"):
            ear(s, (-1, 5 * a, 4.31), (-3, 12 * a, 21 if kind == "maned" else 16.54), 6.2, 1.1, 0, 0.86)
        elif cat:
            ear(s, (-4, 6 * a, 4), (-5, 11 * a, 12.3), 5.77, 0.56, 0.1, 0.73, "Dark")
        elif kind == "dog":
            ear(s, (-1, 5 * a, 4), (-5, 12 * a, 12 if a == 1 else 8), 5.51, 1, 3.6)
        else:
            ear(
                s,
                (-2, (8 if heavy else 6) * a, 7),
                (-4, (14 if heavy else 10) * a, -8 if heavy else -0.92),
                6.67 if heavy else 4.5,
                0.62,
                2,
                0.4,
                "Dark",
            )
        s.oval(
            "Liner" if not cat else "Pitch",
            (x + 1.39, 0.56 * a * w, z),
            (0.42, 0.26 * w, 0.61 if not cat else 0.33),
            tilt(y=15, z=15 * a),
        )
        reach = 4.22 if heavy else 3.38 if kind in ("puma", "jaguar") else 2.72 if cat else 2.21
        p = V([x - (2.64 if heavy else 1.64), a * (w * 0.95), z - (5.44 if heavy else 2.55)])
        s.oval(
            "Dark" if heavy else "Light" if cat else "Coat",
            p,
            (reach * 1.24, reach, reach * (1.48 if heavy else 0.91)),
            tilt(y=-21),
        )
        end = p + V([reach * 0.29, a * reach * 0.49, -0.53])
        if cat:
            fan(s, a, end, 14, 12)
        s.path(
            "Liner",
            [
                (x + 0.91, 0, z - 0.96),
                (x + 0.21, 0.08 * a, z - 2.48),
                p + [1, 1.2 * a, -reach * 0.95],
                p + [-2, 1.5 * a, -reach * 0.8],
            ],
            0.14,
            8,
        )
        if kind == "jaguar":
            for j in range(32):
                xx = -5 + (j % 8) * 1.61
                zz = -5.53 + (j // 8) * 4 + cos(j)
                s.oval(
                    "Dark",
                    side(f, xx + 0.84 * cos(3 * j), zz + 0.75 * sin(5 * j), a),
                    (0.74, 0.18, 0.86),
                    tilt(y=j * 7),
                    10,
                    7,
                )
        if k == "angora":
            for j in range(13):
                p = side(f, -3 + j * 0.64, -4 + sin(j), a)
                s.path("Light", [p - Y * a, p + Y * 2 * a, p + V([-3, 3 * a, -6])], [1.64, 1.47, 0.1], 8, 7)
    chin = -10.84 if heavy else -8.2 if cat else -6.98
    lower(
        s,
        [
            (2, 3, -8.63, -4),
            (x * 0.61, w * 1.78, chin - 1, -4),
            (x - 2, w * 1.28, chin, -4.81),
            (x, 0.4, chin + 0.74, chin + 1.44),
        ],
        "Dark" if heavy else "Light",
        fangs=k in ("teju", "familiar", "yagua", "jaguar"),
    )


def burrower(s, f):
    for a in (-1, 1):
        ear(s, (-5, 6 * a, 1), (-8, 9 * a, 7), 2.9, 0.48, 0.1, 0.5)
        s.path("Dark", [(-6, a * 6, 5), (3, a * 7, 4.69), (10, a * 4, -1.34)], [1.51, 1.1, 0.07], 10, 12)
    s.path("Dark", [(11, 0, -5), (18, 0, -8), (25, 0, -11.4)], [3, 1.99, 1.43], 18, 15)
    s.oval("Pitch", (25, 0, -11.4), (1.64, 1.58, 1.52))


def avian(s, k):
    w, h, l, d, hook, r, _, beak = BIRDS[k]
    skin = "Shell" if k == "condor" else "Coat"
    f = section(
        s,
        skin,
        [
            (-11, 0.1, 0, 0.2),
            (-9, 0.61 * w, -0.87 * h, 0.7 * h),
            (-3, w, -1.12 * h, h),
            (2, 0.96 * w, -h, 0.92 * h),
            (7, 0.68 * w, -0.75 * h, 0.56 * h),
            (10, 0.32 * w, -0.54 * h, 0.15 * h),
            (11, 0.21, -3, -2),
        ],
    )
    x = 6
    # Separate maxilla and mandible. A raptor's hook extends below the gape.
    section(
        s,
        beak,
        [
            (x, d, -4, d * 0.69),
            (x + 0.23 * l, d * 1.01, -3, d * 0.82),
            (x + 0.6 * l, 0.76 * d, -3.41, d * 0.62),
            (x + 0.87 * l, 0.45 * d, -3.85 - hook * 0.32, d * 0.27 - hook * 0.24),
            (x + l, 0.11, -3.12 - hook, -2.84 - hook),
        ],
        38,
        22,
    )
    lower(
        s,
        [
            (5, d * 0.64, -6, -3),
            (x + 0.31 * l, d * 0.93, -3 - 0.67 * d, -3),
            (x + 0.68 * l, d * 0.55, -4.5, -3.38),
            (x + 0.85 * l, 0.17, -3.86 - hook * 0.23, -3.57 - hook * 0.23),
        ],
        beak,
    )
    for a in (-1, 1):
        p = side(f, 5.52 if k == "kakuy" else 3.74, 2, a)
        n = unit(V([0.74 if k == "kakuy" else 0.31, a, 0.19]))
        socket(s, p, n, r, r * 0.97, False, True)
        if k in ("fan", "dove", "cropper"):
            s.oval("Bone", (10, a * 0.89, 1.46), (2.43, 1.41, 1.12), tilt(y=15))
        s.oval("Pitch", (x + 0.33 * l, d * 0.86 * a, 0.21 * d), (0.17 * l, 0.29, 0.34), tilt(y=13, z=-a * 11))
        if k in ("hornero", "rhea", "kelenken"):
            s.path(
                "Light",
                [side(f, q, 4 + 0.81 * sin(q * 0.5), a) for q in np.linspace(-8, 6, 16)],
                np.linspace(0.41, 1.02, 16),
                8,
            )
        if k == "basilisk":
            s.oval("Dark", (6, a * 2, -9), (2, 1.9, 5))
    if k in ("basilisk", "kelenken", "parrot", "condor"):
        for j in range(8):
            s.path(
                "Dark" if k != "condor" else "Liner",
                [(6 - j, 0, h * 0.44), (2 - j, 0, h + 1.41), (-1.5 * j, 0, h + 4 + 2 * sin(j * 0.6))],
                [2.64, 2.34, 0.33],
                10,
                10,
                0.52,
                X,
            )


def caiman(s):
    f = section(
        s,
        "Coat",
        [
            (-12, 0.1, 0, 0.24),
            (-9, 9, -5, 6),
            (0, 11, -4.8, 7),
            (6, 10, -3.44, 5),
            (13, 7.42, -3.81, 2),
            (20, 6, -3, 1.54),
            (28, 5, -3, 2.11),
            (31, 1, -2, 1),
        ],
    )
    lower(
        s,
        [(-1, 6, -7, -3), (6, 9.36, -8, -3), (17, 6.23, -6.3, -3), (27, 4.52, -6, -3), (30, 0.8, -4, -3)],
        "Light",
    )
    for a in (-1, 1):
        p = V([5, a * 7, 5])
        s.oval("Coat", p, (4, 3.48, 3.33))
        n = unit(V([0.67, a, 0.34]))
        socket(s, p + 2.95 * n, n, 1.92, 1.32, True)
        s.oval("Dark", (27.94, 2 * a, 1.9), (1.77, 1.41, 0.93))
        s.oval("Pitch", (28.61, 2 * a, 2.53), (0.83, 0.56, 0.42))
        line = [side(f, x, -2.54, a) for x in np.linspace(4, 29, 29)]
        s.path("Liner", line, 0.42)
        for j, p in enumerate(line[::2]):
            s.path(
                "Bone",
                [p, p + Y * a * 0.37 - Z, p + Y * a * 0.51 - Z * (2.4 + 1.21 * sin(j * 2))],
                [0.71, 0.57, 0.019],
                10,
                6,
            )
            s.oval("Dark", side(f, p[0], -0.41, a), (0.77, 0.33, 0.51))
