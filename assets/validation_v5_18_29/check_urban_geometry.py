"""Audit facing, finite street masses and collision space in the shipped UDMF sectors."""
import argparse
from collections import defaultdict
from itertools import combinations
import json
import math
from pathlib import Path
import zipfile

from check_urban_houses import blocks, HUB_NAME, PLAYER_TYPES, ROOT, street_name, textmap, things
import sys
sys.path.insert(0, str(ROOT / "build/atlas-lib"))
from shapely import build_area, prepare, STRtree
from shapely.geometry import MultiLineString, Point, box

# The maximum normal size is 2.4 m. ActorRadius is 16 * height / 1.8.
RADIUS = 16 * 2.4 / 1.8


def collision(source):
    vertices = [(float(r["x"]), float(r["y"])) for r in blocks(source, "vertex")]
    sides = [int(r["sector"]) for r in blocks(source,"sidedef")]
    sectors = [(float(r.get("heightfloor",0)),float(r.get("heightceiling",0))) for r in blocks(source,"sector")]
    borders = defaultdict(list)
    for line in blocks(source,"linedef"):
        a = sides[int(line["sidefront"])]
        b = sides[int(line["sideback"])] if int(line.get("sideback",-1)) >= 0 else -1
        if a == b:
            continue
        edge = (vertices[int(line["v1"])], vertices[int(line["v2"])])
        borders[a].append(edge)
        if b >= 0:
            borders[b].append(edge)
    shapes = [build_area(MultiLineString(borders[i])) for i in range(len(sectors))]
    prepare(shapes)
    index = STRtree(shapes)
    return sectors, shapes, index


def audit(source, name, portal_id):
    sectors, shapes, index = collision(source)
    rows = things(source)
    starts = defaultdict(list)
    for r in rows:
        if r["type"] in PLAYER_TYPES:
            starts[r["arg0"]].append((r["x"],r["y"],r["type"]))
    faults=[]
    def fail(unit, test, detail):
        faults.append((name,unit,test,detail))
    def floors(point):
        return [sectors[int(i)] for i in index.query(Point(point),predicate="intersects")]
    def clear(x,y):
        # Test the whole axis-aligned player box against wall sectors and the map boundary.
        area=box(x-RADIUS,y-RADIUS,x+RADIUS,y+RADIUS)
        physical=[]
        for i in index.query(area,predicate="intersects"):
            if sectors[int(i)][0]>24 or sectors[int(i)][1]<76:continue
            if shapes[int(i)].covers(area):return True
            physical.append(shapes[int(i)].intersection(area).area)
        return sum(physical)>=area.area-.01
    for door in rows:
        if door["type"]!=portal_id:continue
        u,k=door["arg0"],door["arg1"]
        angle=math.radians(door["angle"]);dx,dy=math.cos(angle),math.sin(angle)
        def point(distance):
            return (door["x"]+dx*distance,door["y"]+dy*distance)
        if not k and not any(120<=floor<ceiling for floor,ceiling in floors(point(-48))):
            fail(u,"filled finite footprint",point(-48))
        # The normal use distance can vary for a narrow frontage.
        if not any(clear(*point(distance)) for distance in [34,28,40,48,54]):
            fail(u,"no clear use position on modeled face",point(34))
        items=starts[0 if k else 16+u]
        for x,y,player in items:
            if not clear(x,y):
                fail(u,"blocked cooperative start",(player,x,y))
        for (x,y,p),(xx,yy,q) in combinations(items,2):
            if max(abs(x-xx),abs(y-yy))<2*RADIUS:
                fail(u,"overlapping cooperative starts",(p,q))
    return faults


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path);parser.add_argument("report",type=Path)
    args=parser.parse_args()
    with zipfile.ZipFile(args.game) as pack:
        maps={Path(p).stem.upper():p for p in pack.namelist() if p.lower().startswith("maps/") and p.lower().endswith(".wad")}
        hubs=[n for n in maps if HUB_NAME.fullmatch(n)]
        if not hubs:raise ValueError("No urban home map in package")
        sheets={int(HUB_NAME.fullmatch(n)[1]) for n in hubs}
        data=json.loads((ROOT/"assets/campaign/URBAN_HOUSES.json").read_bytes())
        faults=[]
        for n in sorted([street_name(s) for s in sheets]+hubs):
            faults.extend(audit(textmap(pack.read(maps[n])),n,data["portal_editor"]))
    result={"checked_hubs":len(hubs),"streets":len(sheets),"player_radius":RADIUS,"faults":faults}
    args.report.parent.mkdir(exist_ok=True,parents=True)
    args.report.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(f"{len(hubs)} houses and {len(sheets)} streets. {len(faults)} collision or frontage discrepancies.")
    if faults:raise SystemExit(1)


if __name__=="__main__":
    main()
