"""Compare fitted equipment on production body and action poses using its native UV skins."""
import argparse
import json
from functools import lru_cache
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"assets/generators"))
from character_mesh_frames import read_model
from generate_fitted_armour import rest_key,MODELS


@lru_cache(maxsize=150)
def asset(bank,name):
    return read_model((MODELS/bank/(name+".md3")).read_bytes())


@lru_cache(maxsize=48)
def color(name):
    with Image.open(MODELS/"players"/(name+".png")) as im:return np.array(im.convert("RGB"))


def render(identity,kind,bank,frame,direction,tier=1,size=(200,304)):
    shirt=f"b{identity}"
    gear=[(shirt+"_"+n,shirt) for n in ("shirt","trousers")]
    skin="hskin0" if identity<2 or identity in (4,5) else "hskin3" if identity<6 else "hskin"+str(6+((identity-6)//2)*3)
    gear.append((shirt+"_ankles",skin))
    head=f"head{identity}_0"
    gear.append((head,head+"_0"))
    if identity<6:
        hair=f"hair{identity}_0"
        gear.append((hair,hair+"_0"))
    for slot in (1,2,3):
        key=f"a{slot}_{kind}"
        gear.append(("gear/"+rest_key(key,identity),"gear/"+key+(f"_t{tier}" if tier>1 else "")))
    direction=np.asarray(direction,dtype=float)
    direction/=np.linalg.norm(direction)
    right=np.cross([0,0,1],direction);right/=np.linalg.norm(right)
    up=np.cross(direction,right)
    grouped=[]
    for model,skin in gear:
        for s in asset(bank,model):
            xyz=s.positions[frame][s.faces]
            grouped.append((xyz,s.uv[s.faces],color(skin)))
    cloud=np.concatenate([t[0].reshape(-1,3) for t in grouped])
    proj=np.stack([cloud@right,-cloud@up],axis=1)
    low,high=proj.min(0),proj.max(0)
    width,height=size
    factor=min((width-12)/(high[0]-low[0]),(height-12)/(high[1]-low[1]))
    depth=np.full(width*height,-np.inf)
    canvas=np.full((width*height,3),(45,51,53),dtype=np.uint8)
    for xyz,uv,tex in grouped:
        xy=np.stack([xyz@right,-xyz@up],axis=-1)
        xy=(xy-(low+high)/2)*factor+[width/2,height/2]
        edge=xy[:,1:]-xy[:,:1]
        area=np.abs(edge[:,0,0]*edge[:,1,1]-edge[:,1,0]*edge[:,0,1])
        if area.sum()<1e-6:continue
        rng=np.random.default_rng(998)
        n=min(260000,max(6000,round(area.sum()*3.4)))
        ids=rng.choice(len(area),n,p=area/area.sum())
        a=np.sqrt(rng.random(n));b=rng.random(n)
        w=np.stack([1-a,a*(1-b),a*b],axis=1)
        ij=np.sum(xy[ids]*w[:,:,None],axis=1).astype(int)
        pix=ij[:,1]*width+ij[:,0]
        z=np.sum((xyz@direction)[ids]*w,axis=1)
        np.maximum.at(depth,pix,z)
        mask=depth[pix]==z
        uvw=np.clip(np.sum(uv[ids[mask]]*w[mask,:,None],axis=1),0,1)
        c=tex[(uvw[:,1]*(tex.shape[0]-1)).astype(int),(uvw[:,0]*(tex.shape[1]-1)).astype(int)]
        normals=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
        normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-8)
        light=np.abs(normals[ids[mask]]@np.array([.62,-.2,.75]))
        canvas[pix[mask]]=np.minimum(c*(.82+.19*light[:,None])+2,255).astype("uint8")
    return Image.fromarray(canvas.reshape(height,width,3))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path);p.add_argument("--full",action="store_true")
    args=p.parse_args();args.out.mkdir(exist_ok=True,parents=True)
    ids=[0,1,4,9] if not args.full else list(range(14))
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",15)
    for bank,frame,tag in (("players",0,"standing"),("players",10,"walking"),
                           ("actions",7,"action"),("players",16,"seated")):
        page=Image.new("RGB",(len(ids)*205,4*334),(25,30,31));draw=ImageDraw.Draw(page)
        for row,kind in enumerate(("Magic","Light","Medium","Heavy")):
            for col,identity in enumerate(ids):
                image=render(identity,row,bank,frame,[1,-.33,.04])
                page.paste(image,(col*205,row*334+24))
                draw.text((col*205+5,row*334+2),f"{kind} / body {identity}",font=font,fill="white")
        page.save(args.out/f"{tag}.jpg",quality=91)
        print(tag,flush=True)


if __name__=="__main__":main()
