"""Deterministic period prop pass, #1127. No actors, use points or collision."""
from math import sin, cos, tau

SHEET='graphics/ca_period/surfaces.png'
OAK,WALNUT,LINEN,IRON,BRASS,GREEN,RED,STEEL=range(8,16)
IVORY=('graphics/ca_period/walls.png',6)
STRAW=('graphics/ca_period/walls.png',13)
FLAME=('models/caelum/cast/blaze.png',None)



def line(m,mat,a,b,r):
    m.rod(mat,a,b,r,n=8)


def turn(m,mat,center,rings,n=16,axis=2):
    # Pairs of axial offset and radius. A third value sets elliptical depth.
    def point(q,i):
        w,r=q[:2]
        s=q[2] if len(q)==3 else r
        u=r*cos(tau*i/n);v=s*sin(tau*i/n)
        d=[u,v,w] if axis==2 else ([w,u,v] if axis==0 else [v,w,u])
        return tuple(a+b for a,b in zip(center,d))
    for k,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(n):
            v=k/(len(rings)-1);w=(k+1)/(len(rings)-1)
            m.face(mat,[point(a,i),point(a,i+1),point(b,i+1),point(b,i)],
                   [(i/n,v),((i+1)/n,v),((i+1)/n,w),(i/n,w)])


def stud(m,p,r,mat=BRASS,axis=1):
    turn(m,mat,p,[(-.5*r,.1*r),(-.26*r,r),(.26*r,r),(.5*r,.1*r)],8,axis)


def fieldwood(m,c,size,mat):
    # Turn grain along the long edge of each plank.
    x,y,z=c;u,v,h=(d*.5 for d in size)
    pts=[(x+a*u,y+b*v,z+d*h) for d in (-1,1) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for face in [[3,2,1,0],[4,5,6,7],*[ [i,(i+1)%4,(i+1)%4+4,i+4] for i in range(4)]]:
        a,b,d=[pts[i] for i in (face[0],face[1],face[3])]
        long=sum(abs(p-q) for p,q in zip(a,b))>=sum(abs(p-q) for p,q in zip(a,d))
        uv=[(.01,.02),(.99,.02),(.99,.97),(.01,.97)]
        m.face(mat,[pts[i] for i in face],uv if long else [(v,u) for u,v in uv])


def leg(m,x,y,z,r,wood):
    turn(m,wood,(x,y,0),[(0,.76*r),(.05*z,.91*r),(.12*z,.7*r),(.21*z,.9*r),
         (.27*z,.56*r),(.61*z,.75*r),(.67*z,1.03*r),(.74*z,1.08*r),(.80*z,.88*r),(z,r)],10)
    for level in (.06,.69):turn(m,BRASS,(x,y,0),[(z*level,r),(z*level+.42,r)],10)


def table(m,a,b,h,chair,variant,rich):
    z=h*.49 if chair else h
    w=WALNUT if rich or variant!=1 else OAK
    t=min(z*.105,2.3)
    r=min(a*.114,b*.114,z*.087,2.8)
    ax=a-1.62*r;by=b-1.62*r
    for x in (-ax,ax):
        for y in (-by,by):leg(m,x,y,z-t,r,w)
        fieldwood(m,(x,0,z-t*1.92),(r*1.25,by*2,t*1.85),w)
    for y in (-by,by):
        fieldwood(m,(0,y,z-t*1.92),(ax*2,r*1.25,t*1.85),w)
        for x in (-ax*.84,ax*.84):stud(m,(x,y+(.68*r if y>0 else -.68*r),z-2*t),r*.3)
    m.box(w,(0,0,z-.86*t),(a*1.98,b*1.98,.46*t))
    count=4+variant
    for i in range(count):
        fieldwood(m,(-a+(2*i+1)*a/count,0,z-.38*t),(1.98*a/count,b*2,t*.76),RED if chair and rich else OAK if variant==1 else w)
    for side in (-1,1):
        fieldwood(m,(side*.98*a,0,z-.83*t),(.05*a,b*2,.2*t),BRASS if rich else OAK)
    if chair:
        for x in (-ax,ax):
            line(m,w,(x,by,z-.2*t),(x,by,h-r),r*.84)
            stud(m,(x,by,h-r),r,axis=2)
            line(m,w,(x,-by,z*.34),(x,by,z*.34),.43*r)
        for level in (.66,.88,.95):
            fieldwood(m,(0,by,h*level),(2*ax,r*1.15,1.86*r),w)
        if rich:
            m.box(RED,(0,by,h*.787),(1.75*ax,r,.22*h))
            for x in (-.72*ax,0,.72*ax):stud(m,(x,by-r*.63,h*.79),.21*r)
        else:
            for i in range(3+variant):
                x=ax*(2*(i+1)/(4+variant)-1)
                line(m,OAK,(x,by,h*.66),(x,by,h*.89),.44*r)
    elif b>40:
        fieldwood(m,(0,0,z*.26),(r*1.6,by*2,r*1.7),w)
        for y in (-by,by):fieldwood(m,(0,y,z*.26),(ax*2,r,r*1.4),w)


def basin(m,a,b,h,kind,variant):
    bright=[BRASS,STEEL,BRASS][variant]
    if kind=='bathtub':
        for x in (-a*.69,a*.69):
            for y in (-b*.65,b*.65):
                turn(m,bright,(x,y,0),[(0,1.8),(1.1,2.1),(3,1.1),(5.5,1.7)],10)
        turn(m,IVORY,(0,0,0),[(4,.01,.01),(4,a*.64,b*.68),(6,a*.78,b*.77),(h-2,a*.98,b*.97),
             (h-.6,a,b),(h,a*.96,.91*b),(h-1.4,a*.92,.86*b),(8,a*.70,.63*b),(6,.01,.01)],32)
        turn(m,bright,(0,0,0),[(h-3,a*.974,b*.97),(h-2.2,a*.992,b*.985)],32)
        stud(m,(-a*.55,0,6.45),1.2,IRON,2)
        x=-.9*a;y=0;top=h
    elif kind=='sink':
        turn(m,IVORY,(0,0,0),[(0,6),(2,6),(4,4.4),(7,3),(h-11,2.7),(h-8,4.5)],16)
        turn(m,IVORY,(0,0,0),[(h-9,3,3),(h-7,.75*a,.71*b),(h-4,a,b),(h-3,a*.83,b*.8),
            (h-6,a*.61,b*.52),(h-7,.01,.01)],24)
        turn(m,bright,(0,0,0),[(h-4.9,.96*a,b*.97),(h-4.3,a,b)],24)
        stud(m,(0,0,h-6.98),.91,IRON,2)
        x=0;y=.77*b;top=h-4
    else:
        # High cistern, pull chain, wooden seat and flared ceramic foot.
        m.box(IVORY,(0,b*.76,h-6),(1.88*a,b*.43,11))
        for z in (h-.6,h-11):m.box(WALNUT,(0,b*.76,z),(a*2,b*.48,1.1))
        line(m,bright,(0,.72*b,14),(0,.72*b,h-10),.85)
        line(m,bright,(a*.76,b*.52,h-6),(a*.76,b*.52,h*.53),.115)
        stud(m,(a*.76,b*.52,h*.53),.9,WALNUT,2)
        turn(m,IVORY,(0,-1,0),[(0,5,6),(1,5,6),(3,3,4),(7,3.6,4),(11,a*.86,b*.79),
              (14,a*.98,b*.82),(14,a*.70,b*.61),(10,a*.5,b*.48),(8,.1,.1)],24)
        turn(m,WALNUT,(0,-1,0),[(14,a,b*.84),(15.6,a,b*.84),(16,a*.69,b*.58),(14,a*.69,b*.58)],24)
        return
    for side in (-1,1):
        fx,fy=(x,y+3*side) if kind=='bathtub' else (x+4*side,y)
        line(m,bright,(fx,fy,top-3),(fx,fy,top+1.5),.52)
        line(m,bright,(fx-1.3,fy,top+1.5),(fx+1.3,fy,top+1.5),.35)
    end=(x+4,y,top+3) if x else (x,y-4,top+3)
    line(m,bright,(x,y,top-3),(x,y,top+3),.66)
    line(m,bright,(x,y,top+3),end,.65)
    line(m,bright,end,(end[0],end[1],top+1.64),.64)


def mannequin(m):
    turn(m,WALNUT,(0,0,0),[(0,18.5),(.9,18.5),(1.9,17.2),(3,15.8),(3,.01)],32)
    turn(m,IRON,(0,0,0),[(.4,18.6),(1.25,18.6)],32)
    line(m,OAK,(0,0,1),(0,0,60),2.3)
    line(m,OAK,(-18,0,48),(18,0,48),1.71)
    for x in (-16,16):
        for z in (46,47,48,49,50):
            turn(m,STRAW,(x,0,z),[(-.6,2.3),(.6,2.35)],9)
    turn(m,LINEN,(0,0,0),[(24,3),(26,7),(30,8),(44,11),(50,12),(53,9),(54,3)],20)
    for z,r in [(28,8),(30,8.3),(50,12.2),(51,11.4)]:
        turn(m,WALNUT,(0,0,0),[(z,r),(z+.9,r)],20)
    for y in (-1,1):
        for r,mat in [(7,RED),(5.35,LINEN),(3.65,RED),(2,LINEN),(1,RED)]:
            turn(m,mat,(0,y*(11.36-r*.14),40),[(-.32,.01),(-.29,r),(.29,r),(.32,.01)],24,1)
    turn(m,LINEN,(0,0,0),[(54,2.3),(56,4.7),(60,6.3),(65,6.1),(68,4.8),(69,2.2),(69.1,.01)],20)
    for z in (54,55,66):turn(m,OAK,(0,0,0),[(z,3 if z<60 else 5.9),(z+.6,3 if z<60 else 5.86)],18)
    for j in range(20):
        u=j*tau/20
        line(m,STRAW,(cos(u),sin(u),67),(3*cos(u),3*sin(u),69+.9*sin(4*u)),.25)


def barricade(m):
    for i in range(11):
        x=i*8.6-43;h=43+4*sin(i*1.94)
        fieldwood(m,(x,0,h*.5),(8.15,3.2,h),OAK if i%3 else WALNUT)
        m.prism(8,[complex(x+u,v) for u,v in ((-4,-1.5),(4,-1.5),(4,1.5),(-4,1.5))],h-.4,h+.5)
        for d in (-1,1):
            m.face(OAK,[(x-4,d*1.5,h),(x,d*.2,48),(x+4,d*1.5,h)])
    for d in (-1,1):
        for z in (10,33):
            fieldwood(m,(0,d*2.35,z),(96,1.8,4.2),WALNUT)
            for j in range(11):stud(m,(j*8.6-43,3.35*d,z),.65,IRON)
        for x in (-36,36):
            fieldwood(m,(x,0,1.6),(5,27,3.2),WALNUT)
            line(m,OAK,(x,13*d,2.3),(x,3*d,24),2.2)
        line(m,IRON,(-42,4*d,9),(42,4*d,33),1.08)
