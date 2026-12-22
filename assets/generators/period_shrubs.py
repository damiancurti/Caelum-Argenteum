"""Build the six fiber-bush forms shared by the garden and the decorative shrub."""
import json
import random
import sys
from math import pi, tau
from period_mesh import Mesh, V, p, emit, ROOT
from period_nature import SURFACE, NATURE, COUNT, unit

SPEC=json.loads((ROOT/'assets/source/art/period/shrubs.json').read_bytes())
LEAF='graphics/ca_period/sprays.png'


def spray(mesh,origin,foot,crown,height,angle,width,tile):
    # The midrib follows the supporting twig. Two non-coplanar wings and a
    # second oblique spray keep some leaves visible from above and edge-on.
    mesh.cols=2
    for k in range(2):
        cross=unit(angle+pi*.5+k*1.34)
        bow=cross*1j*width*.12
        drift=cross*1j*(height-foot)*(.16 if k else -.06)
        size=width*(.43 if k else .5)
        def point(u,t):
            pos=origin*(1-t)+(crown+drift)*t+cross*size*u
            return p(pos+bow*(1-abs(u)),foot+t*(height-foot)+u*width*.07)
        for i in (-1,0):
            points=[point(i,0),point(i+1,0),point(i+1,1),point(i,1)]
            a=(i+1)*.5
            mesh.face((LEAF,tile),points,[(a,1),(a+.5,1),(a+.5,0),(a,0)])
    mesh.cols=4


def make(index,profile):
    rng=random.Random(SPEC['seed']+index)
    m=Mesh(SURFACE)
    w=SPEC['width_mu']*.5
    h=SPEC['height_mu']*1.2
    count=profile['stems']
    spin=rng.uniform(0,tau)
    wind=V(*profile['drift'])*w
    tiles=profile['sprays']
    for j in range(count):
        # A low outer whorl and an inner, taller crown share a root stool.
        inner=j%3==0
        a=spin+j*2.4+rng.uniform(-.22,.22)
        radial=unit(a)
        radius=(.27 if inner else .86)*profile['spread']*w*rng.uniform(.82,1.03)
        high=h*((.99 if inner else profile['rim'])*rng.uniform(.82,1.03))
        if j==0:high=h
        tip=radial*radius+wind*(high/h)**2
        if profile.get('forked'):
            tip+=V(.33*w*(1 if radial.real>0 else -1),0)
        foot=radial*w*.095
        elbow=tip*.36+radial*1j*rng.uniform(-2.4,2.4)
        joint=elbow*.55+tip*.45
        mat=8 if j%3 else 5
        m.rod(mat,p(foot,0),p(elbow,high*.29),1.12,.68,n=5,caps=False)
        m.rod(mat,p(elbow,high*.29),p(joint,high*.64),.72,.26,n=5,caps=False)
        width=w*rng.uniform(.52,.76)
        spray(m,elbow,high*.29,tip,high,a,width,rng.choice(tiles))
        side=radial*1j*(1 if j%2 else -1)
        end=elbow+side*width*.46+radial*width*.34
        branch=foot*.52+elbow*.48
        m.rod(mat,p(branch,high*.145),p(end,high*.43),.49,.12,n=4,caps=False)
        spray(m,branch,high*.145,end,high*.71,a+.83,width*.84,rng.choice(tiles))
    return m.export()


def build():
    forms=[make(i,profile) for i,profile in enumerate(SPEC['profiles'])]
    assert len(set(forms))==len(forms)==COUNT
    for i,data in enumerate(forms):
        emit(f'{NATURE}/land_resources_fiber_bush_{i}.obj',data,'--check' in sys.argv)
    print(len(forms),'distinct shrub forms for the resource and scenery actors')


if __name__=='__main__':
    build()
