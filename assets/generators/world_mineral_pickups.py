"""Bake fractured ore, natural crystals and alternate lapidary cuts for loose world materials."""
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import re
import struct
import zlib

from PIL import Image
import numpy as np
from character_mesh_frames import Surface, encode, read_model
from generate_environment_models import Mesh
from generate_world_prop_forms import SRC,MODEL_DIR,ROOT,asset_write
from world_prop_forms import Original
from world_mineral_facets import PALETTES, face_uv, paint

REG=ROOT/"assets/source/art/world_prop_forms/LOOSE_MINERALS.json"
FRAMES=SRC/"caelum/data/world_mineral_pickups.modeldef"


def donor_rows():
    pattern=r'Path "([^"]+)" Model 0 "([^"]+)"\s+Scale (\S+) .*?FrameIndex M(\d+) A'
    for filename in ["inventory_gems.modeldef","inventory_ores.modeldef","chemistry_resources.modeldef"]:
        for directory,model,scale,num in re.findall(pattern,(SRC/"caelum/data"/filename).read_text(),re.I):
            n=int(num)
            if n not in (*range(49,53),*range(54,59),*range(61,67),92,93):continue
            yield n,Path(directory)/model,float(scale)


def point_crystal(mesh,mat,base,width,height,sides,tilt,cut=False):
    x,y,z=base
    rings=[]
    levels=[(0,.53),(.30,.94),(.70,1.0),(.89,.72),(1.,.40)] if cut else [(0,.75),(.22,1),(.68,.94),(1,.14)]
    for j,(rise,rad) in enumerate(levels):
        spin=.27*(j%2) if cut else .08*(j%2)
        ring=[]
        for i in range(sides):
            a=math.tau*i/sides+spin
            ring.append((x+width*rad*math.cos(a)+tilt[0]*rise,y+height*rise,
                         z+width*rad*math.sin(a)*(.81 if cut else .9)+tilt[1]*rise))
        rings.append(ring)
    for j in range(len(rings)-1):
        for i in range(sides):
            a,b=rings[j][i-1],rings[j][i]
            c,d=rings[j+1][i],rings[j+1][i-1]
            mesh.add_triangle(mat,(a,c,b));mesh.add_triangle(mat,(a,d,c))
    for j in (0,-1):
        center=np.mean(rings[j],axis=0)
        for i in range(sides):mesh.add_triangle(mat,(center,rings[j][i-1],rings[j][i]))


def sculpt(num,stem,form):
    mesh=Mesh(stem)
    mineral=stem.removeprefix("raw_").removesuffix("_gem")
    reagent=num in (92,93)
    host="models/caelum/world/environment/rock_granite.png"
    mat=(f"models/caelum/world/alchemy_ingredients/{'salt' if num==92 else 'sulfur'}_shade5.png"
         if reagent else f"models/caelum/world/resources/ca_vein_{mineral}.png")
    if 49<=num<=52:
        # A high crown on the first alternate and a broad step cut on the second.
        point_crystal(mesh,mat,(0,0,0),13 if form==1 else 16,22 if form==1 else 14,
                      6 if form==1 else 8,(0,0),True)
    elif 54<=num<=58 or reagent:
        mesh.add_ellipsoid(mat if reagent else host,(0,4,0),(13,5,9),num,3,7,.17)
        positions=[(-5,4,-1,6,17,-3),(6,4,2,4.5,11,4)] if form==1 else [
            (-7,3,2,4.5,9,-5),(-2,4,-2,5,13,-1),(5,4,-1,4.5,16,4),(7,3,4,3,10,5)]
        for x,y,z,w,h,t in positions:point_crystal(mesh,mat,(x,y,z),w,h,5 if reagent else 6,(t,2))
    else:
        # Dark coal bodies, metallic seams and protruding angular nodules keep
        # each raw material distinct from its ingot and finished jewellery.
        mesh.add_ellipsoid(mat if mineral=="coal" else host,(0,7,0),(14,8.4,10),num+form*5,4,7,.26)
        positions=[(-6,10,4,6,8),(4,13,-2,6,5),(9,8,1,4,5)] if form==1 else [
            (-9,6,1,6,6),(-4,9,6,4,5),(3,8,4,4,5),(6,12,0,6,8),(11,5,-1,4,4)]
        for i,(x,y,z,w,h) in enumerate(positions):
            mesh.add_ellipsoid(mat,(x,y,z),(w,h,w*.8),num+form+i,3,5,.23)
    return mesh


def native(mesh,source_span,original_scale,mineral):
    verts=np.array(mesh.vertices)
    low,high=verts.min(0),verts.max(0)
    span=high-low
    # MD3 coordinates face +X, Z up. Keep the historical physical art scale.
    factor=max(source_span)*original_scale/max(span)
    verts=(verts-[(low[0]+high[0])/2,low[1],(low[2]+high[2])/2])*factor
    verts=verts[:,[0,2,1]]*[1,-1,1]
    groups=defaultdict(list)
    for mat,ids in mesh.faces:
        for i in range(1,len(ids)-1):groups[mat].append((ids[0]-1,ids[i]-1,ids[i+1]-1))
    surfs=[]
    for mat,tri in groups.items():
        assert (SRC/mat).is_file(),mat
        material="host" if mat.endswith("/rock_granite.png") else mineral
        shader=(MODEL_DIR/f"facet_{material}.png").as_posix()
        corners=verts[np.array(tri)]
        faces=np.arange(3*len(tri),dtype=int).reshape(-1,3)
        uvs=np.array([face_uv(face,i,material) for i,face in enumerate(corners)]).reshape(-1,2)
        surfs.append(Surface(corners.reshape(1,-1,3),faces,uvs,shader))
    return surfs


def with_offset(png,x,y):
    # Sprite frames B and C reuse the canonical icon and its exact anchor when
    # hardware models are disabled; the Journal keeps its own original texture.
    data=png[:8];i=8
    while i<len(png):
        n=struct.unpack_from(">I",png,i)[0];kind=png[i+4:i+8]
        if kind==b"IEND":
            value=b"grAb"+struct.pack(">ii",x,y)
            data+=struct.pack(">I",8)+value+struct.pack(">I",zlib.crc32(value)&0xffffffff)
        if kind!=b"grAb":data+=png[i:i+n+12]
        i+=n+12
    return data


def generate(check=False):
    texture=(SRC/"TEXTURES").read_text()+"\n"+(SRC/"caelum/data/chemistry_resources.textures").read_text()
    for material in PALETTES:
        asset_write(SRC/MODEL_DIR/f"facet_{material}.png",paint(material),check)
    defs=[];report={}
    for num,path,modelscale in donor_rows():
        if path.suffix==".md3":
            points=np.concatenate([s.positions[0] for s in read_model((SRC/path).read_bytes())])
        else:
            points=Original(SRC/path).points
        pattern=rf'Sprite\s+"M{num:03d}A0",\s*(\d+),\s*(\d+)\s*\{{\s*Offset\s+(-?\d+),\s*(-?\d+)\s+Patch\s+"([^"]+)"'
        w,h,x,y,icon=re.search(pattern,texture,re.I).groups()
        png=(SRC/icon).read_bytes()
        with Image.open(BytesIO(png)) as im:assert im.size==(int(w),int(h))
        fallback=with_offset(png,int(x),int(y))
        hashes=[]
        for form,letter in enumerate("BC",1):
            name=f"loose_{path.stem}_{form}"
            mineral=path.stem.removeprefix("raw_").removesuffix("_gem")
            packed=encode(name,native(sculpt(num,path.stem,form),np.ptp(points,axis=0),modelscale,mineral))
            out=MODEL_DIR/(name+".md3")
            asset_write(SRC/out,packed,check)
            asset_write(SRC/f"sprites/caelum/loose_minerals/M{num:03d}{letter}0.png",fallback,check)
            hashes.append(sha256(packed).hexdigest())
            defs.append(f'Model CaelumMaterialPickup {{ Path "{MODEL_DIR.as_posix()}" Model 0 "{name}.md3" Scale 1 1 1 CorrectPixelStretch DontCullBackFaces FrameIndex M{num:03d} {letter} 0 0 }}')
        report[str(num)]={"source":path.as_posix(),"original_model_scale":modelscale,"icon":icon,"facet_sha256":sha256(paint(mineral)).hexdigest(),"forms_sha256":hashes}
    assert len(report)==17,len(report)
    numbers=sorted(map(int,report))
    lines=["// Identidades de minerales con tres cuadros físicos en el suelo.",
           "class CaelumLooseMineralForms : Object", "{", "    static bool Contains(int material)",
           "    {", "        switch(material)", "        {"]
    lines.extend(f"        case {n}:" for n in numbers)
    lines.extend(["            return true;","        }","        return false;","    }","}",""])
    asset_write(SRC/"caelum/data/CaelumLooseMineralForms.zs","\n".join(lines).encode(),check)
    asset_write(REG,(json.dumps(report,indent=2)+"\n").encode(),check)
    asset_write(FRAMES,("\n".join(defs)+"\n").encode(),check)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
