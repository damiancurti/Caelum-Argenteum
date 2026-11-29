"""Capture the five production animal sculptures on a silent neutral stage with fixed camera poses."""

import argparse
from io import BytesIO
from pathlib import Path
import json
import re
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_animal_jaws"))
from native import ENGINE, exhibit, run_private, stamp

STATIONS = {4: "Bull", 6: "Horse", 7: "Maned wolf", 10: "Puma", 11: "Jaguar"}
VIEWS = (
    "Profile",
    "Front",
    "Three-quarter from above",
    "Dorsal",
    "Head profile",
    "Head three-quarter",
    "Detail",
)
# The six head/body reference values precede a details camera (X, Z, distance, yaw, downward pitch).
# Coordinates are world units relative to the subject's origin. Both releases use the very same table.
REFERENCE = {
    4: ((0, 26, 98), (41, 33, 32), (-1, 30, 66, 280, 14)),
    6: ((0, 25, 92), (31, 43, 32), (-1, 13, 56, 287, 4)),
    7: ((0, 20, 80), (23, 37, 24), (19, 36, 24, 8, 23)),
    10: ((-7, 15, 74), (23, 25, 22), (-30, 15, 46, 243, 28)),
    11: ((-5, 17, 80), (23, 27, 24), (-28, 17, 46, 243, 28)),
}


def cameras(i):
    (x, z, d), (hx, hz, hd), extra = REFERENCE[i]
    return [
        (x, z, d, 270, 0),
        (x, z, d * 1.08, 0, 3),
        (x, z, d * 1.10, 234, 41),
        (x, z, d, 270, 79),
        (hx, hz, hd, 270, 0),
        (hx, hz, hd * 1.18, 327, 13),
        extra,
    ]


def script_code():
    table = []
    for i in range(12):
        for row in (cameras(i) if i in STATIONS else [[0] * 5] * 7):
            table.extend(row)
    declaration = (
        "static const double shots[]={" + ",".join(f"{v:.4f}" for v in table) + "};"
    )
    return (
        Path(__file__)
        .with_name("view.zs")
        .read_text(encoding="utf-8-sig")
        .replace("TABLE", declaration)
    )


def capture(game, dest, overlay=None, strides=False):
    dest.mkdir(parents=True, exist_ok=True)
    exhibit.OUT = dest
    exhibit.build(game)
    probe = dest / "studio.pk3"
    with ZipFile(probe, "w", ZIP_DEFLATED) as z:
        z.writestr("ZSCRIPT", script_code())
        z.writestr("MAPINFO", 'gameinfo {AddEventHandlers="AnatomyPortraitGuide"}')
        for tile in [
            "FLAPISO",
            "FLATECH",
            "FLAPARED",
            *(f"FAUNW{i}" for i in range(1, 13)),
        ]:
            tone = (134, 149, 157) if tile == "FLAPISO" else (191, 199, 202)
            buf = BytesIO()
            Image.new("RGB", (80, 80), tone).save(buf, "PNG")
            z.writestr(f"textures/{tile}.png", buf.getvalue())
    first = dest / "start.cfg"
    path = first
    commands = [
        "wait 45",
        "screenblocks 12",
        "crosshair 0",
        "r_drawplayersprites false",
        "fov 55",
        "con_notifytime 0",
    ]
    if strides:
        commands.append("gl_interpolate_model_frames false")
    for i in ((7, 10, 11) if strides else STATIONS):
        next_file = dest / f"station-{i}.cfg"
        path.write_text(
            "; ".join(commands + [f'exec "{next_file.as_posix()}"']), encoding="ascii"
        )
        path = next_file
        commands = [
            f"netevent fauna_ver {i}",
            "wait 3",
            "netevent fauna_giro 2",
            "wait 3",
            "netevent fauna_boca 0",
            "wait 3",
        ]
        for pose, view in (
            [(pose, v) for pose in range(1, 4) for v in (0, 2)]
            if strides
            else [(0, v) for v in range(len(VIEWS))]
        ):
            filename = (
                f"stride-{i}-{pose}-{view}.png" if strides else f"animal-{i}-{view}.png"
            )
            commands.extend(
                [
                    f"netevent anatomy_portrait {i} {view} {pose}",
                    "wait 8",
                    f"screenshot {filename}",
                    "wait 4",
                ]
            )
    path.write_text("; ".join(commands + ["quit"]), encoding="ascii")
    ini = dest / "test.ini"
    ini.write_text(
        "[GlobalSettings]\nsnd_mastervolume=0\nvid_preferbackend=1\nvid_fullscreen=false\n"
        "i_pauseinbackground=false\nvid_activeinbackground=true\n",
        encoding="ascii",
    )
    log = dest / "engine.log"
    cmd = [
        str(ENGINE),
        "-noautoload",
        "-nosound",
        "-iwad",
        str(game),
        "-file",
        *([str(overlay)] if overlay else []),
        str(dest / "faunario.pk3"),
        str(probe),
        "-config",
        str(ini),
        "-shotdir",
        str(dest),
        "-window",
        "-rngseed",
        "990",
        "+logfile",
        str(log),
        "+map",
        "FAUNARIO",
        "+exec",
        str(first),
    ]
    if run_private(cmd, dest, log, time.monotonic() + 150):
        raise RuntimeError(log.read_text(encoding="utf-8", errors="replace")[-1400:])
    return inspect_strides(dest) if strides else inspect(dest)


def inspect(dest):
    text = (dest / "engine.log").read_text(encoding="utf8", errors="replace")
    if (
        any(
            tag in text
            for tag in ("PORTRAIT_FAIL", "Script error", "VM execution aborted")
        )
        or "Vulkan device" not in text
    ):
        raise ValueError(text[-1200:])
    result = {}
    for line in text.splitlines():
        if not line.startswith("PORTRAIT "):
            continue
        _, i, v, tag, cls, frame, *coords = line.split()
        i, v, tag = int(i), int(v), int(tag)
        with Image.open(dest / f"animal-{i}-{v}.png") as im:
            assert stamp(im.convert("RGB")) == tag == 1 + i * 7 + v
        assert cls == f"FaunaReviewAnimal{i}" and int(frame) == 0 and len(coords) == 5
        result[f"{i}/{v}"] = list(map(float, coords))
    assert len(result) == len(STATIONS) * len(VIEWS), len(result)
    (dest / "cameras.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8"
    )
    return result


def inspect_strides(dest):
    text = (dest / "engine.log").read_text(encoding="utf8", errors="replace")
    if "PORTRAIT_FAIL" in text or "Vulkan device" not in text:
        raise ValueError(text[-1200:])
    result = {}
    for line in text.splitlines():
        if not line.startswith("STRIDE "):
            continue
        _, i, v, pose, tag, cls, frame, *coords = line.split()
        i, v, pose, tag, frame = map(int, (i, v, pose, tag, frame))
        assert (
            cls
            == {7: "CaelumWildManedWolf", 10: "CaelumWildPuma", 11: "CaelumWildJaguar"}[
                i
            ]
        )
        assert frame == {1: 6, 2: 10, 3: 2}[pose]
        with Image.open(dest / f"stride-{i}-{pose}-{v}.png") as im:
            assert (
                stamp(im.convert("RGB"))
                == tag
                == 130 + (i - 7) * 12 + (pose - 1) * 3 + v
            )
        result[f"{i}/{v}/{pose}"] = list(map(float, coords))
    assert len(result) == 18
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("package", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--overlay", type=Path, help="Preview an unshipped art draft")
    p.add_argument(
        "--strides",
        action="store_true",
        help="Photograph real wildlife classes on opposed walk frames and peak resting gape",
    )
    a = p.parse_args()
    print(
        f"{len(capture(a.package.resolve(),a.destination.resolve(),a.overlay and a.overlay.resolve(),a.strides))} verified frames"
    )
