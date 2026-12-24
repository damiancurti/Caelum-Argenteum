"""Fit period street fronts and roof profiles to the installed WAD boundaries (#1097)."""
import re
import sys
import json
from collections import defaultdict, Counter
from math import floor, ceil, atan2, degrees
from shapely import polygonize, get_parts, STRtree
from shapely.geometry import Point, LineString, box
from shapely.geometry.polygon import orient
from period_mesh import ROOT, SRC, Mesh, V, p, emit
from regional_horizons import ROWS

CONFIG=json.loads((ROOT/'assets/source/art/period/houses.json').read_bytes())
HOUSE=json.loads((ROOT/'assets/map06_port/INTERIORS.json').read_bytes())
URBAN=json.loads((ROOT/'assets/campaign/URBAN_HOUSES.json').read_bytes())
TOP=HOUSE['height']
ART="graphics/ca_period/walls.png"
FOLDER="models/caelum/architecture/period"
CHECK="--check" in sys.argv


def records(raw,tag):
    for data in re.findall(tag+r'\s*\{([^}]+)\}',raw):
        yield dict(re.findall(r'(\w+)\s*=\s*"?([^";\s]+)',data))


def footprints(name):
    raw=(SRC/'maps'/f'{name}.wad').read_bytes().decode('utf8','ignore')
    pos=lambda v:(float(v['x']),float(v['y']))
    pts=[pos(v) for v in records(raw,'vertex')]
    kinds=[]
    for d in records(raw,'sector'):
        h=int(d.get('heightfloor',0))
        tag=int(d.get('id',0))
        kinds.append('wall' if h==TOP else 'window' if tag==232 else
                     'room' if tag==231 else 'door' if 13000<=tag<14000 else '')
    sides=list(records(raw,'sidedef'))
    walls=[]
    markers=[]
    doors=[Point(*pos(t)) for t in records(raw,'thing') if int(t['type'])==URBAN['portal_editor']]
    for line in records(raw,'linedef'):
        if 'sideback' not in line:continue
        a,b=(sides[int(line['side'+which])] for which in ('front','back'))
        x,y=kinds[int(a['sector'])],kinds[int(b['sector'])]
        if bool(x)==bool(y) and a.get('texturemiddle')!='CAUWIND':continue
        edge=LineString([pts[int(line['v1'])],pts[int(line['v2'])]])
        if a.get('texturemiddle')=='CAUWIND':
            markers.append((edge.centroid,'glass'))
        else:
            walls.append(edge)
            if (x or y) in ('door','window'):
                markers.append((edge.centroid,x or y))
    polys=[g for g in get_parts(polygonize(walls)) if g.area>0]
    if not polys:return []
    by_plot=defaultdict(list)
    index=STRtree([poly.exterior for poly in polys])
    for point,kind in markers+[(d,'portal') for d in doors]:
        i=index.nearest(point)
        if polys[i].exterior.distance(point)<16:
            by_plot[i].append((V(point.x,point.y),kind))
    return [(poly,by_plot[i]) for i,poly in enumerate(polys) if i in by_plot]


def rectangle(poly):
    coords=[V(*pt) for pt in list(orient(poly.minimum_rotated_rectangle,1).exterior.coords)[:4]]
    if abs(coords[1]-coords[0])<abs(coords[2]-coords[1]):
        coords=coords[1:]+coords[:1]
    a,b,c,d=coords
    return (a+c)/2,(b-a)/abs(b-a),abs(b-a)/2,abs(c-b)/2


def coords(q,u):
    t=q/u
    return t.real,t.imag


def panel(m,point,u,width,base,top,mat,depth=0):
    a=point-u*width/2-1j*u*depth
    b=a+width*u
    m.face(mat,[p(a,base),p(b,base),p(b,top),p(a,top)])


def beam(m,q,u,width,lo,hi,mat,depth,offset=0):
    a=q-u*width/2-u*1j*offset
    b=a+u*width
    m.prism(mat,[a-1j*u*depth,b-1j*u*depth,b,a],lo,hi)



CAELITH=('aerie','tide')
BRASS=('graphics/ca_period/surfaces.png',12)


def pointed(m,q,u,width,lo,hi,depth,glazing,outline):
    # The upper pane sits above a rectangular opening. Its two ribs bend in.
    def pane(x,h,d):
        return p(q+u*x-1j*u*d,h)
    for sign in (-1,1):
        points=[(sign*width*.5,lo),(sign*.39*width,lo+.51*(hi-lo)),(0,hi)]
        for (x,z),(y,h) in zip(points,points[1:]):
            face=[pane(0,z,depth),pane(x,z,depth),pane(y,h,depth)]
            if y:face.append(pane(0,h,depth))
            m.face(glazing,face,[(.5,1),(.04,1),(.21,.19),(.5,.19)][:len(face)])
            a=sign*min(5,width*.103)
            m.face(outline,[pane(x,z,depth+.4),pane(x+a,z,depth+.4),
                            pane(y+a,h,depth+.4),pane(y,h,depth+.4)])


def celestial_opening(m,q,u,kind,style,variant):
    door=kind in ('door','portal','entry')
    width=128 if kind=='entry' else 72 if door else 34 if kind=='window' else 38
    lo,hi=(0,120) if door else (HOUSE['window_sill'] if kind=='window' else 42,HOUSE['window_head'])
    if kind in ('portal','entry'):
        panel(m,q,u,width,lo,hi,12,4)
    elif kind not in ('door','window'):
        panel(m,q,u,width,lo,hi,10,5)
        panel(m,q,u,2,lo,hi,BRASS,6)
    for sign in (-1,1):
        col=q+u*sign*(width*.5+3)
        beam(m,col,u,6,lo,hi,6,7)
        panel(m,col,u,2,lo,hi,BRASS if door else 15,7.5)
        beam(m,col,u,8,hi-4,hi,6,8)
    if not door:beam(m,q,u,width+16,lo-5,lo,6,9)
    beam(m,q,u,width+14,hi,hi+4,6,8)
    pointed(m,q,u,width+3,hi+4,TOP-17,6,10 if style=='tide' else 15,6)
    panel(m,q,u,2.7,hi+4,TOP-18,BRASS,6.7)
    if door:
        beam(m,q,u,9,TOP-23,TOP-11,BRASS,9)


def celestial_roof(m,poly,style,variant,wall,roof,axis):
    from math import cos,sin,tau
    from shapely.ops import polylabel
    from shapely import constrained_delaunay_triangles
    # Clip every roof to the plot, including the re-entrant street corners.
    for face in get_parts(constrained_delaunay_triangles(poly)):
        m.face(6,[p(V(*v),TOP+2) for v in list(face.exterior.coords)[:3]])
    # On large lots corner lanterns keep the skyline visible above the eaves.
    center=polylabel(poly,tolerance=2)
    q=V(center.x,center.y)
    radius=min(292,center.distance(poly.boundary)*.95)
    if radius<12:return
    def tower(pos,r,height):
        dome=style=='tide'
        shaft=.51 if dome else .59
        n=8 if variant%2==0 else 10
        def pt(i,f,z):
            angle=tau*i/n
            return p(pos+axis*V(cos(angle),sin(angle))*r*f,TOP+height*z)
        rings=[(1,0,6),(.92,.09,wall),(.71,.17,wall),(.61,shaft-.08,6),
               (.72,shaft-.04,BRASS),(.73,shaft,roof)]
        if dome:
            rings+=[(.72,.62,roof),(.61,.73,roof),(.41,.815,roof),(.14,.86,6)]
        else:
            rings+=[(.48,.655,roof),(.26,.735,wall),(.11,.918,6)]
        rings+=[(.14,.93,BRASS),(.025,1,6)]
        for i in range(n):
            for (f,z,material),(g,w,_) in zip(rings,rings[1:]):
                m.face(material,[pt(i,f,z),pt(i+1,f,z),pt(i+1,g,w),pt(i,g,w)])
                if z>=shaft:
                    m.face(6 if i%2 else BRASS,[pt(i,f+.012,z),pt(i+.09,f+.012,z),
                                                pt(i+.09,g+.012,w),pt(i,g+.012,w)])
            m.face(BRASS,[pt(i,.025,1),pt(i+1,.025,1),p(pos,TOP+height)])
            a=pt(i+.24,.715,.195)
            b=pt(i+.76,.715,.195)
            c=pt(i+.76,.651,shaft-.18)
            d=pt(i+.24,.651,shaft-.18)
            m.face(10,[a,b,c,d])
            m.face(10,[d,c,pt(i+.5,.625,shaft-.1)])
    if radius>64:
        corners=list(poly.minimum_rotated_rectangle.exterior.coords)[:4]
        for x,y in corners:
            d=V(x,y)-q
            spot=q+d*.78
            loc=Point(spot.real,spot.imag)
            if abs(d)>1.42*radius and poly.contains(loc) and loc.distance(poly.boundary)>34:
                tower(spot,31,103 if style=='tide' else 166)
    for x,y,r,h in CONFIG['crowns'][variant]:
        base=CONFIG[style][variant][2]
        tower(q+axis*V(x,y)*radius,r*radius,h*min(base,radius*(3.55 if style=="tide" else 5.28)))


def opening(m,q,u,kind,style,variant):
    if style in CAELITH:return celestial_opening(m,q,u,kind,style,variant)
    door=kind in ('portal','door','entry')
    real=kind in ('window','door')
    width=(128 if kind=='entry' else 72 if door else 34 if kind=='window' else 38)
    lo,hi=(0,120) if door else (HOUSE['window_sill'] if real else 49, HOUSE['window_head'])
    stone=6 if style=='town' else 8
    if not real:
        if not door:panel(m,q,u,width,lo,hi,10,6)
        elif kind=='entry':
            beam(m,q,u,width,lo,hi,12,13)
        elif kind=='portal':panel(m,q,u,width,lo,hi,8,3)
    for sign in (-1,1):
        x=q+sign*u*(width/2+3)
        beam(m,x,u,6,lo,hi+4,stone,7)
        if not door and variant in (0,1,3,5):
            panel(m,x+sign*u*12,u,17,lo,hi,9 if variant!=3 else 15,4)
    if not door:
        beam(m,q,u,width+20,lo-6,lo,stone,10)
        if not real and variant in (0,2,4):
            for d in (-10,0,10):panel(m,q+u*d,u,1.4,lo,hi,11,8)
    beam(m,q,u,width+20,hi,hi+7,stone,10)
    if door or variant in (1,4):
        # Raised keystone and a separate moulded drip edge.
        beam(m,q,u,width+26,hi+7,hi+10,stone,13)
        beam(m,q,u,10,hi+1,hi+13,stone,14)
    if door and style=='town':
        panel(m,q,u,width-4,hi+11,hi+28,10,5)
        beam(m,q,u,width+16,hi+28,hi+33,6,10)


def house(m,poly,marks,style,variant):
    c,axis,L,W=rectangle(poly)
    shaped=not poly.interiors and poly.area/(4*L*W)>.975 and W>60
    wall,roof,profile=CONFIG[style][variant]
    celestial=style in CAELITH
    if celestial:celestial_roof(m,poly,style,variant,wall,roof,axis)
    if not shaped or celestial:profile='parapet'
    roofline=TOP+4
    rise=min(82,W*.31) if profile!='parapet' else 0
    if profile=='steep':rise=min(100,W*.5)
    if rise:
        inset=min(W*.78,L*.55) if profile=='hip' else 0
        a=c-L*axis
        b=c+L*axis
        for sign in (-1,1):
            offset=axis*1j*sign*(W+9)
            n=max(1,ceil(L/110))
            for i in range(n):
                def slope(t):
                    return [p(a+offset+axis*(2*L*t),roofline),
                            p(a+axis*(inset+2*(L-inset)*t),roofline+rise)]
                l,r=slope(i/n),slope((i+1)/n)
                m.face(roof,[l[0],r[0],r[1],l[1]])
            q=c+sign*axis*L
            m.face(roof if inset else (0 if wall==5 else wall),[p(q-offset,roofline),p(q+offset,roofline),p(q-axis*sign*inset,roofline+rise)],[(0,1),(1,1),(.5,0)])
        m.rod(roof,p(a+axis*inset,roofline+rise),p(b-axis*inset,roofline+rise),3,n=5)
    if shaped and not celestial and variant in (0,2,3,5):
        chimney=c+axis*(.55*L+.28j*W)
        h=TOP+rise+32
        beam(m,chimney,axis,23,TOP,h,5,26,-13)
        beam(m,chimney,axis,29,h-7,h,6,32,-16)
    ring=orient(poly,1).exterior
    edges=list(ring.coords)
    attached=defaultdict(list)
    for point,kind in marks:
        idx=min(range(len(edges)-1),key=lambda i:LineString(edges[i:i+2]).distance(Point(point.real,point.imag)))
        attached[idx].append((point,kind))
    for i,(a,b) in enumerate(zip(edges,edges[1:])):
        a,b=V(*a),V(*b)
        if abs(b-a)<1:continue
        u=(b-a)/abs(b-a)
        length=abs(b-a)
        mid=(a+b)/2
        # Only mask the solid surfaces of hub houses. The WAD owns actual apertures.
        parts=sorted([(coords(q-a,u)[0],k) for q,k in attached[i]])
        if any(k in ('door','window') for _,k in parts):
            if length>=28:
                opening(m,mid,u,parts[0][1],style,variant)
        elif length>2:
            if celestial or any(k in ('portal','entry','glass') for _,k in marks):
                steps=ceil(length/(82 if wall==5 else 194))
                rows=3 if wall==5 else 1
                for t in range(steps):
                    for f in range(rows):
                        panel(m,a+u*length*(t+.5)/steps,u,length/steps,TOP*f/rows,TOP*(f+1)/rows,wall,1.35)
                    panel(m,a+u*length*(t+.5)/steps,u,length/steps,0,22,14,2)
            for x,k in parts:
                if k not in ('door','window'):opening(m,a+x*u,u,k,style,variant)
            if shaped and any(k in ('portal','entry') for _,k in marks):
                for j in range(int(length//166)):
                    x=length*(j+.5)/int(length//166)
                    if min([abs(x-y) for y,_ in parts]+[length])>108:
                        opening(m,a+x*u,u,'extra',style,variant)
            if length>105:
                for v in (a+u*6,b-u*6):
                    if celestial:
                        beam(m,v,u,12,0,TOP,6,6)
                        panel(m,v,u,4,0,TOP,15,7)
                        beam(m,v,u,13,0,25,6,8)
                    else:panel(m,v,u,12,0,TOP,6 if style=='town' else 8,3)
        if length>=4:
            trim=6 if style=='town' or celestial else 8
            panel(m,mid,u,length,TOP-16,TOP-8,trim,2.5)
            beam(m,mid,u,length+1,TOP-6,roofline,trim,9)
            if not rise:
                panel(m,mid,u,length,roofline,TOP+20,wall,1)
                beam(m,mid,u,length+2,TOP+20,TOP+25,6,7)
                if celestial:
                    panel(m,mid,u,length,TOP+6,TOP+11,BRASS,2)
                    if length>96:
                        step=length/ceil(length/112)
                        for j in range(ceil(length/112)):
                            q=a+u*step*(j+.5)
                            beam(m,q,u,9,roofline,TOP+29,6,7)
                            pointed(m,q,u,9,TOP+29,TOP+43,4,6,BRASS)
                elif variant==4 and length>144:
                    panel(m,mid,u,124,TOP+24,TOP+39,wall,2)
                    beam(m,mid,u,136,TOP+39,TOP+44,6,8)


def build():
    bindings=[]
    counts=Counter()
    models=0
    def binding(cls,obj):
        bindings.append(f'Model {cls} {{ Path "{FOLDER}" Model 0 "{obj}.obj" Scale 1 1 1.2 CorrectPixelStretch DontCullBackFaces FrameIndex CDLS A 0 0 }}')
    sample=HOUSE["house_size"]
    y=(HOUSE["entrance"][1]+HOUSE["entrance"][3]-sample[1])/2
    for style in ('town','river','rural')+CAELITH:
        for i in range(6):
            m=Mesh(ART)
            a,b=sample[0]/2,sample[1]/2
            house(m,box(-a,-b,a,b),[(V(a,y),'entry')],style,i)
            emit(f'{FOLDER}/{style}{i}.obj',m.export(),CHECK)
    code=['// Generado por period_houses.py. Los modelos no alteran las colisiones.']
    calls=[]
    for name,region in [('CABAIRES','BA')]+[({3:'CABARRAS',4:'CABAPLAN'}.get(i,f'CAAT{i:02}'),ROWS[i-1]['region_id']) for i in range(3,81) if i not in (50,51,52,78,79,80)]:
        if name=='CABAIRES':
            data=json.loads((ROOT/'assets/buenos_aires/CITY.json').read_bytes())
            plots=[]
            for d in data['buildings']:
                if d['profile']=='house':
                    x,y,a,b=d['bounds']
                    plots.append((box(x,y,a,b),[(V(a,d["door_y"]+64),'portal')]))
        else:plots=footprints(name)
        if not plots:continue
        groups={}
        style=next((k for k,v in CONFIG['regions'].items() if region in v),'rural')
        cell=CONFIG['district_cell']
        for j,(poly,openings) in enumerate(plots):
            cent=poly.centroid
            key=(floor(cent.x/cell),floor(cent.y/cell))
            mesh=groups.setdefault(key,Mesh(ART))
            house(mesh,poly,openings,style,j%6)
            counts[style]+=1
        chunk=[]
        for i,(key,m) in enumerate(groups.items()):
            if not m.points:continue
            center=V(*(int((a+.5)*cell) for a in key))
            radius=ceil(max(abs(V(x,-z)-center) for x,h,z in m.points))
            obj=f'{name.lower()}_{i}'
            emit(f'{FOLDER}/{obj}.obj',m.export(center),CHECK)
            cls='CAStreet'+str(1<<radius.bit_length())
            chunk.append(f'            Add("{cls}",{int(center.real)},{int(center.imag)},"{obj}.obj");')
            models+=1
        if chunk:calls+=['        if(level.MapName=="'+name+'")','        {',*chunk,'            return;','        }']
    for cls in sorted(set(re.findall(r'CAStreet\d+',str(calls)))):
        code.append(f'class {cls} : Actor {{ Default {{ +NOINTERACTION +NOGRAVITY +NOBLOCKMAP RenderRadius {cls[8:]}; }} States {{ Spawn: CDLS A -1; Stop; }} }}')
        binding(cls,"town0")
    code+=['class CaelumStreetArchitecture : Object play','{',
           '    static void Add(class<Actor> kind,int x,int y,Name modelName)',
           '    {','        let piece=Actor.Spawn(kind,(x,y,0),NO_REPLACE);',
           '        if(piece!=null)piece.A_ChangeModel(\'None\',0,"'+FOLDER+'",modelName);',
           '    }','    static void Place()','    {',*calls,'    }','}']
    emit('caelum/data/period_houses.modeldef','\n'.join(bindings)+'\n',CHECK)
    emit('caelum/data/CaelumStreetArchitecture.zs','\n'.join(code)+'\n',CHECK)
    print(counts,models,'district groups',len(bindings),'bindings')


if __name__=='__main__':
    build()
