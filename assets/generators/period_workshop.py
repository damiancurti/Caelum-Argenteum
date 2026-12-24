"""Rebuild the period workshop, household and siege catalogue from the preserved sources."""
import hashlib
import json
from math import sin, cos, tau
from pathlib import Path
import sys
import zipfile
from period_mesh import Mesh, ROOT, SRC, emit
from workshop_details import (OAK,WALNUT,LINEN,IRON,BRASS,GREEN,RED,STEEL,IVORY,FLAME,SHEET,
                              basin,table,fieldwood,stud,line,turn,mannequin,barricade)

SOURCE=ROOT/'assets/source/art/workshop_1127'
GUN=json.loads(Path(__file__).with_name('siege_visuals.json').read_bytes())['cannon']
CHECK='--check' in sys.argv


def material(path,variant,tag):
    key=Path(path).stem
    if 'wood' in key:return OAK if variant==1 or 'camp/' in tag or 'barricade' in tag else WALNUT
    if 'iron' in key or 'metal' in key:return IRON
    if 'lock' in key or 'brass' in key:return BRASS
    if 'inside' in key:return 2
    if 'cloth' in key:
        return ([RED,GREEN,LINEN][variant] if 'sofa' in tag else LINEN)
    if key in ('enamel','ca_station_wax'):return IVORY
    if key=='ca_station_leather':return ('graphics/ca_period/walls.png',8)
    if 'stone' in key:return 0
    if key=='CMST03':return ('graphics/ca_period/walls.png',14)
    if key.startswith(('CMIN','CMEX')):return ('graphics/ca_period/walls.png',0)
    return (path,None)


def load(text):
    pts=[];uv=[];faces=[]
    for row in text.splitlines():
        words=row.split()
        if not words:continue
        if words[0]=='v':
            x,h,z=map(float,words[1:4])
            pts.append((x,-z,h))
        elif words[0]=='vt':
            u,v=map(float,words[1:3]);uv.append((u,1-v))
        elif words[0]=='usemtl':tex=words[1]
        elif words[0]=='f':
            refs=[tuple(int(v)-1 for v in word.split('/')[:2]) for word in words[1:]]
            faces.append((tex,[pts[i] for i,j in refs],[uv[j] for i,j in refs]))
    return pts,faces


def reface(m,faces,tag,variant):
    for tex,pts,uv in faces:
        mat=material(tex,variant,tag)
        if 'breath' in tex and 'camp/' in tag:continue
        if isinstance(mat,tuple) and mat[1] is None:
            m.face(mat,pts,uv)
            continue
        # Consistent object-space projection also replaces the old single-pixel ramps.
        lo=list(map(min,zip(*pts)))
        spans=[max(d)-min(d) for d in zip(*pts)]
        i,j=sorted(range(3),key=lambda k:-spans[k])[:2]
        scale=34 if mat in (WALNUT,OAK,LINEN) else 19
        def coord(p,n):
            extent=min(.99,max(.035,spans[n]/scale))
            return .5+.39*(1-extent)*sin(lo[n]/scale*4)+extent*((p[n]-lo[n])/max(.001,spans[n])-.5)
        if mat in (WALNUT,OAK) and 'door' in tag and spans[2]>2:i,j=2,max((0,1),key=spans.__getitem__)
        m.face(mat,pts,[(coord(p,i),coord(p,j)) for p in pts])


def wheel(m,x,y,z,r,side):
    for radius in (r*.8,r*.98):
        turn(m,IRON,(x,y,z),[(-.78,radius-.3),(-.56,radius+.2),(.56,radius+.2),(.78,radius-.3)],32,1)
    for j in range(12):
        t=tau*j/12
        stud(m,(x+.886*r*cos(t),y+side*.4,z+.886*r*sin(t)),.59,IRON)
    turn(m,BRASS,(x,y,z),[(-.94,4.15),(-.75,4.52),(.75,4.52),(.94,4.15)],20,1)
    stud(m,(x,y+side*.94,z),2.7,STEEL)


def cannon(m,key):
    # Each collar follows the same rigid recoil and breech position as the old mesh.
    if key in ('ca_cannon_flash','ca_cannon_round'):return
    assembly=key.startswith('ca_siege')
    if assembly:
        dx,opened=next((r,o) for name,r,o in GUN['states'] if key.endswith(name))
        h=GUN['breech'][1]
        x,z,y=GUN['wheel_center']
        r=GUN['wheel_radius']
    else:
        dx=0;h=0;opened=key.endswith('open')
        x,z,y,r=0,21.6,24,21.6
    if assembly or key.endswith('frame'):
        for sign in (-1,1):
            wheel(m,x+dx,sign*(y+2.8),z,r,sign)
            if assembly:
                line(m,WALNUT,(-49+dx,sign*7,7),(3+dx,sign*13,25),3.13)
                for j in range(5):stud(m,(-44+dx+j*10,sign*(10+j*1.13),8.8+j*3.48),.88)
        if not assembly:return
    bands=[(-17,7.9),(-10,7.8),(-4,7.5),(14,6.4),(49,4.2),(56,4.1)] if assembly else [(-13,5.1),(-7,5.1),(6,4.5),(23,3.8),(37,3.4)]
    for i,(u,r) in enumerate(bands):
        turn(m,IRON,(u+dx,0,h),[(-1.55,r*.77),(-1,r),(1,r),(1.55,r*.77)],24,0)
        if i in (1,len(bands)-1):
            turn(m,BRASS,(u+dx,0,h),[(-.36,r+.05),(.36,r+.05)],24,0)
    # Raised tangent sight, vent and retained breech fittings.
    bx=-13 if assembly else -8
    r=8 if assembly else 5.1
    m.box(IRON,(bx+dx,0,h+r),(3,3,1.7))
    m.box(BRASS,(bx+dx,0,h+r+1),(1.25,1.7,1.2))
    line(m,BRASS,(bx+dx,2,h+r-.4),(bx+dx,3,h+r+1.2),.4)
    if assembly:
        for sign in (-1,1):
            for t in (-25,-21):stud(m,(dx+t,8.15*sign,h+3),.8)
        stud(m,(dx-29,-11 if opened else 0,h),1.67)


def entrance(m,key):
    if 'gate' in key:
        for sign in (-1,1):
            for side in (-1,1):
                for h in (12,48,86):
                    stud(m,(51*sign,6*side,h),1.48,IRON)
                if key.endswith('broken'):continue
                for h in (18,79):
                    fieldwood(m,(sign*27,side*3.1,h),(39,1.1,3.8),IRON)
                    for t in (10,22,36,45):stud(m,(sign*t,side*3.8,h),.81)
                if key.endswith('intact'):
                    line(m,IRON,(sign*44,side*3.1,78),(sign*10,side*3.1,19),1.03)
        return
    if key.endswith('_door'):
        for side in (-1,1):
            for x in (-14,14):
                for z,hh in ((26,33),(80,59)):
                    m.box(WALNUT,(x,5.23*side,z),(23,.65,hh))
                    for j in (-1,1):
                        fieldwood(m,(x+10*j,side*5.7,z),(1.65,.89,hh),OAK)
                        fieldwood(m,(x,side*5.7,z+(.5*hh-1)*j),(21,.89,1.7),OAK)
                    m.box(WALNUT,(x,side*5.86,z),(15,.66,hh-8))
            m.box(IRON,(22,side*6,48),(4,.8,12))
            stud(m,(22,side*6.8,50),2.1)
            line(m,BRASS,(22,side*8,50),(16,side*8,50),.71)
            for z in (17,59,104):line(m,BRASS,(-30,side*5.6,z-4),(-30,side*5.6,z+4),1.05)


def camp(m,key,h):
    i=int(key.split('_')[-1])
    for j in range(10):
        a=tau*j/10
        turn(m,0 if j%3 else 2,(6.7*cos(a),6.7*sin(a),0),
             [(0,1.46),(1.1,1.85),(1.85+.4*sin(j),1.45),(2.32+.48*sin(j),.15)],6)
    for j in range(5):
        a=tau*j/5+.26
        line(m,5,(6*cos(a),6*sin(a),1.32),(-2*cos(a),-2*sin(a),3.5),.87)
    if i in (0,5):return
    for j in range(11):
        a=tau*j/11+.35*i
        x,y=3.6*cos(a),3.6*sin(a)
        height=min(16,h-3)*(.64+.24*sin(j*1.93+i))
        for k in range(6):
            def tip(v,u):
                r=1.61*(1-v)
                return (x*(1-v*.78)+r*cos(u)+.87*v*sin(6*v+j+i),y*(1-.68*v)+r*sin(u),2+height*v)
            v=k/6;w=(k+1)/6
            for n in range(7):
                a0=tau*n/7;a1=tau*(n+1)/7
                count=3 if k==5 else 4
                m.face(FLAME,[tip(v,a0),tip(v,a1),tip(w,a1),tip(w,a0)][:count],
                       [(n/7,v),((n+1)/7,v),((n+1)/7,w),(n/7,w)][:count])


def fasten(m,faces,x,z,r):
    # Project onto the frontmost triangle even when a door is open or offset.
    hits=[]
    for _,pts,_ in faces:
        ax,ay,az=pts[0]
        for b,c in zip(pts[1:],pts[2:]):
            bx,by,bz=b
            cx,cy,cz=c
            det=(bx-ax)*(cz-az)-(cx-ax)*(bz-az)
            if abs(det)<1e-7:continue
            u=((x-ax)*(cz-az)-(cx-ax)*(z-az))/det
            v=((bx-ax)*(z-az)-(x-ax)*(bz-az))/det
            if min(u,v,1-u-v)>=0:hits.append(ay+u*(by-ay)+v*(cy-ay))
    if hits:stud(m,(x,min(hits)-.19*r,z),r)


def furnish(m,key,a,b,h,variant,faces):
    if 'bed' in key:
        low=min(h*.74,17)
        for x in (-a*.933,a*.933):
            for side in (-1,1):
                y=side*.92*b
                top=h if 'luxury' in key or side>0 else low+3
                line(m,WALNUT,(x,y,0),(x,y,top-1.8),1.65)
                stud(m,(x,y,top-1.7),2.05,axis=2)
            fieldwood(m,(x,0,low*.82),(2.5,b*1.84,2.8),OAK)
        for j in range(2 if a>22 else 1):
            x=(j-.5)*a*.88 if a>22 else 0
            turn(m,LINEN,(x,.59*b,low),[(0,.1),(1,12,5),(3,11,5),(4,.1)],16)
    elif 'sofa' in key:
        for x in (-.92*a,.92*a):
            line(m,WALNUT,(x,-b*.92,h*.7),(x,b*.74,h*.7),1.85)
            for y in (-b*.72,b*.72):
                line(m,WALNUT,(x,y,0),(x,y,h*.7),1.2)
                stud(m,(x,y,h*.7),1.26,axis=2)
        for j in range(9):fasten(m,faces,a*(j-4)/5,h*.81,.53)
    elif 'bookcase' in key or 'shelf' in key:
        for j in range(3):
            bottom=3.5+j*23
            fieldwood(m,(0,-b*.67,bottom-.6),(a*1.89,b*.8,1.2),WALNUT)
            for i in range(12):
                height=10.8+3.4*(1+sin(3*i+j))*.5
                x=(i-5.5)*a*.144
                y=-b*.9
                m.box([RED,WALNUT,GREEN,OAK][(i+j+variant)%4],(x,y,bottom+height*.5),(a*.134,2.3,height))
                for t in [1,height-1]:m.box(BRASS,(x,y-1.18,bottom+t),(a*.135,.19,.27))
    elif 'station_' in key or 'desk' in key or 'counter' in key:
        if any(t in key for t in ['anvil','forge','altar','fermentation','globe']):
            for s in (-1,1):
                for t in (-1,1):
                    x=s*.53*a;y=t*.53*b
                    fieldwood(m,(x,y,1.18),(a*.4,b*.4,2.35),IRON)
                    stud(m,(x,y,2.44),.74,axis=2)
        else:
            top=min(23.5,h*.89)
            for x in (-.72*a,.72*a):
                fieldwood(m,(x,0,top*.33),(1.5,b*1.58,1.7),WALNUT)
                for y in (-.76*b,.76*b):
                    fieldwood(m,(x,y,top*.5),(2.15,2.15,top),OAK)
                    m.box(IRON,(x,y,1.38),(2.3,2.3,2.71))
            fieldwood(m,(0,0,top*.34),(1.45*a,b*1.42,1.19),WALNUT)
            for x in (-a*.34,a*.34):
                fieldwood(m,(x,-b*.76,top*.85),(a*.645,1.95,4.4),OAK)
                stud(m,(x,-b*.76-1.23,top*.85),.82)
    elif any(n in key for n in ('closed','locked','open')) and 'bag' not in key:
        for d in (-1,1):
            for z in (2,h*.47,h*.82):fasten(m,faces,d*.92*a,z,.78)
    elif 'stove' in key or 'oven' in key:
        m.box(IRON,(0,-b+.76,h*.48),(1.44*a,2.52,.44*h))
        m.box(2,(0,-b-.5,h*.48),(1.22*a,.37,.33*h))
        line(m,BRASS,(-.52*a,-b-1,h*.62),(.52*a,-b-1,h*.62),.6)
        for j in (-1,0,1):stud(m,(j*.49*a,-b-.89,h*.35),1.11)
    elif 'fountain' in key or 'cistern' in key:
        turn(m,0,(0,0,0),[(0,a*.98,a*.9),(1.4,a,a*.93),(3,a*.88,a*.85)],24)
        turn(m,BRASS,(0,0,0),[(2,a*.97,a*.92),(2.55,a*.96,a*.91)],24)
    elif 'tent' in key:
        for x in (-.86*a,.86*a):
            for side in (-1,1):
                line(m,WALNUT,(x,side*b*.96,0),(x,side*b*.96,5),.78)
                line(m,LINEN,(x,side*b*.96,4),(x*.84,side*b*.63,h*.48),.35)


def rebuild(name,data):
    if name.endswith('/ca_large_canteen.obj'):return data.replace(b'\r\n',b'\n')
    m=Mesh(SHEET)
    path=Path(name)
    variant=int(path.stem[-1]) if '/forms/' in name else 0
    key=path.stem[:-2] if variant else path.stem
    pts,faces=load(data.decode('utf8'))
    x,y,z=zip(*pts)
    a,b,h=(max(x)-min(x))/2,(max(y)-min(y))/2,max(z)
    if key.endswith(('bathtub','toilet','sink')):
        basin(m,a,b,h,key.split('_')[-1],variant)
    elif key=='ca_barricade':barricade(m)
    elif 'training_dummy' in key:mannequin(m)
    elif any(w in key for w in ('_table','_chair','_dining')):
        table(m,a,b,h,'chair' in key,variant,'luxury' in key)
    else:
        reface(m,faces,name,variant)
        if 'cannon' in key:cannon(m,key)
        elif key.startswith('fire_'):camp(m,key,h)
        elif 'siege/' in name:entrance(m,key)
        else:furnish(m,key,a,b,h,variant,faces)
    assert len(m.points) and len(m.groups)<=32
    for tex in m.groups:
        if not (SRC/tex).is_file():raise ValueError((name,tex))
    return m.export()


def main():
    hashes={}
    with zipfile.ZipFile(SOURCE/'original.zip') as orig:
        for name in orig.namelist():
            new=rebuild(name,orig.read(name))
            emit('models/caelum/'+name,new,CHECK)
            hashes[name]=hashlib.sha256(new).hexdigest()
    raw=(json.dumps(hashes,indent=2,sort_keys=True)+'\n').encode()
    file=SOURCE/'outputs.json'
    if CHECK:assert file.read_bytes().replace(b'\r\n',b'\n')==raw
    else:file.write_bytes(raw)
    print(len(hashes),'workshop and siege models checked' if CHECK else 'workshop and siege models generated')


if __name__=='__main__':main()
