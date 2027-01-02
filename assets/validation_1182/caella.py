"""The adult goblin study. Profile coordinates are in the pilot's centimetre space."""

from math import cos, sin, exp, sqrt, pi, tau
from mathutils import Vector as V
import captain as c
from captain import X, Y, Z, bead, rings, cable, band, bodypiece

# Sections give height, half-width, front and back. Smooth between measured
# landmarks to keep both side views independent of the human captain's jaw.
SKULL = [
    (144.43, 0.52, 6.41, 4.23),
    (144.96, 3.18, 8.04, 1.1),
    (146.32, 4.94, 8.64, -2.37),
    (148.35, 6.37, 8.41, -5.73),
    (152.7, 7.91, 8.33, -8.37),
    (155.7, 7.72, 8.39, -9.23),
    (159.15, 7.87, 8.89, -9.54),
    (162.5, 7.48, 8.22, -8.61),
    (165.81, 5.83, 6.52, -6.84),
    (167.57, 3.39, 3.42, -4.78),
    (168.31, 0.27, 0.09, -0.67),
]


def section(profile, z):
    j = next((i for i in range(len(profile) - 1) if z <= profile[i + 1][0]), len(profile) - 2)
    a, b = profile[j : j + 2]
    left = profile[max(0, j - 1)]
    right = profile[min(len(profile) - 1, j + 2)]
    span = b[0] - a[0]
    t = (z - a[0]) / span
    return [
        a[n] * (1 - t) ** 2 * (1 + 2 * t)
        + b[n] * t * t * (3 - 2 * t)
        + t
        * (1 - t)
        * span
        * ((1 - t) * (b[n] - left[n]) / (b[0] - left[0]) - t * (right[n] - a[n]) / (right[0] - a[0]))
        for n in range(1, len(a))
    ]


def relief(y, z):
    side = y
    y = abs(y)
    # Slightly off-axis bridge, a hooked tip, heavy orbit and nasolabial groove.
    nose = abs(side - 0.23 * cos((z - 151.8) * 0.94))

    def g(h, k, w, d):
        return exp(-(((h - y) / w) ** 2) - ((k - z) / d) ** 2)

    # High cheek, recessed orbit, nose bridge, tip and wings, lips and chin.
    return (
        1.29 * g(4.62, 152.87, 2.27, 1.38)
        - 0.70 * g(4.81, 150.25, 1.35, 1.11)
        - 1.02 * g(3.36, 155.45, 2.48, 1.08)
        + 1.18 * g(2.52, 157.13 + side * 0.04, 2.67, 0.97)
        + 0.47 * g(0.6, 158.3, 0.39, 1.24)
        + 1.69 * exp(-((nose / 1.05) ** 2) - ((z - 154.42) / 3.6) ** 2)
        + 3.15 * exp(-((nose / 1.41) ** 2) - ((z - 151.7) / 1.4) ** 2)
        + 1.65 * g(1.55, 151.60, 0.71, 0.81)
        - 0.36 * g(2.09 + 0.41 * (151.71 - z), 150.36, 0.29, 1.69)
        + 0.62 * g(0, 149.44, 3.24, 1.54)
        + 0.23 * g(0.39, 150.16, 0.23, 0.54)
        - 0.41 * g(0, 147.3, 1.85, 0.44)
        + 0.54 * g(0, 146.18, 2.37, 1.03)
        - 0.24 * g(0, 146.05, 0.49, 0.8)
    )


def facepoint(y, z, offset=0):
    width, front, back = section(SKULL, z)
    x = sqrt(max(0, 1 - (y / width) ** 2))
    return V((0.5 * (front + back + (front - back) * x**0.79) + x * relief(y, z) + offset, y, z))


def head(mat):
    return ("head", mat)


def arch(t):
    return max(0, sin(pi * t))


def eye(s):
    def lid(t, upper):
        h = 0.16 * (2 * t - 1) + 155.22 + 0.079 * s
        return h + (0.618 if upper else -0.425) * arch(t) ** 0.78

    def lens(t, z, offset=0):
        y = 1.54 + 3.71 * t
        mid = (lid(t, True) + lid(t, False)) * 0.5
        swell = 0.43 * arch(t) ** 0.69 - 0.26 * (mid - z) ** 2
        return facepoint(y * s, z, 0.072 + swell + offset)

    def surface(t, v):
        return lens(t, lid(t, False) * (1 - v) + lid(t, True) * v)

    rings(
        head("Ivory"),
        [[surface(i / 48, v / 18) for i in range(49)] for v in range(19)],
        periodic=False,
        caps=False,
    )
    # Fit the iris to the visible aperture so it never protrudes through a lid.
    for mat, r, depth in [("Lash", 0.828, 0.014), ("Hazel", 0.735, 0.028), ("Pupil", 0.447, 0.048)]:
        rows = []
        for i in range(33):
            a = pi * (i / 32 - 0.5)
            t = (3.29 + r * sin(a) - 1.54) / 3.71
            lo = max(lid(t, False), 155.37 - r * cos(a))
            hi = min(lid(t, True), 155.37 + r * cos(a))
            rows.append([lens(t, lo + (hi - lo) * v / 13, depth) for v in range(14)])
        rings(head(mat), rows, periodic=False, caps=False)
    for t, z, r in [(0.48 - 0.07 * s, 155.66, 0.089), (0.47 + 0.105 * s, 155.19, 0.052)]:
        bead(head("Catchlight"), lens(t, z, 0.095), r, X, 14, 8)
    for upper in (True, False):

        def edge(t):
            return lens(t, lid(t, upper), 0.056)

        cable(
            head("Lash" if upper else "Lid"),
            [edge(i / 50) for i in range(51)],
            lambda t: 0.026 + (0.111 if upper else 0.056) * arch(t) ** 0.55,
            9,
        )

        # Transition from the rim into the socket.
        def fold(t, v):
            z = lid(t, upper) + v * (0.64 if upper else -0.46) * arch(t) ** 0.58
            return edge(t).lerp(facepoint(s * (1.54 + 3.71 * t), z, -0.039), v) + X * (0.057 * arch(v))

        rings(
            head("Sienna"),
            [[fold(i / 48, v / 10) for i in range(49)] for v in range(11)],
            caps=False,
            periodic=False,
        )
    for j in range(3):
        t = 0.722 + j * 0.048
        p = surface(t, 1) + X * 0.07
        cable(
            head("Lash"),
            [p, p + V((0.18, s * 0.17, 0.052)), p + V((0.21, s * (0.29 + 0.033 * j), 0.23))],
            lambda u: 0.054 * (1 - u) + 0.008,
            6,
        )

    def brow(t):
        return facepoint(
            s * (0.93 + t * 4.98), 156.96 + 0.83 * sin(t * pi * 0.77) + 0.21 * s - 0.23 * t, 0.086
        )

    cable(
        head("Umber"),
        [brow(i / 36) for i in range(37)],
        lambda t: 0.013 + 0.374 * arch(t) ** 0.27 + 0.059 * arch(t) ** 0.68,
        10,
    )
    for i in range(28):
        t = i / 30
        p = brow(t)
        cable(
            head("Chestnut"),
            [p - Z * 0.18 + X * 0.11, p + X * 0.24, p + Y * s * 0.25 + Z * 0.23 + X * 0.14],
            0.025,
            5,
        )


def ear(s):
    # Broad swept pinnae with a hollow centre, an outer helix and a second fold.
    def point(t, v):
        w = (1 - t) ** 0.82
        return V(
            (
                2.45 - 6.72 * t + 1.28 * sin(pi * t) + w * (1.44 * v * v + 0.18 * v),
                s * (6.77 + 13.09 * t + 0.74 * v * w),
                153.68 + 8.41 * t + v * w * (3.84 + 0.59 * sin(pi * t)) + 0.84 * arch(t),
            )
        )

    rows = [[point(i / 42, j / 14) for j in range(-14, 15)] for i in range(43)]
    rings(head("Sienna"), rows, periodic=False, caps=False)
    rings(head("Sienna"), [[p - X * 0.43 for p in row] for row in rows], periodic=False, caps=False)
    for j in (-1, 1):
        cable(
            head("Sienna"),
            [point(i / 42, j) - X * 0.188 for i in range(43)],
            lambda t: 0.077 + 0.51 * (1 - t) ** 0.63,
            12,
        )
    rings(
        head("Terra"),
        [[point(i / 38 * 0.77, v / 10 * 0.59) + X * 0.056 for v in range(-10, 11)] for i in range(39)],
        periodic=False,
        caps=False,
    )
    cable(
        head("Sienna"),
        [point(0.045 + i / 54, -0.51 + 0.79 * sin(pi * i / 66)) + X * 0.209 for i in range(38)],
        lambda t: 0.035 + 0.315 * (1 - t) ** 0.65,
        10,
    )


def portrait(cast):
    for label, hexcolor, rough in [
        ("Sienna", "a96d4d", 0.56),
        ("Terra", "88442e", 0.63),
        ("Ivory", "c6afa0", 0.53),
        ("Hazel", "66371d", 0.49),
        ("Lash", "261313", 0.6),
        ("Petal", "8d4739", 0.41),
        ("Catchlight", "fff4de", 0.19),
    ]:
        c.material(label, hexcolor, 0, rough, 4.4, 0.05, 0.081)
    for name in ("Pupil", "Hazel", "Ivory", "Lash"):
        c.materials[name].node_tree.nodes.get("Principled BSDF").inputs[
            "Specular IOR Level"
        ].default_value = 0.09

    def skull(a, z):
        width, front, back = section(SKULL, z)
        y = width * sin(a)
        if cos(a) > 0:
            return facepoint(y, z)
        return V((0.5 * (front + back + (front - back) * cos(a)), y, z))

    rings(
        head("Sienna"),
        [[skull(i * tau / 180, 144.43 + 23.88 * j / 144) for i in range(180)] for j in range(145)],
    )
    bodypiece("neck", "Sienna", [(135, 6.7, 6.8), (142, 4.82, 5.04), (147, 4.55, 4.77), (152, 5.42, 5.6)])
    for s in (-1, 1):
        eye(s)
        ear(s)
        # Lower lid and a broken fold along the cheek, fitted to the sculpture.
        for shape in [
            lambda t: (1.86 + t * 3.35, 154.72 - 0.74 * arch(t) ** 0.77 + 0.09 * s),
            lambda t: (2.16 + t * 1.29, 151.35 - 2.82 * t),
            lambda t: (0.32 + 0.46 * t, 157.54 + t * 1.57),
        ]:
            points = [shape(i / 27) for i in range(28)]
            cable(
                head("Terra"),
                [facepoint(s * y, z, 0.013) for y, z in points],
                lambda t: 0.011 + 0.063 * arch(t),
                7,
            )
        for y, z, r in [
            (4.93, 152.72, 0.115),
            (5.47, 152.54, 0.083),
            (4.18, 152.69, 0.061),
            (3.61, 153.06, 0.086),
            (5.15, 151.93, 0.073),
        ]:
            bead(head("Terra"), facepoint(s * y + 0.17, z + s * 0.12), (0.04, r, r), X, 10, 6)
        cable(
            head("Line"),
            [
                facepoint(s * (0.93 + 1.03 * i / 21), 151.07 + 0.24 * sin(pi * i / 21), 0.055)
                for i in range(22)
            ],
            lambda t: 0.019 + 0.154 * arch(t),
            9,
        )
        cast.lock(
            [
                (7.57, -0.08 * s, 165.73),
                (9.32, 3.91 * s, 161.98),
                (8.14, 6.37 * s, 158.05),
                (6.35, s * 6.83, 151.61),
                (6.67, s * 6.11, 146.75),
            ],
            0.94,
            "Chestnut",
            "Umber",
        )
        cast.lock(
            [
                (7.4, 0.53 * s, 165.81),
                (8.44, 4.43 * s, 162.61),
                (7.29, 6.52 * s, 159.6),
                (6.31, s * 7.73, 152.25),
            ],
            0.74,
            "Umber",
            "Chestnut",
        )

    def lip(t, u, sign):
        y = (2 * t - 1) * 3.19
        h = 148.77 - 0.29 * (2 * t - 1) ** 2 - 0.054 * cos(y * 2.32) + y * 0.045
        z = h + sign * arch(t) ** 0.79 * u * (0.467 if sign < 0 else 0.31 - 0.091 * cos(y * 3.18))
        return facepoint(y, z, 0.035 + arch(t) ** 0.61 * (0.27 * arch(u) + 0.17 * (1 - u)))

    for s in (-1, 1):
        rings(
            head("Petal"),
            [[lip(i / 50, j / 14, s) for i in range(51)] for j in range(15)],
            caps=False,
            periodic=False,
        )
    cable(
        head("Line"), [lip(i / 50, 0, 1) + X * 0.061 for i in range(51)], lambda t: 0.021 + 0.05 * arch(t), 7
    )


# The waist seam and hip panels are cut from the same elliptical sections.
BODICE = [
    (94, 13.52, 9.32, -9.71),
    (100, 12.35, 9.26, -8.94),
    (105, 12.09, 9.63, -8.93),
    (113, 14.26, 10.37, -9.58),
    (117, 15.75, 11.48, -10.41),
    (123, 16.78, 12.36, -11.72),
    (128, 16.45, 11.37, -11.27),
    (134, 16.73, 9.11, -10.08),
    (138, 14.72, 7.91, -9.46),
    (143, 6.35, 6.37, -6.85),
]
SKIRT = [
    (47, 26.43, 16.67, -17.82),
    (68, 23.04, 14.25, -16.29),
    (81, 21.11, 13.11, -15.13),
    (87, 20.12, 12.51, -13.82),
    (94, 16.46, 10.51, -11.46),
    (101, 13.66, 9.67, -9.94),
]


def bodice(a, z):
    width, front, back = section(BODICE, z)
    y = width * sin(a)
    x = 0.5 * (front + back + (front - back) * cos(a))
    # A continuous cloth surface spans the chest and eases into the side seams.
    roll = exp(-(((z - 123.86) / 6.65) ** 2))
    x += max(0, cos(a)) * roll * (2.56 + 1.18 * exp(-(((abs(y) - 6.68) / 5.29) ** 2)))
    pleats = 0.107 * sin(15 * a + 0.09 * z) + 0.098 * sin(9 * a - 0.27 * z)
    return V((x + cos(a) * pleats, y + sin(a) * pleats, z))


def tunic(cast):
    rings(
        ("spine", "Cream"), [[bodice(i * tau / 96, 96 + 47 * j / 62) for i in range(96)] for j in range(63)]
    )
    # Two curved facing seams and a row of hooks below the shawl.
    for s in (-1, 1):
        for a, mat in [(0.71, "Cord"), (0.762, "Brass")]:
            line = []
            for i in range(49):
                z = 103 + 30 * i / 48
                angle = (a - 0.19 * exp(-(((z - 105) / 9) ** 2))) * s
                line.append(bodice(angle, z) + X * 0.061)
            cable(("spine", mat), line, 0.099, 8)
    for h in (106, 110, 114, 118, 122, 126):
        bead(("spine", "Brass"), bodice(0, h) + X * 0.19, (0.43, 0.54, 0.54), Z, 14, 8)
    bodypiece(
        "pelvis",
        "Petrol",
        [(76, 9.5, 15.18), (84, 10.03, 17.18), (92, 9.34, 15.15), (100, 8.29, 12.75)],
        (0, 0),
        n=64,
    )
    band("pelvis", "Petrol", 100.81, 9.82, 10.37, 14.13, trim="Cord")
    band("pelvis", "Hide", 100.29, 5.04, 10.81, 14.48, trim="Brass")
    c.rosette("pelvis", (11.16, 0, 100.29), X, 3.57)
    for i in range(17):
        a = pi * (i + 1) / 9
        bead(("pelvis", "Brass"), (10.88 * cos(a), 14.47 * sin(a), 100.28), 0.33)
    p = V((10.71, 13.55, 90.64))
    cable(("pelvis", "Hide"), [(7.04, 12.07, 101.71), (8.3, 13.43, 97.25), p], 1.15, 10)
    bead(("pelvis", "Hide"), p, (3.54, 4.04, 6.32), Z, 24, 14)
    bead(("pelvis", "Welt"), p + Z * 2.71 + X * 0.84, (3.24, 4.13, 3.49), Z, 24, 12)
    bead(("pelvis", "Brass"), p + X * 3.89, 0.79)
    cast.hood(articulated=True)

    # The back of the short mantle is one panel. Its side cuts end above the elbow.
    def wrap(u, t):
        opening = 0.41 + 0.35 * t
        a = opening + (tau - 2 * opening) * u
        d = abs(sin(a))
        z = 142.56 - t * (36.24 - 15.01 * d**4 + 2.36 * cos(3 * a))
        width = 11.43 + 8.36 * sin(t * pi * 0.68)
        grain = (0.87 * t + 0.27) * cos(19 * a + 0.94 * t)
        x = (14.4 + 2.79 * arch(t) + grain) * cos(a)
        if x > 0:
            x += max(0, cos(a)) * (2.71 * arch(t) + 0.65)
        x *= 1 - 0.39 * max(0, min(1, (z - 129) / 9))
        return V((x, (width + grain) * sin(a), z))

    rows = [[wrap(i / 152, j / 40) for i in range(153)] for j in range(41)]
    rings(("spine", "Teal"), rows, caps=False, periodic=False)
    for i in (0, -1):
        cable(("spine", "Cord"), [row[i] for row in rows], 0.227, 10)
    for j in (-1, -3):
        cable(("spine", "Cord"), rows[j], 0.16)
    c.rosette("spine", wrap(0.5, 0.669) - X * 1.04, -X, 2.61)


def panels(s, thigh):
    def panel(a, t):
        z = 99.8 - t * (46.6 - 7.41 * cos(a) - 2.51 * cos(5 * a))
        half, front, back = section(SKIRT, z)
        taper = max(0, (z - 92) / 8)
        half -= 2.12 * taper
        front -= 1.12 * taper
        back += 1.72 * taper
        fold = (0.25 + 1.04 * t) * sin(13 * a + 0.88 * t)
        return V(
            (0.5 * (front + back + (front - back) * cos(a)) + fold * cos(a), s * (half + fold) * sin(a), z)
        )

    for j, (start, end) in enumerate(((0.013, 0.26), (0.26, 1.09), (1.09, 2.29), (2.29, pi + 0.002))):
        rows = [[panel(start + (end - start) * k / 34, i / 42) for k in range(35)] for i in range(43)]
        rings((thigh, ["Petrol", "Teal", "Petrol", "Teal"][j]), rows, caps=False, periodic=False)
        for row in (rows[-1], rows[-3]):
            cable((thigh, "Cord"), row, 0.147, 8)
        cable((thigh, "Brass" if j == 1 else "Cord"), [row[0] for row in rows], 0.14)
        if j == 1:
            for i in range(4, 32, 6):
                path = [rows[35][i], rows[37][i + 2], rows[39][i], rows[37][i - 2]]
                cable((thigh, "Cord"), path, 0.109, 6, closed=True)
