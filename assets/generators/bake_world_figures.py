"""Bake eight facings per actor state and preserve class-specific bestiary identities."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import argparse
import math
import re

from PIL import Image
from render_native_sprites import SRC, ROOT, render

OUT = SRC/"graphics/caelum/model_sprites"
DATA = SRC/"caelum/data"
FIGURES = ("CaelumMandinga","CaelumZupayColossus","CaelumGiantRat","CaelumRulo",
           "CaelumCaella","CaelumArgento","CaelumRonnie","CaelumPalomo")
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def read_blocks(file):
    # Includes replace their directive in-place. The last binding for the
    # same actor, sprite, frame and model slot is the native replacement.
    for m in re.finditer(r'(?im)^\s*#include\s+"([^"]+)"|\bModel\s+(\w+)\s*\{([^{}]*)\}',file.read_text("utf-8-sig")):
        if m[1]=="caelum/data/painted_figures.modeldef":
            continue
        if m[1]:
            yield from read_blocks(SRC/m[1])
        else:
            yield m[2],m[3]


@lru_cache(maxsize=1)
def bindings():
    result = defaultdict(dict)
    for actor, block in read_blocks(SRC/"MODELDEF"):
        if not (actor in FIGURES or re.fullmatch(r"CaelumBestiary\d{3}",actor) or actor.startswith("CaelumPrisoner") or actor in ("CaelumPortDefender","CaelumTravelBandit","CaelumTravelCarbineBandit","CaelumCompanionSubcaptain","CaelumPortCommander","CaelumBull","CaelumM00Bull","CaelumBullModelBody","CaelumWeaponPickup","CaelumShieldPickup","CaelumArmorPickup")):
            continue
        path,model,skin,over,scale="",{}, {}, defaultdict(dict),(1,1,1)
        pattern=r'\bPath\s+"([^"]+)"|\bModel\s+(\d+)\s+"([^"]+)"|\bSkin\s+(\d+)\s+"([^"]+)"|\bSurfaceSkin\s+(\d+)\s+(\d+)\s+"([^"]+)"|\bScale\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)|\bFrameIndex\s+(\w{4})\s+([A-Z])\s+(\d+)\s+(-?\d+)'
        for m in re.finditer(pattern,block,re.I):
            if m[1]:
                path=m[1].strip("/")
            elif m[2]:
                model[int(m[2])]=path+"/"+m[3]
            elif m[4]:
                skin[int(m[4])]=path+"/"+m[5]
            elif m[6]:
                over[int(m[6])][int(m[7])]=path+"/"+m[8]
            elif m[9]:
                scale=tuple(map(float,(m[9],m[10],m[11])))
            else:
                k,f,slot,idx=m[12].upper(),m[13].upper(),int(m[14]),int(m[15])
                name=model.get(slot)
                if name and idx>=0 and name.lower().endswith(".md3"):
                    result[actor].setdefault((k,f),{})[slot]=(name,skin.get(slot),over[slot].copy(),idx,scale)
    return result


def sheet(parts, prefix, frame, folder, out, angle0=0.,density=.76):
    views=[render(parts,angle0-i*math.pi/4,density=density) for i in range(8)]
    sheet_width=sum(im.width for im,_,_ in views)
    page=Image.new("RGBA",(sheet_width,max(im.height for im,_,_ in views)))
    name=f"{prefix.lower()}{frame.lower()}.png"
    rel=(folder/name).relative_to(SRC).as_posix()
    left=0
    for rot,(im,(ox,oy),d) in enumerate(views,1):
        page.paste(im,(left,0))
        out.append(f'Sprite "{prefix}{frame}{rot}", {im.width}, {im.height} {{ Offset {ox}, {oy} XScale {d:.7f} YScale {d*1.2:.7f} Patch "{rel}", {-left}, 0 }}')
        left+=im.width
    page.save(folder/name,compress_level=5)


def actor_code(actor,index):
    number=int(actor[-3:]) if actor.startswith("CaelumBestiary") else 60+ALIASED.index(actor)
    return "Z"+ALPHABET[number//36]+ALPHABET[number%36]+ALPHABET[index]


TROOPS=("CaelumPortDefender","CaelumTravelBandit","CaelumTravelCarbineBandit","CaelumCompanionSubcaptain","CaelumPortCommander")


ALIASED=TROOPS+("CaelumPrisonerUnitario","CaelumPrisonerFederal","CaelumPrisonerBestia","CaelumPrisonerTarot")


def bake(actor):
    folder=OUT/actor.lower()
    folder.mkdir(exist_ok=True,parents=True)
    data=bindings()[actor]
    alias=actor.startswith("CaelumBestiary") or actor in ALIASED
    prefixes=sorted({p for p,f in data})
    mapping={p:actor_code(actor,i) if alias else p for i,p in enumerate(prefixes)}
    definitions=[]
    for (p,f),slots in sorted(data.items()):
        parts=list(slots.values())
        sheet(parts,mapping[p],f,folder,definitions)
    (folder/"frames.textures").write_text("\n".join(definitions)+"\n",encoding="utf8",newline="\n")
    return actor,mapping


def world_jobs():
    return [a for a in bindings() if not a.endswith("Pickup") and a!="CaelumM00Bull"]


def install_aliases(mappings):
    lookups=[]
    reverse=[]
    aliasdefs=[]
    for actor,block in read_blocks(SRC/"MODELDEF"):
        mapping=mappings.get(actor,{})
        if not mapping or all(a==b for a,b in mapping.items()):
            continue
        # Reloads see our appended include as well. Exclude its already
        # remapped blocks before applying substitutions.
        source=re.findall(r'\bFrameIndex\s+(\w{4})',block,re.I)
        if not source or not any(p in mapping for p in source):
            continue
        updated=re.sub(r'(\bFrameIndex\s+)(\w{4})',lambda m:m[1]+mapping.get(m[2],m[2]),block,flags=re.I)
        aliasdefs.append("Model "+actor+" {"+updated+"}")
    for actor,mapping in sorted(mappings.items()):
        if all(k==v for k,v in mapping.items()):
            continue
        index=int(actor[-3:])-1 if actor.startswith("CaelumBestiary") else 60+ALIASED.index(actor)
        lookups.append(f"        case {index}:")
        reverse.append(f"        case {index}:")
        for p,new in mapping.items():
            lookups.append(f'            if(source==GetSpriteIndex(\'{p}\'))return GetSpriteIndex(\'{new}\');')
            reverse.append(f"            if(source==GetSpriteIndex('{new}'))return GetSpriteIndex('{p}');")
        lookups.append("            break;")
        reverse.append("            break;")
    (DATA/"painted_figures.modeldef").write_text("\n".join(aliasdefs)+"\n",encoding="utf8",newline="\n")
    registered=sorted({b for m in mappings.values() for a,b in m.items() if a!=b})
    states="    States {\n    Spawn: TNT1 A -1; Stop;\n"+ "".join(f"    LOOK{j}: {name} A -1; Stop;\n" for j,name in enumerate(registered))+"    }\n"
    (DATA/"CaelumPaintedFigure.zs").write_text("// Correspondencia visual de las especies que comparten estados.\nclass CaelumPaintedFigure : Actor\n{\n    static int SpriteFor(int family,int source)\n    {\n        switch(family)\n        {\n"+"\n".join(lookups)+"\n        }\n        return source;\n    }\n    static int OriginalFor(int family,int source)\n    {\n        switch(family)\n        {\n"+"\n".join(reverse)+"\n        }\n        return source;\n    }\n"+states+"}\n",encoding="utf8",newline="\n")
    (DATA/"painted_figures.textures").write_text("".join(f'#include "graphics/caelum/model_sprites/{a.lower()}/frames.textures"\n' for a in sorted(mappings)),encoding="utf8",newline="\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers",type=int,default=4)
    opt=parser.parse_args()
    from concurrent.futures import ProcessPoolExecutor
    actors=world_jobs()
    with ProcessPoolExecutor(max_workers=opt.workers) as pool:
        out=dict(pool.map(bake,actors))
    install_aliases(out)
    print(f"{len(out)} actor banks rendered")
