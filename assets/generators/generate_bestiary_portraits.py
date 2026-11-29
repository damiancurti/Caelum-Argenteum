"""Paint flat facial planes from the accepted face cells, retaining each individual's landmarks and colours."""

import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets/source/art/bestiary_portraits_980"


def painted_face(original, subject):
    # A reduced sketch guides edges, with a restricted colour ramp shared by neighbouring
    # pigment patches. The final cell is painted opaquely; no photographic grain is blended back.
    size = 128
    surface = (
        original.convert("RGB")
        .resize((72, 72), Image.Resampling.LANCZOS)
        .filter(ImageFilter.MedianFilter(3))
    )
    broad = surface.resize((size, size), Image.Resampling.BICUBIC).filter(
        ImageFilter.SMOOTH_MORE
    )
    pigment = broad.quantize(
        colors=20, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    )
    colours = pigment.convert("RGB").filter(ImageFilter.ModeFilter(5))
    # Keep long marks on ritual masks and eyes. A run of contiguous flat brush
    # planes preserves them at third-person distances without retaining skin microtexture.
    image = colours.resize((384, 384), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(image)
    reference = np.asarray(
        original.convert("RGB").resize((384, 384), Image.Resampling.BICUBIC),
        dtype=float,
    )
    mode = subject["treatment"]
    if mode in (
        "ceremonial paint",
        "veiled ceremonial face",
        "ritual mask",
        "avian skull",
    ):
        # Preserve narrow pale ritual markings across the broader coloured planes.
        reduced = original.convert("RGB").resize((96, 96), Image.Resampling.LANCZOS)
        a = np.asarray(reduced, dtype=float)
        b = np.asarray(reduced.filter(ImageFilter.MedianFilter(5)), dtype=float)
        ink = np.mean(a - b, axis=2) > 18
        tint = Image.fromarray((a // 22 * 22 + 9).clip(0, 255).astype("uint8")).resize(
            image.size, Image.Resampling.NEAREST
        )
        image.paste(
            tint,
            mask=Image.fromarray(ink.astype("uint8") * 255).resize(
                image.size, Image.Resampling.NEAREST
            ),
        )

    def rgb(v):
        return tuple(np.clip(v, 0, 255).astype("uint8"))

    for side, (u, v) in enumerate(subject["eyes_uv"]):
        x = round(u * 383)
        y = round(v * 383)
        # Sample the existing individual close to the approved landmark. Skin/hair/paint
        # colours remain shared with the larger mask, eye whites are muted in shadow.
        local = reference[max(0, y - 8) : y + 9, max(0, x - 18) : x + 19]
        lower = np.quantile(local.reshape(-1, 3), 0.18, axis=0)
        middle = np.quantile(local.reshape(-1, 3), 0.60, axis=0)
        light = np.quantile(local.reshape(-1, 3), 0.88, axis=0)
        width = (
            24
            if mode
            not in (
                "glowing skull",
                "luminous dark eyes",
                "avian skull",
                "dark sockets",
            )
            else 28
        )
        height = (
            9
            if mode
            not in (
                "glowing skull",
                "luminous dark eyes",
                "avian skull",
                "dark sockets",
            )
            else 14
        )
        slope = -1 if side == 0 else 1

        def lid(rx, rz, dy=0):
            return [
                (round(x + rx * a), round(y + rz * b + slope * a * 2 + dy))
                for a, b in (
                    (-1, 0),
                    (-0.55, -0.64),
                    (-0.04, -1),
                    (0.57, -0.74),
                    (1, 0),
                    (0.49, 0.63),
                    (-0.14, 0.72),
                    (-0.66, 0.46),
                )
            ]

        draw.polygon(lid(width + 3, height + 3), fill=rgb(lower * 0.69))
        if mode in ("avian skull", "dark sockets"):
            draw.polygon(lid(width, height), fill=rgb(lower * 0.75))
            continue
        if mode in ("ritual mask", "ceremonial paint", "veiled ceremonial face"):
            field = middle * 0.79
            iris = np.maximum(light * 1.10, [119, 73, 36])
            pupil = lower * 0.55
        elif mode == "opaque white eyes":
            field = light * 0.94
            iris = None
        elif mode == "glowing skull":
            field = lower * 0.70
            iris = np.maximum(light, [132, 211, 114])
            pupil = iris
        elif mode == "luminous dark eyes":
            field = lower * 0.64
            iris = middle * 0.58
            pupil = lower * 0.4
        else:
            field = 0.56 * light + 0.44 * np.array([174, 150, 122])
            iris = 0.56 * middle + 0.44 * np.array([89, 68, 40])
            pupil = lower * 0.47
        draw.polygon(lid(width, height), fill=rgb(field))
        if iris is not None:
            rad = height * 0.87
            draw.polygon(
                [
                    (x - rad, y),
                    (x - rad * 0.53, y - rad * 0.84),
                    (x + rad * 0.38, y - rad * 0.9),
                    (x + rad, y - rad * 0.03),
                    (x + rad * 0.48, y + rad * 0.70),
                    (x - rad * 0.5, y + rad * 0.67),
                ],
                fill=rgb(iris),
            )
            if mode != "glowing skull":
                draw.ellipse(
                    (x - rad * 0.33, y - rad * 0.59, x + rad * 0.34, y + rad * 0.52),
                    fill=rgb(pupil),
                )
        draw.line(lid(width + 1, height + 1)[:5], fill=rgb(lower * 0.66), width=3)
    return image.resize(original.size, Image.Resampling.NEAREST)


def render():
    rows = json.loads((SOURCE / "DESIGN.json").read_bytes())["species"]
    groups = {}
    for name, r in rows.items():
        groups.setdefault(r["base_texture"], []).append((name, r))
    outputs = {}
    records = {}
    for path, faces in groups.items():
        palette = Image.open(ROOT / path).copy()
        for name, r in faces:
            box = tuple(r["crop"])
            paint = painted_face(palette.crop(box), r)

            if "A" in palette.getbands():
                paint.putalpha(palette.crop(box).getchannel("A"))
            palette.paste(paint, box)
            records[name] = {"source": path, "crop": box}
        target = SOURCE / "materials" / Path(path).parent.name / Path(path).name
        if Path(path).parent.name == "embroidered":
            target = (
                SOURCE / "materials" / Path(path).parent.parent.name / Path(path).name
            )
        buf = BytesIO()
        palette.save(buf, format="PNG", compress_level=9)
        data = buf.getvalue()
        outputs[target] = data
        for name, _ in faces:
            records[name].update(
                output=target.relative_to(ROOT).as_posix(),
                sha256=hashlib.sha256(data).hexdigest(),
            )
    return outputs, records


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    outputs, records = render()
    for path, data in outputs.items():
        if args.check:
            if not path.is_file() or path.read_bytes() != data:
                raise ValueError(f"Stale portrait material: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    print(len(records), "portraits across", len(outputs), "atlas images")
