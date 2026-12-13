"""Bake player poses, including independent head/hair choices, from both native rigs."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import argparse
import math
import numpy as np
from PIL import Image

from bake_world_figures import ALPHABET, DATA, OUT, sheet
from render_native_sprites import SRC, mesh, render
from held_weapon_geometry import DESIGN, WEAPONS

FRAMES=33
GESTURES=60
HEAD_CELL=72


def rig(sample):
    return ("players",sample) if sample<FRAMES else ("actions",sample-FRAMES)


def part(folder,name,skin,frame):
    portrait = name.startswith(("head0_", "head1_"))
    if portrait:
        folder="portraits/"+folder
    material="portraits/players/" if portrait or skin in ("hskin0","hskin1","hskin2") else "players/"
    return ("models/caelum/"+folder+"/"+name+".md3",
            "models/caelum/"+material+skin+".png" if skin!="@occlude" else skin,
            {},frame,(1.,1.,1.))


def bank(i):
    return ALPHABET[i//1296]+ALPHABET[i//36%36]+ALPHABET[i%36]


def bodies(job):
    identity,gloves,tone=job
    folder=OUT/f"player{identity}"/f"{int(gloves)}_{tone}"
    folder.mkdir(parents=True,exist_ok=True)
    key=f"b{identity}"
    prefix="Q" if gloves else "P"
    skin=(6+(identity-6)//2*3+tone if identity>=6 else 3+tone if identity in (2,3) else tone)
    lines=[]
    for sample in range(FRAMES+GESTURES):
        tree,frame=rig(sample)
        parts=[part(tree,key+"_"+s,key,frame) for s in ("shirt","trousers","belt","boots")]
        parts.append(part(tree,key+("_gloves" if gloves else "_hands"),key if gloves else f"hskin{skin}",frame))
        if sample<FRAMES:
            code=prefix+f"{identity*6+tone*2+frame//26:03}"
            # Existing carbine/shotgun states carry the ready, aimed and reload grip.
            weapon="w2_1" if frame in (*range(18,23),26,27,28) else "w14_1" if frame in (23,24,25) else None
        else:
            code="Y"+bank((((identity*2+int(gloves))*3+tone)*3)+frame//26)
            weapon="w0_1" if 40<=frame<55 else "w2_1" if frame>=55 else None
        if weapon:
            kind = int(weapon[1:].split("_")[0])
            pose = DESIGN["weapons"][WEAPONS[kind]][0]
            sleeve = pose if "right" in DESIGN["styles"][pose] else "single"
            held = "held/" + tree
            parts[0] = part(held, sleeve + "/" + key + "_shirt", key, frame)
            hand = key + ("_gloves" if gloves else "_hands")
            parts[4] = part(held, pose + "/" + hand, key if gloves else f"hskin{skin}", frame)
            parts.append(part(held, weapon, "gear/" + weapon, frame))
        if tree=="actions" and 35<=frame<40:
            parts.append(("models/caelum/actions/tarot.md3","graphics/caelum/icons/ca_tarot_back.png",{},frame,(1.,1.,1.)))
        sheet(parts,code,chr(65+frame%26),folder,lines,density=.8)
    target=folder/"frames.textures"
    target.write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    return target.relative_to(SRC).as_posix()


def head_poses(identity):
    frames=[]
    for sample in range(FRAMES+GESTURES):
        tree,frame=rig(sample)
        pos=mesh(f"models/caelum/{tree}/head{identity}_0.md3")[0].positions[frame]
        frames.append(pos[::8].astype(float))
    vertices=np.stack(frames)
    centers=(vertices.max(axis=1)+vertices.min(axis=1))/2
    local=vertices-centers[:,None,:]
    # Group similar head tilts after removing translation. Every actual
    # animation frame retains its own attachment point on the native body.
    selected=[0]
    def deviation(i):
        return np.sqrt(((local-local[i])**2).sum(axis=2).mean(axis=1))
    errors=deviation(0)
    while errors.max()>1.15 and len(selected)<12:
        i=int(errors.argmax());selected.append(i)
        errors=np.minimum(errors,deviation(i))
    groups=np.argmin([deviation(i) for i in selected],axis=0)
    return centers,selected,groups


def strip(path,parts,anchor):
    page=Image.new("RGBA",(HEAD_CELL*8,HEAD_CELL))
    for i in range(8):
        im,(x,y),d=render(parts,-i*math.pi/4,density=1.,anchor=anchor)
        dx,dy=HEAD_CELL//2-x,HEAD_CELL//2-y
        bounds=im.getbbox()
        if bounds and (dx+bounds[0]<0 or dy+bounds[1]<0 or dx+bounds[2]>HEAD_CELL or dy+bounds[3]>HEAD_CELL):
            raise ValueError(f"Head cell clips {path}: {bounds}, {dx}, {dy}")
        page.paste(im,(i*HEAD_CELL+dx,dy),None)
    page.save(path,compress_level=5)
    return path.relative_to(SRC).as_posix()


def layers(identity,tree,frame):
    for face in range(8):
        for tone in range(3):
            stem=f"head{identity}_{face}"
            yield "f",face,tone,[part(tree,stem,stem+f"_{tone}",frame)]
    beast=identity>=6
    for style in range(int(beast),8):
        for color in range(3 if beast else 6):
            stem=f"mane{identity}_{style}" if beast else f"hair{identity}_{style}"
            skin=f"head{identity}_0_{color}" if beast else stem+f"_{color}"
            yield "h",style,color,[part(tree,f"head{identity}_0","@occlude",frame),
                                   part(tree,stem,skin,frame)]


def heads(identity):
    centers,selected,groups=head_poses(identity)
    folder=OUT/f"head{identity}";folder.mkdir(exist_ok=True,parents=True)
    target=folder/"frames.textures"
    with target.open("w",encoding="utf8",newline="\n") as out:
        for group,sample in enumerate(selected):
            tree,frame=rig(sample)
            paths={(layer,style,tint):strip(folder/f"{layer}{group}_{style}_{tint}.png",parts,centers[sample])
                   for layer,style,tint,parts in layers(identity,tree,frame)}
            for look,tone,face,style,color in looks(identity):
                fp=paths["f",face,tone]
                hp=paths.get(("h",style,color))
                code="V"+bank(look)
                for i in range(8):
                    hair=f' Patch "{hp}", {-i*HEAD_CELL}, 0' if hp else ""
                    out.write(f'Sprite "{code}{chr(65+group)}{i+1}", {HEAD_CELL}, {HEAD_CELL} {{ Offset {HEAD_CELL//2}, {HEAD_CELL//2} YScale 1.2 Patch "{fp}", {-i*HEAD_CELL}, 0{hair} }}\n')
    return target.relative_to(SRC).as_posix(),centers,groups


def looks(identity):
    for tone in range(3):
        for face in range(8):
            for style in range(8):
                base=((identity*3+tone)*8+face)*8+style
                if identity<6:
                    for color in range(6):
                        yield base*6+color,tone,face,style,color
                else:
                    yield 6*3*8*8*5+base,tone,face,style,tone


def registry(poses):
    lines=["// Variantes de los mismos modelos en el renderizador por software.",
           "class CaelumAppearanceDetailsRegistry : Actor", "{", "    States", "    {", "    Spawn:"]
    for identity in range(14):
        for index,*_ in looks(identity):
            lines.extend([f"    Look{index}:",f"        V{bank(index)} A 1;"])
    lines.extend(["        Stop;", "    }", "}"])
    (SRC/"caelum/character/CaelumAppearanceDetailsRegistry.zs").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    source=["// Puntos de unión y giros tomados de los mismos modelos del cuerpo y la cabeza.",
            "class CaelumPaintedPlayer : Actor", "{",
            "    static clearscope int,Vector3 HeadPose(int id,int sample)", "    {"]
    rows=[]
    for name,centers,groups in poses:
        rows.extend((group,*center) for group,center in zip(groups,centers))
    source.extend(("        static const double pose[]={",
        ",\n".join("            "+",".join(f"{x:.3f}" for x in row) for row in rows),"        };",
        f"        int k=(Clamp(id,0,13)*{FRAMES+GESTURES}+Clamp(sample,0,{FRAMES+GESTURES-1}))*4;",
        "        return int(pose[k]), (pose[k+1],pose[k+2],pose[k+3]);","    }",
        "    static int Gesture(int id,bool gloves,int tone,int frame)","    {",
        "        int index=((id*2+int(gloves))*3+tone)*3+frame/26;",
        '        let state=GetDefaultByType("CaelumPaintedPlayer").FindStateByString(String.Format("Gesture%d",index),true);',
        "        return state==null?-1:state.sprite;","    }","    States {","    Spawn: TNT1 A -1; Stop;"))
    for i in range(14*2*3*3):
        source.extend((f"    Gesture{i}: Y{bank(i)} A -1; Stop;",))
    source.extend(("    }","}"))
    (DATA/"CaelumPaintedPlayer.zs").write_text("\n".join(source)+"\n",encoding="utf8",newline="\n")


def main(workers):
    jobs=[(i,g,t) for i in range(14) for g in (False,True) for t in range(3)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        poses=list(pool.map(heads,range(14)))
        pages=list(pool.map(bodies,jobs))
    registry(poses)
    (DATA/"painted_players.textures").write_text("".join(f'#include "{p}"\n' for p in [*pages,*(s[0] for s in poses)]),encoding="utf8",newline="\n")
    print(f"14 bodies, 33 locomotion poses and 60 action samples, {sum(len(set(g)) for _,_,g in poses)} native head orientations")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--workers",type=int,default=6)
    main(p.parse_args().workers)
