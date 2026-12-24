"""Build and run the private regional voice gallery for GZDoom 4.14.2."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import wave
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from assets.validation_1117.terminal import ENGINE, room

GAME = ROOT / "build/1119-final/caelum_argenteum.ipk3"
SOURCE = ROOT / "assets/source/audio/regional_1119"


def build_fixture(game, fixture):
    rows = json.loads((SOURCE/"catalogue.json").read_bytes())["assets"]
    profiles = json.loads((SOURCE/"selection.json").read_bytes())
    labels = dict(idle="Reposo", watch="Vigilancia", alert="Alerta", attack="Ataque",
                  pain="Dolor", stun="Aturdimiento", death="Muerte")
    titles = dict(rat="Rata gigante", witch="Bruja", warlock="Brujo", bull="Toro",
                  outlaw="Bandido / machete", rifleman="Bandido / carabina",
                  guard="Guardia del puerto", lobizon="Lobizon")
    with zipfile.ZipFile(game) as pk:
        for p in ["SNDINFO", "caelum/actors/CaelumRegionalVoice.zs", "caelum/actors/CaelumCombatActor.zs",
                  "caelum/actors/CaelumFolkloreCharacters.zs", "caelum/equipment/CaelumRangedRules.zs",
                  "caelum/actors/CaelumGiantRat.zs", "caelum/actors/CaelumBull.zs",
                  "caelum/actors/CaelumTravelBandit.zs", "caelum/world/CaelumPortDefender.zs"]:
            assert pk.read(p)==(ROOT/"src"/p).read_bytes(),p
        for row in rows:
            assert hashlib.sha256(pk.read(row["path"])).hexdigest()==row["sha256"]
            with wave.open(str(ROOT/"src"/row["path"]), "rb") as stream:
                row["seconds"] = stream.getnframes()/stream.getframerate()
    switches = {
        "CUES": [json.dumps(r["aliases"][0]) for r in rows],
        "LENGTHS": [str(r["seconds"]) for r in rows],
        "LABELS": [json.dumps(labels[r["group"]]) for r in rows],
        "ACTORS": ["'"+p["actor"]+"'" for p in profiles],
        "TITLES": [json.dumps(titles.get(p["key"],p["name"])) for p in profiles],
        "PREFIX": [json.dumps("caelum/regional/"+p["key"]+"/") for p in profiles],
        "FIRST": [next(str(i) for i,r in enumerate(rows) if r["profile"]==p["key"]) for p in profiles],
    }
    source = Path(__file__).with_name("room.zs").read_text(encoding="utf8")
    for token, values in switches.items():
        source=source.replace("@"+token+"@", "\n".join(f"case {i}:return {s};" for i,s in enumerate(values)))
    source=source.replace("@COUNT@",str(len(profiles))).replace("@TOTAL@",str(len(rows)))
    contents={"ZSCRIPT":'version "4.14.2"\n#include "room.zs"\n',"room.zs":source,
              "MAPINFO":'gameinfo { AddEventHandlers="CA1119Room" }\nmap MAROOM "Buenos Aires" { nointermission }\n',
              "maps/MAROOM.wad":room()}
    with zipfile.ZipFile(fixture,"w") as out:
        for path,data in contents.items():
            out.writestr(zipfile.ZipInfo(path,(2026,12,24,0,0,0)),data)
    return len(rows),len(profiles),sum(row["seconds"] for row in rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=Path,default=ENGINE)
    parser.add_argument("--game",type=Path,default=GAME)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--full-series",action="store_true",help="Also verify real-time sequential playback")
    args=parser.parse_args()
    if args.full_series and not args.check:
        parser.error("--full-series requires --check")
    engine=args.engine.resolve(strict=True)
    game=args.game.resolve(strict=True)
    out=ROOT/"build"/"1119-tests"/str(time.time_ns())
    out.mkdir(parents=True)
    print("Test folder",out,flush=True)
    fixture=out/"room.pk3"
    total,count,seconds=build_fixture(game,fixture)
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
    cfg=['wait 75','event ba_close','netevent ba_setup','wait 10','event ba_close',
         'bind leftarrow "netevent ba_sample -1"','bind rightarrow "netevent ba_sample 1"',
         'bind uparrow "netevent ba_actor -1"','bind downarrow "netevent ba_actor 1"',
         'bind space "netevent ba_sample 0"','bind t "netevent ba_series"']
    if args.check:
        cfg+=['wait 8','netevent ba_test','wait 10','netevent ba_series','wait 115',
              'netevent ba_controls','wait 12','screenshot room.png','wait 10']
        if args.full_series:
            cfg+=['netevent ba_long',f'wait {int((seconds+total*0.55+5)*35)}','netevent ba_end','wait 5']
        cfg+=['quit']
    else:
        cfg+=['netevent ba_sample 0']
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
            code=proc.wait(timeout=(110+seconds+total if args.full_series else 110) if args.check else None)
        except subprocess.TimeoutExpired:
            proc.terminate()
            raise
    (out/"exit-code.txt").write_text(str(code))
    if code:
        raise SystemExit(f"Engine error {code}. See {out}")
    if args.check:
        text=(out/"engine.log").read_text(encoding="utf8",errors="replace")
        assert "CA1119 DONE" in text and "CA1119 CONTROLS" in text and "CA1119 FAIL" not in text
        assert text.count("CA1119 PASS")==total+8*count+4
        if args.full_series:
            order=[int(line.split("=")[-1]) for line in text.splitlines() if "CA1119 SERIES clip=" in line]
            assert order==list(range(1,total+1)) and "CA1119 SERIES COMPLETE" in text
            print("PASS",len(order),"ordered samples")
        print("PASS",text.count("CA1119 PASS"),"native audio checks")


if __name__=="__main__":
    main()
