"""Measure registered scenery geometry, materials and three-projection silhouette coverage."""
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import zipfile

import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"assets/generators"))
from generate_world_prop_forms import MANIFEST, MODEL_DIR, SRC, catalogue
from world_prop_forms import Original
from world_mineral_pickups import REG
from world_mineral_facets import COLUMNS, PALETTES, paint
from character_mesh_frames import read_model


def masks(models):
    results=[]
    for angle,elevation in ((0.,.15),(.87,.28),(1.57,.08)):
        right=np.array([np.cos(angle),0,np.sin(angle)])
        up=np.array([-np.sin(angle)*np.sin(elevation),np.cos(elevation),np.cos(angle)*np.sin(elevation)])
        positions=[np.column_stack((m.points@right,-m.points@up)) for m in models]
        cloud=np.concatenate(positions)
        low=cloud.min(0)
        scale=177/max(np.ptp(cloud,axis=0))
        views=[]
        for m,points in zip(models,positions):
            p=np.rint((points-low)*scale+3).astype(int)
            im=Image.new("1",(184,184))
            draw=ImageDraw.Draw(im)
            for faces in m.faces.values():
                for face in faces:
                    draw.polygon([tuple(p[v]) for v,t in face], fill=1)
            views.append(np.array(im,dtype=bool))
        results.append(views)
    return [round(max(100*np.count_nonzero(v[a]^v[b])/np.count_nonzero(v[a]|v[b]) for v in results),2)
            for a,b in ((0,1),(0,2),(1,2))]


def map_instances(actors):
    numbers={int(n):name for n,name in re.findall(r"(?m)^\s*(\d+)\s*=\s*(\w+)",(SRC/"MAPINFO").read_text(encoding="utf8")) if name in actors}
    stats={}
    for wad in sorted((SRC/"maps").glob("*.wad")):
        data=wad.read_bytes()
        count,offset=struct.unpack_from("<ii",data,4)
        entries={}
        for i in range(count):
            start,size,name=struct.unpack_from("<ii8s",data,offset+16*i)
            entries[name.rstrip(b"\x00")]=data[start:start+size]
        lands=Counter()
        for block in re.findall(rb"\bthing\s*\{([^}]+)\}",entries.get(b"TEXTMAP",b"")):
            m=re.search(rb"\btype\s*=\s*(\d+)",block)
            if m and int(m[1]) in numbers:lands[numbers[int(m[1])]]+=1
        if lands:stats[wad.stem]={"placed":sum(lands.values()),"distinct_classes":len(lands)}
    groups=defaultdict(lambda: {"maps":0,"placed":0})
    for name, row in stats.items():
        prefix=re.match("[A-Z]+",name).group()
        groups[prefix]["maps"]+=1
        groups[prefix]["placed"]+=row["placed"]
    examples={k:stats[k] for k in ("MAP01","MAP02","MAP03","CAAT05","CABAIRES","CABARAC") if k in stats}
    return {"maps":len(stats), "placed":sum(r["placed"] for r in stats.values()),
            "map_groups":dict(sorted(groups.items())),"examples":examples}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--package",type=Path)
    args=parser.parse_args()
    report=json.loads(MANIFEST.read_bytes())
    entries,actors=catalogue()
    assert actors==report["actors"] and len(entries)==77
    coverage=defaultdict(list);counts={};original_faces=0;extra_faces=0;identical=[]
    for key,(kind,source) in sorted(entries.items()):
        baseline_path=SRC/source
        if "refined_original_sha256" in report["sources"][key]:
            baseline_path=SRC/MODEL_DIR/f"{key}_0.obj"
            assert sha256(baseline_path.read_bytes()).hexdigest()==report["sources"][key]["refined_original_sha256"]
        models=[Original(baseline_path)]
        for form in (1,2):
            candidate=SRC/MODEL_DIR/f"{key}_{form}.obj"
            digest=sha256(candidate.read_bytes()).hexdigest()
            assert digest==report["sources"][key]["forms_sha256"][form-1]
            m=Original(candidate)
            assert np.isfinite(m.points).all() and np.isfinite(m.uv).all()
            assert all((SRC/material).is_file() for material in m.faces)
            models.append(m)
        def triangles(m):
            return sum(len(f)-2 for faces in m.faces.values() for f in faces)
        baseline,first,second=map(triangles,models)
        original_faces+=baseline;extra_faces+=max(first,second)-baseline
        distances=masks(models)
        if min(distances)<=.10:identical.append([key,distances])
        coverage[kind].append(min(distances))
        counts[key]={"triangles":[baseline,first,second],"silhouette_change_percent":distances}
    if identical:raise ValueError(("Unchanged silhouettes",identical))
    loose=json.loads(REG.read_bytes())
    for n,row in loose.items():
        name=Path(row["source"]).stem
        for f in (1,2):
            path=SRC/MODEL_DIR/f"loose_{name}_{f}.md3"
            assert sha256(path.read_bytes()).hexdigest()==row["forms_sha256"][f-1]
            for mesh in read_model(path.read_bytes()):
                assert (SRC/mesh.shader).is_file() and len(mesh.positions)==1
                assert mesh.faces.min()>=0 and mesh.faces.max()<len(mesh.uv)
                assert Path(mesh.shader).name.startswith("facet_")
                assert len(set(np.floor(mesh.uv[:,0]*COLUMNS).astype(int)))>=5
        pigment=name.removeprefix("raw_").removesuffix("_gem")
        assert sha256(paint(pigment)).hexdigest()==row["facet_sha256"]

    result={"loose_minerals":len(loose),"loose_model_variants":len(loose)*2,"refined_originals":1,"issue":1014,"categories":{k:{"designs":len(v),"minimum_visible_outline_change_percent":min(v)} for k,v in sorted(coverage.items())},
            "registered_classes":len(actors),"new_meshes":len(entries)*2+1+len(loose)*2,"new_materials":len(report["finishes"])+len(PALETTES),"scenery_finishes":len(report["finishes"]),"loose_facet_atlases":len(PALETTES),
            "mesh_and_texture_bytes":sum(f.stat().st_size for f in (SRC/MODEL_DIR).iterdir()),
            "triangles_original_one_each":original_faces,"additional_triangles_using_costlier_form_per_design":extra_faces,
            "map_placed_without_runtime_spawners":map_instances(actors),"designs":counts}
    if args.package:
        line_endings=[]
        with zipfile.ZipFile(args.package) as z:
            for f in [*(SRC/MODEL_DIR).iterdir(),*(SRC/"sprites/caelum/loose_minerals").iterdir()]:
                assert z.read(f.relative_to(SRC).as_posix())==f.read_bytes(),f
            for f in ["ZSCRIPT","MAPINFO","caelum/world/CaelumWorldPropAppearance.zs","caelum/data/CaelumWorldPropForms.zs","caelum/world/CaelumStashChest.zs","caelum/equipment/CaelumSpecialItems.zs","caelum/data/world_mineral_pickups.modeldef","caelum/data/CaelumLooseMineralForms.zs","MODELDEF"]:
                packed=z.read(f); source_data=(SRC/f).read_bytes()
                if packed!=source_data:
                    assert packed.replace(b"\r\n",b"\n")==source_data.replace(b"\r\n",b"\n"),f
                    line_endings.append(f)
        result["runtime_sources_differing_only_by_line_endings"]=line_endings
        with args.package.open("rb") as f:
            import hashlib
            result["ipk3_sha256"]=hashlib.file_digest(f,"sha256").hexdigest()
    args.out.parent.mkdir(exist_ok=True,parents=True)
    args.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(result["categories"])


if __name__=="__main__":main()
