"""Paint reachable silver and gilded tiers onto the fitted player's actual UV atlases."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from character_mesh_frames import ROOT, read_model
from sculpted_character_art import MATERIALS
from wearable_helmet_styles import GOLD, SILVER, polished_shade

SRC = ROOT / "src"
GEAR = SRC / "models/caelum/players/gear"
ART = ROOT / "assets/source/art/worn_equipment_904"
INVENTORY = ROOT / "assets/source/art/inventory_models_647"
START = "// BEGIN WORN EQUIPMENT FINISHES #994"
END = "// END WORN EQUIPMENT FINISHES #994"


def png(image):
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def regions(record):
    """Map named inventory materials into the 256px tiles of its actual worn atlas."""
    key = record["module"]
    if record["category"] == "shield":
        with Image.open(GEAR/(key+".png")) as bitmap:
            side = bitmap.width//8
        # All four shields have an independent curved rim, boss or emblem, and
        # backed boards. None of the wood, painted field or gems get a metal sheen.
        for mat, role in (("metal","rim"), ("brass","fitting")):
            row,column = divmod(MATERIALS.index(mat),8)
            yield role, (column*side,row*side,(column+1)*side,(row+1)*side), mat
        return

    source = SRC / record["source"]
    if source.suffix == ".obj":
        shaders = sorted({line.split()[1] for line in source.read_text(encoding="utf8").splitlines()
                          if line.startswith("usemtl ")})
        side = math.ceil(math.sqrt(len(shaders)))
        for index, shader in enumerate(shaders):
            mat = Path(shader).stem
            finish, _, shade = mat.rpartition("_")
            if record["item"]=="book" and finish=="fiber":
                finish="binding"
            if finish not in ("gold","silver","binding"):
                continue
            row, column = divmod(index, side)
            yield finish, (column*256,row*256,(column+1)*256,(row+1)*256), mat
        return

    source_mesh = read_model(source.read_bytes())
    shaders = sorted({s.shader for s in source_mesh})
    side = math.ceil(math.sqrt(len(shaders)))
    design = json.loads((INVENTORY / source.parent.name / "DESIGN.json").read_bytes())
    worn = design["families"][design["variants"][source.stem]["family"]]
    used = {p["material"] for p in worn["parts"]}
    # Broad shared source pages are drawn first. Small slots retain their own
    # inlay afterwards even on items whose sockets sample the same atlas.
    choices = [("socket_atlas","barrel"), ("bolas_leather","braid"), ("wood","bow_bands"),
               ("leather","glove_stitch"),
               ("dark_iron","steelwork"), ("steel","blade"), ("bronze","fitting"), ("gold","fitting")]
    for mat, role in choices:
        if mat not in used or (mat=="wood" and record["item"]!="longbow"):
            continue
        if mat=="leather" and key!="a2_1":
            continue
        if record["category"]=="armor" and mat=="steel":
            role = "armor_trim"
        if record["item"]=="longbow" and mat=="steel":
            role = "rim"
        if record["item"] in ("staff","bell") and mat=="gold":
            role = "rim"
        slot=design["materials"][mat]
        index=shaders.index(slot["texture"])
        row,column=divmod(index,side)
        x,y=column*256+2,row*256+2
        width,height=slot["image_size"]
        left,top,right,bottom=slot["rect_pixels"]
        box=(max(column*256,math.floor(x+252*left/width)-1),
             max(row*256,math.floor(y+252*top/height)-1),
             min((column+1)*256,math.ceil(x+252*right/width)+1),
             min((row+1)*256,math.ceil(y+252*bottom/height)+1))
        yield role,box,mat


def fillet(x, center, half_width, smoothing):
    """Soft brush coverage of one inlaid line in local material coordinates."""
    return np.clip((half_width+smoothing-abs(x-center))/smoothing,0,1)


def decorate(pixels, specular, role, material, tier):
    h,w=pixels.shape[:2]
    v,u=np.mgrid[:h,:w].astype(np.float32)
    u=(u+.5)/w
    v=(v+.5)/h
    aa=1.5/min(h,w)
    full=np.ones((h,w),dtype=np.float32)
    none=np.zeros_like(full)
    # Repeated engraved rail with a wider central motif and two fine borders.
    chevron=np.abs((u*3)%1-.5)*2
    rails=np.maximum(fillet(v,.17,.024,aa),fillet(v,.83,.024,aa))
    scroll=fillet(v,.38+.24*chevron,.042,aa)
    if role in ("silver","gold"):
        silver,gold=(full,none) if role=="silver" else (none,full)
        if role=="silver" and tier==3:
            # Foil along the existing raised silver band remains legible when a
            # clasp or crown is on the far side of the held implement.
            gold=np.maximum(fillet(v,.33,.12,aa),fillet(v,.80,.065,aa))
    elif role=="binding":
        # A stamped double rule, corner tools and a central lozenge on the
        # bookcloth. The sewn pages and the cover grain still read between them.
        edge=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
        lozenge=np.abs(u-.5)+.86*np.abs(v-.5)
        corner=np.minimum(u,1-u)+np.minimum(v,1-v)
        silver=np.maximum.reduce([fillet(edge,.074,.018,aa),fillet(corner,.31,.022,aa),
                                  fillet(lozenge,.235,.024,aa)])
        gold=np.maximum.reduce([fillet(edge,.121,.018,aa),fillet(lozenge,.164,.035,aa),
                                fillet(corner,.249,.024,aa)]) if tier==3 else none
    elif role=="glove_stitch":
        silver=np.maximum(fillet(v,.16,.028,aa),fillet(v,.84,.028,aa))
        gold=fillet(v,.44+.1*chevron,.042,aa) if tier==3 else none
    elif role=="rim":
        silver,gold=full,none
    elif role=="fitting":
        silver=full
        # Gilded guard, buckle or emblem, edged in cool silver.
        gold=np.maximum(fillet(v,.49,.29,aa),fillet(v,.88,.035,aa)) if tier==3 else none
    elif role in ("blade","armor_trim"):
        # Retain the underlying edge and broad plate. Long silver bevels flank
        # the fuller on a blade; cuffs and sabatons carry chased edge strips.
        if role=="blade":
            silver=np.maximum(fillet(u,.25,.13,aa),fillet(u,.75,.13,aa))
            gold=np.maximum(fillet(u,.50,.051,aa),fillet(v,.18,.035,aa))*(
                .68+.32*np.cos(3*np.pi*u)**2) if tier==3 else none
        else:
            silver=np.maximum(.82*full,rails)
            gold=np.maximum(scroll,rails) if tier==3 else none
    elif role in ("barrel","steelwork"):
        # The gun barrel and receiver keep blued panels between the bright
        # bands. Engraved lines continue on dark gauntlets and armour plates.
        silver=np.maximum(rails,np.maximum(scroll*.86,fillet(u,.5,.085,aa)))
        gold=np.maximum(fillet(v,.245,.049,aa),fillet(v,.755,.049,aa)) if tier==3 else none
    elif role=="bow_bands":
        silver=np.maximum(fillet(v,.22,.050,aa),fillet(v,.78,.050,aa))
        gold=np.maximum(fillet(v,.32,.027,aa),fillet(v,.68,.027,aa)) if tier==3 else none
    elif role=="braid":
        # The bolas have one leather UV sheet for cord and weights. Small
        # alternating wire stitches wrap the leather braid, leaving its ground.
        links=np.abs(((u*3+v*1.5)%1)-.5)
        silver=np.maximum(fillet(links,.15,.038,aa),fillet(v,.22,.045,aa))
        gold=np.maximum(fillet(links,.035,.030,aa),fillet(v,.76,.038,aa)) if tier==3 else none
    else:
        raise ValueError("Unknown finish role: "+role)

    rgb=pixels[:,:,:3].astype(float)
    luminance=rgb@[.2126,.7152,.0722]
    lo,hi=np.percentile(luminance,[3,97])
    grain=np.clip((luminance-lo)/max(14,hi-lo),0,1)
    # The painted highlight stays visible in ambient light. The matching
    # grayscale map reserves the moving renderer highlight for finished metal.
    line=np.cos(2*np.pi*(.94*u+.61*v)-1.0)
    level=np.clip(.40+.35*grain+.17*line+.14*line**8,0,1)
    if role in ("gold","silver"):
        shade=int(material.rsplit("_",1)[1])
        level=np.clip(.32+.11*shade+.18*grain+.15*line+.14*line**8,0,1)
    covered=np.maximum(silver,gold)*(pixels[:,:,3]/255)
    blended=rgb*(1-silver[:,:,None])+polished_shade(level,SILVER)*silver[:,:,None]
    blended=blended*(1-gold[:,:,None])+polished_shade(level,GOLD)*gold[:,:,None]
    pixels[:,:,:3]=np.rint(blended).astype("uint8")
    relief=np.rint(covered*(188+61*level)).astype("uint8")
    np.maximum(specular,relief,out=specular)


def finishes(record):
    key=record["module"]
    source=GEAR/(key+".png")
    with Image.open(source) as bitmap:
        original=np.array(bitmap.convert("RGBA"))
    placements=list(regions(record))
    if not placements:
        raise ValueError("No painted fittings found: "+key)
    is_magic=record["source"].endswith(".obj")
    mesh_tier=int(key.rsplit("_",1)[1]) if is_magic else 0
    for tier in (2,3):
        if is_magic and tier!=mesh_tier:
            continue
        color=original.copy()
        spec=np.zeros(color.shape[:2],dtype="uint8")
        for role,(x0,y0,x1,y1),material in placements:
            decorate(color[y0:y1,x0:x1],spec[y0:y1,x0:x1],role,material,tier)
        yield tier,png(Image.fromarray(color)),png(Image.fromarray(spec))


def store(path, data, check):
    if path.is_file() and path.read_bytes()==data:
        return
    if check:
        raise ValueError(f"Stale worn finish: {path}")
    path.write_bytes(data)


def generate(check=False):
    modules=json.loads((ART/"MODULES.json").read_bytes())
    records={}
    materials=[]
    for module in modules:
        key=module["module"]
        if key.startswith("a0_") or (module["source"].endswith(".obj") and key.endswith("_1")):
            continue
        hashes={}
        for tier,color,spec in finishes(module):
            name=f"{key}_t{tier}"
            store(GEAR/f"{name}.png",color,check)
            store(GEAR/f"{name}_spec.png",spec,check)
            hashes[str(tier)]=sha256(color).hexdigest()
            records[name]={"module":key,"item":module["item"],"tier":tier,"skin_sha256":hashes[str(tier)],
                           "specular_sha256":sha256(spec).hexdigest()}
            path="models/caelum/players/gear/"+name
            materials.extend([f'material texture "{path}.png"','{',f'    specular "{path}_spec.png"',
                              '    glossiness 32','    specularlevel 1.2','}',''])
        module["finish_sha256"]=hashes
    assert len(records)==86, len(records)
    store(ART/"MODULES.json",(json.dumps(modules,indent=2)+"\n").encode(),check)
    store(ART/"GEAR_FINISHES.json",(json.dumps({"issue":994,"generator":Path(__file__).name,
          "source":"Each finish uses its fitted T1 atlas and the source model's authored material rectangles. Silver and gold use the same ramps as the twelve approved helmets.",
          "skins":records},indent=2)+"\n").encode(),check)
    defs=SRC/"GLDEFS"
    old=defs.read_text(encoding="utf8")
    section=START+"\n"+"\n".join(materials).rstrip()+"\n"+END
    if START in old:
        p=old.index(START)
        q=old.index(END,p)+len(END)
        updated=old[:p]+section+old[q:]
    else:
        updated=old.rstrip()+"\n\n"+section+"\n"
    if updated!=old:
        if check:
            raise ValueError("GLDEFS worn finish bindings differ")
        defs.write_text(updated,encoding="utf8",newline="\n")
    print(f"{len(records)} fitted silver and gilded finishes verified")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
