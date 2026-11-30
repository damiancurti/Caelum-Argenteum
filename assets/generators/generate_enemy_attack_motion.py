"""Bake the native creature's own articulated windup/release into separate melee and casting takes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
OUT = SRC / "models/caelum/enemy_attacks"
SOURCE = ROOT / "assets/source/art/enemy_attacks_961"


def read_mesh(blob):
    if blob[:8] != b"IDP3\x0f\0\0\0":
        raise ValueError("Expected MD3 version 15")
    count, offset = (struct.unpack_from("<I", blob, pos)[0] for pos in (84,100))
    result = []
    for _ in range(count):
        h = struct.unpack_from("<4s64s10I", blob, offset)
        _, name, _, frames, skins, vertices, tris, ti, shader, uv, xyz, end = h
        pos = np.frombuffer(blob, "<i2", 4*frames*vertices, offset+xyz).reshape(frames,vertices,4)
        faces = np.frombuffer(blob, "<i4", 3*tris, offset+ti).reshape(tris,3)
        result.append((name, blob[offset+shader:offset+shader+68*skins],
                       blob[offset+uv:offset+uv+8*vertices], faces, pos[:,:,:3]/64.0))
        offset += end
    return result


def encode(name, surfaces, motion):
    chunks = []
    for (label, shaders, uv, faces, _), frames in zip(surfaces,motion,strict=True):
        n,v,_=frames.shape
        corners=frames[:,faces[:,0]]
        norms=np.cross(frames[:,faces[:,1]]-corners,frames[:,faces[:,2]]-corners)
        normal=np.zeros_like(frames)
        for side in range(3):
            for i in range(n):
                np.add.at(normal[i],faces[:,side],norms[i])
        normal/=np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),1e-9)
        lat=np.rint(np.arctan2(normal[:,:,1],normal[:,:,0])*128/np.pi).astype(int)&255
        lng=np.rint(np.arccos(np.clip(normal[:,:,2],-1,1))*128/np.pi).astype(int)&255
        packed=np.empty((n,v,4),dtype="<i2")
        pos=np.rint(frames*64)
        if np.max(np.abs(pos))>32767:
            raise ValueError("Pose outside MD3 limits: "+name)
        packed[:,:,:3]=pos
        packed[:,:,3]=((lat<<8)|lng).astype("<u2").view("<i2")
        a=108;b=a+faces.nbytes;c=b+len(shaders);d=c+len(uv);end=d+packed.nbytes
        header=struct.pack("<4s64s10I",b"IDP3",label,0,n,len(shaders)//68,v,len(faces),a,b,c,d,end)
        chunks.append(header+faces.tobytes()+shaders+uv+packed.tobytes())
    low=np.min([x.min(axis=1) for x in motion],axis=0)
    high=np.max([x.max(axis=1) for x in motion],axis=0)
    bounds=b"".join(struct.pack("<10f16s",*lo,*hi,0,0,0,np.linalg.norm(np.maximum(abs(lo),abs(hi))),
                                f"attack{i}".encode()) for i,(lo,hi) in enumerate(zip(low,high)))
    start=108+len(bounds)
    return struct.pack("<4si64s9I",b"IDP3",15,name.encode(),0,len(low),0,len(chunks),0,
                       108,start,start,start+sum(map(len,chunks)))+bounds+b"".join(chunks)


def track(idle, wind, strike, shape, profile, keys, rat):
    # Displacements are sampled from the creature's matching vertices, never a humanoid template.
    p=idle
    low, high=shape
    h=high[2]-low[2]
    relative=(p-low)/np.maximum(high-low,0.01)
    forward=relative[:,0]
    height=relative[:,2]
    span=(relative[:,1]-.5)*2
    head=np.clip((forward-.48)*2.6,0,1)
    shoulder=np.clip((height-.28)*2.2,0,1)
    limb=np.clip((abs(span)-.30)*1.45,0,1)
    feather=limb*shoulder
    if profile in ("quadruped","avian","serpent","aquatic","rat"):
        lead=head*(.25+.75*height)
    elif profile=="apparition":
        lead=.30+.70*height
    else:
        lead=shoulder
    out=[]
    for cast, row in keys:
        a,b,draw,reach,spread=row
        pose=idle+(wind-idle)*a+(strike-idle)*b
        if rat:
            # A hinged jaw from the original bite stays open through windup.
            # Drive the snout forward at contact and relax the jaw immediately after.
            pose[:,0]+=h*reach*lead
            pose[:,2]+=h*draw*lead
        elif cast:
            # Grounded quadrupeds brace before lifting the muzzle; a winged creature
            # opens its wings; a humanoid gathers its arms across the body then projects.
            pose[:,0]+=h*(reach*lead-draw*.4*lead**2)
            pose[:,2]+=h*(draw*lead+spread*feather*.45)
            pose[:,1]+=h*spread*span*feather
        else:
            # The existing animation owns the striking limb and direction. Follow
            # through from the chest or neck without translating the feet.
            pose[:,0]+=h*reach*lead
            pose[:,2]+=h*draw*lead
        out.append(pose)
    return np.stack(out)


def block_for(actor, name, options, rat=False):
    lines=[f"Model {actor}", "{", '    Path "models/caelum/enemy_attacks"',f'    Model 0 "{name}.md3"']
    lines+=["    "+line.strip() for line in options]
    for cast,sprite in enumerate(["RABT"] if rat else ["BAMT","BACT"]):
        lines.extend(f"    FrameIndex {sprite} {chr(65+i)} 0 {cast*8+i}" for i in range(8))
    return "\n".join([*lines,"}",""])


def actors(config):
    for f in sorted((SRC/"caelum/data").glob("*_combat.modeldef")):
        for actor, block in re.findall(r"\bModel\s+(CaelumBestiary\d+)\s*\{([^{}]+)\}",f.read_text("utf8")):
            directory=re.search(r'Path\s+"([^"]+)"',block)[1]
            file=re.search(r'Model 0\s+"([^"]+)"',block)[1]
            index={a:int(b) for a,b in re.findall(r"FrameIndex\s+(MIID A|MNDG [DE])\s+0\s+(\d+)",block)}
            if len(index)!=3:raise ValueError("Incomplete original attack: "+actor)
            model=read_mesh((SRC/directory/file).read_bytes())
            source=(SRC/directory/file).relative_to(ROOT).as_posix()
            takes=[[(s[4][index[k]]) for s in model] for k in ("MIID A","MNDG D","MNDG E")]
            options=[s for s in block.splitlines() if s.strip().startswith(("Scale ","Offset ","ZOffset ","AngleOffset ","CorrectPixelStretch","DontCullBackFaces"))]
            key=config["family_by_generator"].get(f.name.removesuffix("_combat.modeldef"),"humanoid")
            yield actor,Path(file).stem,model,takes,options,key,source
    for actor,kind,frames in [("CaelumMandinga","mandinga",("miida","mndgd","mndge")),
                              ("CaelumGiantRat","rat",("ratga","ratgb","ratgd"))]:
        directory=SRC/"models/caelum/creatures"/kind
        originals=[read_mesh((directory/(frame+".md3")).read_bytes()) for frame in frames]
        model=originals[0]
        for m in originals[1:]:
            if len(m)!=len(model) or any(s[2]!=t[2] or not np.array_equal(s[3],t[3]) for s,t in zip(m,model)):
                raise ValueError("Original pose topology changed: "+kind)
        yield actor,kind,model,[[s[4][0] for s in m] for m in originals],["CorrectPixelStretch","DontCullBackFaces"],kind,directory.relative_to(ROOT).as_posix()


def sprite_fallbacks():
    source=(SRC/"TEXTURES").read_text("utf-8-sig")
    lines=[]
    for new,base,phases in [("BAMT","MNDG","DDDEEEED"),("BACT","MNDG","DDDEEEED"),
                            ("RABT","RATG","AADDDAAA")]:
        for i,letter in enumerate(phases):
            for direction in range(1,9):
                old=f"{base}{letter}{direction}"
                name=f"{new}{chr(65+i)}{direction}"
                declaration=re.search(r'^Sprite "'+old+r'"[^\n]+',source,re.M|re.I)
                if declaration:
                    lines.append(declaration[0].replace('"'+old+'"','"'+name+'"',1))
                    continue
                raw=SRC/"sprites/caelum/actors/giant_rat"/(old+".png")
                image=raw.read_bytes()
                width,height=struct.unpack_from(">2I",image,16)
                offset=image.index(b"grAb")+4
                x,y=struct.unpack_from(">2i",image,offset)
                lines.append(f'Sprite "{name}", {width}, {height} {{ Offset {x}, {y} Patch "{raw.relative_to(SRC).as_posix()}", 0, 0 }}')
    return ("\n".join(lines)+"\n").encode()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    conf=json.loads((SOURCE/"MOTION.json").read_bytes())
    blocks=[];records={}
    def output(path,data):
        if args.check:
            if path.read_bytes()!=data:raise ValueError("Stale attack export: "+str(path))
        else:
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    for actor,name,model,(idle,wind,hit),options,profile,source in actors(conf):
        neutral=np.concatenate(idle);shape=neutral.min(0),neutral.max(0)
        keys=[(False,r) for r in conf["bite" if profile=="rat" else "melee"]]
        if profile!="rat":keys.extend((True,r) for r in conf["cast"])
        frames=[track(a,b,c,shape,profile,keys,profile=="rat") for a,b,c in zip(idle,wind,hit)]
        blob=encode(name,model,frames)
        path=OUT/(name+".md3");output(path,blob)
        records[actor]={"model":path.relative_to(ROOT).as_posix(),"source":source,
                        "profile":profile,"frames":len(keys),"sha256":hashlib.sha256(blob).hexdigest()}
        blocks.append(block_for(actor,name,options,profile=="rat"))
    if len(records)!=58:raise ValueError(f"Expected 56 catalogue actors plus rat and Mandinga; got {len(records)}")
    output(SRC/"caelum/data/enemy_attacks.modeldef",("\n".join(blocks).rstrip()+"\n").encode())
    output(SRC/"caelum/data/enemy_attacks.textures",sprite_fallbacks())
    output(SOURCE/"PROVENANCE.json",(json.dumps(records,indent=2,sort_keys=True)+"\n").encode())


if __name__=="__main__":
    main()
