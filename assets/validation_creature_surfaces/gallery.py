"""Capture native detail tiers, surfaces, clothing and expressions on stationary models."""

from pathlib import Path
import argparse
import hashlib
import json
import re
import sys
import time
import zipfile
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(ROOT / "assets" / f"validation_{n}")
    for n in ["siege_capacity", "port_troops", "siege_groups", "v5_18_27"]
]
from prepare import native as n, CONFIG
from native import room
from detail import write_tiers

CAMERA = """
class Lens1044 : Actor
{
    Default { +NOINTERACTION +NOGRAVITY CameraHeight 0; Height 1; }
    States { Spawn: TNT1 A -1; Stop; }
}
class Study1044 : EventHandler
{
    Actor lens, body;
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!='study44')return;
        static const name scenes[]={NAMES44};
        static const name models[]={MODELS44};
        static const double shots[]={VIEWS44};
        int pick=e.Args[0], i=pick*6;
        if(body)body.Destroy();
        body=Actor.Spawn(scenes[pick],(0,0,96),NO_REPLACE);
        body.Angle=0;
        players[0].mo.bInvisible=true;
        if(models[pick]!='None')body.A_ChangeModel(models[pick]);
        if(!lens)lens=Actor.Spawn('Lens1044',body.Pos,NO_REPLACE);
        double angle=shots[i+3],up=shots[i+4],dist=shots[i+2];
        vector3 pivot=body.Pos+(shots[i],shots[i+5],shots[i+1]);
        lens.SetOrigin(pivot+(Cos(angle)*Cos(up),Sin(angle)*Cos(up),Sin(up))*dist,false);
        lens.Angle=angle+180;lens.Pitch=up;
        lens.ClearInterpolation();
        players[0].camera=lens;
        Console.Printf("STUDY44 %d %s %s",pick,scenes[pick],models[pick]);
    }
}
"""


def actor(label, sprite, scale=1):
    return f"class {label} : Actor {{ Default {{ +NOINTERACTION +NOGRAVITY Scale {scale}; }} States {{ Spawn: {sprite} A -1; Stop; }} }}\n"


def tier_cases(overlay, game):
    script = write_tiers(overlay, game)
    cases = []
    for label, cls, sprite, h in [
        ("guard", "CaelumPortDefender", "V9G0", 142),
        ("mandinga", "CaelumMandinga", "MIID", 177),
    ]:
        name = "Review" + label
        script += actor(name, sprite)
        for view, angle in enumerate((-22, -83, 0, -22, -22, -22)):
            for j, model in enumerate(
                [cls, cls + "Middle1042", cls + "Low1042", "DetailSprite1042"]
            ):
                shot = (
                    (0, h * 0.5, h * (1.27 if label == "guard" else 1.16), angle, 0)
                    if view != 2
                    else (0, h * 0.845, h * 0.34, angle, 0)
                )
                if view >= 3:
                    # The runtime measures from the actor's origin to the lens.
                    distance = (1024, 2048, 4096)[view - 3]
                    shot = (0, h * 0.5, (distance**2 - (h * 0.5) ** 2) ** 0.5, angle, 0)
                cases.append((f"{label}-{view}-{j}", name, model, shot))
    return script, cases


def write_package(game, folder, mode, selection):
    with (
        zipfile.ZipFile(game) as archive,
        n.FixtureArchive(folder / "probe.pk3", "w") as overlay,
    ):
        materials = ""
        if mode == "detail":
            script, cases = tier_cases(overlay, archive)
        elif mode in ("clothing", "expressions"):
            from tailoring import clothing_cases

            script, cases, materials = clothing_cases(
                overlay, archive, selection, mode == "expressions"
            )
        else:
            from finishes import material_cases

            script, cases, materials = material_cases(overlay, archive, selection)
        names = ",".join("'" + c[1] + "'" for c in cases)
        models = ",".join("'" + c[2] + "'" for c in cases)
        views = ",".join(
            str(round(q, 5))
            for c in cases
            for q in (c[3] if len(c[3]) == 6 else (*c[3], 0))
        )
        script += (
            CAMERA.replace("NAMES44", names)
            .replace("MODELS44", models)
            .replace("VIEWS44", views)
        )
        overlay.writestr("ZSCRIPT", 'version "4.14.2"\n' + script)
        # Disable the campaign overlay in this isolated room only.
        hud = "caelum/hud/CaelumHUDOverlay.zs"
        source = archive.read(hud).decode("utf8").replace("\r\n", "\n")
        anchor = "    override void RenderOverlay(RenderEvent event)\n    {"
        if source.count(anchor) != 1:
            raise ValueError("HUD hook moved")
        overlay.writestr(
            hud,
            source.replace(
                anchor, anchor + '\n        if(players[0].camera is "Lens1044")return;'
            ),
        )
        overlay.writestr("maps/T985.wad", room(8192) if mode == "detail" else room())
        overlay.writestr(
            "shaders/caelum/studio44.fp",
            """
void SetupMaterial(inout Material material)
{
    SetMaterialProps(material, vTexCoord.st);
    float falloff=1.0-smoothstep(20.0,420.0,abs(pixelpos.y-150.0));
    material.Base=vec4(mix(vec3(.064,.075,.085),vec3(.205,.236,.260),falloff),1.0);
}
""",
        )
        overlay.writestr(
            "GLDEFS",
            'material texture CMWD01 { shader "shaders/caelum/studio44.fp" }\nmaterial texture CMGR02 { shader "shaders/caelum/studio44.fp" }'
            + "\n"
            + materials,
        )
        overlay.writestr(
            "MAPINFO",
            'gameinfo {AddEventHandlers="Study1044"}\nmap T985 "Materiales" {levelnum=227 nointermission}',
        )
    return [c[0] for c in cases]


def capture(game, folder, mode, selection):
    if n.active_engines():
        raise RuntimeError("GZDoom is busy")
    folder.mkdir(parents=True, exist_ok=False)
    if mode in ("equipment", "dagger"):
        from equipment import build

        cases = build(game, folder, selection, mode == "dagger")
    else:
        cases = write_package(game, folder, mode, selection)
    cfg = folder / "native.ini"
    cfg.write_text(
        CONFIG.replace("1296", "1552")
        .replace("759", "903")
        .replace("1280", "1536")
        .replace("720", "864")
    )
    launch = [
        "con_notifytime 0",
        "wait 125",
        "screenblocks 12",
        "fov 52",
        "crosshair 0",
        "r_actorspriteshadow 0",
        "notarget",
    ]
    for i in range(0, len(cases), 6):
        group = []
        for j, shot in enumerate(cases[i : i + 6], i):
            group.extend(
                [
                    f"netevent study44 {j}",
                    "wait 10" if mode in ("equipment", "dagger") else "wait 14",
                    f"screenshot {shot}.png",
                    "wait 5",
                ]
            )
        group += ["quit" if i + 6 >= len(cases) else f"exec shots{i + 6}.cfg"]
        (folder / f"shots{i}.cfg").write_text(
            "; ".join((launch if not i else []) + group) + "\n"
        )
    log = folder / "engine.log"
    cmd = [
        str(n.ENGINE),
        "-iwad",
        str(game),
        "-file",
        str(folder / "probe.pk3"),
        "-noautoload",
        "-nomouse",
        "-window",
        "-width",
        "960",
        "-height",
        "960",
        "-config",
        str(cfg),
        "-shotdir",
        str(folder),
        "+logfile",
        str(log),
        "+map",
        "VESTIDOR" if mode in ("equipment", "dagger") else "T985",
        "+exec",
        str(folder / "shots0.cfg"),
    ]
    n.keep_display_on()
    try:
        rc = n.run_private(cmd, folder, log, time.monotonic() + 90 + 2 * len(cases))
    finally:
        n.release_display()
    report = log.read_text(errors="replace")
    if rc or re.search(
        "VM execution aborted|script error|unknown command|shader compilation failed",
        report,
        re.I,
    ):
        raise RuntimeError(report[-1200:])
    seen = re.findall(r"^STUDY44 (\d+) ", report, re.M)
    if list(map(int, seen)) != list(range(len(cases))):
        raise ValueError(("Missing scenes", seen[-5:], report[-480:]))
    if mode in ("equipment", "dagger"):
        from equipment import verify

        verify(report, cases, mode == "dagger")
    meta = check_frames(folder, cases)
    if mode == "clothing" and not selection:
        from tailoring import SUBJECTS

        labels = [[str(i), name] for i, name in enumerate(SUBJECTS)]
        (folder / "clothing.js").write_text(
            "window.clothing=" + json.dumps(labels, ensure_ascii=False) + ";\n",
            encoding="utf8",
        )
    if mode == "materials" and not selection:
        from finishes import SUBJECTS

        labels = [[str(i), subject[0]] for i, subject in enumerate(SUBJECTS)]
        (folder / "subjects.js").write_text(
            "window.subjects=" + json.dumps(labels, ensure_ascii=False) + ";\n",
            encoding="utf8",
        )
    (folder / "frames.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(
        mode, len(meta), "frames", len(set(meta.values())), "unique", folder, flush=True
    )


def check_frames(folder, cases):
    """Catch repeated poses and an unsettled camera before publishing a comparison."""
    meta = {}
    borders = {}
    for name in cases:
        file = folder / (name + ".png")
        key = name.rsplit("-", 1)[0]
        with Image.open(file) as frame:
            if frame.size != (1536, 864):
                raise ValueError(f"Unexpected dimensions for {name}: {frame.size}")
            pixels = frame.tobytes()
            meta[name] = hashlib.sha256(pixels).hexdigest()
            # A close-up can intersect one edge. Both edges changing signals camera drift.
            stride = len(pixels) // frame.height
            edge = stride // frame.width * 8
            left = pixels[::stride]
            right = pixels[stride - edge :: stride]
            ref_left, ref_right = borders.setdefault(key, (left, right))
            if left != ref_left and right != ref_right:
                raise ValueError(f"Check framing for {name}")
    if len(set(meta.values())) != len(cases):
        raise ValueError("Duplicate scene or repeated capture")
    return meta


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument(
        "mode",
        choices=[
            "detail",
            "materials",
            "clothing",
            "expressions",
            "equipment",
            "dagger",
        ],
    )
    p.add_argument("subjects", nargs="*", type=int)
    opts = p.parse_args()
    capture(opts.game.resolve(), opts.out.resolve(), opts.mode, opts.subjects)
