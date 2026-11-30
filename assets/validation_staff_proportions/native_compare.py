"""Measure stamped, native silhouette pairs and assemble same-scale details of the reference blade and three implements."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from native_view import TYPES, LABELS, BASE


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def silhouette(path, kind, tier, floor):
    def name(blank):
        return path / f"k{kind}-t{tier}-floor{floor}-blank{blank}.png"

    with Image.open(name(0)) as shot, Image.open(name(1)) as empty:
        rgb = np.asarray(shot.convert("RGB"), dtype=np.int16)
        bg = np.asarray(empty.convert("RGB"), dtype=np.int16)
    h, w = bg.shape[:2]
    mask = np.max(np.abs(rgb - bg), axis=2) > 12
    mask[:32] = False
    mask[:, : round(w * 0.23)] = False
    mask[:, round(w * 0.77) :] = False
    mask[-10:] = False
    y, x = np.where(mask)
    assert len(x) > 30, (kind, tier, floor, path)
    coords = np.column_stack((x, y))
    _, axis = np.linalg.eigh(np.cov(coords.T))
    v, u = ((coords - coords.mean(axis=0)) @ axis).T
    # The central third of the long axis avoids a scepter's finial and butt.
    edges = np.linspace(u.min(), u.max(), 25)
    bins = []
    for a, b in zip(edges[6:17], edges[7:18]):
        segment = v[(u >= a) & (u < b)]
        if len(segment) > 3:
            bins.append(np.ptp(segment))
    assert len(bins) > 4
    return dict(
        pixels=int(mask.sum()),
        bounds=[int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1],
        span_px=round(float(np.ptp(u)) + 1, 1),
        center_width_px=round(float(np.median(bins)) + 1, 1),
    )


def boxed(rects, pad, aspect):
    x0 = min(r[0] for r in rects)
    y0 = min(r[1] for r in rects)
    x1 = max(r[2] for r in rects)
    y1 = max(r[3] for r in rects)
    h = max(y1 - y0 + 2 * pad, (x1 - x0 + 2 * pad) / aspect)
    w = h * aspect
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2
    return tuple(round(t) for t in (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))


def sheet(output, cols, data, kind_names, grips=False):
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
    cw, ch, header, row_title = 223, 208, 35, 27
    dst = Image.new(
        "RGB", (len(cols) * cw, header + 4 * (ch + row_title)), (35, 34, 32)
    )
    d = ImageDraw.Draw(dst)
    for x, (title, mode, version, path) in enumerate(cols):
        d.text((x * cw + 6, 6), title, font=font, fill="white")
    for row, kind in enumerate(TYPES):
        d.text(
            (6, header + row * (ch + row_title)),
            kind_names[row],
            font=font,
            fill="#f8d79d",
        )
        for i, (_, mode, version, path) in enumerate(cols):
            floor = int(mode == "ground")
            records = [
                data[ver][mode][str(k)][0]["bounds"]
                for k in TYPES
                for ver in ("previous", "revised")
            ]
            rect = boxed(records, 9, cw / ch)
            if grips:
                # Use one crop per weapon/pair to reveal both hand and handle. A world reference remains in the scale plate.
                rect = boxed(
                    [
                        data[ver][mode][str(kind)][0]["bounds"]
                        for ver in ("previous", "revised")
                    ],
                    22,
                    cw / ch,
                )
            p = path / f"k{kind}-t1-floor{floor}-blank0.png"
            with Image.open(p) as im:
                drawing = (
                    im.convert("RGB")
                    .crop(rect)
                    .resize((cw - 2, ch - 2), Image.Resampling.LANCZOS)
                )
            dst.paste(drawing, (i * cw, header + row * (ch + row_title) + row_title))
    dst.save(output, quality=93)


def grip_sheet(dest, data, standing, action):
    cells = Image.new("RGB", (4 * 205, 2 * 223 + 35), (35, 34, 32))
    draw = ImageDraw.Draw(cells)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    for i, name in enumerate(
        ("Rest / bare hand", "Rest / equipped", "Reach / bare hand", "Reach / equipped")
    ):
        draw.text((i * 205 + 4, 6), name, font=font, fill="white")
    for row, kind in enumerate((3, 1)):
        for col in range(4):
            mode = "worn" if col < 2 else "action"
            folder = standing if col < 2 else action
            rect = boxed(
                [data["revised"][mode][str(k)][0]["bounds"] for k in (3, 1)],
                13,
                205 / 192,
            )
            with Image.open(folder / f"k{kind}-t1-floor0-blank{1-col%2}.png") as im:
                tile = (
                    im.convert("RGB")
                    .crop(rect)
                    .resize((203, 192), Image.Resampling.LANCZOS)
                )
            cells.paste(tile, (col * 205, 35 + row * 223))
        draw.text((5, 35 + row * 223 + 194), LABELS[row], font=font, fill="#f8d79d")
    cells.save(dest, quality=94)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in (
        "previous_game",
        "game",
        "fixture",
        "previous",
        "current",
        "previous_action",
        "action",
        "out",
    ):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    data = {}
    for ver, base, gesture in [
        ("previous", a.previous, a.previous_action),
        ("revised", a.current, a.action),
    ]:
        for folder, wanted in ((base, 48), (gesture, 24)):
            assert (
                len(json.loads((folder / "native.json").read_bytes())["observations"])
                == wanted
            )
        data[ver] = {}
        for mode, directory in [("worn", base), ("ground", base), ("action", gesture)]:
            data[ver][mode] = {
                str(k): [
                    silhouette(directory, k, t, int(mode == "ground"))
                    for t in (1, 2, 3)
                ]
                for k in TYPES
            }
    with ZipFile(a.fixture) as z:
        source = z.read("ZSCRIPT").decode("utf-8-sig")
        match = re.search(r"static const String pieces\[\]\s*=\s*\{([^}]*)\}", source)
        pieces = json.loads("[" + match.group(1) + "]")
        actual_labels = [pieces[BASE[0, k]] for k in TYPES]
        assert all(
            label.startswith(wanted) for label, wanted in zip(actual_labels, LABELS)
        ), actual_labels
    sheet(
        a.out / "native-scale.jpg",
        [
            ("Equipped 5.18.50", "worn", "previous", a.previous),
            ("Equipped 5.18.51", "worn", "revised", a.current),
            ("Ground 5.18.50", "ground", "previous", a.previous),
            ("Ground 5.18.51", "ground", "revised", a.current),
        ],
        data,
        LABELS,
    )
    sheet(
        a.out / "native-action.jpg",
        [
            ("At rest 5.18.51", "worn", "revised", a.current),
            ("Reach 5.18.50", "action", "previous", a.previous_action),
            ("Reach 5.18.51", "action", "revised", a.action),
        ],
        data,
        LABELS,
        True,
    )
    ratios = {
        m: round(
            data["revised"][m]["1"][0]["span_px"]
            / data["revised"][m]["3"][0]["span_px"],
            3,
        )
        for m in ("worn", "ground", "action")
    }
    assert all(
        data["revised"][m]["3"] == data["previous"][m]["3"] for m in ("worn", "action")
    ), "Unchanged held dagger diverged."
    target = dict(zip(TYPES, (33, 33, 153, 66)))
    floor_checks = {}
    for k, length in target.items():
        values = []
        for t in range(3):
            world = data["revised"]["ground"]
            proportion = world[str(k)][t]["span_px"] / world["3"][t]["span_px"]
            values.append(round(proportion, 4))
            assert abs(proportion / (length / 33) - 1) < 0.065, (k, t, proportion)
        floor_checks[str(k)] = values
    grip_sheet(a.out / "native-grip.jpg", data, a.current, a.action)
    result = dict(
        issue=997,
        baseline_sha256=digest(a.previous_game),
        game_sha256=digest(a.game),
        fixture_sha256=digest(a.fixture),
        engine="GZDoom 4.14.2 Vulkan -nosound",
        verified_frames=144,
        wand_to_dagger_projected_span=ratios,
        labels=actual_labels,
        world_span_relative_to_dagger=floor_checks,
        world_physical_targets=target,
        grip_review="The wand handle enters the right palm at rest; its ornament extends past the fingers in the Reach sample. Its projected held span is shorter than the reverse-facing exposed dagger because the palm covers part of the grip and the axes differ. The side-on, shared floor camera shows their equal physical lengths.",
        method="Visible/hidden renders keep the actor, camera and pose identical. Screen-space principal-axis span covers the full visible silhouette; central width is the median transverse extent across eleven strips. These projected measurements complement the physical dimensions from the source geometry. Action uses sample 7 from the native Reach bank.",
        snapshots=data,
        plates={
            n: digest(a.out / n)
            for n in ("native-scale.jpg", "native-action.jpg", "native-grip.jpg")
        },
    )
    (a.out / "native-results.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8"
    )
    print(ratios)


if __name__ == "__main__":
    main()
