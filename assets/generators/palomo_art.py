"""Palomo's rock dove profile and rest-space materials for the resident generator."""

from io import BytesIO
from math import cos, exp, pi, sin

import numpy as np
from character_mesh_frames import ROOT
from PIL import Image
from scipy.ndimage import map_coordinates
from sculpted_character_art import COLORS, MATERIALS

ART = ROOT / "assets/source/art"
CELL = 384
# Height, forward offset and two radii. The throat curves in beneath the
# mandible. The back of the skull flows down into the feathered neck.
PROFILE = np.array(
    [
        (133, -1, 8, 10),
        (138, -1.5, 12.2, 13.8),
        (142, -1.6, 11.6, 12.1),
        (146, -1.8, 10, 10.1),
        (149, -1.4, 9.1, 9.1),
        (151, -0.1, 9.6, 9.4),
        (153, 0.9, 10.3, 9.9),
        (155, 1.9, 11.2, 10.6),
        (157.5, 2.55, 11.65, 10.95),
        (160, 2.95, 11.6, 10.9),
        (162, 3, 11.15, 10.55),
        (164, 2.8, 10.5, 10),
        (166, 2.4, 9.35, 9.2),
        (168, 2, 7.6, 7.6),
        (169.5, 1.6, 5.3, 5.4),
        (170.45, 1.2, 3, 3.1),
        (170.8, 1, 0.4, 0.4),
    ]
)
EYE_ANGLE = 1.015
EYE_HEIGHT = 160.2


def face(a, z):
    x, rx, ry = [np.interp(z, PROFILE[:, 0], PROFILE[:, j]) for j in (1, 2, 3)]
    d = ((abs(a) - EYE_ANGLE) * 10.5) ** 2 + (z - EYE_HEIGHT) ** 2
    recess = 0.65 * exp(-d / 5.6)
    return np.array((x + (rx - recess) * cos(a), (ry - recess) * sin(a), z))


def eye(m, side):
    # Model the orbital ring and cornea as concentric curved surfaces,
    # with a full circular pupil visible even from the side.
    axis = np.array((cos(EYE_ANGLE), side * sin(EYE_ANGLE), 0.04))

    def globe(r, t, lift):
        a = side * (EYE_ANGLE + r * 0.199 * cos(t))
        return face(a, EYE_HEIGHT + r * 2.09 * sin(t)) + lift * axis

    count = 32
    for mat, profile in [
        ("cheek", [(1.34, -0.2), (1.24, 0.28), (1.12, 0.53), (0.96, 0.46)]),
        ("ear", [(1.09, 0.5), (0.99, 0.69), (0.94, 0.61)]),
        (
            "iris",
            [
                (0.985, 0.56),
                (0.89, 0.9),
                (0.67, 1.16),
                (0.43, 1.33),
                (0.18, 1.39),
                (0.01, 1.42),
            ],
        ),
    ]:
        m.rings(
            "head",
            mat,
            [
                [globe(r, side * 2 * pi * j / count, lift) for j in range(count)]
                for r, lift in profile
            ],
        )
        if mat == "iris":
            part = m.parts[-1]
            for k, (r, _) in enumerate(profile):
                for j in range(count + 1):
                    theta = side * 2 * pi * j / count
                    part.uv[k * (count + 1) + j] = (
                        (5.5 + side * 0.47 * r * cos(theta)) / 8,
                        (0.5 - 0.47 * r * sin(theta)) / 4,
                    )
            part.uv[-2:] = [5.5 / 8, 0.5 / 4]


def pigeon(m):
    angles = np.linspace(-pi, pi, 80, endpoint=False)
    heights = np.unique([*PROFILE[:, 0], *np.arange(157, 164, 0.6)])
    m.rings("head", "fur", [[face(a, z) for a in angles] for z in heights])
    head = m.parts[-1]
    head.uv[:, 1] = (2.035 + 0.93 * (170.8 - head.vertices[:, 2]) / (170.8 - 133)) / 4
    # Distinct upper bill, lower jaw and narrow commissure. The paired waxy
    # lobes at the root of a pigeon's bill enclose its lateral nostrils.
    m.sweep(
        "head",
        "nose",
        [
            (10, 0, 157.7, 4.4, 2.6),
            (14.8, 0, 157.45, 4.15, 2.35),
            (17.8, 0, 156.9, 3.3, 1.75),
            (20.4, 0, 156.2, 2.48, 1.42),
            (22.8, 0, 155.1, 1.5, 1.04),
            (23.8, 0, 153.9, 0.66, 0.68),
            (23.85, 0, 153.45, 0.13, 0.2),
        ],
        18,
    )
    m.sweep(
        "head",
        "pupil",
        [
            (12, 0, 155.7, 4.1, 0.47),
            (17.7, 0, 155.24, 3.1, 0.33),
            (21, 0, 154.77, 2, 0.24),
            (23.2, 0, 153.93, 0.5, 0.13),
        ],
        14,
    )
    m.sweep(
        "head",
        "horn",
        [
            (10, 0, 154.9, 3.7, 1.6),
            (14, 0, 154.65, 3.56, 1.1),
            (18, 0, 154.35, 2.8, 0.73),
            (21, 0, 154.08, 1.85, 0.53),
            (23, 0, 153.7, 0.33, 0.14),
        ],
        14,
    )
    for s in (-1, 1):
        eye(m, s)
        m.sweep(
            "head",
            "ivory",
            [
                (12, s * 1.12, 159.7, 1.92, 1.66),
                (14.2, s * 1.56, 159.53, 2.1, 1.76),
                (16.1, s * 1.48, 159.15, 1.86, 1.41),
                (17.95, s * 1.16, 158.5, 1.14, 0.57),
                (18.55, s * 0.91, 158.12, 0.54, 0.15),
            ],
            14,
        )
        m.oval("head", "brow", (15.73, s * 3.28, 159.03), (0.99, 0.23, 0.4), 10, 5)
    # Retain the traditional black top hat and its original overall height.
    m.loft(
        "head",
        "dark",
        [
            (168.1, 0.8, 0, 12.9, 13.3),
            (168.52, 0.8, 0, 15.4, 14.6),
            (169.3, 0.8, 0, 15.3, 14.6),
            (169.55, 0.8, 0, 13.6, 13.5),
        ],
        42,
    )
    m.loft(
        "head",
        "dark",
        [
            (169.1, 0.4, 0, 9.65, 10.3),
            (172, 0.2, 0, 9.3, 10),
            (181.85, -0.5, 0, 10.5, 11),
            (183, -0.5, 0, 9.9, 10.5),
        ],
        38,
    )
    m.loft(
        "head",
        "sash",
        [(169.6, 0.4, 0, 9.93, 10.59), (172.6, 0.15, 0, 9.64, 10.37)],
        38,
    )
    m.loft(
        "head", "seam", [(172.5, 0.1, 0, 9.72, 10.47), (172.95, 0.1, 0, 9.66, 10.4)], 38
    )


def hand_uv(surface):
    # Follow the palm, four fingers and thumb of the b0 hand separately.
    # Retain each circumference seam, measuring length along the bent digits.
    uv = surface.uv.copy()
    start = 0
    for _ in range(2):
        for levels, sides in [(8, 12), *[(4, 8)] * 4, (4, 9)]:
            end = start + levels * (sides + 1)
            ring = surface.positions[0, start:end].reshape(levels, sides + 1, 3)
            assert np.allclose(ring[:, 0], ring[:, -1])
            centers = ring[:, :-1].mean(axis=1)
            arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(centers, axis=0), axis=1))]
            t = arc / arc[-1]
            v = 0.05 + 0.46 * (1 - t) if levels == 8 else 0.55 + 0.40 * t
            uv[start:end, 1] = np.repeat(v, sides + 1) / 4
            uv[end : end + 2, 1] = v[[0, -1]] / 4
            start = end + 2
    assert start == len(uv)
    return uv


def rest_uv(surface):
    """Anchor wool and hand markings to the neutral mesh across all 59 poses."""
    uv = surface.uv.copy()
    grid = np.array([8, 4])
    cell = np.floor(uv * grid)
    ids = cell @ [1, 8]
    if np.all(ids == MATERIALS.index("skin")):
        return hand_uv(surface)
    x, y, z = surface.positions[0].T
    for material in np.unique(ids):
        mask = ids == material
        if MATERIALS[int(material)] in ("cloth", "pants", "leather", "sole"):
            # Original seam coordinates wrap the sleeves without stretching the side view.
            u = surface.uv[:, 0] * 8 - cell[:, 0]
            v = z + 0.075 * x
        else:
            u = y + 0.58 * x
            v = z + 0.17 * x
        for i, a in enumerate([u, v]):
            values = a[mask]
            t = (values - values.min()) / max(1, float(np.ptp(values)))
            uv[mask, i] = (
                cell[mask, i] + 0.055 + 0.89 * (t if i == 0 else 1 - t)
            ) / grid[i]
    return uv


def materials(palette):
    # Bake existing project swatches in rest space. There is no highlight
    # lookup by vertex normal and no emissive or specular layer.
    def plate(path):
        with Image.open(ART / path) as sheet:
            return np.asarray(sheet.convert("L"), dtype=np.float32)

    textiles = plate("character_clothing_1046/weaves.png")
    plumage = plate("creature_surfaces_1044/study.png")
    y, x = np.mgrid[0:CELL, 0:CELL] / (CELL - 1)

    def sample(sheet, tile, u, v):
        a, b = divmod(tile, 3)

        def wrap(p):
            return 0.042 + 0.916 * (1 - abs(1 - p % 2))

        arr = map_coordinates(
            sheet,
            [(a + wrap(v)) * sheet.shape[0] / 3, (b + wrap(u)) * sheet.shape[1] / 3],
            order=1,
        )
        return np.clip((arr - arr.mean()) / max(float(arr.std()), 1), -2.3, 2.3)

    rng = np.random.default_rng(1060)
    atlas = Image.new("RGB", (8 * CELL, 4 * CELL))
    colors = {
        **COLORS,
        **palette,
        "skin": (93, 104, 117),
        "nose": (74, 72, 77),
        "horn": (108, 99, 96),
        "pupil": (24, 22, 25),
        "brow": (73, 62, 57),
        "ivory": (192, 185, 164),
        "ear": (201, 138, 79),
        "cheek": (115, 104, 94),
        "dark": (42, 40, 45),
        "leather": (89, 58, 40),
        "metal": (148, 139, 118),
        "brass": (159, 123, 72),
        "sole": (52, 40, 33),
    }
    cloth = {
        "cloth": 2,
        "seam": 4,
        "pants": 4,
        "sash": 3,
        "leather": 1,
        "sole": 8,
        "trim": 0,
        "dark": 2,
    }
    for idx, name in enumerate(MATERIALS):
        fleck = rng.normal(0, 1, x.shape)
        base = np.array(colors[name], float)
        if name in (
            "lip",
            "glint",
            "hair",
            "hairlight",
            "furshade",
            "furcream",
            "hooftip",
            "rock",
            "ember",
            "mark",
            "fang",
            "claw",
        ):
            continue
        if name in cloth:
            count = {
                "cloth": 3.6,
                "pants": 2.9,
                "dark": 3.4,
                "sash": 2.2,
                "leather": 2.5,
            }.get(name, 2)
            u = (
                x * count
                + 0.017 * np.sin(14 * y + 2 * x)
                + 0.014 * np.cos(25 * x - 6 * y)
            )
            v = y * (count + 0.3) + 0.012 * np.sin(24 * x + 4 * y)
            grain = sample(textiles, cloth[name], u, v)
            fold = 0.078 * np.cos(24 * x + 1.25 * np.sin(5 * y)) + 0.038 * np.sin(
                50 * x + 6 * y
            )
            k = 1.035 + 0.155 * grain + 0.036 * fleck + fold - 0.12 * y
            if name == "cloth":
                k *= (
                    1.21
                    - 0.22 * np.exp(-(((y - 0.08) / 0.13) ** 2))
                    - 0.22 * np.exp(-(((y - 0.78) / 0.11) ** 2))
                )
            if name == "pants":
                k *= 0.89
            if name in ("cloth", "pants"):
                # Round the sleeves and legs with a broad diffuse falloff,
                # then break the weave with short folds at elbows and knees.
                bend = 0.58 if name == "cloth" else 0.60
                theta = 2 * pi * (x - 0.055) / 0.89
                k *= 0.92 + 0.105 * np.cos(2 * theta) + 0.035 * np.cos(theta)
                p = y - bend + 0.024 * np.sin(3 * theta) + 0.012 * np.cos(6 * theta)
                k *= 1 + 0.18 * np.sin(82 * p) * np.exp(-((p / 0.102) ** 2))
                k *= 1 - 0.22 * np.exp(-(((y - 0.095) / 0.068) ** 2))
            rgb = k[..., None] * base
        elif name == "fur":
            # Small overlapping feather barbs on the crown, then larger
            # contour feathers at the throat. The colour shift is diffuse.
            a = (x - 0.5) / 0.93 * 2 * pi
            h = (y - 0.035) / 0.93
            u = (x - 0.035) / 0.93
            soft = sample(
                plumage,
                3,
                8 * u + 0.065 * np.sin(17 * h),
                4.7 * h + 0.066 * np.cos(7 * a),
            )
            down = sample(
                plumage,
                3,
                5 * u + 0.09 * np.sin(9 * h),
                3.3 * h + 0.13 + 0.09 * np.sin(5 * a),
            )
            neck = np.clip((h - 0.34) / 0.24, 0, 1)
            tint = np.exp(-(((h - 0.69) / 0.14) ** 2))
            purp = np.exp(-(((h - 0.83) / 0.115) ** 2))
            shade = (
                0.81
                + 0.14 * np.cos(a)
                + 0.1 * np.cos(3 * a - 1) * np.exp(-(((h - 0.35) / 0.24) ** 2))
            )
            shade += 0.10 * np.sin(8 * h) - 0.24 * np.exp(-(((h - 0.086) / 0.075) ** 2))
            shade += 0.089 * soft * (1 - neck) + 0.156 * down * neck + 0.038 * fleck
            slate = (
                np.array([111, 127, 148]) * (1 - neck[..., None])
                + np.array([80, 91, 115]) * neck[..., None]
            )
            slate += tint[..., None] * [-24, 32, 1] + purp[..., None] * [23, -10, 19]
            rgb = slate * shade[..., None]
        elif name == "skin":
            theta = 2 * pi * (x - 0.035) / 0.93
            scale = sample(plumage, 6, 1.75 * x, 1.25 * y)
            grain = sample(plumage, 5, 3.5 * x, 2.7 * y)
            bend = y + 0.006 * np.cos(3 * theta)
            crease = np.exp(-(((bend - 0.711) / 0.008) ** 2)) + np.exp(
                -(((bend - 0.854) / 0.007) ** 2)
            )
            k = (
                0.90
                - 0.155 * np.cos(2 * theta)
                + 0.067 * scale
                + 0.032 * fleck
                + 0.035 * grain
            )
            k -= 0.27 * np.exp(-(((y - 0.07) / 0.104) ** 2)) + 0.12 * np.exp(
                -(((y - 0.55) / 0.08) ** 2)
            )
            k -= 0.18 * crease
            rgb = base * k[..., None] + y[..., None] * [13, -5, -10]
        elif name == "iris":
            r = 2 * np.hypot(x - 0.5, y - 0.5)
            a = np.arctan2(y - 0.5, x - 0.5)
            k = 1 + 0.10 * np.sin(a * 57 + 3 * r) + 0.07 * fleck - 0.18 * y
            rgb = np.stack([210 * k, 114 * k + 51 * r, 34 * k + 19 * r], axis=-1)
            rgb[r > 0.85] = [62, 46, 35]
            rgb[r < 0.44] = [15, 15, 19]
            rgb[np.hypot(x - 0.397, y - 0.38) < 0.047] = [220, 210, 185]
        else:
            k = (
                0.97
                + 0.043 * fleck
                + 0.085 * np.cos(pi * y)
                + 0.034 * np.sin(18 * x + 3 * y)
            )
            if name in ("brass", "metal"):
                k += 0.10 - 0.68 * ((x - 0.44) ** 2 + (y - 0.34) ** 2)
            if name in ("nose", "horn", "ivory"):
                k += 0.21 * np.sin(2 * pi * x) - 0.12 * y
            rgb = base * k[..., None]
        atlas.paste(
            Image.fromarray(np.clip(rgb, 0, 255).astype("u1")),
            ((idx % 8) * CELL, (idx // 8) * CELL),
        )
    stream = BytesIO()
    atlas.save(stream, "PNG", compress_level=6)
    return stream.getvalue()
