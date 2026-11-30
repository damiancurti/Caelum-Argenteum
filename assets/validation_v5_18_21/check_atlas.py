"""Verify the 80 destination IDs and all regional textures on the running target engine."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
from campaign_atlas import REFERENCE, destinations


def run(game, out):
    out.mkdir(exist_ok=True, parents=True)
    with (ROOT / REFERENCE / "catalogo/texturas.csv").open(encoding="utf-8-sig", newline="") as stream:
        names = [r["alias"] for r in csv.DictReader(stream)]
    rows = destinations()
    statements = []
    for row in rows:
        card = row["carta_id"] if row["carta_id"] is not None else -1
        statements.append(f'if(CaelumAtlasData.Destination({row["numero"]})!="{row["lump"]}" || CaelumAtlasData.Card({row["numero"]})!={card}) bad++;')
    for name in names:
        statements.append(f'if(!TexMan.CheckForTexture("{name}",TexMan.Type_Wall).IsValid() || !TexMan.CheckForTexture("{name}",TexMan.Type_Flat).IsValid()) bad++;')
    probe = out / "check.pk3"
    with zipfile.ZipFile(probe, "w") as archive:
        archive.writestr("ZSCRIPT", 'version "4.14.2"\nclass AtlasMaterialCheck : StaticEventHandler {\n'
                         ' override void WorldTick(){ if(level.time!=12)return; int bad=0;\n' +
                         "\n".join(statements) + '\nConsole.Printf("ATLAS906 errors=%d", bad); } }\n')
        archive.writestr("MAPINFO", 'gameinfo { AddEventHandlers = "AtlasMaterialCheck" }\n')
    cfg = out / "check.cfg"
    cfg.write_text("snd_mastervolume 0\ni_pauseinbackground false\nvid_activeinbackground true\nwait 100; quit\n")
    engine = os.environ.get("GZDOOM_EXE", r"C:\Program Files (x86)\GZDoom\gzdoom.exe")
    with (out / "stdout.log").open("wb") as log:
        subprocess.run([engine, "-nosound", "-noautoload", "-iwad", str(game), "-file", str(probe), "-window",
                        "-config", str(out / "check.ini"), "+logfile", str(out / "engine.log"), "+map", "MAP01",
                        "+exec", str(cfg)], cwd=out, stdout=log, stderr=log, check=True, timeout=120)
    assert "ATLAS906 errors=0" in (out / "engine.log").read_text("utf8", errors="replace")
    skin = json.loads((ROOT / "assets/source/art/painted_skins_909/SOURCE.json").read_bytes())
    with zipfile.ZipFile(game) as package:
        for name, digest in skin["source_files"].items():
            assert hashlib.sha256(package.read(skin["destinations"].get(name, name))).hexdigest() == digest
    print("Verified 80 destinations, 96 native material lookups and the painted model skins.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.game.resolve(), args.output.resolve())
