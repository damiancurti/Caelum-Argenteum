"""Place the approved #1192 weapons on the ground at the scale of the fitting room."""
import json
import sys
from build_prologue_cast import ROOT, SRC, MODEL, reduce_surface, write, encode, pack
import numpy as np

sys.path.insert(0,str(ROOT/"assets/validation_1192"))
SCALE = float((ROOT/'assets/validation_1192/stage.py').read_text('utf8').split('SCALE = ')[1].splitlines()[0])


def project(row):
    with np.load(ROOT/f"build/armory1192/actors/{row['id']}.npz") as data:
        rig=dict(data)
    parts=["hand.R","hand.L"] if row["hands"]==3 else ["weapon","chain"]
    selected=np.isin(rig["joints"],parts)[rig["bone"]]
    faces=rig["faces"][selected[rig["faces"]].all(axis=1)]
    used,indices=np.unique(faces,return_inverse=True)
    bones=rig["matrices"][0,rig["bone"][used]]
    pos=np.einsum("nij,nj->ni",bones[:,:3,:3],rig["position"][used])+bones[:,:3,3]
    # Support the item on the broadest plane of its oriented bounding box.
    axes=np.linalg.eigh(np.cov(pos.T))[1][:,::-1]
    for axis in axes.T:
        if axis[np.argmax(abs(axis))]<0:
            axis*=-1
    if np.linalg.det(axes)<0:
        axes[:,1]*=-1
    pos=pos@axes
    pos[:,:2]-=(pos[:,:2].min(0)+pos[:,:2].max(0))/2
    pos[:,2]-=pos[:,2].min()
    mesh=dict(position=pos,bone=np.zeros(len(pos),np.int32),material=rig["material"][used],
              faces=indices.reshape(-1,3),joints=["weapon"],matrices=np.eye(4)[None,None],length=[1])
    reduce_surface(mesh,SCALE)
    mesh["position"][:,2]-=mesh["position"][:,2].min()
    return encode(mesh)


def main():
    entries=json.loads((ROOT/"build/armory1192/catalogue.json").read_bytes())
    models=[]; surfaces=[]; banks=[]
    textures=[]
    for key,(_,_,path,_) in pack.atlas.items():
        tex=path[4:] if path.startswith("src/") else f"{MODEL}/{key}.png"
        textures.append(f'    texture {key}Tex "{tex}"')
    for i,row in enumerate(entries):
        assert i==row["id"]-1
        key=f"w{i}"
        (SRC/MODEL/f"{key}.iqm").write_bytes(project(row))
        banks.append(f"QW{i:02} ABC -1;")
        for level,palette in enumerate(row["paints"]):
            finish=f"{key}_{level}"
            (SRC/MODEL/f"{finish}.png").write_bytes((SRC/MODEL/"Domingo.png").read_bytes())
            write(f"shaders/chapter/{finish}.fp",pack.shader(palette))
            surfaces.extend([f'material texture "{MODEL}/{finish}.png"','{',*textures,f'    shader "shaders/chapter/{finish}.fp"','}'])
            models.append(f"""Model CaelumWeaponPickup
{{
    Path "{MODEL}"
    Model 0 "{key}.iqm"
    Skin 0 "{finish}.png"
    DontCullBackFaces
    Scale {SCALE} {SCALE} {SCALE}
    FrameIndex QW{i:02} {chr(65+level)} 0 0
}}""")
    write("caelum/data/chapter_arms.modeldef","\n".join(models)+"\n")
    write("caelum/data/chapter_arms.gldefs","\n".join(surfaces)+"\n")
    write("caelum/data/CaelumChapterArms.zs","class CaelumChapterArms : Actor\n{\n    States { Spawn: "+" ".join(banks)+" Stop; }\n}\n")

if __name__=="__main__":
    main()
