"""Wrap the painted human identities from the jaw to the nape and throughout both animation banks."""

from functools import lru_cache
import json

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from character_mesh_frames import Surface
from refine_model_materials import ART, cell_boxes
from sculpted_humanoid import skull_profile


STUDIES = ART / "held_grips_1022"
REGISTRY = json.loads((STUDIES / "FACES.json").read_bytes())
LOW, HIGH = 136.0, 171.0
# The top and bottom cap fans can span a half-turn beyond the seam.
UV_START, UV_PERIOD = .02, .64


@lru_cache(maxsize=8)
def portrait(form, variant):
    with Image.open(STUDIES / REGISTRY["sources"][int(variant != 0)]) as sheet:
        if variant:
            width, height = sheet.width // 3, sheet.height // 2
            x, y = (variant - 1) * width, form * height
        else:
            width, height = sheet.width // 2, sheet.height
            x, y = form * width, 0
        return np.array(
            sheet.crop((x, y, x + width, y + height))
            .convert("RGB")
            .resize((512, 512), Image.Resampling.LANCZOS),
            dtype=np.float32,
        )


def ramp(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def shape(form, variant, z):
    width = (8.55 if form else 9.15) * [1, 0.94, 1.06, 0.985][variant]
    jaw = (0.65 * 0.95 if form else 0.77) * [1, 0.89, 1.07, 0.94][variant]
    rings = np.asarray(skull_profile(width, jaw))
    radius = np.interp(z, rings[:, 0], rings[:, 4])
    center = np.interp(z, rings[:, 0], rings[:, 1])
    return center, radius


def eye_width(form, variant):
    return (4.3 if form else 4.6) * [1, 0.94, 1.06, 0.985][variant]


def sample(pixels, u, v):
    coords = np.broadcast_arrays(v * (pixels.shape[0] - 1), u * (pixels.shape[1] - 1))
    return np.stack(
        [
            map_coordinates(channel, coords, order=1, mode="nearest")
            for channel in pixels.transpose(2, 0, 1)
        ],
        axis=-1,
    )


@lru_cache(maxsize=8)
def pore_tile(form, variant):
    # Use clean cheek skin from this portrait, with mirrored edges for a seamless repeat.
    face = portrait(form, variant)
    box = face[260:290, 104:132] if not variant else face[220:245, 150:173]
    detail = box.mean(2)
    detail = (detail - np.median(detail)) / max(float(np.std(detail)), 1)
    half = np.concatenate([detail, detail[:, ::-1]], axis=1)
    return np.concatenate([half, half[::-1]], axis=0)


def grain(form, variant, u, v):
    tile = pore_tile(form, variant)
    coords = np.broadcast_arrays((v % 1) * tile.shape[0], (u % 1) * tile.shape[1])
    return map_coordinates(tile, coords, order=1, mode="grid-wrap").clip(-2.4, 2.4)


def face_texture(base, form, variant):
    width, height = 1920, 640
    yy, xx = np.mgrid[0:height, 0:width]
    # Extend one repeat over the occipital seam for the duplicated UV corners.
    theta = ((xx / (width - 1) - UV_START) / UV_PERIOD - 0.5) * 2 * np.pi
    z = HIGH - (HIGH - LOW) * yy / (height - 1)
    _, radius = shape(form, variant, z)
    registration = REGISTRY["rows"][form][variant]
    u = registration["center"] + np.sin(theta) * radius * registration[
        "eye_half"
    ] / eye_width(form, variant)
    v = np.interp(
        z,
        [
            144.5,
            149.95,
            152.8,
            157.85 + form * 0.3 + (0.35 if variant == 1 else 0),
            165,
            170.1,
        ],
        registration["features"],
    )
    source = portrait(form, variant)
    tint = np.asarray(base.crop((0, 0, 48, 48))).mean(axis=(0, 1))[:3]
    cheek = source[260:273, 104:122] if not variant else source[226:240, 165:182]
    color_scale = (tint * 1.24 / cheek.mean(axis=(0, 1))).clip(0.45, 1.9)
    front = sample(source, u, v) * color_scale
    angle = np.abs(np.arctan2(np.sin(theta), np.cos(theta)))
    neck = 1.0 - ramp(144.0, 152.0, z)
    side = np.sin(theta) ** 2
    # Broad light planes on the neck and warm folds under the jaw, then the fine skin grain.
    planes = (
        1.09
        + 0.07 * np.cos(theta)
        - 0.12 * side
        - 0.15
        * np.exp(-(((z - 144.5) / 2.5) ** 2))
        * (0.45 + 0.55 * np.maximum(np.cos(theta), 0))
    )
    planes += neck * 0.08 * np.cos(3 * theta + 0.12 * (z - 141))
    planes += 0.041 * grain(form, variant, theta / (2 * np.pi) * 12, z / 7.5)
    skin = tint[None, None, :] * planes[:, :, None]
    skin += (
        np.exp(-(((z - 153) / 6) ** 2))[:, :, None]
        * side[:, :, None]
        * np.array([4.0, -0.7, -1.8])
    )
    # Fold the photographed neck's broad colour variation around the nape.
    neck_v = 0.908 + 0.064 * (1.0 - np.clip((z - LOW) / 17.0, 0.0, 1.0))
    neck_rgb = sample(source, 0.50 + 0.135 * np.sin(theta), neck_v) * color_scale
    neutral = np.median(source[465:492, 208:304], axis=(0, 1)) * color_scale
    skin += (neck_rgb - neutral) * (0.66 * (1.0 - ramp(145.5, 152.0, z)))[:, :, None]
    # The helix and ear hollow come from the painted study, aligned to the existing ear.
    ear_source = portrait(form, 1)
    ear_u = (angle - np.pi * 0.5) / 0.46 + 0.5
    ear_v = (159.0 - z) / 6.8
    if form:
        ear_box = (0.20, 0.382, 0.282, 0.620)
    else:
        ear_box = (0.198, 0.375, 0.273, 0.604)
    ex, ey, er, eb = ear_box
    ear = sample(ear_source, ex + (er - ex) * ear_u, ey + (eb - ey) * ear_v)
    ear_tint = tint * 1.15 / ear_source[232:245, 166:180].mean(axis=(0, 1))
    boundary = np.sqrt(((ear_u - 0.50) / 0.53) ** 2 + ((ear_v - 0.50) / 0.53) ** 2)
    ear_blend = (1.0 - ramp(0.70, 1.0, boundary)) * 0.88
    skin += (ear * ear_tint - skin) * ear_blend[:, :, None]
    blend = (
        (1.0 - ramp(0.96, 1.50, angle))
        * ramp(144.8, 147.8, z)
        * (1.0 - ramp(165.2, 168.2, z))
    )
    colors = skin + (front - skin) * blend[:, :, None]
    return Image.fromarray(np.uint8(np.clip(np.rint(colors), 0, 255)))


def project(mesh, neutral, form, variant):
    result = []
    scale = max(s.positions[0, :, 2].max() for s in neutral) / 170.1
    for surface, registration in zip(mesh, neutral, strict=True):
        x, y, z = (registration.positions[0] / scale).T
        center, radius = shape(form, variant, z)
        radial = np.arctan2(y, x - center)
        # The anterior projection retains the registered pupils, nose and mouth.
        projected = np.arcsin(np.clip(y / radius, -1, 1))
        weight = (1 - ramp(0.93, 1.38, abs(radial))) * ramp(144.0, 148.0, z)
        angle = radial + (projected - radial) * weight
        longitude = angle / (2 * np.pi) + 0.5
        corners = longitude[surface.faces]
        crosses = np.ptp(corners, axis=1) > 0.5
        seam = (crosses[:, None] & (corners < 0.5)).astype(int)
        # Give shared seam vertices a second UV value without changing any animated point.
        keys = np.stack([surface.faces, seam], axis=-1).reshape(-1, 2)
        pairs, triangles = np.unique(keys, axis=0, return_inverse=True)
        ids, shift = pairs.T
        uv = np.column_stack(
            [
                UV_START + UV_PERIOD * (longitude[ids] + shift),
                np.clip((HIGH - z[ids]) / (HIGH - LOW), 0.0, 1.0),
            ]
        )
        result.append(
            Surface(
                surface.positions[:, ids], triangles.reshape(-1, 3), uv, surface.shader
            )
        )
    return result


def exposed_skin(base):
    image = base.convert("RGBA")
    for name, box in cell_boxes(*image.size):
        if name not in ("skin", "cheek", "ear"):
            continue
        tile = np.array(image.crop(box))
        h, w = tile.shape[:2]
        v, u = np.mgrid[0:h, 0:w]
        detail = grain(0, 0, u / w * 1.5, v / h * 1.5)
        rgb = tile[:, :, :3].astype(float) * (1 + 0.055 * detail[:, :, None])
        tile[:, :, :3] = np.uint8(np.clip(np.rint(rgb), 0, 255))
        image.paste(Image.fromarray(tile), box)
    return image
