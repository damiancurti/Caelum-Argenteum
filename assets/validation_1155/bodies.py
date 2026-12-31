"""Refit adult bind meshes and corresponding baked frames, using the accepted source revision."""
import argparse
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

from forms import contour
from sculpt import ROOT, SRC, smooth, np

BASE = "4f84fdfa9619cb2a750722e7885840fe573696cb"
MODELS = SRC/"models/caelum"
MANIFEST = Path(__file__).with_suffix(".json")


def candidates():
    residents=json.loads((ROOT/"assets/source/art/resident_models/wardrobes.json").read_bytes())
    identities={row[0].lower():row[2] for row in residents["actors"]}
    for folder in ["rig","players/gear","actions/gear","held","cast","residents","troops",
                   "characters","creatures/zupay","creatures/mandinga"]:
        for p in sorted((MODELS/folder).rglob("*")):
            if p.suffix not in {".md3",".iqm"}:
                continue
            name=p.stem
            if folder in ("rig","held","actions/gear","players/gear"):
                if re.fullmatch("look[0-9]+",name):
                    yield p,p,False,170
                    yield p,p.with_name(name+"_f.iqm"),True,170
                    continue
                body=re.fullmatch(r"b(\d+)_(shirt|trousers|belt|liner)",name)
                armor=re.fullmatch(r"a1_\d+(?:_b(\d+))?",name)
                if body and folder!="held":
                    female=int(body[1])%2
                elif armor:
                    female=int(armor[1] or 0)%2
                else:
                    continue
            elif folder=="characters":
                if 'domingo' not in p.parts or name not in ('underbody','clothing','cape','armor'):
                    continue
                female=False
            elif folder=="troops" or folder=="residents" or folder=="cast" or folder.startswith("creatures/"):
                if name.startswith(("mulanima","luzmala")):
                    continue
                female=identities.get(name,0)%2
            height=363 if name.startswith(("zu","slam","slzu")) else 212 if name.startswith(("mandinga","mi","md","mn")) else 170
            yield p,p,bool(female),height


def offset(vertices,female,height):
    unit=height/100
    local=vertices/unit
    x,y,z=local.T
    # Blend to zero outside the jacket and hips. Preserve fingers, weapon sockets,
    # skull, ankles and articulated joints. The same field also fits the cuirass.
    weight=smooth((z-33)/10)*smooth((84-z)/5)*smooth((19.5-abs(y))/4.2)*smooth((16-abs(x))/5)
    return contour(local,female)*weight[:,None]*unit


def iqm(data,female,height):
    h=struct.unpack_from("<27I",data,16)
    arrays={}
    for i in range(h[7]):
        code,_,fmt,n,o=struct.unpack_from("<5I",data,h[9]+20*i)
        if code in (0,2):
            assert fmt==7 and n==3
            arrays[code]=np.frombuffer(data,"<f4",h[8]*n,o).reshape(-1,n)
    p=arrays[0].astype(float)
    d=offset(p,female,height)
    if 2 in arrays:
        # Transport normals with the inverse transpose of the local deformation.
        normals=arrays[2]
        jac=np.stack([(offset(p+v,female,height)-offset(p-v,female,height))/.02 for v in np.eye(3)*.01],1)
        n=np.linalg.solve(jac+np.eye(3),normals[...,None])[...,0]
        mask=np.linalg.norm(d,axis=1)>1.e-6
        normals[mask]=(n/np.maximum(1.e-9,np.linalg.norm(n,axis=1,keepdims=True)))[mask]
    arrays[0][:]=p+d


def md3(data,female,height,resident):
    off=struct.unpack_from("<I",data,100)[0]
    frames=struct.unpack_from("<I",data,92)[0]
    for surface in range(struct.unpack_from("<I",data,84)[0]):
        h=struct.unpack_from("<4s64s10I",data,off)
        assert h[0]==b"IDP3"
        count,n=h[3],h[5]
        xyz=np.frombuffer(data,"<i2",count*n*4,off+h[-2]).reshape(count,n,4)[:,:,:3]
        off+=h[-1]
        # The fifth resident layer shares the exact player hand and its grip.
        if resident and surface==4:
            continue
        # Transport a single adjustment per vertex, including the crouch and
        # attack frames, so passing hands do not acquire a changing waist.
        rest=xyz[0]/64.
        delta=np.rint(offset(rest,female,height)*64).astype("<i2")
        if not delta.any():
            continue
        xyz+=delta
        low=xyz.min(1)/64.
        high=xyz.max(1)/64.
        info=np.ndarray((count,10),dtype="<f4",buffer=data,offset=frames,strides=(56,4))
        info[:,:3]=np.minimum(info[:,:3],low)
        info[:,3:6]=np.maximum(info[:,3:6],high)
        info[:,9]=np.maximum(info[:,9],np.linalg.norm(np.maximum(abs(low-info[:,6:9]),abs(high-info[:,6:9])),axis=1))


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def record_exports(results, originals, check):
    # Keep the Blender output fingerprints as provenance. The installed files
    # are the derived meshes. Validators still check their exact bytes.
    for rel in ("character_modules_458/EXPORT.json","rest_motion_460/MODELS.json",
                "underbody_827/EXPORT.json"):
        target=ROOT/"assets/source/art"/rel
        text=target.read_text(encoding="utf8")
        report=json.loads(text)
        for group in report.get("families",[report]):
            for name,current in group["sha256"].items():
                if name not in results:
                    continue
                source=group.setdefault("before_fit_1155",{}).setdefault(name,current)
                assert source==originals[name] and current in (source,results[name]),name
                group["sha256"][name]=results[name]
        after=json.dumps(report,ensure_ascii=False,indent=2)+"\n"
        if check:
            assert after==text,rel
        elif text!=after:
            target.write_text(after,encoding="utf8",newline="\r\n" if b'\r\n' in target.read_bytes() else "\n")


def refit(check):
    known=json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    results={}
    originals={}
    total=0
    with subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as git:
        for path,out,female,height in candidates():
            name=out.relative_to(SRC).as_posix()
            git.stdin.write((BASE+':'+path.relative_to(ROOT).as_posix()+'\n').encode())
            git.stdin.flush()
            _,kind,size=git.stdout.readline().split()
            assert kind==b'blob',name
            data=bytearray(git.stdout.read(int(size)))
            assert git.stdout.read(1)==b'\n'
            original=digest(data)
            if path.suffix==".iqm":
                iqm(data,female,height)
            else:
                md3(data,female,height,path.parent.name=="residents")
            final=digest(data)
            if final==original and path==out:
                continue
            current=digest(out.read_bytes()) if out.exists() else None
            if current!=final:
                assert not check and current in (original,known.get(name),None),name
                out.write_bytes(data)
            originals[name]=original
            results[name]=final
            total+=len(data)
        git.stdin.close()
    assert git.returncode==0
    record_exports(results, originals, check)
    if check:
        assert known==results
    else:
        MANIFEST.write_text(json.dumps(results,sort_keys=True,indent=2)+'\n',encoding='utf8',newline='\n')
    print(f"{len(results)} fitted meshes, {total/1e6:.1f} MB, {len(set(results.values()))} distinct digests")


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--bake',action='store_true',help='Refresh the painted views for affected NPCs.')
    args=parser.parse_args()
    if args.bake:
        from bake_world_figures import world_jobs, bindings, bake
        names=json.loads(MANIFEST.read_text())
        for actor in world_jobs():
            frames=bindings()[actor]
            if any(part[0] in names for slots in frames.values() for part in slots.values()):
                bake(actor)
                print(actor,len(frames),flush=True)
    else:
        refit(args.check)
