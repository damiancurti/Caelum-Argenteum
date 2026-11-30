"""Capture the twelve real review models through their public selector and jaw commands in silent GZDoom."""

import argparse
import re
import sys
import time
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageDraw, ImageFont

from geometry import ROOT, SHOTS, exhibit

sys.path.insert(0, str(ROOT / "assets/validation_urban_door_visibility"))
from check_street_views import run_private

VIEW_NAMES = (
    "profile",
    "three-quarter",
    "front",
    "body-profile",
    "body-front",
    "body-above",
    "forefoot",
    "hindfoot",
)
HERE = Path(__file__).resolve().parent
ENGINE = Path("C:/Program Files (x86)/GZDoom/gzdoom.exe")


def jobs(identifier):
    for pose in (0, 1):
        yield from ((pose, n) for n in (0, 1))
        if identifier in (7, 8) and pose == 0:
            yield from (
                (pose, n)
                for n in ((2, 3, 4) if identifier == 7 else (2, 3, 4, 5, 6, 7))
            )


def filename(identifier, pose, view):
    return f's{identifier:02d}-{("closed", "open")[pose]}-{VIEW_NAMES[view]}.png'


def stamp(image):
    r, g, b = image.getpixel((3, 5))
    if r < 175 or b < 175 or g > 60:
        return -1
    return sum((image.getpixel((12 + 8 * bit, 5))[0] > 125) << bit for bit in range(8))


def capture(game, dest, subjects, overlay=None, gallery=None):
    dest.mkdir(parents=True, exist_ok=True)
    if gallery is None:
        exhibit.OUT = dest
        exhibit.build(game)
        gallery = dest / "faunario.pk3"
    code = (HERE / "view.zs").read_text(encoding="utf-8-sig")
    # Physical vertical landmarks include MD3's default pixel-aspect transform and the view origin.
    # Values are kept fixed within each species' paired captures.
    framing = list(zip(*[SHOTS[i] for i in range(1, 13)]))
    framing[1] = [z / 1.20 if i != 4 else z for i, z in enumerate(framing[1], 1)]
    framing[4] = [z / 1.20 if i != 4 else z for i, z in enumerate(framing[4], 1)]
    declarations = []
    for label, coords in zip(("hx", "hz", "hd", "bx", "bz", "bd"), framing):
        declarations.append(
            "static const double "
            + label
            + "[]={0,"
            + ",".join(f"{v:.4f}" for v in coords)
            + "};"
        )
    with ZipFile(dest / "observer.pk3", "w", ZIP_DEFLATED) as z:
        z.writestr("ZSCRIPT", code.replace("FRAMING_ARRAYS", "\n".join(declarations)))
        z.writestr("MAPINFO", 'gameinfo {AddEventHandlers="CA988Observer"}')

    def entry(path):
        return f'exec "{path.as_posix()}"'

    current = dest / "start.cfg"
    steps = [
        "wait 45",
        "screenblocks 12",
        "fov 55",
        "r_drawplayersprites false",
        "crosshair 0",
        "con_notifytime 0",
    ]
    for identifier in subjects:
        where = dest / f"s{identifier}.cfg"
        current.write_text("; ".join(steps + [entry(where)]), encoding="ascii")
        current = where
        steps = [
            f"netevent fauna_ver {identifier}",
            "wait 3",
            "netevent fauna_giro 2",
            "wait 3",
        ]
        for pose in (0, 1):
            steps.extend([f"netevent fauna_boca {pose}", "wait 3"])
            for _, view in (j for j in jobs(identifier) if j[0] == pose):
                steps.extend(
                    [
                        f"netevent ca988view {identifier} {pose} {view}",
                        "wait 8",
                        f"screenshot {filename(identifier,pose,view)}",
                        "wait 4",
                    ]
                )
        steps.extend(
            [
                "netevent fauna_boca 2",
                "wait 4",
                f"netevent ca988resume {identifier}",
                "wait 2",
            ]
        )
    current.write_text("; ".join(steps + ["quit"]), encoding="ascii")
    ini = dest / "silent.ini"
    ini.write_text(
        "[GlobalSettings]\nsnd_mastervolume=0\nsnd_musicvolume=0\nsnd_sfxvolume=0\n"
        "vid_preferbackend=1\nvid_fullscreen=false\ni_pauseinbackground=false\nvid_activeinbackground=true\n",
        encoding="ascii",
    )
    log = dest / "engine.log"
    cmd = [str(ENGINE), "-noautoload", "-nosound", "-iwad", str(game), "-file"]
    if overlay:
        cmd.append(str(overlay))
    cmd.extend(
        [
            str(gallery),
            str(dest / "observer.pk3"),
            "-config",
            str(ini),
            "-shotdir",
            str(dest),
            "-window",
            "-width",
            "960",
            "-height",
            "540",
            "+logfile",
            str(log),
            "+map",
            "FAUNARIO",
            "+exec",
            str(dest / "start.cfg"),
        ]
    )
    if run_private(cmd, dest, log, time.monotonic() + 200):
        raise RuntimeError(log.read_text(encoding="utf8", errors="replace")[-1600:])
    return inspect(dest, subjects)


def inspect(dest, subjects):
    log = (dest / "engine.log").read_text(encoding="utf8", errors="replace")
    assert (
        "CA988_FAIL" not in log and "Vulkan device" in log and "Script error" not in log
    ), log[-900:]
    events = {
        tuple(map(int, (s, p, v))): (cls, int(frame), int(tag))
        for s, p, v, cls, frame, tag in re.findall(
            r"CA988_VIEW (\d+) (\d+) (\d+) (\w+) (\d+) (\d+)", log
        )
    }
    for identifier in subjects:
        assert re.search(rf"CA988_RESUME {identifier} 1\b", log), identifier
        for pose, view in jobs(identifier):
            slot = 0 if not pose else (10 if identifier == 4 else 2)
            cls, frame, code = events[identifier, pose, view]
            path = dest / filename(identifier, pose, view)
            with Image.open(path) as raw:
                actual = stamp(raw.convert("RGB"))
            assert (cls, frame, actual, code) == (
                f"FaunaReviewAnimal{identifier}",
                slot,
                code,
                1 + ((identifier - 1) * 2 + pose) * 8 + view,
            ), (path, cls, frame, actual, code)
    return len(events)


def crop_fraction(im, left, top, right, bottom):
    w, h = im.size
    return im.crop((int(w * left), int(h * top), int(w * right), int(h * bottom)))


def sheets(dest, subjects):
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    for start in range(0, len(subjects), 6):
        batch = subjects[start : start + 6]
        sheet = Image.new("RGB", (1080, len(batch) * 168 + 29), (33, 33, 30))
        draw = ImageDraw.Draw(sheet)
        for j, label in enumerate(
            (
                "Profile closed",
                "Profile open",
                "Three-quarter closed",
                "Three-quarter open",
            )
        ):
            draw.text((j * 270 + 9, 4), label, font=font, fill="white")
        for row, identifier in enumerate(batch):
            for k, (pose, view) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
                frame = Image.open(dest / filename(identifier, pose, view)).convert(
                    "RGB"
                )
                crop = (
                    (0.08, 0.04, 0.92, 0.98)
                    if identifier in (4, 8)
                    else (0.20, 0.23, 0.78, 0.81)
                )
                frame = crop_fraction(frame, *crop)
                frame.thumbnail((270, 145), Image.Resampling.LANCZOS)
                sheet.paste(frame, (k * 270, 29 + row * 168))
            draw.text(
                (5, 29 + row * 168 + 144),
                exhibit.ANIMALS[identifier - 1][0],
                font=font,
                fill="white",
            )
        sheet.save(dest / f"jaws-{batch[0]:02d}-{batch[-1]:02d}.jpg", quality=92)
    if {7, 8} <= set(subjects):
        sheet = Image.new("RGB", (1152, 2 * 231 + 28), (33, 33, 30))
        draw = ImageDraw.Draw(sheet)
        for row, (identifier, views) in enumerate(
            ((7, (0, 2, 3, 4)), (8, (0, 3, 4, 5)))
        ):
            for col, view in enumerate(views):
                frame = Image.open(dest / filename(identifier, 0, view)).convert("RGB")
                frame = crop_fraction(frame, 0.21, 0.18, 0.79, 0.82)
                frame.thumbnail((288, 196), Image.Resampling.LANCZOS)
                sheet.paste(frame, (col * 288, row * 231 + 27))
                draw.text(
                    (col * 288 + 5, row * 231 + 199),
                    VIEW_NAMES[view],
                    font=font,
                    fill="white",
                )
            draw.text(
                (5, row * 231 + 3),
                exhibit.ANIMALS[identifier - 1][0],
                font=font,
                fill="white",
            )
        sheet.save(dest / "ears-and-limbs.jpg", quality=93)
        feet = Image.new("RGB", (960, 285), (33, 33, 30))
        labels = ImageDraw.Draw(feet)
        for n, view in enumerate((6, 7)):
            frame = Image.open(dest / filename(8, 0, view)).convert("RGB")
            frame = crop_fraction(frame, 0.30, 0.25, 0.76, 0.76)
            frame.thumbnail((480, 258), Image.Resampling.LANCZOS)
            feet.paste(frame, (n * 480, 0))
            labels.text((n * 480 + 7, 261), VIEW_NAMES[view], font=font, fill="white")
        feet.save(dest / "caiman-feet.jpg", quality=93)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--overlay", type=Path)
    parser.add_argument("--gallery", type=Path)
    parser.add_argument(
        "--only", nargs="+", type=int, choices=range(1, 13), default=list(range(1, 13))
    )
    parser.add_argument("--inspect", action="store_true")
    a = parser.parse_args()
    dest = a.dest.resolve()
    num = (
        inspect(dest, a.only)
        if a.inspect
        else capture(
            a.game.resolve(),
            dest,
            a.only,
            a.overlay and a.overlay.resolve(),
            a.gallery and a.gallery.resolve(),
        )
    )
    sheets(dest, a.only)
    print(
        f"{len(a.only)} subjects, {num} native stamped frames and {len(a.only)} returns to animation."
    )
