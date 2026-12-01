"""Project registered inventory pickup meshes into Journal-sized, transparent illustrations."""
import argparse
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

from PIL import Image
from bake_world_figures import read_blocks
from render_native_sprites import ROOT, SRC, mesh, render, FINISH


ART = "graphics/caelum/equipment_illustrations/objects/"
CATALOGUE = ROOT / "assets/source/art/inventory_objects_1013/MODELS.json"
BANK = SRC / "caelum/data/CaelumInventoryModelArt.zs"
INVENTORY_BASES = {"CaelumSpecialInventoryItem", "CaelumConsumableItem", "CaelumWeightedKey",
                   "CaelumCarbineAmmo", "CaelumArrowAmmo", "CaelumBoltAmmo"}
CARGO_VISUALS = {"CaelumStashChestClosedVisual", "CaelumStashChestOpenVisual", "CaelumStashChestLockedVisual", "CaelumHazardRockVisual"}


def inventory_families():
    parents = {}
    for source in (SRC / "caelum").rglob("*.zs"):
        for cls, parent in re.findall(r"(?im)^\s*class\s+(\w+)\s*:\s*(\w+)", source.read_text("utf8")):
            parents[cls] = parent
    def belongs(cls):
        while cls in parents and cls not in INVENTORY_BASES:
            cls = parents[cls]
        return cls in INVENTORY_BASES
    return {cls for cls in parents if belongs(cls)} | CARGO_VISUALS


def registrations():
    actors = inventory_families()
    result = defaultdict(dict)
    for cls, block in read_blocks(SRC/"MODELDEF"):
        if cls not in actors:
            continue
        folder = re.search(r'\bPath\s+"([^"]+)"', block, re.I)[1]
        models = dict(re.findall(r'\bModel\s+(\d+)\s+"([^"]+)"', block, re.I))
        skins = dict(re.findall(r'\bSkin\s+(\d+)\s+"([^"]+)"', block, re.I))
        surfaces = defaultdict(dict)
        for slot, index, name in re.findall(r'\bSurfaceSkin\s+(\d+)\s+(\d+)\s+"([^"]+)"', block, re.I):
            surfaces[slot][int(index)] = folder+"/"+name
        scale = re.search(r"\bScale\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)", block, re.I)
        scale = tuple(map(float,scale.groups())) if scale else (1.,1.,1.)
        for sprite, frame, slot, index in re.findall(r'\bFrameIndex\s+(\w{4})\s+(\w)\s+(\d+)\s+(-?\d+)', block, re.I):
            # A carried pile keeps its material identity when regional world drops select B/C.
            if cls == "CaelumMaterialPickup" and frame.upper() != "A":
                continue
            if int(index)<0:
                result[cls].setdefault(sprite+frame,{}).pop(int(slot),None)
            elif slot in models:
                skin = folder+"/"+skins[slot] if slot in skins else None
                result[cls].setdefault(sprite+frame,{})[int(slot)] = (folder+"/"+models[slot],skin,surfaces[slot],int(index),scale)
    return result


@lru_cache(maxsize=None)
def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def illustration(parts):
    # Fit a consistent inspection view without imposing one angle on flat keys,
    # coins and books. The highest opaque coverage wins; ties keep the first pose.
    views = [(yaw,tilt) for tilt in (.39,.90) for yaw in (.62,1.22)]
    model=parts[0][0]
    # These OBJ meshes put their doors, shelves and seats on the negative-Z side.
    if model.startswith(("models/caelum/props/", "models/caelum/inventory/furniture/")):
        views=[(4.42,.39)]
    elif model.endswith(("_pendant.md3", "/opal_brooch.md3")):
        # The stone and its setting face negative Y. The back is plain metal.
        views=[(4.50,.45)]
    elif model.startswith("models/caelum/inventory/lock_tools/"):
        views=[(1.33,.16)]
    candidates = [(render(parts,yaw,tilt,4096,210)[0],yaw,tilt) for yaw,tilt in views]
    art,yaw,tilt = max(candidates,key=lambda result:result[0].getchannel("A").histogram()[255])
    box = art.getbbox()
    if not box:raise ValueError(f"Empty model projection: {parts}")
    art=art.crop(box)
    art.thumbnail((116,116),Image.Resampling.LANCZOS)
    canvas=Image.new("RGBA",(128,128))
    canvas.paste(art,((128-art.width)//2,(128-art.height)//2))
    data=BytesIO()
    canvas.save(data,"PNG")
    return data.getvalue(),[yaw,tilt]


def catalogue_function(name, lookup):
    groups=defaultdict(list)
    for key,filename in sorted(lookup.items()):groups[filename].append(key)
    lines=[f"    static clearscope String {name}(Name key)", "    {", "        switch(key)", "        {"]
    for filename,keys in sorted(groups.items()):
        lines.extend(f"            case '{k}':" for k in keys)
        lines.append(f'                return "{ART}{filename}";')
    return lines+["        }",'        return "";',"    }"]


def generate(check):
    models={}
    class_paths={}
    materials={}
    lock_frames={}
    changes=[]
    def write(path,data):
        if path.is_file() and path.read_bytes()==data:return
        changes.append(str(path.relative_to(ROOT)))
        if not check:
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    for cls,states in sorted(registrations().items()):
        if len(states)!=1 and cls not in {"CaelumMaterialPickup","CaelumLockItem","CaelumSilverKey"}:raise ValueError(f"State selection required for {cls}")
        for state,slots in sorted(states.items()):
            parts=[part for _,part in sorted(slots.items())]
            key=json.dumps(parts,sort_keys=True,separators=(",",":"))
            token=sha256(key.encode()).hexdigest()[:10]
            file=Path(parts[0][0]).stem+"-"+token+".png"
            if file not in models:
                dependencies=set()
                for name,skin,overrides,frame,scale in parts:
                    dependencies.add(name)
                    for j,surf in enumerate(mesh(name)):
                        path=overrides.get(j) or skin or surf.shader
                        source=(FINISH/path) if (FINISH/path).is_file() else (SRC/path)
                        dependencies.add(source.relative_to(SRC).as_posix())
                    if name.endswith(".obj"):
                        for lib in re.findall(r'(?m)^mtllib\s+(.+)$',(SRC/name).read_text("utf8")):
                            dependencies.add((Path(name).parent/lib.strip()).as_posix())
                image,angles=illustration(parts)
                write(SRC/ART/file,image)
                models[file]={"parts":parts,"camera_radians":angles,"png_sha256":sha256(image).hexdigest(),
                              "dependencies":{p:file_hash(SRC/p) for p in sorted(dependencies)},"states":[]}
            models[file]["states"].append([cls,state])
            if cls=="CaelumMaterialPickup":
                if state[-1]!="A":raise ValueError(state)
                materials[state[:4]]=file
            elif cls == "CaelumLockItem":
                lock_frames[state] = file
                if state == "CKEYA":class_paths[cls] = file
            else:class_paths[cls]=file
    registry=["// Generado desde los modelos de inventario registrados en MODELDEF.",
              "class CaelumInventoryModelArt : Object","{"]
    registry+=catalogue_function("ByClass",class_paths)+[""]+catalogue_function("ByMaterial",materials)+[""]+catalogue_function("ByLockFrame",lock_frames)+["}"]
    write(BANK,("\n".join(registry)+"\n").encode())
    manifest={"source":"Native inventory MODELDEF, published MD3/OBJ geometry, UVs and owned materials.",
              "classes":len(class_paths),"material_states":len(materials),"models":models}
    write(CATALOGUE,(json.dumps(manifest,indent=2)+"\n").encode())
    print(f"{len(models)} illustrations, {len(class_paths)} class bindings, {len(materials)} material states")
    if check and changes:raise SystemExit("Stale inventory art: "+", ".join(changes))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
