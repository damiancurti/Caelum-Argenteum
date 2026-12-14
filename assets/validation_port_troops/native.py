"""Compare real runtime troop classes, saved wardrobe faces and their own weapon/sprite routing in Vulkan."""

import argparse, json, re, sys, time, zipfile
from io import BytesIO
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(ROOT / "assets/validation_v5_18_27"),
    str(ROOT / "assets/validation_urban_door_visibility"),
]
from exhibit import make_wad
from check_street_views import run_private


def room(size=512):
    maptext = ['namespace="ZDoom";']
    for x, y in [(-size, -size), (-size, size), (size, size), (size, -size)]:
        maptext.append(f"vertex {{x={x};y={y};}}")
    for i in range(4):
        maptext.extend(
            (
                f"linedef {{v1={i};v2={(i + 1) % 4};sidefront={i};blocking=true;}}",
                'sidedef {sector=0;texturemiddle="CMWD01";}',
            )
        )
    maptext.extend(
        (
            'sector {heightfloor=0;heightceiling=640;texturefloor="CMGR02";textureceiling="CMWD01";lightlevel=240;}',
            "thing {type=1;x=-300;y=-300;skill1=true;skill2=true;skill3=true;skill4=true;skill5=true;single=true;}",
        )
    )
    return make_wad("\n".join(maptext))


TYPES = ["guard0", "guard1", "guard2", "guard3", "subcaptain", "machete", "carbine"]
POSES = [
    "idle",
    "walk",
    "blade",
    "pain",
    "carbine-held",
    "carbine-fire",
    "reload",
    "crouch-fire",
    "crouch-reload",
    "fall-start",
    "fall-turn",
    "fall-impact",
    "fall-settle",
    "crouch-reload-late",
]
PALETTES = {
    "uniform0": (8, 255, 8),
    "uniform1": (95, 255, 8),
    "uniform2": (8, 255, 95),
    "uniform3": (95, 255, 95),
    "subcaptain0": (36, 255, 80),
    "bandit0": (75, 255, 36),
}


def jobs(i):
    return [
        j
        for j in range(len(POSES))
        if not (i == 5 and (4 <= j <= 8 or j == 13)) and not (i == 6 and j == 2)
    ]


def go(game, dest, overlay, marker, one=None):
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        dest / "probe.pk3", "w", compression=zipfile.ZIP_DEFLATED
    ) as z:
        z.write(Path(__file__).with_name("probe.zs"), "ZSCRIPT")
        z.writestr("maps/T985.wad", room())
        z.writestr(
            "MAPINFO",
            'gameinfo {AddEventHandlers="CA985TroopProbe"}\nmap T985 "Troop models" {levelnum=227 nointermission}',
        )
        if marker:
            with zipfile.ZipFile(game) as gamezip:
                for name in gamezip.namelist():
                    if name.startswith("models/caelum/troops/") and name.endswith(
                        ".png"
                    ):
                        im = Image.new("RGB", (768, 512), PALETTES[Path(name).stem])
                        draw = ImageDraw.Draw(im)
                        for idx, col in enumerate(
                            [(255, 0, 240), (0, 240, 255), (255, 240, 0)]
                        ):
                            draw.rectangle(
                                (256 * idx, 256, 256 * idx + 255, 511), fill=col
                            )
                        buf = BytesIO()
                        im.save(buf, format="PNG")
                        z.writestr(name, buf.getvalue())

    def script(name, cmds):
        (dest / name).write_text("; ".join(cmds), encoding="ascii")

    def entry(name):
        return 'exec "' + (dest / name).as_posix() + '"'

    script(
        "start.cfg",
        [
            "wait 45",
            "screenblocks 12",
            "fov 52",
            "crosshair 0",
            "con_notifytime 0",
            "notarget",
            entry("g0.cfg"),
        ],
    )
    expected = []
    for i in range(7):
        scripts = []
        for j in jobs(i):
            cmd = ([f"netevent ca985spawn {i}", "wait 10"] if j == 0 else []) + [
                f"netevent ca985pose {i} {j}",
                "wait 3",
            ]
            for angle in [0, 1] if j in (0, 2, 4, 7, 10, 12) else [1]:
                cmd += [
                    f"netevent ca985camera {angle}",
                    "wait 7",
                    f"screenshot v{i}-{j}-{angle}.png",
                    "wait 3",
                ]
                expected.append((i, j, angle))
            scripts.append(cmd)
        for k in range(0, len(scripts), 4):
            cmds = sum(scripts[k : k + 4], [])
            if k + 4 < len(scripts):
                after = f"g{i}-{k + 4}.cfg"
            elif i + 1 < 7:
                after = f"g{i + 1}.cfg"
            else:
                after = None
            script(
                f"g{i}.cfg" if not k else f"g{i}-{k}.cfg",
                cmds + ([entry(after)] if after else ["quit"]),
            )
    if one:
        i, j, v = one
        script(
            "start.cfg",
            [
                "wait 50",
                "screenblocks 12",
                "fov 52",
                "crosshair 0",
                "con_notifytime 0",
                "notarget",
                f"netevent ca985spawn {i}",
                "wait 12",
                f"netevent ca985pose {i} {j}",
                "wait 12",
                f"netevent ca985camera {v}",
                "wait 24",
                f"screenshot v{i}-{j}-{v}.png",
                "wait 12",
                "quit",
            ],
        )
    ini = dest / "test.ini"
    ini.write_text(
        "[GlobalSettings]\nsnd_mastervolume=0\nvid_preferbackend=1\nvid_fullscreen=false\ni_pauseinbackground=false\nvid_activeinbackground=true\n"
    )
    log = dest / "engine.log"
    cmd = (
        [
            r"C:/Program Files (x86)/GZDoom/gzdoom.exe",
            "-noautoload",
            "-nosound",
            "-iwad",
            str(game),
            "-file",
        ]
        + ([str(overlay)] if overlay else [])
        + [
            str(dest / "probe.pk3"),
            "-config",
            str(ini),
            "-shotdir",
            str(dest),
            "-window",
            "+logfile",
            str(log),
            "+map",
            "T985",
            "+exec",
            str(dest / "start.cfg"),
        ]
    )
    if run_private(cmd, dest, log, time.monotonic() + 220):
        raise RuntimeError(log.read_text(errors="replace")[-1100:])
    if one:
        i, j, v = one
        im = Image.open(dest / f"v{i}-{j}-{v}.png").convert("RGB")
        assert frame_stamp(im) == 1 + (i * 14 + j) * 2 + v
    else:
        inspect(dest, marker)


def frame_stamp(im):
    corner = im.getpixel((3, 5))
    assert corner[0] > 180 and corner[1] < 50 and corner[2] > 180, corner
    return sum((int(im.getpixel((12 + 8 * t, 5))[0]) > 125) << t for t in range(8))


def inspect(dest, marker):
    log = dest / "engine.log"
    expected = [
        (i, j, a)
        for i in range(7)
        for j in jobs(i)
        for a in ([0, 1] if j in (0, 2, 4, 7, 10, 12) else [1])
    ]
    poses = re.findall(
        r"CA985_FRAME (\d+) (\d+) (\w+) (\w+) (\d+) (\d+)",
        log.read_text(errors="replace"),
    )
    sizes = re.findall(
        r"CA985_SIZE (\d+) (\d+) (\d+) ([\d.]+) ([\d.]+) ([\d.]+)",
        log.read_text(errors="replace"),
    )
    assert all(r[2] == "1" and float(r[4]) > 45 for r in sizes) and len(sizes) == len(
        poses
    ), sizes[:2]
    assert len(poses) == sum(map(lambda i: len(jobs(i)), range(7))), len(poses)
    data = []
    for i, j, a in expected:
        row = next(s for s in poses if s[:2] == (str(i), str(j)))
        if i < 4:
            assert row[3].lower() == "uniform" and int(row[5]) == i, row
        im = Image.open(dest / f"v{i}-{j}-{a}.png").convert("RGB")
        w, h = im.size
        code = frame_stamp(im)
        assert code == 1 + (i * 14 + j) * 2 + a, (i, j, a, code)
        pix = np.asarray(im.crop((w * 0.29, h * 0.12, w * 0.74, h * 0.93))).astype(
            "int16"
        )
        r, g, b = pix.transpose(2, 0, 1)
        counts = [
            int(m.sum())
            for m in [
                (g > 100) & (g > 2 * r) & (g > 2 * b),
                (r > 80) & (b > 80) & (r > 2 * g) & (b > 2 * g),
                (g > 90)
                & (b > 90)
                & (g > 2 * r)
                & (b > 2 * r)
                & (b > 0.72 * g)
                & (g > 0.72 * b),
                (r > 80)
                & (g > 80)
                & (r > 2 * b)
                & (g > 2 * b)
                & (r > 0.72 * g)
                & (g > 0.72 * r),
            ]
        ]
        skin = None
        if marker:
            if counts[0] < 600:
                raise ValueError((i, j, a, counts))
            body = (g > 145) & (g > 2 * r) & (g > 2 * b)
            signature = np.array(
                [np.median(r[body] / g[body]), np.median(b[body] / g[body])]
            )
            skin = min(
                PALETTES,
                key=lambda k: np.linalg.norm(
                    signature - np.array(PALETTES[k])[::2] / 255
                ),
            )
            wanted = f"uniform{i}" if i < 4 else "subcaptain0" if i == 4 else "bandit0"
            assert skin == wanted, (i, j, a, skin, wanted, signature)

        data.append(
            dict(
                subject=TYPES[i],
                pose=POSES[j],
                angle=(0, 82)[a],
                actor=row[2],
                sprite=row[3],
                frame=int(row[4]),
                marked_skin=skin,
                pixels=counts,
            )
        )
    (dest / "native.json").write_text(json.dumps(data, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--overlay", type=Path)
    p.add_argument("--marker", action="store_true")
    p.add_argument("--existing", action="store_true")
    p.add_argument("--one", nargs=3, type=int, metavar=("SUBJECT", "POSE", "ANGLE"))
    a = p.parse_args()
    if a.existing:
        inspect(a.dest.resolve(), a.marker)
    else:
        go(
            a.game.resolve(),
            a.dest.resolve(),
            a.overlay.resolve() if a.overlay else None,
            a.marker,
            a.one,
        )
