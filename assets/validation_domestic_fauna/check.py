"""Verify every domestic frame, facing, coat and published outdoor anchor."""
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import struct
import sys

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"assets/generators"),str(ROOT/"assets/validation_v5_18_29")]
from generate_domestic_fauna import entries, CATALOGUE, DATA, SRC
from domestic_fauna_sculpt import landmarks
from character_mesh_frames import read_model
from check_urban_houses import blocks, textmap
from shapely.geometry import LineString,Point
from shapely import STRtree


def ground(mapname,slots):
    source=textmap((SRC/f"maps/{mapname}.wad").read_bytes())
    points=[(float(t["x"]),float(t["y"])) for t in blocks(source,"vertex")]
    objects=[Point(float(t["x"]),float(t["y"])) for t in blocks(source,"thing")]
    obj=STRtree(objects)
    sectors=list(blocks(source,"sector"))
    sides=[int(t["sector"]) for t in blocks(source,"sidedef")]
    lines=[]; ownership=[]
    for t in blocks(source,"linedef"):
        a,b=points[int(t["v1"])],points[int(t["v2"])]
        front=sides[int(t["sidefront"])]
        back=sides[int(t["sideback"])] if int(t.get("sideback",-1))>=0 else -1
        if a!=b and front!=back:
            lines.append(LineString((a,b)));ownership.append((front,back))
    index=STRtree(lines)
    for kind,x,y,_yaw in slots:
        q=Point(x,y)
        if lines[index.nearest(q)].distance(q)<119 or objects[obj.nearest(q)].distance(q)<274:
            raise ValueError(f"{mapname} {kind} too close to architecture or a placed actor")
        # Intersect from the interior, away from grid vertices. The directed
        # side of the closest crossing gives the containing GZDoom sector.
        ry=y+.003
        ray=LineString(((x,ry),(x+150000,ry)))
        hits=[]
        for k in index.query(ray,predicate="intersects"):
            (ax,ay),(bx,by)=lines[k].coords
            if ay!=by:
                across=ax+(ry-ay)*(bx-ax)/(by-ay)
                if across>x:hits.append((across,k))
        _,i=min(hits)
        (ax,ay),(bx,by)=lines[i].coords
        side=ownership[i][int((bx-ax)*(ry-ay)-(by-ay)*(x-ax)>0)]
        assert side>=0
        sector=sectors[side]
        assert abs(float(sector.get("heightfloor",0)))<=16 and sector["textureceiling"]=="F_SKY1"
        assert float(sector["heightceiling"])>85


def main():
    bindings=(DATA/"domestic_fauna.modeldef").read_text("utf8")
    sprites=(DATA/"domestic_fauna.textures").read_text("utf8")
    scripts=(DATA/"CaelumDomesticSpecies.zs").read_text("utf8")
    views=re.findall(r'^Sprite "([^"]+)", (\d+), (\d+) \{ Offset (-?\d+), (-?\d+) XScale [\d.]+ YScale [\d.]+ Patch "([^"]+)", (-?\d+), 0 \}',sprites,re.M)
    names={row[0] for row in views}
    assert len(views)==len(names)==3840
    loaded_pages={}
    for name,w,h,ox,oy,path,offset in views:
        if path not in loaded_pages:
            with Image.open(SRC/path) as image:
                loaded_pages[path]=image.convert("RGBA")
        im=loaded_pages[path]
        left=-int(offset);w=int(w);h=int(h)
        assert left>=0 and left+w<=im.width and h<=im.height
        assert im.crop((left,0,left+w,h)).getchannel('A').getbbox(),name
    assert len(loaded_pages)==480
    mesh_hashes={};skins={};identified=set()
    for kind,key,es,en,palette,skin,bank in entries():
        identified.add(key)
        assert f'Skin 0 "{skin}"' in bindings
        assert re.search(r"Model CaelumDomestic"+key+r"\s*\{[^}]+FrameIndex "+bank+r" L 0 11",bindings)
        assert f"Spawn: {bank} ABCD 8" in scripts and f"Walk: {bank} EFGHIJKL 3" in scripts
        for i, letter in enumerate("MNOPQRSTUVWX", 12):
            assert f"FrameIndex {bank} {letter} 0 {i}" in bindings
            assert all(bank+letter+str(angle) in names for angle in range(1,9))
        model=SRC/f"models/caelum/fauna/{kind.lower()}.md3"
        skins[key]=sha256((model.parent/skin).read_bytes()).hexdigest()
        if kind in mesh_hashes:continue
        blob=model.read_bytes();mesh_hashes[kind]=sha256(blob).hexdigest()
        surfaces=read_model(blob)
        positions=np.concatenate([s.positions for s in surfaces],axis=1)
        assert positions.shape[0]==24 and len({p.tobytes() for p in positions[:12]})>=10
        assert len({p.tobytes() for p in positions[12:]})==12
        assert not {p.tobytes() for p in positions[:12]} & {p.tobytes() for p in positions[12:]}
        scale,pivot,hinge,*_=landmarks(kind)
        # Frame A and C have the same head rotation. Oral material belongs to
        # both the fixed palate and the swinging jaw; require both populations.
        samples=[]
        for surface in surfaces:
            material=np.floor(surface.uv[:,0]*9)
            forward=surface.positions[0,:,0]>scale*hinge[0]+.40
            mouth=np.isin(material,[6,7]) & forward
            samples.extend((surface.positions[0,mouth,2]-surface.positions[2,mouth,2]).tolist())
        assert min(abs(v) for v in samples)<.16 and max(samples)>.38,(kind,min(samples),max(samples))
        feet=positions[0,:,2]<max(2,positions[0,:,2].max()*.22)
        assert np.any(abs(positions[4,feet,0]-positions[6,feet,0])>.28),kind
    assert len(set(skins.values()))==20 and len(set(mesh_hashes.values()))==12
    homes=CATALOGUE["homes"]
    assert {v[0] for slots in homes.values() for v in slots}==identified
    for lump,slots in homes.items():ground(lump,slots)
    print(f"{len(mesh_hashes)} articulated profiles, {len(skins)} coats, {len(loaded_pages)} sprite sheets, {len(views)} facings, {sum(map(len,homes.values()))} outdoor animals on {len(homes)} maps")


if __name__=="__main__":
    main()
