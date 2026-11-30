"""Load an actual pre-water hub and visit one original and one previously unseen map."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import zipfile

from historical import ROOT, overlay_for, textmap_md5
sys.path.insert(0,str(ROOT/"assets/validation_v5_18_22"))
from run_layouts import run


PROBE='''
class AtlasHistoric957 : EventHandler
{
    override void NetworkProcess(ConsoleEvent e)
    {
        let u=CaelumPlayer(players[e.Player].mo); if(u==null)return;
        if(e.Name=="old957_bed")
        {
            u.SetOrigin((e.Args[0],e.Args[1],0),false);
            u.SetOrigin((u.Pos.X,u.Pos.Y,u.FloorZ),false);u.Vel=(0,0,0);
        }
        if(e.Name=="old957_status")
            Console.Printf("OLD957 %s %s x=%.1f y=%.1f z=%.1f floor=%.1f water=%d",
                level.MapName,level.GetChecksum(),u.Pos.X,u.Pos.Y,u.Pos.Z,u.FloorZ,u.WaterLevel);
    }
}
'''


def historical(game,current,out,delta=False):
    out.mkdir(parents=True,exist_ok=True)
    fixture=out/"saveprobe.pk3"
    with zipfile.ZipFile(fixture,"w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+PROBE)
        z.writestr("MAPINFO",'gameinfo {AddEventHandlers="AtlasHistoric957"}')
    fresh=out/"original"; loaded=out/"loaded"; loaded.mkdir(parents=True,exist_ok=True)
    commands="wait 65; changemap CAAT19; wait 70; netevent old957_bed -10462 9344; wait 10; netevent old957_status; save historical957; wait 25; quit"
    first=run(game,fresh,["+map","CABARRAS"],commands,[fixture])
    initial=[x for x in first.splitlines() if x.startswith("OLD957 ")]
    if len(initial)!=1 or not initial[0].endswith("floor=-16.0 water=0"):raise ValueError(f"Invalid historical river {initial}")
    save=loaded/"historical957.zds"
    shutil.copyfile(fresh/save.name,save)
    prior=overlay_for(save,current,out/"cache")
    if not prior:raise ValueError("Expected historical hub maps")
    with zipfile.ZipFile(prior) as z:
        selected={Path(k).stem:textmap_md5(z.read(k)) for k in z.namelist()}
    if set(selected)!={"CABARRAS","CAAT19"}:raise ValueError(f"Historical selection {selected}")
    commands="wait 30; netevent old957_status; changemap CABARRAS; wait 70; netevent old957_status; changemap CAAT55; wait 70; netevent old957_bed 14573 -10112; wait 5; netevent old957_status; wait 5; quit"
    base=game if delta else current
    files=[current,prior,fixture] if delta else [prior,fixture]
    second=run(base,loaded,["-loadgame",save.name],commands,files)
    rows=[x for x in second.splitlines() if x.startswith("OLD957 ")]
    with zipfile.ZipFile(current) as z:
        new_lake=textmap_md5(z.read("maps/CAAT55.wad"))
    if (len(rows)!=3 or rows[0]!=initial[0] or not rows[1].startswith("OLD957 CABARRAS "+selected["CABARRAS"]) or
        not rows[2].startswith("OLD957 CAAT55 "+new_lake) or not rows[2].endswith("floor=-96.0 water=3")):
        raise ValueError(f"Unexpected restored or unseen map {rows}")
    return {"saved":initial,"restored_and_unvisited":rows,"selected":selected}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("game","current","out"):p.add_argument(name,type=Path)
    p.add_argument("--delta",action="store_true",help="The current package contains only the changed maps")
    a=p.parse_args()
    result=historical(a.game.resolve(),a.current.resolve(),a.out.resolve(),a.delta)
    (a.out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
