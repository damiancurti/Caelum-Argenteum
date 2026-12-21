"""Bake the painted finishes for #1006 from the registered native UV materials."""
import argparse
from io import BytesIO
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import math
import re

import numpy as np
from PIL import Image

from equipment_materials import paint, surface_kind
from character_mesh_frames import ROOT, read_model
from generate_enemy_textiles import bounds
from sculpted_character_art import MATERIALS

SRC = ROOT / "src"
OUTPUT = SRC / "filter/game-doom"
ART = ROOT / "assets/source/art"
MODELS = SRC / "models/caelum"
THREADS = [(187, 148, 97), (151, 167, 147), (193, 143, 121),
           (147, 164, 180), (193, 164, 118), (174, 145, 132), (177, 160, 112)]


def role(name):
    names = name.lower().split("_")
    if any(n in names for n in ("cloth", "trim", "seam", "sash", "poncho", "linen", "apron", "rags", "pants", "wool", "fiber", "burlap", "binding", "ribbon", "silk", "felt", "velvet", "cape", "lace", "damask", "brocade", "knit", "wrap", "border")):
        return "weave"
    if any(n in names for n in ("leather", "braid", "belt", "rope", "strap", "sole", "hide")):
        return "leather"
    if any(n in names for n in ("metal", "bronze", "brass", "iron", "steel", "silver", "gold", "copper", "chainmail")):
        return "chased"
    if any(n in names for n in ("wood", "haft", "stock", "timber", "straw")):
        return "wood"
    if any(n in names for n in ("scales", "scale", "scute", "shell", "carapace")):
        return "scales"
    if any(n in names for n in ("fur", "furshade", "furcream", "feathers", "plume", "plumage", "coverts", "feather", "mane", "hair", "flight", "coat")):
        return "coat"
    return None


def finish(image, box, material, family):
    kind = role(material)
    if not kind:
        return
    tile = image.crop(box)
    a = np.array(tile)
    rgb = a[:, :, :3].astype(np.float32)
    h, w = rgb.shape[:2]
    y, x = np.ogrid[:h, :w]
    u, v = (x + .5) / w, (y + .5) / h
    phase = np.pi * 2
    tone = np.mean(rgb, axis=2)
    thread = np.array(THREADS[family % len(THREADS)])
    def ridge(d, width):
        return np.clip(1 - abs(d) / max(width, 1 / min(h, w)), 0, 1)
    if kind == "weave":
        zig = 2 * abs((u * (3 + family % 3)) % 1 - .5)
        # Narrow outlines enclose a two-colour woven guard. The broken
        # highlight follows alternate faces of the thread across the repeat.
        band = ridge(v - .33, .16)
        rails = np.maximum(ridge(v - .18, .027), ridge(v - .48, .027))
        motif = np.maximum(ridge(v - .24 - zig * .18, .040),
                           .65 * ridge(v - .42 + zig * .18, .031))
        threadmask = np.maximum(rails, motif)
        grain = np.sin(phase * (u * 19 + v * 29)) * .028
        rgb *= (1 + grain - .19 * band + .055 * np.cos(phase * (u * 3 + v * .35)))[:, :, None]
        accent = thread * (.43 + tone[:, :, None] / 250)
        rgb += (accent - rgb) * (.78 * threadmask)[:, :, None]
    elif kind == "leather":
        edge = np.minimum(abs(v - .22), abs(v - .78))
        stitches = ridge(edge - .022 * np.sin(phase * u * 9), .025) * (.18 + .82 * (np.cos(phase * u * 9) > -.35))
        rgb *= (1 - .19 * ridge(edge, .075) + .05 * np.sin(phase * (v * 9 + u * 2)))[:, :, None]
        rgb += (thread - rgb) * (.63 * stitches)[:, :, None]
    elif kind == "chased":
        rails = ridge(v - .16, .025) - ridge(v - .19, .025)
        rgb += (32 * rails + 6 * np.cos(phase * (u + v * 2)))[:, :, None]
    elif kind == "wood":
        grain = np.sin(phase * (u * 5 + .27 * np.sin(v * 6) + .16 * np.sin(v * 11 + u * 3)))
        rgb *= (1.04 - .18 * np.maximum(grain, 0) ** 5)[:, :, None]
    elif kind == "scales":
        arc = (v * 7) % 1 - .30 - .37 * np.sin(np.pi * ((u * 7 + np.floor(v * 7) / 2) % 1))
        rgb *= (1 - .19 * ridge(arc, .14) + .15 * ridge(arc - .16, .16))[:, :, None]
    else:
        tufts = np.cos(phase * (u * 12 + .45 * np.sin(v * 9) + .23 * np.sin(u * 16)))
        rgb *= (1 + .13 * tufts * (.3 + .7 * np.sin(v * 13 + u * 7) ** 2))[:, :, None]
    a[:, :, :3] = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)
    image.paste(Image.fromarray(a), box)


def cell_boxes(width, height):
    for i, name in enumerate(MATERIALS):
        col, row = i % 8, i // 8
        yield name, (col*width//8, row*height//4, (col+1)*width//8, (row+1)*height//4)


@lru_cache(maxsize=4)
def surface_sample(kind):
    column, row = {"skin": (0, 0), "chased": (1, 0), "leather": (0, 1), "wood": (1, 1)}[kind]
    with Image.open(ART / "material_studies_1021/samples.png") as sheet:
        w, h = sheet.width // 2, sheet.height // 2
        # Keep the transition at the edge of adjoining painted studies outside each UV cell.
        return sheet.crop((column*w + 8, row*h + 8, (column+1)*w - 8, (row+1)*h - 8)).convert("L")


@lru_cache(maxsize=128)
def surface_relief(kind, size):
    sample = surface_sample(kind).resize(size, Image.Resampling.LANCZOS)
    values = np.asarray(sample, dtype=np.float32)
    low, high = np.percentile(values, [5, 95])
    return np.clip((values - np.median(values)) / max(high-low, 1), -.85, .85)


def face_detail(image, box, material):
    if material not in ("skin", "cheek", "lip", "ear", "nose", "ivory", "iris"):
        return
    tile = np.array(image.crop(box))
    rgb = tile[:, :, :3].astype(np.float32)
    relief = surface_relief("skin", (tile.shape[1], tile.shape[0]))[:, :, None]
    shade = np.linspace(0, 1, tile.shape[0], dtype=np.float32)[:, None, None]
    if material in ("ivory", "iris"):
        rgb *= (.89 + .10 * shade) if material == "ivory" else (1.08 - .17 * shade)
    else:
        rgb *= 1 + .18 * shade + .15 * relief
        if material in ("cheek", "lip", "ear"):
            rgb += np.array([6, -1, -2], dtype=np.float32) * (1 - shade)
    tile[:, :, :3] = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)
    image.paste(Image.fromarray(tile), box)


def gear_cells(record):
    path = SRC / record["source"]
    if path.suffix == ".obj":
        shaders = sorted({line.split()[1] for line in path.read_text().splitlines() if line.startswith("usemtl ")})
        side = math.ceil(math.sqrt(len(shaders)))
        for i, shader in enumerate(shaders):
            c, r = i % side, i // side
            yield Path(shader).stem, (c*256, r*256, (c+1)*256, (r+1)*256)
        return
    shaders = sorted({s.shader for s in read_model(path.read_bytes())})
    side = math.ceil(math.sqrt(len(shaders)))
    specpath = ART / "inventory_models_647" / path.parent.name / "DESIGN.json"
    if not specpath.exists():
        return
    spec = json.loads(specpath.read_bytes())
    for name, info in spec["materials"].items():
        if info["texture"] not in shaders:
            continue
        i = shaders.index(info["texture"])
        x, y = (i%side)*256+2, (i//side)*256+2
        w, h = info["image_size"]
        l, t, r, b = info["rect_pixels"]
        yield name, (x+round(252*l/w), y+round(252*t/h), x+round(252*r/w), y+round(252*b/h))


def groups():
    players = MODELS / "players"
    for path in sorted(players.glob("head*.png")):
        with Image.open(path) as head:
            yield path, 0, list(cell_boxes(*head.size))
    for path in sorted(players.glob("b[0-9]*.png")):
        yield path, int(path.stem[1:]) // 2, list(cell_boxes(384, 192))
    for sub in ("residents", "creatures", "troops"):
        for path in sorted((MODELS/sub).rglob("*.png")):
            key = path.parent.name if sub == "creatures" else re.sub(r"\d+$", "", path.stem)
            family = sum(key.encode()) % 7
            size = (768, 256) if sub == "troops" else (384,192)
            yield path, family, list(cell_boxes(*size))
    records = json.loads((ART / "worn_equipment_904/MODULES.json").read_bytes())
    for rec in records:
        key = rec["module"]
        base = players/"gear"/(key+".png")
        with Image.open(base) as im:
            cells = list(cell_boxes(*im.size)) if im.size==(384,192) else list(gear_cells(rec))
        if not any(role(n) for n,_ in cells):
            with Image.open(base) as im:
                cells = [("metal" if rec["category"]=="armor" else "leather", (0,0,*im.size))]
        for p in [base, *sorted(base.parent.glob(key+"_t[23].png"))]:
            yield p, sum(rec["item"].encode()) % 7, cells
    # Use the actual game atlas, including subsequent author corrections.
    aliases = {"beast_men":"beastmen", "forest_guardians":"forestguardians",
               "hybrid_serpents":"hybrid_serpents", "teju":"teju"}
    for manifest in sorted(ART.glob("*/ANIMATION.json")):
        data = json.loads(manifest.read_bytes())
        if not isinstance(data,dict) or not isinstance(data.get("species"),dict):
            continue
        group = re.sub(r"_\d+$", "", manifest.parent.name)
        folder = MODELS/"folklore"/aliases.get(group, group.replace("_",""))
        found = {}
        for entry in data["species"].values():
            if not isinstance(entry,dict) or not entry.get("design"):
                continue
            design = json.loads((ROOT/entry["design"]).read_bytes())
            for name, info in design.get("materials",{}).items():
                if not role(name) or not isinstance(info,dict) or not ("tile" in info or "uv_rect" in info):
                    continue
                batch = info.get("native_batch","atlas")
                registered = (entry.get("textures") or {}).get(batch, "materials.png" if batch=="atlas" else "")
                if not registered:
                    continue
                p = folder/Path(registered).name
                if not p.exists():
                    continue
                with Image.open(p) as im:
                    rect = bounds(design,name,im.size)
                found.setdefault(p, {})[rect] = name
        for p, windows in sorted(found.items()):
            yield p, sum(group.encode())%7, [(n,r) for r,n in windows.items()]
    pombero = json.loads((ART/"pombero_455/DESIGN.json").read_bytes())
    path = MODELS/"folklore/pombero461/materials.png"
    with Image.open(path) as im:
        cells=[(k,bounds(pombero,k,im.size)) for k in ("linen","burlap","straw","rope","leather")]
    yield path, 1, cells
    path = MODELS/"folklore/cuero660/materials.png"
    with Image.open(path) as im:
        w,h=im.size
    yield path, 4, [("scales",(0,0,w//2,h//2))]
    for sub, name, kind in (("folklore/nahuelito662","skin.png","scales"),
                            ("bull","bull_skin.png","coat")):
        path=MODELS/sub/name
        with Image.open(path) as im:
            yield path, 4, [(kind,(0,0,*im.size))]
    path=MODELS/"inventory/orbs/atlas.png"
    with Image.open(path) as im:
        w,h=im.size
    # Repeat the same engraved latitude on the three UV panels of this orb.
    yield path, 3, [("silver",(w*i//3,0,w*(i+1)//3,h)) for i in range(3)]
    ground = {}
    for rec in records:
        path = SRC/rec["source"]
        spec = ART/"inventory_models_647"/path.parent.name/"DESIGN.json"
        if not spec.is_file():
            continue
        for n, info in json.loads(spec.read_bytes()).get("materials",{}).items():
            if role(n) and isinstance(info,dict) and "texture" in info:
                ground.setdefault(SRC/info["texture"],{})[tuple(info["rect_pixels"])] = n
    # These SurfaceSkin pages supersede the embedded material on dropped
    # T2/T3 items. Use the existing specular footprint to chase the metal
    # without spreading silver/gold onto the backing, wood or gemstone.
    for path in sorted((MODELS/"inventory/ground_tiers").glob("*.png")):
        if path.stem.endswith("_spec"):
            continue
        with Image.open(path) as im:
            yield path, 0, [("metal",(0,0,*im.size))]
    for path, mats in sorted(ground.items()):
        yield path, 0, [(n,rect) for rect,n in mats.items()]


def equipment_regions():
    from generate_ground_equipment_tiers import bindings, surfaces, select, art_name

    records = json.loads((ART / "worn_equipment_904/MODULES.json").read_bytes())
    ground = {}
    for rec in records:
        if rec["category"] not in ("weapon", "armor"):
            continue
        folder = (SRC / rec["source"]).parent.name
        design = ART / "inventory_models_647" / folder / "DESIGN.json"
        if not design.is_file():
            continue
        for material, info in json.loads(design.read_bytes()).get("materials", {}).items():
            if not isinstance(info, dict) or "texture" not in info:
                continue
            kind = surface_kind(material)
            if material == "navy" and folder == "armor_torso":
                kind = "wool"
            if kind:
                ground.setdefault(SRC / info["texture"], {})[tuple(info["rect_pixels"])] = kind
    tier_sources = {}
    for folder, model, tier in sorted(set(bindings().values())):
        if folder == "shields":
            continue
        parts = surfaces(f"models/caelum/inventory/{folder}/{model}.md3")
        for index, (finish, _) in select(parts, tier, model, folder).items():
            shader = parts[index][1]
            tier_sources[art_name(shader, finish)] = SRC / shader
    return ground, tier_sources


def output(path, data, check):
    if path.is_file() and path.read_bytes() == data:
        return
    if check:
        raise ValueError(f"Stale equipment finish: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def png(im):
    out = BytesIO()
    im.save(out, "PNG", compress_level=6)
    return out.getvalue()


def generate(check=False):
    count = 0
    cached = {}
    ground, tier_sources = equipment_regions()
    declarations = []
    for source, family, cells in groups():
        target = OUTPUT / source.relative_to(SRC)
        if source == MODELS / "residents/palomo.png":
            # His resident atlas already carries the feather and textile detail.
            output(target,source.read_bytes(),check)
            count += 1
            continue
        face = source.parent == MODELS / "players" and source.name.startswith("head")
        if face and not source.name.startswith(("head0_", "head1_")):
            from species_portraits import texture
            output(target, png(texture(source.stem)), check)
            count += 1
            continue
        gear = source.parent == MODELS / "players/gear" and source.name.startswith(("w", "a"))
        origin = tier_sources.get(source.stem) if source.parent.name == "ground_tiers" else source
        regions = ground.get(origin, {})
        if gear or regions:
            with Image.open(source) as original:
                im = original.convert("RGBA")
            existing = source.with_stem(source.stem + "_spec")
            inlay = None
            if existing.is_file():
                with Image.open(existing) as mask:
                    inlay = mask.convert("L")
            # The navy robe panel occupies just eight texels on the 512px fitted atlas.
            # Give its existing UVs more yarn detail at close range.
            scale = 4 if gear and source.stem.split("_t")[0] == "a1_0" else 1
            if scale > 1:
                size = (im.width * scale, im.height * scale)
                alpha = im.getchannel("A").resize(size, Image.Resampling.NEAREST)
                im = im.resize(size, Image.Resampling.BICUBIC)
                im.putalpha(alpha)
                if inlay is not None:
                    inlay = inlay.resize(size, Image.Resampling.NEAREST)
            response = (inlay.copy() if inlay else Image.new("L", im.size)) if gear else None
            if gear:
                for material, rect in cells:
                    box = tuple(coordinate * scale for coordinate in rect)
                    kind = surface_kind(material)
                    if source.stem.startswith("a0_") and inlay and inlay.crop(box).getextrema()[0] > 0:
                        # The helmet painter also gilds the cloth trim cells at higher tiers.
                        kind = "steel"
                    if scale > 1 and material == "navy":
                        kind = "wool"
                    if kind:
                        # Keep a soft edge highlight and subdued leather seams.
                        if kind in ("steel", "iron", "leather"):
                            original = im.crop(box)
                            finish(im, box, material, family)
                            strength = .74 if kind == "steel" else .48
                            im.paste(Image.blend(original, im.crop(box), strength), box)
                        paint(im, box, kind, response, inlay)
                    else:
                        finish(im, box, material, family)
            else:
                # UV rectangles on replacement SurfaceSkin pages use the same coordinates as the source shader.
                for box, kind in regions.items():
                    paint(im, box, kind, inlay=inlay)
            output(target, png(im), check)
            if gear:
                output(target.with_stem(target.stem + "_spec"), png(response), check)
                if inlay is None:
                    stem = source.relative_to(SRC).with_suffix("").as_posix()
                    declarations.append(f'material texture "{stem}.png" {{ specular "{stem}_spec.png" glossiness 32 specularlevel 1.2 }}')
            count += 1
            continue
        digest = sha256(source.read_bytes()).digest()
        if source.parent.name=="ground_tiers":
            digest += sha256(source.with_stem(source.stem+"_spec").read_bytes()).digest()
        key = digest, family, face, tuple((m,tuple(b)) for m,b in cells)
        if key not in cached:
            with Image.open(source) as original:
                im = original.convert("RGBA")
            base = im.copy() if source.parent.name=="ground_tiers" else None
            for material, box in cells:
                if face:
                    face_detail(im, box, material)
                else:
                    finish(im, box, material, family)
            if base is not None:
                with Image.open(source.with_stem(source.stem+"_spec")) as mask:
                    im = Image.composite(im,base,mask.convert("L"))
            out = BytesIO()
            im.save(out,"PNG",compress_level=6)
            cached[key] = out.getvalue()
        output(target, cached[key], check)
        count += 1
    output(SRC / "caelum/data/equipment_surface_response.gldefs",
           ("\n".join(sorted(declarations)) + "\n").encode(), check)
    print(f"{count} registered model skins {'verified' if check else 'painted'}")

if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
