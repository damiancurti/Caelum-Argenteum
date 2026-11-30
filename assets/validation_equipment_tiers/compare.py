"""Compare each stamped triplet inside the gameplay viewport and assemble matched closeups of the actual captures."""

import argparse
import hashlib
import json
import struct
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from tiers import BASE, Case, jobs
from studio import ROOT

THRESHOLD = 12
MODULES = json.loads(
    (ROOT / "assets/source/art/worn_equipment_904/MODULES.json").read_bytes()
)
NAMES = {
    key: MODULES[index - 1]["item"].replace("_", " ").title()
    for key, index in BASE.items()
}
SLOT_NAMES = ("Weapon", "Shield", "Head", "Torso", "Hands", "Feet")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def difference(before, after):
    delta = np.max(np.abs(before - after), axis=2)
    return delta > THRESHOLD


def stats(folder, form, slot, kind, floor):
    pics = [
        Image.open(folder / Case(form, slot, kind, t, floor).filename).convert("RGB")
        for t in range(1, 4)
    ]
    rgb = [np.asarray(im).astype(np.int16) for im in pics]
    masks = [difference(rgb[t], rgb[t + 1]) for t in (0, 1)]
    h, w = masks[0].shape
    for m in masks:
        # Exclude the screenshot stamp, remaining engine status at the foot and window edges.
        m[: round(h * 0.045)] = False
        m[round(h * 0.90) :] = False
        m[round(h * 0.74) :, : round(w * 0.30)] = False
        m[round(h * 0.74) :, round(w * 0.70) :] = False
        m[:, : round(w * 0.10)] = False
        m[:, round(w * 0.90) :] = False
    union = masks[0] | masks[1]
    if union.any():
        y, x = np.where(union)
        extra = max(9, int(max(np.ptp(x), np.ptp(y)) * 0.10))
        rect = [
            max(0, int(x.min() - extra)),
            max(0, int(y.min() - extra)),
            min(w, int(x.max() + extra + 1)),
            min(h, int(y.max() + extra + 1)),
        ]
    else:
        rect = [int(w * 0.32), int(h * 0.16), int(w * 0.68), int(h * 0.80)]
    measures = []
    for idx, mask in enumerate(masks):
        selected = rgb[idx + 1][mask]
        if selected.size:
            r, g, b = selected.T
            # Count diagnostic painted hues only among pixels that actually changed in this exact projection.
            cool = (
                (b >= r - 4)
                & (g >= r - 6)
                & (np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b]) <= 62)
                & (g >= 98)
            )
            gold = (r >= g + 9) & (g >= b + 15) & (r >= 100)
        else:
            cool = gold = np.zeros(0, dtype=bool)
        measures.append(
            dict(
                changed=int(mask.sum()),
                bright_neutral_or_cool=int(cool.sum()),
                warm_gold=int(gold.sum()),
            )
        )
    for im in pics:
        im.close()
    return {"switches": measures, "crop": rect}


def make_plate(rows, stats_by_key, folder, ground_folder, dest, side_folder=None):
    cw, ch, heading, caption = 197, 117, 30, 26
    sheet = Image.new(
        "RGB", (6 * cw, heading + len(rows) * (ch + caption)), (39, 38, 35)
    )
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 15)
    for col in range(6):
        d.text(
            (col * cw + 5, 6),
            ("Equipped" if col < 3 else "Ground") + "   T" + str(1 + col % 3),
            font=font,
            fill="white",
        )
    for row, (slot, kind) in enumerate(rows):
        for floor, directory in enumerate((folder, ground_folder)):
            rec = stats_by_key[f"0/{slot}/{kind}/{floor}"]
            rect = rec["crop"]
            if rec.get("alternate_side"):
                directory = side_folder
            for i in range(3):
                with Image.open(
                    directory / Case(0, slot, kind, i + 1, floor).filename
                ) as im:
                    cut = im.convert("RGB").crop(rect)
                    ratio = min((cw - 4) / cut.width, (ch - 1) / cut.height)
                    cut = cut.resize(
                        (
                            max(1, round(cut.width * ratio)),
                            max(1, round(cut.height * ratio)),
                        ),
                        Image.Resampling.LANCZOS,
                    )
                x = (floor * 3 + i) * cw
                y = heading + row * (ch + caption)
                sheet.paste(
                    cut, (x + (cw - cut.width) // 2, y + (ch - cut.height) // 2)
                )
        d.text(
            (6, heading + row * (ch + caption) + ch + 2),
            SLOT_NAMES[slot] + "   " + NAMES[slot, kind],
            font=font,
            fill="white",
        )
    sheet.save(dest, quality=91)


def family_plate(summary, worn, heads, dest):
    # The same projected rectangle is used for all four shells on this body.
    cw, ch, gutter, header = 110, 105, 42, 26
    sheet = Image.new("RGB", (gutter + 7 * cw, header + 8 * (ch + 15)), (39, 38, 35))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 13)
    for fam, name in enumerate(
        ("Human", "Caelith", "Goblin", "Wolf", "Bear", "Puma", "Jaguar")
    ):
        draw.text((gutter + fam * cw + 3, 5), name, font=font, fill="white")
        for sex in range(2):
            form = 2 * fam + sex
            directory = worn if form == 0 else heads
            rectangles = [summary[f"{form}/2/{k}/0"]["crop"] for k in range(4)]
            box = tuple(
                (min if axis < 2 else max)(r[axis] for r in rectangles)
                for axis in range(4)
            )
            x0, y0, x1, y1 = box
            box = (x0, y0 - round((y1 - y0) * 0.22), x1, y1 + round((y1 - y0) * 0.1))
            for kind, label in enumerate(("Hat", "Light", "Med.", "Heavy")):
                y = header + (sex * 4 + kind) * (ch + 15)
                if fam == 0:
                    draw.text((2, y + ch // 2), label, font=font, fill="white")
                with Image.open(directory / Case(form, 2, kind, 3, 0).filename) as im:
                    head = im.convert("RGB").crop(box)
                    head.thumbnail((cw - 2, ch), Image.Resampling.LANCZOS)
                    sheet.paste(
                        head,
                        (
                            gutter + fam * cw + (cw - head.width) // 2,
                            y + (ch - head.height) // 2,
                        ),
                    )
                draw.text(
                    (gutter + fam * cw + 3, y + ch),
                    "F" if sex else "M",
                    font=font,
                    fill="#d6d5cb",
                )
    sheet.save(dest, quality=90)


def compare_worn_inputs(worn, final):
    def floor_only(name):
        n = name.lower()
        return (
            n.startswith("models/caelum/inventory/ground_tiers/")
            and n.endswith(".png")
            or n
            in {
                "caelum/data/ground_equipment_tiers.modeldef",
                "caelum/data/ground_equipment_tiers.gldefs",
                "caelum/data/ground_equipment_tiers.textures",
            }
        )

    with ZipFile(worn) as a, ZipFile(final) as b:
        removed_added = set(a.namelist()) ^ set(b.namelist())
        assert all(floor_only(n) for n in removed_added), removed_added
        differing = [
            n
            for n in sorted(set(a.namelist()) & set(b.namelist()))
            if (a.getinfo(n).CRC, a.getinfo(n).file_size)
            != (b.getinfo(n).CRC, b.getinfo(n).file_size)
        ]
        differing = sorted(differing + list(removed_added))
        assert all(floor_only(n) for n in differing), differing
    return dict(
        worn_sha256=sha(worn), ground_sha256=sha(final), changed_resources=differing
    )


def arcane_geometry(package):
    """Compare physical vertices of the first production frame, independent of model names, shader indices and textures."""
    results = {}
    with ZipFile(package) as archive:
        for kind in (18, 19, 23, 24, 25, 26):
            versions = []
            for tier in (1, 2, 3):
                mesh = f"models/caelum/players/gear/w{kind}_{tier}.md3"
                raw = archive.read(mesh)
                assert raw[:4] == b"IDP3"
                surface = struct.unpack_from("<i", raw, 100)[0]
                positions = set()
                for _ in range(struct.unpack_from("<i", raw, 84)[0]):
                    _, _, vertices, _, _, _, _, xyz, end = struct.unpack_from(
                        "<9i", raw, surface + 72
                    )
                    positions.update(
                        struct.unpack_from("<hhh", raw, surface + xyz + n * 8)
                        for n in range(vertices)
                    )
                    surface += end
                buffers = [struct.pack("<hhh", *point) for point in sorted(positions)]
                versions.append(
                    dict(
                        model=mesh,
                        positions=len(positions),
                        geometry_sha256=hashlib.sha256(b"".join(buffers)).hexdigest(),
                    )
                )
            assert len({v["geometry_sha256"] for v in versions}) == 3, (kind, versions)
            results[NAMES[0, kind]] = versions
    return results


def check():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("game", "worn", "ground", "heads", "legacy", "navigation", "out"):
        p.add_argument(arg, type=Path)
    p.add_argument(
        "--worn-game",
        type=Path,
        help="Earlier candidate whose sole differences are ground pickup materials or bindings.",
    )
    p.add_argument(
        "--worn-side",
        type=Path,
        help="Close views of seven handheld items taken on the final build from the palm side.",
    )
    p.add_argument(
        "--support",
        type=Path,
        help="Native campaign and pickup-retention checks from ground_support.py.",
    )
    p.add_argument(
        "--wardrobe",
        type=Path,
        help="Final fitting-room fixture used for floor views and alternate-side views.",
    )
    a = p.parse_args()
    side = json.loads((a.worn_side / "frames.json").read_bytes()) if a.worn_side else {}
    if side:
        assert set(side) == {
            str(c.serial)
            for c in jobs("worn")
            if c.slot == 0 and c.kind in (17, 18, 19, 23, 24, 25, 26)
        }
    a.out.mkdir(exist_ok=True, parents=True)
    summary = {}
    rows = list(BASE)
    for mode, path in (
        ("worn", a.worn),
        ("ground", a.ground),
        ("heads", a.heads),
        ("legacy", a.legacy),
    ):
        snapshots = json.loads((path / "frames.json").read_bytes())
        cases = jobs(mode)
        assert set(snapshots) == {str(c.serial) for c in cases}
        for c in cases:
            if c.tier > 1:
                continue
            different_view = mode == "worn" and str(c.serial) in side
            states = side if different_view else snapshots
            s = stats(
                a.worn_side if different_view else path, c.form, c.slot, c.kind, c.floor
            )
            if different_view:
                s["alternate_side"] = True
            key = f"{c.form}/{c.slot}/{c.kind}/{c.floor}"
            if mode == "legacy":
                key = "previous/" + key
            s["native_keys"] = [
                states[str(Case(c.form, c.slot, c.kind, t, c.floor).serial)][8:12]
                for t in (1, 2, 3)
            ]
            summary[key] = s
    collection = {
        "weapons-01-09.jpg": rows[0:9],
        "weapons-10-18.jpg": rows[9:18],
        "weapons-19-27.jpg": rows[18:27],
        "shields-and-helmets.jpg": rows[27:35],
        "armour.jpg": rows[35:],
    }
    for filename, subset in collection.items():
        make_plate(subset, summary, a.worn, a.ground, a.out / filename, a.worn_side)
    family_plate(summary, a.worn, a.heads, a.out / "helmets-on-bodies.jpg")
    failures = []
    minimum = {}
    for key, record in summary.items():
        counts = [m["changed"] for m in record["switches"]]
        if key.startswith("previous/"):
            _, _, slot, _, _ = key.split("/")
            # The old helmet finishes are a positive control for the regression on other slots.
            if (min(counts) > 0) != (slot == "2"):
                failures.append([key, counts])
            continue
        form, slot, kind, floor = map(int, key.split("/"))
        group = "ground" if floor else "bodies" if form else "worn"
        if min(counts) < minimum.get(group, [10**9])[0]:
            minimum[group] = [min(counts), key]
        if min(counts) < 8:
            failures.append([key, counts])
        silver = record["switches"][0]["bright_neutral_or_cool"]
        gold = record["switches"][1]["warm_gold"]
        if not silver or not gold:
            failures.append([key, "no changed silver/gold pixels", silver, gold])
        # Old single-tier utility weapons may have campaign tier 1 even while the fixture shows the other finish.
        keys = record["native_keys"]
        if floor:
            if len({tuple(r[1:3]) for r in keys}) != 3:
                failures.append([key, "identical floor registration", keys])
        elif len({r[0] for r in keys}) != 3:
            failures.append([key, "identical equipped key", keys])
    out = dict(
        issue=994,
        engine="GZDoom 4.14.2 / Vulkan",
        audio="disabled",
        game_sha256=sha(a.game),
        fitting_capture_count=282,
        arcane_geometry=arcane_geometry(a.game),
        extra_family_helmet_captures=156,
        baseline_captures=21,
        package_comparison=(
            compare_worn_inputs(a.worn_game, a.game) if a.worn_game else None
        ),
        navigation=json.loads((a.navigation / "navigation.json").read_bytes()),
        fitting_fixture_sha256=sha(a.wardrobe) if a.wardrobe else None,
        campaign_floor_checks=(
            [
                line
                for line in (a.support / "campaign/engine.log")
                .read_text(encoding="utf8", errors="replace")
                .splitlines()
                if line.startswith("FLOOR994_COMPLETE")
            ]
            if a.support
            else []
        ),
        support_after_shield=(
            json.loads((a.support / "support-ground-result.json").read_bytes())
            if a.support
            else None
        ),
        campaign_single_tiers=[
            list(map(int, line.split()[1:]))
            for line in (a.ground / "engine.log")
            .read_text(encoding="utf8", errors="replace")
            .splitlines()
            if line.startswith("SINGLE_CAMPAIGN ")
        ],
        camera=dict(
            ground="Initial camera/object rotation, regular viewing distance. Native HUD and the state stamp are outside the scored equipment area.",
            worn="Relative to the default angle, +30 degrees for long and ordinary weapons, -90 for the bell and six arcane implements (21 final retakes), -30 for shields, and zero for armour. Worn checks use inspection zoom.",
        ),
        minimum=minimum,
        failures=failures,
        method="The real fitting room selects one piece and hides its instructions. A rendered binary stamp matches the observer snapshot to each image. "
        "Each pair uses the same form, camera, frozen player pose and item; pixels are counted when at least one RGB channel differs by more than 12/255, excluding UI margins. "
        "The tier colours are sampled in changed pixels. The catalogue plates share a single crop across the three tiers of each piece and view.",
        contact_sheets={
            name: sha(a.out / name) for name in (*collection, "helmets-on-bodies.jpg")
        },
        samples=summary,
    )
    (a.out / "results.json").write_text(
        json.dumps(out, indent=2) + "\n", encoding="utf8"
    )
    if failures:
        raise ValueError(failures)
    print(minimum)


if __name__ == "__main__":
    check()
