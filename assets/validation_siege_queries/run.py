"""Measure a named siege subsystem on Windows using native Vulkan presentation."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "assets/validation_troop_performance"))
import compare
from switches import instrument

LANDMARKS = {"mansion": "MAP01", "sewers": "MAP02"}
ADDITIONAL_COHORTS = ("115", "130", "145", "190", "205", "220", "499", "500", "550", "600")
START = 3920


def replace_once(source, anchor, new):
    if source.count(anchor) != 1:
        raise ValueError(f"Expected exactly one location for {anchor!r}")
    return source.replace(anchor, new)


def observer_source(script, args, spec, count):
    if args.case in LANDMARKS:
        start = script.index("        int gate = 3;")
        end = script.index("        players[0].camera = View;", start)
        placement = "        View.SetOrigin(user.Pos+(0,0,user.player.viewheight),false);View.Angle=user.Angle;View.Pitch=0;\n"
        script = script[:start] + placement + script[end:]
    after = []
    if args.state:
        snapshot = (HERE / "state.zs").read_text(encoding="utf8")
        script = replace_once(script, "int Age;", "int Age;\n" + snapshot)
        after.append("StateSnapshot();")
    if args.save:
        after.append("level.ExecuteSpecial(15,players[0].mo,null,false);")
    if after:
        ending = "if(step==Span-1){Mark(views[index],false);if(index==%d){%s}}"
        script = replace_once(script, "if (step == Span-1) Mark(views[index],false);",
                              ending % (len(args.views)-1, "".join(after)))
    parked = spec.get("park_thinkers")
    if parked or spec.get("pause_inventory"):
        actor_type = parked or "Inventory"
        eligible = "true" if parked else "Inventory(item).Owner!=null"
        parking = f"""
        if(step==35)
        {{
            Mark(views[index],true);
            Array<Thinker> selected;
            let it=ThinkerIterator.Create("{actor_type}");
            Thinker item;
            while((item=it.Next())!=null)if({eligible})selected.Push(item);
            for(int i=0;i<selected.Size();i++)selected[i].ChangeStatNum(Thinker.STAT_FIRST_THINKING-2);
            Console.Printf("Q1010 parked %d",selected.Size());
        }}"""
        script = replace_once(script, "if (step == 35) Mark(views[index],true);", parking)
    if count:
        emit = f"""if(!start){{
            let counts=CaelumPopulationState.Get();
            for(int i=0;i<{count};i++)Console.Printf("Q1010 %d %d",i,counts.QueryCounts[i]);
        }}
        """
        script = replace_once(script, 'Console.Printf("T985', emit+'Console.Printf("T985')
    return script


def patch_sources(read, archive, spec, metrics, overrides, window):
    sources = dict(overrides)
    for path, owner, method, result, *parent in spec.get("methods", []):
        source = sources.get(path) or read(path)
        inherited = parent[0] if parent else ""
        sources[path] = instrument(source, owner, method, f"if(level.time>={START}){{{inherited} return {result};}}")
    if metrics:
        path = "caelum/actors/CaelumPopulationState.zs"
        fields = f"""
    transient int QueryCounts[{len(metrics)}];
    static bool QueryHit(int n)
    {{
        if(level.time>={START} && level.time<{START+window})
        {{
            let owner=CaelumMassAIScheduler(EventHandler.Find("CaelumMassAIScheduler"));
            if(owner!=null && owner.Population!=null)owner.Population.QueryCounts[n]++;
        }}
        return true;
    }}
    """
        source = sources.get(path) or read(path)
        sources[path] = replace_once(source, "int Revision, LivingCombatants;", fields+"int Revision, LivingCombatants;")
    for n, (path, owner, method, *edit) in enumerate(metrics):
        source = sources.get(path) or read(path)
        hit = f"CaelumPopulationState.QueryHit({n})"
        if edit:
            anchor, replacement = edit
            sources[path] = replace_once(source, anchor, replacement.replace("@", hit))
        else:
            sources[path] = instrument(source, owner, method, hit + ";")
    for path, contents in sorted(sources.items()):
        archive.writestr(path, contents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("game", "fixtures", "layer", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("experiments", nargs="+", help="Experiment names from experiments.json, or all")
    parser.add_argument("--repeat", type=int, default=1, help="Independent run number")
    parser.add_argument("--window", type=int, default=300)
    parser.add_argument("--case", choices=["full","peace","60","100","160","400","650","800",*ADDITIONAL_COHORTS,*LANDMARKS], default="full")
    parser.add_argument("--views", type=int, choices=(0,1,2), nargs="+", default=[0])
    parser.add_argument("--candidate", type=Path, help="Directory of replacement runtime ZScript sources")
    parser.add_argument("--save", action="store_true", help="Request a native autosave after the last marker")
    parser.add_argument("--counters", action="store_true", help="Count query calls in an independent, unscored run")
    parser.add_argument("--native-profile", action="store_true", help="Sample profilethinkers after the final timing window")
    parser.add_argument("--state", action="store_true", help="Capture individual gameplay state after the final marker")
    parser.add_argument("--priority", action="store_true", help="Use an already reserved sequence of GPU trials")
    parser.add_argument("--label", default="", help="Distinguish packaged releases in a common output directory")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]*",args.label) or min(args.repeat,args.window)<1:
        parser.error("Invalid run label, repeat or window")
    if args.counters and (args.case!="full" or args.views!=[0]):
        parser.error("Query counts use the full checkpoint and a single front view")
    if args.candidate and not args.candidate.is_dir():
        parser.error("Candidate source directory does not exist")
    catalog = json.loads((HERE / "experiments.json").read_bytes())
    jobs = [(name,args.repeat) for name in args.experiments]
    if args.experiments == ["all"]:
        names = [name for name in catalog if name!="control"]
        random.Random(428).shuffle(names)
        jobs = []
        for i,name in enumerate(names):
            if i%9==0:
                jobs.append(("control",args.repeat+i//9))
            jobs.append((name,args.repeat))
    if any(name not in catalog for name, _ in jobs):
        parser.error("Unknown experiment in requested list")
    metrics = json.loads((HERE/"metrics.json").read_bytes()) if args.counters else []
    overrides = {}
    if args.candidate:
        overrides = {p.relative_to(args.candidate).as_posix():p.read_text(encoding="utf8") for p in sorted(args.candidate.rglob("*.zs"))}
    tail = ["wait 16"] if args.save else []
    if args.native_profile:
        tail.extend(f"echo Q1010_PROFILE_{i}; profilethinkers -t; wait 19" for i in range(12))
    compare.CASES.update(dict.fromkeys(LANDMARKS))
    compare.CASES.update({size:"matched-"+size for size in ADDITIONAL_COHORTS})
    compare.FIXTURES = args.fixtures.resolve()
    compare.DEFAULT_LAYER = args.layer.resolve()
    output = args.output.resolve()
    for name, repeat in jobs:
        spec = catalog[name]
        tags = [name, "state" if args.state else "", args.label, "counts" if metrics else "", "candidate" if overrides else ""]
        stage = "-".join(tag for tag in tags if tag)
        request = {"switch":spec,"case":args.case,"repeat":repeat,"views":args.views,"window":args.window,
                   "state":args.state,"save":args.save,"profiler":args.native_profile,"metrics":metrics,
                   "overrides":{k:hashlib.sha256(v.encode()).hexdigest() for k,v in overrides.items()}}
        folder = output / f"{stage}-{args.case}-r{repeat}"
        folder.mkdir(parents=True,exist_ok=True)
        receipt = folder/"run-request.json"
        if receipt.exists() and json.loads(receipt.read_bytes())!=request:
            raise ValueError(f"Choose a fresh output directory for different settings: {folder}")
        if not receipt.exists() and not (folder/"summary.json").exists():
            receipt.write_text(json.dumps(request,indent=2)+"\n",encoding="utf8")
        while (output.parent/"priority.active").exists() and not (args.priority or metrics or args.native_profile or overrides):
            time.sleep(2)
        while compare.active_engines():
            time.sleep(2)
        compare.run_case(args.game.resolve(),stage,args.case,repeat,output,args.window,
                         patches=lambda read,z:patch_sources(read,z,spec,metrics,overrides,args.window),
                         camera_order=args.views, render_commands=spec.get("commands",""),
                         after_commands="; ".join(tail), observer=lambda s:observer_source(s,args,spec,len(metrics)),
                         sound=spec.get("sound",False),map_name=LANDMARKS.get(args.case,"MAP03"),
                         allow_drift=bool(spec.get("methods") or spec.get("park_thinkers") or spec.get("pause_inventory")))


if __name__ == "__main__":
    main()
