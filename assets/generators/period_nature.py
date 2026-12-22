"""Six persistent crown and outcrop profiles for every landscape species (#1098)."""
import random
import sys
from math import tau, pi, cos, sin
from period_mesh import Mesh, p, emit, V
from generate_environment_models import TREES, ROCKS

SURFACE='graphics/ca_period/surfaces.png'
LEAVES='graphics/ca_period/foliage.png'
NATURE='models/caelum/world/natural'
COUNT=6


def unit(a):
    return V(cos(a),sin(a))


def canopy(m,c,z,w,h,angle,tile):
    # Intersect three bowed sheets at each branch tip, with an inclined cap.
    m.cols=3
    mat=(LEAVES,tile)
    for j in range(3):
        side=unit(angle+j*pi/3)
        forward=side*1j
        bow=forward*w*.24
        lean=forward*h*(.23 if j!=1 else -.47)
        left=c-side*w*.5
        right=c+side*w*.5
        for a,b,t in [(left,c+bow,0),(c+bow,right,.5)]:
            m.face(mat,[p(a-lean/2,z-h*.5),p(b-lean/2,z-h*.5),
                        p(b+lean/2,z+h*.5),p(a+lean/2,z+h*.5)],
                   [(t,1),(t+.5,1),(t+.5,0),(t,0)])
    m.face(mat,[p(c+unit(angle+i*pi/2)*w*.55,z+h*(.12 if i<2 else -.12)) for i in range(4)])
    m.cols=4


def tree(s,k):
    rng=random.Random(s.seed*10+k)
    rand=rng.uniform
    m=Mesh(SURFACE)
    h,r,d=s.height,s.crown_radius,s.trunk_radius
    style=s.style
    spin=rand(0,tau)
    r*=(1,.85,1.08,.93,1.02,.79)[k]
    h*=(1,.98,.83,.9,.93,1)[k]
    bark=6 if s.biome in ('jungle','mountain') else 5
    if style=='cardon':
        for j in range(3+k%4):
            arm=j>0
            axis=unit(spin+j*2.4)
            pos=axis*r*rand(.56,.9) if arm else 0j
            floor=h*rand(.27,.57) if arm else 0
            tip=h*rand(.69,.96) if arm else h
            thick=d*(.45 if arm else .91)
            if arm:
                m.rod(7,(0,0,floor-9),p(pos,floor),thick,n=8)
            m.rod(7,p(pos,floor-thick*.5),p(pos,tip-thick),thick,thick*.8,n=10)
            m.rod(7,p(pos,tip-thick),p(pos,tip),thick*.8,thick*.29,n=10)
        return m
    evergreen=style in ('conifer','cypress','araucaria')
    base={'high':.54,'umbrella':.39,'sparse':.32,'willow':.31,'ombu':.24,'multistem':.18,'gnarled':.22}.get(style,.33)
    if evergreen:base=.52 if style=='araucaria' else .17
    base*= (1,1.21,.83,.94,.86,1.09)[k]
    lean=V(s.lean_x,-s.lean_z)+unit(spin)*r*(.07,.15,.1,.42,.23,.08)[k]
    def trunk(t):
        return lean*t+unit(spin+4*t)*d*.33*t
    for j in range(5):
        a=unit(spin+j*tau/5)
        m.rod(bark,(0,0,d*.83),p(a*d*rand(1.45,2.55),.5),d*.51,d*.08,n=5,caps=False)
    levels=[0,.085,base,(base+.85)/2,.87]
    for a,b,da,db in zip(levels,levels[1:],[1.25,.96,.72,.48],[.99,.75,.51,.1]):
        m.rod(bark,p(trunk(a),h*a),p(trunk(b),h*b),d*da,d*db,n=8)
    tile={'lapacho':3,'jacaranda':4,'ceibo':5,'willow':6,'lenga':8,'nire':8,
          'espinillo':2,'tipa':1,'pehuen':7,'guindo':7,'cypress':7}.get(s.file_stem.split('_')[-1],
          {'desert':2,'jungle':0,'mountain':0}.get(s.biome,1))
    branches=(12 if evergreen else 7)+k%3
    for j in range(branches):
        t=j/branches
        a=spin+2.4*j+rand(-.24,.24)
        radial=unit(a)
        start=base+t*(.8-base)
        far=(1-t*.76 if evergreen else .78-t*.29)*rand(.77,1.02)
        lift=(.12 if evergreen else (.15+(1-t)*.13))*rand(.65,1.1)
        z=min(.88,start+lift)
        q=trunk(start)+radial*r*far
        elbow=trunk(start)+radial*r*far*.48+radial*1j*d*rand(-1,1)
        elbow_z=h*(start+lift*.23)
        m.rod(bark,p(trunk(start),start*h),p(elbow,elbow_z),d*(.28 if evergreen else .44),d*.23,n=5,caps=False)
        m.rod(bark,p(elbow,elbow_z),p(q,z*h),d*.25,d*.063,n=5,caps=False)
        width=r*(.78 if evergreen else .9)*rand(.72,1.19)
        height=(h*.175 if evergreen else min(r*.83,h*.30))*rand(.87,1.2)
        if style=='sparse':width*=.7
        if style in ('umbrella','araucaria'):height*=.63
        if style=='willow':
            height*=1.6
            z-=.10
        canopy(m,q,z*h,width,height,a,tile)
        if not evergreen and j%2==0:
            fork=elbow+radial*V(.12,.27)*r
            m.rod(bark,p(elbow,elbow_z),p(fork,z*h),d*.18,d*.06,n=5,caps=False)
            canopy(m,fork,z*h,width*.7,height*.86,a+.8,tile)
    canopy(m,trunk(.86),h*.88,r*(.62 if evergreen else 1.12),h*.24,spin,tile)
    return m


def rock(s,k):
    mat=ROCKS.index(s)
    rng=random.Random(s.seed*10+k)
    rand=rng.uniform
    m=Mesh(SURFACE)
    spin=rand(0,tau)
    w,h,d=s.width*.5,s.height,s.depth*.5
    def piece(q,z,r,height,sides,sharp=False):
        shift=unit(rand(0,tau))*r*.26
        phase=rand(0,tau)
        radii=[unit(phase+tau*(i+rand(-.11,.11))/sides)*r*rand(.83,1.11) for i in range(sides)]
        rings=[(0,.95),(.58,1),(.84,.78),(1,.1 if sharp else .51)]
        if mat==2:rings=[(0,1),(.77,1),(.96,.93),(1,.8)]
        if mat==1:rings=[(0,.87),(.16,1),(.78,1),(1,.86)]
        prev=None
        for t,size in rings:
            ring=[]
            for j,a in enumerate(radii):
                c=q+a*size+shift*t
                ring.append((c.real*w,c.imag*d,z+height*(t+(.06*sin(j+phase) if t else 0))))
            if prev:
                for j in range(sides):
                    i=(j+1)%sides
                    u=(j%3)/3
                    uv=[(u,1-old),(u+1/3,1-old),(u+1/3,1-t),(u,1-t)]
                    pts=[prev[j],prev[i],ring[i],ring[j]]
                    for a in ((0,1,2),(0,2,3)):
                        m.face(mat,[pts[o] for o in a],[uv[o] for o in a])
            else:
                for j in range(1,sides-1):m.face(mat,[ring[0],ring[j+1],ring[j]])
            prev,old=ring,t
        for j in range(sides):
            i=(j+1)%sides
            uv=lambda a:(.5+.42*a.real/r,.5+.42*a.imag/r)
            m.face(mat,[ring[j],ring[i],((q+shift).real*w,(q+shift).imag*d,z+height*1.04)],
                   [uv(radii[j]),uv(radii[i]),(.5,.5)])
    if mat in (2,3):
        piece(0j,0,.53,h,6,mat==3)
        for i in range(k%3+4):
            piece(unit(spin+i*2.4)*.58,0,rand(.19,.4),rand(.39,.91)*h,6,mat==3)
    elif mat==1:
        n=2+k%3
        for i in range(n):piece(unit(spin)*.09*i,h*i/n,1-.16*i,h*1.12/n,8)
    else:
        # Broken shelf, leaning monolith, split block and smaller fallen fragments.
        profiles=[
            [(0,1,1)],
            [(-.21,.8,.69),(.43,.56,.41)],
            [(0,.72,1),(-.53,.48,.28),(.72,.28,.56)],
            [(-.46,.63,.95),(.57,.55,.8)],
            [(0,1,.48),(.31,.65,.82)],
            [(-.4,.67,.74),(.11,.49,1),(.56,.55,.57)]]
        axis=unit(rand(-.5,.5))
        for shift,size,lift in profiles[k]:piece(axis*shift,0,size,h*lift,8+k%4)
        for i in range(1+k%4):piece(unit(spin+i*2.4)*.74,0,rand(.21,.39),h*rand(.13,.4),7)
    return m


def build():
    for spec in TREES+ROCKS:
        forms=[(tree if spec in TREES else rock)(spec,k).export() for k in range(COUNT)]
        assert len(set(forms))==COUNT
        for k,data in enumerate(forms):
            emit(f'{NATURE}/environment_{spec.file_stem}_{k}.obj',data,'--check' in sys.argv)
    print(len(TREES),'trees and',len(ROCKS),'rocks, six distinct meshes per category')


if __name__=='__main__':
    build()
