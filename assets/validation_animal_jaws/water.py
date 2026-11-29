"""Photograph the naturally placed Iberá caiman in its own swimmable volume at both production rest poses."""

import argparse
import json
import re
import time
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from PIL import Image, ImageDraw, ImageFont
from native import ENGINE, HERE, crop_fraction, run_private, stamp


def run(game, out):
    out.mkdir(parents=True, exist_ok=True)
    with ZipFile(out / "probe.pk3", "w", ZIP_DEFLATED) as z:
        z.writestr("ZSCRIPT", (HERE / "water.zs").read_text(encoding="utf-8-sig"))
        z.writestr("MAPINFO", 'gameinfo {AddEventHandlers="CA988WaterObserver"}')
    commands = [
        "wait 45",
        "screenblocks 12",
        "crosshair 0",
        "r_drawplayersprites false",
        "fov 55",
        "con_notifytime 0",
    ]
    for p in range(2):
        for v in range(3):
            commands.extend(
                [
                    f"netevent ca988water {p} {v}",
                    "wait 12",
                    f"screenshot water-{p}-{v}.png",
                    "wait 5",
                ]
            )
    cfg = out / "run.cfg"
    cfg.write_text("; ".join(commands + ["quit"]), encoding="ascii")
    ini = out / "silent.ini"
    ini.write_text(
        "[GlobalSettings]\nsnd_mastervolume=0\nvid_preferbackend=1\nvid_fullscreen=false\ni_pauseinbackground=false\nvid_activeinbackground=true\n",
        encoding="ascii",
    )
    log = out / "engine.log"
    command = [
        str(ENGINE),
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
        "-rngseed",
        "988",
        "+logfile",
        str(log),
        "+map",
        "CAAT24",
        "+exec",
        str(cfg),
    ]
    if run_private(command, out, log, time.monotonic() + 80):
        raise RuntimeError(log.read_text(errors="replace")[-850:])
    return inspect(out)


def inspect(out):
    log = out / "engine.log"
    raw = log.read_text(errors="replace")
    assert "CA988_WATER_FAIL" not in raw and "Vulkan device" in raw
    rows = [
        list(map(float, line.split()[1:]))
        for line in raw.splitlines()
        if line.startswith("CA988_WATER ")
    ]
    assert len(rows) == 6
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    contact = Image.new("RGB", (960, 2 * 206 + 24), (33, 33, 30))
    d = ImageDraw.Draw(contact)
    for view, label in enumerate(
        ("Surface profile", "Submerged profile", "Shoreward overview")
    ):
        d.text((view * 320 + 4, 3), label, font=font, fill="white")
    for num, (pose, view, frame, waterlevel, x, y, z, surface, eye, depth) in enumerate(
        rows
    ):
        p, v = int(pose), int(view)
        assert (
            (p, v) == divmod(num, 3)
            and frame == p * 2
            and depth > 0
            and waterlevel > 0
            and (eye < surface) == (v == 1)
        )
        im = Image.open(out / f"water-{p}-{v}.png").convert("RGB")
        assert stamp(im) == 1 + p * 3 + v
        im = crop_fraction(im, 0.17, 0.20, 0.83, 0.86)
        im.thumbnail((320, 180), Image.Resampling.LANCZOS)
        contact.paste(im, (320 * v, 24 + 206 * p))
        d.text(
            (320 * v + 4, 24 + 206 * p + 178),
            ("Closed", "Open")[p],
            font=font,
            fill="white",
        )
    assert len({tuple(r[4:8]) for r in rows}) == 1
    contact.save(out / "caiman-water.jpg", quality=92)
    (out / "water.json").write_text(
        json.dumps(
            dict(
                map="CAAT24",
                actor="CaelumWildCaiman",
                native_rest_frames=[0, 2],
                origin_xyz=rows[0][4:7],
                native_water_level=rows[0][3],
                water_above_actor_origin=rows[0][-1],
                captures=len(rows),
                camera_height_relative_to_surface=[
                    round(r[8] - r[7], 2) for r in rows[:3]
                ],
            ),
            indent=2,
        )
        + "\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--inspect", action="store_true")
    a = p.parse_args()
    if a.inspect:
        inspect(a.out.resolve())
    else:
        run(a.game.resolve(), a.out.resolve())
