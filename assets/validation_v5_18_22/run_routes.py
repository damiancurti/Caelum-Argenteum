"""Walk each route in GZDoom using native collision and record individual outcomes."""
import argparse
import json
from pathlib import Path
from run_layouts import run


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("game","routes","out"):parser.add_argument(name,type=Path)
    parser.add_argument("--first",type=int,default=3);parser.add_argument("--last",type=int,default=80)
    args=parser.parse_args()
    game=args.game.resolve();routes=args.routes.resolve();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    records=json.loads((routes/"routes.json").read_bytes())
    names=list(records)[args.first-3:args.last-2];results={}
    for i in range(0,len(names),8):
        group=names[i:i+8];folder=out/group[0]
        commands=[]
        for j,name in enumerate(group):
            if j:commands.append(f"map {name}")
            commands.append("wait 110")
        commands.append("quit")
        try:log=run(game,folder,["+map",group[0]],"; ".join(commands),[routes/"routes.pk3"],timeout=420)
        except RuntimeError as e:
            (out/"fatal.txt").write_text(str(e),encoding="utf8");raise
        for name in group:
            lines=[s for s in log.splitlines() if "ATLAS937" in s and name+" " in s]
            passed=len(lines)==1 and f"ATLAS937 WALK {name}" in lines[0] and f"crossings={records[name]['crossings']}" in lines[0]
            results[name]={"passed":passed,"events":lines}
        (out/"results.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf8")
    if not all(r["passed"] for r in results.values()):raise SystemExit(1)


if __name__=="__main__":main()
