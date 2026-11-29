"""Query native GZDoom sectors across atlas maps and compare them with the shipped UDMF."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "assets/validation_urban_door_visibility"),
                str(ROOT / "assets/validation_v5_18_29"), str(ROOT / "build/atlas-lib")]
from check_street_views import ENGINE, run_private
from check_urban_houses import blocks, textmap
from check_urban_geometry import collision
from shapely.geometry import Point


def fragment_code(points):
    code = ["class CaelumRiverFragmentProbe : Object {",
            " static void Sample(int label,double x,double y) {",
            "  let sector=level.PointInSector((x,y));",
            '  Console.Printf("ATLAS FRAGMENT %s %d %d",level.MapName,label,sector.Index()); }',
            " static void Check() {"]
    for name, rows in points.items():
        code.append(f'  if(level.MapName=="{name}") {{')
        for label,x,y in rows:
            code.append(f"   Sample({label},{x:.9f},{y:.9f});")
        code.append("  }")
    return "\n".join(code+[" }", "}"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("output", type=Path)
    maps=parser.add_mutually_exclusive_group()
    maps.add_argument("--maps", nargs="+")
    maps.add_argument("--group", choices=["baked","changed-water"])
    parser.add_argument("--overlay", type=Path, action="append", default=[])
    parser.add_argument("--save", action="store_true", help="Save at the reproduced Paraná position")
    parser.add_argument("--load", type=Path, help="Restore a native checkpoint at that position")
    parser.add_argument("--compare-grid", type=Path, help="Compare with an earlier run's grid.json")
    parser.add_argument("--require-correct", action="store_true", help="Fail on any floor/ceiling/tag mismatch")
    parser.add_argument("--read-log", type=Path, help="Audit an existing native log instead of starting GZDoom")
    args = parser.parse_args()
    if args.group=="baked":
        index=ROOT/"assets/campaign/spatial_nodes/index.json"
        args.maps=sorted(json.loads(index.read_bytes())["maps"])
    elif args.group=="changed-water":
        archive=ROOT/"assets/campaign/atlas_dwellings_5_18_41.zip"
        with zipfile.ZipFile(archive) as z:
            args.maps=sorted(Path(p).stem for p in z.namelist() if p.endswith(".wad")
                             and b"id=238;" in (ROOT/"src"/p).read_bytes())
    elif args.maps is None:
        args.maps=["CAAT19"]
    layouts = json.loads((ROOT/"assets/campaign/ATLAS_LAYOUTS.json").read_bytes())
    out = args.output.resolve()
    out.mkdir(exist_ok=True, parents=True)
    fixture = out / "probe.pk3"
    points=json.loads(Path(__file__).with_name("river_fragment_points.json").read_bytes())
    with zipfile.ZipFile(fixture,"w") as z:
        probe=Path(__file__).with_name("river_nodes.zs").read_text("utf8")
        z.writestr("ZSCRIPT",probe+"\n"+fragment_code(points))
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers = "CaelumRiverNodesProbe" }')
    config = out / "private.ini"
    config.write_text("[GlobalSettings]\nvid_fullscreen=false\ni_pauseinbackground=false\n"
                      "vid_activeinbackground=true\nvid_lowerinbackground=false\nsnd_mastervolume=0\n"
                      "vid_preferbackend=1\nvid_vsync=false\nvid_maxfps=60\n")
    commands = ["wait 30"]
    if args.load:
        commands += ["netevent ca_river_state", "wait 2"]
    for i,name in enumerate(args.maps):
        w,h = layouts[name]["metres"]
        if i: commands += [f"map {name}", "wait 16"]
        commands += [f"netevent ca_river_grid {w*16} {h*16}", "wait 2"]
    if args.save or args.load:
        if args.maps != ["CAAT19"]: raise ValueError("Checkpoint reproduction is specific to CAAT19")
        commands += ["netevent ca_river_drop -27422 -1589", "wait 24","netevent ca_river_state","wait 3"]
        if args.save: commands += ["save oldriver", "wait 14"]
    script = out / "grid.cfg"
    script.write_text("; ".join(commands+["quit"])+"\n")
    entry = ["+map",args.maps[0]]
    if args.load:
        shutil.copyfile(args.load,out/"input.zds")
        entry = ["-loadgame","input.zds"]
    log = args.read_log or out/"engine.log"
    command = [str(ENGINE),"-nosound","-noautoload","-iwad",str(args.game.resolve()),"-file",
               *[str(p.resolve()) for p in args.overlay],str(fixture),"-config",str(config),"-savedir",str(out),
               "-window","-width","640","-height","360","+logfile",str(log),*entry,"+exec",str(script)]
    if not args.read_log:
        code = run_private(command,out,log,time.monotonic()+45+12*len(args.maps))
        if code: raise RuntimeError(f"GZDoom returned {code}. See {log}")
    transcript=log.read_text(errors="replace")
    captures=dict()
    for name,y,row in re.findall(r"^ATLAS GRID (\w+) (\d+) ([0-9 ]+)$",transcript,re.M):
        captures.setdefault(name,{})[int(y)]=list(map(int,row.split()))
    fragments={(name,int(label)):int(sector) for name,label,sector in
               re.findall(r"^ATLAS FRAGMENT (\w+) (\d+) (\d+)$",transcript,re.M)}
    report={}
    for name in args.maps:
        rows=captures.get(name,{})
        if len(rows)!=34 or any(len(row)!=50 for row in rows.values()): raise ValueError(f"{name}: incomplete grid")
        member=f"maps/{name}.wad"
        for pkg in reversed([args.game,*args.overlay]):
            with zipfile.ZipFile(pkg) as z:
                if member not in z.namelist(): continue
                src=textmap(z.read(member))
                break
        else: raise ValueError(f"Cannot locate {member}")
        sectors,shapes,tree=collision(src)
        tags=[int(row.get("id",0)) for row in blocks(src,"sector")]
        w,h=layouts[name]["metres"]
        mismatches=[];wet=[];dry=[];false_wet=[];bank=[]
        for y,row in rows.items():
            for x,native in enumerate(row):
                pos=Point((-.5+(x+.5)/50)*w*32,(-.5+(y+.5)/34)*h*32)
                expected=list(map(int,tree.query(pos,predicate="intersects")))
                if not expected: continue
                where=50*y+x
                water={tags[k]==238 for k in expected}
                if water=={True}:
                    wet.append(where)
                    if tags[native]!=238: dry.append(where)
                elif water=={False}:
                    if tags[native]==238: false_wet.append(where)
                else:
                    bank.append(where)
                if not any((sectors[k],tags[k])==(sectors[native],tags[native]) for k in expected):
                    mismatches.append(where)
        fragment_errors=[]
        for label,x,y in points.get(name,[]):
            expected=set(map(int,tree.query(Point(x,y),predicate="intersects")))
            if fragments.get((name,label)) not in expected:
                fragment_errors.append(label)
        report[name]=dict(wet=wet,false_dry=dry,false_wet=false_wet,ambiguous_bank=bank,
                          wrong_floor_or_tag=mismatches,fragment_errors=fragment_errors)
        print(name, "wet",len(wet),"false dry",len(dry),"wrong floor/tag",len(mismatches),flush=True)
    (out/"grid.json").write_text(json.dumps(report,indent=2)+"\n")
    if args.compare_grid:
        previous=json.loads(args.compare_grid.read_bytes())
        delta={}
        for name,current in report.items():
            old=previous[name]
            correct_old_water=set(old["wet"])-set(old["false_dry"])
            correct_old_land=set(range(1700))-set(old["wet"])-set(old["false_wet"])-set(old["ambiguous_bank"])
            delta[name]=dict(dry_over_water=sorted(set(current["false_dry"])&correct_old_water),
                             water_over_land=sorted(set(current["false_wet"])&correct_old_land))
        (out/"regressions.json").write_text(json.dumps(delta,indent=2)+"\n")
    for row in transcript.splitlines():
        if row.startswith(("ATLAS PLAYER","ATLAS SWIMMER")): print(row)
    if args.load:
        players=re.findall(r"^ATLAS PLAYER CAAT19 (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (\d+) (-?[\d.]+) (\d+)$",transcript,re.M)
        if len(players)!=2 or any((float(x),float(y))!=(-27422,-1589) or float(z)>=0 or
                                 int(sector)!=20 or float(floor)!=-96 or int(water)!=3
                                 for x,y,z,sector,floor,water in players):
            raise ValueError("The restored idle player or later submerged player lost the native river sector")
        caimans=re.findall(r"^ATLAS SWIMMER CaelumWildCaiman (-?\d+) (-?\d+) (\d+) (-?[\d.]+) (\d+)$",transcript,re.M)
        if len(caimans)!=4 or {int(sector) for _,_,sector,_,_ in caimans}!={19,20} or any(
                float(floor)!=-96 or int(water)<1 for _,_,_,floor,water in caimans):
            raise ValueError("Both yacarés must remain in their native river sectors")
    if args.save and not (out/"oldriver.zds").is_file():
        raise ValueError("GZDoom did not produce the requested native checkpoint")
    if args.require_correct and any(x["wrong_floor_or_tag"] or x["fragment_errors"] for x in report.values()):
        raise ValueError("Native sectors differ from authored geometry. See grid.json.")


if __name__ == "__main__":
    main()
