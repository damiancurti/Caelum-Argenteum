"""Derive final native and painted meshes without overwriting the regional source banks."""
import argparse
import hashlib
import json
import re

from sculpt import ROOT, SRC, PATH, carrier, np, pack, material, read_mesh, sheet, smooth, trim
from details import accessories
from forms import anteater, contour, mermaid, portrait
import bake_world_figures as bake

FEMALE={1,14,15,16,17,21,31,32,38,39}
MALE={2,3,4,5,6,8,10,11,12,13,20,33,37,41}
CHANGED=sorted(FEMALE|MALE|{28,29,51,56,57})


def originals():
    banks={i:[] for i in CHANGED}
    for actor,block in bake.read_blocks(SRC/"MODELDEF"):
        if not re.fullmatch("CaelumBestiary[0-9]{3}",actor) or PATH in block:
            continue
        i=int(actor[-3:])
        if i not in banks:
            continue
        folder=re.search(r'Path\s+"([^"]+)"',block)[1]
        name=re.search(r'Model 0\s+"([^"]+)"',block)[1]
        path=SRC/folder/name
        banks[i].append((path,block))
    return banks


def broom_pose(ref,frames,q):
    x,y,z=ref.T
    # Bend the hips, with both knees in front and ankles tucked back.
    lower=smooth((50-z)/11)
    riding=carrier(ref,frames,(z>46)&(z<56)&(abs(y)<10))
    points=ref.copy()
    points[:,0]+=np.interp(z,[0,11,25,37,49],[1,7,18,9,0])
    points[:,2]+=np.interp(z,[0,12,25,40,49],[16,14,10,3,0])
    points[:,1]*=1+.18*lower
    # Draw the forward hand onto the wood from the upper arm down.
    reach=smooth((76-z)/24)*smooth((-y-12)/4)*smooth((z-32)/6)
    points[:,0]+=reach*19
    points[:,1]+=reach*18
    points[:,2]+=reach*5
    weight=np.maximum(reach,lower)
    active=smooth((np.ptp(frames[:,:,2],axis=1)-45)/34)
    return q+(riding(points)-q)*weight[None,:,None]*active[:,None,None]


def body(i,source,ref_mesh):
    base=np.concatenate([s[4][0] for s in ref_mesh[:len(source)]])
    frames=np.concatenate([s[4] for s in source],axis=1)
    assert frames.shape[1]==len(base),(i,len(base),frames.shape)
    unit=100/base[:,2].max()
    ref=base*unit
    frames*=unit
    x,y,z=ref.T
    q=frames.copy()
    if i in MALE|FEMALE:
        # Carry the bind-space displacement into the chest's changing coordinate frame.
        rig=carrier(ref,frames,(z>57)&(z<75)&(abs(y)<10))
        q+=rig(ref+contour(ref,i in FEMALE,i==15))-rig(ref)
    if i==1:
        q=broom_pose(ref,frames,q)
    if i==6:
        # Extend both arm links along their posed axes, retaining the hand sizes.
        for sign in (-1,1):
            def joint(lo,hi):
                sel=(sign*y>16)&(z>=lo)&(z<hi)
                return frames[:,sel].mean(1)[:,None]
            shoulder=joint(62,69)
            elbow=joint(45,50)
            palm=joint(27,36)
            arm=smooth((sign*y-12)/5)*smooth((66-z)/9)
            shift=(elbow-shoulder)*smooth((68-z)/20)[None,:,None]
            shift+=(palm-elbow)*smooth((50-z)/18)[None,:,None]
            q+=.46*shift*arm[None,:,None]
    result=[]
    start=0
    for label,shader,uv,tri,samples in source:
        end=start+samples.shape[1]
        part=slice(start,end)
        keep=np.ones(end-start,bool)
        u,v=np.frombuffer(uv,"<f4").reshape(-1,2).T
        if i in (14,15,38):
            hair=(u<.25)&(v>.5)&(v<.75) if i!=38 else ((u>.4)&(u<.6)&(v>.423)&(v<.62))
            keep&=(z[part]<83.25)&~hair
            if i==38:
                keep&=(z[part]>48)|( (abs(y[part])>13)&(z[part]>34)&(v<.425) )
            # The original river guardian's skin is blue. Match the new head
            # with its actual player skin swatch, including hands and ankles.
            exposed=((u>.40)&(u<.6)&(v>.225)&(v<.423)) if i==38 else ((u>.75)&(v>.25)&(v<.5))
            tone={14:1,15:2,38:0}[i]
            skin=material(f'models/caelum/portraits/players/hskin{tone}.png')
            skin_uv=np.stack([.009+.105*((u*4)%1),.018+.166*((v*4)%1)],1).astype('<f4').tobytes()
            layer=trim((label,skin,skin_uv,tri,q[:,part]),keep&exposed)
            if layer is not None:
                result.append(layer)
            keep&=~exposed
            if i==15:
                # Keep the full skirt textile but draw its hem closer to the hips.
                q[:,part,1]*=1-.18*smooth((45-z[part])/17)
        if i==57:
            keep&=z[part]<79
        s=trim((label,shader,uv,tri,q[:,part]),keep)
        if s is not None:
            result.append(s)
        start=end
    if i in (14,15,38):
        portrait(i,ref,frames,result)
    if i==38:
        mermaid(ref,frames,result)
    if i==57:
        anteater(ref,frames,result)
    accessories(i,ref,frames,result,False)
    # Preserve the native standing height even for the horn and hat silhouettes.
    for s in result:
        s[4][:]/=unit
    return result


def export(i,banks):
    source=banks[i]
    actor=f"CaelumBestiary{i:03}"
    template=banks[5] if i==57 else source
    ref=read_mesh(template[0][0].read_bytes())
    scale=None
    models={}
    slots={}
    meta={}
    for j,(path,block) in enumerate(source):
        role="fall" if "_fall" in path.stem else "attack" if "enemy_attacks" in path.parts or "_attack" in path.stem else "body"
        if role not in models:
            if i==57:
                base=template[0 if role!="attack" else 1][0]
                raw=read_mesh(base.read_bytes())
                if role=="fall":
                    raw=[(*r[:4],r[4][12:18]) for r in raw]
            else:
                raw=read_mesh(path.read_bytes())
            out=body(i,raw,ref)
            if scale is None:
                extent=np.ptp(np.concatenate([k[4][0,:,2] for k in out]))
                factor=float(re.search(r"\bScale\s+(\S+)",block)[1])
                scale=factor*np.ptp(np.concatenate([k[4][0,:,2] for k in ref]))/extent
            name=f"f{i:02}_{role}.md3"
            data=pack(name,out)
            (SRC/PATH/name).write_bytes(data)
            models[role]=name
            meta[name]=hashlib.sha256(data).hexdigest()
        for k,f,index in re.findall(r"FrameIndex\s+(\w+)\s+([A-Z])\s+0\s+(\d+)",block):
            slots[k,f]=(role,int(index))
    assert len(slots)==39,(i,len(slots))
    defs=[]
    for role,name in models.items():
        # Include both the original and painted sprite names so normal play,
        # corpses and the private viewer select exactly the same model.
        lines=[f'Model {actor} {{',f'    Path "{PATH}"',f'    Model 0 "{name}"',
               '    Scale '+' '.join([format(scale,'.12g')]*3),'    CorrectPixelStretch','    DontCullBackFaces']
        for (k,f),(r,index) in slots.items():
            if r==role:
                lines.append(f"    FrameIndex {k} {f} 0 {index}")

        defs.extend([*lines,'}'])
    return '\n'.join(defs)+'\n',meta


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--only',nargs='+',type=int)
    p.add_argument('--bake',action="store_true")
    args=p.parse_args()
    (SRC/PATH).mkdir(exist_ok=True,parents=True)
    banks=originals()
    plate=sheet()
    (SRC/PATH/'workshop.png').write_bytes(plate)
    base=ROOT/'assets/validation_1155'
    manifest=base/'models.json'
    hashes=json.loads(manifest.read_bytes()) if manifest.exists() else {}
    groups=[]
    for i in CHANGED:
        path=ROOT/f"build/1155/bindings/{i:02}.modeldef"
        path.parent.mkdir(exist_ok=True,parents=True)
        if not args.only or i in args.only:
            print(i,flush=True)
            text,hashes[str(i)]=export(i,banks)
            path.write_bytes(text.encode())
        groups.append(path.read_bytes())
    (SRC/'caelum/data/folktales.modeldef').write_bytes(b'\n'.join(groups))
    order={p:i for i,p in enumerate(sorted({'BACT','BAMT','MDBR','MIID','MIRN','MIWK','MNDG','SLMD'}))}
    aliases=[]
    for i,g in zip(CHANGED,groups):
        actor=f"CaelumBestiary{i:03}"
        aliases.append(re.sub(r"(FrameIndex )([A-Z]{4}) ",lambda m:m[1]+bake.actor_code(actor,order[m[2]])+" ",g.decode()))
    (SRC/'caelum/data/folktales_painted.modeldef').write_bytes('\n'.join(aliases).encode())
    manifest.write_bytes((json.dumps(hashes,indent=2,sort_keys=True)+'\n').encode())
    if args.bake:
        bake.bindings.cache_clear()
        for i in args.only or CHANGED:
            print(bake.bake(f"CaelumBestiary{i:03}"),flush=True)


if __name__=="__main__":
    main()
