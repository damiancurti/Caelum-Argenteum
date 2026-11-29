"""Drive the real player with forward/swim controls through a measured lake, river and coast."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile

from routes import ROOT, crossing
from check_urban_houses import textmap
sys.path.insert(0,str(ROOT/"assets/generators"))
from atlas_water import DATA
sys.path.insert(0, str(ROOT/"assets/validation_v5_18_22"))
from run_layouts import run


def measure(game, overlay, out, names):
    out.mkdir(parents=True,exist_ok=True)
    fixture=out/"player.pk3"
    with zipfile.ZipFile(fixture,"w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+Path(__file__).with_name("native_probe.zs").read_text())
        z.writestr("MAPINFO",'gameinfo {AddEventHandlers="Atlas957WaterProbe"}')
    records={}
    with zipfile.ZipFile(overlay or game) as package:
        for name in names:
            lane=crossing(textmap(package.read(f"maps/{name}.wad")))
            start,y,mid,finish=(lane[x] for x in ("start","y","mid","finish"))
            forward=max(320,round(abs(mid-start)/1.5)+140)
            leave=max(230,round(abs(finish-mid)/2)+100)
            commands=[f"wait 40; god; notarget; netevent atlas957_start {start} {y} {mid}",
                      f"netevent atlas957_goal {finish}; wait 8; +forward; +movedown; wait {forward}",
                      "netevent atlas957_report; netevent atlas957_up; -movedown; +moveup; wait 70",
                      "netevent atlas957_report; netevent atlas957_down; -moveup; +movedown; wait 80",
                      "netevent atlas957_report; -forward; -movedown; save water957; wait 22",
                      f"netevent atlas957_exit; +forward; wait {leave}; -forward; netevent atlas957_report; wait 3; quit"]
            extras=[overlay,fixture] if overlay else [fixture]
            folder=out/name/"fresh"
            log=run(game,folder,["+map",name],"; ".join(commands),extras)
            rows=[s for s in log.splitlines() if s.startswith("WATER957 ")]
            print(name,lane,rows,flush=True)
            quality="2" if name.startswith("CAAT") and str(int(name[-2:])) in DATA["marine_sheets"] else "-1"
            if len(rows)!=4 or not re.search(r"dry=1 wade=1 deep=1 up=1 down=1 exit=1 quality="+quality+r"$",rows[-1]):
                raise ValueError(f"{name}: traversal failed, see {folder/'engine.log'}")
            restored=out/name/"reload"
            restored.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(folder/"water957.zds",restored/"water957.zds")
            replay=run(game,restored,["-loadgame","water957.zds"],f"wait 12; netevent atlas957_report; netevent atlas957_exit; +forward; wait {leave}; -forward; netevent atlas957_report; wait 4; quit",extras)
            loaded=[s for s in replay.splitlines() if s.startswith("WATER957 ")]
            if len(loaded)!=2 or "level=3" not in loaded[0] or "exit=1" not in loaded[-1]:
                raise ValueError(f"{name}: reload failed")
            records[name]={"lane":lane,"traversal":rows,"reload":loaded}
            (out/"results.json").write_text(json.dumps(records,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("game",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--overlay",type=Path);p.add_argument("--maps",nargs="+",default=["CAAT19","CAAT55","CAAT62"])
    a=p.parse_args();measure(a.game.resolve(),a.overlay.resolve() if a.overlay else None,a.out.resolve(),a.maps)
