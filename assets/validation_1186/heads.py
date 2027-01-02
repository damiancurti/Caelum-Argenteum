"""Local anatomy in centimetres. The origin is between the ears, facing X."""

from orbits import socket
from sculpt import V, Y, Z, pi, sin, cos, tau, tilt, unit, np


def horn(s, p, tip, thickness=2.3, material="Bone"):
    q = V([p, *tip])
    r = np.linspace(1, 0.015, len(q)) ** 0.77
    s.path(material, q, r * thickness, 16, 32)
    for a in np.linspace(0.07, 0.88, 10):
        i = int(a * (len(q) - 1))
        x = a * (len(q) - 1) - i
        v = unit(q[i + 1] - q[i])
        pt = q[i] * (1 - x) + q[i + 1] * x
        w = thickness * (1 - a) ** 0.77
        s.path("HornTip", [pt - v * 0.09, pt, pt + v * 0.07], [w, w * 1.07, w], 13)


def eyes(s, x, y, z, r, angle=36):
    for a in [-1, 1]:
        p = V([x, y * a, z])
        rot = tilt(z=a * angle)
        for mat, o, scale in [
            ("Pitch", 0, (0.87, 1.19, 1.06)),
            ("Eye", 0.38, (0.69, 0.94, 0.89)),
            ("Pitch", 0.91, (0.18, 0.44, 0.69)),
            ("Glint", 1.08, (0.093, 0.18, 0.17)),
        ]:
            shift = [o, -0.13 if mat == "Glint" else 0, 0.31 if mat == "Glint" else 0]
            s.oval(mat, p + rot @ V(shift) * r, V(scale) * r, rot, 16, 10)


def bill(s, kind):
    dove = kind in ("dove", "cropper", "fan", "palomo")
    owl = kind in ("owl", "kakuy")
    s.oval("Coat", (0, 0, 0), (10, 9.3, 10.3), n=64, h=43)
    skull = s.parts[-1]
    s.oval("Light", (3.3, 0, -5.8), (6.93, 8.24, 5.36))
    beak = "Dark" if dove or kind == "condor" else "GoldTrim"
    reach = 16 if dove else 14 if owl else 23 if kind in ("kelenken", "hornero", "rhea") else 18
    hook = 1 if dove or kind in ("rhea", "hornero") else 6
    for side in [1, -1]:
        a = 2.8 if side == 1 else 1.41
        s.path(
            beak if side > 0 else "HornTip",
            [
                (7, 0, -2 + side * a),
                (10, 0, -2.4 + side * a),
                (reach - 1, 0, -3 + side * 0.62),
                (reach, 0, -3 - hook if side > 0 else -4),
            ],
            [a * 1.31, a, 0.98, 0.12],
            16,
            19,
            1.28,
            Z,
        )
    for side in [-1, 1]:
        if owl:
            s.oval("Light", (7, side * 4.96, 1), (3.4, 4.5, 5.72), tilt(z=side * 22), 48, 32)
        n = unit(V([0.91, side * 0.42, 0.12] if owl else [0.57, side * 0.81, 0.14]))
        p = V([10.10, side * 5.84, 1.47] if owl else [5.84, side * 7.42, 1.47])
        r = 2.83 if owl else 1.53
        socket(s, [skull, s.parts[-1]] if owl else [skull], p, n, r, r * 0.95,
               round_eye=True, skin="Light" if owl else "Coat", iris="Eye")
        if dove:
            s.oval("Bone", (10.5, side * 1.26, 1.02), (2.14, 1.29, 1.3))
        for j in range(9):
            s.path(
                "Dark" if j % 3 == 1 else "Coat",
                [(1, side * 5, 3 - j * 0.85), (-5, side * 7, 3 - j), (-11, side * 6.2, 1 - j * 1.07)],
                [2, 1.87, 0.04],
                7,
                6,
                0.37,
            )


def mammal(s, k):
    cat = k in ("cat", "angora", "jaguar", "puma", "tiger")
    dog = k in ("wolf", "wolfman", "hound", "maned", "dog", "mastiff", "familiar", "teju", "yagua")
    rodent = k in ("rat", "capybara", "kasogonaga")
    ox = k in ("bull", "cow", "ram", "ewe", "ao")
    long = k in ("horse", "mule", "guanaco")
    r = 9.38 if cat else 16 if dog else 19 if long else 14 if ox else 15 if rodent else 12
    if k == "hound":
        r = 19
    h = -9 if long else -6.9 if ox else -4
    w = 2.7 if k in ("rat", "hound") else 6.6 if k in ("mastiff", "bull", "cow") else 4.78
    start = len(s.parts)
    s.oval("Coat", (0, 0, 0), (11, 10, 11), n=72, h=49)
    if long:
        s.path(
            "Coat", [(2, 0, 0), (7, 0, -2), (13, 0, -6), (17, 0, -9)], [7.3, 7, 5.37, 4.2], 24, 17, 0.91, Y
        )
        s.path("Dark", [(5, 0, -5), (11, 0, -8.5), (17, 0, -11)], [4.94, 3.62, 2.82], 19, 14, 0.64, Y)
    else:
        s.oval("Dark", (r * 0.67, 0, h - 3.1), (r * 0.59, w * 0.95, 3.24))
    s.path("Coat", [(1, 0, 1), (r * 0.48, 0, h * 0.48 + 1.4), (r, 0, h)], [7, 5.38, w * 0.77], 38, 26, 1.2, Z)
    shells = s.parts[start:]
    for a in [-1, 1]:
        s.oval("Dark" if long else "Light", (r - 0.3, a * w * 0.51, h - 1.4), (w * 0.86, w * 0.82, 3.46))
        if k in ("pig", "boar"):
            s.oval("Flesh", (r + 1, 0, h), (4, 6, 4))
            s.oval("Pitch", (r + 4.7, 2 * a, h + 0.4), (0.5, 1, 1.2))
        else:
            s.oval("Pitch", (r + w * 0.6, 0, h + 0.68), (2.25, w * 0.76, 2.21))
            s.oval("Dark", (r + w * 0.83, a * w * 0.42, h + 0.63), (1.34, 0.91, 0.73))
        if k in ("bull", "boar", "wolfman", "familiar", "ao", "teju", "tiger", "yagua"):
            s.path(
                "Bone",
                [(r + 1, a * w * 0.91, h - 1), (r + 1.4, a * w, h - 4), (r + 1, a * w * 0.9, h - 6.5)],
                [1.18, 0.82, 0.01],
                12,
                10,
            )
        # Layered pinnae with a rolled rim.
        if dog or long or k in ("cat", "angora"):
            tip = 19 if k in ("wolf", "wolfman", "maned", "mule") else 15
            if k in ("hound", "dog", "mastiff"):
                tip = -5
            ear = V([[-2, 5 * a, 6], [-3, 9 * a, 8], [-5, 12 * a, tip]])
            if tip < 0:
                ear[1, 1] = 12 * a
            for off, m, width in [(0, "Dark", 4.96), (1.94, "Flesh", 3.19)]:
                s.path(m, ear + [off, 0, 0], [width, width * 0.79, 0.36], 16, 12, 0.45, Y)
        else:
            s.oval("Dark", (-2, 9 * a, 7), (2.38, 4.81, 4.2), tilt(x=29 * a))
            s.oval("Flesh", (-0.55, 9.51 * a, 7.43), (1.12, 3.13, 2.82))
        if k in ("ram", "ao"):
            arc = [(-4 + 6 * cos(t), a * (8 + 1.98 * t), 4 + 7 * sin(t)) for t in np.linspace(0.47, 6.11, 12)]
            horn(s, arc[0], arc[1:], 3.4)
        if k in ("bull", "cow"):
            horn(s, (-1, 6 * a, 6), [(2, 14 * a, 6), (6, 18 * a, 10), (9, 19 * a, 15)], 3.17)
        for j in range(12 if not long else 3):
            t = j / 11
            s.path(
                "Light" if j % 4 == 0 else "Coat",
                [
                    (4, 6 * a, 5 - 10 * t),
                    (0.3, (9.85 + 1.2 * sin(t * pi)) * a, 5 - 12 * t),
                    (-6, (11 + sin(t * 4)) * a, 2 - 14 * t),
                ],
                [1.26, 1.9, 0.01],
                7,
                7,
                0.6,
            )
        if k in ("jaguar", "tiger", "cat"):
            for j in range(7):
                s.path(
                    "Dark",
                    [
                        (8 - 0.44 * j, 3 * a, 6 + 0.62 * j),
                        (6 - j, 7 * a, 5 + 0.39 * j),
                        (4 - j, 9 * a, 4 + 0.45 * j),
                    ],
                    [0.1, 0.56, 0.04],
                    7,
                    6,
                )
        if cat or rodent:
            for j in range(7):
                s.path(
                    "Bone",
                    [
                        (r, 3 * a, h - 1),
                        (r + 2, 8 * a, h - j * 0.25),
                        (r + 1, (16 + j * 0.7) * a, h + 2 - j * 0.98),
                    ],
                    [0.095, 0.053, 0.01],
                    5,
                    7,
                )
        s.path("Dark", [(9, 2 * a, 4), (8.1, 6 * a, 5.48), (4, 9 * a, 5.2)], [0.5, 1.21, 0.22], 10, 9)
        p = V([8.23, 6.22 * a, 2.35])
        n = unit(V([0.75, 0.65 * a, 0.22]))
        socket(s, shells, p, n, 1.71, 1.23, iris="Eye")
    if cat:
        feline(s, k)


def palomo(s):
    # Use the exact approved neck profile. Replace the low-detail throat with
    # overlapping coverts, retaining the waxy cere and lateral pupil position.
    from palomo_art import EYE_ANGLE, EYE_HEIGHT, face as profile

    angles = np.linspace(-pi, pi, 56, endpoint=False)
    s.grid("Coat", [[profile(a, z) for a in angles] for z in np.linspace(133, 170.8, 41)])
    skull = s.parts[-1]
    s.paint("Gorget", "425d59", "Ash")
    s.paint("Mantle", "52506a", "Sable")
    s.paint("Feather", "828899", "Sable")
    for level in range(8):
        for i in range(24):
            a = tau * (i + 0.5 * (level % 2)) / 24
            p = profile(a, min(153, 140 + level * 1.88))
            d = V([cos(a), sin(a), 0])
            side = V([-sin(a), cos(a), 0])
            stem = "Gorget" if level in (2, 3, 4) else "Mantle" if level <= 6 else "Feather"
            s.path(
                stem,
                [p - 0.4 * d, p + 0.5 * d - 1.5 * Z, p + 0.7 * d - Z * 3.7],
                [1.3, 1.71, 0.05],
                7,
                6,
                0.23,
                side,
            )
    for side in (-1, 1):
        angle = side * EYE_ANGLE
        n = unit(V([cos(angle), sin(angle), 0.04]))
        # The original pigeon profile already includes a shallow depression.
        center = profile(angle, EYE_HEIGHT) + 0.49 * n
        socket(s, [skull], center, n, 1.91, 1.86, round_eye=True, iris="Eye")
    s.path(
        "Dark",
        [
            (10, 0, 157.7),
            (14.8, 0, 157.45),
            (17.8, 0, 156.9),
            (20.4, 0, 156.2),
            (22.8, 0, 155.1),
            (23.85, 0, 153.45),
        ],
        [4.4, 4.15, 3.3, 2.48, 1.5, 0.13],
        22,
        27,
        0.57,
        Y,
    )
    s.path(
        "Pitch",
        [(10, 0, 155), (14, 0, 154.68), (18, 0, 154.34), (23, 0, 153.7)],
        [3.74, 3.56, 2.8, 0.35],
        18,
        21,
        0.34,
        Y,
    )
    for side in [-1, 1]:
        s.oval("Bone", (14.6, 1.64 * side, 159.1), (3.41, 1.51, 1.4), tilt(y=18))
        s.oval("Pitch", (15.3, 3 * side, 158.9), (0.84, 0.25, 0.29), tilt(y=16))


def feline(s, kind):
    # Sparse breaks in the outline, dark lacrimal stripes, rosettes on the jaguar.
    for a in [-1, 1]:
        s.oval("Coat", (5.6, a * 6.1, 5.62), (4.67, 3.32, 1.77), tilt(x=a * 16, z=39 * a))
        s.path(
            "Dark",
            [(8.7, 5 * a, 1.55), (9.4, 4.21 * a, 0.12), (9.6, 4.61 * a, -2.42), (8.48, 6 * a, -5.42)],
            [0.18, 0.37, 0.28, 0.04],
            9,
            14,
        )
        if kind in ("jaguar", "tiger"):
            for j in range(37):
                t = 0.4 + j * 2.4
                z = 9.92 - 19 * j / 37
                r = (1 - (z / 11) ** 2) ** 0.5
                u = abs(cos(t))
                p = V((11 * r * sin(t), 10 * r * u * a, z))
                rot = tilt(y=-np.degrees(np.arcsin(z / 11)), z=a * np.degrees(np.arctan2(u, sin(t))))
                s.oval("Dark", p, (0.24, 0.84, 0.99), rot, 10, 6)
                if j % 3:
                    s.oval("Coat", p + rot[:, 0] * 0.22, (0.092, 0.44, 0.4), rot, 10, 6)
