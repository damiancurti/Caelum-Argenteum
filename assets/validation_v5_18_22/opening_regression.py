"""Repeat the established extraction, Zupay retreat and siege-front checks on the standalone game."""
import argparse
import json
from pathlib import Path
import sys
import zipfile
from run_layouts import ROOT,run

HERE=ROOT/"assets/validation_v5_16_2"
sys.path.insert(0,str(HERE))
from run_escorts import paths


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("game","out"):parser.add_argument(key,type=Path)
    parser.add_argument("--only",choices=("escort","boss","siege"))
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    for kind in (["escort","boss","siege"] if not args.only else [args.only]):
        folder=out/kind;folder.mkdir(exist_ok=True)
        if kind=="escort":
            code='version "4.14.2"\n'+paths()[0].decode()+'\n'+(HERE/'escort_probe.zs').read_text("utf8")
            handler="CA454EscortProbe";maps="MAP02";cmd="";success="CA454 ESCORT PASS all_four";limit=2400
        elif kind=="boss":
            code='version "4.14.2"\n'+(HERE/'boss_probe.zs').read_text("utf8")
            handler="CA454BossProbe";maps="MAP02";cmd="wait 150; netevent ca454_probe; wait 2100; netevent ca454_boss_report; wait 5; quit"
            success="CA454 BOSS PASS";limit=150
        else:
            code='version "4.14.2"\n'+(HERE/'barracas_front_probe.zs').read_text("utf8")
            handler="CA454FrontProbe";maps="MAP03";cmd="wait 160; netevent ca454_front_start; wait 70; quit"
            success="CA454 FRONT POLICY PASS";limit=210
        probe=folder/"opening.pk3"
        with zipfile.ZipFile(probe,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("ZSCRIPT",code);info=f'gameinfo {{ AddEventHandlers="{handler}" }}\n'
            if kind=="siege":info+="DoomEdNums {31050=CA454FrontCity}\n"
            z.writestr("MAPINFO",info)
        try:
            log=run(args.game.resolve(),folder,["+map",maps],cmd,[probe],timeout=limit,until=success)
            lines=[s for s in log.splitlines() if "CA454" in s and ("PASS" in s or "FAIL" in s)]
            status={"passed":success in log and not any("FAIL" in s for s in lines),"events":lines}
        except Exception as exc:status={"passed":False,"error":str(exc)}
        (folder/"result.json").write_text(json.dumps(status,indent=2)+"\n")
        if not status["passed"]:raise SystemExit(1)


if __name__=="__main__":main()
