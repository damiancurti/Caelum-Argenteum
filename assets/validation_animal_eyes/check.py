"""Audit both cheek surfaces, native MD3 animation frames, skins and deterministic sprite fallbacks."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"build/atlas-lib"),str(ROOT/"assets/generators")]
import generate_atlas_wildlife as wildlife
import generate_riding_horse as horse
from animal_eye_socket import carve, cross


def lateral(mesh,x,z,side):
    depths=[]
    for _,tri in mesh.faces:
        a,b,c=(mesh.vertices[i] for i in tri)
        ab=(b[0]-a[0],b[2]-a[2]);ac=(c[0]-a[0],c[2]-a[2]);p=(x-a[0],z-a[2])
        det=cross(ab,ac)
        if abs(det)<1e-8:continue
        u=cross(p,ac)/det;v=cross(ab,p)/det
        if min(u,v,1-u-v)>=-1e-7:depths.append(side*(a[1]+u*(b[1]-a[1])+v*(c[1]-a[1])))
    return max(depths)


def check(game,out):
    out.mkdir(parents=True,exist_ok=True)
    records={};orbital=[]
    def observed(mesh,part,side,centre,size,depth,*args,**kwargs):
        x,z=centre
        before=lateral(mesh,x,z,side)
        edge=lateral(mesh,x-size[0]*1.15,z,side)
        carve(mesh,part,side,centre,size,depth,*args,**kwargs)
        recess=before-lateral(mesh,x,z,side)
        if abs(recess-depth*1.04)>.001 or abs(edge-lateral(mesh,x-size[0]*1.15,z,side))>.001:
            raise ValueError(f"Unrecessed iris or damaged cheek at {centre}: {recess}")
        orbital.append(round(recess,4))
    wildlife.carve=observed;horse.carve=observed
    try:
        with zipfile.ZipFile(game) as old:
            for name in [*wildlife.WILDLIFE["species"],"Horse"]:
                orbital.clear()
                if name=="Horse":
                    horse.DEST=out/"horse";horse.main()
                    stem="vehicles/riding_horse";blob=(horse.DEST/"riding_horse.md3").read_bytes()
                    skin=(horse.DEST/"riding_horse.png").read_bytes()
                else:
                    stem=f"fauna/{name.lower()}"
                    blob,skin=wildlife.build_model(name,out/"fallbacks")
                    for p in (out/"fallbacks").glob(wildlife.SPRITES[name]+"*.png"):
                        if p.read_bytes()!=(ROOT/"src/sprites/caelum/fauna"/p.name).read_bytes():raise ValueError(p)
                member=f"models/caelum/{stem}.md3"
                previous=old.read(member)
                frames=struct.unpack_from("<i",blob,76)[0];expected=1 if name=="Horse" else 12
                if (len(orbital)!=2 or blob!=(ROOT/"src"/member).read_bytes() or frames!=expected
                    or blob[108:108+frames*56]!=previous[108:108+frames*56]
                    or skin!=old.read(member.replace(".md3",".png"))):
                    raise ValueError(f"Model, original animation bounds or skin mismatch: {name}")
                records[name]={"recess_mu":list(orbital),"frames":frames,"md3_sha256":hashlib.sha256(blob).hexdigest()}
    finally:
        wildlife.carve=carve;horse.carve=carve
    return records


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path);parser.add_argument("out",type=Path)
    a=parser.parse_args()
    (a.out/"geometry.json").write_text(json.dumps(check(a.game,a.out),indent=2)+"\n")
