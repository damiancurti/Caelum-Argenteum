"""Build the two earthly estate maps and the animated cast from accepted Caelum sources."""
from pathlib import Path
import hashlib
import json
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
sys.path[:0] = [str(ROOT / "build/prologue1170/deps"), str(ROOT / "assets/validation_1186")]

import numpy as np
import fast_simplification as fs
from build import encode, pack

MODEL = "models/caelum/chapter"
# Identities from validation_1186/evidence.tsv, with the guard's carbine from #1192.
ROLES = {74:"Argento",75:"Caella",76:"Ronnie",77:"Rulo",106:"Domingo",
         108:"Minotaur",107:"Palomo",33:"Zupay",32:"Mandinga"}


TAGS={"Argento":"CA_PRISONER_TAROT_NAME","Caella":"CA_PRISONER_UNITARIO_NAME",
      "Ronnie":"CA_PRISONER_FEDERAL_NAME","Rulo":"CA_PRISONER_BESTIA_NAME",
      "Palomo":"CA_PALOMO_NAME","Minotaur":"CA_CH_MINOTAUR","Domingo":"CA_CH_DOMINGO",
      "Zupay":"CA_CH_ZUPAY","Mandinga":"CA_CH_MANDINGA"}


def estate(name):
    wad = (SRC / "maps/MAP01.wad").read_bytes()
    magic, count, offset = struct.unpack_from("<4sii", wad)
    start, length, ident = struct.unpack_from("<ii8s",wad,offset+16)
    assert magic == b"PWAD" and count == 3 and ident.rstrip(b"\0")==b"TEXTMAP"
    text = wad[start:start+length].decode("utf8")

    def keep(match):
        # Leave player starts and architecture. MAP01 items and NPCs never spawn twice.
        kind = int(re.search(r"\btype=(\d+)",match[0])[1])
        return match[0] if kind in (1,2,3,4,4001,4002,4003,4004) else ""

    text = re.sub(r"\bthing\s*\{[^}]*\}",keep,text)
    if name == "CALANUS":
        # Open the destroyed upper roof and expose the stone behind the plaster.
        def ruins(m):
            line=m[0]
            if "heightceiling=264;" in line or 'textureceiling="CMRF01"' in line:
                line=re.sub(r'textureceiling="[^"]+"','textureceiling="F_SKY1"',line)
            return line.replace('"CMWD01"','"CMST02"')
        text=re.sub(r"\bsector\s*\{[^}]*\}",ruins,text)
        # Collapse the sloped roof above the south wing. Keep its control
        # sectors isolated, disabling only the 3D floors bound to this wing.
        def collapse(m):
            line=m[0]
            if "special=160;" in line and ("arg0=570;" in line or
                    ("arg2=16;" in line and re.search(r"\barg0=1220[01238];",line))):
                line=line.replace("special=160;","special=0;")
            return line
        text=re.sub(r"\blinedef\s*\{[^}]*\}",collapse,text)
        text=text.replace('"CMIN01"','"CACVROCK"').replace('"CMEX01"','"CMST03"')
    body=text.encode("utf8")
    data=struct.pack("<4sii",magic,3,12+len(body))+body
    for pos,size,label in [(12,0,name),(12,len(body),"TEXTMAP"),(len(data),0,"ENDMAP")]:
        data+=struct.pack("<ii8s",pos,size,label.encode())
    (SRC / f"maps/{name}.wad").write_bytes(data)


def reduce_surface(d,scale):
    # A simplifier must never weld two bones or two swatches together.
    p,faces=d["position"],d["faces"]
    keys=np.stack([d["bone"],d["material"]],axis=1).astype(np.int32)
    assert not np.ptp(keys[faces],axis=1).any()
    pairs,groups=np.unique(keys[faces[:,0]],axis=0,return_inverse=True)
    parts=[]; triangles=[]; attrs=[]; cursor=0
    for ix,pair in enumerate(pairs):
        sub=faces[groups==ix]
        used,idx=np.unique(sub,return_inverse=True)
        v=p[used].astype(np.float64)
        f=idx.reshape(-1,3).astype(np.int32)
        # Use the surface area at actor scale, retaining small disconnected fittings.
        a,b,c=v[f].transpose(1,0,2)
        area=np.linalg.norm(np.cross(b-a,c-a),axis=1).sum()*scale*scale/2
        budget=max(int(np.ceil(area)),int(np.ceil(np.sqrt(len(f)))))
        # Keep a finer mesh on facial features visible in close conversations.
        if d["joints"][pair[0]] == "head":
            budget=max(budget,int(np.sqrt(budget*len(f))))
        if budget<len(f):
            verts,tris=fs.simplify(v,f,target_count=budget)
            if len(tris) and np.isfinite(verts).all():
                v,f=verts,tris
        parts.append(v); triangles.append(f+cursor); cursor+=len(v)
        attrs.append(np.tile(pair,(len(v),1)))
    d["position"]=np.concatenate(parts).astype(np.float32)
    d["faces"]=np.concatenate(triangles).astype(np.int32)
    d["bone"],d["material"]=np.concatenate(attrs).T


def write(name, value):
    (SRC / name).write_text(value,encoding="utf8",newline="\n")


def debris(models,actors):
    """Use broken local stone and old joists along both sides of the approach."""
    from math import cos, sin, radians
    from random import Random
    rng=Random("CALANUS")
    stone=[];wood=[]

    def piece(mesh,center,dimensions,yaw,pitch,broken):
        x,y,z=center
        width,depth,height=dimensions
        c,s=cos(radians(yaw)),sin(radians(yaw))
        a,b=cos(radians(pitch)),sin(radians(pitch))
        # Start in model coordinates, with the vertical on Y in OBJ files.
        ring=[]
        for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]:
            ring.append((u*width/2,v*depth/2))
        pos=[]
        for t in (-1,1):
            for u,v in ring:
                if broken:
                    u*=rng.uniform(.60,1.18)
                    v*=rng.uniform(.68,1.24)
                h=t*height/2
                p=a*u-b*h
                pos.append((x+c*p-s*v,z+a*h+b*u,y+s*p+c*v))
        mesh.append(pos)

    for side in (-1,1):
        for dist,span in [(0,86),(188,165),(462,242),(737,181)]:
            for j in range(33):
                size=rng.uniform(7,36)
                off=rng.uniform(-span*.42,span*.42)
                lateral=side*(span+off)
                longitudinal=dist+rng.uniform(-span*.62,span*.62)
                piece(stone,(lateral,longitudinal,size*.28),(size,size*.76,size*.58),
                      rng.randrange(180),rng.randrange(-25,26),True)
            piece(wood,(side*span,dist,15),(span,12,10),side*27,10,False)
            piece(wood,(side*span,dist+14,17),(span*.8,9,7),side*61,-12,False)
            if dist>0:
                for row in range(3):
                    for col in range(5-row):
                        piece(stone,(side*(span+col*31),dist+row*3,row*18+9),
                              (31,24,19),rng.randrange(-8,8),-4,True)
                piece(wood,(side*span,dist,52),(174,15,17),side*57,33,False)
    # The two surfaces share a single decoration, with no gameplay collision.
    lines=['Model CaelumChapterDebris','{',f'    Path "{MODEL}"','    DontCullBackFaces','    CorrectPixelStretch']
    for index,(mesh,material) in enumerate([(stone,'CMST03'),(wood,'CMWD03')]):
        obj=['# Caelum Argenteum - Lanus', 'vt 0 0','vt 1 0','vt 1 1','vt 0 1']
        for j,vertices in enumerate(mesh):
            obj.extend('v %.4f %.4f %.4f'%point for point in vertices)
            for face in [(4,3,2,1),(5,6,7,8),(1,2,6,5),(2,3,7,6),(3,4,8,7),(4,1,5,8)]:
                obj.append('f '+' '.join(f'{8*j+v}/{k+1}' for k,v in enumerate(face)))
        name=f'lanus_{material}.obj'
        write(f'{MODEL}/{name}', '\n'.join(obj)+'\n')
        lines.extend([f'    Model {index} "{name}"',f'    Skin {index} "/graphics/caelum/textures/mansion/{material}.png"',
                      f'    FrameIndex QPCR A {index} 0'])
    models.append('\n'.join(lines+['}']))
    actors.append("""class CaelumChapterDebris : Actor
{
    Default { +NOGRAVITY +NOINTERACTION Tag "$CA_CH_HEAD_19"; }
    States { Spawn: QPCR A -1; Stop; }
}""")


def cast():
    root=SRC/MODEL
    root.mkdir(exist_ok=True,parents=True)
    shaders=SRC/"shaders/chapter"
    shaders.mkdir(exist_ok=True,parents=True)
    textures=[]
    for key,(_,_,path,digest) in pack.atlas.items():
        data=(ROOT/path).read_bytes()
        assert hashlib.sha256(data).hexdigest()==digest
        if path.startswith("src/"):
            tex=path[4:]
        else:
            tex=f"{MODEL}/{key}.png"
            (SRC/tex).write_bytes(data)
        textures.append(f'    texture {key}Tex "{tex}"')
    models=[]; actors=[]; surfaces=[]
    for role,title in ROLES.items():
        with np.load(ROOT/f"build/atelier1186/actors/{role}.npz") as source:
            d=dict(source)
        m=d["matrices"][0,d["bone"]]
        pos=np.einsum("nij,nj->ni",m[:,:3,:3],d["position"])+m[:,:3,3]
        h=float(pos[:,2].max())
        if title == "Palomo":
            # The top hat sits above the approved head height. Preserve eye level.
            feathers = list(json.loads(str(d["palette"]))).index("Coat")
            h = float(pos[d["material"] == feathers, 2].max())
        # The review uses 66 units for the normal upright silhouette.
        height=93.333333 if role in (33,108) else 66
        scale=height/h
        original=len(d["faces"])
        reduce_surface(d,scale)
        print(title,original,"->",len(d["faces"]),flush=True)
        (root/f"{title}.iqm").write_bytes(encode(d))
        (root/f"{title}.png").write_bytes((SRC/"models/caelum/inventory/ground_tiers/shields_buckler_shield2_spec.png").read_bytes())
        write(f"shaders/chapter/{title}.fp",pack.shader(json.loads(str(d["palette"]))))
        surfaces.extend([f'material texture "{MODEL}/{title}.png"','{',*textures,f'    shader "shaders/chapter/{title}.fp"','}'])
        total=sum(d["length"])
        frames="\n".join(f"    FrameIndex QP{j//26:02} {chr(65+j%26)} 0 {j}" for j in range(total))
        banks=" ".join(f"QP{j:02} A -1;" for j in range((total+25)//26))
        models.append(f"""Model CaelumScene{title}
{{
    Path "{MODEL}"
    DontCullBackFaces
    Model 0 "{title}.iqm"
    Skin 0 "{title}.png"
    Animation 0 "{title}.iqm"
{frames}
}}""")
        actors.append(f"""class CaelumScene{title} : CaelumSceneFigure
{{
    Default {{ Scale {scale:.8f}; Tag "${TAGS[title]}"; }}
    States {{ Spawn: {banks} Stop; }}
}}""")
    debris(models,actors)
    write("caelum/data/chapter.modeldef","\n".join(models)+"\n")
    write("caelum/data/chapter.gldefs","\n".join(surfaces)+"\n")
    write("caelum/data/CaelumChapterFigures.zs","\n".join(actors)+"\n")
    values=lambda a:",".join(map(str,a))
    write("caelum/data/CaelumChapterClips.zs",f"""// Datos de las pistas aprobadas, en el orden del reparto.
class CaelumChapterClips : Object
{{
    static int FrameFor(int clip,int elapsed)
    {{
        static const int first[]={{ {values(np.cumsum(d['length'])-d['length'])} }};
        static const int length[]={{ {values(d['length'])} }};
        static const int duration[]={{ {values(d['tics'])} }};
        int span=max(length[clip],duration[clip]);
        int phase=clip==6?min(elapsed,span-1):elapsed%span;
        return first[clip]+phase*length[clip]/span;
    }}
}}
""")

if __name__=="__main__":
    estate("CAPRE")
    estate("CALANUS")
    cast()
