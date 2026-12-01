"""Orthographic, depth-tested sprite baking of the game's MD3 surfaces (#1007)."""
from functools import lru_cache
import math
from pathlib import Path

import numpy as np
from numba import njit
from PIL import Image

from character_mesh_frames import ROOT, Surface, read_model
from generate_inventory_camp_models import read_obj

SRC = ROOT / "src"
FINISH = SRC / "filter/game-doom"


@lru_cache(maxsize=14)
def mesh(name):
    path=SRC/name
    data=path.read_bytes()
    if path.suffix.lower()!=".obj":
        return read_model(data)
    vertices,coordinates,faces=read_obj(data)
    # OBJ uses Y-up and a bottom-origin V axis. MD3 and the baker use Z-up.
    vertices=np.array([(x,-z,y) for x,y,z in vertices],dtype="f")[None]
    uv=np.array([(u,1-v) for u,v in coordinates],dtype="f")
    materials={}
    for line in data.decode("utf-8").splitlines():
        if line.startswith("mtllib "):
            source=path.parent/line.split(maxsplit=1)[1]
            active=""
            for raw in source.read_text("utf-8").splitlines():
                if raw.startswith("newmtl "):active=raw.split(maxsplit=1)[1]
                if raw.startswith("map_Kd "):
                    shader=raw.split(maxsplit=1)[1]
                    materials[active]=shader if (SRC/shader).is_file() else (source.parent/shader).relative_to(SRC).as_posix()
    groups={}
    for material,face in faces:
        triangles=groups.setdefault(material,[])
        triangles.extend((face[0]-1,face[n]-1,face[n+1]-1) for n in range(1,len(face)-1))
    return [Surface(vertices,np.array(triangles,dtype=np.int32),uv,materials.get(material,material))
            for material,triangles in groups.items()]


@lru_cache(maxsize=48)
def texture(name):
    if name=="@occlude":
        return np.full((1,1,4),255,dtype=np.uint8)
    path = FINISH/name
    if not path.is_file():
        path = SRC/name
    with Image.open(path) as im:
        return np.array(im.convert("RGBA"))


@njit(cache=True)
def paint_triangles(screen, depth, xyz, faces, uv, image, lighting, occlude):
    H,W = depth.shape
    for i in range(len(faces)):
        a,b,c = faces[i]
        ax,ay,az = xyz[a]
        bx,by,bz = xyz[b]
        cx,cy,cz = xyz[c]
        divisor = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if abs(divisor)<.0001:
            continue
        top = max(0, int(math.floor(min(ay,by,cy))))
        bottom = min(H, int(math.ceil(max(ay,by,cy))))
        left = max(0, int(math.floor(min(ax,bx,cx))))
        right = min(W, int(math.ceil(max(ax,bx,cx))))
        for y in range(top,bottom):
            dy = y+.5-ay
            for x in range(left,right):
                dx = x+.5-ax
                v = (dx*(cy-ay)-dy*(cx-ax))/divisor
                w = ((bx-ax)*dy-(by-ay)*dx)/divisor
                u = 1-v-w
                if min(u,v,w)<-.00001:
                    continue
                z = az*u+bz*v+cz*w
                if z<=depth[y,x]:
                    continue
                s = uv[a,0]*u+uv[b,0]*v+uv[c,0]*w
                t = uv[a,1]*u+uv[b,1]*v+uv[c,1]*w
                iy = min(image.shape[0]-1,max(0,int(t*image.shape[0])))
                ix = min(image.shape[1]-1,max(0,int(s*image.shape[1])))
                texel = image[iy,ix]
                if texel[3]<64:
                    continue
                depth[y,x]=z
                for k in range(3):
                    screen[y,x,k]=min(255,max(0,round(texel[k]*lighting[i])))
                screen[y,x,3]=0 if occlude else texel[3]


def render(parts, angle, elevation=0., density=1., ceiling=320, anchor=(0.,0.,0.)):
    """Return a tight image and the position of the model origin in that image.

    Each part supplies its mesh, optional skin, per-surface overrides, frame
    index and MODELDEF scale. The floor origin is shared by all rotations.
    """
    co,si=np.cos(angle),np.sin(angle)
    ce,se=np.cos(elevation),np.sin(elevation)
    basis=np.array(((si,-co,0), (co*se,si*se,-ce), (co*ce,si*ce,se)),dtype="f")
    batches=[]
    for name,skin,overrides,frame,scale in parts:
        for i,surf in enumerate(mesh(name)):
            material=overrides.get(i) or skin or surf.shader
            v=((surf.positions[frame] - anchor) * scale) @ basis.T
            batches.append((v,surf,material))
    points=np.concatenate([v for v,_,_ in batches])
    lo=points[:,:2].min(axis=0)
    hi=points[:,:2].max(axis=0)
    density=min(density,ceiling/max(1.,max(hi-lo)))
    origin=np.ceil(-lo*density)+2
    width,height=np.maximum(1,np.ceil(hi*density+origin).astype(int)+2)
    image=np.zeros((height,width,4),np.uint8)
    zbuffer=np.full((height,width),-np.inf,np.float32)
    for v,surf,material in batches:
        tri=v[surf.faces]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        normal/=np.maximum(.00001,np.linalg.norm(normal,axis=1,keepdims=True))
        normal*=np.where(normal[:,2:]<0,-1.,1.)
        light=np.clip(.82+.31*(normal @ np.array([-.46,-.62,.64],dtype="f")),.62,1.13)
        coords=v.copy()
        coords[:,:2]=v[:,:2]*density+origin
        paint_triangles(image,zbuffer,coords,surf.faces,surf.uv,texture(material),light,material=="@occlude")
    return Image.fromarray(image), tuple(origin.astype(int)),density
