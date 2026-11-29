"""Exercise both ends of a core house water transaction and Justice using a private GZDoom session."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile

from check_urban_travel import ROOT, SETUP, USE, aim, run, schedule

HERE=Path(__file__).resolve().parent
JUSTICE="netevent urban952_justice"


def fixture(out):
    archive=out/"services.pk3"
    code='version "4.14.2"\n'+(HERE/"urban_house_probe.zs").read_text("utf8")+"\n"+(HERE/"urban_service_probe.zs").read_text("utf8")
    with zipfile.ZipFile(archive,"w") as z:
        for name,text in {"ZSCRIPT":code,"MAPINFO":'gameinfo { AddEventHandlers = "UrbanHouseReview", "UrbanServiceReview" }\n'}.items():
            z.writestr(zipfile.ZipInfo(name,(1980,1,1,0,0,0)),text.encode("utf8"))
    return archive


def verify(log, expected):
    entries=re.findall(r"^SERVICE952 (PASS|FAIL) (.+?) map=(\w+)\s*$",log,re.M)
    actual=Counter((label,mapname) for state,label,mapname in entries if state=="PASS")
    if any(state=="FAIL" for state,_,_ in entries) or actual!=Counter(expected):
        raise ValueError(f"Missing or failed services: {entries}, expected {expected}")
    return [[label,mapname] for _,label,mapname in entries]


def pair(name):
    return [("justice paired",name),("justice returned",name)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--prepare-only",action="store_true")
    parser.add_argument("--native-save",type=Path,help="Optional native historical hub containing CABAIRES and CABAPLAN.")
    parser.add_argument("--save-addon",type=Path,action="append",default=[],help="Original diagnostic add-on if referenced by a private save.")
    args=parser.parse_args()
    game=args.game.resolve(strict=True)
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    probe=fixture(out)
    if args.prepare_only:
        print(probe)
        return
    first,second="UH84000","UH84001"
    fresh=out/"fresh"
    result={"fresh":[],"reload":[]}
    with game.open("rb") as stream:
        result["game_sha256"]=hashlib.file_digest(stream,"sha256").hexdigest()
    try:
        fresh_events=[(95,SETUP),(105,JUSTICE),(115,aim(84,0)),(125,USE),
                      (260,"netevent urban952_water 160 1"),(270,JUSTICE),
                      (280,"save watercheck"),(305,"quit")]
        log=run(game,fresh,["+map","CABAIRES"],schedule(fresh_events),[probe],timeout=110)
        result["fresh"]=verify(log,pair("CABAIRES")+[("reachable sink",first),("filled from sink",first),
                             ("shared saved reserve",first)]+pair(first))
        slot=fresh/"watercheck.zds"
        with zipfile.ZipFile(slot) as z:
            if not {"cabaires.map.json","uh84000.map.json"} <= set(n.lower() for n in z.namelist()):
                raise ValueError("Both maps must survive in the water checkpoint")
        reload=out/"reload";reload.mkdir(parents=True,exist_ok=True);shutil.copyfile(slot,reload/slot.name)
        events=[(65,"netevent urban952_water 160 0"),(75,aim(84,0,True)),(85,USE),
                (210,aim(84,1)),(220,USE),(360,"netevent urban952_water 161 0"),(380,"quit")]
        log=run(game,reload,["-loadgame",slot.name],schedule(events),[probe],timeout=110)
        result["reload"]=verify(log,[("reachable sink",first),("shared saved reserve",first),
                                    ("reachable sink",second),("separate reserve",second)])
        if args.native_save:
            sys.path.insert(0,str(game.parent))
            from atlas_save_compat import overlay_for
            native=out/"legacy";native.mkdir(parents=True,exist_ok=True)
            save=native/"legacy.zds";shutil.copyfile(args.native_save,save)
            compat=overlay_for(save,game,native/"compat")
            if compat is None:
                raise ValueError("Historical fixture does not select legacy geometry")
            probes=[p.resolve(strict=True) for p in args.save_addon]+[compat,probe]
            # Enter the serialized prior CABAIRES in the same hub, preserving its native furniture.
            log=run(game,native,["-loadgame",save.name],schedule([(75,"changemap CABAIRES"),
                      (225,"netevent urban952_water 160 1"),(240,JUSTICE),(270,"quit")]),probes,timeout=100)
            result["historical"]=verify(log,[("reachable sink","CABAIRES"),("filled from sink","CABAIRES"),
                                     ("shared saved reserve","CABAIRES")]+pair("CABAIRES"))
    except Exception as err:
        result["error"]=str(err)
        raise
    finally:
        (out/"services.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
