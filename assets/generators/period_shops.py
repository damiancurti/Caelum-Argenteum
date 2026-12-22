"""Fit the painted shopfronts to the #454 shell without editing MAP03."""
import sys
import json
import re
from math import ceil
from period_mesh import ROOT, SRC, Mesh, V, p, emit
from period_houses import ART, CONFIG, panel, beam
from generate_barracas_preview import local_point


def read(name):
    return json.loads((ROOT/'assets'/name).read_bytes())


LAYOUT=read('barracas_redesign/LAYOUT.json')
GRID=LAYOUT['grid']
CITY=read('map06_port/CITY.json')
PROFILE=CITY['profiles']['shop']
DETAIL=CITY['detail']
EDGE=read('map06_port/NATIVE_DOORS.json')['half_thickness']
FOLDER="models/caelum/architecture/shops"
CHECK='--check' in sys.argv


def frontage(width,height,style,civic):
    m=Mesh(ART)
    wall,roof,kind=CONFIG['town'][style]
    wood=(9,8,15,8,9,8)[style]
    lo,hi=PROFILE['window_sill'],PROFILE['window_head']
    top=PROFILE['height']
    door=PROFILE['door_width']/2
    mid=height//128*64
    def wallstrip(q,u,length):
        if not length:return
        pieces=ceil(length/(88 if wall==5 else 162))
        rows=3 if wall==5 else 1
        for i in range(pieces):
            pos=q+u*length*((i+.5)/pieces-.5)
            panel(m,pos,u,length/pieces,0,lo,14,2)
            for j in range(rows):
                panel(m,pos,u,length/pieces,lo+(top-lo)*j/rows,lo+(top-lo)*(j+1)/rows,wall,1.5)
    def window(q,u,wide):
        span=90 if wide else 47
        # Fixed glazed lights on solid wall only. Fluted posts and transom.
        panel(m,q,u,span,lo,hi,10,5)
        for s in (-1,1):
            beam(m,q+u*s*(span/2+3),u,6,lo,hi+5,8,7)
            if not wide:
                beam(m,q+u*s*(span/2+17),u,21,lo,hi,wood,5)
        if wide:
            for y in (-15,15):beam(m,q+u*y,u,2,lo,hi,8,6)
            beam(m,q,u,span,hi-24,hi-21,8,6)
        beam(m,q,u,span+21,lo-6,lo,6,10)
        beam(m,q,u,span+19,hi,hi+7,6,9)
        beam(m,q,u,span+27,hi+7,hi+10,6,12)
        if style%2==0:beam(m,q,u,12,hi+1,hi+14,6,12)
    for a,b,front in [(0j,V(width),False),(V(width),V(width,height),True),
                      (V(width,height),V(0,height),False),(V(0,height),0j,False)]:
        size=abs(b-a)
        u=(b-a)/size
        q=(a+b)*.5
        if front:
            for start,stop in [(0,mid-door),(mid+door,height)]:
                wallstrip(a+u*(start+stop)/2,u,stop-start)
                count=max(1,int((stop-start)//171))
                for i in range(count):window(a+u*(start+(stop-start)*(i+.5)/count),u,True)
        else:
            wallstrip(q,u,size)
            count=int(size//209)
            for i in range(count):window(a+u*size*(i+.5)/count,u,False)
        for pt in [a+u*9,b-u*9]:
            beam(m,pt,u,15,0,top,6,5)
            beam(m,pt,u,20,0,lo,14,8)
            beam(m,pt,u,22,top-28,top-21,6,9)
        # A continuous band and parapet follow every elevation. Leave the
        # municipal courtyard and the original playable rooftop clear.
        beam(m,q,u,size+6,top-24,top-18,6,8)
        beam(m,q,u,size+4,top-18,top-7,wall,5)
        beam(m,q,u,size+10,top-7,top,6,12)
        if civic or kind=='parapet':
            beam(m,q,u,size+2,top,top+19,wall,9,-6)
            beam(m,q,u,size+9,top+19,top+24,6,13,-8)
        else:
            # Projecting pitched tile or zinc eaves, matching the house palette.
            n=ceil(size/91)
            for i in range(n):
                l=a+u*size*i/n
                r=a+u*size*(i+1)/n
                m.face(roof,[p(l-30j*u,top-4),p(r-30j*u,top-4),
                             p(r+11j*u,top+9),p(l+11j*u,top+9)])
            beam(m,q,u,size,top-7,top-4,8,4,26)
    # Return the cladding around the open threshold and the inside faces.
    # All pieces are a thin visual lining of the original solid surfaces.
    inset=GRID
    def inside(q,u,length):
        n=ceil(length/167)
        for i in range(n):
            at=q+u*((i+.5)/n-.5)*length
            panel(m,at,u,length/n,0,lo+10,8,1.5)
            panel(m,at,u,length/n,lo+10,PROFILE['headroom'],wall if wall!=5 else 0,1.5)
        beam(m,q,u,length,lo+8,lo+12,8,4)
        beam(m,q,u,length,PROFILE['headroom']-9,PROFILE['headroom'],6,6)
    inside(V(inset,height/2),1j,height-2*inset)
    for x in (inset,height-inset):
        inside(V(width/2,x),-1 if x==inset else 1,width-2*inset)
    for start,stop in [(inset,mid-door),(mid+door,height-inset)]:
        inside(V(width-inset,(start+stop)/2),-1j,stop-start)
    for side in (-1,1):
        panel(m,V(width-inset/2,mid+side*door),side,inset,0,PROFILE['headroom'],8,1)
    origin=V(width,mid)
    depth=DETAIL['awning_depth']
    lintel=PROFILE['headroom']
    balcony=DETAIL['awning_top']
    beam(m,origin,1j,door*2+38,lintel,lintel+8,6,10)
    for s in (-1,1):
        jamb=origin+1j*s*(door+7)
        beam(m,jamb,1j,13,0,lintel,8,10)
        beam(m,jamb,1j,19,0,lo,14,12)
        beam(m,jamb,1j,19,lintel-12,lintel,6,12)
        # The native sign is offset beyond the slab. Hold it with iron stays.
        pole=origin+1j*s*(door+5)
        m.rod(11,p(pole+3,lintel-7),p(pole+depth,balcony),1.7,n=6)
        m.rod(11,p(pole+4,balcony-55),p(pole+depth*.51,balcony-2),1.35,n=6)
        m.rod(11,p(pole+depth,balcony+2),p(pole+depth,balcony-GRID),2,n=6)
    beam(m,origin+depth,1j,door*2+15,balcony-GRID,balcony,8,4,-2)
    beam(m,origin+depth,1j,door*2+23,balcony,balcony+5,8,9,-5)
    for i in range(4):
        left=mid+(door+8)*(i*.5-1)
        right=left+(door+8)*.5
        m.face(7,[(width+depth,left,balcony+5),(width+depth,right,balcony+5),
                  (width,right,lintel+1),(width,left,lintel+1)])
    return m.export(V(width/2,height/2))


def build():
    plans=[b for b in LAYOUT['buildings'] if b['kind']=='shop']
    editor=read('map06_port/HOUSE_HUBS.json')['sign_editor']
    level=(SRC/'maps/MAP03.wad').read_bytes().decode('latin1')
    signs=set()
    for row in re.findall(r'thing\s*\{([^}]+)\}',level):
        values=dict(re.findall(r'(\w+)\s*=\s*(-?\d+);',row))
        if values.get('type')==str(editor):
            signs.add(tuple(int(values.get(k,0)) for k in ('x','y','angle','height')))
    assert len(signs)==len(plans)
    code=['// Fachadas de los comercios, generadas a partir de los solares de Barracas.',
          'class CaelumShopArchitecture : Object play','{',
          '    static void Add(class<Actor> kind,int x,int y,int facing,Name modelName)','    {',
          '        let wall=Actor.Spawn(kind,(x,y,0),NO_REPLACE);',
          '        if(wall==null)return;',
          '        wall.Angle=facing;',
          '        wall.A_ChangeModel(\'None\',0,"'+FOLDER+'",modelName);','    }',
          '    static void Place()','    {']
    models={}
    for b in plans:
        x,y,u,v=b['bounds']
        civic=b.get('civic',False)
        w,h=(u-x,v-y) if civic else PROFILE['size']
        sx,sy=local_point(b,w+DETAIL['awning_depth']+EDGE,h//128*64)
        signs.remove((sx,sy,b['angle'],DETAIL['awning_top']-GRID))
        style=b['shop_index']%len(CONFIG['town'])
        name='civic' if civic else f'shop{style}'
        if name not in models:
            models[name]=frontage(w,h,style,civic)
            emit(f'{FOLDER}/{name}.obj',models[name],CHECK)
        radius=2048 if civic else 1024
        code.append(f'        Add("CAStreet{radius}",{(x+u)//2},{(y+v)//2},{b["angle"]},"{name}.obj");')
    code+=['    }','}']
    emit('caelum/data/CaelumShopArchitecture.zs','\n'.join(code)+'\n',CHECK)
    print(len(plans),'doorways and sign anchors matched.',len(models),'shopfronts.')


if __name__=='__main__':
    build()
