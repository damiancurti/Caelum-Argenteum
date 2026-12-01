"""Visit each shipped population, upgrade a predecessor save and preserve a moved animal."""
import argparse
import os
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
HOMES=json.loads((ROOT/"assets/campaign/DOMESTIC_FAUNA.json").read_bytes())["homes"]
sys.path.insert(0,str(ROOT/"assets/validation_urban_door_visibility"))
from check_street_views import run_private


def run(game, directory, flags, commands, name):
    logfile=directory/(name+".log")
    config=directory/(name+".cfg")
    config.write_text("; ".join(commands+["wait 5","quit"])+"\n",encoding="utf8")
    engine=os.environ.get("GZDOOM_EXE",r"C:\Program Files (x86)\GZDoom\gzdoom.exe")
    args=[engine,"-noautoload","-nosound","-nomusic","-window","-width","640","-height","400",
          "-config",str(directory/"review.ini"),"-savedir",str(directory),"-iwad",str(game),
          "+logfile",str(logfile),*flags,"+exec",str(config)]
    status=run_private(args,directory,logfile,time.monotonic()+100)
    report=logfile.read_text("utf8",errors="replace")
    if status or "DOMESTIC1015 FAIL" in report:
        raise RuntimeError(f"{logfile}\n{report[-1250:]}")
    return re.findall(r"DOMESTIC1015 PASS map=(\w+) mode=(\d+) animals=(\d+) markers=(\d+)",report)


def check(game, previous, previous_save, directory):
    directory=directory.resolve()
    directory.mkdir(parents=True,exist_ok=False)
    (directory/"review.ini").write_text("[GlobalSettings]\nvid_fullscreen=false\nvid_preferbackend=1\nvid_activeinbackground=true\ni_pauseinbackground=false\nsnd_mastervolume=0\n",encoding="utf8")
    addon=directory/"check.pk3"
    with zipfile.ZipFile(addon,"w") as p:
        p.writestr("ZSCRIPT",'version "4.14.2"\n'+(HERE/"population.zs").read_text(encoding="utf8"))
        p.writestr("MAPINFO",'gameinfo { AddEventHandlers="DomesticPopulationCheck" }')
    all_maps=[*HOMES,"CAAT19"]
    commands=["wait 35"]
    for lump in all_maps[1:]:
        commands.extend([f"map {lump}","wait 35"])
    result=run(game,directory,["-file",str(addon),"+map",all_maps[0]],commands,"locations")
    expected=[(s,"0",str(len(HOMES.get(s,[]))),str(int(s in HOMES))) for s in all_maps]
    if result!=expected:raise ValueError(f"Population sweep {result}, expected {expected}")
    if previous_save:
        shutil.copy2(previous_save,directory/"oldfarm.zds")
        start=["-loadgame","oldfarm.zds"]
    elif previous:
        run(previous,directory,["+map","CAAT07"],["wait 20","save oldfarm","wait 12"],"older")
        if not (directory/"oldfarm.zds").is_file():raise ValueError("Predecessor save was not created")
        start=["-loadgame","oldfarm.zds"]
    else:
        start=["+map","CAAT07"]
    result+=run(game,directory,["-file",str(addon),*start],["wait 20","netevent domestic_check 1","wait 4","save movedfarm","wait 12"],"install")
    result+=run(game,directory,["-file",str(addon),"-loadgame","movedfarm.zds"],
                ["wait 20","netevent domestic_check 2","wait 10","changemap CAAT08","wait 42",
                 "changemap CAAT07","wait 42","netevent domestic_check 2"],"restore")
    if [row for row in result if row[1]!="0"]!=[("CAAT07","1","2","1"),("CAAT07","2","2","1"),("CAAT07","2","2","1")]:
        raise ValueError("Moving or restoring an individual changed its saved state")
    print(json.dumps(result))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    predecessor=parser.add_mutually_exclusive_group()
    predecessor.add_argument("--previous",type=Path)
    predecessor.add_argument("--previous-save",type=Path,help="An existing CAAT07 save made by the predecessor.")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    check(args.game.resolve(),args.previous.resolve() if args.previous else None,args.previous_save,args.output)
