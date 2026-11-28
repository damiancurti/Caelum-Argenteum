"""Check the preserved city entrances and all three lunar transitions through the real travel service."""
import argparse
import json
from pathlib import Path
import zipfile
from run_layouts import run


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("game",type=Path);parser.add_argument("out",type=Path)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(exist_ok=True,parents=True);game=args.game.resolve()
    here=Path(__file__).parent;probe=out/"travel.pk3"
    with zipfile.ZipFile(probe,"w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+(here/"check_sites.zs").read_text("utf8")+'\n'+(here/"check_travel.zs").read_text("utf8"))
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="Atlas937Sites","Atlas937TravelCheck" }\n')
    cases={
        "barracas":("MAP03",["atlas_core","atlas_go 0"],["MAP03","CABARRAS","MAP03"]),
        "buenos-aires":("CABAIRES",["atlas_core","atlas_go 2"],["CABAIRES","CABAPLAN","CABAIRES"]),
        "moon":("CAAT78",["atlas_board 1","atlas_sites","atlas_go 1","atlas_go 1","atlas_eligible","atlas_go 1","atlas_go 2"],
                            ["CAAT78","CAAT79","CAAT80","CAAT79","CAAT78"])
    }
    results={}
    for label,(name,events,maps) in cases.items():
        commands="wait 120; "+"; wait 140; ".join("netevent "+s for s in events)+"; wait 150; quit"
        text=run(game,out/label,["+map",name],commands,[probe],timeout=200)
        native=[s.split(" - ",1)[0] for s in text.splitlines() if " - " in s and s.split(" - ",1)[0] in maps]
        marks=[s for s in text.splitlines() if "ATLAS937 TRAVEL " in s]
        results[label]={"maps":native,"events":marks,"passed":native==maps and bool(marks) and all(" PASS " in s for s in marks)}
        (out/"results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    if not all(s["passed"] for s in results.values()):raise SystemExit(1)


if __name__=="__main__":main()
