"""Build one temporary hall for the 42 owned player-rig proposals."""

import argparse
import io
import json
import struct
import subprocess
import sys
import time
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from hall_materials import STYLES, TITLES, crown, plaque, runner, shadow, timber, wall

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
COUNTS = (4, 5, 5)
SPAN, PITCH, RISE, SETBACK = 64, 168, 84, 14
EDGE = 544
LINE_BASE = 3100
ROOM = "CAOFICIO"
# Exhibit priority follows the requested changes. -1 is the separate resident mesh.
FITTINGS = (12, 31, 15, 16, 17, 25, 26, 18, 20, 38, -1, 1, 19, 24, 35)


def geometry():
    v = {}
    records = ['namespace="ZDoom";']
    sid, locs = [], []

    def point(x, y):
        if (x, y) not in v:
            v[x, y] = len(v)
        return v[x, y]

    def side(sector, mid="-", low="-"):
        sid.append(
            f'sidedef {{sector={sector}; texturemiddle="{mid}"; texturebottom="{low}";}}'
        )
        return len(sid) - 1

    def line(a, b, front, back=None, line_id=None):
        properties = f"sidefront={front}; "
        properties += (
            "blocking=true;" if back is None else f"sideback={back}; twosided=true;"
        )
        if line_id is not None:
            properties += f" id={line_id};"
        records.append(f"linedef {{v1={point(*a)}; v2={point(*b)}; {properties}}}")

    limits = [-680, *[SETBACK + i * PITCH for i in range(len(COUNTS))], 424]
    for i in range(len(limits) - 1):
        y, top = limits[i : i + 2]
        floor = "HCARPET" if i else "HTIMBER"
        light = 218 if i < len(COUNTS) else 226
        records.append(
            f'sector {{heightfloor={RISE * i}; heightceiling=348; texturefloor="{floor}"; '
            f'textureceiling="HTIMBER"; lightlevel={light};}}'
        )
        for x, j, k in [(-EDGE, y, top), (EDGE, top, y)]:
            line((x, j), (x, k), side(i, "HPANEL"))
    line((EDGE, limits[0]), (-EDGE, limits[0]), side(0, "HPANEL"))
    line((-EDGE, limits[-1]), (-256, limits[-1]), side(3, "HPANEL"))
    line((-256, limits[-1]), (256, limits[-1]), side(3, "HCREST"))
    line((256, limits[-1]), (EDGE, limits[-1]), side(3, "HPANEL"))
    for row, count in enumerate(COUNTS):
        y = limits[row + 1]
        first = -count * 3 * SPAN // 2
        for x1, x2 in [(-EDGE, first), (-first, EDGE)]:
            line((x1, y), (x2, y), side(row, low="HPANEL"), side(row + 1))
        for i in range(count * 3):
            x = first + i * SPAN
            idx = len(locs)
            locs.append((x + SPAN // 2, row * PITCH, row * RISE))
            line(
                (x, y),
                (x + SPAN, y),
                side(row, low=f"HB0{idx:02}"),
                side(row + 1),
                LINE_BASE + idx,
            )
    assert len(locs) == 42
    records.append(
        "thing {x=0;y=-360;angle=90;type=1;skill1=true;skill2=true;skill3=true;skill4=true;skill5=true;single=true;coop=true;dm=true;}"
    )
    content = "\n".join(
        [records[0], *(f"vertex {{x={x}; y={y};}}" for x, y in v), *records[1:], *sid]
    )
    buf = bytearray(12)
    directory = bytearray()
    for name, data in [(ROOM, b""), ("TEXTMAP", content.encode()), ("ENDMAP", b"")]:
        directory.extend(struct.pack("<ii8s", len(buf), len(data), name.encode()))
        buf.extend(data)
    struct.pack_into("<4sii", buf, 0, b"PWAD", 3, len(buf))
    return buf + directory, locs


def package(destination):
    wad, locs = geometry()
    with ZipFile(destination, "w") as z:

        def put(name, data):
            z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED, compresslevel=5)

        def patch(name, image):
            b = io.BytesIO()
            image.save(b, "PNG", compress_level=4)
            put(f"patches/{name}.png", b.getvalue())

        put(f"maps/{ROOM}.wad", wad)
        textures = []
        for symbol, name, im, scale in [
            ("HPANEL", "HCWALL", wall(), 8),
            ("HTIMBER", "HCWOOD", timber(), 8),
            ("HCARPET", "HCRUG", runner(), 8),
            ("HCREST", "HCMARK", crown(), 4),
        ]:
            patch(name, im)
            textures.append(
                f"Texture {symbol}, {im.width}, {im.height} {{ XScale {scale} YScale {scale} Patch {name},0,0 }}"
            )
        for style in range(len(STYLES)):
            for idx in range(len(locs)):
                name = f"HC{style}{idx:02}"
                patch(name, plaque(style, idx // 3, idx % 3))
                textures.append(
                    f"Texture HB{style}{idx:02},512,672 {{ XScale 8 YScale 8 Patch HCWALL,0,0 Patch {name},0,24 }}"
                )
            patch(f"HPAL{style}", plaque(style, 0, 0, palomo=True))
            textures.append(
                f"Texture HB{style}42,512,672 {{ XScale 8 YScale 8 Patch HCWALL,0,0 Patch HPAL{style},0,24 }}"
            )
        # Reuse the actual resident's scale and frame table without spawning
        # a story actor or running its AI in the review room.
        resident = (ROOT / "src/caelum/data/resident_models.modeldef").read_text("utf8")
        palomo = resident.split("Model CaelumPalomo", 1)[1].split("}", 1)[0]
        put("MODELDEF", "Model HallPalomo" + palomo + "}\n")
        patch("HCSHAD", shadow())
        textures.append(
            "Sprite HQLYA0,256,128 { XScale 6 YScale 6 Offset 128,64 Patch HCSHAD,0,0 }"
        )
        put("TEXTURES", "\n".join(textures) + "\n")
        put(
            "MAPINFO",
            'gameinfo { PlayerClasses="CaelumPlayer" EventHandlers="ExhibitionHall","CaelumCharacterSettings" }\nmap '
            + ROOM
            + ' "Salón de oficios" { nointermission }\n',
        )
        code = (HERE / "hall.zs").read_text("utf8")
        for key, values in zip("XYZ", zip(*locs)):
            code = code.replace("@" + key + "@", ",".join(map(str, values)))
        for key, items in [("GROUPS", TITLES), ("STYLES", STYLES)]:
            code = code.replace(
                "@" + key + "@",
                ", ".join(json.dumps(s, ensure_ascii=False) for s in items),
            )
        code = code.replace("@BASE@", str(LINE_BASE)).replace(
            "@BIRD@", str(FITTINGS.index(-1) + 1)
        )
        code = code.replace("@FITS@", ",".join(map(str, FITTINGS))).replace(
            "@TOTAL@", str(len(FITTINGS))
        )
        put("ZSCRIPT", (HERE / "screening.zs").read_text("utf8") + "\n" + code)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--engine", type=Path, required=True)
    cli.add_argument("--game", type=Path, required=True)
    cli.add_argument("--overlay", type=Path)
    cli.add_argument(
        "--mode",
        choices=["check", "build", "view", "fittings", "plumage"],
        default="check",
    )
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    out = (args.output or ROOT / "build/town-hall" / str(time.time_ns())).resolve()
    out.mkdir(exist_ok=True, parents=True)
    target = out / "Salon.pk3"
    package(target)
    (out / "sala.ini").write_text(
        "[GlobalSettings]\nvid_fullscreen=false\ni_pauseinbackground=false\nvid_activeinbackground=true\n"
        "vid_lowerinbackground=false\nsnd_mastervolume=0.05\nvid_preferbackend=1\n"
        "vid_vsync=false\nvid_maxfps=60\nlanguage=es\nr_models=true\n",
        encoding="ascii",
    )
    actions = {
        "rightarrow": "next",
        "leftarrow": "prev",
        "r": "spin",
        "v": "turn",
        "z": "close",
        "g": "all",
        "f": "face",
        "h": "help",
        "m": "style 4",
        "c": "fit",
        "p": "palomo",
        "t": "hands",
        **{str(i): "style " + str(i) for i in range(4)},
    }
    commands = [
        "screenblocks 12",
        "crosshair 0",
        "r_drawplayersprites false",
        "show_messages false",
        "con_notifytime 0",
        "vid_maxfps 60",
        *(f'bind {key} "netevent hall_{action}"' for key, action in actions.items()),
    ]
    shots = []
    if args.mode == "plumage":
        commands.extend(["wait 93", "netevent hall_help"])
        for name, actions in [
            ("Palomo", ["palomo"]),
            ("Frente", ["close"]),
            ("Perfil", ["close"]),
            ("Nuca", ["close"]),
            ("Ropa", ["palomo", "hands"]),
            ("Manos", ["hands"]),
            ("Fit1", ["next"]),
            ("Fit19", ["next"]),
            ("Fit24", ["next"]),
            ("Fit35", ["next"]),
            ("General", ["all", "help"]),
        ]:
            commands.extend("netevent hall_" + a for a in actions)
            commands.extend(["wait 34", f"screenshot {name}.png", "wait 10"])
            shots.append(name)
        commands.append("quit")
    if args.mode == "fittings":
        commands.extend(["wait 98", "netevent hall_fit", "netevent hall_help"])
        for n, idx in enumerate(FITTINGS):
            if n:
                commands.append("netevent hall_next")
            name = f"Fit{idx}" if idx >= 0 else "Palomo"
            shots.append(name)
            commands.extend(["wait 34", f"screenshot {name}.png", "wait 10"])
        for name, actions in [
            ("Costado", ["palomo", "close", "close"]),
            ("Perfil", ["prev", "close", "close"]),
            ("Broche", ["fit", "next", "next", "close", "close", "close"]),
            ("Regreso", ["all", "help"]),
        ]:
            commands.extend("netevent hall_" + a for a in actions)
            commands.extend(["wait 35", f"screenshot {name}.png", "wait 10"])
            shots.append(name)
        commands.append("quit")
    if args.mode == "check":

        def shot(name, *actions):
            shots.append(name)
            commands.extend("netevent hall_" + a for a in actions)
            commands.extend(["wait 38", f"screenshot {name}.png", "wait 10"])

        commands.append("wait 98")
        shot("Sala")
        shot("Carteles", "next", "style 4", "help")
        shot("Filete", "style 1")
        shot("Nogal", "style 2")
        shot("Luna", "style 3")
        shot("Detalle", "close")
        shot("Ultimo", "style 4", "prev")
        for group in range(12, 0, -1):
            shot(f"Grupo{group + 1:02}", "prev", "style 4")
        commands += ["netevent hall_help"]
        shot("Giro", "turn", "face", "close", "spin", "style 0")
        commands += ["netevent hall_spin"]
        shot("General", "all", "help")
        commands.append("quit")
    blocks = [commands[i : i + 23] for i in range(0, len(commands), 23)]
    for i, block in enumerate(blocks):
        if i + 1 < len(blocks):
            block += ["wait 1", f"exec sala{i + 1}.cfg"]
        (out / ("sala.cfg" if not i else f"sala{i}.cfg")).write_text(
            "; ".join(block) + "\n", encoding="ascii"
        )
    print(out, flush=True)
    if args.mode == "build":
        return 0
    overlay = [str(args.overlay.resolve())] if args.overlay else []
    cmd = [
        str(args.engine.resolve()),
        "-nosound",
        "-noautoload",
        "-iwad",
        str(args.game.resolve()),
        "-file",
        *overlay,
        str(target),
        "-config",
        "sala.ini",
        "-savedir",
        ".",
        "-shotdir",
        ".",
        "-window",
        "-width",
        "1280",
        "-height",
        "720",
        "+logfile",
        "engine.log",
        "+map",
        ROOM,
        "+exec",
        "sala.cfg",
    ]
    if args.mode == "view":
        return subprocess.run(cmd, cwd=out, check=False).returncode
    sys.path.insert(0, str(ROOT / "assets/validation_urban_door_visibility"))
    from check_street_views import run_private

    log = out / "engine.log"
    result = run_private(cmd, out, log, time.monotonic() + 200)
    if result:
        raise RuntimeError(f"Native review failed, see {log}")
    report = log.read_text("utf8", errors="replace")
    if args.mode in ("plumage", "fittings"):
        for idx in (
            FITTINGS if args.mode == "fittings" else FITTINGS[FITTINGS.index(-1) :]
        ):
            assert f"HALL fitting={idx} end" in report
        assert "HALL group=0 cut=0" in report.split("HALL fitting=-1 end")[-1]
        assert all((out / f"{name}.png").stat().st_size > 0 for name in shots)
        return 0
    for item in [
        "figures=42 faces=1",
        "group=1 cut=1",
        *(f"signs=42 style={i}" for i in range(5)),
        *(f"group={i} cut=0" for i in range(15)),
    ]:
        assert "HALL " + item in report, item
    for name in shots:
        assert (out / (name + ".png")).stat().st_size > 0, name
    assert (
        len(
            {
                (out / f"{s}.png").read_bytes()
                for s in ("Filete", "Nogal", "Luna", "Carteles")
            }
        )
        == 4
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
