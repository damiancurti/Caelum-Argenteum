"""Verify dry refuge, full immersion and return to air in the four flooded campaign sites."""
import argparse
import json
from pathlib import Path
import zipfile
from run_layouts import run

PROBE = '''class Atlas937Dive : EventHandler
{
    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[e.Player].mo);if(user==null)return;
        if(e.Name=="atlas937_water")
        {
            Console.Printf("ATLAS937 WATER %s level=%d",level.MapName,user.WaterLevel);return;
        }
        if(e.Name!="atlas937_landmark")return;
        let site=ActorIterator.Create(32000+e.Args[0],"CaelumAtlasSite").Next();
        if(site==null)return;
        user.SetOrigin(site.Pos+(0,-48,0),false);
        user.SetOrigin((user.Pos.X,user.Pos.Y,user.FloorZ),false);
        user.Vel=(0,0,0);
    }
}'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    probe=out/"water.pk3"
    with zipfile.ZipFile(probe,"w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+PROBE)
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="Atlas937Dive" }\n')
    cases={"CAAT68":1,"CAAT69":1,"CAAT70":2,"CAAT71":1}
    results={}
    for name,station in cases.items():
        commands=["wait 120"]
        for index in (0,station,0):
            commands.extend([f"netevent atlas937_landmark {index}","wait 20","netevent atlas937_water","wait 15"])
        commands.append("quit")
        log=run(args.game.resolve(),out/name,["+map",name],"; ".join(commands),[probe])
        levels=[int(line.rsplit("=",1)[1]) for line in log.splitlines() if f"ATLAS937 WATER {name}" in line]
        results[name]={"water_levels":levels,"passed":levels==[0,3,0]}
        (out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
    if not all(row["passed"] for row in results.values()):
        raise SystemExit(1)


if __name__=="__main__":
    main()
