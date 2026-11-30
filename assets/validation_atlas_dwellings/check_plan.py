"""Verify each new doorway against the original PDF and both identified streets one roof at a time."""
import argparse
import json
import math
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"build/atlas-lib"),str(ROOT/"assets/generators"),str(ROOT/"assets/validation_v5_18_29")]
from shapely.geometry import Point,Polygon
from read_campaign_plans import read
from check_urban_houses import things,textmap


def matches(all_options):
    owner={}
    def place(door,visited):
        for roof in all_options[door]:
            if roof in visited:continue
            visited.add(roof)
            if roof not in owner or place(owner[roof],visited):
                owner[roof]=door
                return True
        return False
    return all(place(door,set()) for door in all_options)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    plans=read(ROOT)
    catalog=json.loads((ROOT/"assets/campaign/ATLAS_LAYOUTS.json").read_bytes())
    policy=json.loads((ROOT/"assets/campaign/URBAN_HOUSES.json").read_bytes())
    changed=[];sample={};checked=0
    with zipfile.ZipFile(args.previous) as prior:
        for name,meta in catalog.items():
            sheet=meta["sheet"];p=plans[sheet];member=f"maps/{name}.wad"
            old=prior.read(member);new=(ROOT/"src"/member).read_bytes()
            if old==new:continue
            changed.append(sheet)
            previous={r["arg0"] for r in things(textmap(old)) if r["type"]==policy["portal_editor"]}
            roofs=[Polygon(points).buffer(.08) for points in p["house_roofs"] if len(set(points))>=3]
            other=[Polygon(points).buffer(-.08) for points in p["other_buildings"] if len(set(points))>=3]
            options={}
            for r in things(textmap(new)):
                if r["type"]!=policy["portal_editor"]:continue
                if r["arg0"] in previous and sheet not in (55,56):continue
                angle=math.radians(r["angle"])
                spot=Point((r["x"]-48*math.cos(angle))/32,(r["y"]-48*math.sin(angle))/32)
                options[r["arg0"]]=[i for i,raw in enumerate(roofs) if raw.covers(spot)]
                if not options[r["arg0"]] or any(shape.covers(spot) for shape in other):
                    raise ValueError(f"{name} / {r['arg0']}: doorway behind the PDF's non-domestic geometry")
                if r["arg0"] not in previous:checked+=1
            if sheet in (55,56):
                assert len(roofs)==len(options)==13 and matches(options),name
                sample[name]={"distinct_original_residential_roofs":len(roofs),"different_hubs":len(options)}
        for sheet in (38,40,50,51,52,65,67,68,69,79,80):
            key=f"maps/CAAT{sheet:02}.wad";assert prior.read(key)==(ROOT/"src"/key).read_bytes(),key
    args.out.write_text(json.dumps({"checked_new_doors":checked,"changed_sheets":changed,"priority":sample,
        "byte_identical_named_narrative_sheets":[38,40,50,51,52,65,67,68,69,79,80]},indent=2)+"\n")
    print(f"{checked} new doors mounted on authored house roofs; the two reported maps match 26/26 individual roofs.")


if __name__=="__main__":main()
