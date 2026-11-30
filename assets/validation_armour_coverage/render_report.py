"""Evaluate isolated native worn layers and mixed sets across families, poses and both releases; generate matched native plates."""

import argparse
from functools import lru_cache
import hashlib
import json
import re
from pathlib import Path
import sys
from zipfile import ZipFile
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
from native import Case, jobs
from tiers import Case as Finish

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "validation_equipment_tiers")
)
from compare import make_plate, stats, sha

KINDS = ("Magic", "Light", "Medium", "Heavy")
PARTS = ("Torso", "Hands", "Feet", "Outfit")
POSES = ("Standing", "Seated", "Reaching")
FAMILIES = ("Human", "Caelith", "Goblin", "Wolf", "Bear", "Puma", "Jaguar")


def roster(directories, mixed=False):
    paths = {}
    for directory in directories:
        rows = json.loads((directory / "frames.json").read_bytes())
        for serial, row in rows.items():
            f, g, k, p = row[:4]
            c = Case(f, g, k, p, mixed)
            assert (
                c.serial == int(serial) and c not in paths and row[5] == int(p == 2)
            ), row
            paths[c] = directory / c.filename
    return paths


@lru_cache(maxsize=90)
def load(path):
    # Native renderer pixels from the central area; the game HUD and binary stamp stay in the discarded UI margins.
    with Image.open(path) as im:
        w, h = im.size
        assert (w, h) == (1520, 825)
        return im.convert("RGB").crop((365, 23, 1165, 815))


def mask(subject, neutral):
    diff = ImageChops.difference(load(subject), load(neutral))
    return np.asarray(diff).max(axis=2) > 14


def footprint(pixels):
    y, x = np.where(pixels)
    assert len(x) > 60
    return dict(
        area=int(len(x)),
        bounds=(
            int(x.min() + 365),
            int(y.min() + 23),
            int(x.max() + 366),
            int(y.max() + 24),
        ),
    )


def measure(sets, mixed):
    results = {}
    minimum = 1.0
    smallest = None
    weak = []
    edge = []
    for f in sorted({c.form for c in sets}):
        for pose in range(3):
            blank = sets[Case(f, 4, 0, pose)]
            masks = {}
            for kind in range(4):
                for group in range(4):
                    c = Case(f, group, kind, pose)
                    masks[group, kind] = mask(sets[c], blank)
                    rec = footprint(masks[group, kind])
                    results[f, pose, group, kind] = rec
                    x, y, r, b = rec["bounds"]
                    if x == 365 or r == 1165 or y == 23 or b == 815:
                        edge.append([f, pose, group, kind, rec["bounds"]])
            for kind in range(4):
                for mix in (False, True):
                    if mix and not mixed:
                        continue
                    c = Case(f, 3, kind, pose, mix)
                    a = mask(mixed[c], blank) if mix else masks[3, kind]
                    others = [
                        masks[g, (kind + g) % 4 if mix else kind] for g in range(3)
                    ]
                    u = np.logical_or.reduce(others)
                    score = float(np.count_nonzero(u & a) / np.count_nonzero(u | a))
                    if score < minimum:
                        minimum = score
                        smallest = [f, pose, kind, mix]
                    if score < 0.76:
                        weak.append([f, pose, kind, mix, round(score, 4)])
    return results, dict(
        minimum=round(minimum, 4), at=smallest, weak=weak, viewport_edges=edge
    )


def bounds(rects, aspect, extra=0.10, minimum=65):
    x = min(r[0] for r in rects)
    y = min(r[1] for r in rects)
    r = max(r[2] for r in rects)
    b = max(r[3] for r in rects)
    height = max(minimum, b - y, (r - x) / aspect) * (1 + 2 * extra)
    width = height * aspect
    cx = (x + r) / 2
    cy = (y + b) / 2
    return tuple(
        round(v)
        for v in (cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2)
    )


def plate(out, rows, columns, content, cell=(170, 146), legend=125):
    cw, ch = cell
    header = 35
    im = Image.new(
        "RGB", (legend + cw * len(columns), header + ch * len(rows)), (38, 36, 34)
    )
    draw = ImageDraw.Draw(im)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 15)
    for j, label in enumerate(columns):
        draw.text((legend + j * cw + 5, 6), label, font=font, fill="white")
    for i, name in enumerate(rows):
        draw.multiline_text(
            (5, header + i * ch + ch // 2 - 20),
            name,
            font=font,
            fill="#f6d7a5",
            spacing=2,
        )
        for j in range(len(columns)):
            path, rect = content(i, j, cw / ch)
            with Image.open(path) as source:
                tile = (
                    source.convert("RGB")
                    .crop(rect)
                    .resize((cw - 2, ch - 2), Image.Resampling.LANCZOS)
                )
            im.paste(tile, (legend + j * cw, header + i * ch))
    im.save(out, quality=91)


def charts(out, prev, current, active_mixed, recs, prev_recs):
    parts = [(g, k) for g in range(3) for k in range(4)]

    def comparison(i, j, aspect):
        group, kind = parts[i]
        form = 1
        pose = j // 2
        directory = current if j % 2 else prev
        rects = [
            records[form, pose, group, k]["bounds"]
            for records in (recs, prev_recs)
            for k in range(4)
        ]
        return directory[Case(form, group, kind, pose)], bounds(rects, aspect)

    plate(
        out / "native-pieces.jpg",
        [PARTS[g] + "\n" + KINDS[k] for g, k in parts],
        [t + " " + v for t in POSES for v in ("before", "revised")],
        comparison,
        (146, 115),
        75,
    )

    def families(i, j, aspect):
        f = 2 * j + (i % 2)
        pose = i // 2
        kind = 2 if i % 2 == 0 else 3
        rects = [recs[f, pose, g, kind]["bounds"] for g in (0, 1, 2)]
        return current[Case(f, 3, kind, pose)], bounds(rects, aspect, 0.12)

    plate(
        out / "native-families.jpg",
        [
            POSES[i // 2] + "\n" + ("M / medium" if i % 2 == 0 else "F / heavy")
            for i in range(6)
        ],
        FAMILIES,
        families,
        (118, 145),
        99,
    )

    def mixed(i, j, aspect):
        f = 1 if i < 4 else 8
        k = i % 4
        pose = j
        rects = [recs[f, pose, g, (k + g) % 4]["bounds"] for g in range(3)]
        return active_mixed[Case(f, 3, k, pose, True)], bounds(rects, aspect, 0.11)

    plate(
        out / "native-mixed.jpg",
        [
            ("Human F" if i < 4 else "Bear M")
            + "\n"
            + "/".join(KINDS[(i + g) % 4] for g in range(3))
            for i in range(8)
        ],
        POSES,
        mixed,
        (200, 148),
        168,
    )


# Inspection coordinates on the unarmoured human female, measured independently from the native front, side and Reach photos.
JOINTS = {
    "shoulder": ((712, 395), (735, 366), (797, 388)),
    "elbow": ((699, 447), (751, 393), (848, 407)),
    "forearm": ((693, 472), (769, 400), (872, 422)),
    "wrist": ((688, 503), (785, 406), (901, 435)),
    "hand": ((686, 523), (800, 409), (918, 441)),
    "thigh": ((727, 551), (766, 458), (733, 549)),
    "knee": ((729, 604), (820, 478), (736, 616)),
    "ankle": ((728, 703), (825, 583), (733, 704)),
    "foot": ((720, 737), (845, 612), (739, 746)),
}


def joint_review(paths, dest):
    portions = {}
    relevant = (
        ("shoulder", "elbow", "forearm", "thigh", "knee"),
        ("hand", "wrist", "forearm", "elbow"),
        ("foot", "ankle", "knee"),
    )
    for group, joints in enumerate(relevant):
        for point in joints:
            values = []
            for pose, (x, y) in enumerate(JOINTS[point]):
                blank = paths[Case(1, 4, 0, pose)]
                col = []
                for k in range(4):
                    m = mask(paths[Case(1, group, k, pose)], blank)
                    local = m[y - 23 - 7 : y - 23 + 8, x - 365 - 7 : x - 365 + 8]
                    col.append(round(float(local.mean()), 3))
                values.append(col)
            portions[PARTS[group] + " / " + point] = values
    rows = [
        (0, "forearm", 0),
        (0, "thigh", 0),
        (0, "shoulder", 0),
        (0, "elbow", 2),
        (0, "knee", 1),
        (1, "hand", 2),
        (1, "wrist", 1),
        (1, "elbow", 0),
        (2, "foot", 0),
        (2, "ankle", 1),
        (2, "knee", 0),
    ]

    def detail(i, k, aspect):
        g, j, pose = rows[i]
        x, y = JOINTS[j][pose]
        return paths[Case(1, g, k, pose)], bounds(
            [(x - 17, y - 17, x + 17, y + 17)], aspect, 0.58
        )

    plate(
        dest,
        [PARTS[g] + " / " + j + "\n" + POSES[p] for g, j, p in rows],
        KINDS,
        detail,
        (124, 87),
        128,
    )
    return dict(
        subject="Unarmoured human female reference",
        radius_pixels=7,
        values_by_pose_and_armour_type=portions,
        method="Fraction of a fixed 15 by 15 native-render window differing from the bare body at the same joint and pose. Camera occlusion, shading and coverage all affect these fractions. The corresponding piece and pose plates show the geometry around each area.",
    )


def package_equivalence(rendered, delivery):
    with ZipFile(rendered) as original, ZipFile(delivery) as final:
        assert set(original.namelist()) == set(final.namelist())
        changed = []
        for name in original.namelist():
            a, b = original.getinfo(name), final.getinfo(name)
            if (a.CRC, a.file_size) != (b.CRC, b.file_size):
                assert name.lower().endswith(".modeldef") and name.lower().startswith(
                    "caelum/data/"
                ), name
                assert original.read(name).replace(b"\r\n", b"\n") == final.read(
                    name
                ).replace(b"\r\n", b"\n"), name
                changed.append(name)
        return dict(
            rendered_body_sha256=sha(rendered),
            members=len(final.namelist()),
            identical_crc_and_length=len(final.namelist()) - len(changed),
            line_ending_only=sorted(changed),
        )


def motion_review(directories, dest):
    subjects = {}
    metrics = {}
    for directory in directories:
        record = json.loads((directory / "motion.json").read_bytes())
        assert record["observations"] == len(record["successive_changed_pixels"]) * 9
        for form, scores in record["successive_changed_pixels"].items():
            assert form not in subjects
            subjects[form] = directory
            metrics[form] = scores
    assert set(subjects) == {str(f) for f in range(14)}
    reference = [1, 8]

    def cell(i, j, aspect):
        form = reference[i]
        folder = subjects[str(form)]
        path = folder / f"f{form}-beat{j+1}.png"
        return path, bounds([(641, 261, 967, 770)], aspect, 0.04)

    plate(
        dest,
        ["Human F", "Bear M"],
        ["Run " + str(i + 1) for i in range(4)]
        + ["Reach " + str(i + 1) for i in range(5)],
        cell,
        (109, 151),
        69,
    )
    return dict(
        frames=126,
        minimum_adjacent_change=min(min(v) for v in metrics.values()),
        per_form=metrics,
    )


def seated_review(previous, current, dest):
    def cell(i, j, aspect):
        group, kind = ((4, 0), (0, 0), (0, 2))[j]
        return (current if i else previous)[Case(1, group, kind, 1)], (
            689,
            304,
            924,
            512,
        )

    plate(
        dest,
        ["5.18.50", "5.18.52"],
        ["Unarmoured", "Magic torso", "Medium torso"],
        cell,
        (232, 200),
        76,
    )


def fixture_hashes(directories):
    paths = set()
    for folder in directories:
        text = (folder / "engine.log").read_text(encoding="utf8", errors="replace")
        match = re.search(r"^adding (.+/wardrobe\.pk3),", text, re.MULTILINE)
        assert match, folder
        paths.add(Path(match.group(1)))
    return sorted({sha(p) for p in paths})


def packet(args):
    previous = roster(args.previous)
    current = roster(args.current)
    mixed = roster([args.mixed], True)
    assert len(previous) == len(current) == 714 and len(mixed) == 168
    rec0, ctl0 = measure(previous, {})
    rec, ctl = measure(current, mixed)
    args.out.mkdir(parents=True, exist_ok=True)
    landmarks = joint_review(current, args.out / "native-joints.jpg")
    charts(args.out, previous, current, mixed, rec, rec0)
    gait = motion_review(args.motion, args.out / "native-motion.jpg")
    seated_review(previous, current, args.out / "native-seat.jpg")
    tierstats = {}
    finishfail = []
    for slot in range(3, 6):
        for kind in range(4):
            for floor, base in enumerate((args.worn, args.ground)):
                q = stats(base, 0, slot, kind, floor)
                tierstats[f"0/{slot}/{kind}/{floor}"] = q
                a, b = q["switches"]
                if min(a["bright_neutral_or_cool"], b["warm_gold"]) < 1:
                    finishfail.append([slot, kind, floor, q["switches"]])
    make_plate(
        [(g, k) for g in range(3, 6) for k in range(4)],
        tierstats,
        args.worn,
        args.ground,
        args.out / "native-tiers.jpg",
    )
    proportions = {}
    for g in range(3):
        for k in range(4):
            ratios = np.array(
                [
                    rec[f, p, g, k]["area"] / rec0[f, p, g, k]["area"]
                    for f in range(14)
                    for p in range(3)
                ]
            )
            proportions[PARTS[g] + " " + KINDS[k]] = [
                round(float(v), 3) for v in np.percentile(ratios, [0, 50, 100])
            ]
    summary = dict(
        baseline_sha256=sha(args.previous_game),
        shipping_equivalence=(
            package_equivalence(args.body_game, args.game) if args.body_game else None
        ),
        game_sha256=sha(args.game),
        floor_fixture_sha256=sha(args.fixture),
        all_body_session_fixture_sha256=fixture_hashes(args.current + [args.mixed]),
        motion_session_fixture_sha256=fixture_hashes(args.motion),
        floor_framing=json.loads((args.framing / "framing.json").read_bytes()),
        motion=gait,
        engine="GZDoom 4.14.2 Vulkan, -nosound",
        previous_views=714,
        release_views=714,
        mixed_views=168,
        tier_views=72,
        poses=[
            "standing frame 0",
            "seated frame 16",
            "native Reach action bank, sample 7",
        ],
        families=list(FAMILIES),
        sexes=["male", "female"],
        native_footprint_to_previous_min_median_max=proportions,
        method="Differences from the same bare body use a 14/255 channel threshold. The intersection over union checks whether the visual footprint of one outfit matches the union of its three isolated parts. All captures assert the compiled player profile, actual worn slot keys and animation bank; a render stamp identifies every frame. Projected areas include occlusion and material coverage and complement the separate rig/mesh measurements.",
        joint_samples=landmarks,
        viewport_and_composition=ctl,
        previous_composition=ctl0,
        finishes=tierstats,
        finish_failures=finishfail,
        plates={
            n: sha(args.out / n)
            for n in (
                "native-pieces.jpg",
                "native-families.jpg",
                "native-mixed.jpg",
                "native-joints.jpg",
                "native-motion.jpg",
                "native-seat.jpg",
                "native-tiers.jpg",
            )
        },
    )
    (args.out / "native-results.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf8"
    )
    assert not ctl["weak"] and not finishfail, (ctl["weak"], finishfail)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("previous_game", "game", "out", "mixed", "worn", "ground"):
        parser.add_argument(name, type=Path)
    for name in ("previous", "current"):
        parser.add_argument("--" + name, nargs="+", type=Path, required=True)
    parser.add_argument(
        "--body-game",
        type=Path,
        help="Original package used for the full wardrobe pass. Only MODELDEF line endings may differ from the delivery.",
    )
    parser.add_argument("--motion", nargs="+", type=Path, required=True)
    parser.add_argument("--framing", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    print(packet(parser.parse_args())["viewport_and_composition"])
