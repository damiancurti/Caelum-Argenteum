"""Bake selective silver and gold finishes onto the UVs of existing ground equipment."""

import argparse
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import re
import struct

import numpy as np
from PIL import Image, ImageFilter
from wearable_helmet_styles import SILVER, GOLD, polished_shade

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
DATA = SRC / "caelum/data"
INVENTORY = "models/caelum/inventory"
OUTPUT = f"{INVENTORY}/ground_tiers"
FAMILIES = (
    "inventory_bladed_weapons",
    "inventory_axes",
    "inventory_polearms",
    "inventory_articulated_weapons",
    "inventory_ranged_weapons",
    "inventory_magic_weapons",
    "inventory_books",
    "inventory_orbs",
    "inventory_magic_tiers",
    "inventory_effigies",
    "inventory_shields",
    "inventory_armor_hands",
    "inventory_armor_feet",
    "inventory_armor_torso",
    "inventory_inherited_defaults",
)
CLASSES = {
    "CaelumWeaponPickup",
    "CaelumShieldPickup",
    "CaelumArmorPickup",
    "CA_LimboRonnieSword",
    "CA_LimboMagicImplement",
    "CaelumM01SwordPickup",
}
METALS = ("gold", "bronze", "silver", "iron", "steel", "dark_iron", "socket_atlas")


@lru_cache(maxsize=None)
def surfaces(path):
    blob = (SRC / path).read_bytes()
    magic, version, _, _, frames, _, count, _, _, _, offset, end = struct.unpack_from(
        "<4sI64s9I", blob
    )
    if magic != b"IDP3" or version != 15 or frames != 1 or end != len(blob):
        raise ValueError(f"Unexpected ground MD3: {path}")
    result = []
    for _ in range(count):
        magic, name, _, _, shaders, _, _, _, textures, _, _, size = struct.unpack_from(
            "<4s64s10I", blob, offset
        )
        if magic != b"IDP3" or shaders != 1:
            raise ValueError(f"Unexpected ground surface: {path}")
        material = re.sub(r"_\d+$", "", name.rstrip(b"\0").decode())
        image = blob[offset + textures : offset + textures + 64].split(b"\0")[0].decode()
        result.append((material, image))
        offset += size
    return result


def png(image):
    buffer = BytesIO()
    image.save(buffer, "PNG", compress_level=9)
    return buffer.getvalue()


def polished(source, finish, kind=None):
    """Preserve the authored UV layout, transparency, markings and relief shading."""
    original = Image.open(SRC / source).convert("RGBA")
    data = np.asarray(original)
    rgb = data[:, :, :3].astype(np.float32) / 255
    luma = rgb @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    h, w = luma.shape
    y, x = np.ogrid[:h, :w]
    u = (x + 0.5) / w
    v = (y + 0.5) / h
    phase = (u * 7 + v * 3.5 + 0.045 * np.sin(v * 12 * np.pi)) % 1
    light = np.clip(0.20 + 0.72 * np.sqrt(luma) + 0.16 * np.cos((u * 3 - v * 4) * 2 * np.pi), 0, 1)
    visible = (data[:, :, 3] > 32) & (luma > 0.035)
    silver = np.zeros((h, w), bool)
    gold = np.zeros((h, w), bool)
    if kind in ("magic", "buckler", "kite", "tower"):
        # Distance to the actual painted outline follows the shield silhouette.
        alpha = original.getchannel("A").point(lambda a: 255 if a > 80 else 0)
        bounds = alpha.getbbox()
        left, top, right, bottom = bounds
        xx = (x - left) / (right - left)
        yy = (y - top) / (bottom - top)
        thick = max(
            1, round(min(right - left, bottom - top) * (0.052 if finish == "shield2" else 0.099))
        )
        edge = np.asarray(alpha) > np.asarray(alpha.filter(ImageFilter.MinFilter(2 * thick + 1)))
        warm = (
            (rgb[:, :, 0] > rgb[:, :, 2] * 1.45)
            & (rgb[:, :, 1] > rgb[:, :, 2] * 1.10)
            & (rgb[:, :, 1] > 0.16)
        )
        if kind == "buckler":
            emblem = ((xx - 0.50) / 0.205) ** 2 + ((yy - 0.48) / 0.205) ** 2 < 1
        elif kind == "tower":
            emblem = warm & (xx > 0.14) & (xx < 0.89) & (yy > 0.24) & (yy < 0.75)
        elif kind == "kite":
            emblem = warm & (xx > 0.16) & (xx < 0.78) & (yy > 0.12) & (yy < 0.70)
        else:
            emblem = warm & (xx > 0.15) & (xx < 0.83) & (yy > 0.15) & (yy < 0.83)
        silver = edge | emblem
        if finish == "shield3":
            gold = emblem | (edge & warm & (((xx - 0.5) ** 2 + (yy - 0.46) ** 2) > 0.28))
    elif kind == "orb":
        # The orb's wooden spirals and blue core remain visible behind its band.
        design = json.loads(
            (ROOT / "assets/source/art/inventory_models_647/orbs/DESIGN.json").read_bytes()
        )
        for tier in (2, 3):
            part = design["variants"][f"orb_t{tier}"]["parts"][0]
            cx, cy = part["source_center"]
            rx, ry = part["source_radii"]
            xx = (x - cx) / rx
            yy = (y - cy) / ry
            # Its equatorial fitting curves lower in the middle of the relief.
            band = yy - (0.14 + 0.12 * np.maximum(0, 1 - xx * xx))
            region = (abs(xx) < 1.02) & (np.abs(band) < (0.115 if tier == 2 else 0.17))
            region &= (rgb[:, :, 0] > 0.12) & (rgb[:, :, 0] > rgb[:, :, 2] * 0.89)
            silver |= region
            if tier == 3:
                gold |= region & (abs(band) < 0.063)
    elif finish == "trim":
        silver = (phase > 0.13) & (phase < 0.78)
    elif finish == "silver":
        silver[:] = True
    elif finish == "gold":
        gold[:] = True
    elif finish == "inlay":
        silver[:] = True
        gold = (phase > 0.22) & (phase < 0.43)
    elif finish == "leather2":
        silver = (phase > 0.25) & (phase < 0.39)
    elif finish == "leather3":
        silver = (phase > 0.13) & (phase < 0.56)
        gold = (phase > 0.28) & (phase < 0.38)
    else:
        raise ValueError(f"Unknown ground finish {finish}")
    silver = silver & visible & ~gold
    gold = gold & visible
    result = data.copy()
    for mask, metal in ((silver, SILVER), (gold, GOLD)):
        if np.any(mask):
            result[mask, :3] = polished_shade(light[mask], metal)
    spec = np.where(silver | gold, np.uint8(224), np.uint8(0))
    diffuse = Image.fromarray(result)
    highlight = Image.fromarray(spec)
    # On the ground a full prop occupies tens of map units. A 512-pixel
    # material is sufficient even in the fitting room close-up. Orbs use a
    # three-panel atlas and retain a 384-pixel square for each ornament.
    limit = (1152, 384) if kind == "orb" else (512, 512)
    diffuse.thumbnail(limit, Image.Resampling.LANCZOS)
    highlight.thumbnail(limit, Image.Resampling.LANCZOS)
    return png(diffuse), png(highlight)


def select(surf, tier, model, folder):
    materials = {m for m, _ in surf}
    metal = [m for m in METALS if m in materials]
    accents = metal[:1]
    if folder == "shields":
        return {
            i: (
                (f"shield{tier}", model)
                if m.endswith("_front")
                else ("trim" if tier == 2 else "silver", None)
            )
            for i, (m, _) in enumerate(surf)
            if m.endswith("_front") or m in metal
        }
    if folder == "orbs":
        return {0: ("orb", "orb")}
    if model == "bolas":
        return {
            i: (f"leather{tier}", None) for i, (m, _) in enumerate(surf) if m == "bolas_leather"
        }
    if not metal:
        raise ValueError(f"No ground fittings specified for {folder}/{model}")
    result = {}
    for i, (m, _) in enumerate(surf):
        if m not in metal:
            continue
        if tier == 2 and m in accents:
            # Thin rivets and buckles need solid silver to survive mip filtering.
            small_fittings = (folder, model) in {
                ("armor_hands", "heavy"), ("armor_feet", "medium"), ("armor_torso", "light")
            }
            result[i] = ("silver" if small_fittings else "trim", None)
        if tier == 3:
            result[i] = (
                ("inlay" if len(metal) == 1 else "gold", None) if m in accents else ("silver", None)
            )
    return result


def bindings():
    models = {}
    for family in FAMILIES:
        contents = (DATA / (family + ".modeldef")).read_text("utf8")
        for cls, folder, model, sprite, frame in re.findall(
            r'Model (\w+) \{ Path "models/caelum/inventory/([^"]+)" Model 0 "([^"]+)\.md3" .*?FrameIndex (\w+) ([A-Z]) 0 0 \}',
            contents,
        ):
            if cls not in CLASSES:
                continue
            if sprite == "S479":
                tier = (ord(frame) - ord("A")) % 3 + 1
                if tier > 1:
                    models[cls, sprite, frame] = (folder, model, tier)
            elif frame == "A":
                for t, letter in ((2, "Y"), (3, "Z")):
                    models[cls, sprite, letter] = (folder, model, t)
    return models


def original_sprites():
    sources = {}

    def visit(rel):
        txt = (SRC / rel).read_text("utf8")
        for child in re.findall(r'(?im)^#include\s+"([^"]+)"', txt):
            if child != "caelum/data/ground_equipment_tiers.textures":
                visit(child)
        for code, block in re.findall(r'(?i)\bsprite\s+"?(\w{4})A0"?\s*,([^{}]*\{[^{}]*\})', txt):
            sources[code.upper()] = block

    visit("TEXTURES")
    return sources


def art_name(source, finish):
    local = Path(source).with_suffix("")
    return "_".join((*local.parts[-2:], finish)).lower()


def generated():
    files = {}
    defs = []
    aliases = []
    shaders = {}
    letters = set()
    sources = original_sprites()
    for (cls, sprite, frame), (folder, model, tier) in bindings().items():
        path = f"{INVENTORY}/{folder}/{model}.md3"
        surf = surfaces(path)
        binding = [f'Model {cls} {{ Path "{INVENTORY}" Model 0 "{folder}/{model}.md3"']
        for i, (finish, kind) in select(surf, tier, model, folder).items():
            src = surf[i][1]
            key = art_name(src, finish)
            if key not in shaders:
                img, spec = polished(src, finish, kind)
                files[f"{OUTPUT}/{key}.png"] = img
                files[f"{OUTPUT}/{key}_spec.png"] = spec
                shaders[key] = (src, finish)
            elif shaders[key] != (src, finish):
                raise ValueError(f"Ambiguous ground material {key}")
            binding.append(f' SurfaceSkin 0 {i} "ground_tiers/{key}.png"')
        binding.append(f" Scale 1 1 1 CorrectPixelStretch FrameIndex {sprite} {frame} 0 0 }}")
        defs.append("".join(binding))
        if frame in "YZ":
            letters.add(sprite)
    for sprite in sorted(letters):
        if sprite not in sources:
            # Native PNG sprites carry their offsets in the grAb archive chunk.
            matches = list((SRC / "sprites").rglob(sprite + "A0.png"))
            if len(matches) != 1:
                raise ValueError(f"No unique sprite source for {sprite}")
            p = matches[0]
            img = Image.open(p)
            blob = p.read_bytes()
            pos = blob.find(b"grAb")
            x, y = struct.unpack_from(">ii", blob, pos + 4) if pos >= 0 else (0, 0)
            sources[sprite] = (
                f' {img.width}, {img.height} {{ Offset {x}, {y} Patch "{p.relative_to(SRC).as_posix()}", 0, 0 }}'
            )
        for frame in "YZ":
            aliases.append(f'Sprite "{sprite}{frame}0",' + sources[sprite])
    files["caelum/data/ground_equipment_tiers.textures"] = ("\n".join(aliases) + "\n").encode()
    files["caelum/data/ground_equipment_tiers.modeldef"] = ("\n".join(defs) + "\n").encode()
    reg = ["class CaelumGroundFinishSpriteRegistry : Actor { States { Spawn:"]
    reg.extend("    " + sprite + " YZ 1;" for sprite in sorted(letters))
    files["caelum/data/CaelumGroundFinishSpriteRegistry.zs"] = (
        "\n".join(reg + ["    Stop;", "} }", ""])
    ).encode()
    lighting = []
    for key in sorted(shaders):
        lighting.append(
            f'material texture "{OUTPUT}/{key}.png" {{ specular "{OUTPUT}/{key}_spec.png" glossiness 38 specularlevel 1.2 }}'
        )
    files["caelum/data/ground_equipment_tiers.gldefs"] = ("\n".join(lighting) + "\n").encode()
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = generated()
    for member, payload in files.items():
        path = SRC / member
        if args.check:
            if not path.exists() or path.read_bytes() != payload:
                raise ValueError(f"Stale ground finish: {member}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
    print(f"{len(bindings())} ground model bindings and {len(files)} deterministic outputs.")
