"""Compare all 32 status and breath frames against the original native atlas bindings."""

import argparse
import json
from pathlib import Path
import re
import shutil
import sys
import time
import zipfile

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [
    str(HERE.parent / "validation_siege_capacity"),
    str(HERE.parent / "validation_v5_12_5"),
]
from prepare import native, CONFIG
import run_card_probe as room


def build(reference, out, overlay):
    folder = Path("graphics/caelum/vfx")
    bindings = [folder / "elemental.textures", folder / "breath.textures"]
    with zipfile.ZipFile(reference) as z:
        names = {p.lower(): p for p in z.namelist()}
        lines = [
            s
            for p in bindings
            for s in z.read(names[p.as_posix()]).decode().splitlines()
            if "vfx/statuses.png" in s or "vfx/projectiles.png" in s
        ]
    if len(lines) != 32:
        raise ValueError("Pass the original atlas package as the reference")
    sprites = [re.search(r'Sprite "(\w+)"', s)[1] for s in lines]
    aliases = [f"Q8{i // 4:02d}{chr(65 + i % 4)}0" for i in range(32)]
    old = (
        "\n".join(
            line.replace(key, alias, 1)
            for line, key, alias in zip(lines, sprites, aliases, strict=True)
        )
        + "\n"
    )

    def strings(items):
        return ",".join('"' + item + '"' for item in items)

    # Reuse the #840 paired background and metadata checks with the current frame count.
    code = (HERE.parent / "validation_v5_17_98/run_pixels.py").read_text(
        encoding="utf-8"
    )
    template = code.split("source='''", 1)[1].split("'''.replace('CURRENT'", 1)[0]
    source = (
        re.sub(r"\b36\b", "32", template)
        .replace("CURRENT", strings(sprites))
        .replace("REFERENCE", strings(aliases))
    )
    # Status effects have four frames per sprite. VFBR spans A through P.
    source = source.replace("holder.frame==i%4", "holder.frame==(i<16?i%4:i-16)")
    source = source.replace("55+(i%6)*100", "55+(i%6)*104").replace(
        "65+(i/6)*100", "82+(i/6)*112"
    )
    source = source.replace(
        ",true,x,y);", ",true,x,y,DTA_DestWidth,78,DTA_DestHeight,78);"
    )
    source = source.replace(
        ",true,x+640,y);", ",true,x+640,y,DTA_DestWidth,78,DTA_DestHeight,78);"
    )
    source += "\nclass CA840SavedFrame : Actor { int Index; void SelectFrame(int index) { switch(index) { "
    source += " ".join(
        f'case {i}: SetStateLabel("Frame{i}"); return;' for i in range(32)
    )
    source += (
        " } } Default { +NOGRAVITY +NOINTERACTION } States { Spawn: TNT1 A -1; Stop;\n"
    )
    source += (
        "\n".join(f"Frame{i}: {s[:4]} {s[4]} -1; Stop;" for i, s in enumerate(sprites))
        + "\n} }\n"
    )
    room.fixture(out / "room.pk3", 1, owned_surfaces=True)
    with (
        native.FixtureArchive(out / "test.pk3", "w") as z,
        zipfile.ZipFile(out / "room.pk3") as geometry,
    ):
        z.writestr(
            "maps/CA840P.wad",
            geometry.read("maps/MAP03.wad").replace(b"MAP03\0\0\0", b"CA840P\0\0", 1),
        )
        z.writestr("ZSCRIPT", 'version "4.14.2"\n' + source)
        z.writestr(
            "MAPINFO",
            'gameinfo { AddEventHandlers="CA840PixelView" }\nmap CA840P "Frame comparison" {}\n',
        )
        z.writestr("TEXTURES", old)
        if overlay:
            for path in bindings + [
                f.relative_to(ROOT / "src")
                for f in sorted((ROOT / "src" / folder).glob("*_frames/*.png"))
                if f.parent.name != "projectile_frames"
            ]:
                z.writestr(path.as_posix(), (ROOT / "src" / path).read_bytes())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "game", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--overlay", action="store_true")
    p.add_argument("--load", type=Path)
    a = p.parse_args()
    if native.active_engines():
        raise RuntimeError("Wait for exclusive renderer use")
    out = a.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    build(a.reference, out, a.overlay)
    log = out / "engine.log"
    (out / "native.ini").write_text(
        CONFIG.replace("vid_maxfps=0", "vid_maxfps=60") + "con_notifytime=0\n"
    )
    (out / "run.cfg").write_text(
        "wait 100; screenshot black.png; wait 3; event ca840gray; wait 12; screenshot gray.png; wait 3; event ca840white; wait 12; screenshot white.png; wait 10; save pixels.zds; wait 5; quit\n"
    )
    entry = ["+map", "CA840P"]
    if a.load:
        shutil.copyfile(a.load, out / "input.zds")
        entry = ["-loadgame", "input.zds"]
    cmd = [
        str(native.ENGINE),
        "-iwad",
        str(a.game.resolve()),
        "-file",
        str(out / "test.pk3"),
        "-noautoload",
        "-nomouse",
        "-window",
        "-width",
        "1280",
        "-height",
        "720",
        "-config",
        str(out / "native.ini"),
        "-savedir",
        str(out),
        "-shotdir",
        str(out),
        "+logfile",
        str(log),
        *entry,
        "+exec",
        str(out / "run.cfg"),
    ]
    rc = native.run_private(cmd, out, log, time.monotonic() + 110)
    text = log.read_text(errors="replace")
    if (
        rc
        or any(
            "CA840 " + s + " failures=0" not in text
            for s in ("PIXEL_META_RESULT checks=32", "SAVED_FRAME_RESULT count=32")
        )
        or not (out / "pixels.zds").is_file()
    ):
        raise RuntimeError(text[-650:])
    report = {}
    for name, bg in (("black", 0), ("gray", 96), ("white", 255)):
        im = Image.open(out / (name + ".png")).convert("RGB")
        left = im.crop((0, 0, 640, 720))
        right = im.crop((640, 0, 1280, 720))
        empty = Image.new("RGB", (640, 720), (bg,) * 3)
        if (
            im.size != (1280, 720)
            or left.getpixel((0, 0)) != (bg,) * 3
            or ImageChops.difference(left, right).getbbox() is not None
        ):
            raise ValueError(("Native halves differ", name))
        diff = ImageChops.difference(empty, left)
        n = sum(
            diff.crop(
                (i % 6 * 104, i // 6 * 112, i % 6 * 104 + 104, i // 6 * 112 + 112)
            ).getbbox()
            is not None
            for i in range(32)
        )
        if n != 32:
            raise ValueError(("Missing rendered cells", name, n))
        report[name] = n
    print(report)
    (out / "cells.json").write_text(json.dumps(report))


if __name__ == "__main__":
    main()
