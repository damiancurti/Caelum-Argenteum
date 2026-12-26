"""Rehearse the full #453 catalogue in isolation with the live MODELDEF bindings."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "assets/validation_1147"))
from terminal import DEFAULT_GAME, DEFAULT_ENGINE, SETTINGS, room
sys.path.insert(0, str(ROOT / "assets/generators"))
from bake_world_figures import bindings, read_blocks, SRC
from cards import card, legend
sys.path.insert(0, str(ROOT / "assets/validation_1155"))
from check import patch

PRIOR = {
    "models/caelum/folklore/duendes/mikilo.md3": "9b5ad23d9939cbf1a898a98f87f3d38232060d900c662cf462a1e49882b398b3",
    "models/caelum/enemy_attacks/mikilo.md3": "97de0cc4ca0b24c32db14b86e5debaf08d214f52a1eae26263fefd5e87f289a2",
}


def build(out, game, entries):
    guide = json.loads((HERE / "folklore.json").read_bytes())
    assert [e["id"] for e in entries] == list(guide) and len(entries) == 58
    blocks = list(read_blocks(SRC / "MODELDEF"))
    data = bindings()
    defs, classes, names, clips, heights, spans = [], [], [], [], [], []
    stage = room().replace(b"heightceiling=240", b"heightceiling=660").replace(b"lightlevel=208", b"lightlevel=244")
    for old in (b"CMIN01", b"CMST02"):
        stage = stage.replace(old, b"FOLKWL")
    stage = stage.replace(b"CMST01", b"FOLKFL")
    with zipfile.ZipFile(game) as pk, zipfile.ZipFile(out / "room.pk3", "w") as z:
        for p in sorted((SRC / "models/caelum/folktales").glob("*.png")):
            z.write(p, p.relative_to(SRC).as_posix())
        checked = set(PRIOR)
        for file, sha in PRIOR.items():
            before = pk.read(file)
            if hashlib.sha256(before).hexdigest() != sha:
                before = subprocess.check_output(["git", "show", "5b2ee6130:src/" + file], cwd=ROOT)
            assert hashlib.sha256(before).hexdigest() == sha
            z.writestr(file.replace("/mikilo.", "/prior."), before)
            z.write(SRC / file, file)
        detail = "models/caelum/folklore/duendes/mikilo-plumage.png"
        z.write(SRC / detail, detail)
        for i, entry in enumerate(entries + [entries[8]], 1):
            a = entry.get("actor_class") or {18: "CaelumMandinga", 19: "CaelumZupayColossus"}[i]
            label = f"CAFolkBody{i}"
            names.append(f"'{label}'")
            primary, walk, hit = ("ZUID", "ZURN", "ZSLM") if i == 19 else ("MIID", "MIRN", "BAMT")
            for key in (primary, walk, hit):
                bank = "".join(k+f for k, f in sorted(data[a]) if k == key and
                               (key != primary or f == "A"))
                assert bank, (key, a)
                clips.append(f'"{bank}"')
            # Overlay models that have changed since the local standalone build.
            for slots in data[a].values():
                for model, _, _, _, _ in slots.values():
                    if model in checked:
                        continue
                    checked.add(model)
                    if model not in pk.NameToInfo or pk.read(model) != (SRC / model).read_bytes():
                        z.write(SRC / model, model)
            path, _, _, frame, scale = data[a][primary, "A"][0]
            with (SRC / path).open("rb") as model:
                model.seek(108 + 56*frame)
                x, y, bottom, xx, yy, top = struct.unpack("<6f", model.read(24))
            height = (top-bottom)*scale[2]
            heights.append("%.5f" % height)
            spans.append("%.5f" % max(height, (xx-x)*scale[0], (yy-y)*scale[1]))
            classes.append(f"class {label} : Actor {{ Default {{ +NOINTERACTION +NOGRAVITY }} States {{ Spawn: {primary} A -1; Stop; }} }}")
            for actor, block in blocks:
                if a == actor:
                    if i == 59:
                        block = block.replace('"mikilo.md3"', '"prior.md3"')
                    defs.append(f"Model {label} {{{block}}}")
            z.writestr(f"graphics/folk/f{i:02}.png", card(i, entry["reference_name"], guide[entry["id"]]))
        z.writestr("graphics/folk/keys.png", legend())
        script = (HERE/"room.zs").read_text("utf8")
        for key, items in (("CLASSES", names), ("HEIGHTS", heights), ("SPANS", spans), ("CLIPS", clips)):
            script = script.replace("@" + key + "@", ",".join(items))
        z.writestr("ZSCRIPT", 'version "4.14.2"\n' + "\n".join(classes) + '\n#include "room.zs"\n')
        z.writestr("room.zs", script)
        definitions = ("\n".join(defs) + "\n").encode()
        z.writestr("MAPINFO", 'gameinfo { AddEventHandlers="CAFolkRoom" }\nmap MAROOM "Bestiario" { nointermission }\n')
        z.writestr("maps/MAROOM.wad", stage)
        patch(z, True, definitions, "".join('Texture "FOLK%s", 128, 128 { Patch "graphics/caelum/textures/mansion/CMIN01.png", 0, 0 { Blend "%s", 0.93 } }\n' % t
                                      for t in (("WL", "22303A"), ("FL", "3A4243"))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, default=DEFAULT_ENGINE)
    parser.add_argument("--game", type=Path, default=DEFAULT_GAME)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("first", nargs="?", type=int, default=1, choices=range(1, 59))
    args = parser.parse_args()
    entries = json.loads((ROOT/"assets/bestiary/CATALOGUE.json").read_bytes())["entries"]
    out = ROOT / "build/1153" / str(time.time_ns())
    out.mkdir(parents=True)
    print(out, flush=True)
    game = args.game.resolve(strict=True)
    build(out, game, entries)
    (out/"session.ini").write_text(SETTINGS)
    start = 1 if args.check else args.first
    cfg = ["wait 75", "event folk_close", f"netevent folk_setup {start}", "wait 10", "event folk_close",
           "r_drawplayersprites 0", "crosshair 0", "fov 90", "show_messages 0"]
    for key, action in (("uparrow", "pick -1"), ("downarrow", "pick 1"), ("leftarrow", "turn -1"),
                        ("rightarrow", "turn 1"), ("space", "pose"), ("t", "spin"), ("enter", "zoom"),
                        ("p", "pipe"), ("b", "bodies"), ("a", "armour"), ("s", "seated"), ("m", "mikilo"), ("v", "old"), ("h", "hide"), ("r", "reset"),
                        ("pgup", "pick -10"), ("pgdn", "pick 10")):
        cfg.append(f'bind {key} "netevent folk_{action}"')
    if args.check:
        for i in range(1, 59):
            if i > 1:
                cfg.append("netevent folk_pick 1")
            cfg += ["wait 5", f"screenshot f{i:02}.png", "wait 2"]
            if i == 9:
                for tag, action in (("old", "old"), ("face", "old; netevent folk_zoom"), ("side", "reset; netevent folk_turn 6"),
                                    ("tail", "turn 6"), ("walk", "reset; netevent folk_pose"), ("hit", "pose")):
                    cfg += ["netevent folk_" + action, "wait 16", f"screenshot {tag}.png", "wait 2"]
                cfg.append("netevent folk_reset")
        cfg += ["netevent folk_pick 1", "wait 4", "netevent folk_mikilo", "netevent folk_hide",
                "netevent folk_spin", "wait 25", "screenshot unframed.png", "netevent folk_reset",
                "netevent folk_pick 10", "netevent folk_pose", "netevent folk_pose", "wait 64",
                "screenshot slam.png", "wait 5", "netevent folk_pipe", "wait 56",
                "screenshot pipe.png", "wait 3", "netevent folk_reset"]
        for i in range(7):
            cfg += ["netevent folk_bodies", "wait 7", f"screenshot pair{i}.png", "wait 3"]
        cfg += ["netevent folk_seated", "wait 57", "screenshot seated.png", "wait 4"]
        for i in range(4):
            cfg += ["netevent folk_armour", "wait 7", f"screenshot armour{i}.png", "wait 3"]
        cfg += ["netevent folk_reset", "wait 5", "quit"]
    else:
        cfg += ["wait 21", "screenshot preview.png"]
    name = "start.cfg"
    for offset in range(0, len(cfg), 22):
        commands = cfg[offset:offset+22]
        following = f"page{offset}.cfg"
        if offset+22 < len(cfg):
            commands.append("exec " + following)
        (out/name).write_text("; ".join(commands) + "\n")
        name = following
    cmd = [str(args.engine.resolve(strict=True)), "-noautoload", "-iwad", str(game),
           "-file", str(out/"room.pk3"), "-config", str(out/"session.ini"), "-savedir", str(out),
           "-window", "-width", "1440", "-height", "810", "+logfile", str(out/"engine.log"),
           "+map", "MAROOM", "+exec", str(out/"start.cfg")]
    si = subprocess.STARTUPINFO()
    if args.check:
        cmd.insert(1, "-nosound")
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
    with (out/"output.log").open("wb") as log:
        result = subprocess.run(cmd, cwd=out, stdout=log, stderr=subprocess.STDOUT, startupinfo=si,
                                timeout=125 if args.check else None)
    if result.returncode:
        raise SystemExit(f"GZDoom failed. See {out}")
    if args.check:
        log = (out/"engine.log").read_text("utf8", errors="replace")
        assert "FOLK FAIL" not in log and "FOLK READY 09 prior 1" in log
        assert all(f"FOLK READY {i:02} prior 0" in log and (out/f"f{i:02}.png").is_file() for i in range(1, 59))
        assert len(list(out.glob("*.png"))) == 79 and "FOLK PIPE 1" in log
        print("PASS 58 entries / 79 views")


if __name__ == "__main__":
    main()
