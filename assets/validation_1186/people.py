"""Tailor the opening armatures and attach new heads and costumes in bind space."""

import csv, json
from functools import lru_cache
from sculpt import V, X, Y, Z, np, Mesh, defaults, pilot, HERE, tint, tilt, sin, cos, pi, tau
from heads import bill, mammal, horn, eyes, palomo
from wardrobe import OUTFITS, COSTUME, WRAPS
from mantles import wrap

figures = {
    int(row["station"]): row
    for row in csv.DictReader((HERE / "figures.tsv").read_text("utf8").splitlines(), delimiter="\t")
}


@lru_cache(None)
def splits(name):
    src = pilot(name)
    tags = json.loads(str(src["palette"]))
    joints = list(src["joints"])
    data = {}
    f = src["faces"]
    slot = src["bone"].astype("i4") * 128 + src["material"]
    for code in np.unique(slot):
        tri = f[slot[f[:, 0]] == code]
        if not len(tri):
            continue
        idx, tri = np.unique(tri.reshape(-1), return_inverse=True)
        mat = list(tags)[code % 128]
        data[joints[code // 128], mat] = (src["position"][idx], tri.reshape(-1, 3).astype("i4"), tags[mat])
    return data


def crown_hair(s):
    # Wrap the part over the temples and under the two existing face-framing locks.
    def point(a, b, lift):
        return np.stack([
            (10.64 + lift) * np.sin(a) * np.cos(b),
            (9.35 + lift) * np.sin(b),
            156.8 + (13.1 + lift) * np.cos(a) * np.cos(b),
        ], axis=-1)

    # Follow the sweep from the part to each ear. Sink both ends into the back hair.
    t = np.linspace(-1, 1, 57)
    b = t * 1.81
    edge = 1.01 + 0.47 * abs(t) + 0.69 * t**2
    a = np.linspace(-1.21, edge, 41)
    shell = point(a, b, np.broadcast_to(0., a.shape))
    shell = np.concatenate([shell, point(edge + 0.016, b, -1.48)[None]])
    s.grid("Umber", shell, closed=False, flip=True)
    for side in (-1, 1):
        u = np.linspace(0, 1, 27)
        for j in range(29):
            arc = 0.98 - 0.065 * j + u * (0.3 - j * 0.01) + 0.58 * u**2
            arc += 0.034 * sin(j * 3.5) * np.sin(u * pi)
            lift = (-0.09 + 0.063 * cos(j * 3.7)) * np.sin(pi * u)
            path = point(arc, side * (0.006 + 1.78 * u), lift)
            s.path("Chestnut" if j % 4 else "HairLight", path,
                   [0.03 + 0.29 * sin(pi * t) ** 0.65 for t in u], 7)


def scalp(s, long, braided):
    s.oval("Dark", (-3.1, 0, 158), (8.8, 8.87, 11.35), n=34, h=24)
    for i in range(28):
        a = (i / 27 - 0.5) * 3.87
        u = sin(a)
        fall = 21 if long else 8
        p = [
            (0, u * 4, 166.6),
            (-5 * cos(a), 8.1 * u, 163),
            (-9 * cos(a), 8.86 * u, 155),
            (-9 * cos(a) - 2, 9.17 * u, 154 - fall * 0.52),
            (-8 * cos(a) - 3, u * 10, 154 - fall - 2 * sin(i * 6.9)),
        ]
        s.path("Dark" if i % 4 else "HairLight", p, [1, 1.9, 1.72, 1.41, 0.02], 8, 13)
    if braided:
        for a in [-1, 1]:
            for j in range(3):
                s.path(
                    "Dark" if j != 2 else "HairLight",
                    [
                        (
                            5 + 1.68 * sin(i / 1.5 + j * tau / 3) + 0.39 * i,
                            a * (8 + 0.077 * i + 0.92 * cos(i / 1.5 + j * tau / 3)),
                            152 - i * 1.14,
                        )
                        for i in range(26)
                    ],
                    1.37,
                    8,
                )
            s.oval("GoldTrim", (15, 9.91 * a, 124), (2.56, 2.2, 1.43))


def face(s, row):
    k = row["face"]
    features = row["details"].split()
    female = row["frame"] == "Caella"
    s.set("head")
    if k == "empty":
        return
    if k == "demon":
        from zupay import portrait

        portrait(s, splits("Domingo"))
        return
    if k == "palomo":
        palomo(s)
    elif k in ("wolf", "bear", "puma", "jaguar", "wolfman", "tiger", "guanaco", "owl", "vulture"):
        s.oval("Coat", (0, 0, 144), (9.3, 8.2, 12))
        s.set("head", (0, 0, 155), np.diag([1.05, 0.98, 0.97] if female else [1.19, 1.16, 1.19]))
        if k in ("owl", "vulture"):
            bill(s, k)
        else:
            mammal(s, k)
    elif k in ("iron", "skull", "mask"):
        s.oval("Dark", (0, 0, 144), (8, 8, 11))
        s.set("head", (0, 0, 155))
        skull = "Bone" if k == "skull" else "SteelTrim" if k == "iron" else "Coat"
        s.loft(
            skull,
            [
                (3, 0, -12, 1, 1),
                (4, 0, -11, 5, 5),
                (2, 0, -4, 9, 9),
                (0, 0, 4, 11, 10),
                (-1, 0, 10, 8, 8),
                (0, 0, 13, 0.5, 0.5),
            ],
            20,
            17,
            6,
            0.023,
        )
        eyes(s, 9.37, 4.44, 1.6, 1.93, 28)
        for a in (-1, 1):
            s.path("Dark", [(11, 0, 2), (10, 5 * a, 4.48), (5, 9 * a, 6)], [1.2, 1.84, 0.41], 12, 12)
            s.path(
                "GoldTrim" if k == "iron" else skull,
                [(9, 0, 3), (11, 0.59 * a, -1), (13, 1.39 * a, -3)],
                [1.44, 1.42, 0.87],
                12,
                9,
            )
            s.path("Dark", [(12, 0, -5), (10, a * 4, -5), (7, 7 * a, -4)], [0.72, 1.1, 0.21], 10, 10)
            for i in range(5):
                s.oval(
                    "GoldTrim" if k == "iron" else "Bone",
                    (11.6 - i * 0.45, a * (0.73 + i * 1.1), -5.88),
                    (0.63, 0.56, 1.57 - i * 0.13),
                )
            if k == "mask":
                for j in range(6):
                    s.oval("Light", (10.24 - j * 0.41, a * (2.5 + j), 7.2 - 0.46 * j), (0.54, 0.63, 0.61))
        if k == "iron":
            for a in [-1, 1]:
                s.oval("GoldTrim", (0, 10 * a, 0), (5.1, 1.85, 5.1))
                for i in range(12):
                    s.oval("Dark", (5 * cos(i * pi / 6), a * 10, 5 * sin(i * pi / 6)), (1.2, 1.66, 1.01))
    else:
        source = {
            "fair": "Argento",
            "human": "Caella",
            "spirit": "Caella",
            "hag": "Caella",
            "caelith": "Caella",
            "goblin": "Caella",
        }.get(k, k)
        for (b, m), (p, f, col) in splits(source).items():
            if b != "head":
                continue
            v = p.copy()
            if source == "Caella" and k != "Caella":
                if m in ("Cord", "Teal", "Petrol") or (m == "Terra" and k not in ("goblin", "hag")):
                    continue
                x, y, z = v.T
                if k != "goblin":
                    y[:] = np.sign(y) * (
                        np.minimum(abs(y), 7.5)
                        + np.maximum(abs(y) - 7.5, 0) * (0.48 if k == "caelith" else 0.038 if k == "human" else 0.112)
                    )
                    # Reduce the hooked bridge only for the non-goblin casts.
                    if k != "hag":
                        x -= 1.64 * np.exp(-(((z - 151.8) / 2.5) ** 2) - (y / 1.97) ** 2)
                        z += (
                            (0.37 * np.exp(-(((z - 148.7) / 0.5) ** 2)))
                            * (y / 2.7) ** 2
                            * np.exp(-((y / 4) ** 4))
                        )
                if k in ("goblin", "hag") and not female:
                    v[:, 1] *= 1.13
                if k == "hag":
                    v[:, 0] += np.exp(-(((z - 151.7) / 2) ** 2) - (y / 1.87) ** 2)
            if k == "spirit":
                v = (v - [0, 0, 155]) * 1.21 + [0, 0, 155]
            s.colors.setdefault(m, col)
            s.add(m, v, f)
        if source == "Caella" and k != "Caella":
            scalp(s, female or "braid" in features, "braid" in features)
            if female and k != "spirit":
                crown_hair(s)
        if source == "Caella" and not female:
            s.oval("Coat", (0, 0, 142), (6.23, 6.45, 8.35))
    s.set("head")
    if "beard" in features or "goatee" in features:
        width = 3 if "goatee" in features else 7
        for i in range(-16, 17):
            a = i / 16
            s.path(
                "HairLight" if i % 4 == 1 else "Dark",
                [
                    (6 - 4 * a * a, width * a, 148 + 4 * a * a),
                    (8.88 - 5 * a * a, width * a, 144),
                    (9.46 - 4 * a * a, width * a * 0.7, 141),
                    (11, width * a * 0.48, 133 + 10 * a * a + sin(i)),
                ],
                [0.4, 1.62, 1.41, 0.02],
                8,
                12,
            )
    if set(features) & {"hat", "bighat", "kepi", "chullo"}:
        rad = 25 if "bighat" in features else 17 if "hat" in features else 11
        s.oval("Dye", (1, 0, 163), (rad + 2, rad, 1.67), tilt(y=4), 48)
        top = 13 if "kepi" in features else 5 if "chullo" in features else 9
        s.loft(
            "Dye",
            [(0, 0, 162, 12, 11), (0, 0, 168, 11, 10.4), (0, 0, 174, top, top), (0, 0, 175, 0.4, 0.4)],
            42,
            14,
        )
        s.ring("Accent", 165, 11.8, 11.06, 0.96)
        if "chullo" in features:
            s.oval("Accent", (0, 0, 177), (4, 4, 4))
    for a in (-1, 1):
        if "horns" in features or "tallhorns" in features:
            r = 2.0 if k == "caelith" else 4.04
            tip = 191 if "tallhorns" in features else 183
            horn(
                s,
                (-3, 6 * a, 161),
                [(-7, 11 * a, 167), (-8, 16 * a, 172), (0, 16 * a, 177), (5, 13 * a, tip)],
                r,
            )
        if "sidehorns" in features:
            horn(s, (0, 5 * a, 163), [(-1, 15 * a, 166), (-2, 27 * a, 165), (-4, 34 * a, 164)], 4.4)
        if "branches" in features:
            for j in range(4):
                s.path(
                    "Braid",
                    [
                        (0, 6 * a, 160),
                        (-2, 13 * a, 172),
                        (-4, (14 + j) * a, 174 + j * 2),
                        (-4 + 3 * j, (16 + j * 2) * a, 184 + 4 * sin(j)),
                    ],
                    [2.3, 1.6, 0.91, 0.1],
                    9,
                )
        if "tears" in features:
            s.path("Light", [(8, 3 * a, 155), (9, 4 * a, 152), (7, 5 * a, 149)], [0.22, 0.14, 0.02])
    if set(features) & {"plumes", "crest", "spine"}:
        for j in range(-6, 7):
            s.path(
                "Accent" if j % 2 else "Dye",
                [
                    (0, j, 161),
                    (-2, 1.65 * j, 168),
                    (-5, 2.2 * j, 174),
                    (-14 if "crest" in features else 0, j * 3.1, 187 - abs(j) * 2),
                ],
                [1, 2.1, 2.4, 0.08],
                9,
                11,
                0.37,
                Y,
            )


def cloth(s, row):
    row["face"]
    d = set(row["details"].split())
    female = row["frame"] == "Caella"
    w = 22 if female else 28 if row["frame"] in ("Domingo", "Rulo") else 24
    s.set("chest")
    if int(row["station"]) in WRAPS:
        wrap(s, w, 13 if female else 14, short="shawl" in d)
    elif d & {"mantle", "cape", "cloak", "veil", "lace", "tails", "rags"}:
        # Pleated shoulder wrap, cut away at the front for a cloak.
        q = np.linspace(0, 1, 22)[:, None]
        a = np.arange(96)[None, :] * tau / 96
        hem = 40 if "poncho" in d else 25 if "mantle" in d or "shawl" in d else 92
        edge = (1 - 0.79 * np.cos(a)) * 0.63 if hem > 40 else 1 + 0.12 * np.cos(4 * a)
        f = 1 + 0.038 * np.sin(14 * a + q * 1.5)
        z = 145 - q * (hem * edge + 1.8 * np.cos(8 * a))
        r = np.sin(np.minimum(q * hem / 18, 1) * pi / 2)
        points = np.stack(((9 + 12 * r) * np.cos(a) * f, (13 + (w - 5) * r) * np.sin(a) * f, z), 2)
        s.grid("Dye", points, flip=True)
        for i in [-1, -3]:
            s.path("Accent", np.vstack((points[i], points[i, :1])), 0.71, 7)
        for a1 in [-1, 1]:
            s.oval("GoldTrim", (14, a1 * 9, 136), (1.64, 2.84, 3.24))
    if not female and row["frame"] not in ("Domingo",) and "torn" not in d:
        # Close the seam between the spine and rib cage with a ribbed waistband.
        s.set("spine")
        width = 23.5 if w > 24 else 19.55
        depth = 16.61 if w > 24 else 13.61
        s.loft(
            "Dye",
            [
                (0, 0, 99, depth, width),
                (0, 0, 107, depth + 0.6, width + 0.8),
                (0, 0, 114, depth + 0.7, width + 0.9),
            ],
            52,
            8,
        )
        for j in [100, 102, 112, 114]:
            s.ring("Braid" if j in [102, 112] else "Accent", j, depth + 0.64, width + 0.9, 0.51)
        s.set("chest")
    if d & {"scarf", "collar", "rough", "veil", "tarot", "lace"}:
        for j in range(5):
            s.ring("Accent" if j == 0 else "Dye", 137 + j * 1.86, 14.7 - j, 17.8 - j, 1.61)
    for a in [-1, 1]:
        if d & {"leaves", "fur", "ruff", "stone", "pauldron", "shoulder", "spikes", "wings"}:
            for j in range(18):
                t = j * pi / 17
                x = 11 * cos(t)
                m = (
                    "SteelTrim"
                    if d & {"pauldron", "stone"}
                    else "Coat"
                    if "fur" in d
                    else "Accent"
                    if j % 3
                    else "Dye"
                )
                s.path(
                    m,
                    [
                        (x * 0.51, 12 * a, 138),
                        (x, a * (w - 4 + 3 * sin(t)), 141),
                        (x * 1.06, a * (w + sin(t) * 6), 134),
                        (x, a * (w + 9 * sin(t)), 129 + 3 * cos(t * 12)),
                    ],
                    [0.9, 2.6, 2.64, 0.09],
                    9,
                    8,
                    0.54,
                    X,
                )
                if "spikes" in d and j % 3 == 0:
                    horn(s, (x, (w - 3) * a, 138), [(x, (w + 2) * a, 142), (x, (w + 9) * a, 152)], 1.42)
        if "ribs" in d or "stripes" in d:
            for j in range(6):
                z = 134 - 4 * j
                s.path(
                    "Bone" if "ribs" in d else "Light",
                    [(13.6, a, z), (13, 8 * a, z + 1), (7, 16 * a, z - 1), (1, 17 * a, z - 4)],
                    [1.01, 1.41, 0.98, 0.31],
                    9,
                    10,
                )
        if "tarot" in d and a < 0:
            s.set("hand.R")
            s.loft("Bone", [(7, -32, 83, 0.71, 4.8), (7, -32, 97, 0.71, 4.8)], 8)
            s.oval("GoldTrim", (7.71, -32, 91), (0.51, 3.09, 3.09))
            s.set("chest")
    if "herbs" in d:
        s.set("pelvis")
        s.paint("Herb", "65733c", "Broadcloth")
        s.oval("Braid", (13, -14, 83), (4.26, 5.31, 6.06))
        for j in range(12):
            t = tau * j / 12
            s.path(
                "Herb",
                [
                    (14, -14, 86),
                    (14 + cos(t) * 3, -14 + sin(t) * 3, 89),
                    (15 + cos(t) * 5, -14 + sin(t) * 5, 94 + sin(j) * 2),
                ],
                [0.33, 1.32, 0.02],
                8,
                9,
                0.36,
            )
    if "sash" in d or "apron" in d:
        s.set("pelvis")
        s.loft(
            "Accent", [(0, 0, 91, 16.4, 20), (0, 0, 94, 16.32, 20), (0, 0, 96, 16.1, 20)], 48, 7, 14, 0.019
        )
        s.path("Dye", [(14, -9, 94), (16, -11, 86), (18, -12, 75)], [2, 3, 1.65], 12, 11, 0.26, Y)
    if "gears" in d:
        s.set("chest")
        for j in range(12):
            t = tau * j / 12
            s.oval("GoldTrim", (16, 7 * cos(t), 125 + 7 * sin(t)), (2, 1, 1.65), tilt(x=90 + j * 30))
        s.oval("GoldTrim", (16, 0, 125), (2, 6, 6))
        s.oval("Eye", (18, 0, 125), (1.6, 4, 4))
    for side, a in [("R", -1), ("L", 1)]:
        if "stone" in d and female:
            # Orko Maman carries angular overlapping slabs on the arm itself.
            s.paint("Slate", "716964", "Hide")
            s.paint("Lichen", "9a917c", "Hide")
            s.set("upper_arm." + side)
            for j in range(3):
                s.oval(
                    "Slate" if j != 1 else "Lichen",
                    (1.0, a * (23.6 + 0.2 * j), 136 - 3.61 * j),
                    (10.6 - j * 0.59, 9.1 - j * 0.64, 5.88),
                    tilt(x=-a * (18 - j * 4), z=j * 9),
                    9,
                    6,
                )
            s.set("forearm." + side)
            for j in range(4):
                s.oval(
                    "Slate" if j % 2 else "Lichen",
                    (1.1, a * 23.8, 107 - 4.84 * j),
                    (7.67, 7.77, 5.76),
                    tilt(x=a * 9, y=-8, z=j * 13),
                    9,
                    6,
                )
        s.set("forearm." + side)
        if d & {"wings", "spur"}:
            for j in range(11):
                s.path(
                    "Accent" if j % 2 == 0 else "Dye",
                    [(1, w * a, 94 + j * 1.8), (-9, w * a, 93 + j * 1.8), (-24 - j, (w + 3) * a, 83 + j * 2)],
                    [1.41, 2.32, 0.03],
                    8,
                    9,
                    0.48,
                    Z,
                )
        if "torn" in d:
            for j in range(4):
                s.ring("Braid", 91 + j * 1.32, 7.8, 7.65, 0.81, y=(w + 1) * a)
        s.set("hand." + side)
        if "claws" in d:
            for j in range(4):
                x = 3 + j * 1.51
                s.path(
                    "Bone",
                    [(x, (w + 3) * a, 84), (x + 3, (w + 4) * a, 79), (x + 1, (w + 5) * a, 71 - j)],
                    [1.32, 1.01, 0.04],
                    10,
                    8,
                )
        p = V((2.19, -30.37, 81.86))
        v = V((0.696, -0.33, -0.69))
        if "staff" in d and a < 0 and row["frame"] == "Ronnie":
            s.path("GoldTrim", [p - v * 10, p + v * 54], 1.14, 18)
            for value in (-9, 8, 39, 42, 45, 51):
                s.path("Braid", [p + v * value, p + v * (value + 1.37)], 1.46, 14)
            s.oval("GoldTrim", p + v * 54, (3.51, 3.51, 3.51))
        if "carbine" in d and a < 0:
            s.path("Braid", [p - v * 29, p - v * 18, p, p + v * 31], [4.51, 3.84, 1.44, 2.2], 14, 0, 0.54, Z)
            s.path("SteelTrim", [p + Z * 3, p + v * 67 + Z * 3], 1.41, 16)
            for t in (7, 29, 64):
                s.path("GoldTrim", [p + v * t + Z * 3, p + v * (t + 1) + Z * 3], 1.62, 14)


def biped(i):
    row = figures[i] if i not in OUTFITS else dict(figures[1], station=i, details="")
    base = row["frame"]
    k = row["face"]
    d = set(row["details"].split())
    s = Mesh()
    defaults(s, row["skin"], row["trim"], row["hair"])
    s.paint("Dye", row["coat"], "Broadcloth")
    s.paint("Accent", row["trim"], "Velvet")
    s.paint("HairLight", row["hair"], "Ash")
    s.colors["HairLight"][0] = [min(1, c * 1.4 + 0.01) for c in tint(row["hair"])]
    custom = i in COSTUME or i in OUTFITS
    pieces = splits(base)
    for (bone, mat), (p, f, color) in (() if k == "palomo" else pieces.items()):
        if custom and not bone.startswith("hand."):
            continue
        if custom:
            # Keep the equipped blade, axe, staff and guard on their original grip.
            if bone == "hand.L" and base != "Domingo":
                continue
            if bone == "hand.R" and not (d & {"blade", "axe", "flail", "staff"}):
                continue
            if mat == "Glove":
                continue
        if bone == "head" or (bone == "flail" and "flail" not in d):
            continue
        if (
            bone == "hand.R"
            and not (d & {"blade", "axe", "flail"} or ("staff" in d and base == "Caella"))
            and mat not in ("Glove", "Hide", "Gunmetal")
        ):
            continue
        if k == "empty" and bone == "neck":
            continue
        s.set(bone)
        s.colors.setdefault(mat, color)
        s.add(mat, p, f)
    if k == "palomo":
        from palomo_costume import outfit
        face(s, row)
        outfit(s, pieces)
    elif custom:
        from tailoring import dress

        clean = dict(row, details=" ".join(v for v in row["details"].split() if v not in ("hat", "kepi")))
        face(s, clean)
        dress(s, i, row)
    else:
        face(s, row)
        cloth(s, row)
    if i == 51:
        for a, b in [(1, "L"), (-1, "R")]:
            s.set("foot." + b)
            for j in range(5):
                s.path(
                    "Braid",
                    [
                        (8, a * 10.7, 9),
                        (13, a * (6 + j * 2), 5),
                        (22, a * (5 + j * 2.5), 2.3),
                        (24 + sin(j) * 2, a * (5 + j * 2.6), 1.12),
                    ],
                    [1.5, 2.4, 1.5, 0.03],
                    10,
                    12,
                )
    if i in (83, 84):
        s.set("chest")
        for x in range(3):
            s.path(
                "Braid",
                [(5, -18 + x, 141), (11, -12 + x, 137), (16, 2 + x, 123), (13, 14 + x, 110)],
                [1.61, 1.14, 1.22, 1.46],
                9,
                12,
            )
    for key in list(s.colors):
        if key in ["Teal", "Habit", "Wine", "Indigo", "Broadcloth", "Leaf", "Petrol"]:
            s.paint(key, row["coat"], "Broadcloth")
        if key in ["Cream", "Scarlet", "Velvet", "Crimson", "Cord"]:
            s.paint(key, row["trim"], "Velvet")
        if key in ["Skin", "Violet", "Ochre", "Sienna", "Fur"] and "torn" not in d:
            s.paint(key, row["skin"], "Skin")
        if key in ["SilverHair", "Chestnut", "Umber", "Frost"] and "torn" not in d:
            s.paint(key, row["hair"], "Umber")
        if base == "Rulo" and key == "Steel":
            s.paint(key, row["coat"], "Steel" if "pauldron" in d else "Broadcloth")
    mesh = s.arrays()
    src = pilot(base)
    joints = list(src["joints"])
    if "head" not in joints:
        raise ValueError(base)
    matrices = src["matrices"][:, [joints.index(b) for b in mesh["joints"]]].copy()
    # Keep body and arm travel in the same proportions as the fitted frame.
    w, h = {
        17: (1.09, 0.95),
        19: (1.19, 0.98),
        20: (1.02, 0.81),
        21: (0.89, 0.89),
        22: (1.04, 0.83),
        23: (1.18, 0.81),
        24: (1.04, 0.88),
        33: (1.19, 1.12),
        34: (1.13, 1.08),
        37: (1.28, 0.97),
        40: (0.86, 1.12),
        48: (0.78, 0.74),
        50: (0.76, 1.13),
        56: (0.82, 1.19),
        5: (1, 0.91),
        6: (1, 0.92),
    }.get(i, (1, 1))
    if w != 1 or h != 1:
        mesh["position"] *= V([w, w, h])
        matrices[:, :, :3, 3] *= V([w, w, h])
    mesh["matrices"] = matrices
    return mesh
