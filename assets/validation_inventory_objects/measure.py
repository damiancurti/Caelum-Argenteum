"""Measure native Journal cells against the independently drawn reference textures."""
import argparse
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image


def read(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"))


def runs(mask):
    pixels = np.flatnonzero(mask)
    groups = np.split(pixels, np.flatnonzero(np.diff(pixels) > 1) + 1)
    return [(int(group[0]), int(group[-1] + 1)) for group in groups if len(group)]


def measure(out):
    cases = json.loads((out / "cases.json").read_bytes())
    log = (out / "engine.log").read_text("utf8", errors="replace")
    records = re.findall(
        r"ART1013 PASS i=(\d+) cls=(\w+) kind=(\d+) type=(\d+) tier=(\d+) slot=(-?\d+) row=(\d+)", log
    )
    previews = [int(i) for i in re.findall(r"ART1013 DETAIL PASS i=(\d+)", log)]
    expected_indices = list(range(len(cases)))
    assert [int(record[0]) for record in records] == expected_indices and previews == expected_indices

    marker = read(out / "ref-1.png")
    magenta = (marker[:, :, 0] > 245) & (marker[:, :, 1] < 10) & (marker[:, :, 2] > 245)
    magenta[:12] = False
    xs, ys = runs(magenta.any(axis=0)), runs(magenta.any(axis=1))
    assert len(xs) == 8 and len(ys) == 6, (xs, ys)
    refs = [read(out / f"ref-{page + 2}.png") for page in range((len(cases) + 47) // 48)]
    reference_background = np.array([7, 13, 21])
    results, samples, tier_crops = [], [], {}
    seen_classes = set()
    selected_classes = {
        "CaelumJavelinTierTwoAmmo", "CaelumPortableBookcaseStorage", "CaelumTarotDeck",
        "CaelumTarotHeatRock", "CaelumSilverKey", "CaelumBronzeCoin", "CaelumWardrobe",
        "CaelumBread", "CaelumLockItem", "CaelumSealedLetter",
    }
    for istr, cls, kind, typ, tier, slot, rowstr in records:
        i, row = int(istr), int(rowstr)
        page, cell = divmod(i, 48)
        img = read(out / f"item-{i:03}.png")
        xx, yy = xs[0][0], ys[row][0]
        x, y = xs[cell % 8][0], ys[cell // 8][0]
        width = min(xs[0][1] - xx, xs[cell % 8][1] - x)
        height = min(ys[row][1] - yy, ys[cell // 8][1] - y)
        reference = refs[page][y:y + height, x:x + width].astype("int16") - reference_background
        icon = img[yy:yy + height, xx:xx + width].astype("int16")
        matte = np.median(icon[[0, -1]].reshape(-1, 3), axis=0)
        visible = int((np.abs(icon - matte).max(axis=-1) > 8).sum())
        total = max(1, np.abs(icon - matte).sum() + np.abs(reference).sum())
        errors = []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                shifted = img[yy + dy:yy + dy + height, xx + dx:xx + dx + width].astype("int16")
                errors.append(float(np.abs(shifted - matte - reference).sum() / total))
        error = min(errors)
        assert visible > 0 and error < .12, (i, cls, visible, error)
        results.append(dict(case=i, actor=cls, kind=int(kind), type=int(typ), tier=int(tier),
                            pixels=visible, error=round(error, 5)))
        if cases[i]["mode"] == 5 and int(kind) < 3:
            tier_crops[(kind, typ, slot, int(tier))] = img[yy:ys[row][1], xx:xs[0][1]].astype("int16")
        if i % 25 == 0 or (cls in selected_classes and cls not in seen_classes):
            samples.append(Image.fromarray(img[yy-1:yy+height+1, xx-1:xx+334]))
        seen_classes.add(cls)

    plate = Image.new("RGB", (670, ((len(samples) + 1) // 2) * 50), (7, 13, 21))
    for i, sample in enumerate(samples):
        plate.paste(sample, (i % 2 * 335, i // 2 * 50))
    plate.save(out / "journal-examples.jpg", quality=93)
    differences = []
    for (kind, typ, slot, tier), thumbnail in tier_crops.items():
        if tier == 3:
            continue
        other = tier_crops[kind, typ, slot, tier + 1]
        h, w = min(thumbnail.shape[0], other.shape[0]), min(thumbnail.shape[1], other.shape[1])
        changed = (np.abs(thumbnail[:h, :w] - other[:h, :w]).max(axis=-1) > 3).sum()
        assert changed > 0, (kind, typ, slot, tier)
        differences.append(int(changed))
    if differences:
        equipment_types={(kind,typ,slot) for kind,typ,slot,tier in tier_crops}
        assert len(differences) == 2 * len(equipment_types)
    data = {
        "cases": len(cases), "enlarged_selection_paths": len(previews), "by_category": {},
        "criteria": "Each real row shows pixels and matches the registered texture at Journal scale.",
        "min_visible": min(record["pixels"] for record in results),
        "max_relative_error": max(record["error"] for record in results),
        "combat_equipment_adjacent_tier_pairs": len(differences),
        "min_adjacent_tier_changed_pixels": min(differences) if differences else None,
        "rows": results,
    }
    for record in results:
        kind = str(record["kind"])
        data["by_category"][kind] = data["by_category"].get(kind, 0) + 1
    (out / "row-evidence.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    print(json.dumps({key:value for key,value in data.items() if key != "rows"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    measure(parser.parse_args().directory)
