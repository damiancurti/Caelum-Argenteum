"""Sample the original equipment surface studies in each authored material region."""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

SHEET = Path(__file__).resolve().parents[1] / "source/art/equipment_materials_1025/samples.png"
# Column, row, diffuse contrast and native specular level, in 8-bit image units.
SURFACES = {
    "steel": (0, 0, 39, 124),
    "iron": (1, 0, 29, 53),
    "wood": (2, 0, 48, 35),
    "leather": (0, 1, 42, 26),
    "linen": (1, 1, 37, 5),
    "wool": (2, 1, 35, 3),
}


def surface_kind(material):
    words = set(material.lower().split("_"))
    if words & {"iron", "blackened"}:
        return "iron"
    if words & {"steel", "metal", "brass", "bronze", "silver", "gold", "copper", "chainmail"}:
        return "steel"
    if words & {"stock", "wood", "haft", "timber"}:
        return "wood"
    if words & {"leather", "belt", "strap", "sole", "hide"}:
        return "leather"
    if words & {"wool", "felt", "fur", "poncho", "knit", "velvet"}:
        return "wool"
    if words & {"canvas", "linen", "cloth", "lining", "binding", "fiber", "wrap", "rope", "ribbon", "cape", "burlap", "silk"}:
        return "linen"
    return None


@lru_cache(maxsize=6)
def study(kind):
    col, row, _, _ = SURFACES[kind]
    with Image.open(SHEET) as atlas:
        w, h = atlas.width // 3, atlas.height // 2
        tile = atlas.crop((col*w+12, row*h+12, (col+1)*w-12, (row+1)*h-12)).convert("L")
    # Remove the directional lighting of the reference, retaining long grain and fine tool marks.
    pixels = np.asarray(tile, dtype=np.float32)
    broad = np.asarray(tile.filter(ImageFilter.GaussianBlur(19)), dtype=np.float32)
    relief = pixels - .8*broad - .2*np.median(pixels)
    scale = max(1, np.percentile(abs(relief), 91))
    return Image.fromarray(np.clip(128 + 76*relief/scale, 0, 255).astype("uint8"))


@lru_cache(maxsize=96)
def relief_field(kind, size):
    # Maintain a readable grain at the small UV sizes used by older fitted models.
    tile = study(kind).resize(size, Image.Resampling.LANCZOS)
    values = np.asarray(tile, dtype=np.float32)
    centered = values - np.median(values)
    return np.clip(centered / max(25, np.percentile(abs(centered), 90)), -1.35, 1.35)


def paint(image, box, kind, response=None, inlay=None):
    if not kind or box[2] <= box[0] or box[3] <= box[1]:
        return
    tile = image.crop(box)
    rgba = np.array(tile)
    rgb = rgba[:, :, :3].astype(np.float32)
    field = relief_field(kind, tile.size)
    _, _, contrast, reflection = SURFACES[kind]
    value = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
    trim = np.asarray(inlay.crop(box), dtype=np.float32)/255 if inlay is not None else 0.
    # The darkest oxides take less light, and the engraved tier trim keeps its authored value.
    delta = field * contrast * (.36 + .40*value/255) * (1 - .76*trim)
    if kind == "steel":
        # A broad satin reflection reads on facets even under a sector's ambient light.
        # Dynamic highlights still come from the separate native reflection map.
        y, x = np.ogrid[:tile.height, :tile.width]
        band = .51*(x+.5)/tile.width + .87*(y+.5)/tile.height
        sheen = np.exp(-((band-.56)/.18)**2)
        delta += (sheen-.29) * (17 + .09*value) * (1-.48*trim)
    rgba[:, :, :3] = np.rint(np.clip(rgb + delta[:, :, None], 0, 255))
    image.paste(Image.fromarray(rgba), box)
    if response is not None:
        shine = reflection * (1 + .19*field) * (rgba[:, :, 3]/255)
        existing = np.asarray(response.crop(box))
        response.paste(Image.fromarray(np.maximum(existing, shine).clip(0,255).astype("uint8")), box)
