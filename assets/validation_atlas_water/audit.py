"""Check every water sector, existing campaign volume, unchanged footprint and actor placement."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys
import zipfile

from routes import ROOT
from check_urban_geometry import collision
from check_urban_houses import blocks, textmap
from shapely import get_parts, line_merge, union_all
from shapely.geometry import LineString, box
sys.path.insert(0,str(ROOT/"assets/generators"))
from atlas_water import DATA
from generate_atlas_layouts import FIELD_DATA, lump, read


def inspect(old,new,name,plan):
    prior=list(blocks(old,"sector")); sectors=list(blocks(new,"sector"))
    lines=list(blocks(new,"linedef"))
    ids=[int(s.get("id",0)) for s in sectors]
    wet={i for i,tag in enumerate(ids) if tag==DATA["host_tag"]}
    original={i for i,s in enumerate(prior) if s.get("texturefloor")=="CVPL06" and s.get("heightfloor")=="-16"}
    _,oldshapes,_=collision(old); _,newshapes,_=collision(new)
    width,height=(plan[axis]*32/2 for axis in ("width","height"))
    playable=box(-width,-height,width,height)
    boundary=union_all([oldshapes[i] for i in original]).intersection(playable)
    present=union_all([newshapes[i] for i in wet]).intersection(playable)
    difference=boundary.symmetric_difference(present).area
    # The UDMF grid only has whole MU. Noding the new treads can split an old
    # oblique edge at a nearest-grid point. Neither side may move beyond one grid diagonal.
    grid_diagonal=math.sqrt(2)
    if not (present.covered_by(boundary.buffer(grid_diagonal)) and boundary.covered_by(present.buffer(grid_diagonal))):
        raise ValueError(f"{name}: shoreline moved further than UDMF grid rounding, area {difference} MU²")
    heights={int(sectors[i]["heightfloor"]) for i in wet}
    if not heights <= {-n for n in DATA["bed_depths_mu"]} or -16 not in heights:
        raise ValueError(f"{name}: unexpected depths {heights}")
    sources=[l for l in lines if l.get("special")=="160" and l.get("arg0")==str(DATA["host_tag"])]
    if len(sources)!=1 or sources[0].get("arg1")!="2":
        raise ValueError(f"{name}: missing native nonsolid liquid")
    faces=[int(s["sector"]) for s in blocks(new,"sidedef")]
    control=sectors[faces[int(sources[0]["sidefront"])]]
    marine=str(int(name[-2:])) in DATA["marine_sheets"] if name.startswith("CAAT") else False
    if (int(control["heightfloor"])!=-max(DATA["bed_depths_mu"]) or int(control["heightceiling"])!=DATA["surface_z_mu"] or
        int(control.get("user_ca_water_quality",0))!=(2 if marine else 0) or "user_ca_potable_water" in control):
        raise ValueError(f"{name}: invalid water control {control}")
    if list(blocks(old,"thing"))!=list(blocks(new,"thing")):
        raise ValueError(f"{name}: actor or return positions changed")
    vertices=[(int(v["x"]),int(v["y"])) for v in blocks(new,"vertex")]
    banks=[];shortcuts=[]
    for line in lines:
        if "sideback" not in line:continue
        a,b=(faces[int(line[k])] for k in ("sidefront","sideback"))
        if a not in wet and b not in wet:continue
        if a not in wet:a,b=b,a
        floor=int(sectors[a]["heightfloor"]);other=int(sectors[b]["heightfloor"])
        if b not in wet and 0<=other<=4:
            if floor!=-16:raise ValueError(f"{name}: missing shelf {floor}")
            banks.append(LineString([vertices[int(line["v1"])],vertices[int(line["v2"])]]))
        if b in wet and abs(other-floor)>DATA["shore_step_height_mu"]:
            length=math.dist(vertices[int(line["v1"])],vertices[int(line["v2"])])
            shortcuts.append(length)
    if max(shortcuts,default=0)>2 or not banks:raise ValueError(f"{name}: abrupt bed or missing bank {shortcuts[:3]}")
    bank=union_all(banks)
    swim=union_all([newshapes[i] for i in wet if int(sectors[i]["heightfloor"])<=-80]).intersection(playable).buffer(-22)
    bodies=[area for area in get_parts(present) if area.geom_type=="Polygon" and area.intersects(swim)]
    for area in bodies:
        shoreline=line_merge(area.boundary.intersection(bank))
        if max((piece.length for piece in get_parts(shoreline)),default=0)<44:
            raise ValueError(f"{name}: deep component without a player-width bank at {area.bounds}")
    return {"wet_sectors":len(wet),"swimmable_components":len(bodies),"depths_mu":sorted(-v for v in heights),"walkable_bank_edges":len(banks),
            "footprint_difference_mu2":round(difference,5),"water_area_mu2":round(boundary.area,1),
            "quality":"salt" if marine else "unidentified"}


def audit(game,candidate,archive):
    plans=read(ROOT)
    expected={lump(n) for n,p in plans.items() if n>=3 and n not in FIELD_DATA["submerged_destinations"] and any(s[0]=="water" for s in p["shapes"])}
    results={}; existing={}; inspected=0
    with zipfile.ZipFile(candidate) as changes,zipfile.ZipFile(archive) as old,zipfile.ZipFile(game) as release:
        affected={Path(k).stem for k in changes.namelist()}
        if expected!=affected:raise ValueError(f"Coverage discrepancy {expected^affected}")
        for name in sorted(expected):
            key=f"maps/{name}.wad"
            sheet=next(n for n in plans if lump(n)==name)
            results[name]=inspect(textmap(old.read(key)),textmap(changes.read(key)),name,plans[sheet])
            print(name,results[name]["wet_sectors"],flush=True)
        for member in release.namelist():
            if not member.lower().startswith("maps/") or not member.lower().endswith(".wad"):continue
            inspected+=1
            name=Path(member).stem
            if name in affected:continue
            src=textmap(release.read(member))
            if "160" not in src:continue
            tags=[int(x.get("arg0",0)) for x in blocks(src,"linedef") if x.get("special")=="160" and (int(x.get("arg1",0))&3)==2]
            if tags:existing[name]=dict(Counter(tags))
        released=set(release.namelist())
        district_homes=[path for path in (ROOT/"src/maps").glob("UH03*.wad") if "maps/"+path.name not in released]
        for home in district_homes:
            source=textmap(home.read_bytes())
            if any(x.get("special")=="160" and int(x.get("arg1",0))&3==2 for x in blocks(source,"linedef")):
                raise ValueError(f"{home}: unexpected additional district water")
    return {"release_maps_inspected":inspected,"additional_pre_water_district_interiors":len(district_homes),
            "affected_maps":results,"existing_native_water_by_map_and_tag":existing}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("game","candidate","archive","out"):p.add_argument(k,type=Path)
    a=p.parse_args()
    a.out.write_text(json.dumps(audit(a.game,a.candidate,a.archive),indent=2,sort_keys=True)+"\n")
