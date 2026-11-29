"""Render real folklore runtime classes and trace the active states and death replacements in Vulkan."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import time
import zipfile

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [
    str(ROOT / "assets/validation_v5_18_27"),
    str(ROOT / "assets/validation_urban_door_visibility"),
]
from exhibit import make_wad
from check_street_views import run_private

SUBJECTS = (
    "CaelumZupayColossus",
    "CaelumPortCommander",
    "CaelumSummonedZupay",
    "CaelumHuntGuardian",
    "CaelumMandinga",
    "CaelumRamTrialOperator",
    "CaelumGiantRat",
)
POSES = (
    "rest",
    "walk",
    "wind-up",
    "clench",
    "recover",
    "cast / hurt",
    "fall-start",
    "fall-middle",
    "fall-late",
)
TARGET = "caelum/data/folklore_variant_frames.modeldef"


JOBS = [
    (i, j)
    for i in range(len(SUBJECTS))
    for j in range(len(POSES))
    if i < 4 or j not in (3, 4)
]


def room():
    lines = ['namespace="ZDoom";']
    for x, y in [(-512, -512), (-512, 512), (512, 512), (512, -512)]:
        lines.append(f"vertex {{ x={x}; y={y}; }}")
    for i in range(4):
        lines += [
            f"linedef {{v1={i};v2={(i + 1) % 4};sidefront={i};blocking=true;}}",
            'sidedef {sector=0;texturemiddle="CMWD01";}',
        ]
    lines += [
        'sector {heightfloor=0;heightceiling=640;texturefloor="CMGR02";textureceiling="CMWD01";lightlevel=240;}',
        "thing {type=1;x=-300;y=-300;skill1=true;skill2=true;skill3=true;skill4=true;skill5=true;single=true;}",
    ]
    return make_wad("\n".join(lines))


def run(game, out, marker, baseline, packed, cycle):
    out.mkdir(exist_ok=True, parents=True)
    buf = BytesIO()
    Image.new("RGB", (4, 4), (255, 0, 240)).save(buf, format="PNG")
    with (
        zipfile.ZipFile(game) as ipk,
        zipfile.ZipFile(
            out / "probe.pk3", "w", compression=zipfile.ZIP_DEFLATED
        ) as probe,
    ):
        if (
            packed
            and not baseline
            and ipk.read(TARGET).replace(b"\r\n", b"\n")
            != (ROOT / "src" / TARGET).read_bytes().replace(b"\r\n", b"\n")
        ):
            raise ValueError("Packed aliases differ from source")
        if not packed and not baseline:
            probe.writestr("MODELDEF", f'#include "{TARGET}"\n')
            probe.write(ROOT / "src" / TARGET, TARGET)
        if marker:
            for name in ipk.namelist():
                if name.lower().startswith("models/") and name.lower().endswith(".png"):
                    probe.writestr(name, buf.getvalue())
        probe.write(HERE / "variants.zs", "ZSCRIPT")
        probe.writestr("maps/FV980.wad", room())
        probe.writestr(
            "MAPINFO",
            'gameinfo {AddEventHandlers="CA980VariantProbe"}\nmap FV980 "Folklore states" {levelnum=227 nointermission}',
        )
    jobs = JOBS
    cfg = out / "poses.cfg"
    cfg.write_text(
        "; ".join(
            [
                "wait 50",
                "screenblocks 12",
                "fov 60",
                "crosshair 0",
                "con_notifytime 0",
                "notarget",
                'exec "' + (out / "subject-0.cfg").as_posix() + '"',
            ]
        ),
        encoding="ascii",
    )
    if cycle:
        cfg.write_text(
            "; ".join(
                ["wait 50", "notarget"]
                + [
                    cmd
                    for i in range(4)
                    for cmd in (f"netevent ca980cycle {i}", "wait 95")
                ]
                + ["quit"]
            ),
            encoding="ascii",
        )
    for i in range(len(SUBJECTS)):
        cmds = []
        for actor, j in jobs:
            if actor == i:
                cmds += [
                    f"netevent ca980pose {i} {j}",
                    "wait 5",
                    "netevent ca980trace",
                    f"screenshot s{i}-{j}.png",
                    "wait 4",
                ]
        cmds.append(
            'exec "' + (out / f"subject-{i + 1}.cfg").as_posix() + '"'
            if i + 1 < len(SUBJECTS)
            else "quit"
        )
        (out / f"subject-{i}.cfg").write_text("; ".join(cmds), encoding="ascii")
    ini = out / "test.ini"
    ini.write_text(
        "[GlobalSettings]\nsnd_mastervolume=0\nvid_preferbackend=1\nvid_fullscreen=false\ni_pauseinbackground=false\nvid_activeinbackground=true\n",
        encoding="ascii",
    )
    log = out / "engine.log"
    args = [
        r"C:/Program Files (x86)/GZDoom/gzdoom.exe",
        "-noautoload",
        "-nosound",
        "-iwad",
        str(game),
        "-file",
        str(out / "probe.pk3"),
        "-config",
        str(ini),
        "-shotdir",
        str(out),
        "-window",
        "-width",
        "960",
        "-height",
        "540",
        "+logfile",
        str(log),
        "+map",
        "FV980",
        "+exec",
        str(cfg),
    ]
    if run_private(args, out, log, time.monotonic() + 180):
        raise RuntimeError(log.read_text(encoding="utf8", errors="replace")[-1500:])
    inspect(out, marker, baseline, cycle)


def inspect(out, marker, baseline, cycle):
    log = out / "engine.log"
    jobs = JOBS
    if cycle:
        rows = re.findall(
            r"CA980_CYCLE (\d+) (\d+)", log.read_text(encoding="utf8", errors="replace")
        )
        result = {
            SUBJECTS[i]: [int(f) for s, f in rows if int(s) == i] for i in range(4)
        }
        for actor, sequence in result.items():
            if sequence[:25] != list(range(25)) or sequence[25:] != list(
                range(len(sequence) - 25)
            ):
                raise ValueError((actor, sequence))
        (out / "cycles.json").write_text(json.dumps(result, indent=2), encoding="utf8")
        return
    traces = re.findall(
        r"CA980_FRAME (\d+) (\d+) (\w+) (\d+) (\d+) (\d+) (\d+)",
        log.read_text(encoding="utf8", errors="replace"),
    )
    if len(traces) != len(jobs):
        raise ValueError(f"Expected {len(jobs)} marked frames, got {len(traces)}")
    cells = Image.new("RGB", (150 + 9 * 164, 25 + len(SUBJECTS) * 157), (17, 18, 22))
    draw = ImageDraw.Draw(cells)
    for j, label in enumerate(POSES):
        draw.text((165 + j * 164, 5), label, fill="white")
    for i, label in enumerate(SUBJECTS):
        draw.text((4, 96 + i * 157), label.removeprefix("Caelum"), fill="white")
    result = []
    for (i, j), row in zip(jobs, traces):
        assert tuple(map(int, row[:2])) == (i, j)
        assert row[2] == (
            "CaelumSummonDeathImage" if i in (2, 3) and j >= 6 else SUBJECTS[i]
        )
        if i < 4 and j in (2, 3, 4):
            assert row[5] == "1", (
                SUBJECTS[i],
                POSES[j],
                "live slam frame missing",
                row,
            )
        frame = Image.open(out / f"s{i}-{j}.png").convert("RGB")
        w, h = frame.size
        roi = np.asarray(
            frame.crop((w * 3 // 10, h // 5, w * 7 // 10, h * 19 // 20))
        ).astype("int16")
        r, g, b = roi.transpose(2, 0, 1)
        pixels = int(((r > 80) & (r > g * 2) & (b > g * 2) & (abs(r - b) < 65)).sum())
        if marker and not baseline and pixels < 40:
            raise ValueError((SUBJECTS[i], POSES[j], "model marker absent", pixels))
        result.append(
            dict(
                subject=SUBJECTS[i],
                pose=POSES[j],
                actor=row[2],
                sprite_id=int(row[3]),
                frame=int(row[4]),
                marker_pixels=pixels,
            )
        )
        frame = frame.crop((w * 0.35, h * 0.25, w * 0.66, h * 0.80))
        frame.thumbnail((164, 155))
        x, y = 150 + j * 164, 25 + i * 157
        cells.paste(frame, (x + (164 - frame.width) // 2, y))
    cells.save(out / "sheet.jpg", quality=90)
    (out / "frames.json").write_text(json.dumps(result, indent=2), encoding="utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("out", type=Path)
    for arg in ("marker", "baseline", "packed", "cycle", "existing"):
        p.add_argument("--" + arg, action="store_true")
    a = p.parse_args()
    if a.existing:
        inspect(a.out.resolve(), a.marker, a.baseline, a.cycle)
    else:
        run(a.game.resolve(), a.out.resolve(), a.marker, a.baseline, a.packed, a.cycle)
