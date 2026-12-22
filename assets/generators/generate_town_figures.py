"""Generate fitted service garments and trade insignia for the modular player rig."""

import argparse
import io
import struct
from math import cos, pi, sin
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image
from player_iqm import encode_iqm
from shoulder_strap import strap_sections

ROOT = Path(__file__).resolve().parents[2]
RIG = ROOT / "src/models/caelum/rig"
OUT = RIG / "town"
DESIGN = ROOT / "assets/source/art/town_1060/wardrobes.txt"
TAU = 2 * pi
WOOL, LINING, TRIM, GOLD, SILK, LEATHER, STEEL, LINEN = range(8)


def joint_names():
    data = (RIG / "players/b0_shirt.iqm").read_bytes()
    header = struct.unpack_from("<27I", data, 16)
    for i in range(header[13]):
        offset = struct.unpack_from("<I", data, header[14] + 48 * i)[0]
        yield data[header[4] + offset :].split(b"\0")[0].decode("ascii")


JOINTS = list(joint_names())


def swatches(colors, sleeve=False):
    # Thread, warp, soft creases and worn edges in UV space. Metals have a
    # broad satin highlight rather than a textile weave.
    atlas = np.empty((256, 512, 3), "u1")
    y, x = np.indices((128, 128))
    rng = np.random.default_rng(1060)
    for i, code in enumerate(colors + ["613d2b", "a5a8a4", "ddd0ae"]):
        base = np.array(list(bytes.fromhex(code)))
        weave = 0.034 * (x % 3 == 0) - 0.055 * (y % 3 == 0)
        edge = np.minimum(y, 127 - y)
        light = (
            0.97 + 0.12 * np.sin(x * 0.23 + np.sin(y * 0.08)) + 0.07 * np.sin(x * 0.51)
        )
        if i in (GOLD, STEEL):
            light = (
                0.83 + 0.39 * np.sin(x * 0.064 + y * 0.018) + 0.12 * np.cos(y * 0.14)
            )
        else:
            light += weave - 0.16 * np.exp(-edge / 10)
        light += rng.normal(0, 0.036 if i != LEATHER else 0.075, size=x.shape)
        if i == WOOL:
            # Small changes in thread density keep the broad panels readable.
            light *= 1 + 0.045 * np.sin(y * 0.18 + x * 0.03) + 0.035 * np.cos(x * 0.39)
        tile = np.clip(light[:, :, None] * base, 0, 255)
        r, c = divmod(i, 4)
        atlas[r * 128 : (r + 1) * 128, c * 128 : (c + 1) * 128] = tile
    buf = io.BytesIO()
    if sleeve:
        # Retain the shirt's original UVs, with a separate textile per trade.
        y, x = np.indices((256, 256))
        weave = 0.91 + 0.04 * np.sin(y * 1.9) + 0.035 * np.sin(x * 2.2)
        weave += 0.11 * np.cos(x * 0.17 + np.cos(y * 0.085)) + 0.08 * np.sin(
            0.46 * x + y * 0.035
        )
        weave += rng.normal(0, 0.041, size=x.shape)
        atlas = np.clip(
            weave[:, :, None] * list(bytes.fromhex(colors[1])), 0, 255
        ).astype("u1")
    Image.fromarray(atlas).save(buf, "PNG", compress_level=9)
    return buf.getvalue()


class Garment:
    def __init__(self):
        self.xyz, self.uv, self.tris, self.joints, self.weights = [], [], [], [], []

    def vertex(self, p, color, u, v, joint):
        self.xyz.append(p)
        self.uv.append(
            ((color % 4 + 0.04 + 0.92 * u) / 4, (color // 4 + 0.04 + 0.92 * v) / 2)
        )
        if joint == "cloth":
            # Blend the waist between the pelvis and the upper body.
            mix = round(255 * min(1, max(0, (p[2] - 99) / 23)))
            self.joints.append((JOINTS.index("chest"), JOINTS.index("pelvis"), 0, 0))
            self.weights.append((mix, 255 - mix, 0, 0))
        else:
            self.joints.append((JOINTS.index(joint), 0, 0, 0))
            self.weights.append((255, 0, 0, 0))

    def patch(self, color, rows, joint="cloth"):
        stride = len(rows[0])
        for j, line in enumerate(rows):
            for i, p in enumerate(line):
                k = len(self.xyz)
                self.vertex(p, color, i / (stride - 1), j / (len(rows) - 1), joint)
                if i and j:
                    self.tris.extend(
                        [(k - stride - 1, k - stride, k), (k - stride - 1, k, k - 1)]
                    )

    def wrap(
        self,
        color,
        rings,
        joint="cloth",
        arc=pi,
        center=(0, 0),
        folds=0,
        swing=0,
        count=32,
        dropped_hem=False,
    ):
        rows = []
        for j, (z, a, b) in enumerate(rings):
            line = []
            for t in np.linspace(-arc, arc, count + 1):
                gather = folds * cos(14 * t) * (1 - j / (len(rings) - 1))
                # Let the hem hang diagonally while the collar stays level.
                drape = min(1, max(0, (133 - z) / 16)) if dropped_hem else 1
                line.append(
                    (
                        center[0] + (a + gather) * cos(t),
                        center[1] + (b + gather) * sin(t),
                        z + swing * sin(t + 0.5) * drape,
                    )
                )
            rows.append(line)
        self.patch(color, rows, joint)

    def bead(self, color, p, radii, joint="cloth", sides=10):
        x, y, z = p
        a, b, c = radii
        self.wrap(
            color,
            [
                (z + c * sin(t), a * cos(t), b * cos(t))
                for t in np.linspace(-pi / 2, pi / 2, 7)
            ],
            joint,
            center=(x, y),
            count=sides,
        )

    def cord(self, color, points, radius, joint="cloth", sides=6):
        path = np.array(points, dtype=float)
        rows = []
        for i, p in enumerate(path):
            direction = path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]
            direction /= np.linalg.norm(direction)
            axis = (
                np.array([1.0, 0.0, 0.0])
                if abs(direction[0]) < 0.9
                else np.array([0.0, 1.0, 0.0])
            )
            u = np.cross(direction, axis)
            u /= np.linalg.norm(u)
            v = np.cross(direction, u)
            rows.append(
                [
                    p + radius * (u * cos(t) + v * sin(t))
                    for t in np.linspace(0, TAU, sides + 1)
                ]
            )
        self.patch(color, rows, joint)

    def ring(self, color, x, y, z, r, thickness, joint="cloth"):
        self.cord(
            color,
            [(x, y + r * cos(t), z + r * sin(t)) for t in np.linspace(0, TAU, 22)],
            thickness,
            joint,
        )

    def solid(self, color, at, size, joint="cloth"):
        p = np.array(at)
        d = np.array(size) * 0.5
        for i in range(3):
            a, b, c = np.roll(np.eye(3), i, axis=0)
            for side in (1, -1):
                self.patch(
                    color,
                    [
                        [p + d * (a * side + b * s * side + c * t) for s in (-1, 1)]
                        for t in (-1, 1)
                    ],
                    joint,
                )

    def model(self):
        obj = SimpleNamespace(
            positions=[np.array(self.xyz)],
            uv=np.array(self.uv),
            faces=np.array(self.tris),
        )
        assert np.isfinite(obj.positions).all()
        return encode_iqm([obj], np.array(self.joints), np.array(self.weights), JOINTS)


def hat(g, kind):
    if kind == "none":
        return
    if kind == "cap":
        g.wrap(
            WOOL,
            [
                (161, 12.6, 12.3),
                (165, 14.4, 14.5),
                (170, 14, 14),
                (174, 9, 10),
                (175, 0.1, 0.1),
            ],
            "head",
            swing=1.5,
        )
        g.wrap(TRIM, [(161, 13, 12.8), (164, 14.4, 14.1)], "head", swing=1.5)
        return
    broad = kind == "brim"
    r = 23 if broad else 16.5
    g.wrap(
        LEATHER,
        [
            (163, 11, 11),
            (162, r, r * 0.91),
            (163, r + 0.4, r * 0.91 + 0.4),
            (164, 12.5, 12),
        ],
        "head",
        swing=0.8,
    )
    g.wrap(
        WOOL,
        [
            (163, 13.7, 13),
            (166, 13, 12.5),
            (174 if broad else 181, 11.5, 11.4),
            (175 if broad else 182, 10, 10),
            (175 if broad else 182, 0.1, 0.1),
        ],
        "head",
    )
    g.wrap(TRIM, [(164, 14, 13.4), (167, 13.8, 13)], "head")
    g.bead(GOLD, (11, -8, 165.5), (1, 1.4, 1.4), "head")


def tailoring(g, cut):
    # Profiles follow the two human shirt meshes at the belt, ribs and neck.
    g.wrap(
        WOOL,
        [
            (97, 14, 22.5),
            (103, 13.4, 21),
            (112, 14, 21.7),
            (124, 17.8, 25.4),
            (130, 17.4, 25.6),
            (136, 14.9, 24.3),
            (141, 10, 14),
            (142, 8, 10),
        ],
    )
    g.wrap(TRIM, [(95, 15, 23.3), (103, 15, 22.8)])
    g.wrap(GOLD, [(96, 15.2, 23.5), (96.8, 15.2, 23.5)])
    g.solid(GOLD, (15, 0, 99.6), (2.4, 7.5, 5))
    g.solid(LEATHER, (16.3, 0, 99.6), (0.45, 5, 3))
    # Buttons, turned lapels and scarf.
    for z, x in [(107, 14), (114, 15), (121, 17.7), (128, 17.8)]:
        g.bead(GOLD, (x, 0, z), (0.85, 1, 1))
    for s in (-1, 1):
        g.patch(
            LINING,
            [
                [(17.2, 0, 121), (17.5, s * 2, 122)],
                [(18.5, s * 3, 129), (17.3, s * 10, 130)],
                [(14, s * 7, 138), (12, s * 12, 138)],
            ],
        )
    g.wrap(SILK, [(134, 14, 16), (137, 16, 18), (141, 11, 13), (143, 9, 10)], swing=1.2)
    if cut not in ("shawl", "mantle"):
        g.bead(SILK, (15.5, 2, 137), (2.7, 3, 2.7))
    if cut in ("apron", "smock", "coat", "gown", "mantle", "jerkin", "doublet"):
        apron = cut == "apron"
        bottom = {
            "gown": 26,
            "apron": 54,
            "smock": 66,
            "coat": 51,
            "mantle": 41,
            "jerkin": 83,
            "doublet": 80,
        }[cut]
        width = 1.04 if apron else pi
        flare = (96 - bottom) / 9
        cloth = LINING if cut == "smock" else WOOL
        g.wrap(
            cloth,
            [
                (bottom, 19 + flare, 26 + flare),
                (bottom + 6, 18.7 + flare, 25.7 + flare),
                (88, 17.2, 24.6),
                (95.6, 15.5, 23),
            ],
            arc=width,
            folds=0.9,
        )
        for z, h, c in [(bottom, 2, TRIM), (bottom + 3, 1, GOLD)]:
            g.wrap(
                c,
                [(z, 20 + flare, 27 + flare), (z + h, 19.8 + flare, 26.8 + flare)],
                arc=width,
            )
        if apron:
            for sign in (-1, 1):
                g.cord(
                    LEATHER,
                    [
                        (17, sign * 10, 118),
                        (17, sign * 10, 132),
                        (4, sign * 12, 141),
                        (-7, sign * 11, 136),
                    ],
                    1.35,
                )
            g.wrap(WOOL, [(102, 16, 22), (123, 19.6, 26), (130, 19, 26)], arc=0.55)
            g.wrap(TRIM, [(129, 19.5, 26), (131, 19.5, 26)], arc=0.56)
            g.wrap(LEATHER, [(73, 21, 27), (88, 19.8, 27)], arc=0.46)
            g.wrap(TRIM, [(87, 20, 27.5), (89, 20, 27.5)], arc=0.46)
        if cut in ("coat", "gown", "mantle"):
            g.wrap(
                TRIM,
                [(bottom, 20 + flare, 27 + flare), (90, 18, 25), (96, 16, 23)],
                arc=0.15,
            )
    if cut in ("shawl", "mantle"):
        swing = 6 if cut == "shawl" else 2
        shawl = cut == "shawl"
        # Follow the slope of both neutral shoulder meshes. Keep the sleeve
        # inside the textile, with a narrower crown than the looser mantles.
        upper = (
            [
                (125, 19.7, 33.3),
                (130, 18.9, 32.1),
                (134, 16.8, 27.8),
                (137.4, 14.9, 21.7),
                (140, 12.2, 16.5),
                (142, 10.4, 12.6),
                (143, 9.5, 10.4),
            ]
            if shawl
            else [
                (132, 19, 32),
                (136, 17.8, 26),
                (138, 16.5, 22),
                (141, 12.3, 17),
                (143, 10, 14),
            ]
        )
        g.wrap(
            WOOL,
            [
                (109, 21, 35.6),
                (117, 21.6, 36),
                *upper,
            ],
            swing=swing,
            folds=1.5,
            dropped_hem=shawl,
        )
        for z, c, h in [(109, TRIM, 3.8), (113, LINEN, 1.3), (116, SILK, 2)]:
            g.wrap(c, [(z, 23, 37), (z + h, 23, 37)], swing=swing)
        for t in np.linspace(-pi, pi, 38, endpoint=False):
            p = (21 * cos(t), 35 * sin(t), 110 + swing * sin(t + 0.5))
            g.cord(TRIM, [p, (p[0] * 1.02, p[1] * 1.02, p[2] - 5)], 0.48)
    if cut in ("coat", "gown", "vest", "jerkin"):
        # Rolled seam, silk turnbacks and two coat pockets.
        for s in (-1, 1):
            g.cord(
                TRIM,
                [
                    (13.2, s * 9, 138),
                    (18.4, s * 6, 131),
                    (19, s * 2, 124),
                    (16.5, 0, 117),
                ],
                0.8,
            )
            g.cord(GOLD, [(15.9, s * 8, 109), (13, s * 15, 112)], 0.46)
        g.patch(
            SILK,
            [
                [(18, -1.3, 122), (18, 1.3, 122)],
                [(19, -3, 129), (19, 3, 129)],
                [(16, -2, 137), (16, 2, 137)],
            ],
        )
        g.bead(GOLD, (19.4, 0, 130), (0.9, 1.3, 1.35))
    if cut == "doublet":
        doublet(g)
    if cut in ("doublet", "jerkin"):
        for side in [-1, 1]:
            g.bead(
                STEEL if cut == "doublet" else LEATHER,
                (-1, 23 * side, 130),
                (12, 12, 8),
                "armL" if side > 0 else "armR",
                18,
            )


def doublet(g):
    # A fitted, piped front leaves the cloth visible between the shoulder guards.
    for s in (-1, 1):
        seam = [
            (14, s * 6, 103),
            (14.6, s * 6, 112),
            (18, s * 6, 124),
            (17.8, s * 8, 130),
            (15.8, s * 11, 134),
            (12.1, s * 13, 138),
        ]
        g.cord(TRIM, seam, 1.1)
        g.cord(LINING, [(x + 0.65, y - s * 1.3, z) for x, y, z in seam], 0.72)
        for x, y, z in (seam[0], seam[1], seam[2], seam[3], seam[4]):
            g.bead(GOLD, (x + 1, y, z + 0.7), (0.63, 1, 1))
        # Scalloped fabric at the margin of the existing pauldrons.
        g.patch(
            LINING,
            [
                [(13, s * 15, 124), (11, s * 20, 128)],
                [(16, s * 11, 132), (10, s * 20, 133)],
                [(10, s * 13, 138), (5, s * 19, 138)],
            ],
        )


def satchel_strap(g, poncho):
    # Coordinates are paired with surface normals. The two ends enter
    # opposite corners of the flap, including on the wider draped poncho.
    front = [
        (14, -19, 94, 1, -0.4, 0),
        (12.9, -16, 99, 1, -0.5, 0),
        (12, -13, 104, 1, -0.5, 0),
        (14, -9, 111, 1, -0.3, 0),
        (17.1, -4, 118, 1, 0, 0),
        (19.6, 1, 124, 1, 0, 0),
        (19.4, 6, 130, 1, 0, 0.25),
        (16, 10, 135, 1, 0.3, 0.55),
        (11.3, 14, 138.6, 1, 0.4, 1),
    ]
    back = [
        (-10, 14, 139, -1, 0.3, 1),
        (-14.4, 12, 136, -1, 0.3, 0.4),
        (-17.7, 8, 131, -1, 0.18, 0.18),
        (-18.9, 3, 125, -1, 0, 0),
        (-17.4, -2, 119, -1, 0, 0),
        (-15.1, -7, 113, -1, -0.2, 0),
        (-13.1, -12, 107, -1, -0.45, 0),
        (-11.3, -17, 101, -1, -0.65, 0),
    ]
    if poncho:
        front = [
            front[0],
            front[1],
            (15.7, -13, 105, 1, -0.4, 0),
            (21.9, -10, 110, 1, -0.3, 0),
            (23.6, -5, 117, 1, 0, 0),
            (23.3, 1, 123, 1, 0, 0),
            (20.8, 6, 130, 1, 0.1, 0.4),
            (16.6, 10, 136, 1, 0.25, 0.6),
            (11, 14, 138.3, 1, 0.35, 1),
        ]
        back = [
            (-12.7, 14, 138, -1, 0.4, 1),
            (-18, 12, 133, -1, 0.3, 0.4),
            (-20.7, 8, 129, -1, 0.2, 0),
            (-22, 3, 123, -1, 0, 0),
            (-23.5, -2, 117, -1, 0, 0),
            (-23.4, -7, 111, -1, -0.2, 0),
            (-22.1, -12, 106, -1, -0.4, 0),
            (-18.5, -17, 102, -1, -0.55, 0),
        ]
    top = 141.6 if poncho else 141.1
    shoulder = [
        (7.5, 15.5, top - 1, 0.45, 0.16, 1),
        (1, 16, top, 0, 0.1, 1),
        (-5, 15.6, top - 0.85, -0.5, 0.22, 1),
    ]
    hip = [
        (-8, -21, 98, -0.7, -1, 0),
        (-2, -24.6, 96, 0, -1, 0),
        (5.4, -25.2, 94, 0, -1, 0),
    ]
    loops = strap_sections(front + shoulder + back + hip, 5.1, 1.65)
    g.patch(LEATHER, np.concatenate([loops, loops[:, :1]], axis=1))
    for edge in (0, 7):
        g.cord(TRIM, loops[:, edge], 0.33, sides=5)
    for x, y, z, *_ in (front[1], front[5]):
        g.bead(GOLD, (x + 0.96, y, z), (0.7, 1, 1))


def necklace(g, cut):
    # The mantle rides higher on the left. Both ends meet at the same clasp.
    if cut == "mantle":
        front = [
            (23.2, 0, 120),
            (23, 3, 121),
            (22.3, 5.4, 125),
            (21, 7.1, 129),
            (19.7, 8.3, 133),
            (17.6, 9, 136),
            (16.2, 9.4, 139),
        ]
    elif cut == "doublet":
        front = [
            (18.8, 0, 120),
            (19, 3, 121),
            (20, 6, 125),
            (19.5, 8, 129),
            (18, 10, 133),
            (15.4, 10, 136),
            (12.9, 9, 138.5),
        ]
    else:
        front = [
            (18.6, 0, 120),
            (18.4, 3, 121),
            (18.15, 5.4, 125),
            (18.05, 7.1, 129),
            (16.5, 8.4, 133),
            (14.9, 9, 136),
            (12.7, 9, 138.5),
        ]

    def side(s):
        path = [(x, s * y, z) for x, y, z in front]
        if cut == "mantle":
            path.extend(
                [
                    (12.5, s * 9.8, 141.8 + s * 1.1),
                    (6.3, s * 11.3, 143.9 + s * 1.7),
                    (0, s * 13.6, 143.5 + s * 1.6),
                    (-7.6, s * 11.3, 142.7 + s * 1.15),
                ]
            )
            return path + [
                (-11.2, s * 8, 141.7 + s * 1.15),
                (-13.35, s * 4.5, 140.9 + s * 0.55),
                (-14, 0, 140),
            ]
        else:
            path.extend(
                [
                    (9.5, s * 9.6, 140.9 + s * 0.55),
                    (5.7, s * 10.45, 142.1 + s * 0.9),
                    (0, s * 10.3, 143 + s * 0.96),
                    (-5.9, s * 9.9, 142.1 + s * 0.9),
                ]
            )
        return path + [
            (-9.3, s * 7.7, 140.8 + s * 0.55),
            (-11.3, s * 4.5, 139.8 + s * 0.38),
            (-12.35, 0, 139.15),
        ]

    route = side(1) + side(-1)[-2::-1]
    g.cord(GOLD, route, 0.76, sides=8)
    g.bead(GOLD, route[len(route) // 2], (1.1, 1.65, 1))
    g.bead(GOLD, front[0], (1.05, 1.3, 1.42))


def accessories(g, cut, detail):
    pad = 4 if cut in ("mantle", "shawl") else 0
    if detail == "grains":
        for i in (-1, 0, 1):
            y = -10 + 3 * i
            g.cord(GOLD, [(19 + pad, -10, 111), (19 + pad, y, 126)], 0.39)
            for j in range(4):
                g.bead(
                    GOLD,
                    (19 + pad, y + (0.65 if j % 2 else -0.65), 120 + j * 2),
                    (0.6, 0.85, 1.5),
                )
        g.bead(SILK, (19 + pad, -10, 115), (1, 3, 1))
    if detail in ("satchel", "ledger"):
        satchel_strap(g, cut == "shawl")
    if detail in ("knife", "rounds"):
        for j in (-1, 1):
            g.cord(
                LEATHER,
                [
                    (8, 13 + j * 1.5, 138),
                    (19 + pad, 7 + j * 1.5, 128),
                    (19 + pad, -5 + j * 1.5, 114),
                    (13, -17 + j * 1.5, 98),
                ],
                1.95,
            )
        if detail == "rounds":
            for i in range(8):
                y, z = 9 - 2.3 * i, 129 - 2.8 * i
                x = 20.6 + pad - max(0, 114 - z) * 0.4
                g.cord(GOLD, [(x, y + 1.9, z - 1.5), (x, y - 1.9, z + 1.5)], 1.15)
                g.bead(STEEL, (x, y - 2.3, z + 1.8), (1, 1.2, 1))
        if detail == "knife":
            g.cord(LEATHER, [(13, -16, 72), (14, -11, 103)], 3)
            g.cord(GOLD, [(15, -16, 103), (15, -5, 103)], 1.25)
            g.cord(TRIM, [(15, -11, 104), (16, -8, 117)], 2.1)
            g.bead(GOLD, (16, -8, 117), (2.5, 2.6, 1.9))
    if detail in ("satchel", "ledger"):
        g.solid(LEATHER, (9, -21, 87), (11, 15, 19))
        if detail == "ledger":
            g.solid(LINEN, (9, -21, 96), (8, 13, 5))
            g.solid(WOOL, (13, -21, 95), (2, 14, 8))
            g.solid(GOLD, (14.8, -21, 92), (1, 14, 1))
        g.solid(TRIM, (15, -21, 91), (2, 15.5, 7))
        g.bead(GOLD, (16.4, -21, 88), (1, 1.7, 1.7))
    if detail in ("jewels", "star", "amulet", "badge", "keys"):
        # Route every pendant to the same closed clasp, including the guide's keys.
        necklace(g, cut)
        x = 23.5 if cut == "mantle" else (
            17.7 if detail == "amulet" or cut == "doublet" else 18.6
        )
        if detail == "jewels":
            # Two secondary swags terminate on the main chain, never in mid-air.
            for left, right, center in [(5.4, 125, 123), (7.1, 129, 126)]:
                g.cord(GOLD, [(18.95 - .85*t*t, left*t, center+(right-center)*t*t)
                              for t in np.linspace(-1,1,17)], .49)
        if detail == "keys":
            g.cord(GOLD, [(x, 0, 120.5), (x, 0, 119.5)], 0.83)
            g.ring(GOLD, x, 0, 117, 3, 0.85)
            for y in (-3, 0, 3):
                g.cord(GOLD, [(x, 0, 115), (x, y, 111), (x, y, 103 + y)], 0.75)
                g.solid(GOLD, (x, y + 1, 104 + y), (1.5, 2.7, 2.6))
        else:
            r = 5 if detail == "badge" else 4
            if detail in ("star", "amulet"):
                slope = 0 if detail == "star" else (-0.08 if cut == "mantle" else 0.23)
                g.cord(
                    GOLD,
                    [
                        (
                            x + slope * (6 if i % 2 == 0 else 2.7) * cos(i * pi / 6),
                            (6 if i % 2 == 0 else 2.7) * sin(i * pi / 6),
                            117 + (6 if i % 2 == 0 else 2.7) * cos(i * pi / 6),
                        )
                        for i in range(13)
                    ],
                    0.7,
                )
            else:
                g.ring(GOLD, x, 0, 117, r, 0.85)
            g.bead(SILK, (x + 0.6, 0, 117), (1.7, r * 0.8, r * 0.86))
            g.bead(LINEN, (x + 2, 1, 118), (0.44, 0.7, 0.7))
    if detail == "tape":
        for s in (-1, 1):
            g.cord(
                LINEN,
                [
                    (5, s * 11, 141),
                    (18, s * 10, 132),
                    (20, s * 9, 116),
                    (17, s * 9, 95 + s * 6),
                ],
                1.48,
            )
            for i in range(10):
                z = 128 - 2.8 * i
                x = (
                    18 + (132 - z) * 0.125
                    if z >= 116
                    else 20 - (116 - z) * 3 / (21 - s * 6)
                )
                g.solid(
                    LEATHER, (x + 1.45, s * 9, z), (0.5, 2.2 if i % 3 == 0 else 1, 0.6)
                )
    if detail == "plates" and cut != "doublet":
        for s in (-1, 1):
            g.bead(STEEL, (12, s * 14, 130), (4, 7, 6))
            g.bead(GOLD, (16, s * 14, 130), (1, 1.8, 1.8))
            for j in range(3):
                g.bead(GOLD, (16, s * 12, 111 + 5 * j), (1.25, 1.3, 1.3))


def spirit(g, role, variant):
    # A fan of gold votive rays or frost shards frames the profile.
    count = 9 if role == "spirit" else 7
    metal = GOLD if role == "spirit" else SILK
    for j, t in enumerate(np.linspace(-1.6, 1.6, count)):
        x = -14
        length = (25 if j % 2 == 0 else 21) + variant
        g.cord(
            metal,
            [
                (x, 16 * sin(t), 156 + 16 * cos(t)),
                (x, length * sin(t), 156 + length * cos(t)),
            ],
            0.63,
            "head",
        )
        g.bead(
            SILK, (x, length * sin(t), 156 + length * cos(t)), (0.8, 1, 1.25), "head"
        )
    g.ring(metal, -14, 0, 156, 16, 0.7, "head")


def moon(g, style):
    # Leave the copied face, hair and clothing visible under the sign.
    if style == "crescent":
        for i in range(15):
            t = pi * 0.16 + i * pi * 1.68 / 14
            g.bead(
                SILK,
                (-15, 19 * cos(t), 161 + 19 * sin(t)),
                (1, 1 + 1.6 * sin(i * pi / 14), 2.8),
                "head",
            )
    elif style == "diadem":
        g.wrap(STEEL, [(160, 14, 14), (162, 14, 14)], "head")
        for i in range(-2, 3):
            y = 5 * i
            g.cord(GOLD, [(13, y, 161), (12, y * 1.3, 179 - 4 * abs(i))], 0.85, "head")
            g.bead(SILK, (12, y * 1.3, 179 - 4 * abs(i)), (1.2, 1.4, 2), "head")
    else:
        g.ring(STEEL, -17, 0, 157, 23, 1.4, "head")
        g.ring(SILK, -17, 0, 157, 19, 0.55, "head")
        for i in range(8):
            g.bead(
                GOLD,
                (-17, 23 * cos(i * pi / 4), 157 + 23 * sin(i * pi / 4)),
                (1.2, 2, 2),
                "head",
            )


def generate(check):
    def emit(path, data):
        if check:
            if not path.is_file() or path.read_bytes() != data:
                raise ValueError(f"Stale {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    rows = [
        s.split()
        for s in DESIGN.read_text("utf8").splitlines()
        if s and not s.startswith("#")
    ]
    kinds = []
    for i, (role, cut, headgear, detail, *colors) in enumerate(rows):
        if role not in kinds:
            kinds.append(role)
        assert i // 3 == kinds.index(role) and len(colors) == 5
        g = Garment()
        if detail == "moon":
            moon(g, cut)
        else:
            tailoring(g, cut)
            hat(g, headgear)
            accessories(g, cut, detail)
            if role in ("spirit", "guide"):
                spirit(g, role, i % 3)
        emit(OUT / f"look{i}.iqm", g.model())
        emit(OUT / f"look{i}.png", swatches(colors))
        if detail != "moon":
            emit(OUT / f"sleeve{i}.png", swatches(colors, sleeve=True))
    # Reuse the player's motion reference and sample numbering. Only idle,
    # walking, running, attacks, pain and death are needed by these actors.
    from town_motion import clips, tool
    motion, design = clips(JOINTS)
    emit(OUT / "work.iqm", motion)
    actions = list(design["poses"])
    props = design["tools"]
    for slot in props:
        emit(OUT / (slot + ".iqm"), tool(Garment, slot))
    end = design["first"] + design["samples"] * len(actions)
    base = (ROOT / "src/caelum/data/player_motion.modeldef").read_text("utf8")
    base = base.replace('Animation 0 "motion.iqm"', 'Animation 0 "town/work.iqm"')
    lines = ["Model CaelumTownFigure", "{"]
    for line in base.splitlines()[2:]:
        tokens = line.split()
        if not tokens or tokens[0] == "}":
            continue
        if tokens[0] == "FrameIndex" and tokens[3] == "0" and int(tokens[4]) >= end:
            break
        if tokens[0] == "Model" and int(tokens[1]) > 8:
            continue
        if tokens[0] == "FrameIndex" and int(tokens[3]) > 8:
            continue
        lines.append(line)
    emit(
        ROOT / "src/caelum/data/town.modeldef",
        ("\n".join(lines + ["}"]) + "\n").encode(),
    )
    registry = [
        "// Generado a partir de wardrobes.txt. Cada oficio tiene tres cortes.",
        "class CaelumTownWardrobe : Object",
        "{",
        "    const CUTS=3;",
    ]
    for idx, name in enumerate(kinds):
        registry.append(f"    const {name.upper()}={idx};")
    assert len(kinds) == len(design["mapping"])
    mapping = ", ".join(str(actions.index(a) if a else -1) for a in design["mapping"])
    registry += [
        f'    const FIRST={design["first"]};',
        f'    const SAMPLES={design["samples"]};',
        f'    const HOLD={design["tics"]};',
        "    static int Gesture(int role)",
        "    {",
        f"        static const int poses[]={{{mapping}}};",
        f"        return role<0 || role>={len(kinds)}?-1:poses[role];",
        "    }",
        "    static String Prop(int role)",
        "    {",
        "        switch(Gesture(role))",
        "        {",
        *[f'            case {i}: return "{name}.iqm";' for i,name in enumerate(actions) if name in props],
        '            default: return "";',
        "        }",
        "    }",
    ]
    registry += [
        "    static String ToolGrip(int role)",
        "    {",
        "        switch(Gesture(role))",
        "        {",
        *[f'            case {actions.index(name)}: return "{meta["grip"]}";' for name,meta in props.items()],
        '            default: return "";',
        "        }",
        "    }",
    ]
    caps = ", ".join(str(int(r[2] != "none")) for r in rows)
    registry += [
        "    static bool Hat(int style)",
        "    {",
        f"        static const int hats[]={{{caps}}};",
        "        return hats[style]!=0;",
        "    }",
        "}",
    ]
    emit(
        ROOT / "src/caelum/data/CaelumTownWardrobe.zs",
        ("\n".join(registry) + "\n").encode(),
    )
    print(f"{len(rows)} rigged looks, {len(kinds)} roles")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
