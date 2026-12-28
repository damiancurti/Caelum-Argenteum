"""Launch Selene's isolated scale and spinning-weapon preview on Windows."""
import argparse
from pathlib import Path
import subprocess
import time
import zipfile
import hashlib
import struct

from queen import HERE, FOLDER, RATIO, FRAMES, figures
from terminal import DEFAULT_ENGINE, DEFAULT_GAME, SETTINGS, ROOT, room


def stage():
    raw = room()
    data = raw[12:struct.unpack_from("<I",raw,8)[0]]
    text = data.replace(b"heightceiling=240",b"heightceiling=410")
    text = text.replace(b"lightlevel=208", b"lightlevel=220")
    text = text.replace(b"CMIN01",b"SLSTARS").replace(b"CMST01",b"SLCOURT").replace(b"CMST02",b"SLSTARS")
    directory = b''.join(struct.pack('<ii8s',12,size,name) for name,size in
                         [(b'MAROOM',0),(b'TEXTMAP',len(text)),(b'ENDMAP',0)])
    return struct.pack('<4sii',b'PWAD',3,12+len(text))+text+directory


def build(out):
    files = figures()
    bindings = []
    for actor, model, sprite, count in [("Queen","queen","QSLN",FRAMES),
                                        ("Witness","adult","QSLW",1),("Court","gallery","QSLC",1)]:
        bindings.append(f'Model CA1158{actor} {{ Path "{FOLDER[:-1]}" Model 0 "{model}.md3"')
        bindings.append("CorrectPixelStretch DontCullBackFaces NoInterpolation")
        bindings.extend(f"FrameIndex {sprite} {chr(65+i)} 0 {i}" for i in range(count))
        bindings.append("}")
    files["MODELDEF"] = "\n".join(bindings)+"\n"
    files["MAPINFO"] = 'gameinfo { AddEventHandlers="CA1158Room" }\nmap MAROOM "Selene" { nointermission }\n'
    files["ZSCRIPT"] = 'version "4.14.2"\n#include "selene.zs"\n'
    files["selene.zs"] = (HERE/"room.zs").read_text("utf8").replace("@FRAMES@",str(FRAMES)).replace("@RATIO@",str(RATIO))
    files["maps/MAROOM.wad"] = stage()
    with zipfile.ZipFile(out, "w") as archive:
        for key, content in sorted(files.items()):
            archive.writestr(zipfile.ZipInfo(key),content)
    return hashlib.sha256(out.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, default=DEFAULT_ENGINE)
    parser.add_argument("--game", type=Path, default=DEFAULT_GAME)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    folder = ROOT / "build/1158" / str(time.time_ns())
    folder.mkdir(parents=True)
    print(folder,flush=True)
    digest = build(folder/"room.pk3")
    print(digest,flush=True)
    cfg = ["wait 75","event sl_close","netevent sl_open","wait 12","event sl_close",
           "r_drawplayersprites 0","crosshair 0","fov 82","show_messages 0"]
    keys = {"space":"spin","g":"loop","p":"pause","f":"step","enter":"zoom",
            "leftarrow":"turn -15","rightarrow":"turn 15","home":"home","h":"hide"}
    cfg.extend(f'bind {key} "netevent sl_{value}"' for key,value in keys.items())
    if args.check:
        shots = [("scale",0,0,0),("cape",0,165,0),("gown",1,30,0),("face",2,0,0),("profile",2,-50,0),
                 ("grip",3,0,0),("side",3,90,0),("top",4,0,0),("wind",0,0,10),("sweep",0,0,20),
                 ("follow",0,0,31),("over",4,0,24),("hands",5,0,0),("fingers",5,22,0)]
        for shot, view, turn, age in shots:
            cfg.extend([f"netevent sl_pose {view} {turn} {age}", "wait 5",f"screenshot {shot}.png","wait 2"])
        cfg.extend(["netevent sl_home","netevent sl_spin","wait 53","quit"])
    (folder/"start.cfg").write_text("; ".join(cfg)+"\n")
    (folder/"session.ini").write_text(SETTINGS)
    cmd = [str(args.engine.resolve(strict=True)), "-noautoload", "-iwad", str(args.game.resolve(strict=True)),
           "-file", "room.pk3", "-config", "session.ini", "-savedir", str(folder), "-window", "-width", "1280",
           "-height","720","+logfile","engine.log","+map","MAROOM","+exec","start.cfg"]
    si = subprocess.STARTUPINFO()
    if args.check:
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
    with (folder/"stdout.log").open("wb") as log:
        proc = subprocess.Popen(cmd, cwd=folder, stdout=log, stderr=subprocess.STDOUT, startupinfo=si)
        print("GZDoom",proc.pid,flush=True)
        status = proc.wait(timeout=105 if args.check else None)
    engine = (folder/"engine.log").read_text("utf8",errors="replace")
    assert status == 0 and 'VM execution aborted' not in engine, engine[-800:]
    if args.check:
        assert all((folder/(s[0]+".png")).exists() for s in shots)
        assert "RATIO 3.00" in engine and "SELENE SWEEP COMPLETE" in engine
        assert engine.count("SELENE VIEW")==len(shots)
        print("PASS",len(shots),"views, scale and sweep")


if __name__ == "__main__":
    main()
