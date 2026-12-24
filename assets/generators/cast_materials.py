"""Register the authored portraits and rest-pose materials for #1121.

The installed reference meshes remain inputs. Use --check to compare every
new MD3 and registration byte for byte without changing any source files.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import numpy as np
from character_mesh_frames import ROOT, Surface, encode, read_model, subset
from generate_native_creatures import DESIGN, demon
from generate_port_troops import attire, equipment_stems
from generate_resident_models import ROWS, Attachment, extended
from palomo_art import rest_uv
from port_materials import player_part
from port_troop_rifle import posed_body, posed_gun, sleeve_joints
from sculpted_character_art import surfaces

SRC=ROOT/"src"
ART=ROOT/"assets/source/art"
SPEC=json.loads((ART/"cast_1121/design.json").read_bytes())
MODELS=SRC/"models/caelum"
OUT=MODELS/"cast"
STUDY=ROOT/"assets/validation_creature_surfaces"
sys.path.insert(0,str(STUDY))
from expression import shape_face, unwrap

CHECK="--check" in sys.argv
data={}
defs=[]
grid=np.array([8.,4.])


def emit(path,raw):
    if isinstance(raw,str):
        raw=(raw.rstrip()+"\n").encode()
    if CHECK:
        if path.read_bytes()!=raw:
            raise ValueError(f"Regenerate {path}")
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    data[path.relative_to(ROOT).as_posix()]=sha256(raw).hexdigest()


def skin(name,source,shader,**textures):
    """Use the original image bytes under a separate material name."""
    target=OUT/(name+".png")
    emit(target,source.read_bytes())
    tex=target.relative_to(SRC).as_posix()
    defs.extend([f'material texture "{tex}"','{'])
    for label,asset in textures.items():
        if not (SRC/asset).is_file():raise ValueError(asset)
        defs.append(f'    texture {label} "{asset}"')
    defs.extend([f'    shader "shaders/caelum/{shader}.fp"','}'])
    return tex


def wardrobe(key,source):
    return skin(key,source,"cast_cloth",weaveTex="models/caelum/rig/weave46.png",
                studyTex="graphics/ca_period/portstudy.png",hardwareTex="graphics/ca_period/surfaces.png")


def merged(parts):
    # Preserve draw order and the native MD3 surface limits.
    group=[]
    count=faces=0
    def combine():
        offsets=np.cumsum([0]+[len(s.uv) for s in group[:-1]])
        return Surface(np.concatenate([s.positions for s in group],axis=1),
                       np.concatenate([s.faces+n for s,n in zip(group,offsets,strict=True)]),
                       np.concatenate([s.uv for s in group]),group[0].shader)
    for s in parts:
        if group and (s.shader!=group[-1].shader or count+len(s.uv)>4096 or faces+len(s.faces)>8192):
            yield combine()
            count=faces=0
            group=[]
        group.append(s)
        count+=len(s.uv)
        faces+=len(s.faces)
    if group:yield combine()


def export(key,parts,frames):
    layers=list(merged(parts))
    for s in layers:
        assert (SRC/s.shader).is_file(),s.shader
        assert len(s.positions)==frames and np.isfinite(s.uv).all()
        assert np.all(s.uv>=0) and np.all(s.uv<=1),(key,s.shader,s.uv.min(),s.uv.max())
    raw=encode(key,layers)
    for a,b in zip(layers,read_model(raw),strict=True):
        assert a.shader==b.shader and np.array_equal(a.faces,b.faces)
        assert np.allclose(a.positions,b.positions,atol=1/128)
    emit(OUT/(key+".md3"),raw)


def model(stem):
    return read_model((MODELS/(stem+".md3")).read_bytes())


def fit_cheeks(part):
    """Set Caella's applied brow and smile ridges into her specific adult skull."""
    from scipy.interpolate import LinearNDInterpolator
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    triangles=part.faces
    pairs=(triangles.ravel(),triangles[:,[1,2,0]].ravel())
    graph=coo_matrix((np.ones(triangles.size),pairs),shape=(len(part.uv),)*2)
    count,labels=connected_components(graph,directed=False)
    groups=[np.flatnonzero(labels==i) for i in range(count)]
    skull=max(groups,key=len)
    neutral=part.positions[0].astype(float)
    front=neutral[skull]
    front=front[front[:,0]>3]
    surface=LinearNDInterpolator(front[:,1:],front[:,0])
    delta=np.zeros_like(neutral)
    fitted=0
    for ind in groups:
        # These two bilateral appliques meet the brow and the side of the
        # nose. Keep the orbital rim, eye shells, projecting nose and ears.
        if len(ind) not in (29,32):continue
        points=neutral[ind]
        stand=points[:,0]-surface(points[:,1:])
        assert np.isfinite(stand).all()
        limit=.68 if len(ind)==32 else .34
        delta[ind,0]=np.minimum(0.,-.23+limit*np.tanh(stand/1.45)-stand)
        fitted+=1
    assert fitted==4
    follow(part.positions,neutral,delta,[skull],whole=True)


def follow(poses,neutral,delta,joints,whole=False):
    # Express a rest-pose correction in each animated joint's own basis.
    for pose in poses:
        for ind in joints:
            a=neutral[ind];b=pose[ind]
            u,_,vt=np.linalg.svd((a-a.mean(0)).T@(b-b.mean(0)))
            if np.linalg.det(u@vt)<0:u[:,-1]*=-1
            mask=slice(None) if whole else ind
            pose[mask]+=delta[mask]@u@vt


def portrait(identity,face,style,look,ronnie=False):
    # Select exactly the same module/skin pairs as CaelumFamilyModels.
    prefix="portraits/players" if identity<2 else "players"
    stem=f"{prefix}/head{identity}_{face}"
    path=f"models/caelum/{stem}_{look['tone']}.png"
    if ronnie:
        path=skin("lilac",SRC/"filter/game-doom"/path,"cast_tint")
    layers=[]
    for i,part in enumerate(model(stem)):
        if identity==5 and i==0:fit_cheeks(part)
        part.shader=path
        layers.append(extended(part,"head",False))
    if style is not None:
        hair=f"players/hair{identity}_{style}"
        for part in model(hair):
            if identity==5:
                # The projecting crown of the goblin profile meets this cut at z=171.
                # Lift the roots with the skull in every pose to avoid a bald seam.
                neutral=part.positions[0].astype(float)
                lift=np.zeros_like(neutral)
                lift[:,2]=.82*np.clip((neutral[:,2]-164)/6,0,1)
                follow(part.positions,neutral,lift,[np.arange(len(lift))])
            part.shader=f"models/caelum/{hair}_{look['hair']}.png"
            layers.append(extended(part,"hair",False))
    return layers


def residents():
    for name,look in SPEC["residents"].items():
        row=next(r for r in ROWS if r[0]==name)
        _,_,identity,face,style=row[:5]
        key=name.lower()
        dye=wardrobe(key,MODELS/"residents"/(key+".png"))
        original=model("residents/"+key)
        # Each pre-portrait export has one surface per body module, then
        # the retired head/hair, then the unique coat and shoulder pieces.
        old=[*original[:5],*original[6+int(style is not None):]]
        # Use the same held shirt, palm and weapon as the player's catalogued
        # grip. Leave the unarmed death/impact frames as originally authored.
        grips=(SRC/"caelum/data/CaelumHeldPoses.zs").read_text("utf8").split("poses[]={")[1].split("};")[0]
        pose=json.loads("["+grips+"]")[row[5]]
        for slot,stem in [(0,"single/b%d_shirt"),(4,pose+"/b%d_hands")]:
            (piece,)=model("held/players/"+stem%identity)
            for frame in (*range(12),29,30,31,32):
                old[slot].positions[frame]=piece.positions[frame]
        for s in old:
            s.shader=dye
            s.uv=rest_uv(s)
        if identity in (0,5):
            old[4].uv=model(f"players/b{identity}_hands")[0].uv
            old[4].shader=f"models/caelum/portraits/players/hskin{look['tone']}.png"
        if name=="Rulo":
            old[4].uv+=[.25,.5]
        # Face, eyelids, eyes, ears, neck and hairstyle keep their own UVs.
        export(key,old+portrait(identity,face,style,look,name=="Ronnie"),35)


def bandits():
    look=SPEC["bandit"]
    face=look["face"]
    blade,rifle,_=equipment_stems("bandit")
    fabric=wardrobe("bandit",MODELS/"troops/bandit0.png")
    coat=attire("bandit")
    # Fit the neckerchief over the full-resolution collar, leaving the
    # original folded end on the chest and the nape against the skin.
    knot=coat.parts[0].vertices
    knot[:,:2]*=1.+.18*np.clip((143-knot[:,2:])/8,0,1)
    knot[:,2]-=2.5*np.clip((143-knot[:,2])/10,0,1)
    coat.parts[1].vertices[:,0]+=1.7
    track=Attachment("b0_shirt")
    for gun in (False,True):
        parts=[]
        for item in ("shirt","trousers","boots","belt"):
            stem="players/b0_"+item
            if item=="shirt" and not gun:stem="held/players/single/b0_shirt"
            (s,)=model(stem)
            if item=="shirt" and gun:s=posed_body(s,"shirt",sleeve_joints())
            parts.append(s)
        for s in surfaces(coat.parts,fabric,lambda piece:track.fit(piece.vertices)):
            parts.append(s)
        for s in parts:
            s.shader=fabric
            s.uv=rest_uv(s)
            s.uv[:,1]*=.5
        layers=[extended(s,"clothing",False) for s in parts]
        layers+=portrait(look["identity"],face,look["style"],look)
        hand="players/b0_hands" if gun else "held/players/edge/b0_hands"
        layers.append(player_part(hand,f"models/caelum/portraits/players/hskin{look['tone']}.png",gun))
        weapon=rifle if gun else blade
        path=f"models/caelum/players/gear/{weapon}.png"
        if gun:
            pieces=model("players/gear/"+rifle)
            points=np.concatenate([s.positions[0] for s in pieces])
            x=points[:,0]
            bore=points[x>x.max()-2].mean(0)-points[x<x.min()+2].mean(0)
            for s in pieces:
                s=posed_gun(s,bore)
                s.shader=path
                layers.append(extended(s,"gear",False))
        else:layers.append(player_part("held/players/"+blade,path))
        export("bandit0_"+("rifle" if gun else "blade"),layers,35)


def demon_surfaces(spec,king=False):
    # Share a single chart across idle, walking, breath, impact, rest, fall
    # and the entire 16-frame contact motion. The stage is never a UV source.
    key=spec["identity"]
    folder="creatures/"+key+"/"
    origin=MODELS/folder/(spec["reference"]+".png")
    dye=wardrobe(key,origin)
    plates=ART/"demon_detail_1048"
    for plate in json.loads((plates/"STUDY.json").read_bytes())["plates"]:
        assert sha256((plates/plate["file"]).read_bytes()).hexdigest()==plate["sha256"]
    face=skin("king" if king else "expressions",plates/"expressions.png","cast_king" if king else "cast_copper",dyeTex=dye)
    palms=skin("king_hands" if king else "hands",plates/"hands.png","cast_king_hands" if king else "cast_hands")
    ref=model(folder+spec["reference"])
    neutral=np.concatenate([s.positions[0] for s in ref]).astype(float)
    surfaces_uv=np.concatenate([s.uv for s in ref])
    pieces=demon(key)
    uv=np.concatenate([p.uv for p in pieces])
    cells=np.floor(uv*grid)
    ids=cells@[1,8]
    assert np.array_equal(cells,np.floor(surfaces_uv*grid))
    groups=defaultdict(list)
    cursor=0
    parts=[]
    for piece in pieces:
        ind=np.arange(cursor,cursor+len(piece.vertices))
        groups[piece.joint].extend(ind)
        parts.append((piece.joint,ind,int(ids[cursor])))
        cursor+=len(ind)
    assert cursor==len(neutral)
    v=neutral.copy()
    h=spec["study_height"]
    shape_face(v,ids,king,h)
    if king:
        # Match the #1046 tunic study in bind space instead of the old baked ramp.
        cloth=(ids>=10)&(ids<=16)
        x,y,z=neutral[cloth].T/neutral[:,2].max()
        uv[cloth]=(cells[cloth]+np.column_stack((.035+.93*(.5+y+.36*x),
            .04+.92*(.04+.91*z+.17*x))))/grid
    hands=np.zeros(len(v),bool)
    head=np.zeros(len(v),bool)
    for joint,ii,mat in parts:
        if joint=="head" and mat in (0,1,2,4,5,6,7):
            head[ii]=True
            # Pack the original eye and face study landmarks into the mesh.
            # The projection will follow the head even during the fall.
            yz=v[ii,1:]/[h,1.2*h]
            uv[ii]=(cells[ii]+.04+.92*np.clip((yz+[.16,-.70])/[.32,.34],0,1))/grid
        if mat==0 and joint.startswith(("hand","arm")):
            hands[ii]=True
            if len(ii)==38:
                digits=[j for k,j,m in parts if k==joint and m==0 and len(j)==38]
                digits.sort(key=lambda j:neutral[j,0].mean())
                kind=next(i for i,j in enumerate(digits) if j is ii)
            else:kind={42:4,106:5,53:6}[len(ii)]
            unwrap(v,uv,ii,kind)
            # Encode handedness in the atlas half, independent of map position.
            uv[ii,0]=(uv[ii,0]+int(neutral[ii,1].mean()>0))*.5
    assert hands.sum()==706
    offsets=v-neutral
    changed=[np.array(ind) for ind in groups.values() if np.any(offsets[ind])]
    # Select the forward-facing side of the neutral skull only, so the
    # portrait cannot appear at the nape. All poses share these triangle IDs.
    triangles=np.concatenate([s.faces+n for n,s in zip(np.cumsum([0]+[len(p.uv) for p in ref[:-1]]),ref)])
    front=head[triangles].all(1) & (neutral[triangles,0].mean(1)>0)
    fingers=hands[triangles].all(1)
    ordinary=~(fingers|front)
    masks=[(ordinary,dye),(front,face),(fingers,palms)]
    for frame in DESIGN[key][2].split()+["slam" if king else key]:
        attack=frame==key
        source=model(("enemy_attacks/" if attack else folder)+frame)
        for a,b in zip(source,ref,strict=True):
            assert np.array_equal(a.faces,b.faces) and np.array_equal(a.uv,b.uv)
        # Rotate the local lid and knuckle corrections with the original joint.
        xyz=np.concatenate([s.positions for s in source],axis=1).astype(float)
        follow(xyz,neutral,offsets,changed)
        layers=[]
        start=0
        for s in ref:
            stop=start+len(s.faces)
            for mask,texture in masks:
                target=subset(Surface(xyz,triangles[start:stop],uv,texture),mask[start:stop])
                if target is not None:
                    layers.append(target)
            start=stop
        assert sum(len(p.faces) for p in layers)==len(triangles)
        layers.sort(key=lambda p:p.shader)
        export(frame,layers,len(source[0].positions))


def shader_sources():
    # Keep the exact cloth response of the playable shirt and the normal-based
    # highlights of the port equipment. No derivatives of the lighting ramp.
    folder=SRC/"shaders/caelum"
    cloth=(folder/"cloth_shirt.fp").read_text("utf8").replace("brighttexture","weaveTex")
    cloth=cloth.replace("#define SHIRT 1","#define WAISTCOAT 1")
    cloth=cloth.replace("1.65*gather*folds","0.97*gather*folds")
    # The troop sheet has extra equipment below its four clothing rows.
    cloth=cloth.replace("vec2 grid=vec2(8.,ROWS);",
                        "ivec2 atlas=textureSize(tex,0);\n    vec2 grid=vec2(8.,atlas.x<2*atlas.y?8.:ROWS);")
    split="    if (id<10. || id>16.)"
    assert cloth.count(split)==1
    extra=(Path(__file__).with_name("cast_trim.glsl")).read_text("utf8")
    emit(folder/"cast_cloth.fp",cloth.replace(split,extra.rstrip()+"\n"+split))
    # Use the two original reference sheets directly as albedo, with no light emission.
    hands=(STUDY/"hands.fp").read_text("utf8")
    assert hands.count("sign(pixelpos.z)")==1
    hands=hands.replace("vTexCoord.x*8.","vTexCoord.x*16.").replace("floor(vTexCoord.x*16.)","mod(floor(vTexCoord.x*16.),8.)")
    hands=hands.replace("sign(pixelpos.z)","vTexCoord.x<.5?-1.:1.")
    hands=hands.replace("texture(brighttexture,","getTexel(")
    emit(folder/"cast_hands.fp",hands)


def registrations():
    # Preserve frame numbers, actor scales, weapon layers and painted aliases.
    # Keep resident weapon skin paths separate from the fitted hand poses.
    mansion={n.lower() for n in SPEC["residents"]}
    names=mansion|{"bandit0_blade","bandit0_rifle","mandinga"}
    names.update(DESIGN["mandinga"][2].split())
    expected=set()
    for group in ("native_creatures","enemy_attacks","resident_models","port_troops","painted_figures"):
        file=SRC/"caelum/data"/(group+".modeldef")
        def patch(m):
            cls,block=m.groups()
            match=re.search(r'    Model 0 "([^"]+)\.md3"',block)
            if match is None or match[1] not in names:return m[0]
            stem=match[1]
            if stem not in mansion and cls not in ("CaelumMandinga","CaelumTravelBandit","CaelumTravelCarbineBandit"):
                return m[0]
            expected.add(stem)
            new=re.sub(r'    Path "models/caelum/[^"]+"', '    Path "models/caelum/cast"',block,count=1)
            new=re.sub(r'    Skin 0 "[^"]+"\n','',new)
            if stem in mansion:
                new=new.replace('Path "models/caelum/players/gear"\n    Model 1','Path "models/caelum/held/players"\n    Model 1')
                if 'Path "models/caelum/players/gear"' not in new:
                    new=new.replace('    Skin 1 "', '    Path "models/caelum/players/gear"\n    Skin 1 "')
            return "Model "+cls+new
        raw=file.read_bytes()
        text=raw.decode().replace("\r\n","\n")
        updated=re.sub(r'^Model (\w+)(\s*\{[^}]*\})',patch,text,flags=re.M)
        if updated!=text and CHECK:raise ValueError(file)
        if updated!=text:
            file.write_bytes(updated.replace("\n","\r\n" if b"\r\n" in raw else "\n").encode())
    assert expected==names,expected^names
    emit(SRC/"caelum/data/cast_materials.gldefs","\n".join(defs))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.parse_args()
    residents()
    bandits()
    demon_surfaces(SPEC["demon"])
    shader_sources()
    registrations()
    assert (SRC/"GLDEFS").read_text("utf8").count('#include "caelum/data/cast_materials.gldefs"')==1
    for shader in ("cast_copper","cast_tint"):
        source=SRC/"shaders/caelum"/(shader+".fp")
        data[source.relative_to(ROOT).as_posix()]=sha256(source.read_bytes()).hexdigest()
    emit(ART/"cast_1121/outputs.json",json.dumps(data,sort_keys=True,indent=2))
    print("Verified" if CHECK else "Generated",len(data),"art outputs for #1121")


if __name__=="__main__":
    main()
