"""Period transport and siege appearance only. Keep the existing actors and pivots."""
import json
import sys
from math import cos, sin, pi, tau
from pathlib import Path
from period_mesh import Mesh, emit, SRC
from period_nature import SURFACE

RAM=json.loads(Path(__file__).with_name('siege_visuals.json').read_bytes())['ram']
OAK, DARK, LINEN, IRON, BRASS, GREEN, RED, STEEL=range(8,16)
GLASS=('graphics/ca_period/walls.png',10)
SIDES=(-1,1)


class Vehicle(Mesh):
    # x across, y towards the drawbar / bow, z vertical.
    def face(self,mat,pts,uv=None):
        super().face(mat,[(x,-y,1.2*z) for x,y,z in pts],uv)


def wheel(m,x,y,z,r,thickness,kind):
    train=kind=='rail'
    wood=RED if train else OAK
    tire=STEEL if train else IRON
    spread=thickness/2
    def pt(a,d,w=0):
        u,v=x+w,y+cos(a)*d
        return (v,u,z+sin(a)*d) if kind=='ram' else (u,v,z+sin(a)*d)
    count=24 if kind!='ram' else 16
    profile=[(-spread,r*.80),(-spread,r*.94),(-spread*1.07,r),
             (spread*1.07,r),(spread,r*.94),(spread,r*.80)]
    for j in range(count):
        a,b=tau*j/count,tau*(j+1)/count
        for k,(one,two) in enumerate(zip(profile,profile[1:]+profile[:1])):
            mat=tire if k in (1,2,3) else wood
            m.face(mat,[pt(a,*one[::-1]),pt(b,*one[::-1]),pt(b,*two[::-1]),pt(a,*two[::-1])])
        if j%2==0:
            m.rod(wood,pt(a,0),pt(a,r*.86),r*.068,r*.045,n=5,caps=False)
    m.rod(wood,pt(0,0,-spread-1),pt(0,0,spread+1),r*.24,n=12)
    for side in SIDES:
        m.rod(IRON,pt(0,0,side*spread),pt(0,0,side*(spread+1.6)),r*.21,n=12)
        m.rod(BRASS if train else STEEL,pt(0,0,side*(spread+1.6)),pt(0,0,side*(spread+2.1)),r*.098,n=8)


CLOTH=('graphics/ca_period/sailcloth.png',None)


def cart():
    m=Vehicle(SURFACE)
    for y in range(-54,58,8):
        m.box(OAK,(0,y,38),(56,7.95,4))
    for side in SIDES:
        x=side*29
        m.box(DARK,(22*side,0,33),(5,116,8))
        for h in (44,52,60):
            m.box(OAK,(x,0,h),(3,116,7.8))
            m.box(DARK,(0,-56,h),(55,3,7.8))
        for y in (-54,-18,18,54):
            m.box(IRON,(31*side,y,52),(1.5,2.6,26))
            for h in (44,60):
                m.rod(STEEL,(31*side,y,h),(32*side,y,h),.8,n=6)
        m.box(DARK,(side*29,0,64),(4,118,2))
        m.rod(DARK,(side*22,41,32),(0,96,32),2,n=6)
        m.box(DARK,(side*22,48,29),(5,7,9))
        for y,r in ((-12,29),(48,25)):
            wheel(m,36.9*side,y,r,r,4,'cart')
    for y,z in ((-12,29),(48,25)):
        m.rod(IRON,(-41,y,z),(41,y,z),3)
    m.rod(OAK,(0,44,32),(0,124,32),3.5,2.2)
    m.rod(OAK,(-28,119,32),(28,119,32),2.4)
    for x in (-23,0,23):m.rod(IRON,(x-2,119,32),(x+2,119,32),2.75)
    m.box(DARK,(0,42,53),(54,17,4))
    for x in (-20,20):m.box(OAK,(x,42,47),(3,15,14))
    for x,y in ((-12,-34),(13,-26),(-10,-3)):
        m.box(OAK,(x,y,49),(20,23,18))
        for dy in SIDES:m.box(IRON,(x,y+8*dy,58.2),(20.4,1.2,.6))
    # Each bay sags between the rigid ribs.
    def roof(i,j):
        a=i*pi/16
        f=sin(pi*(j%4)/4)
        return ((29-.8*f)*cos(a),-58+7.25*j,64+32*sin(a)-f*(1.6+.45*cos(6*a)))
    for i in range(16):
        for j in range(16):
            corners=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            m.face(CLOTH,[roof(a,b) for a,b in corners],[(b/16,a/16) for a,b in corners])
        for j in (0,4,8,12,16):m.rod(DARK,roof(i,j),roof(i+1,j),.59,n=5,caps=False)
    for side in SIDES:
        for j in range(4):
            y=-58+29*j
            for u in range(6):
                def edge(s,drop):
                    return (side*31,y+29*s,65-drop*(4+2.7*sin(pi*s)))
                a,b=u/6,(u+1)/6
                m.face(CLOTH,[edge(a,1),edge(b,1),edge(b,0),edge(a,0)])
            for ay,by in [(y,y+15),(y+29,y+15)]:
                m.rod(DARK,(side*31.5,ay,64),(side*31.5,by,52),.5,n=5,caps=False)
    return m


def sail(m,top,foot,panels):
    def point(i,j):
        u,v=i/panels,j/8
        def mix(a,b):return a*(1-u)+b*u
        y,h=[mix(a,b)*(1-v)+mix(c,d)*v for a,b,c,d in zip(*top,*foot)]
        return (1+sin(pi*u)*sin(pi*v)*15,y,h)
    for i in range(panels):
        for j in range(8):
            corners=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            if j==0 and top[0]==top[1]:corners.pop(1)
            m.face(CLOTH,[point(a,b) for a,b in corners],[(a/panels,b/8) for a,b in corners])
            if i%2==0:m.rod(OAK,point(i,j),point(i,j+1),.16,n=4,caps=False)


def ship():
    m=Vehicle(SURFACE)
    stations=[(-192,4),(-168,29),(-128,45),(-64,54),(0,56),(64,53),(128,40),(168,22),(192,.5)]
    def edge(s,side,t):
        y,w=s
        return (side*w*(.13+.87*sin(t*pi/2)),y,-32+64*t+11*t*(abs(y)/192)**4)
    for a,b in zip(stations,stations[1:]):
        for side in SIDES:
            for j,mat in enumerate([DARK,DARK,RED,RED,DARK,OAK,OAK,DARK,GREEN,OAK]):
                p,q=j/10,(j+1)/10
                m.face(mat,[edge(a,side,p),edge(b,side,p),edge(b,side,q),edge(a,side,q)])
                m.rod(DARK if j!=8 else BRASS,edge(a,side,q),edge(b,side,q),.37,n=5,caps=False)
            u,v=edge(a,side,1),edge(b,side,1)
            m.rod(DARK,u,v,1.75)
            rail=lambda p:(p[0],p[1],p[2]+13)
            m.rod(OAK,u,rail(u),1)
            if a[0] not in (-64,0):m.rod(DARK,rail(u),rail(v),.64,n=6)
        for i in range(14):
            def deck(s,j):return (s[1]*(2*j/14-1),s[0],30+11*(abs(s[0])/192)**4)
            m.face(OAK,[deck(a,i),deck(a,i+1),deck(b,i+1),deck(b,i)])
    for side in SIDES:
        for i in range(2):
            x=side*(43+4*i)
            m.rod(OAK,(x,-58,38),(x,102,39),.8)
            m.box(DARK,(x,109,39),(5,26,1.5))
        for y in (-84,84):
            m.box(OAK,(side*28,y,40),(22,26,18))
            for dy in (-9,9):m.box(IRON,(side*28,y+dy,49),(22.3,2,1))
        for y in (-100,-75,-50,-25,0,25,50,75,100):
            w=next(w+(v-w)*(y-a)/(b-a) for (a,w),(b,v) in zip(stations,stations[1:]) if a<=y<=b)
            m.rod(BRASS,(side*(w-4),y,21),(side*w,y,21),3.4,n=12)
            m.rod(IRON,(side*w,y,21),(side*(w+.4),y,21),2.5,n=12)
    for station in (stations[0],stations[-1]):
        for j in range(10):
            p,q=j/10,(j+1)/10
            m.face(DARK,[edge(station,-1,p),edge(station,1,p),edge(station,1,q),edge(station,-1,q)])
    m.box(DARK,(0,-202,25),(3,25,36))
    m.rod(OAK,(0,-209,46),(0,-160,48),1.3)
    m.rod(DARK,(0,-185,-28),(0,188,-28),3)
    m.rod(OAK,(0,35,30),(0,35,288),3.3,1.4,12)
    for height in (46,69,151,236,268,280):
        radius=3.3-1.9*(height-30)/258+.55
        m.rod(IRON,(0,35,height),(0,35,height+3),radius,n=12)
    for start,end in [((0,36,267),(0,-121,243)),((0,36,71),(0,-140,68))]:
        m.rod(DARK,start,end,1.8,1)
    sail(m,[(32,267),(-117,243)],[(31,72),(-136,69)],14)
    sail(m,[(39,276),(39,276)],[(43,69),(185,56)],12)
    m.face(RED,[(0,35,287),(4,3,281),(0,35,276)])
    for x,y in ((-51,-50),(51,-50),(-47,105),(47,105),(0,-176),(0,190)):
        m.rod(DARK,(x,y,34),(0,35,276),.48,n=5)
    m.box(IRON,(0,-48,32),(49,58,4))
    m.box(OAK,(0,-48,35),(44,54,4))
    for x in SIDES:m.box(IRON,(x*18,-48,37.2),(2,54,.8))
    m.box(DARK,(0,-132,44),(47,40,25))
    m.box(GREEN,(0,-132,58),(51,44,3))
    for side in SIDES:
        for y in (-142,-123):
            m.box(BRASS,(side*23.6,y,46),(1,13,12))
            m.box(GLASS,(side*24,y,46),(1,11,10))
    # Existing use target on the pier.
    m.box(DARK,(72,0,61),(5,5,74))
    m.box(OAK,(72,0,90),(4,24,20))
    m.face(LINEN,[(74.2,0,96),(74.2,0,82),(74.2,8,82)])
    m.rod(IRON,(74.2,0,80),(74.2,0,99),.5,n=4)
    return m


def train():
    m=Vehicle(SURFACE)
    for y in range(-392,393,24):m.box(DARK,(0,y,0),(80,8,3))
    for side in SIDES:m.box(STEEL,(side*26.8,0,2),(3,800,4))
    m.box(IRON,(0,-172,30),(78,328,12))
    # Tubular boiler, firebox, pressed brass bands, stack and steam domes.
    m.rod(GREEN,(0,-316,76),(0,-124,76),30,n=24)
    m.rod(IRON,(0,-317,76),(0,-262,76),30.6,n=24)
    for y in (-316,-263,-223,-178,-128):
        m.rod(BRASS,(0,y-1,76),(0,y+1,76),31,n=24)
    for y,r,mat in [(-318,26,STEEL),(-320,24,IRON),(-322,6,BRASS)]:
        m.rod(mat,(0,y,76),(0,y+2.2,76),r,n=24)
    for i in range(12):
        a=tau*i/12
        x,z=21*cos(a),76+21*sin(a)
        m.rod(STEEL,(x,-320,z),(x,-321,z),1,n=5)
    m.rod(IRON,(0,-270,101),(0,-270,130),9,9,16)
    m.rod(IRON,(0,-270,130),(0,-270,144),9,14,16)
    m.rod(BRASS,(0,-270,144),(0,-270,147.8),14,13,16)
    m.rod(IRON,(0,-270,147.8),(0,-270,148),11,n=16)
    for y,mat in [(-230,BRASS),(-174,GREEN)]:
        m.rod(BRASS,(0,y,103),(0,y,108),14,12,16)
        m.rod(mat,(0,y,108),(0,y,118),12,11,16)
        m.rod(BRASS,(0,y,118),(0,y,122),11,6,16)
        m.rod(BRASS,(0,y,122),(0,y,123),6,2,16)
    m.box(IRON,(0,-307,108),(11,13,10))
    m.rod(BRASS,(0,-299,118),(0,-319,118),9,n=16)
    m.rod(LINEN,(0,-319.1,118),(0,-320,118),7,n=16)
    m.box(RED,(0,-331,33),(84,9,9))
    for x in range(-36,37,6):
        m.rod(RED,(x,-335,31),(x,-360+abs(x)*.63,5),1.75,n=5)
    for side in SIDES:
        m.rod(RED,(0,-360,5),(side*39,-335,5),2)
        m.rod(STEEL,(side*32,-300,76),(side*32,-119,76),1.2)
        for y in (-290,-222,-174,-132):
            m.rod(BRASS,(side*27,y,76),(side*33,y,76),1.1,n=6)
        m.rod(IRON,(side*35,-320,38),(side*35,-281,38),11,n=12)
        m.box(RED,(side*35,-220,49),(12,205,4))
    # Cab, coal tender and connecting gear.
    m.box(GREEN,(0,-84,55),(80,72,44))
    m.box(GREEN,(0,-119,98),(80,3,50))
    m.box(GREEN,(0,0,60),(76,64,60))
    m.box(IRON,(0,0,90),(78,66,4))
    for i in range(6):
        for j in range(4):
            m.rod(IRON,(-30+i*12,-21+j*14,91),(-31+i*12,-21+j*14,96+(i*3+j*7)%11),9,4,n=6)
    for side in SIDES:
        x=side*38
        for y in (-118,-83,-50):m.box(DARK,(x,y,100),(5,4,50))
        for z in (77,121):m.box(BRASS,(x,-84,z),(6,72,3))
        for z in (38,86):m.box(BRASS,(x,0,z),(2,64,2))
        for y in (-26,26):m.box(BRASS,(x,y,62),(2,2,46))
        m.box(RED,(x,-84,46),(6,72,3))
    m.rod(IRON,(0,29,33),(0,104,33),4)
    for y in (36,91):m.box(RED,(0,y,34),(73,6,8))
    for side in SIDES:
        for y,delta in ((36,1),(91,-1)):
            m.rod(IRON,(side*26,y,34),(side*26,y+delta*10,34),3)
            m.rod(STEEL,(side*26,y+delta*10,34),(side*26,y+delta*12,34),5)
        for y in (-17,17,128,163,285,320):
            m.box(IRON,(side*32,y,26),(6,9,20))
            m.box(DARK,(side*32,y,31),(7,25,4))
    m.box(DARK,(0,224,36),(82,256,10))
    for side in SIDES:
        x=side*40
        m.box(DARK,(x,224,61),(4,256,42))
        m.box(GREEN,(x,224,120),(4,256,10))
        for y in range(96,353,32):
            m.box(OAK,(x,y,99),(5,4,38))
            m.box(OAK,(x*1.05,y,60),(1,3,38))
        for z in (43,80,113,124):m.box(BRASS,(x,224,z),(5,256,2))
        for y in range(112,340,32):
            m.box(RED,(side*42,y,61),(1.2,26,30))
            m.box(DARK,(side*42.8,y,61),(1,22,26))
            m.box(RED,(side*22,y,55),(30,21,9))
            m.box(OAK,(side*22,y+11,64),(30,3,28))
        for y in (96,352):
            m.box(DARK,(side*28,y,84),(25,4,88))
            m.box(GLASS,(side*28,y,98),(18,5,28))
            for j in range(3):m.box(OAK,(side*(32+4*j),y,37-j*9),(8,21,3))
    for start,end in ((92,356),(-125,-43)):
        for i in range(16):
            def roof(j,y):return (44*cos(j*pi/16),y,124+12*sin(j*pi/16))
            m.face(IRON,[roof(i,start),roof(i+1,start),roof(i+1,end),roof(i,end)])
            for y in (start,end):m.face(GREEN,[(0,y,124),roof(i,y),roof(i+1,y)])
    for y in (-292,-228,-164,-17,17,128,163,285,320):
        r=22 if y<-100 else 16
        m.rod(IRON,(-34,y,r+4),(34,y,r+4),3)
        for side in SIDES:
            x=side*26.8
            wheel(m,x,y,r+4,r,5,'rail')
            if r==22:m.rod(BRASS,(x,y-6,19),(side*42,y-6,19),3.5)
    for side in SIDES:
        m.rod(STEEL,(side*40,-298,19),(side*40,-170,19),2.2,n=6)
        m.rod(STEEL,(side*41,-311,38),(side*41,-234,19),2.4,n=6)
        m.rod(IRON,(side*35,-311,38),(side*41,-311,38),3)
    return m


def ram(travel=0,mode='complete'):
    m=Mesh(SURFACE)
    if mode=='suspension':
        m.rod(IRON,(0,0,0),(1,0,0),.9/36,n=8)
        for x in (0,.9):m.rod(STEEL,(x,0,0),(x+.1,0,0),.033,n=8)
        return m
    top=RAM['suspension_top_y']
    if mode!='moving':
        for x in (-48,48):
            m.box(DARK,(x,0,18),(8,70,8))
            m.rod(IRON,(x,-42,15),(x,42,15),2,n=12)
            for side in SIDES:wheel(m,side*38,x,15,15,7,'ram')
        for x in RAM['suspension_x']:
            m.box(OAK,(x,0,top),(9,38,7))
            for side in SIDES:
                m.rod(OAK,(x,side*30,20),(x,side*13,top),4.2,n=5)
                m.box(IRON,(x,side*29,24),(8,8,11))
                m.box(IRON,(x,side*14,top),(10,6,8))
                for z,y in ((24,29),(top,14)):
                    m.rod(STEEL,(x,side*y,z),(x,side*(y+5),z),1.35,n=8)
                if mode=='complete':
                    m.rod(IRON,(x,side*9,top-3),(x+travel,side*9,49),.9)
        for side in SIDES:
            m.box(OAK,(-16,side*30,16),(150,8,8))
            m.rod(DARK,(-72,side*30,20),(12,side*13,top-2),3,n=5)
            m.rod(DARK,(45,side*30,20),(12,side*13,top-2),3,n=5)
            for x in (-87,-48,15,54):m.box(IRON,(x,side*30,16),(5,9,9))
    if mode=='frame':return m
    def pt(x,y=0,z=44):
        return (x-32,y,z-30) if mode=='moving' else (x+travel,y,z)
    r=RAM['log_radius']
    a,b=RAM['log_start'][0],RAM['log_end'][0]
    m.rod(DARK,pt(a),pt(b),r,n=16)
    for x in (-72,-18,15):
        m.rod(IRON,pt(x-2),pt(x+2),r+.7,n=16)
        for i in range(8):
            t=tau*i/8
            m.rod(STEEL,pt(x,cos(t)*r,44+sin(t)*r),pt(x,cos(t)*12.4,44+sin(t)*12.4),.76,n=5)
    for side in SIDES:
        for x in (-72,-42,-12):
            m.rod(OAK,pt(x,side*8,41),pt(x,side*24.5,41),2.3,1.7)
            m.rod(IRON,pt(x,side*21,41),pt(x,side*23,41),2.3)
        m.box(IRON,pt(-46,side*10.8),(80,1.5,4))
    m.rod(IRON,pt(b),pt(30),r+1,14,16)
    m.box(STEEL,pt(32),(4,25,25))
    for z in (36,52):m.box(IRON,pt(28,0,z),(4,24,2))
    return m


def build():
    check='--check' in sys.argv
    vehicle={'covered_cart':cart(),'merchant_ship':ship(),'steam_train':train()}
    siege={'siege_ram_'+name:ram(shift) for name,shift in RAM['states']}
    siege.update({'ram_'+kind:ram(mode=kind) for kind in ('frame','moving','suspension')})
    for folder,models in [('vehicles',vehicle),('siege',siege)]:
        for key,mesh in models.items():
            emit(f'models/caelum/{folder}/period_{key}.obj',mesh.export(),check)
            print(key,len(mesh.points),'vertices',sum(map(len,mesh.groups.values())),'faces')
    # Run after the original source generators. Preserve their OBJ files for derivatives.
    for path,keys in [('MODELDEF',['covered_cart','merchant_ship',*siege]),
                      ('caelum/data/atlas_apparatus.modeldef',['steam_train']),
                      ('caelum/data/transport_vehicles.modeldef',['steam_train'])]:
        data=(SRC/path).read_bytes()
        for key in keys:
            old=f'"ca_{key}.obj"'.encode()
            new=f'"period_{key}.obj"'.encode()
            assert data.count(old)+data.count(new)==1,(key,path)
            data=data.replace(old,new)
        if check:assert (SRC/path).read_bytes()==data,path
        else:(SRC/path).write_bytes(data)


if __name__=='__main__':
    build()
