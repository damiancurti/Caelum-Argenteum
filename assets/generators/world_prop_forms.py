"""Sculpt site variants of the actual shipping OBJ sources in their native Y-up coordinates."""
from collections import defaultdict
from pathlib import Path
import math
import re

import numpy as np
from generate_environment_models import Mesh
from world_prop_carving import attached_ore, canopy, joinery, shrub_mesh

WOOD = "models/caelum/props/stash/ca_stash_wood.png"
IRON = "models/caelum/props/stash/ca_stash_metal.png"


class Original:
    def __init__(self, path):
        self.path = path
        vertices, uv, faces = [], [], defaultdict(list)
        material = None
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            words = line.split()
            if not words:
                continue
            if words[0] == "v":
                vertices.append(tuple(map(float, words[1:4])))
            elif words[0] == "vt":
                uv.append(tuple(map(float, words[1:3])))
            elif words[0] == "usemtl":
                material = words[1]
            elif words[0] == "f":
                pairs = []
                for token in words[1:]:
                    indices = token.split("/")
                    pairs.append((int(indices[0])-1, int(indices[1])-1 if len(indices)>1 and indices[1] else 0))
                faces[material].append(pairs)
        self.points=np.array(vertices)
        self.uv=uv or [(0.,0.)]
        self.faces=faces
        self.low,self.high=self.points.min(0),self.points.max(0)
        self.span=np.maximum(.001,self.high-self.low)
        self.mid=(self.low+self.high)*.5

    def save(self, points, extra, name, retain=True):
        # Deduplicate authored coordinates and UV seams separately. GZDoom reads
        # OBJ usemtl paths directly, so every face keeps its original texture.
        vt=dict.fromkeys([tuple(np.round(v,5)) for v in (*self.uv,*extra.uvs)])
        uv={v:i+1 for i,v in enumerate(vt)}
        uv_indices=[uv[tuple(np.round(v,5))] for v in (*self.uv,*extra.uvs)]
        coordinates=np.round(np.vstack([points,np.asarray(extra.vertices).reshape(-1,3)]),4)
        distinct, vertex=np.unique(coordinates,axis=0,return_inverse=True)
        groups={key:list(faces) for key,faces in self.faces.items()} if retain else {}
        for material,face in extra.faces:
            groups.setdefault(material,[]).append([(i-1+len(points),i-1+len(self.uv)) for i in face])
        lines=[f"o {name}"]
        lines.extend(f"v {x:.4f} {y:.4f} {z:.4f}" for x,y,z in distinct)
        lines.extend(f"vt {u:.5f} {v:.5f}" for u,v in vt)
        lines.append("s 1")
        for material,faces in groups.items():
            lines.append("usemtl "+material)
            for face in faces:
                lines.append("f "+" ".join(f"{vertex[v]+1}/{uv_indices[t]}" for v,t in face))
        return ("\n".join(lines)+"\n").encode()


def natural(source, kind, form, seed):
    p=source.points.copy()
    x,y,z=(p-source.mid).T.copy()
    h=np.clip((p[:,1]-source.low[1])/source.span[1],0,1)
    width,height,depth=source.span
    mesh=Mesh(source.path.stem)
    materials=list(source.faces)
    if source.path.stem=="fiber_bush":
        return np.empty((0,3)),shrub_mesh(source,form,seed)
    if kind in ("tree","shrub"):
        # Keep roots planted. A shelter-grown crown forks into two upright leaders;
        # an exposed specimen carries an asymmetrical, wind-pruned crown.
        shrub=kind=="shrub"
        if form==1:
            p[:,0]+=width*(.27*h**1.65-.04*np.sin(h*math.pi))
            p[:,2]+=depth*.105*np.sin(h*2.3)
            p[:,1]-=height*.14*h*(.52+x/width)
            p[:,0]+=x*.11*h
            p[:,2]-=z*.21*h
        else:
            p[:,0]+=width*.095*np.sin(h*5.0)
            p[:,0]+=x*(.19+.27*np.cos(h*3.2))*h
            p[:,2]+=z*.14*h+depth*.17*h*h*np.tanh(x/(width*.17))
            p[:,1]+=height*.15*h*(np.tanh(x/(width*.20))**2-.28)
        if shrub:
            # Smaller rooted stems spread around the main plant, retaining broad
            # leaves, blooms, cotton bolls or cane nodes in their own materials.
            for n in range(2 if form==1 else 3):
                angle=2*math.pi*(n/(2 if form==1 else 3)+seed*.137)
                foliage=next((m for m in materials if "foliage" in m),materials[0])
                pigment=next((m for m in materials if "wax" in m or "paper" in m),None)
                if source.path.stem=="irupe_flower":
                    # Floating pads and short petals rest at the water surface.
                    cx=source.mid[0]+math.cos(angle)*width*.39
                    cz=source.mid[2]+math.sin(angle)*depth*.39
                    mesh.add_ellipsoid(foliage,(cx,source.low[1]+height*.11,cz),
                                       (width*.19,height*.06,depth*.15),seed+n,3,8,.035)
                    if pigment:
                        mesh.add_ellipsoid(pigment,(cx,source.low[1]+height*.22,cz),
                                           (width*.047,height*.11,depth*.045),seed+n,3,6,.05)
                    continue
                foot=np.array([source.mid[0]+width*.22*math.cos(angle),source.low[1],
                               source.mid[2]+depth*.22*math.sin(angle)])
                tip=foot+np.array([width*.19*math.cos(angle),height*(.48+.11*(n%2)),
                                   depth*.19*math.sin(angle)])
                mesh.add_frustum(foliage,foot,tip,min(width,depth)*.020,min(width,depth)*.004,5)
                for level in range(1,5):
                    stem=foot+(tip-foot)*(level/5)
                    for side in (-1,1):
                        phase=angle+side*(1.1+.16*level)
                        axis=np.array([math.cos(phase)*width*.16,height*.12,math.sin(phase)*depth*.16])
                        wing=np.array([-math.sin(phase)*width*.037,height*.026,math.cos(phase)*depth*.037])
                        mesh.add_quad(foliage,(stem,stem+.48*axis+wing,stem+axis,stem+.48*axis-wing))
                if pigment:
                    mesh.add_ellipsoid(pigment,tip,(width*.04,height*.035,depth*.04),seed+n,3,6,.06)
        else:
            bark=next((m for m in materials if "bark" in m or "cactus" in m),materials[0])
            for n in range(4 if form==1 else 6):
                angle=n*2.4+seed*.3
                radius=min(width,depth)*(.052 if "cactus" in bark else .085)
                end=(math.cos(angle)*radius*2.1,source.low[1]+height*.028,math.sin(angle)*radius*2.1)
                mesh.add_frustum(bark,(0,source.low[1]+height*.13,0),end,radius*.39,radius*.17,5)
    else:
        # Eroded, bedded outcrop and broken angular outcrop; the original host,
        # ore nodules and gem faces bend together and preserve their boundary.
        if form==1:
            p[:,0]+=width*(.17*h+.07*np.tanh(z/(depth*.11))*h)
            p[:,0]+=x*.13*(1-h)
            p[:,2]-=z*.23*h
            p[:,1]-=height*.26*h*(.55+z/depth)
        else:
            p[:,0]+=width*.17*h*np.tanh(x/(width*.095))
            p[:,2]+=depth*.15*h*np.tanh(x/(width*.12))
            p[:,1]-=height*.24*h*np.exp(-(x/(width*.13))**2)
        host=next((m for m in materials if 'rock_' in m),materials[0])
        ore=next((m for m in materials if 'ca_vein' in m),host)
        for n in range(3 if form==1 else 5):
            a=seed*.67+n*2.4
            cx=source.mid[0]+width*.36*math.cos(a)
            cz=source.mid[2]+depth*.34*math.sin(a)
            h0=height*(.12+.029*(n%3))
            mesh.add_ellipsoid(host,(cx,source.low[1]+h0*.6,cz),
                               (width*.19,h0,depth*(.09 if form==1 else .15)),seed+n,3,6,.18)
            if kind=="mineral":
                mesh.add_ellipsoid(ore,(cx,source.low[1]+h0*1.32,cz),
                                   (width*.07,h0*.55,depth*.057),seed+10+n,3,5,.12)
    if kind=="tree":
        canopy(source,p,mesh,form,seed)
    if kind=="mineral":
        attached_ore(source,p,mesh,source.path.stem.removeprefix("ca_vein_"),seed)
    return p,mesh


def furniture(source, form):
    p=source.points.copy()
    x,y,z=(p-source.mid).T.copy()
    width,height,depth=source.span
    h=np.clip((p[:,1]-source.low[1])/height,0,1)
    mesh=Mesh(source.path.stem)
    stem=source.path.stem
    family=source.path.parent.name
    wood=next((m for m in source.faces if "wood" in m),WOOD)
    metal=next((m for m in source.faces if "metal" in m or "lock" in m),IRON)
    bottom=source.low[1]
    def rod(a,b,r,mat=wood,sides=8):
        mesh.add_frustum(mat,tuple(a),tuple(b),r,r*.88,sides)
    if any(s in stem for s in ("chair","sofa","table","dining","desk","bed","bookcase","shelf")):
        # Preserve seat, headrest and tabletop heights. Shape the lower legs
        # as a swept cabriole or an inward taper with joined cross stretchers.
        for side in (-1,1):
            xx=source.mid[0]+side*width*.37
            front=source.mid[2]+depth*.35
            rear=source.mid[2]-depth*.35
            cy=bottom+height*(.16 if form==1 else .24)
            if form==1:
                rod([xx,cy,rear],[xx,cy,front],min(width,depth)*.025)
            else:
                rod([xx,cy,rear],[source.mid[0],cy+height*.12,source.mid[2]],min(width,depth)*.03)
                rod([xx,cy,front],[source.mid[0],cy+height*.12,source.mid[2]],min(width,depth)*.03)
    elif family in ("bathrooms","water_furniture","kitchen"):
        # The basin, faucet, oven and interaction centre retain usable planes.
        shape=np.sin(math.pi*h)*(1 if form==1 else -1)
        p[:,0]+=x*.15*shape
        p[:,2]+=z*.13*shape
        for side in (-1,1):
            xx=source.mid[0]+side*width*.34
            mesh.add_ellipsoid(metal,(xx,bottom+height*.095,source.mid[2]),
                               (width*.08,height*.065,depth*.25),side+10,3,8,.025)
    else:
        # Storage frames retain every native open/locked door position. Add fixed
        # feet and a crown rail keyed to the closed carcass, independent of lid.
        for side in (-1,1):
            xx=side*width*.42
            for front in (-1,1):
                zz=front*min(width*.29,depth*.30)
                mesh.add_ellipsoid(wood if form==1 else metal,(xx,bottom+height*.06,zz),
                                   (width*.057,height*.07,depth*.075),13,3,8,.02)
        cap=bottom+height*.89
        rod([-width*.47,cap,0],[width*.47,cap,0],min(width,height)*(.028 if form==1 else .045),metal)
    joinery(source,mesh,form,wood)
    return p,mesh
