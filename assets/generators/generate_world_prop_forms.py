"""Bake two placed-world forms from every applicable native model, independent of the pickup inventory."""
import argparse
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image

from world_prop_forms import Original, furniture, natural

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/"src"
MODEL_DIR=Path("models/caelum/world/forms")
DATA=SRC/"caelum/data/CaelumWorldPropForms.zs"
MANIFEST=ROOT/"assets/source/art/world_prop_forms/PROVENANCE.json"
FURNITURE={"rest","dining_sets","luxury","reading","study","sofas","wardrobe","stash",
           "kitchen_fixtures","kitchen","water_furniture","bathrooms"}


def model_blocks(path):
    source=path.read_text(encoding="utf-8-sig")
    pattern=r'(?im)^\s*#include\s+"([^"]+)"|^\s*Model\s+(\w+)\s*\{([^}]+)\}'
    for include,name,body in re.findall(pattern,source):
        if include:
            yield from model_blocks(SRC/include)
            continue
        folder=re.search(r'(?i)\bPath\s+"([^"]+)"',body)
        file=re.search(r'(?i)\bModel\s+0\s+"([^"]+\.obj)"',body)
        if folder and file:
            yield name,Path(folder[1])/file[1]


def category(name,path):
    folder=path.parent.name
    if folder=="environment" or folder=="resources":
        for prefix,kind in [("ca_tree_","tree"),("ca_rock_","rock"),("ca_vein_","mineral")]:
            if path.stem.startswith(prefix):
                return kind
    if folder=="land_resources" and path.stem!="honey" and (name.startswith("CaelumSource") or "Shrub" in name or "Bush" in name):
        return "shrub"
    if folder in FURNITURE and not name.endswith("Item") and not any(x in name for x in
        ("SleepingBag","RestBag","FoodPlate","WaterCup","Canteen","Pickup")):
        return "furniture"
    return None


def catalogue():
    sources={}
    actors={}
    for name,path in model_blocks(SRC/"MODELDEF"):
        kind=category(name,path)
        if kind:
            if kind in ("tree","rock","mineral"):
                path=path.with_stem(re.sub(r"[23]$","",path.stem))
            key=path.parent.name+"_"+path.stem
            sources[key]=(kind,path)
            actors[name]=key
    # Inherited decorative and portable actors need the same fitted presentation.
    parents={}
    for file in (SRC/"caelum").rglob("*.zs"):
        for name,parent in re.findall(r"(?im)^\s*class\s+(\w+)\s*:\s*(\w+)",file.read_text(encoding="utf-8-sig")):
            parents[name]=parent
    for name in parents:
        current=name
        while current in parents and current not in actors:
            current=parents[current]
        if current in actors:
            actors[name]=actors[current]
    return sources,actors


def asset_write(path,data,check):
    if path.is_file() and path.read_bytes()==data:
        return
    if check:
        raise ValueError("Stale world model art: "+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)


def finish(original,kind,form):
    with Image.open(SRC/original) as tex:
        px=np.asarray(tex.convert("RGBA")).copy()
    rgb=px[:,:,:3].astype(float)
    y,x=np.indices(rgb.shape[:2])
    mean=rgb.mean(axis=2)
    if kind=="leaf":
        # Dappled leaf venation retains the native flowers and species hues.
        speck=np.sin(x*.31+np.sin(y*.12)*3)*np.sin(y*.27+x*.035)
        light=np.maximum(0,speck)**3
        rgb=rgb*([1.10,1.25,.95] if form==1 else [.96,1.25,.96])+light[:,:,None]*[23,35,12]
    elif kind=="timber":
        # Preserve the painted grain and reinforce longitudinal figure.
        grain=np.sin(y*.19+np.sin(x*.06)*2.5+.012*x)**6
        mul=[.86,.72,.65] if form==1 else [1.07,.93,.79]
        rgb=rgb*mul+grain[:,:,None]*[10,5,2]
    else:
        # Dry mineral strata and darker weathered joints stay on the host stone.
        grain=np.sin(y*.27+np.sin(x*.08)*.75+.046*x)
        relief=np.maximum(0,grain)**10 if form==1 else -(np.maximum(0,grain)**7)
        rgb=rgb*([1.04,.97,.85] if form==1 else [.82,.88,.94])+relief[:,:,None]*np.clip(mean*.23,4,26)[:,:,None]
    px[:,:,:3]=np.clip(rgb,0,255).astype('uint8')
    buf=BytesIO()
    Image.fromarray(px).save(buf,format="PNG")
    return buf.getvalue()


def table(actors):
    groups=defaultdict(list)
    for name,key in sorted(actors.items()):
        groups[key].append(name)
    lines=["// Catálogo generado por generate_world_prop_forms.py.",
           "class CaelumWorldPropForms : Object play", "{",
           "    static String ModelKey(Name kind)", "    {", "        switch (kind)", "        {"]
    for key,names in sorted(groups.items()):
        lines.extend(f"        case '{n}':" for n in names)
        lines.append(f'            return "{key}";')
    return "\n".join(lines+["        }",'        return "";',"    }","}",""]).encode()


def main(check=False):
    sources,actors=catalogue()
    records={}
    finishes={}
    for key,(kind,path) in sorted(sources.items()):
        source=Original(SRC/path)
        seed=int.from_bytes(sha256(key.encode()).digest()[:3],"little")
        hashes=[]
        for form in ((0,1,2) if path.stem=="fiber_bush" else (1,2)):
            p,extra=furniture(source,form) if kind=="furniture" else natural(source,kind,form,seed)
            data=source.save(p,extra,key,retain=path.stem!="fiber_bush")
            for material in dict.fromkeys([*source.faces,*(mat for mat,_ in extra.faces)]):
                mode="leaf" if "/foliage_" in material else "timber" if ("wood" in material and kind=="furniture") else "stone" if (
                    "/rock_" in material and kind in ("mineral","rock")) else None
                if not mode:continue
                target=(MODEL_DIR/(f"{Path(material).stem}_{form}.png")).as_posix()
                if target not in finishes:
                    bitmap=finish(material,mode,form)
                    asset_write(SRC/target,bitmap,check)
                    finishes[target]={"source":material,"sha256":sha256(bitmap).hexdigest()}
                data=data.replace(("usemtl "+material+"\n").encode(),("usemtl "+target+"\n").encode())
            asset_write(SRC/MODEL_DIR/f"{key}_{form}.obj",data,check)
            if form:hashes.append(sha256(data).hexdigest())
            else:default_hash=sha256(data).hexdigest()
        records[key]={"category":kind,"source":path.as_posix(),"forms_sha256":hashes}
        if path.stem=="fiber_bush":records[key]["refined_original_sha256"]=default_hash
    assert set(r["category"] for r in records.values())=={"tree","shrub","rock","mineral","furniture"}
    asset_write(DATA,table(actors),check)
    manifest={"issue":1014,"generator":Path(__file__).name,"source":"Shipped Caelum models, existing textures, original procedural geometry and finishes.",
              "sources":records,"finishes":finishes,"actors":dict(sorted(actors.items()))}
    asset_write(MANIFEST,(json.dumps(manifest,indent=2)+"\n").encode(),check)
    mesh_count = sum(len(row["forms_sha256"]) + ("refined_original_sha256" in row) for row in records.values())
    print(f"{mesh_count} new meshes, {len(actors)} concrete and inherited placed-actor registrations, {len(finishes)} finishes.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    main(parser.parse_args().check)
