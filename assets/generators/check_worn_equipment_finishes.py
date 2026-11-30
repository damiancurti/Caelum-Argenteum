"""Sample the worn MD3 surfaces, compare the three actual tier skins and render their fittings."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from character_mesh_frames import read_model
from generate_worn_equipment_finishes import ART,GEAR


def view(module,category,size=170):
    meshes=read_model((GEAR/(module+".md3")).read_bytes())
    vertices=[]
    uvs=[]
    for surface in meshes:
        vertices.append(surface.positions[0][surface.faces])
        uvs.append(surface.uv[surface.faces])
    tri=np.concatenate(vertices).astype(float)
    mapped=np.concatenate(uvs)
    points=tri.reshape(-1,3)
    if category=="shield":
        direction=np.array([.77,.64,.08])
    elif category=="armor":
        direction=np.array([.95,-.32,.14])
    else:
        # Inspect the broad side of each weapon; some are horizontal and
        # some vertical in the hand. Use the same orientation for all finishes.
        _,axes=np.linalg.eigh(np.cov(points.T))
        direction=axes[:,0]
        if direction[0] < 0:
            direction=-direction
        direction=direction+.14*axes[:,1] + .08*axes[:,2]
    direction/=np.linalg.norm(direction)
    right=np.cross([0,0,1],direction)
    if np.linalg.norm(right)<.1:
        right=np.cross([0,1,0],direction)
    right/=np.linalg.norm(right)
    up=np.cross(direction,right)
    xy=np.stack([tri@right,-tri@up],axis=-1)
    lo,hi=xy.min((0,1)),xy.max((0,1))
    xy=(xy-(lo+hi)/2)*((size-6)/np.max(hi-lo))+size/2
    edges=xy[:,1:]-xy[:,:1]
    projected=np.abs(edges[:,0,0]*edges[:,1,1]-edges[:,0,1]*edges[:,1,0])
    rng=np.random.default_rng(994)
    ids=rng.choice(len(tri),size=size*size*13,p=projected/projected.sum())
    a=np.sqrt(rng.random(len(ids)))
    b=rng.random(len(ids))
    weights=np.stack([1-a,a*(1-b),a*b],axis=1)
    locations=np.sum(xy[ids]*weights[:,:,None],axis=1).astype(int)
    pixel=locations[:,1]*size+locations[:,0]
    z=np.sum((tri@direction)[ids]*weights,axis=1)
    maximum=np.full(size*size,-np.inf)
    np.maximum.at(maximum,pixel,z)
    visible=z==maximum[pixel]
    uv=np.clip(np.sum(mapped[ids[visible]]*weights[visible,:,None],axis=1),0,1)
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],.00001)
    lighting=.79+.21*np.abs(normal@np.array([.30,-.67,.68]))
    return size,pixel[visible],uv,lighting[ids[visible]]


def pixels(image,uv):
    im=np.asarray(image)
    x=np.clip(np.rint(uv[:,0]*(image.width-1)).astype(int),0,image.width-1)
    y=np.clip(np.rint(uv[:,1]*(image.height-1)).astype(int),0,image.height-1)
    return im[y,x]


def inspect(module,category,tier=None):
    size,visible,uv,light=view(module,category)
    with Image.open(GEAR/(module+".png")) as base:
        before=pixels(base.convert("RGBA"),uv)
    if tier:
        with Image.open(GEAR/f"{module}_t{tier}.png") as skin, Image.open(GEAR/f"{module}_t{tier}_spec.png") as spec:
            assert skin.size==base.size==spec.size
            sample=pixels(skin.convert("RGBA"),uv)
            shine=pixels(spec.convert("L"),uv)
        assert np.array_equal(before[:,3],sample[:,3])
    else:
        sample=before
    canvas=np.full((size*size,3),[43,48,52],dtype="uint8")
    opaque=sample[:,3]>96
    canvas[visible[opaque]]=np.clip(sample[opaque,:3]*light[opaque,None],0,255)
    image=Image.fromarray(canvas.reshape(size,size,3))
    if not tier:
        return image,{}
    red,green,blue=sample[:,:3].astype(float).T
    metal=(shine>=35)&opaque
    silver=metal & (blue-red>=5) & (green>96)
    gold=metal & (red-green>19) & (green-blue>30) & (green>65)
    change=(np.max(np.abs(sample.astype(int)-before.astype(int)),axis=1)>16)&opaque
    def percent(mask):
        return round(100*np.count_nonzero(mask)/max(1,np.count_nonzero(opaque)),3)
    return image,{"changed_percent":percent(change),"reflective_percent":percent(metal),
                  "silver_percent":percent(silver),"gold_percent":percent(gold)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    modules=json.loads((ART/"MODULES.json").read_bytes())
    categories=defaultdict(list)
    for module in modules:
        if not module["module"].startswith("a0_"):
            categories[module["category"],module["item"]].append(module)
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",14)
    covers={}
    cards=defaultdict(list)
    for (category,item),versions in categories.items():
        first=versions[0]["module"]
        card=Image.new("RGB",(510,190),(28,33,36))
        draw=ImageDraw.Draw(card)
        for tier in (1,2,3):
            key=first if len(versions)==1 else next(k["module"] for k in versions if k["module"].endswith("_"+str(tier)))
            image,counts=inspect(key,category,tier if tier>1 else None)
            card.paste(image,((tier-1)*170,20))
            draw.text(((tier-1)*170+5,0),f"{item}  T{tier}" if tier==1 else f"T{tier}",fill="white",font=font)
            if tier>1:
                covers[f"{key}_t{tier}"]=counts
        cards[category].append(card)
    for category,items in cards.items():
        for group in range(0,len(items),6):
            selected=items[group:group+6]
            sheet=Image.new("RGB",(1020,190*((len(selected)+1)//2)),(28,33,36))
            for j,card in enumerate(selected):
                sheet.paste(card,((j%2)*510,(j//2)*190))
            sheet.save(args.out/f"{category}-{group+1}.jpg",quality=92)
    (args.out/"coverage.json").write_text(json.dumps(covers,indent=2)+"\n",encoding="utf8")
    failures={k:v for k,v in covers.items() if min(v["changed_percent"],v["silver_percent"])<.2 or (
        k.endswith("_t3") and v["gold_percent"]<.12)}
    assert len(covers)==86 and not failures,failures
    print(f"{len(covers)} visible tier finishes sampled across {len(categories)} items")


if __name__=="__main__":
    main()
