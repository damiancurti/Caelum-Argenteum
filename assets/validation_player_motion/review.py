"""Local projection of existing game animation banks. No campaign writes."""

from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import argparse, json, re, sys, subprocess, time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "assets/validation_v5_18_13"))
from check_slam import stage_wad

sys.path.insert(0, str(ROOT / "assets/validation_creature_surfaces"))
from gallery import CONFIG, n

# Display order within the 33 source poses. A few sequences share endpoints.
basic = [
    ("Caminar", [2, 3], -1),
    ("Correr", [4, 5, 29, 30], -1),
    ("Respiración", [0, 1], -1),
    ("Agachado", [6], -1),
    ("Marcha agachada", [7, 8], -1),
    ("Ataque cuerpo a cuerpo", [0, 9, 31, 10, 32, 0], 0),
    ("Ataque a distancia", [0, 9, 31, 10, 32, 0], 15),
    ("Dolor", [0, 11, 11, 0], -1),
    ("Muerte", [0, 12, 13, 14, 14, 15, 15, 15], -1),
    ("Resurrección", [15, 15, 15, 14, 14, 13, 12, 0], -1),
    ("Sentado", [16], -1),
    ("Acostado", [17], -1),
    ("Carabina · marcha", [19, 20], 2),
    ("Carabina · disparo", [18, 21, 18], 2),
    ("Carabina · recarga", [18, 22, 18], 2),
    ("Carabina · agachado", [26, 27, 26, 28], 2),
    ("Escopeta · disparo", [23, 24, 23], 14),
    ("Escopeta · recarga", [23, 25, 23], 14),
]
assert set(sum([x[1] for x in basic], [])) == set(range(33))
# Invert CaelumAppearance.PoseFor for the source sprite banks.
sources = [
    (0, 0),
    (0, 1),
    (1, 0),
    (1, 1),
    (2, 0),
    (2, 1),
    (3, 2),
    (3, 4),
    (3, 3),
    (4, 2),
    (4, 6),
    (4, 0),
    (4, 18),
    (4, 19),
    (4, 20),
    (4, 22),
    (3, 0),
    (3, 1),
    (5, 0),
    (5, 1),
    (5, 2),
    (5, 3),
    (5, 4),
    (7, 0),
    (7, 3),
    (7, 4),
    (6, 0),
    (6, 1),
    (6, 2),
    (2, 2),
    (2, 3),
    (4, 4),
    (4, 8),
]
gestures = json.loads(
    "["
    + re.search(
        r"String names\[\]=\{([^}]+)\}",
        (ROOT / "assets/validation_player_actions/review.zs").read_text("utf8"),
    )[1]
    + "]"
)
pilot = [
    "Respiración",
    "Caminar",
    "Correr",
    "Ataque cuerpo a cuerpo",
    "Ataque a distancia",
    "Dolor",
    "Muerte",
    "Resurrección",
    "Sentado",
    "Durmiendo",
    "Agachado",
    "Sentarse",
    "Ponerse de pie",
    "Acostarse",
    "Levantarse de la cama",
    "Preparar el salto",
    "Aterrizar",
    "En el aire",
    "Guardia · respirar",
    "Guardia · caminar",
    "Guardia · correr",
    "Guardia · preparar salto",
    "Guardia · aterrizar",
    "Guardia · en el aire",
    "Comer sentado",
    "Beber sentado",
    "Comer recostado",
    "Beber recostado",
]
gear = json.loads(
    (ROOT / "assets/validation_creature_surfaces/equipment.js")
    .read_text("utf8")
    .split("=", 1)[1]
    .strip()
    .rstrip(";")
)
labels = (
    [r[0] for r in basic] + gestures + pilot + [r[1] for r in gear if r[2] == "weapon"]
)
counts = [len(basic), len(gestures), len(pilot), 27]
assert sum(counts) == len(labels)


def build(out, game, checks):
    data = (HERE / "visor.zs").read_text("utf8")
    hook = "if(e.Name=='show_checks'){MotionChecks.Run(CaelumPlayer(players[0].mo));return;}"
    data = data.replace("@CHECKS@", hook if checks else "")
    if checks:
        data += "\n" + (HERE / "checks.zs").read_text("utf8")
    seq = sum([r[1] for r in basic], [])
    for key, vals in dict(
        NAMES=labels,
        COUNTS=counts,
        PROPS=[x[2] for x in basic],
        SEQ=seq,
        COUNTSB=[len(r[1]) for r in basic],
        BASE=[sum(len(r[1]) for r in basic[:j]) for j in range(len(basic))],
        SPR=[s[0] for s in sources],
        FR=[s[1] for s in sources],
    ).items():
        data = data.replace("@" + key + "@", json.dumps(vals, ensure_ascii=False)[1:-1])
    with ZipFile(game) as z:
        models = ""
        for stem in ["domingo_modules", "rest_motion"]:
            table = z.read("caelum/data/" + stem + ".modeldef").decode("utf8")
            models += (
                "\n".join(
                    m.replace("Model CaelumDomingoPilotBody", "Model StageDomingo", 1)
                    for m in re.findall(
                        r"(?im)^Model CaelumDomingoPilotBody\s*\{[^}]+\}", table
                    )
                )
                + "\n"
            )
    with ZipFile(out, "w") as z:

        def add(name, value):
            z.writestr(ZipInfo(name), value, compress_type=ZIP_DEFLATED)

        textures = ("CXADOQUI", "CXTABMUE", "CXCHAFAB")
        add("maps/VESTIDOR.wad", stage_wad(*textures))
        add("shaders/caelum/screening.fp", (HERE / "screening.fp").read_text("utf8"))
        add(
            "GLDEFS",
            "\n".join(
                f'material texture {name} {{ shader "shaders/caelum/screening.fp" }}'
                for name in textures
            ),
        )
        add(
            "MAPINFO",
            'gameinfo { PlayerClasses="CaelumPlayer" EventHandlers="LocalScreening", "CaelumCharacterSettings" }\nmap VESTIDOR "Animaciones del jugador" { nointermission }\n',
        )
        add("ZSCRIPT", data)
        add("MODELDEF", models)


def play(args):
    mode = args.mode
    game = args.game.resolve(strict=True)
    if n.active_engines():
        raise RuntimeError("GZDoom is already running.")
    folder = ROOT / "build" / "player1054" / (mode + "-" + str(time.time_ns()))
    folder.mkdir(parents=True)
    package = folder / "sala.pk3"
    build(package, game, mode != "ver")
    cfg = folder / "ventana.ini"
    cfg.write_text(CONFIG.replace("vid_maxfps=0", "vid_maxfps=60"))
    binds = {
        "1": "group 0",
        "2": "group 1",
        "3": "group 2",
        "4": "group 3",
        "5": "original",
        "b": "armor",
        "pgup": "next -1",
        "pgdn": "next 1",
        "a": "next -1",
        "d": "next 1",
        "leftarrow": "turn -1",
        "rightarrow": "turn 1",
        "f2": "form -1",
        "f3": "form 1",
        "space": "pause",
        "r": "auto",
        "h": "hud",
        "z": "zoom",
        "upArrow": "step 1",
        "downArrow": "step -1",
        "t": "tier",
        "v": "view",
        "s": "slow",
        "home": "start",
    }
    commands = [
        "con_notifytime 0",
        "screenblocks 12",
        "crosshair 0",
        "show_messages false",
        "fov 65",
        "r_actorspriteshadow 0",
        "snd_mastervolume 0.05",
        "vid_maxfps 60",
        "cl_run 0",
    ] + [f'bind {k} "netevent show_{v}"' for k, v in binds.items()]
    if mode == "ver":
        commands += ["wait 72", "netevent show_group 2"]
    if mode != "ver":
        commands += [
            "wait 92",
            "netevent show_checks",
            "wait 5",
            "netevent show_start",
            "wait 10",
            "screenshot walk.png",
            "wait 16",
            "screenshot walk2.png",
        ]
        tests = (
            [
                (0, 1),
                (0, 2),
                (0, 4),
                (0, 5),
                (0, 10),
                (0, 8),
                (0, 16),
                (1, 7),
                (2, 0),
                (2, 11),
                (2, 24),
                (3, 0),
                (3, 3),
                (3, 11),
                (3, 14),
                (3, 25),
            ]
            if mode != "todo"
            else [(c, i) for c, nc in enumerate(counts) for i in range(nc)]
        )
        if mode == "todo":
            tests = [(3, i) for i in range(27)] + [
                (g, i) for g in range(3) for i in range(counts[g])
            ]
        for group, item in tests:
            commands += [
                f"netevent show_pick {group} {item}",
                "wait 12",
                f"screenshot v{group}-{item}.png",
                "wait 3",
            ]
        for form in range(14 if mode == "todo" else 2):
            for i in (0, 11, 15, 19, 24, 27) if mode == "todo" else (11, 19, 24):
                commands += [
                    f"netevent show_demo {form} {i} {25 if i == 15 else 50}",
                    "wait 10",
                    f"screenshot body{form}-{i}.png",
                    "wait 4",
                ]
        commands += [
            "netevent show_armor",
            "wait 10",
            "screenshot armored.png",
            "netevent show_original",
            "wait 10",
            "screenshot pilot.png",
            "netevent show_original",
            "netevent show_armor",
            "wait 5",
        ]
        commands += [
            "netevent show_group 1",
            "netevent show_form 13",
            "netevent show_pause",
            "netevent show_step 1",
            "netevent show_turn 1",
            "wait 8",
            "screenshot keys.png",
            "wait 4",
            "netevent show_group 0",
            "wait 10",
            "netevent show_pause",
            "wait 4",
            "screenshot posed.png",
            "wait 5",
            "vid_rendermode 0",
            "wait 18",
            "screenshot sprite.png",
            "wait 4",
            "vid_rendermode 4",
            "wait 4",
            "quit",
        ]
    blocks = [commands[i : i + 29] for i in range(0, len(commands), 29)]
    for j, block in enumerate(blocks):
        if j < len(blocks) - 1:
            block += ["wait 1", f"exec pase{j + 1}.cfg"]
        (folder / f"pase{j}.cfg").write_text("; ".join(block) + "\n", "ascii")
    cmd = [
        str(n.ENGINE),
        "-iwad",
        str(game),
        "-file",
        *[str(i.resolve()) for i in args.overlay],
        str(package),
        "-noautoload",
        "-nomouse",
        "-window",
        "-width",
        "1280",
        "-height",
        "720",
        "-config",
        str(cfg),
        "-savedir",
        str(folder),
        "-shotdir",
        str(folder),
        "+language",
        "es",
        "+logfile",
        str(folder / "motor.log"),
        "+map",
        "VESTIDOR",
        "+exec",
        str(folder / "pase0.cfg"),
    ]
    print("Sala:", folder, flush=True)
    if mode == "ver":
        with (folder / "salida.txt").open("wb") as output:
            return subprocess.run(
                cmd, cwd=folder, stdout=output, stderr=output
            ).returncode
    code = n.run_private(cmd, folder, folder / "motor.log", time.monotonic() + 240)
    log = (folder / "motor.log").read_text("utf8", errors="replace")
    errors = re.findall(
        r"(?im)^.*(?:script error|unknown identifier|execution could not continue|VM execution|not found|mismatch|invalid frame|unknown texture|failed to load).*$",
        log,
    )
    if code or errors or "SCREENING dispatch complete" not in log:
        raise RuntimeError((code, errors[:12], log[-550:]))
    seen = set(re.findall(r"SCREENING (\d+) (\d+) form=", log))
    for c, i in tests:
        assert (str(c), str(i)) in seen and (folder / f"v{c}-{i}.png").exists(), (c, i)
    from PIL import Image

    def pixels(name):
        with Image.open(folder / (name + ".png")) as frame:
            return frame.crop((85, 80, 1195, 640)).tobytes()

    assert pixels("walk") != pixels("walk2")
    if mode == "todo":
        for i in (0, 11, 15, 19, 24, 27):
            assert len({pixels(f"body{f}-{i}") for f in range(14)}) == 14, i
    assert pixels("armored") != pixels("pilot")
    assert pixels("sprite") != pixels("posed")
    print(
        "Passed",
        len(tests),
        "entries and",
        len(list(folder.glob("*.png"))),
        "captures.",
    )
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["ver", "test", "todo"], default="ver")
    parser.add_argument("--game", type=Path)
    parser.add_argument("--overlay", action="append", type=Path, default=[])
    args = parser.parse_args()
    if not args.game:
        version = re.search(
            r"Current release: (\d+\.\d+\.\d+[a-z]?)",
            (ROOT / "README.md").read_text("utf8"),
        )[1]
        release = ROOT / "build" / ("release-player-motion-" + version)
        args.game = release / "caelum_argenteum.ipk3"
        if not args.game.is_file():
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "build_release.py"),
                    "--output",
                    str(release),
                ],
                cwd=ROOT,
                check=True,
            )
    sys.exit(play(args))
