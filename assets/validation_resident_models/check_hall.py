"""Exercise the nine-subject shortcut and Palomo's fourteen tracks on a private Windows desktop."""
import argparse
import json
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/"assets/validation_animation_hall"),str(ROOT/"assets/validation_urban_door_visibility")]
from room import build, controls, roster, verify
from check_street_views import ENGINE,run_private


def hall(game, folder, overlays=()):
    folder.mkdir(parents=True,exist_ok=True)
    layer=build(folder,game)
    cfg=controls(folder,True,False);ini=folder/"private.ini";log=folder/"motor.log"
    ini.write_text("[GlobalSettings]\nlanguage=es\nvid_fullscreen=false\nvid_preferbackend=1\n"
                   "i_pauseinbackground=false\nvid_activeinbackground=true\nvid_lowerinbackground=false\nsnd_mastervolume=0\n",encoding="utf8")
    cmd=[str(ENGINE),"-noautoload","-nosound","-iwad",str(game),"-file",*map(str,overlays),str(layer),
         "-config",str(ini),"-savedir",str(folder),"-shotdir",str(folder),"-window","-width","1280","-height","720",
         "+logfile",str(log),"+map","SALA976","+exec",str(cfg)]
    code=run_private(cmd,folder,log,time.monotonic()+180)
    if code:raise ValueError(f"Hall failed with exit {code}: {log}")
    result=verify(folder,roster())
    (folder/"hall-results.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    return result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--game",required=True,type=Path)
    cli.add_argument("--out",required=True,type=Path)
    cli.add_argument("--overlay",type=Path,action="append",default=[])
    args=cli.parse_args(); print(hall(args.game.resolve(strict=True),args.out.resolve(),[p.resolve(strict=True) for p in args.overlay]))
