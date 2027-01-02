"""Original weapon surfaces in local grip coordinates, in studio centimetres."""

from math import sin, cos, tau
import numpy as np
from sculpt import Mesh, V, X, Y, Z, unit, tilt, tint

# Material names here belong to the rehearsal shader, independent of item stats.
FINISHES = {
    "Iron": ("818b9a", "Steel"),
    "Razor": ("e4e8eb", "Edge"),
    "Blue": ("394350", "Gunmetal"),
    "Cobalt": ("263659", "Gunmetal"),
    "Etch": ("141b24", "Blackened"),
    "Ivory": ("ead7ac", "Hide"),
    "Inlay": ("eda852", "Gilt"),
    "Trim": ("b58448", "Brass"),
    "Walnut": ("734125", "Oak"),
    "Heart": ("985531", "Oak"),
    "Cord": ("b1966b", "Hide"),
    "Plait": ("582e23", "Hide"),
    "Cordovan": ("763231", "Velvet"),
    "Wool": ("205055", "Velvet"),
    "Core": ("62cfdc", ""),
    "Amberstone": ("b43d29", "Gilt"),
    "Kid": ("603c2d", "Hide"),
    "Seam": ("bf8550", "Hide"),
    "Lining": ("332325", "Hide"),
    "Paper": ("ddc897", "Hide"),
}
# The same three finish swatches are applied in the studio and the native room.
TIERS = [("996744", "d1a36d", "7e8792"), ("abb3c0", "e4d19f", "687789"), ("cc9446", "ffe19b", "444f62")]


def finish(palette, level):
    for name, hue in zip(("Trim", "Inlay", "Iron"), TIERS[level - 1]):
        if name in palette:
            palette[name][0] = tint(hue)
    return palette


class Work(Mesh):
    def __init__(self):
        super().__init__()
        for key, (hexcode, recipe) in FINISHES.items():
            self.paint(key, hexcode, recipe)
        self.set("weapon")

    def tube(self, m, a, b, r, r2=None, x=0, y=0, n=20):
        if r2 is None:
            r2 = r
        self.loft(
            m, [(x, y, a, 0.001, 0.001), (x, y, a, r, r), (x, y, b, r2, r2), (x, y, b, 0.001, 0.001)], n
        )

    def bar(self, m, c, h, bevel=0.15, rot=None):
        x, y, z = h
        b = min(x, y, z, bevel) * 0.84
        rows = []
        for t, d in [
            (-z, 0.002),
            (-z, 1 - b / min(x, y)),
            (-z + b, 1),
            (z - b, 1),
            (z, 1 - b / min(x, y)),
            (z, 0.002),
        ]:
            pts = V(
                [
                    (x - b, y),
                    (b - x, y),
                    (-x, y - b),
                    (-x, b - y),
                    (b - x, -y),
                    (x - b, -y),
                    (x, b - y),
                    (x, y - b),
                ]
            )
            rows.append(np.column_stack([pts * d, np.full(8, t)]))
        self.grid(m, V(rows) @ (np.eye(3) if rot is None else rot.T) + c)

    def spiral(self, m, z1, z2, r, width=0.12, turns=8, phase=0):
        t = np.linspace(0, 1, turns * 19)
        self.path(
            m,
            np.stack(
                [
                    r * np.cos(t * tau * turns + phase),
                    r * np.sin(t * tau * turns + phase),
                    z1 + (z2 - z1) * t,
                ],
                1,
            ),
            width,
            7,
        )

    def boss(self, c, r, side=1, gem="Core"):
        x, y, z = c
        self.oval("Trim", c, (r, r * 0.26, r))
        self.path(
            "Inlay",
            [
                (x + r * 0.76 * cos(t), y + side * r * 0.18, z + r * 0.76 * sin(t))
                for t in np.linspace(0, tau, 25)
            ],
            r * 0.09,
            7,
        )
        self.oval(gem, (x, y + side * r * 0.24, z), (0.58 * r, 0.35 * r, 0.58 * r), n=8, h=6)

    def sun(self, x, y, z, r, side):
        for j in range(12):
            t = j * tau / 12
            end = r * (1 if j % 2 == 0 else 0.8)
            self.path(
                "Inlay",
                [(x + l * cos(t), y, z + l * sin(t)) for l in [r * 0.32, r * 0.53, end]],
                [0.04 * r, 0.086 * r, 0.009 * r],
                6,
            )
        self.boss((x, y, z), r * 0.4, side, "Amberstone")

    def grip(self, z1=-8, z2=8, r=1.58):
        self.tube("Plait", z1, z2, r)
        self.spiral("Lining", z1, z2, r, 0.115, max(3, round((z2 - z1) * 0.97)))
        self.spiral("Seam", z1, z2, r + 0.016, 0.056, max(3, round((z2 - z1) * 0.97)), 0.93)
        for z in (z1, z2):
            self.tube("Trim", z - 0.62, z + 0.62, r * 1.17)
            self.ring("Inlay", z, r * 1.17, r * 1.17, 0.09)

    def blade(self, stations, groove=True):
        # A raised centre, hollow flats, forged shoulders and sharpened edges.
        profile = [
            (-1, 0),
            (-0.73, -0.62),
            (-0.32, -0.78),
            (0, -1),
            (0.32, -0.78),
            (0.73, -0.62),
            (1, 0),
            (0.73, 0.62),
            (0.32, 0.78),
            (0, 1),
            (-0.32, 0.78),
            (-0.73, 0.62),
        ]
        pts = V([[(x + w * u, v * d, z) for u, v in profile] for z, x, w, d in stations])
        for j in range(len(profile)):
            self.grid("Razor" if j in (0, 5, 6, 11) else "Iron", pts[:, [j, (j + 1) % 12]], False)
        if groove:
            for a in (-1, 1):
                for off in (-0.24, 0.24):
                    self.path(
                        "Blue",
                        [(x + w * off, a * d * 0.855, z) for z, x, w, d in stations[:-1]],
                        0.077,
                        7,
                    )
                self.path("Inlay", [(x, a * d, z) for z, x, w, d in stations[:3]], 0.065, 8)


def swords(s, k):
    great = k == "greatsword"
    bottom, stop = (-9, 25) if great else (-8, 8)
    s.grip(bottom, stop, 1.58)
    s.oval("Trim", (0, 0, bottom - 1.94), (2.48, 2.22, 3.1 if great else 2.25), n=12)
    for sign in [-1, 1]:
        s.boss((0, sign * 2, bottom - 1.94), 1.05, sign, "Amberstone")
    width = {"dagger": 5.6, "machete": 5.1, "sword": 11, "greatsword": 16}[k]
    h = stop + 1
    for a in (-1, 1):
        bend = a * 2.6 if great else -a * 1.6 if k == "dagger" else -0.71
        s.path(
            "Trim",
            [
                (a * x, 0, h + t * bend)
                for x, t in [(0, 0), (width * 0.4, 0.01), (width * 0.83, 0.72), (width, 1)]
            ],
            [1.65, 1.18, 0.76, 1.02],
            14,
            21,
        )
        s.oval("Inlay", (a * width, 0, h + bend), (1.18, 1.04, 1.28))
        s.boss((0, a * 1.55, h), 1.54, a)
    if k == "sword":
        # Open knuckle bow and three swept brass branches.
        for j in [-1, 0, 1]:
            s.path(
                "Trim",
                [(9, 0, h), (10, j * 3, h - 3), (10, j * 3.5, 1), (7, j * 2.2, -6), (1, 0, -9)],
                [0.9, 0.55, 0.46, 0.53, 0.75],
                10,
                26,
            )
        s.loft(
            "Trim", [(0, 0, 7.8, 4.5, 5.4), (0, 0, 8.4, 5, 5.7), (0, 0, 10, 3, 3.8), (0, 0, 10.8, 2, 2.1)]
        )
        s.blade(
            [
                (10, 0, 2.1, 0.65),
                (15, 0, 2.1, 0.58),
                (28, 0, 1.98, 0.5),
                (54, 0.7, 1.83, 0.45),
                (74, 3.1, 1.72, 0.35),
                (85, 5.4, 1.44, 0.29),
                (91, 8, 0.02, 0.01),
            ]
        )
    elif great:
        s.tube("Blue", 26, 40, 1.93)
        for a in [-1, 1]:
            s.path("Iron", [(0, 0, 37), (a * 4, 0, 39), (a * 7, 0, 44)], [1.9, 1.26, 0.04], 12, 10)
            s.sun(0, a * 2, 32, 2.1, a)
        s.blade(
            [
                (39, 0, 3.09, 0.84),
                (44, 0, 3.3, 0.78),
                (57, 0, 2.8, 0.64),
                (99, 0, 2.46, 0.58),
                (122, 0, 1.91, 0.4),
                (136, 0, 0.04, 0.02),
            ]
        )
    elif k == "machete":
        s.blade(
            [
                (9, 0, 1.88, 0.49),
                (14, 0.2, 2.02, 0.47),
                (37, 1.1, 2.81, 0.4),
                (51, 2.12, 3.58, 0.33),
                (56, 2.84, 3.2, 0.25),
                (62, 6, 0.03, 0.01),
            ],
            False,
        )
        for j in range(3):
            s.oval("Trim", (-0.47, 0, 11 + j * 2), (0.36, 0.64, 0.36))
    else:
        s.blade(
            [
                (9, 0, 2.27, 0.65),
                (12, 0, 2.4, 0.58),
                (20, 0.3, 2.03, 0.46),
                (31, 0.53, 1.41, 0.31),
                (40, 1.86, 0.03, 0.02),
            ]
        )
        for j in range(3):
            s.ring("Trim", -7 + j * 6.6, 1.69, 1.69, 0.13)


def axe(s, k):
    top, base, r, spread = {
        "hatchet": (29, -10, 1.48, 6.3),
        "axe": (54, -12, 1.73, 9.4),
        "war_axe": (81, -18, 1.98, 14.1),
        "halberd": (101, -50, 1.78, 12.4),
        "pickaxe": (47, -22, 1.84, 10),
    }[k]
    s.tube("Walnut", base, top + 3, r, r * 0.88)
    s.tube("Blue", base - 1.6, base + 1, r * 1.11)
    for z in [base + 1, top - 10, top - 8, top + 3]:
        s.ring("Trim", z, r, r, 0.28)
    s.grip(-6.4, 6.4, r)
    if k in ("war_axe", "halberd"):
        s.grip(20, 34, r)
    s.tube("Blue", top - 5, top + 3.5, 3.21, 2.63, n=12)
    for side in [-1, 1]:
        s.boss((0, side * 2.83, top), 2.01, side, "Inlay")
    if k == "pickaxe":
        for a in [-1, 1]:
            s.path(
                "Iron",
                [(0, 0, top), (a * 9, 0, top - 0.6), (a * 18, 0, top - 3.5), (a * 27, 0, top - 8)],
                [3.5, 2.56, 1.94, 0.07 if a > 0 else 1.2],
                10,
                19,
                0.8,
                Z,
            )
        s.bar("Razor", (-26, 0, top - 7.6), (2.32, 3.4, 0.44), rot=tilt(y=-29))
        return
    # Axes use a curved beard, a separate grind and a contrasting socket.
    for side in [1, -1] if k == "war_axe" else [1]:
        for start, end, metal in [(0, 0.82, "Iron"), (0.82, 1, "Razor")]:
            rings = []
            for f in np.linspace(start, end, 9):
                q = []
                for t in np.linspace(-1, 1, 27):
                    x = 1 + spread * f * (1.71 - 0.33 * t * t + 0.21 * max(-t, 0))
                    z = top + spread * (0.29 * t + 0.72 * t * f**1.8 - 0.27 * f * f)
                    d = (2.39 - 1.49 * f) * (1 if f <= 0.82 else max(0.02, (1 - f) / 0.18))
                    q.append((side * x, d, z))
                rings.append(q + [(x, -y, z) for x, y, z in reversed(q)])
            s.grid(metal, rings, flip=side < 0)
        for a in [-1, 1]:
            s.sun(side * spread * 0.89, a * 1.91, top - 0.62, spread * 0.3, a)
    if k == "halberd":
        s.path("Blue", [(0, 0, top), (-7, 0, top - 1), (-14, 0, top - 9)], [3.6, 2.1, 0.02], 12, 16)
        s.blade(
            [
                (top + 2, 0, 1.8, 0.88),
                (top + 6, 0, 2.6, 0.8),
                (top + 14, 0, 2.4, 0.65),
                (top + 34, 0, 0.03, 0.02),
            ]
        )
    elif k != "war_axe":
        s.bar("Blue", (-4, 0, top), (3, 2.45, 3.5), 0.65)


def poles(s, k):
    if k in ["spear", "javelin"]:
        long = k == "spear"
        low, tip = (-81, 82) if long else (-57, 60)
        s.tube("Heart", low, tip, 1.51, 1.21)
        s.tube("Blue", low - 5, low + 3, 0.07, 1.8)
        s.grip(-7, 7, 1.52)
        s.tube("Blue", tip - 9, tip + 1, 1.83, 1.46)
        for z in (low + 3, tip - 8, tip - 5, tip):
            s.ring("Trim", z, 1.7, 1.7, 0.23)
        s.blade(
            [
                (tip, 0, 1, 0.7),
                (tip + 3, 0, 3.9 if long else 2.38, 0.85),
                (tip + 8, 0, 3.2 if long else 2, 0.67),
                (tip + (30 if long else 19), 0, 0.01, 0.01),
            ]
        )
        if long:
            for a in [-1, 1]:
                for x in [-1, 1]:
                    s.path(
                        "Cordovan",
                        [
                            (0, 2 * a, tip - 7),
                            (3 * x, 4 * a, tip - 11),
                            (4 * x, 5 * a, tip - 19),
                            (2 * x, 5 * a, tip - 26),
                        ],
                        [1.3, 1.75, 1.19, 0.09],
                        10,
                        18,
                        0.19,
                        X,
                    )
    elif k == "flail":
        s.tube("Walnut", -9, 35, 1.67, 1.5)
        s.grip(-7, 7)
        s.tube("Trim", 30, 36, 2.05, 2.8)
        for z in [-9, 28, 32, 35]:
            s.ring("Inlay", z, 2, 2, 0.31)
        s.set("chain")
        for j in range(7):
            r = X if j % 2 else Y
            s.path(
                "Iron" if j % 2 else "Blue",
                [r * 1.37 * sin(t) + Z * (j * 3.16 + 2.42 * cos(t)) for t in np.linspace(0, tau, 26)],
                0.49,
                9,
            )
        c = Z * 27
        s.oval("Blue", c, 6.64, n=24, h=13)
        s.ring("Trim", 27, 6.6, 6.6, 0.43)
        for z in [-0.61, 0, 0.61]:
            for j in range(7):
                a = tau * (j + z * 0.7) / 7
                v = unit(V([cos(a), sin(a), z * 1.54]))
                s.path("Razor", [c + v * r for r in (5.93, 6.91, 11.42)], [1.71, 1.48, 0.015], 9)
    else:
        # Braided throwing cords, with separate stitched leather covers.
        s.grip(-5, 6, 1.26)
        for j in range(3):
            x = (j - 1) * 12
            y = (j % 2) * 5 - 2
            p = V((x, y, -39 + 5 * j))
            for a in [-1, 1]:
                s.path(
                    "Cord" if a == 1 else "Plait",
                    [
                        (a * 0.26, 0, -4),
                        (x * 0.55 + a * 0.26, y, -15),
                        (x + a * 0.26, y, -26),
                        p + [a * 0.25, 0, 1],
                    ],
                    0.36,
                    9,
                    20,
                )
            s.oval(["Plait", "Cordovan", "Walnut"][j], p, (4.2, 4.2, 5.36))
            s.ring("Seam", p[2], 4.18, 4.18, 0.17, x, y)
            s.path(
                "Cord",
                [p + V([4.19 * cos(t), 0, 5.38 * sin(t)]) for t in np.linspace(0, tau, 32)],
                0.15,
                7,
            )
            s.tube("Trim", p[2] + 4, p[2] + 6, 1.07, 0.92, x, y)


def ranged(s, k):
    # X is the top of the receiver, Z is the direction of the muzzle.
    cross = k == "crossbow"
    twin = k == "shotgun"
    end = 58 if cross else 73 if twin else 88
    s.loft(
        "Walnut",
        [
            (x, 0, z, w, d)
            for z, x, w, d in [
                (-23, -5, 0.2, 0.2),
                (-22, -5, 6, 2.3),
                (-20, -4.9, 6.1, 2.53),
                (-13, -3, 4.53, 2.26),
                (-8, -1.8, 2.52, 1.83),
                (-4, -0.6, 2.02, 1.57),
                (2, 0.05, 1.68, 1.56),
                (6, 0.18, 2, 1.72),
                (11, 0.22, 2.76, 2.17),
                (18, 0.68, 2.31, 2.04),
                (36, 1.25, 1.72, 1.91),
                (42, 1.39, 1.61, 1.92),
                (43, 1.36, 0.02, 0.02),
            ]
        ],
        26,
    )
    s.oval("Trim", (-5, 0, -22), (6.26, 2.54, 0.93))
    s.bar("Blue", (1.13, 0, 11), (3.26, 2.17, 6.8), 0.62)
    for a in [-1, 1]:
        s.sun(-3.56, 2.31 * a, -15.2, 3.25, a)
        s.bar("Trim", (0.82, a * 2.12, 10.7), (2.26, 0.24, 5.52), 0.75)
        for j in (6.81, 15.11):
            s.oval("Iron", (0.86, a * 2.42, j), (0.45, 0.2, 0.45))
        s.sun(1.0, 2.39 * a, 10.8, 2.05, a)
        s.path("Inlay", [(-6, a * 2.1, -20), (-4.1, a * 2.06, -15), (-2, a * 1.77, -10)], 0.16, 8, 12)
    s.path(
        "Trim",
        [(-1.8, 0, 2.91), (-5.5, 0, 5), (-5.72, 0, 10), (-3.98, 0, 13.25), (-1.6, 0, 14.38)],
        0.51,
        12,
        26,
    )
    s.path("Iron", [(-1.77, 0, 8.45), (-3.61, 0, 7.45), (-4, 0, 8.51)], [0.43, 0.34, 0.16], 12, 12)
    if cross:
        s.bar("Blue", (3.31, 0, 31), (1.2, 2.02, 28))
        for y in (-1.66, 1.66):
            s.bar("Trim", (4.52, y, 32), (0.32, 0.36, 26))
        s.path("Iron", [(4.7, 0, 2), (8, 0, 6), (6, 0, 11)], 1.05, 10)
        s.tube("Heart", 9, 68, 0.71, x=5.5)
        s.tube("Razor", 68, 74, 1.61, 0.02, x=5.5)
        for a in [-1, 1]:
            s.path(
                "Cobalt",
                [(3, 0, 54), (3, 14 * a, 53), (3, 33 * a, 46), (3, 41 * a, 37)],
                [2.8, 2.31, 1.6, 0.7],
                14,
                28,
                0.42,
                X,
            )
            s.path("Cord", [(3, 41 * a, 37), (5.54, 0, 9)], 0.27, 8)
            s.oval("Trim", (3, 41 * a, 37), (1.42, 1.53, 1.98))
        s.path("Blue", [(2, -4, 55), (2, -6, 64), (2, 0, 68), (2, 6, 64), (2, 4, 55)], 0.76, 10, 24)
        return
    for y in [-1.36, 1.36] if twin else [0]:
        r = 1.37 if twin else 1.55
        s.tube("Blue", 12, end, r, x=3.74, y=y)
        s.tube("Etch", end, end + 0.08, r * 0.79, x=3.74, y=y)
        for z in (19, 41, end - 0.93):
            s.ring("Iron", z, r, r, 0.14, 3.74, y)
        s.bar("Iron", (3.71 + r * 0.97, y, (end + 14) * 0.5), (0.08, 0.12, (end - 14) * 0.5))
    if not twin:
        s.tube("Iron", 39, end - 5, 0.42, x=1.37)
        s.tube("Walnut", 41, 61, 1.57, 1.1, x=1.24)
        for z in (40, 59):
            s.bar("Blue", (2.3, 0, z), (3.03, 1.98, 0.82), 0.5)
    else:
        for j in range(14):
            s.ring("Plait", 20 + j * 1.49, 1.76, 1.96, 0.125, x=1.05)
    s.bar("Trim", (5.77, 0, end - 2.43), (0.72, 0.29, 0.97))
    s.bar("Blue", (5.71, 0, 14), (0.84, 1.03, 0.51))
    s.path(
        "Iron",
        [(2, -2.54, 9), (5.4, -2.38, 10), (7.04, -2.38, 8), (7.14, -2.38, 5.82)],
        [0.97, 0.83, 0.67, 0.46],
        10,
        16,
    )
    s.oval("Trim", (2, -2.48, 9), (1.19, 0.47, 1.2))


def bow(s):
    s.grip(-7, 7, 1.54)
    for a in (-1, 1):
        for delta, m in [(0, "Heart"), (0.86, "Ivory"), (-0.86, "Plait")]:
            s.path(
                m,
                [
                    (x + delta, 0, z * a)
                    for z, x in [(6, 0), (17, 1.1), (36, -0.72), (56, -9.2), (74, -18.65), (82, -17.7)]
                ],
                [1.6, 1.68, 1.56, 1.38, 1.05, 0.42],
                14,
                44,
                0.66 if not delta else 0.24,
                Y,
            )
        for t, x in [(9, 0.38), (12, 0.7), (15, 0.96), (78, -18.8), (80, -18.4)]:
            s.ring("Trim", t * a, 1.57 if t < 20 else 0.91, 1.68 if t < 20 else 0.97, 0.26, x)
        s.path("Cord", [(-17.9, 0, a * 81), (-33, 0, 0)], 0.149, 9)
    s.path("Walnut", [(-34, -1.81, 2), (39, -1.81, 2)], 0.48, 10)
    s.path("Razor", [(38, -1.81, 2), (44, -1.81, 2)], [1.19, 0.015], 9)
    for j in [-1, 1]:
        s.oval("Cordovan", (-26, -1.8, 2 + j * 1.16), (5, 0.24, 1.07), tilt(y=j * 7))


def relics(s, k):
    if k == "book":
        s.bar("Paper", (0, 0, 2.48), (9.56, 6.96, 1.85), 0.45)
        for z in (0.39, 4.61):
            s.bar("Cordovan", (0, 0, z), (10.1, 7.41, 0.42), 0.29)
            for a in [-1, 1]:
                for b in [-1, 1]:
                    s.bar("Trim", (a * 8.81, b * 6.18, z), (1.42, 1.42, 0.52))
        s.bar("Plait", (0, 7.08, 2.57), (10.17, 0.73, 2.45), 0.71)
        for x in (-8, -5, 5, 8):
            s.bar("Trim", (x, 7.23, 2.53), (0.25, 0.76, 2.51))
        s.ring("Inlay", 5.12, 5.63, 5.63, 0.185)
        for i in range(12):
            t = tau * i / 12
            s.path(
                "Trim", [(r * cos(t), r * sin(t), 5.17) for r in [1.04, 2.8, 4.96]], [0.2, 0.47, 0.046], 8
            )
        s.oval("Core", (0, 0, 5.11), (1.75, 1.75, 0.96), n=10, h=7)
        s.path(
            "Wool", [(-7, -3, 2.1), (-11, -4, 1.97), (-14, -4, 0), (-14, -4, -7)], 0.87, 10, 14, 0.15, Y
        )
        return
    if k in ["orb", "censer", "statuette"]:
        s.tube("Trim", 0, 1.4, 5.2, 4.86)
        s.tube("Cobalt", 1.4, 3, 4.43, 5.03)
        s.ring("Inlay", 3, 4.86, 4.86, 0.37)
        if k == "orb":
            s.oval("Core", (0, 0, 10), 7.15, n=26, h=22)
            for axis in [tilt(x=35), tilt(y=56), tilt(x=-52)]:
                s.path(
                    "Trim",
                    [axis @ V((9 * cos(t), 9 * sin(t), 0)) + 10 * Z for t in np.linspace(0, tau, 64)],
                    0.39,
                    10,
                )
                s.oval("Inlay", axis @ V([9, 0, 0]) + 10 * Z, 1.11)
            return
        if k == "censer":
            s.loft(
                "Blue",
                [(0, 0, z, r, r) for z, r in [(3, 4), (6, 8), (10, 8.9), (12, 8), (16, 4), (18, 0.8)]],
                32,
                0,
                12,
                0.08,
            )
            for z, r in [(7, 8.58), (10, 9.07), (11, 8.8), (16, 4.5)]:
                s.ring("Trim", z, r, r, 0.46)
            for j in range(12):
                t = tau * j / 12
                s.oval("Core", (8.74 * cos(t), 8.74 * sin(t), 8.49), (0.72, 0.72, 1.01))
                s.path(
                    "Trim",
                    [
                        (r * cos(t), r * sin(t), z)
                        for z, r in [(11, 8.73), (14, 6.6), (16, 4.21), (18, 0.91)]
                    ],
                    0.29,
                    7,
                    12,
                )
            s.oval("Inlay", (0, 0, 18.8), 1.74)
            for a in [-1, 1]:
                s.path(
                    "Trim", [(a * 8, 0, 8), (a * 11, 0, 11), (a * 9, 0, 13), (a * 7, 0, 12)], 0.51, 9, 17
                )
            return
        s.loft(
            "Ivory",
            [
                (0, 0, z, w, d)
                for z, w, d in [
                    (3, 5.1, 4.3),
                    (5, 4.9, 4.11),
                    (16, 2.7, 2),
                    (21, 4.07, 2.4),
                    (23, 1.91, 1.83),
                ]
            ],
            36,
            24,
            12,
            0.1,
        )
        s.oval("Trim", (0, 0, 25.3), (3.22, 2.81, 4.01))
        s.oval("Ivory", (0, -1.4, 25.3), (2.32, 2.09, 3.4))
        for a in [-1, 1]:
            s.oval("Etch", (a * 0.89, -3.36, 26.08), (0.28, 0.17, 0.15))
            s.path("Ivory", [(a * 3.3, 0, 21), (a * 4, -1, 16), (0, -3, 18)], [1.29, 1.49, 0.91], 12, 16)
        s.path(
            "Inlay", [(5.65 * cos(t), 1, 25.81 + 5.65 * sin(t)) for t in np.linspace(0, tau, 42)], 0.33, 9
        )
        s.boss((0, -3.65, 18), 1.4, -1)
        return
    if k == "bell":
        s.grip(-8, 7, 1.4)
        s.oval("Trim", (0, 0, 8), 2.12)
        s.loft(
            "Trim",
            [
                (0, 0, z, r, r)
                for z, r in [
                    (-21, 9.6),
                    (-19.8, 9.6),
                    (-18, 7.9),
                    (-12, 5.9),
                    (-10, 5.3),
                    (-8, 2.9),
                    (-7, 0.3),
                ]
            ],
            40,
        )
        for z, r in [(-20.6, 9.6), (-18, 8), (-12.4, 6), (-9.8, 5.1)]:
            s.ring("Inlay", z, r, r, 0.35)
        s.tube("Etch", -19.92, -12, 8.94, 4.91)
        s.tube("Blue", -23, -17, 0.47)
        s.oval("Iron", (0, 0, -23.12), 1.81)
        for a in (-1, 1):
            s.sun(0, 6.92 * a, -15, 2.4, a)
        return
    top = {"staff": 35, "scepter": 47, "effigy": 27, "utility_staff": 64}[k]
    s.tube("Walnut", -10, top, 1.54, 1.12)
    s.grip(-7, 7, 1.62)
    s.oval("Trim", (0, 0, -10), 1.91)
    for z in (10, top - 6, top - 3, top):
        s.tube("Trim", z - 1, z, 1.81, 1.89)
    if k == "utility_staff":
        s.tube("Blue", 18, top, 1.98, 2.29)
        for a in (-1, 1):
            s.tube("Trim", 24, 59, 0.74, x=1.95 * a)
            s.tube("Cordovan" if a == 1 else "Wool", 25, 39, 1.44, x=2.4 * a)
        for j in range(5):
            s.tube("Iron", 44 + j * 3, 45 + j * 3, 2.92)
        s.tube("Trim", top - 5, top + 5, 3.62, 1.31)
        s.tube("Etch", top + 5, top + 5.1, 0.87)
    elif k == "effigy":
        s.path("Walnut", [(-9, 0, 26), (0, 0, 25), (9, 0, 26)], 1.04, 10)
        s.oval("Plait", (0, 0, 30.33), (4, 3.32, 5))
        for a in [-1, 1]:
            s.oval("Ivory", (a * 1.38, -3, 31), (0.84, 0.6, 0.64))
            s.oval("Etch", (a * 1.38, -3.5, 31), 0.32)
            s.path("Ivory", [(a * 2, 0, 33), (a * 4, 0, 35), (a * 4, 0, 38)], [1.01, 0.75, 0.03], 8, 10)
        s.spiral("Cordovan", 14, 24, 2.23, 0.71, 8)
        for j in range(15):
            x = (j - 7) * 0.61
            s.path(
                "Cord",
                [(0.45 * x, 0, 21), (x, 0, 15), (x * 1.57, sin(j) * 2, 10 + sin(j))],
                [0.69, 0.47, 0.11],
                8,
            )
    elif k == "scepter":
        for a in [-1, 1]:
            s.path(
                "Trim",
                [
                    (a * 1.2, 0, top - 3),
                    (a * 5.9, 0, top + 3),
                    (a * 8.14, 0, top + 11),
                    (a * 5.87, 0, top + 17),
                ],
                [1.02, 1.43, 0.98, 0.03],
                13,
                20,
            )
        s.tube("Inlay", top, top + 9, 0.82)
        for a in [-1, 1]:
            s.sun(0, a * 0.21, top + 9, 7.1, a)
        s.oval("Core", (0, 0, top + 9), 2.17, n=10, h=7)
    else:
        s.loft("Core", [(0, 0, top + z, r, r) for z, r in [(-2, 0.2), (4, 3.06), (11, 0.03)]], 7)
        for j in range(3):
            a = tau * j / 3
            s.path(
                "Inlay",
                [
                    (r * cos(a), r * sin(a), top + z)
                    for z, r in [(-3, 1.44), (1, 3.63), (5, 3.42), (7, 1.67)]
                ],
                [0.7, 0.48, 0.46, 0.07],
                9,
                15,
            )


def model(s, k):
    if k in ("dagger", "machete", "sword", "greatsword"):
        swords(s, k)
    elif k in ("hatchet", "axe", "pickaxe", "war_axe", "halberd"):
        axe(s, k)
    elif k in ("flail", "spear", "javelin", "bolas"):
        poles(s, k)
    elif k in ("shotgun", "carbine", "crossbow"):
        ranged(s, k)
    elif k == "longbow":
        bow(s)
    elif k != "giant_gauntlets":
        relics(s, k)
