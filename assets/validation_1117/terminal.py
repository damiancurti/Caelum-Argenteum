"""Launch the Mandinga audition room against a local independent build."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import time
import wave
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = ROOT / "assets/source/audio/mandinga_1117/catalogue.json"
ENGINE = Path("C:/GZDooMProjects/Lanzador Caelum Argenteum/Motor/gzdoom.exe")
GAME = ROOT / "build/1117-runtime/caelum_argenteum.ipk3"


def room():
    points = [(-384, -384), (-384, 384), (768, 384), (768, -384)]
    lines = ['namespace="ZDoom";', 'thing { x=0.0; y=0.0; type=1; angle=0; skill1=true; skill2=true; skill3=true; skill4=true; skill5=true; single=true; }']
    for i, (x, y) in enumerate(points):
        lines.extend([f'vertex {{ x={x}.0; y={y}.0; }}',
                      f'linedef {{ v1={i}; v2={(i+1)%4}; sidefront={i}; blocking=true; }}',
                      'sidedef { sector=0; texturemiddle="CMIN01"; }'])
    lines.append('sector { heightfloor=0; heightceiling=240; texturefloor="CMST01"; textureceiling="CMST02"; lightlevel=208; }')
    text = ('\n'.join(lines)+'\n').encode()
    table = b''.join(struct.pack('<ii8s',12,size,name) for name,size in [(b'MAROOM',0),(b'TEXTMAP',len(text)),(b'ENDMAP',0)])
    return struct.pack('<4sii',b'PWAD',3,12+len(text)) + text + table


def build_fixture(game, fixture):
    rows = json.loads(CATALOGUE.read_text(encoding="utf8"))["assets"]
    assert len(rows)==52 and len({r["sha256"] for r in rows})==52
    cues, labels, lengths = [], [], []
    display = dict(idle="Reposo",watch="Vigilancia",alert="Alerta",taunt="Burla",
                   chase="Carrera",windup="Preparacion",machete="Machete",
                   fireball="Bola de fuego",fire_breath="Aliento de fuego",
                   pain="Dolor",stun="Aturdimiento",retreat="Retirada",death="Muerte",
                   effort="Esfuerzo",swish="Barrido de aire")
    with zipfile.ZipFile(game) as pk:
        for p in ["SNDINFO","caelum/actors/CaelumCombatActor.zs","caelum/actors/CaelumDemonService.zs",
                  "caelum/actors/CaelumFolkloreCharacters.zs","caelum/world/CaelumSiegeEncounter.zs",
                  "licenses/MANDINGA_1117.txt"]:
            assert pk.read(p)==(ROOT/"src"/p).read_bytes(), p
        for i,row in enumerate(rows):
            path=row['path']
            assert row['take']==i+1 and hashlib.sha256(pk.read(path)).hexdigest()==row['sha256']
            with wave.open(str(ROOT/'src'/path),'rb') as w:
                assert w.getparams()[:3]==(1,2,48000)
                lengths.append(f"        case {i}:return {w.getnframes()}.0 / {w.getframerate()}.0;")
            key=row['aliases'][0]
            cues.append(f'        case {i}:return "{key}";')
            labels.append(f'        case {i}:return "{display[row["group"]]}";')
    source=Path(__file__).with_name("room.zs").read_text(encoding="utf8")
    source=source.replace("@CUES@", "\n".join(cues)).replace("@LABELS@", "\n".join(labels))
    source=source.replace("@LENGTHS@", "\n".join(lengths))
    contents={"ZSCRIPT":'version "4.14.2"\n#include "room.zs"\n',"room.zs":source,
              "MAPINFO":'gameinfo { AddEventHandlers="CA1117Room" }\nmap MAROOM "Mandinga" { nointermission }\n',
              "maps/MAROOM.wad":room()}
    with zipfile.ZipFile(fixture,"w") as out:
        for path,data in contents.items():
            out.writestr(zipfile.ZipInfo(path,(2026,12,23,0,0,0)),data)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=Path,default=ENGINE)
    parser.add_argument("--game",type=Path,default=GAME)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--full-series",action="store_true",help="Also check the full sequence at playback speed")
    args=parser.parse_args()
    if args.full_series and not args.check:
        parser.error("--full-series requires --check")
    engine=args.engine.resolve(strict=True)
    game=args.game.resolve(strict=True)
    out=ROOT/"build"/"1117-tests"/str(time.time_ns())
    out.mkdir(parents=True)
    print("Test folder",out,flush=True)
    fixture=out/"room.pk3"
    build_fixture(game,fixture)
    (out/"session.ini").write_text("""[GlobalSettings]
vid_fullscreen=false
vid_preferbackend=1
vid_activeinbackground=true
i_pauseinbackground=false
vid_lowerinbackground=false
i_soundinbackground=true
snd_mastervolume=0.05
snd_musicvolume=0
vid_maxfps=60
language=es
""")
    cfg=['wait 75','event ma_close','netevent ma_setup','wait 10','event ma_close',
         'bind leftarrow "netevent ma_play -1"','bind rightarrow "netevent ma_play 1"',
         'bind space "netevent ma_play 0"','bind t "netevent ma_series"']
    cfg.extend(f'bind {n} "netevent ma_mode {n}"' for n in range(1,10))
    if args.check:
        cfg+=['wait 8','netevent ma_test','wait 10','netevent ma_series','wait 130',
              'netevent ma_controls','wait 12','netevent ma_play 0','wait 8','screenshot room.png',
              'netevent ma_mode 2','wait 28','netevent ma_mode 1','wait 10']
        if args.full_series:
            cfg+=['netevent ma_long','wait 3850','netevent ma_end','wait 5']
        cfg.append('quit')
    else:
        cfg+=['netevent ma_play 0']
    (out/"start.cfg").write_text("; ".join(cfg)+"\n")
    command=[str(engine),"-noautoload","-iwad",str(game),"-file",str(fixture),"-config",str(out/"session.ini"),
             "-savedir",str(out),"-window","-width","1280","-height","720","+logfile",str(out/"engine.log"),
             "+map","MAROOM","+exec",str(out/"start.cfg")]
    startup=subprocess.STARTUPINFO()
    if args.check:
        startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow=4
    with (out/"output.log").open("wb") as log:
        proc=subprocess.Popen(command,cwd=out,stdout=log,stderr=subprocess.STDOUT,startupinfo=startup)
        print("GZDoom PID",proc.pid,flush=True)
        try:
            code=proc.wait(timeout=(240 if args.full_series else 100) if args.check else None)
        except subprocess.TimeoutExpired:
            proc.terminate()
            raise
    (out/"exit-code.txt").write_text(str(code))
    if code:
        raise SystemExit(f"Engine error {code}. See {out}")
    if args.check:
        text=(out/"engine.log").read_text(encoding="utf8",errors="replace")
        assert "CA1117 DONE" in text and "CA1117 CONTROLS" in text and "CA1117 FAIL" not in text
        assert text.count("CA1117 PASS clip=")==52
        assert text.count("CA1117 PASS")==67
        if args.full_series:
            assert "CA1117 SERIES COMPLETE" in text
            numbers=[int(line.split("=")[-1]) for line in text.splitlines() if "CA1117 SERIES clip=" in line]
            assert numbers==list(range(1,53))
        print("PASS",text.count("CA1117 PASS"),"native audio checks")


if __name__=="__main__":
    main()
