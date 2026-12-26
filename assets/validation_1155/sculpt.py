"""Build closed accessory shells and transport them with the animated landmark cloud."""
from pathlib import Path
import io
import math
import struct
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT / "assets/generators"))
from generate_enemy_attack_motion import read_mesh, encode

PATH = "models/caelum/folktales"
PLATE = PATH + "/workshop.png"
BLAZE = "models/caelum/cast/blaze.png"
EMBER = "models/caelum/cast/ember.png"
PALETTE = {
    "walnut": (98,53,31), "reed": (175,128,59), "wheat": (220,174,94), "strap": (66,35,21),
    "coal": (29,21,21), "iron": (111,109,100), "copper": (185,103,54), "gold": (225,167,58),
    "ivory": (225,206,161), "horn": (133,97,62), "silver": (175,168,151), "snow": (211,203,183),
    "white": (242,232,196), "bark": (59,47,30), "cocoa": (92,53,38), "gum": (105,31,31),
    "ruby": (185,46,28), "ink": (23,12,8), "pine": (41,75,39), "leaf": (91,118,52),
    "river": (25,100,104), "aqua": (52,152,143), "lagoon": (109,184,161), "shell": (231,209,154),
    "sun": (191,120,64), "sky": (63,136,160), "cream": (232,209,171), "rust": (126,54,26),
    "slate": (69,65,64), "smoke": (108,103,96), "wool": (118,80,51), "moss": (106,95,45)
}


def sheet():
    n = 192
    y,x = np.mgrid[:n,:n]/n
    atlas = []
    rng = np.random.default_rng(1155)
    def noise(w,h):
        raw = rng.normal(size=(h,w)).astype("f")
        return np.asarray(Image.fromarray(raw).resize((n,n), Image.Resampling.BICUBIC))
    for name, rgb in PALETTE.items():
        k = 1 + .054*noise(108,145) + .073*noise(9,6) + .045*noise(28,31)
        if name in ("river","aqua","lagoon","shell"):
            # Rows of slightly staggered, pale-edged overlapping scales.
            w = (x*8 + .5*np.floor(10*y))%1-.5
            v = (y*10+.78*w**2)%1
            k += .10*np.sin(v*4.4)+.24*(v>.89)-.25*(v<.09)
        elif name in ("iron","gold","copper","ivory","horn"):
            k += .14*np.cos(12.56*x)+.09*noise(11,86)+.03*noise(96,8)
            if name=="horn":
                k -= .29*((y*12)%1<.13)
        else:
            k += .12*noise(128,7)+.07*np.sin(x*232+7*y+2*noise(8,8))
        atlas.append(np.clip(k[:,:,None]*rgb,0,255).astype("uint8"))
    image = Image.fromarray(np.vstack([np.hstack(atlas[i:i+4]) for i in range(0,32,4)]))
    buf=io.BytesIO()
    image.save(buf,format="PNG",compress_level=8)
    return buf.getvalue()


def material(name):
    return struct.pack("<64sI",name.encode(),0)


def unit(a):
    return a/max(1e-9,np.linalg.norm(a))


def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)


def carrier(p,frames,mask):
    """Least-squares rigid fit on local vertices, including the posed corpse."""
    a=p[mask]
    if len(a)<3:
        raise ValueError("Missing attachment landmarks")
    b=frames[:,mask]
    x=a.mean(0)
    y=b.mean(1)
    u,_,v=np.linalg.svd((a-x).T@(b-y[:,None]))
    u[:,:,2]*=np.sign(np.linalg.det(u@v))[:,None]
    r=u@v
    return lambda points: (np.asarray(points)-x)@r+y[:,None]


def trim(surface,keep):
    name,shader,uv,faces,xyz=surface
    tris=faces[keep[faces].all(1)]
    if not len(tris):
        return None
    used,indices=np.unique(tris,return_inverse=True)
    return (name,shader,np.frombuffer(uv,"<f4").reshape(-1,2)[used].tobytes(),
            indices.astype("<i4").reshape(-1,3),xyz[:,used])


def pack(name, surfaces):
    return encode(name,surfaces,[s[4] for s in surfaces])


class Shell:
    def __init__(self):
        self.items=[]

    def add(self,points,faces,uv,mat):
        uv=np.array(uv)
        if mat in PALETTE:
            i=list(PALETTE).index(mat)
            uv=(np.array([i%4,i//4])+.025+.95*uv)/[4,8]
            mat=PLATE
        self.items.append((np.array(points),np.array(faces),uv,mat))

    def tube(self,mat,path,n=10,side=None):
        # Parallel transport prevents twisting at the crook of the horns.
        p=np.array([r[:3] for r in path],float)
        directions=np.gradient(p,axis=0)
        points=[]; uv=[]; faces=[]
        a=np.array(side if side is not None else [0.,1.,0.])
        for i,row in enumerate(path):
            direction=unit(directions[i])
            if np.linalg.norm(np.cross(a,direction))<.001:
                a=np.eye(3)[np.argmin(abs(direction))]
            b=unit(np.cross(direction,a))
            a=unit(np.cross(b,direction))
            for j in range(n):
                t=math.tau*j/n
                points.append(p[i]+math.cos(t)*a*row[3]+math.sin(t)*b*row[-1])
                uv.append([j/(n-1),i/(len(p)-1)])
                if i:
                    v=(i-1)*n+j; w=(i-1)*n+(j+1)%n
                    faces.extend(((v,w,w+n),(v,w+n,v+n)))
        cap=(len(p)-1)*n
        for j in range(1,n-1):
            faces.extend(((0,j+1,j),(cap,cap+j,cap+j+1)))
        self.add(points,faces,uv,mat)

    def oval(self,mat,center,radii,n=12):
        x,y,z=center
        rx,ry,rz=radii
        self.tube(mat,[(x,y,z+rz*np.sin(t),ry*np.cos(t),rx*np.cos(t))
                       for t in np.linspace(-1.55,1.55,max(7,n//2+1))],n)

    def loop(self,mat,center,a,b,radius,n=16):
        ring=[center+np.cos(t)*np.array(a)+np.sin(t)*np.array(b) for t in np.linspace(0,math.tau,n+1)]
        self.tube(mat,[(*v,radius) for v in ring],6)

    def attach(self,bank,carry):
        for tex in dict.fromkeys(s[3] for s in self.items):
            group=[s for s in self.items if s[3]==tex]
            while group:
                pts=[]; fs=[]; st=[]; count=tri=0
                while group:
                    v,f,u,_=group[0]
                    if count+len(v)>4096 or tri+len(f)>8192:
                        break
                    group.pop(0)
                    pts.append(v);st.append(u);fs.append(f+count)
                    count+=len(v);tri+=len(f)
                if not count:
                    raise ValueError("Accessory exceeds MD3 batch size")
                bank.append((f"detail{len(bank)}".encode(),material(tex),np.vstack(st).astype("<f4").tobytes(),
                             np.vstack(fs).astype("<i4"),carry(np.vstack(pts))))


def pipe(skull=True):
    s=Shell()
    s.tube("ivory" if skull else "walnut",[(0,0,0,.45),(2,0,-.45,.58),(4,0,-.9,.47),
                                          (9,0,-1.5,.66),(12.6,0,-1.65,1.06)],12)
    for x in (2.5,10.7,11.4):
        s.tube("gold",[(x,0,-.24-1.4*x/12,.79),(x+.33,0,-.28-1.4*x/12,.8)])
    s.tube("ivory" if skull else "walnut",[(14,0,-3,1.25),(14,0,-2,2.1),(14,0,.1,2.55),(14,0,2,2.36)],16)
    s.loop("copper",[14,0,2],[2.36,0,0],[0,2.36,0],.29)
    s.oval("coal",[14,0,2.06],[2.16,2.16,.12])
    s.oval(EMBER,[14,0,2.18],[1.37,1.41,.13],10)
    if skull:
        for sign in (-1,1):
            s.oval("ink",[16.14,sign*1.08,.15],[.38,.74,.82])
            s.oval("ink",[15.9,sign*.22,-.91],[.33,.22,.42],8)
            s.oval("ivory",[15.8,sign*1.51,-1.05],[.61,.43,.37],8)
        for j in range(-2,3):
            s.oval("white",[15.67-.13*j*j,j*.53,-2.04],[.46,.26,.7],8)
    return s
