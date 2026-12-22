"""Compact, deterministic OBJ meshes for period scenery. Points are in map axes."""
from pathlib import Path
from math import sin, cos, tau, sqrt, dist
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'src'
V = complex


def norm(v):
    n = sqrt(sum(x*x for x in v))
    return tuple(x/n for x in v)


def cross(a,b):
    x,y,z=a
    i,j,k=b
    return y*k-z*j, z*i-x*k, x*j-y*i


def p(v,h):
    return v.real,v.imag,h


def num(x):
    return format(round(x,4) or 0, '.8g')


class Mesh:
    def __init__(self, sheet, cols=4):
        self.sheet = sheet
        self.cols = cols
        self.points, self.uv, self.groups = {}, {}, defaultdict(list)

    def face(self, mat, pts, uv=None):
        if uv is None:
            uv=[(0,1),(1,1),(1,0),(0,0)][:len(pts)]
        assert len(uv)==len(pts) and len(pts) in (3,4)
        texture=self.sheet
        if isinstance(mat,tuple):
            texture,mat=mat
        refs=[]
        n=self.cols
        for (x,y,z),(u,v) in zip(pts,uv):
            point=(round(x,3),round(z,3),round(-y,3))
            if mat is not None:
                u=(mat%n+.029+.942*u)/n
                v=(mat//n+.029+.942*v)/n
            pair=(round(u,5),round(1-v,5))
            refs.append((self.points.setdefault(point,len(self.points)+1),
                         self.uv.setdefault(pair,len(self.uv)+1)))
        if len(set(i for i,j in refs))==len(refs):
            self.groups[texture].append(refs)

    def box(self,mat,c,size):
        x,y,z=c
        a,b,h=(v*.5 for v in size)
        self.prism(mat,[V(x-a,y-b),V(x+a,y-b),V(x+a,y+b),V(x-a,y+b)],z-h,z+h)

    def prism(self,mat,poly,lo,hi):
        for a,b in zip(poly,poly[1:]+poly[:1]):
            self.face(mat,[p(a,lo),p(b,lo),p(b,hi),p(a,hi)])
        self.face(mat,[p(a,hi) for a in poly])
        self.face(mat,[p(a,lo) for a in reversed(poly)])

    def rod(self,mat,a,b,r,t=None,n=8,caps=True):
        if dist(a,b)<.001:return
        w=norm([j-i for i,j in zip(a,b)])
        x=norm(cross(w,(0,0,1) if abs(w[2])<.95 else (1,0,0)))
        y=cross(w,x)
        def rim(o,r,i):
            angle=i*tau/n
            return tuple(o[j]+r*(cos(angle)*x[j]+sin(angle)*y[j]) for j in range(3))
        for i in range(n):
            v=[rim(a,r,i),rim(a,r,i+1),rim(b,t or r,i+1),rim(b,t or r,i)]
            self.face(mat,v,[(i/n,1),((i+1)/n,1),((i+1)/n,0),(i/n,0)])
            if caps:
                self.face(mat,[a,v[1],v[0]])
                self.face(mat,[b,v[3],v[2]])

    def export(self,origin=0j):
        lines=['# Caelum Argenteum - original scenery']
        lines.extend('v '+num(x-origin.real)+' '+num(z)+' '+num(y+origin.imag) for x,z,y in self.points)
        lines.extend('vt '+num(u)+' '+num(v) for u,v in self.uv)
        for name,faces in self.groups.items():
            lines.append('usemtl '+name)
            lines.extend('f '+' '.join(f'{i}/{j}' for i,j in f) for f in faces)
        return ('\n'.join(lines)+'\n').encode('ascii')


def emit(path,data,check=False):
    if isinstance(data,str):data=data.encode('utf8')
    path=SRC/path
    if check:
        if path.read_bytes().replace(b'\r\n',b'\n')!=data:raise ValueError(str(path))
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
