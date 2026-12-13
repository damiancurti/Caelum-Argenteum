"""Bake torso armour, gloves and boots against both shipping player animation banks."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from character_mesh_frames import ROOT, Surface, encode, read_model
from fitted_armour_rig import Body, Driver, MODELS
from fitted_armour_sculpt import Garment
from fitted_giant_gauntlets import attachments

SRC=ROOT/"src"
ART=ROOT/"assets/source/art/worn_equipment_904"
ACTION_SOURCE=ROOT/"assets/source/art/player_action_motion/PROVENANCE.json"
SLOTS=("","torso","hands","feet")
KINDS=("magic","light","medium","heavy")
BANKS=("players","actions")


def rest_key(key,identity):
    return key if identity==0 else f"{key}_b{identity}"


@lru_cache(maxsize=16)
def tiles(slot,kind):
    directory="armor_"+SLOTS[slot]
    design=json.loads((ROOT/"assets/source/art/inventory_models_647"/directory/"DESIGN.json").read_bytes())
    source=SRC/"models/caelum/inventory"/directory/(KINDS[kind]+".md3")
    textures=sorted({s.shader for s in read_model(source.read_bytes())})
    side=int(np.ceil(np.sqrt(len(textures))))
    output={}
    for name,settings in design["materials"].items():
        shader=settings["texture"]
        if shader not in textures:
            continue
        j,i=divmod(textures.index(shader),side)
        w,h=settings["image_size"]
        x,y,a,b=np.array(settings["rect_pixels"])/[w,h,w,h]
        anchor=(np.array([i,j])*256+2+252*np.array([x,y]))/(256*side)
        scale=252*np.array([a-x,b-y])/(256*side)
        output[name]=(anchor,scale)
    return output


def bake(body,parts,shader,mapping):
    surfaces=[]
    frames=[]
    faces=[]
    uv=[]
    count=0
    def flush():
        surfaces.append(Surface(np.concatenate(frames,axis=1),np.concatenate(faces),np.concatenate(uv),shader))

    for p in parts:
        if p.driver.startswith("digit"):
            side,number=p.driver[5:].split(":")
            if p.driver not in body.drivers:
                body.drivers[p.driver]=Driver([body.groups["hands","hand"+side][int(number)]])
        if count+len(p.points)>3900:
            flush()
            frames=[];faces=[];uv=[];count=0
        frames.append(body.moved(p.points,p.driver))
        faces.append(p.faces+count)
        start,scale=mapping[p.material]
        uv.append(start+scale*(.035+.93*np.clip(p.uv,0,1)))
        count+=len(p.points)
    flush()
    return surfaces


def install_surfaces(relative,surfaces,check):
    records=[]
    for bank,clip in zip(BANKS,(slice(0,33),slice(33,None))):
        baked=[Surface(s.positions[clip],s.faces,s.uv,s.shader) for s in surfaces]
        data=encode(relative.stem,baked)
        path=MODELS/bank/relative
        if not path.is_file() or path.read_bytes()!=data:
            if check:raise ValueError("Stale fitted armour: "+str(path))
            path.write_bytes(data)
        records.append(sha256(data).hexdigest())
    return records


def boot_gap(body,check):
    parts=Garment(body,0)
    for side in (-1,1):
        # Anatomical lower ankle, a skin slot under the shoe and the trousers.
        # It is deliberately independent from the footwear and never appears
        # in floor displays. Use the existing hand skin/fur palette at runtime.
        parts.shell("shin"+str(side),[6.7,9.3,11.9,15,18.2,21],
                    [-.92,-.95,-1.06,-1.12,-1.16,-1.15],"skin",n=13,thickness=.30)
    shader="models/caelum/players/hskin0.png"
    return install_surfaces(Path(f"b{body.identity}_ankles.md3"),bake(body,parts.parts,shader,
                            {"skin":(np.array([0.,0.]),np.array([1/8,1/4]))}),check)


def generate(identities=range(14),check=False,gauntlets_only=False):
    roster=json.loads((ART/"MODULES.json").read_bytes())
    by_name={r["module"]:r for r in roster}
    actions=json.loads(ACTION_SOURCE.read_bytes())
    evidence_path=ART/"FITTED_ARMOUR.json"
    prior=json.loads(evidence_path.read_bytes()) if evidence_path.is_file() else {}
    ankle_hashes=prior.get("ankles",{})
    pair=next(row for row in roster if row["item"]=="giant_gauntlets")
    for identity in identities:
        body=Body(identity)
        name=rest_key(pair["module"], identity)
        fitted=attachments(body, pair)
        normal,action=install_surfaces(Path(f"gear/{name}.md3"),fitted,check)
        pair.setdefault("body_fit_sha256",[None]*14)[identity]=normal
        pair.setdefault("action_body_fit_sha256",[None]*14)[identity]=action
        actions["models"][f"gear/{name}.md3"]=action
        if identity==0:
            pair.update(sha256=normal,surfaces=len(fitted),sculpt="assets/generators/fitted_giant_gauntlets.py")
        if gauntlets_only:
            continue
        ankles=boot_gap(body,check)
        ankle_hashes[str(identity)]=ankles
        actions["models"][f"b{identity}_ankles.md3"]=ankles[1]
        for slot in (1,2,3):
            for kind in range(4):
                key=f"a{slot}_{kind}"
                name=rest_key(key,identity)
                garment=Garment(body,kind)
                if slot==1:
                    if kind==0:garment.robe()
                    else:garment.body_armour()
                elif slot==2:garment.gloves()
                else:garment.footwear()
                shader="models/caelum/players/gear/"+key+".png"
                model=bake(body,garment.parts,shader,tiles(slot,kind))
                normal,action=install_surfaces(Path(f"gear/{name}.md3"),model,check)
                row=by_name[key]
                for field,value in (("body_fit_sha256",normal),("action_body_fit_sha256",action)):
                    row.setdefault(field,[None]*14)[identity]=value
                actions["models"][f"gear/{name}.md3"]=action
                if identity==0:
                    row["sha256"]=normal
                    row["surfaces"]=len(model)
                    row["sculpt"]="assets/generators/fitted_armour_sculpt.py"
                    row["base_skin_sha256"]=sha256((MODELS/"players/gear"/(key+".png")).read_bytes()).hexdigest()
        print("Fitted 12 modules in both banks for body",identity,flush=True)
    # Both complete entry points and selective rebakes serialize the same order.
    order=("module","category","item","source","frames","surfaces","sha256","finish_sha256",
           "body_fit_sha256","action_body_fit_sha256","sculpt","base_skin_sha256")
    roster=[{**{key:row[key] for key in order if key in row},**row}
            if "body_fit_sha256" in row else row for row in roster]
    actions["models"]=dict(sorted(actions["models"].items()))
    ankle_hashes=dict(sorted(ankle_hashes.items(),key=lambda pair:int(pair[0])))
    report={"issue":998,"banks":{"players":33,"actions":60},"identity_order":"CaelumAppearance.Identity 0-13",
            "method":"Each garment is built in horizontal sections of the actual body mesh. A fitted vertex follows its supporting triangle through the original animation or action bank. Smooth weighted sections follow each thigh and pelvis beneath the loose robe.",
            "gear":"gear/a{slot}_{kind}.md3 for identity 0. Append _b{identity} for identities 1-13. All identities use the base gear skin for their current tier.",
            "ankles":ankle_hashes}
    for path,record in ((ART/"MODULES.json",roster),(ACTION_SOURCE,actions),(evidence_path,report)):
        blob=(json.dumps(record,indent=2)+"\n").encode()
        if check:
            if path.read_bytes()!=blob:raise ValueError("Stale anatomy manifest: "+str(path))
        else:path.write_bytes(blob)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity",type=int,choices=range(14),action="append")
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--gauntlets-only",action="store_true")
    args=parser.parse_args()
    generate(args.identity or range(14),args.check,args.gauntlets_only)
