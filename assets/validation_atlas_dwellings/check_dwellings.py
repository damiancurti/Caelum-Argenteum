"""Audit published saves, marker access, exterior mass and all numbered entrances against a release."""
import argparse
from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import re
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"assets/validation_v5_18_29"),str(ROOT/"assets/generators"),str(ROOT/"build/atlas-lib"),str(ROOT)]
from check_urban_geometry import audit,collision
from check_urban_houses import blocks,positions,textmap,things
from atlas_save_compat import textmap_md5
from shapely import union_all
from shapely.geometry import box


def collision_samples(geometry, x, y):
    sectors,faces,index=geometry
    def accessible(a,b):
        area=box(a-16,b-16,a+16,b+16)
        total=sum(faces[int(k)].intersection(area).area for k in index.query(area,predicate="intersects")
                  if sectors[int(k)][0]<=24 and sectors[int(k)][1]-sectors[int(k)][0]>=64)
        return total>=area.area-.01
    return {(dx,dy) for dx,dy in ((0,0),(-40,0),(40,0),(0,-40),(0,40),(-28,-28),(28,28),(-28,28),(28,-28)) if accessible(x+dx,y+dy)}


def gates(source, geometry):
    tagged=defaultdict(list)
    for i,sector in enumerate(blocks(source,"sector")):
        tag=int(sector.get("id",0))
        if 9370<=tag<=9378:tagged[tag].append(geometry[1][i])
    return {tag:union_all(parts) for tag,parts in tagged.items()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous_game",type=Path)
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    policy=json.loads((ROOT/"assets/campaign/URBAN_HOUSES.json").read_bytes())
    portal=policy["portal_editor"];man=json.loads((ROOT/"assets/campaign/ATLAS_LAYOUTS.json").read_bytes())
    archive=ROOT/"assets/campaign/atlas_dwellings_5_18_41.zip"
    issues=[];counts=Counter();result={};max_gate_rounding=0
    declarations=(ROOT/"src/caelum/data/urban_houses.mapinfo").read_text("utf8")
    model=(ROOT/"src/models/caelum/siege/ca_framed_house_door.obj").read_text("utf8")
    assert "ca_framed_house_door.obj" in (ROOT/"src/MODELDEF").read_text("utf8").split("Model CaelumUrbanHousePortal",1)[1].split("}",1)[0]
    verts=[list(map(float,l.split()[1:])) for l in model.splitlines() if l.startswith("v ")]
    assert max(v[2] for v in verts)-min(v[2] for v in verts)>=2*policy["door_casing"]["outer_depth"]
    with zipfile.ZipFile(args.previous_game) as old,zipfile.ZipFile(archive) as legacy:
        sums=json.loads(legacy.read("checksums.json"))
        for name,meta in man.items():
            file=f"maps/{name}.wad";previous=old.read(file);current=(ROOT/"src"/file).read_bytes()
            sheet=meta["sheet"]
            changed=previous!=current
            if changed:
                assert sums[name]==textmap_md5(previous) and legacy.read(file)==previous
            scope=policy["additional_house_roofs"]
            allowed=sheet in scope["settled_landscapes"] or str(sheet) in scope["mixed_site_landmarks"]
            if not allowed:assert not changed, f"{name}: non-residential or already complete geometry changed"
            prior=textmap(previous);now=textmap(current)
            old_things=things(prior);new_things=things(now)
            doors={v["arg0"]:v for v in new_things if v["type"]==portal}
            old_doors={v["arg0"]:v for v in old_things if v["type"]==portal}
            assert len(doors)==meta.get("urban_hubs",0) and sorted(doors)==list(range(len(doors))),name
            assert len(doors)==sum(v["type"]==portal for v in new_things)
            old_objects=Counter(tuple(sorted(v.items())) for v in blocks(prior,"thing"))
            new_objects=Counter(tuple(sorted(v.items())) for v in blocks(now,"thing"))
            assert not (old_objects-new_objects),f"{name}: original marker, service, return or actor moved"
            assert sum((new_objects-old_objects).values())==9*(len(doors)-len(old_doors)),name
            if not meta.get("doors"):assert "special=249;" not in now,name
            expected_controls=sum(13000<=int(s.get("id",0))<14000 for s in blocks(prior,"sector"))
            if changed:
                og=collision(prior);ng=collision(now)
                original=gates(prior,og);current_gates=gates(now,ng)
                assert original.keys()==current_gates.keys(),name
                for tag in original:
                    # Removing adjacent doorway sectors can remove redundant vertices
                    # along a slanted gate edge. UDMF vertices use integer map units.
                    delta=original[tag].hausdorff_distance(current_gates[tag])
                    max_gate_rounding=max(max_gate_rounding,delta)
                    if delta>math.sqrt(.5):issues.append((name,"puzzle gate boundary",tag,round(delta,4)))
                counts["preserved_puzzle_gate_surfaces"]+=len(original)
                services=[v for v in old_things if 31970<=v["type"]<=31976 or v["type"] in (18004,18007,30987)]
                for actor in services:
                    x,y=actor["x"],actor["y"]
                    if collision_samples(og,x,y) and not collision_samples(ng,x,y):
                        issues.append((name,"lost service/marker approach",actor["type"],x,y))
                counts["marker_and_service_approaches"]+=len(services)
                issues.extend(audit(now,name,portal))
            for unit,door in doors.items():
                assert door["arg1"]==0 and door["arg2"]==sheet
                hub=f"UH{sheet:02}{unit:03}";home=f"maps/{hub}.wad"
                assert f"map {hub} " in declarations
                inside=(ROOT/"src"/home).read_bytes()
                if unit in old_doors:
                    assert old.read(home)==inside and old_doors[unit]==door,(name,unit)
                    counts["published_atlas_interiors_unchanged"]+=1
                else:
                    source=textmap(inside);objects=things(source)
                    matching=[(r["arg0"],r["arg1"],r["arg2"]) for r in objects if r["type"]==portal]
                    assert matching==[(unit,1,sheet)]
                    positions(objects,0);positions(new_things,unit+16)
                    issues.extend(audit(source,hub,portal))
                    counts["added_home_pairs"]+=1
            result[name]={"published":len(old_doors),"current":len(doors),"same_street_bytes":not changed,
                          "previous_native_panel_sectors":expected_controls,"current_local_door_controls":meta.get("doors",0)}
            print(name,len(old_doors),len(doors),len(issues),flush=True)
        for member in old.namelist():
            if not re.fullmatch(r"maps/[^/]+\.wad",member,re.I):continue
            name=Path(member).stem.upper()
            if name.startswith("UH84"):
                assert old.read(member)==(ROOT/"src"/member).read_bytes(),name
                counts["original_buenos_aires_core_hubs_unchanged"]+=1
            if name in man or re.fullmatch(r"UH\d{5}",name):continue
            assert old.read(member)==(ROOT/"src"/member).read_bytes(),name
            counts["protected_other_maps_unchanged"]+=1
        assert set(sums)=={name for name in man if (ROOT/f"src/maps/{name}.wad").read_bytes()!=old.read(f"maps/{name}.wad")}
    report={"maps":result,"counts":dict(counts),"largest_puzzle_boundary_rounding_mu":round(max_gate_rounding,4),"defects":issues}
    args.report.parent.mkdir(exist_ok=True,parents=True)
    args.report.write_text(json.dumps(report,indent=2)+"\n")
    if issues:raise ValueError(f"Found {len(issues)} issues: {issues[:8]}")


if __name__=="__main__":main()
