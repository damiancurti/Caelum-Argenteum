"""Exercise actual map objects, the personal source gates, hub travel and native reload."""
import argparse
import json
from pathlib import Path
import zipfile
from run_layouts import ROOT,run


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path);parser.add_argument("out",type=Path)
    parser.add_argument("--quick",action="store_true")
    args=parser.parse_args();game=args.game.resolve();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    probe=out/"sites.pk3"
    with zipfile.ZipFile(probe,"w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+Path(__file__).with_name("check_sites.zs").read_text("utf8"))
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="Atlas937Sites" }\n')
    names=list(json.loads((ROOT/"assets/campaign/ATLAS_LAYOUTS.json").read_bytes()))
    if args.quick:names=["CAAT05","CAAT51","CAAT79","CAAT80"]
    results={}
    for i in range(0,len(names),8):
        group=names[i:i+8];folder=out/group[0];commands=[]
        for j,name in enumerate(group):
            if j:commands.append(f"map {name}")
            commands.extend(["wait 105","netevent atlas_sites","wait 10"])
        commands.append("quit")
        try:log=run(game,folder,["+map",group[0]],"; ".join(commands),[probe],timeout=420)
        except Exception as exc:(out/"fatal.txt").write_text(str(exc),encoding="utf8");raise
        for name in group:
            lines=[s for s in log.splitlines() if "ATLAS937 INTERACT" in s and name+" " in s]
            results[name]={"passed":len(lines)==1 and "failures=0" in lines[0],"events":lines}
        (out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
    folder=out/"hub"
    commands="wait 105; netevent atlas_sites; wait 145; netevent atlas_next; wait 150; netevent atlas_back; wait 150; netevent atlas_saved; wait 6; save atlas-return; wait 10; quit"
    log=run(game,folder,["+map","CAAT05"],commands,[probe],timeout=180)
    valid=("ATLAS937 USE CAAT05 failures=0" in log and "ATLAS937 USE CAAT06 failures=0" in log and
           "ATLAS937 RETAIN CAAT05 failures=0" in log and (folder/"atlas-return.zds").exists())
    results["hub"]={"passed":valid,"events":[s for s in log.splitlines() if "ATLAS937" in s]}
    if valid:
        other=out/"reload";other.mkdir(exist_ok=True)
        (other/"atlas-return.zds").write_bytes((folder/"atlas-return.zds").read_bytes())
        text=run(game,other,["-loadgame","atlas-return.zds"],"wait 105; netevent atlas_saved; wait 10; quit",[probe])
        results["reload"]={"passed":"ATLAS937 RETAIN CAAT05 failures=0" in text,"events":[s for s in text.splitlines() if "ATLAS937" in s]}
    (out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
    if not all(r["passed"] for r in results.values()):raise SystemExit(1)


if __name__=="__main__":main()
