"""Cut period outfits and fitted armor directly on the rehearsal armatures."""

from sculpt import V, X, Y, Z, np, pi, tau, tilt, sin, cos
from wardrobe import COSTUME, OUTFITS, STYLES
from mantles import wrap

# Waist breadth, chest depth, shoulder and wrist centres, hip spacing, girth.
FITS = {
    "Ronnie": (18, 12.7, 23, 29, 11, 1),
    "Caella": (15, 12, 19, 25, 9, 0.9),
    "Rulo": (22, 16, 28, 33, 13, 1.17),
    "Domingo": (19, 13, 23, 29, 11, 1),
}


def band(s, m, z, x, y, r=0.37, dx=0, dy=0):
    s.ring(m, z, x, y, r, x=dx, y=dy)


def panel(s, m, rows, start, end, wave=0.16, pleats=13):
    # Cut an open sector out of a fitted cylinder. The opening varies at each seam.
    points = []
    for i, (z, x, y) in enumerate(rows):
        a = np.linspace(start[i], end[i], 70)
        fold = wave * (np.sin(pleats * a + i * 0.23) + 0.44 * np.sin((pleats + 8) * a - i * 0.4))
        points.append(np.stack(((x + fold) * np.cos(a), (y + fold) * np.sin(a), np.full_like(a, z)), 1))
    s.grid(m, points, False)
    return V(points)


def clothes(s, fit, kind, armor, female, officer):
    w, d, arm, hand, leg, k = fit
    rural = kind in ("RE", "RW", "RS", "Zupay", "rustic", "apron")
    formal = kind in ("F", "FW", "visiting")
    poor = kind in ("PS", "PE", "PW")
    bare = kind in ("CS", "RS", "PS", "apron", "rustic")
    jacket = not bare and not armor
    pants = "Pants"
    wrapped = female or kind in ("RW", "Zupay")
    top = "Accent" if female else "Shell" if bare or armor or officer or wrapped else "Linen"
    sleeve = "Shell"
    s.set("spine")
    waist = w - (1.37 if female else 1)
    s.loft(
        top,
        [
            (0, 0, 92, d * 0.71, w * 0.8),
            (0, 0, 96, d * 0.94, w + 0.5),
            (0, 0, 101, d * 0.97, waist + 0.8),
            (0, 0, 111, d + 0.51, w + 1),
            (0, 0, 120, d + 0.69, w + 1.1),
        ],
        48,
        24,
        15,
        0.021,
    )
    s.set("chest")
    s.loft(
        top,
        [
            (0, 0, 109, d - 0.38, w - 0.24),
            (0, 0, 118, d + 0.61, w + 1.8),
            (1 if female else 0, 0, 127, d + 1.34, w + 2.1),
            (0, 0, 135, d + 0.4, w + 2.63),
            (0, 0, 140, d - 1, w + 1.26),
            (0, 0, 144, 7, 9.8),
            (0, 0, 144.3, 6, 6.1),
        ],
        60,
        32,
        17,
        0.019,
    )
    s.oval("Coat", (0, 0, 143), (6.72, 6.61, 10))
    if not armor and not wrapped:
        s.loft(
            "Linen" if not officer else "Accent",
            [(0, 0, 141, 8.4, 9.6), (0, 0, 144, 8.67, 9.1), (0, 0, 148, 7.72, 8.2)],
            44,
        )
        band(s, "Piping", 147.81, 7.86, 8.3, 0.21)
        if formal or kind == "CW":
            panel(
                s,
                "Vest",
                [
                    (108, d + 0.86, w + 0.68),
                    (118, d + 1.67, w + 2.6),
                    (126, d + 2.35, w + 3.1),
                    (132, d + 1.96, w + 3),
                    (140, d + 0.4, w + 1.9),
                ],
                [-1.29, -1.25, -1.08, -0.88, -0.55],
                [1.29, 1.25, 1.08, 0.88, 0.55],
            )
            s.set("spine")
            s.loft(
                "Vest",
                [
                    (0, 0, 98, d + 0.3, w + 0.62),
                    (0, 0, 104, d + 0.27, w + 0.74),
                    (0, 0, 111, d + 1.04, w + 0.96),
                ],
                44,
            )
            s.set("chest")
        if jacket and not officer:
            rows = [
                (106, d + 2, w + 1.8),
                (116, d + 2.6, w + 3),
                (126, d + 3.26, w + 3.51),
                (134, d + 2.73, w + 3.44),
                (139, d + 1.64, w + 3),
                (143, 9, 12),
            ]
            gap = np.array([0.23, 0.25, 0.39, 0.49, 0.66, 0.8]) * (0.51 if kind in ("FW", "CW", "PW") else 1)
            mesh = panel(s, "Shell", rows, gap, tau - gap, 0.19)
            for a in (1, -1):
                edge = mesh[:, 0 if a == 1 else -1]
                s.path("Piping", edge, 0.23, 7)
                # Folded lapel with a stepped notch.
                p = edge[1:] + X * 0.61
                q = p + V(
                    [
                        [-0.1, 0, 0],
                        [0.21, a * 4, 0],
                        [-0.21, a * 6, -0.14],
                        [-0.4, a * 1.43, -0.88],
                        [-1.36, 4.1 * a, -1.73],
                    ]
                )
                s.grid("Revers", np.array([p, q]), False, a == 1)
                s.path("Revers", q, 0.52, 8)
                s.path("Piping", q + X * 0.42, 0.14, 6)
            s.set("spine")
            mesh = panel(
                s,
                "Shell",
                [
                    (88, d + 2.1, w + 3.1),
                    (95, d + 1.74, w + 2.81),
                    (104, d + 2.06, w + 2.37),
                    (111, d + 2.42, w + 2.51),
                ],
                [0.4, 0.27, 0.21, 0.24],
                [tau - 0.4, tau - 0.27, tau - 0.21, tau - 0.24],
            )
            s.path("Piping", mesh[0], 0.28)
            for a in (-1, 1):
                path = V([(d + 1.26, 6 * a, 99.31), (d - 0.92, 12 * a, 99.72), (d - 3.37, 16 * a, 100.4)])
                s.path("Revers", path, 1.34, 10, 9, 0.28, Z)
                s.path("Piping", path - Z * 1.21, 0.18)
            s.set("chest")
        if officer:
            s.path(
                "Accent",
                [(d + 0.12, 0, 109), (d + 1.73, 0, 124), (d + 1.29, 0, 134), (8.7, 0, 144)],
                0.42,
                8,
                16,
            )
            for a in [-1, 1]:
                s.oval("Accent", (0, arm * a, 139.3), (9, 8, 3.8))
                for j in range(13):
                    ang = -1.44 + 0.24 * j
                    s.path(
                        "Button",
                        [
                            (6.6 * sin(ang), (arm + 6.1 * cos(ang)) * a, 140.5),
                            (7.7 * sin(ang), (arm + 7.8 * cos(ang)) * a, 137.61),
                            (7.9 * sin(ang), (arm + 8.01 * cos(ang)) * a, 132.18 + sin(j)),
                        ],
                        [0.57, 0.66, 0.15],
                        8,
                        6,
                    )
        for j in range(7):
            z = 110 + j * 4.66
            x = d + np.interp(z, [110, 119, 128, 134, 138], [0.15, 1.12, 1.64, 0.96, -0.61])
            if formal or kind == "CW":
                x += 0.94
            if female:
                x += 0.81
            for a in [-1, 1] if officer else [0]:
                y = a * (4.1 + 0.38 * j)
                s.oval(
                    "Button" if formal or officer else "Piping",
                    (x - y * y * 0.019 + 0.32, y, z),
                    (0.47, 0.87, 0.87),
                    n=13,
                    h=9,
                )
        if rural or formal or female or kind in ("CE", "CW"):
            mat = "Cravat" if formal or rural else "Accent"
            for j in range(3):
                band(s, mat, 140 + j * 1.41, 10.62 - 0.57 * j, 11.62 - 0.64 * j, 1.26)
            s.oval(mat, (11.71, 0, 140), (2.7, 2.72, 2.66))
            for a in [-1, 1]:
                s.path(
                    mat,
                    [
                        (11, 0, 141),
                        (d + 1, 2 * a, 137),
                        (d + 3, 2.4 * a, 131),
                        (d + 3.77, 3 * a, 126 + a * 2),
                    ],
                    [1.16, 1.96, 2.42, 1.1],
                    12,
                    12,
                    0.31,
                    Y,
                )
    if officer:
        s.set("spine")
        s.loft(
            "Shell",
            [
                (0, 0, 92, d + 1, w + 2),
                (0, 0, 100, d + 1.45, w + 2),
                (0, 0, 110, d + 0.45, w + 0.9),
                (0, 0, 115, d, w + 0.84),
            ],
            40,
            19,
        )
    s.set("pelvis")
    s.loft(
        pants,
        [
            (0, 0, 78, 8, w * 0.79),
            (0, 0, 82, 12 * k, w + 1),
            (0, 0, 91, 12.2 * k, w + 1.32),
            (0, 0, 94, 10.41 * k, w - 0.5),
        ],
        46,
        19,
        13,
        0.021,
    )
    if rural or officer:
        for j in range(6):
            band(s, "Cravat", 94 + 1.27 * j, d + 0.92 + sin(j) * 0.36, w + 1.78, 1.18)
    if not jacket or rural or officer:
        s.loft("Harness", [(0, 0, 91, d + 1.4, w + 2.21), (0, 0, 96, d + 1.4, w + 2.21)], 46)
        for z in (91, 96):
            band(s, "EdgeCord", z, d + 1.54, w + 2.34, 0.21)
        s.oval("Button", (d + 1.72, 0, 93.5), (0.92, 4.32, 3.08))
        if rural:
            # Silver coins of the tirador, sewn to the broad leather belt.
            for a in (-1, 1):
                for j in range(6):
                    t = a * (0.31 + j * 0.19)
                    p = V([(d + 1.76) * cos(t), (w + 2.64) * sin(t), 93.6])
                    s.oval("Coin", p, (0.53, 1.74, 1.72), tilt(z=t * 57.3), 14, 8)
                    s.oval("Button", p + V([cos(t), sin(t), 0]) * 0.44, 0.46, n=8, h=6)
    for a, side in [(1, "L"), (-1, "R")]:
        s.set("upper_arm." + side)
        radius = 7.71 * k
        s.loft(
            sleeve,
            [
                (0, (arm + 2) * a, 106, 6 * k, 6 * k),
                (0, (arm + 2) * a, 113, radius, radius * 0.96),
                (0, (arm + 1) * a, 125, radius * 1.13, radius),
                (0, arm * a, 134, radius * 1.13, radius * 1.16),
                (0, arm * a, 139, 6.73 * k, 7.11 * k),
                (0, arm * a, 142, 0.41, 0.41),
            ],
            32,
            22,
            12,
            0.04,
        )
        s.set("forearm." + side)
        s.loft(
            sleeve,
            [
                (2, hand * a, 88, 5.87 * k, 5.56 * k),
                (1, (hand - 1) * a, 96, 6.37 * k, 6.44 * k),
                (0, (arm + 3.7) * a, 106, 7.41 * k, 7.61 * k),
                (0, (arm + 2) * a, 112, 7.1 * k, 6.81 * k),
                (0, (arm + 2) * a, 117, 4.6 * k, 4.72 * k),
            ],
            34,
            21,
            11,
            0.043,
        )
        for z in (89, 94):
            band(s, "Piping" if not officer else "Button", z, 6.4 * k, 6.2 * k, 0.32, 1.64, (hand - 0.6) * a)
        if poor:
            s.oval("Patch", (-4, (arm + 6) * a, 107), (3.9, 3.6, 6.2), tilt(y=14))
        s.set("thigh." + side)
        # Bombachas gather above the boot. City trousers hang straight.
        q = leg * a
        bag = 1.29 if rural else 0.98
        rows = [
            (0, q, 44, 7.41 * k * bag, 7.1 * k * bag),
            (0, q, 50, 8.31 * k * bag, 8.5 * k * bag),
            (0, q, 68, 10.5 * k * bag, 9.78 * k * bag),
            (0, q, 82, 11.54 * k, 10.46 * k),
            (0, q, 91, 9.74 * k, 9.8 * k),
            (0, q, 96, 6 * k, 6 * k),
        ]
        s.loft(pants, rows, 46, 25, 14, 0.058 if rural else 0.021)
        if officer or formal:
            s.path(
                "Accent" if officer else "Piping",
                [(0, q + a * (u + 0.14), z) for _, _, z, _, u in rows],
                0.42,
                7,
                15,
            )
        if poor:
            p = V([8.44 * k, q, 51 + 8 * a])
            s.oval("Patch", p, (1.4, 5.73, 6.47), tilt(y=9, z=-a * 8))
            for t in np.arange(18) * tau / 18:
                s.path(
                    "EdgeCord",
                    [p + [0.72, 4.3 * cos(t), 5.47 * sin(t)], p + [0.83, 5.32 * cos(t), 6.51 * sin(t)]],
                    0.113,
                    6,
                )
        s.set("shin." + side)
        if kind == "RS":
            s.oval(pants, (0, q, 47), (7.97 * k * bag, 7.93 * k * bag, 7.3), n=38, h=18)
        s.loft(
            pants,
            [
                (0, q, 9, 6 * k, 6 * k),
                (0, q, 14, 6.42 * k * bag, 6.42 * k * bag),
                (0, q, 24, 7.41 * k * bag, 7.23 * k * bag),
                (0, q, 39, 7.04 * k * bag, 7.21 * k * bag),
                (0, q, 47, 7.79 * k * bag, 7.77 * k * bag),
                (0, q, 53, 7.47 * k * bag, 7.51 * k * bag),
            ],
            38,
            25,
            14,
            0.046 if rural else 0.017,
        )
        if rural:
            for j in range(3):
                band(
                    s,
                    pants,
                    (37.4 if kind != "RS" else 12.7) + j * 2.63,
                    9.44 * k,
                    9.31 * k,
                    1.71 - j * 0.23,
                    0,
                    q,
                )
        if formal or kind in ("CW", "PW", "MAGIC") or female or officer:
            hem = (
                19
                if female or kind == "MAGIC"
                else 70
                if officer
                else 56
                if kind in ("CW", "FW", "PW")
                else 63
            )
            # Split at the centre so each half follows a thigh through the stride.
            s.set("thigh." + side)
            gap = 0.001 if female else 0.21 if kind == "MAGIC" else 0.17 if officer else 0.39
            start = V([gap, gap, gap * 0.87, gap * 0.71, gap * 0.61])
            end = pi - V([0.003, 0.003, 0.002, 0.001, 0.001])
            radii = [
                (hem, d + 10 if female else d + 4, w + 14 if female else w + 8),
                (hem + 7, d + 8 if female else d + 4, w + 12 if female else w + 7),
                (77, d + 4, w + 6),
                (88, d + 2.93, w + 4.74),
                (97, d + 0.3, w + 0.9) if officer else (99, d + 1.31, w + 2.1),
            ]
            mesh = panel(s, "Shell", radii, start if a == 1 else -end, end if a == 1 else -start, 0.73)
            for k2 in (0, 1):
                s.path("Piping" if kind != "MAGIC" else "Metal", mesh[k2], 0.46, 7)
    if formal or female or officer or kind in ("CW", "PW", "MAGIC"):
        s.set("pelvis")
        s.loft("Harness", [(0, 0, 93, d + 3.13, w + 4.32), (0, 0, 99, d + 2.14, w + 3.8)], 52)
        for z in (93, 99):
            band(s, "EdgeCord", z, d + (3.21 if z == 93 else 2.31), w + (4.43 if z == 93 else 3.89), 0.28)
        s.oval("Metal" if armor else "Button", (d + 2.8, 0, 96), (0.67, 3.42, 2.49))
    if kind == "apron":
        s.set("pelvis")
        skirt = panel(
            s,
            "Harness",
            [(54, 16, w + 5), (72, 17, w + 4), (92, 16, w + 3), (103, 14, w + 2)],
            [-0.91] * 4,
            [0.91] * 4,
        )
        s.path("EdgeCord", skirt[0], 0.42)


def headdress(s, kind, tier):
    s.set("head")
    a = np.arange(100) * tau / 100
    if kind in ("HF", "HR", "MAGIC"):
        rural = kind == "HR"
        r = 20.68 if rural else 18.2 if tier else 15.45
        top = 176 if rural else 178 if tier else 182
        brim = []
        for t in np.linspace(0, 1, 10):
            z = 164 + 0.88 * np.sin(2 * a) + t * t * ((1.5 if rural else 0.8) - 1.95 * np.cos(2 * a))
            brim.append(
                np.stack(((11.4 + (r - 10.7) * t) * np.cos(a), (10.78 + (r - 10.78) * t) * np.sin(a), z), 1)
            )
        s.grid("Felt", brim)
        s.grid("Felt", V(brim) - Z * 0.66, flip=True)
        s.path("Metal" if tier else "Revers", V([*brim[-1], brim[-1][0]]) - Z * 0.25, 0.44, 8)
        s.loft(
            "Felt",
            [
                (0, 0, 162, 12.51, 11.71),
                (0, 0, 166, 12.65, 11.76),
                (-0.51, 0, top - 3, 11.63, 10.65),
                (-0.68, 0, top - 1, 11.67, 10.55),
                (-0.66, 0, top, 10.26, 9.62),
                (-0.65, 0, top - 0.25, 0.03, 0.03),
            ],
            54,
            24,
        )
        s.loft("Harness" if rural else "Revers", [(0, 0, 164, 12.92, 12.06), (0, 0, 168, 12.84, 11.98)], 55)
        band(s, "Metal" if tier else "EdgeCord", 165, 13, 12.15, 0.26)
        s.oval("Metal" if tier else "Button", (9, -9, 166.4), (1.05, 2.19, 2.24), tilt(z=-44))
        if tier:
            for i in range(20):
                t = tau * i / 20
                s.oval("Metal", (12.94 * cos(t), 12.13 * sin(t), 167), (0.67, 0.67, 0.71), n=9, h=6)
        return
    if kind == "HW":
        s.oval("Felt", (-1, 0, 167), (13.57, 12.76, 11.5))
        for j in range(6):
            band(s, "Felt" if j != 2 else "Piping", 160 + j, 13.44, 12.53, 0.81)
        for j in range(31):
            t = j * tau / 31
            s.path(
                "Felt",
                [
                    (13.61 * cos(t) - 1, 12.73 * sin(t), 166),
                    (11.84 * cos(t) - 1, 11.28 * sin(t), 173),
                    (3 * cos(t), 3 * sin(t), 178),
                ],
                [0.53, 0.61, 0.21],
                8,
                10,
            )
        return
    if kind in ("HC", "HP", "kepi"):
        uniform = kind == "kepi"
        s.oval("Harness" if uniform else "Felt", (9, 0, 162.4), (8.41, 11.6, 0.93), tilt(y=10))
        s.loft(
            "Shell" if uniform else "Felt",
            [
                (0, 0, 162, 12.88, 11.67),
                (0, 0, 166, 13.13, 12.38),
                (-0.88 if uniform else 1, 0, 172, 13.54, 13.42),
                (-1.5, 0, 176 if uniform else 174, 12.86, 12.92),
                (-1, 0, 176 if uniform else 175, 0.01, 0.01),
            ],
            46,
            18,
            0 if uniform else 7,
            0.027,
        )
        band(s, "Button" if uniform else "Revers", 164.44, 13.14, 12.27, 0.71)
        if uniform:
            band(s, "Accent", 173.93, 13.51, 13.47, 0.57, -1.2)
            s.oval("Button", (13, 0, 168), (1.33, 2.37, 2.44))
        if not uniform:
            s.oval("Felt", (1.44, 0, 168.2), (14.17, 13.71, 7.87), tilt(y=9))
            for j in range(6):
                t = tau * j / 6
                s.path(
                    "Revers",
                    [
                        (1.44 + 13.89 * cos(t), 13.51 * sin(t), 166.91),
                        (1.44 + 12 * cos(t), 11 * sin(t), 172.34),
                        (1, 0, 176.17),
                    ],
                    0.17,
                    6,
                    12,
                )
        if kind == "HP":
            s.oval("Patch", (8, -10, 169), (1.86, 4.1, 3), tilt(z=-46))
        return
    heavy = kind == "HEAVY"
    size = 1.08 if heavy else 1
    s.loft(
        "Plate",
        [
            (0, 0, 160, 13 * size, 12.5 * size),
            (0, 0, 166, 13 * size, 12.6 * size),
            (0, 0, 171, 11 * size, 10.61 * size),
            (0, 0, 175, 7.7 * size, 7.5 * size),
            (0, 0, 177, 0.11, 0.11),
        ],
        52,
        24,
    )
    band(s, "Metal", 160, 13 * size, 12.5 * size, 0.8)
    for j in range(16):
        t = j * tau / 16
        s.oval("Metal", (13 * size * cos(t), 12.5 * size * sin(t), 162.34), 0.64, n=9, h=7)
    for a in (1, -1):
        s.path(
            "Metal",
            [(0, 12.6 * size * a, 161), (0, 12.32 * size * a, 168), (0, 7.48 * size * a, 175), (0, 0, 177.1)],
            0.54,
            10,
            19,
        )
    if kind != "LIGHT":
        mesh = panel(
            s,
            "Plate",
            [(140, 15, 14), (150, 14, 13.4), (161, 13, 12.62)],
            [1.37, 0.63, 0.77],
            [tau - 1.37, tau - 0.63, tau - 0.77],
        )
        s.path("Metal", mesh[0], 0.69)
        for a in (1, -1):
            s.oval("Metal", (2, a * 13, 155), (2.62, 0.87, 2.7))
            s.path("Metal", mesh[:, 0 if a == 1 else -1], 0.67)
    if heavy:
        for z, h, rx in [(147, 7, 14), (159, 3.4, 14.37)]:
            mesh = panel(
                s,
                "Plate",
                [(z - h, rx - 2, 11), (z, rx, 13), (z + h * 0.69, rx + 0.18, 13.48)],
                [-1.4] * 3,
                [1.4] * 3,
            )
            s.path("Metal", mesh[-1], 0.71)
        s.path("Metal", [(14.1, 0, 143), (15, 0, 155), (14.25, 0, 163)], [0.81, 1.41, 1.14], 10)
        for a in (1, -1):
            for j in range(4):
                t = a * (0.22 + j * 0.17)
                s.path(
                    "Pitch",
                    [(13.1 * cos(t), 12.86 * sin(t), 144), (14.43 * cos(t), 13.1 * sin(t), 149)],
                    [0.52, 0.51],
                    9,
                )


def footwear(s, fit, kind, tier):
    w, d, arm, hand, l, k = fit
    rope = kind in ("BS", "BP")
    heavy = kind == "HEAVY"
    iron = kind in ("MEDIUM", "HEAVY")
    shoe = "Plate" if iron else "Patch" if kind == "BP" else "Linen" if rope else "Harness"
    s.paint("Rope", "ba9767", "Cord")
    for a, side in [(1, "L"), (-1, "R")]:
        s.set("foot." + side)
        q = l * a
        scale = k * (1.12 if heavy else 1)
        for j in range(3 if rope else 1):
            s.oval(
                "Rope" if rope else "Pitch",
                (5 * k, q, 1.5 + 0.69 * j),
                (14 * k, 7.2 * scale, 0.84 if rope else 1.86),
                n=34,
            )
        s.oval(
            shoe, (5.38 * k, q, 5.06), (13.94 * k, 7.09 * scale, 3.83 if rope else 5.92), tilt(y=7), 32, 16
        )
        s.oval(shoe, (0.91, q, 7.2), (8.41 * k, 7.09 * scale, 6.3))
        if rope:
            for j in range(3):
                s.path(
                    "Rope",
                    [
                        (5 + j * 2, q - 6 * k, 5.6),
                        (6 + j * 2, q, 9.51 - j * 0.26),
                        (5 + j * 2, q + 6 * k, 5.6),
                    ],
                    0.37,
                    8,
                    10,
                )
        else:
            for j in range(3):
                s.path(
                    "Metal" if tier else "EdgeCord",
                    [
                        (6 + j * 2, q - 6.91 * scale, 5),
                        (8 + j * 2, q, 11.18 - 0.51 * j),
                        (6 + j * 2, q + 6.91 * scale, 5),
                    ],
                    0.48 if tier else 0.21,
                    8,
                    15,
                )
        s.set("shin." + side)
        height = 43 if iron else 37 if kind == "BR" else 22 if kind in ("BC", "LIGHT") else 0
        if not height:
            continue
        r = scale * (10.91 if kind == "BR" else 9.44 if iron else 8)
        s.loft(
            shoe,
            [
                (0, q, 5, 7.8 * scale, 7.36 * scale),
                (0, q, 11, 8.06 * scale, 7.73 * scale),
                (0, q, height * 0.79, r, r * 0.95),
                (0, q, height, r * 0.99, r),
            ],
            34,
            15,
            9,
            0.014,
        )
        for dz in (0, -2):
            band(s, "Metal" if tier else "EdgeCord", height + dz, r, r, 0.67, 0, q)
        if iron:
            s.path("Metal", [(8.16 * scale, q, 12), (r + 0.1, q, height * 0.8), (r, q, height)], 0.71, 9, 13)
            for j in range(3 if heavy else 1):
                band(s, "Plate", 14 + 3 * j, 8.84 * scale, 8.1 * scale, 1.26, 0, q)
        if kind == "BR":
            s.oval("Harness", (0, q, 34), (r * 1.03, r * 1.03, 3.34))
            s.oval("Button", (6, q - a * r * 0.89, 33.83), 1.28)


def gloves(s, fit, kind, tier):
    w, d, arm, hand, l, k = fit
    plate = kind in ("MEDIUM", "HEAVY")
    s.paint(
        "Glove",
        {"GC": "a57750", "GF": "d2c3a2", "GW": "655044", "GP": "7b6b50", "MAGIC": "2e2333"}.get(
            kind, "472920"
        ),
        "Broadcloth" if not tier else "Hide",
    )
    for a, side in ((1, "L"), (-1, "R")):
        s.set("hand." + side)
        p = V([2, hand * a, 85])
        s.oval("Glove", p, (5.79 * k, 5.91 * k, 6.56))
        for i in range(4):
            origin = p + V([4.31 * k, a * (i - 1.5) * 2.45 * k, 1.4])
            s.path(
                "Plate" if plate else "Glove",
                [origin, origin + [1, 0, -4.3], origin + [-1, 0, -7.2], origin + [-4, 0, -7.84]],
                [1.32 * k, 1.41 * k, 1.23 * k, 0.83 * k],
                10,
                11,
            )
        s.oval("Glove", p + V([1.8, -a * 4.5 * k, 0.04]), (2.18, 2.34, 4.62), tilt(y=-27))
        if plate:
            # Overlapping metacarpal shell and knuckle plates leave the palm flexible.
            s.oval("Plate", p + V([0.63, a * 4.67, 0.27]), (5.3, 2.24, 5.46), tilt(x=-9 * a))
            for j in range(4):
                u = V([6.17, a * (hand + (j - 1.5) * 2.49), 84.32])
                s.oval("Plate", u, (1.91, 1.48, 2.31), tilt(y=-16))
                s.oval("Metal", u + V([1.64, 0, 0.27]), (0.41, 0.61, 0.51), n=12, h=8)
        if kind == "GP":
            s.oval("Patch", p + V([3.9, a * 3.8, 1.3]), (1.52, 2.82, 2.62), tilt(z=a * 42))
        s.set("forearm." + side)
        if plate:
            r = (9.57 if kind == "HEAVY" else 8.37) * k
            s.loft(
                "Plate",
                [
                    (2, hand * a, 86, 6.68 * k, 6.7 * k),
                    (2, hand * a, 93, 7.21 * k, 7.21 * k),
                    (0, (arm + 3) * a, 108, r, r),
                    (0, (arm + 2) * a, 113, r + 0.61, r + 0.52),
                ],
                36,
                19,
                7,
                0.029,
            )
            for j in range(3 if kind == "HEAVY" else 1):
                band(s, "Metal", 112 - j * 3, r + 0.64, r + 0.6, 0.76, 0, (arm + 2) * a)
        else:
            s.loft(
                "Glove",
                [
                    (2, hand * a, 86, 6.3 * k, 6.47 * k),
                    (1.82, hand * a, 91, 6.54 * k, 6.31 * k),
                    (1.42, (hand - 0.43) * a, 95 if kind != "LIGHT" else 100, 7.46 * k, 7.23 * k),
                ],
                28,
            )
        for j in range(2 if tier or kind in ("GF", "GW") else 1):
            if plate:
                radius = 7.36 + j * 0.14
                band(
                    s,
                    "Coin" if j and tier == 3 else "Metal",
                    89 + j * 2.1,
                    radius,
                    radius,
                    0.57,
                    2.25,
                    (hand + 0.18) * a,
                )
            else:
                band(s, "Metal" if tier else "Piping", 89 + j * 2.1, 6.83 * k, 6.93 * k, 0.57, 2, hand * a)


def cuirass(s, fit, kind, tier):
    w, d, arm, hand, l, k = fit
    heavy = kind == "HEAVY"
    iron = kind in ("MEDIUM", "HEAVY")
    magic = kind == "MAGIC"
    s.set("spine")
    m = "Plate" if iron else "Harness" if not magic else "Shell"
    r = d + (4.51 if heavy else 3.22)
    s.loft(m, [(0, 0, 96, r - 1, w + 2.6), (0, 0, 103, r - 1.22, w + 2.18), (0, 0, 116, r, w + 3.02)], 42, 14)
    for j in range(4 if heavy else 2):
        band(
            s,
            "Metal" if j % 2 == 0 else m,
            100 + j * 3.72,
            r - 0.41 + j * 0.21,
            w + 2.65,
            0.71 if j % 2 == 0 else 1.6,
        )
    s.set("chest")
    s.loft(
        m,
        [
            (0, 0, 108, r, w + 3),
            (1, 0, 120, r + 1, w + 3.31),
            (1, 0, 130, r + 0.84, w + 4),
            (0, 0, 138, r - 0.36, w + 3.78),
            (0, 0, 144, 10, 11.5),
            (0, 0, 147, 9.5, 11),
        ],
        52,
        25,
        8,
        0.021 if iron else 0.013,
    )
    for j in range(2 + tier):
        band(s, "Metal" if j % 2 == 0 else m, 143 + j, 10.8, 12.72, 0.84)
    s.path(
        "Metal",
        [(r + 0.52, 0, 109), (r + 2.46, 0, 125), (r + 0.2, 0, 138), (10.12, 0, 144)],
        [0.43, 1.11, 0.74, 0.37],
        10,
        21,
    )
    for a in (-1, 1):
        for j in range(1 + tier):
            s.path(
                "Metal",
                [
                    (r + 2.31, 0, 118 - 3 * j),
                    (r + 1.05, a * 9, 123 - 2.8 * j),
                    (r - 3, a * 15, 130 - j * 2.1),
                    (r - 7, a * 20, 138 - j * 1.44),
                ],
                0.52,
                9,
                18,
            )
        if magic:
            for j in range(5):
                x = 9 + j
                s.path(
                    "Accent",
                    [
                        (x, 8 * a, 144 - j),
                        (r + 2.33, 6 * a, 131 - j),
                        (r + 2.1, 7 * a, 118 - j),
                        (r + 0.5, 8 * a, 109 - j),
                    ],
                    [1.36, 1.42, 1.73, 1.4],
                    9,
                    10,
                )
        if tier > 1:
            for j in range(5):
                s.oval("Metal", (r + 1.5 - j * 0.43, a * (6 + j * 1.86), 132 + j * 1.43), 0.91, n=12, h=8)
    for a, side in [(1, "L"), (-1, "R")]:
        if iron:
            s.set("upper_arm." + side)
            for j in range(4 if heavy else 2):
                rr = (12.64 if heavy else 10.51) + j * 0.76
                y = (arm - j * 0.46) * a
                z = 118 + j * 4.7 if heavy else 125 + j * 6
                s.loft(
                    "Plate",
                    [
                        (0, y, z, rr, rr),
                        (0, y, z + 4, rr + 0.41, rr + 0.14),
                        (0, y, z + 10, rr * 0.81, rr * 0.78),
                        (0, y, z + 13, rr * 0.41, rr * 0.31),
                        (0, y, z + 14, 0.01, 0.01),
                    ],
                    30,
                    12,
                )
                band(s, "Metal", z + 0.41, rr + 0.26, rr + 0.29, 0.61, 0, y)
            s.oval("Plate", (-2, (arm + 2) * a, 111), (9.38, 9.72, 9.76))
            s.oval("Metal", (-2, (arm + 11) * a, 111), (3.71, 0.81, 3.71))
            s.set("shin." + side)
            s.oval("Plate", (6.41, l * a, 48), (6.43 if heavy else 4.41, 9.31, 10.23))
            s.oval("Metal", (12.63 if heavy else 10.24, l * a, 48), (0.64, 3.1, 4.17))
        if kind == "LIGHT":
            s.set("forearm." + side)
            s.loft("Harness", [(2, hand * a, 96, 7.84, 7.86), (0, (arm + 3) * a, 109, 8.52, 8.47)], 27)
            band(s, "Metal", 107, 8.77, 8.71, 0.43, 0, (arm + 3) * a)
        if not magic:
            s.set("thigh." + side)
            for j in range(2 + int(heavy)):
                y = l * a
                z = 65 + j * 8
                s.loft(m, [(0, y, z, 12.74, 11.73), (0, y, z + 8.54, 12.21, 11.42)], 36)
                band(s, "Metal", z, 12.72, 11.74, 0.6, 0, y)
    if tier == 3:
        s.set("spine")
        band(s, "Coin", 104.25, r + 0.31, w + 3, 0.81)
        s.set("chest")
        band(s, "Coin", 144.21, 11.36, 13.1, 0.83)
        for i in range(12):
            angle = tau * i / 12
            s.path(
                "Metal",
                [
                    (r + 2.57, 2 * cos(angle), 126 + 2 * sin(angle)),
                    (r + 2.41, 6 * cos(angle), 126 + 6 * sin(angle)),
                ],
                [0.83, 0.07],
                8,
            )
        s.oval("Metal", (r + 2.8, 0, 126), (1.04, 3.05, 3.05))


def dress(s, i, row):
    spec = OUTFITS.get(i, {})
    kind = spec.get("style", COSTUME.get(i))
    tier = spec.get("tier", 0)
    fit = FITS[row["frame"]]
    w, d, arm, hand, l, k = fit
    female = row["frame"] == "Caella"
    officer = kind == "uniform"
    data = STYLES.get(kind, {})
    shell = data.get("shell", row["coat"]) if i in OUTFITS or kind == "RW" else row["coat"]
    trim = data.get("accent", row["trim"]) if i in OUTFITS or kind == "RW" else row["trim"]
    for m, c, finish in [
        ("Shell", shell, "Broadcloth"),
        ("Accent", trim, "Velvet"),
        ("Pants", data.get("trousers", "2c2931"), "Carbon"),
        ("Linen", "e4d3b5", "Broadcloth"),
        ("Vest", trim, "Velvet"),
        ("Cravat", "8d2223" if kind not in ("F", "FW") else "272029", "Velvet"),
        ("Piping", "bb9c68" if tier or officer else "9f856c", "Cord"),
        ("Harness", "40271e" if kind not in ("F", "FW") else "241f21", "Hide"),
        ("Revers", "221c20", "Velvet"),
        ("Coin", "b2b4b6", "Steel"),
        ("Button", "b08a4c", "Brass"),
        ("EdgeCord", "9c6d40", "Cord"),
        ("Patch", "786244", "Broadcloth"),
        ("Felt", "302527" if kind != "CS" else "6a614e", "Broadcloth"),
        ("Plate", "445365" if tier != 3 else "687685", "Steel"),
        ("Metal", ["876634", "63574d", "c3cdd9", "d9aa56"][tier], "Brass" if tier == 3 else "Steel"),
    ]:
        s.paint(m, c, finish)
    clothes(s, fit, kind, bool(tier), female, officer)
    hat = data.get("head")
    if kind in ("Zupay", "RW", "rustic"):
        wrap(
            s,
            arm + 2,
            d,
            "Shell" if kind != "rustic" else "Accent",
            "Accent" if kind != "rustic" else "Piping",
            kind == "rustic",
            kind == "Zupay",
        )
    if kind in ("urban", "visiting"):
        wrap(s, arm + 1, d, "Accent", "Piping", True)
    if tier:
        cuirass(s, fit, kind, tier)
        hat = kind
    if i not in OUTFITS:
        if officer:
            hat = "kepi"
        elif i not in (1, 5, 83, 84, 138):
            hat = None
        else:
            hat = "HR"
    if hat:
        headdress(s, hat, tier)
    footwear(s, fit, kind if tier else data.get("feet", "BR"), tier)
    gloves(s, fit, kind if tier else data.get("hands", "GW"), tier)
    if kind == "Zupay":
        for a, side in [(1, "L"), (-1, "R")]:
            s.set("hand." + side)
            for j in range(4):
                p = V([6.41, (hand + (j - 1.5) * 2.71) * a, 81.41])
                s.path(
                    "HornTip",
                    [p, p + X * 1.84 - Z * 4, p - X * 1.31 - Z * (8.2 + sin(j))],
                    [1.44, 1.04, 0.02],
                    11,
                    9,
                )
    if i == 84:
        s.set("hand.R")
        p = V([2.19, -30.37, 81.86])
        v = V([0.696, -0.33, -0.69])
        s.path("Braid", [p - v * 29, p - v * 18, p, p + v * 31], [4.51, 3.84, 1.44, 2.2], 14, 0, 0.54, Z)
        s.path("SteelTrim", [p + Z * 3, p + v * 67 + Z * 3], 1.41, 16)
        for t in (7, 29, 64):
            s.path("GoldTrim", [p + v * t + Z * 3, p + v * (t + 1) + Z * 3], 1.62, 14)
