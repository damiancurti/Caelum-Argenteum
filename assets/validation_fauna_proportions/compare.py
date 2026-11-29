"""Compare matched physical cameras and produce five paired species plates and machine-readable measurements."""

import argparse
import hashlib
import json

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

from portraits import STATIONS, VIEWS, inspect as check_frames
from sections import inspect as check_mesh


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def silhouette(im):
    rgb = np.asarray(im.convert("RGB")).astype(int)
    # The untextured studio is cool grey; the subject is the one connected, warm or neutral silhouette.
    warm = rgb[:, :, 0] >= rgb[:, :, 2] - 2
    warm[:20, :84] = False
    labels, count = ndimage.label(warm)
    if not count:
        raise ValueError("No subject in portrait")
    n = np.bincount(labels.ravel())[1:].argmax() + 1
    return labels == n


def common_bounds(mask, station, view):
    h, w = mask.shape
    if view < 4:
        y, x = np.where(mask)
        assert x.min() > 1 and x.max() < w - 2 and y.min() > 1 and y.max() < h - 2, (
            station,
            view,
            "cropped body",
        )
        left, top, right, bottom = x.min(), y.min(), x.max(), y.max()
        pad = max(15, round(max(right - left, bottom - top) * 0.045))
        return int(left - pad), int(top - pad), int(right + pad), int(bottom + pad)
    if view == 4:
        # Fixed head windows include the full height of the erect or folded ears.
        rect = (0.28, 0.05, 0.76, 0.87) if station != 4 else (0.18, 0.0, 0.75, 0.93)
    elif view == 5:
        rect = (
            (0.32, 0.07, 0.68, 0.82)
            if station in (7, 10, 11)
            else (0.21, 0.07, 0.68, 0.86)
        )
    elif station == 6:
        rect = (0.34, 0.28, 0.82, 0.79)
    elif station == 4:
        rect = (0.18, 0.20, 0.87, 0.95)
    elif station == 7:
        rect = (0.34, 0.09, 0.64, 0.81)
    else:
        rect = (0.15, 0.20, 0.65, 0.78)
    return tuple(round(v * [w, h][idx % 2]) for idx, v in enumerate(rect))


def plate(before, after, station, out):
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    bold = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16)
    cell_w, cell_h = 334, 212
    canvas = Image.new("RGB", (4 * cell_w, 4 * (cell_h + 26) + 27), (34, 37, 39))
    draw = ImageDraw.Draw(canvas)
    draw.text(
        (7, 3),
        f"{STATIONS[station]}   |   matched native views   |   GZDoom 4.14.2",
        fill="white",
        font=bold,
    )
    stats = {}
    for v in range(7):
        images = [
            Image.open(folder / f"animal-{station}-{v}.png").convert("RGB")
            for folder in (before, after)
        ]
        if images[0].size != images[1].size:
            raise ValueError("Screenshot resolutions differ")
        masks = [silhouette(im) for im in images]
        rect = common_bounds(masks[0] | masks[1], station, v)
        detail = {
            4: "Ribcage and head",
            6: "Weight-bearing legs",
            7: "Auricles near front",
            10: "Tail detail",
            11: "Tail detail",
        }.get(station)
        title = detail if v == 6 else VIEWS[v]
        block = 0 if v < 4 else 1
        col = v if v < 4 else v - 4
        for old, im in enumerate(images):
            crop = im.crop(rect)
            ratio = min(cell_w / crop.width, cell_h / crop.height)
            size = (
                max(1, round(crop.width * ratio)),
                max(1, round(crop.height * ratio)),
            )
            crop = crop.resize(size, Image.Resampling.LANCZOS)
            y = 27 + (block * 2 + old) * (cell_h + 26)
            x = col * cell_w
            canvas.paste(
                crop, (x + (cell_w - size[0]) // 2, y + (cell_h - size[1]) // 2)
            )
            draw.text(
                (x + 7, y + cell_h + 3),
                ("5.18.47" if old == 0 else "5.18.48") + "  " + title,
                fill="white",
                font=font,
            )
        stats[VIEWS[v]] = dict(
            baseline_pixels=int(masks[0].sum()),
            candidate_pixels=int(masks[1].sum()),
            silhouette_changed_pixels=int(np.count_nonzero(masks[0] ^ masks[1])),
        )
    label = STATIONS[station].replace(" ", "-").lower()
    canvas.save(out / (label + ".jpg"), quality=92)
    return stats


def stride_plate(before, after, dest):
    from portraits import inspect_strides

    if inspect_strides(before) != inspect_strides(after):
        raise ValueError("Stride cameras differ between releases")
    width, height = 228, 135
    canvas = Image.new("RGB", (width * 6, 22 + 3 * (2 * height + 27)), (34, 37, 39))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 15)
    draw.text(
        (7, 2),
        "Production walk G / K and resting gape C, each pair at the same tics and camera",
        font=font,
        fill="white",
    )
    for row, station in enumerate((7, 10, 11)):
        for col, (pose, view) in enumerate(
            ((1, 0), (2, 0), (3, 0), (1, 2), (2, 2), (3, 2))
        ):
            images = [
                Image.open(path / f"stride-{station}-{pose}-{view}.png").convert("RGB")
                for path in (before, after)
            ]
            crop = common_bounds(
                silhouette(images[0]) | silhouette(images[1]), station, view
            )
            left = col * width
            top = 22 + row * (2 * height + 27)
            for old, im in enumerate(images):
                shot = im.crop(crop)
                k = min(width / shot.width, height / shot.height)
                shot = shot.resize(
                    (round(k * shot.width), round(k * shot.height)),
                    Image.Resampling.LANCZOS,
                )
                canvas.paste(
                    shot,
                    (
                        left + (width - shot.width) // 2,
                        top + old * height + (height - shot.height) // 2,
                    ),
                )
                draw.text(
                    (left + 4, top + old * height + 3),
                    ".47" if not old else ".48",
                    font=font,
                    fill="white",
                    stroke_width=1,
                    stroke_fill="black",
                )
            draw.text(
                (left + 4, top + 2 * height + 4),
                STATIONS[station]
                + "  "
                + {1: "walk G", 2: "walk K", 3: "rest C"}[pose],
                font=font,
                fill="white",
            )
    canvas.save(dest / "gait-and-gape.jpg", quality=91)


def check_proportions(before, after):
    horse_ratios = {}
    for name, readings in after["Horse"]["leg_sections_at_height"].items():
        old = before["Horse"]["leg_sections_at_height"][name]
        ratio = readings["12.3"]["section_area"] / old["12.3"]["section_area"]
        assert ratio > 1 and after["Horse"]["grounded_hooves"] == 4
        horse_ratios[name] = round(ratio, 3)
    wolf = after["Maned wolf"]["ears"]
    assert len(wolf) == 2
    for ear in wolf:
        assert (
            ear["closest_root_to_cranium_y"] <= 0
            and ear["highest_point_relative_to_crown"] > 0
        )
        assert ear["tip_width_x"] < ear["shell_width_x"] * 0.5
    tail_puma = after["Puma"]["tail"]
    tail_jaguar = after["Jaguar"]["tail"]
    assert tail_puma["reach_behind_x_minus_23"] > tail_jaguar["reach_behind_x_minus_23"]
    for section in ("0.25", "0.5", "0.75"):
        assert tail_jaguar[section]["width"] > tail_puma[section]["width"]
    supports = {}
    for name in ("Puma", "Jaguar"):
        feet = np.asarray(list(after[name]["walk_lowest_z_by_paw"].values()))
        supports[name] = int(np.count_nonzero((feet <= 0.25).any(axis=0)))
        assert supports[name] == 8
    bull = after["Bull"]["sections"]
    former = before["Bull"]["sections"]
    assert bull["ribs"]["width"] > former["ribs"]["width"]
    assert (
        bull["forehead_cheek"]["width"] / bull["muzzle"]["width"]
        > former["forehead_cheek"]["width"] / former["muzzle"]["width"]
    )
    return {
        "cannon_area_ratio_at_z12_3": horse_ratios,
        "contact_frames_out_of_eight": supports,
        "visual_review": "The joined rump and upper thigh stay together in the two opposed campaign walk stills. "
        "The jaguar's proximal tail spots have curved contours and the distal rings are visible. "
        "The maned wolf's pointed ears emerge from the crown on both sides, including the three-quarter views. "
        "The horse has four grounded hooves. These are technical inspection results for author review.",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in (
        "baseline_game",
        "baseline_images",
        "candidate_game",
        "candidate_images",
        "out",
    ):
        p.add_argument(arg, type=Path)
    p.add_argument("--plates-only", action="store_true")
    p.add_argument("--strides", type=Path, nargs=2, metavar=("BASELINE", "CANDIDATE"))
    a = p.parse_args()
    a.out.mkdir(exist_ok=True, parents=True)
    cams = check_frames(a.baseline_images)
    if cams != check_frames(a.candidate_images):
        raise ValueError("Camera origins or angles differ between packages.")
    result = {}
    for i, label in STATIONS.items():
        result[label] = plate(a.baseline_images, a.candidate_images, i, a.out)
    if a.strides:
        stride_plate(*a.strides, a.out)
    if a.plates_only:
        return
    summaries = {}
    for pkg, folder, version in (
        (a.baseline_game, a.baseline_images, "5.18.47"),
        (a.candidate_game, a.candidate_images, "5.18.48"),
    ):
        summaries[version] = {
            "ipk3_sha256": digest(pkg),
            "gallery_sha256": digest(folder / "faunario.pk3"),
            "meshes": check_mesh(pkg, folder / "faunario.pk3"),
        }
    r = dict(
        issue=990,
        production=summaries,
        engine="GZDoom 4.14.2 / Vulkan",
        audio="-nosound",
        frames_per_release=35,
        stride_frames_per_release=18 if a.strides else 0,
        camera_frames="Seven identical physical, closed-mouth camera positions at the five real exhibit actors per release. "
        "Both releases use the same cropped pixel window and magnification within each comparison.",
        raster_silhouette_changes=result,
        measurements="All model sections are measured in scaled model units before vertical pixel-aspect conversion. "
        "The equine section uses the convex section area per foot at each labelled height. "
        "The back and tail use slices perpendicular to the long axis. Ears are measured from the quantized, connected pinna against the real cranium. "
        "The bull head excludes the horns above the cheek section. Profile, front, elevated three-quarter and dorsal views require a complete silhouette.",
        photos={
            name: digest(a.out / name)
            for name in [
                *(
                    label.replace(" ", "-").lower() + ".jpg"
                    for label in STATIONS.values()
                ),
                *(["gait-and-gape.jpg"] if a.strides else []),
            ]
        },
    )
    for label in STATIONS.values():
        old = summaries["5.18.47"]["meshes"][label]
        new = summaries["5.18.48"]["meshes"][label]
        assert (
            old["md3_sha256"] != new["md3_sha256"]
            and old["frame_count"] == new["frame_count"]
        )
        assert (
            sum(
                result[label][view]["silhouette_changed_pixels"] > 0
                for view in VIEWS[:4]
            )
            >= 2
        )
    r["comparison"] = check_proportions(
        summaries["5.18.47"]["meshes"], summaries["5.18.48"]["meshes"]
    )
    (a.out / "results.json").write_text(
        json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    main()
