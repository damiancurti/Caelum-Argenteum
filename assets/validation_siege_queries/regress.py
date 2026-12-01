"""Run private functional checks against the packaged game and matched native saves."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/"assets/validation_troop_performance"))
import compare


def overlay(path, name, script):
    with ZipFile(path, "x") as z:
        z.writestr(ZipInfo("ZSCRIPT"), 'version "4.14.2"\n' + script)
        z.writestr(ZipInfo("MAPINFO"), 'gameinfo {AddEventHandlers="'+name+'"}')


def native(game, directory, addons, entry, commands, expected):
    directory.mkdir(parents=True, exist_ok=True)
    log = directory / "engine.log"
    if log.exists():
        raise ValueError(f"Choose a fresh directory for native verification: {directory}")
    config = directory/"native.ini"
    config.write_text(compare.CONFIG,encoding="utf8")
    cfg = directory/"checks.cfg"
    cfg.write_text("wait 14; "+commands+"; wait 12; quit\n",encoding="utf8")
    cmd = [str(compare.ENGINE),"-iwad",str(game),"-file",*map(str,addons),"-noautoload","-nosound",
           "-rngseed","428","-window","-width","1280","-height","720","-config",str(config),
           "-savedir",str(directory),"+logfile",str(log),*entry,"+exec",str(cfg)]
    compare.keep_display_on()
    try:
        rc = compare.run_private(cmd,directory,log,time.monotonic()+200)
    finally:
        compare.release_display()
    text = log.read_text(encoding="utf8",errors="replace")
    lines = [line for line in text.splitlines() if re.search(expected,line)]
    if rc or not lines or re.search(r"^(?:CA428|CA413|PART1010) FAIL\b|VM execution aborted|Script error,",text,re.M):
        raise RuntimeError(f"Functional check failed in {directory}; matching lines: {lines}")
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("pairs",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--releases",nargs=2,default=("v56","v57"),metavar=("BEFORE","AFTER"))
    args = parser.parse_args()
    game, pairs, out = (p.resolve() for p in (args.game,args.pairs,args.out))
    if compare.active_engines():
        raise RuntimeError("Wait for exclusive native test access")
    out.mkdir(parents=True,exist_ok=True)
    for fixture in ("validation_5103","validation_581"):
        subprocess.run([sys.executable,str(ROOT/"assets"/fixture/"prepare.py")],check=True)
    vision = ROOT/"build/issue428/current/checks.pk3"
    altitude = ROOT/"build/issue413/checks.pk3"
    parts = out/"parts.pk3"
    overlay(parts,"Query1010PartChecks",(HERE/"native-parts.zs").read_text(encoding="utf8"))
    results = {}
    tests = [
        ("perception_reports",[vision],"CA428A","netevent ca428_seed; wait 1200",r"CA428 RESULT reports complete passes=\d+ failures=0"),
        ("perception_help",[vision],"CA428A","netevent ca428_help; wait 40",r"CA428 RESULT help complete passes=\d+ failures=0"),
        ("perception_orders",[vision],"CA428A","netevent ca428_auto; wait 190",r"CA428 RESULT automatic complete passes=\d+ failures=0"),
        ("altitude",[altitude],"CAA413","netevent ca413_suite; wait 60",r"CA413 RESULT passed=\d+ failed=0"),
        ("part_contact",[altitude,parts],"CAA413","netevent ca1010_parts; wait 25",r"PART1010 RESULT passes=6 failures=0")]
    problems = {}
    for name, addons, map_name, command, expected in tests:
        try:
            results[name] = native(game,out/name,addons,["+map",map_name],command,expected)
        except (RuntimeError,ValueError) as exc:
            problems[name]=str(exc)
    snapshot = []
    resume = out/"resume.pk3"
    overlay(resume,"Query1010Resume",'''class Query1010Resume : StaticEventHandler {
        int age;bool resumed;
        override void WorldLoaded(WorldEvent e){age=0;resumed=e.IsSaveGame;}
        override void WorldTick(){if(++age==35){let p=CaelumPopulationState.Get();
            Console.Printf("RESUME1010 %s %d %d %d",level.MapName,resumed,level.time,p!=null?p.LivingCombatants:-1);}}
    }''')
    for version in args.releases:
        source = pairs/f"control-state-{version}-full-r1"
        state = [l for l in (source/"engine.log").read_text(encoding="utf8").splitlines() if l.startswith("STATE1010")]
        if not state or state[0]!="STATE1010 tic 4888" or state[-1]!="STATE1010 end":
            raise ValueError(f"Incomplete snapshot in {source}")
        snapshot.append(state)
        save = next(source.glob("auto*.zds"))
        with ZipFile(save) as z:
            globals_ = json.loads(z.read("globals.json"))
            saved_tic = globals_["leveltime"]
        directory = out/f"reload-{version}"
        directory.mkdir(exist_ok=True)
        shutil.copyfile(save,directory/"resume.zds")
        try:
            events = native(game,directory,[source/"bootstrap.pk3",source/"diagnostic.pk3",resume],
                            ["-loadgame","resume.zds"],"wait 80",r"^RESUME1010 MAP03 1 \d+ \d+$")
            _,_,_,tick,count = events[-1].split()
            if int(tick)<=saved_tic or int(count)<1:raise RuntimeError("World did not advance after reload")
            results["reload-"+version]={"saved_tic":saved_tic,"native_message":events[-1]}
        except (RuntimeError,ValueError) as exc:
            problems["reload-"+version]=str(exc)
    if snapshot[0]!=snapshot[1]:problems["equivalence"]="Individual fixed-tic snapshots differ"
    results["fixed_tic"]={"tic":4888,"lines_per_snapshot":[len(s) for s in snapshot],
                          "sha256":[hashlib.sha256("\n".join(s).encode()).hexdigest() for s in snapshot]}
    results["failures"]=problems
    (out/"gameplay.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf8")
    if problems:raise SystemExit(str(problems))


if __name__=="__main__":
    main()
