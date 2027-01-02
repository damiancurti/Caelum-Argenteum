"""Portrait sculpt for the demon on the Caelum cover."""

from sculpt import V, X, Y, Z, np, pi, tau, unit, tilt, sin, cos
from scipy.interpolate import CubicSpline, PchipInterpolator


def ridged_horn(s, side):
    # A wide sweep out from the brow, rolling back and up at the tip.
    knots = V(
        [
            (1.5, 6, 164),
            (1, 10.5, 169),
            (1.8, 17, 174),
            (0.7, 24, 176),
            (-3, 29, 179),
            (-7, 31, 184),
            (-10, 30, 190),
            (-11.6, 27.5, 195),
        ]
    )
    knots[:, 1] *= side
    curve = CubicSpline(np.arange(len(knots)), knots)
    taper = PchipInterpolator(np.arange(len(knots)), [5.87, 6.18, 5.84, 4.89, 4.1, 3.07, 1.69, 0.027])
    angle = tau * np.arange(44) / 44
    up = X
    rings = []
    for t in np.linspace(0, 7, 209):
        axis = unit(curve(t, 1))
        up = unit(up - axis * (axis @ up))
        tangent = np.cross(axis, up)
        r = taper(t)
        corrugation = (0.5 + 0.5 * np.cos(t * 27 + 0.8 * np.sin(angle * 3 + t) + 0.22 * np.cos(t * 5))) ** 6
        radii = r * (
            1 + 0.022 * np.sin(angle * 8 + t * 2) + 0.011 * np.sin(17 * angle - t) + 0.073 * corrugation
        )
        rings.append(
            curve(t) + (np.outer(np.cos(angle), up) + np.outer(np.sin(angle), tangent)) * radii[:, None]
        )
    s.grid("Jet", rings)
    for t in np.linspace(0.21, 5.87, 21):
        i = int(round(208 * t / 7))
        ring = rings[i]
        s.path("Ridge", np.vstack((ring, ring[:1])), 0.093 * taper(t) / 5, 6)


def portrait(s, parts):
    s.set("head", (4.8, 0, 5.2))
    for m, c, k in [
        ("Jet", "211b1a", "Hide"),
        ("Ridge", "49352c", "Hide"),
        ("Brow", "54362d", "Skin"),
        ("Coal", "150f0e", "Sable"),
        ("Heat", "ed3511", ""),
        ("Core", "ffae38", ""),
        ("Fang", "e1c292", "Hide"),
        ("Mane", "38231f", "Sable"),
    ]:
        s.paint(m, c, k)
    s.oval("Brow", (-1, 0, 143), (9, 10, 13))
    for (b, m), (p, f, color) in parts.items():
        if b != "head":
            continue
        # Widen the brow and jaw and pull the nose forward over the upper lip.
        v = p.copy()
        x, y, z = v.T
        x *= 1.24
        y *= 1.39
        z[:] = 155 + (z - 155) * 1.13
        x += 1.42 * np.exp(-(((z - 151.5) / 3.34) ** 2) - (y / 3.12) ** 2)
        z += 0.21 * abs(y) * np.exp(-(((z - 156.5) / 2.4) ** 2))
        if m in ("Enamel", "Pupil", "Amber"):
            continue
        if m in ("Sable", "Chestnut", "Ash", "Umber"):
            mat = "Mane" if m == "Ash" else "Coal"
        else:
            mat = "Brow"
        s.add(mat, v, f)
    for a in [-1, 1]:
        ridged_horn(s, a)

        def sym(x, y, z):
            return V([x, y * a, z])

        # Leaf-shaped pinna with a raised outside rim and a recessed concha.
        def ear(t, u):
            w = 4.8 * max(0.005, sin(pi * t)) ** 1.27
            return sym(
                -1 - 7 * t + w * (u * u - 0.54) * 0.64, 9 + 13 * t - u * w * 0.49, 152 + 12 * t + u * w
            )

        ts = np.linspace(0, 1, 36)
        panel = V([[ear(t, u) for u in np.linspace(-1, 1, 16)] for t in ts])
        s.grid("Brow", panel, False, a == 1)
        s.grid("Brow", panel - X * 0.43, False, a != 1)
        s.grid(
            "Mouth",
            [[ear(t, u) + X * 0.04 for u in np.linspace(-0.72, 0.72, 14)] for t in ts[3:-4]],
            False,
            a == 1,
        )
        for j in (0, -1):
            s.path("Brow", panel[:, j], 0.14 + 0.67 * np.sin(ts * pi), 9)
        # Slanted eye, heavy orbit and malar plane.
        c = sym(10.4, 4.84, 156)
        rot = tilt(x=24 * a, z=20 * a)
        s.oval("Pitch", c, (1.63, 3.11, 1.18), rot)
        s.oval("Heat", c + X * 1.01, (0.83, 2.27, 0.68), rot)
        s.oval("Core", c + X * 1.74, (0.37, 0.73, 0.51), rot)
        s.path(
            "Brow",
            [sym(11.61, 0.24, 157.4), sym(11.47, 3.72, 158.47), sym(9, 7.8, 161.1), sym(4, 10.45, 162.91)],
            [0.72, 2, 2.06, 0.33],
            16,
            24,
        )
        s.path(
            "Coal",
            [sym(11.83, 0.32, 157.1), sym(12.57, 3.9, 157.92), sym(9.57, 7.91, 160.68), sym(4, 10, 162.3)],
            [0.37, 0.71, 0.93, 0.14],
            11,
            21,
        )
        s.path(
            "Brow",
            [sym(11.28, 2.91, 153.1), sym(10.42, 6.92, 153.98), sym(7, 9.11, 155.21), sym(4, 10.05, 153.74)],
            [0.22, 1.24, 1.52, 0.21],
            12,
            19,
        )
        s.oval("Brow", sym(12.31, 1.86, 151.43), (1.88, 1.72, 1.46), tilt(y=-28, z=a * 21))
        s.oval("Pitch", sym(13.92, 2.1, 150.86), (0.52, 0.82, 0.61), tilt(y=-25, z=23 * a))
        for j in range(3):
            s.path(
                "Mane",
                [
                    sym(12.4, 2.5, 152.28 - j * 0.73),
                    sym(11.2, 5.7, 151.68 - j),
                    sym(8.14, 8.91, 148.71 - j * 1.2),
                ],
                [0.08, 0.35, 0.07],
                8,
                11,
            )
        s.path(
            "Mouth",
            [sym(12.49, 0, 148), sym(11.8, 3.99, 147.81), sym(8.76, 6.35, 146.52)],
            [0.31, 0.53, 0.07],
            9,
            10,
        )
        s.path(
            "Fang",
            [sym(11.22, 3.86, 146.21), sym(12.39, 3.84, 148.11), sym(12.72, 3.39, 149.52)],
            [0.89, 0.54, 0.041],
            13,
            10,
        )
        for j in range(26):
            t = j / 25
            p = sym(9.32 - 13 * t, 6.74 + 4 * sin(t * pi), 146 + 10 * t + 1.2 * sin(3 * j))
            s.path(
                "Mane" if j % 4 == 0 else "Coal",
                [
                    p,
                    p + sym(1, 1.12, -3),
                    p + sym(-1.5 + 1.2 * sin(j * 2), 1.01, -6 + sin(j)),
                    p + sym(-7 + 2 * sin(j), 3, -12 + 2 * cos(j * 1.7)),
                ],
                [0.58, 0.82, 0.51, 0.02],
                9,
                12,
            )
    for j in range(-20, 21):
        t = j / 20
        p = V([10.2 - 3.1 * t * t, 7.1 * t, 146.7 - 0.31 * cos(j)])
        s.path(
            "Mane" if j % 5 == 0 else "Coal",
            [
                p,
                p + X * 0.87 - Z * 3,
                p - X * 0.51 - Y * 1.81 * t - Z * 8,
                p + X * 1.2 - Y * 6 * t - Z * (17 - 8 * t * t + 2 * cos(j)),
            ],
            [0.83, 1.21, 1.09, 0.03],
            8,
            16,
        )
