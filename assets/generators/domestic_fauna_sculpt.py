"""Original silhouettes and articulated mouths for the domestic animal catalogue."""
from math import cos, sin, tau, pi, radians, sqrt

from animal_eye_socket import carve
from native_wildlife_mouth import shell, tooth, pitch

# Measurements in model units before the final species scale: torso half-length,
# width, hip height, chest depth, skull centre, skull radii, muzzle length and width.
PROFILE = {
    "DogCriollo":   (.72, 16, 6.1, 17.0, 7.1, (18,26), (5.3,4.6,5.0), 7.5, 2.6),
    "DogGreyhound": (.79, 19, 4.6, 21.0, 8.4, (22,30), (5.4,3.5,3.8), 8.6, 1.9),
    "DogMastiff":   (.83, 17, 8.1, 16.6, 8.7, (20,26), (6.6,5.8,5.9), 5.2, 3.7),
    "CatShorthair": (.46, 13, 4.3, 13.4, 4.9, (12.2,20.7), (4.25,4.65,4.15), 1.85, 1.55),
    "CatAngora":    (.48, 13, 4.9, 13.5, 5.6, (12.3,20.8), (4.3,4.6,4.15), 1.85, 1.60),
    "Ewe":          (.95, 17, 8.4, 19.5, 8.2, (20,27), (5.9,4.25,5.6), 6.1, 2.7),
    "Ram":          (1.04,18, 9.0, 20.2, 8.9, (20.5,27.8), (6.45,4.9,6.1), 6.3, 3.05),
    "Cow":          (1.42,20, 8.3, 24, 8.6, (22,31), (7.0,4.5,6.7), 7.0, 3.0),
    "Pig":          (.80, 17, 8.7, 13, 8.2, (18,15.5), (7.1,5.7,6.0), 6.0, 3.3),
}
BIRDS={"PigeonRock":.68,"PigeonCropper":.72,"PigeonFantail":.67}


def spindle(mesh, rows, color, part="body", sides=12):
    """Build closed rings normal to a space curve, including a Y-directed tip."""
    rings=[]
    for i,(x,y,z,width,height) in enumerate(rows):
        a=rows[max(0,i-1)];b=rows[min(i+1,len(rows)-1)]
        dx,dy,dz=[b[j]-a[j] for j in range(3)]
        length=sqrt(dx*dx+dy*dy+dz*dz)
        dx,dy,dz=dx/length,dy/length,dz/length
        horizontal=sqrt(dx*dx+dy*dy)
        u=(-dy/horizontal,dx/horizontal,0) if horizontal>1e-6 else (0,1,0)
        v=(dy*u[2]-dz*u[1],dz*u[0]-dx*u[2],dx*u[1]-dy*u[0])
        ring=[]
        for k in range(sides):
            t=tau*k/sides
            ring.append(mesh.vertex(tuple(p+width*cos(t)*u[j]+height*sin(t)*v[j]
                for j,p in enumerate((x,y,z))),(i/len(rows),k/sides),part))
        rings.append(ring)
    for left,right in zip(rings,rings[1:]):
        for k in range(sides):
            n=(k+1)%sides
            mesh.quad((left[k],left[n],right[n],right[k]),str(color))
    for i,reverse in ((0,True),(-1,False)):
        centre=mesh.vertex(rows[i][:3],(.44,.51),part)
        for k in range(sides):
            a,b=rings[i][k],rings[i][(k+1)%sides]
            mesh.faces.append((str(color),(centre,b,a) if reverse else (centre,a,b)))


def oval(mesh,p,r,mat=0,part="body",detail=12):
    mesh.ellipsoid(p,r,part,str(mat),6,detail)


def body(mesh,kind,half,width,hip,depth):
    # Each dorsal and ventral landmark follows the rump, abdominal tuck,
    # ribs, sternum and the neck insertion. Coat markings belong to the hide.
    sighthound=kind=="DogGreyhound"
    ovine=kind in ("Ewe","Ram")
    group=kind[:3]
    rows=[(-1,.15,.42,.07),(-.93,.63,.73,.61),(-.72,.93,.98,.87),
          (-.44,.89,1,.77),(-.13,.79 if sighthound else .95,.97,.31 if sighthound else .92),
          (.18,.88,1,1.05),(.43,1.0,1,1.14),(.68,.91,1.06,1.01),(.88,.69,1.12,.72),(1,.35,.79,.26)]
    if kind=="Cow":
        # Extra stations let the overo patches follow the curved flank.
        rows=[p for a,b in zip(rows,rows[1:]) for p in (a,tuple((u+v)/2 for u,v in zip(a,b)))]+[rows[-1]]
    rings=[]
    for idx,(xf,w,top,low) in enumerate(rows):
        ring=[]
        for k in range(20):
            theta=tau*k/20
            variation=(.058*cos(10*theta+idx*1.6) if ovine else 0)
            z=hip+depth*(top if sin(theta)>0 else low)*sin(theta)*(1+variation)
            ring.append((xf*half,width*w*cos(theta)*(1+variation),z))
        rings.append(ring)
    def paint(i,k):
        level=sin(tau*(k+.5)/20)
        if kind=='Cow':
            u=rows[i][0]
            wave=.095*sin(9*u+3*level)+.066*cos(5*level+k*.24)
            if ((u+.63)/.32)**2+((level-.27)/.82)**2<1+wave*2 or ((u-.21-wave)/.33)**2+((level-.51)/.83)**2<1:
                return 2
        if kind in ('CatShorthair','DogGreyhound') and i in (2,4,6,8) and level>-.1:return 2
        if group=='Dog' and i in (2,3,4) and level>.5:return 2
        if ovine and level>.50:return 1
        if level<-.59:return 1
        return 0
    for i in range(len(rings)-1):
        for k in range(20):
            n=(k+1)%20
            pts=(rings[i][k],rings[i][n],rings[i+1][n],rings[i+1][k])
            verts=tuple(mesh.vertex(p,uv,"body") for p,uv in zip(pts,((0,0),(0,.75),(.75,.75),(.75,0))))
            mesh.quad(verts,str(paint(i,k)))
    for ring,reverse in ((rings[0],True),(rings[-1],False)):
        centre=(ring[0][0],0,sum(p[2] for p in ring)/len(ring))
        for k in range(20):
            pts=(centre,ring[k],ring[(k+1)%20])
            if reverse:pts=pts[::-1]
            mesh.faces.append(("0",tuple(mesh.vertex(p,(.38,.47),"body") for p in pts)))


def ear(mesh,side,x,y,z,length,width,drop=False,wide=False):
    """A lenticular flap, two distinct pinna surfaces with an attached base."""
    s=side
    if drop:
        reach=width*(2.25 if wide else 1.10)
        tip=(x-width*.75,s*(y+reach),z-length*(.28 if wide else 1))
        outline=[(x+width*.6,s*y,z),(x+width,s*(y+reach*.52),z+.20*length),
                 (x+.5*width,s*(y+reach),z-.27*length),tip,
                 (x-width,s*(y+reach*.78),z-.38*length),(x-width*.9,s*y,z)]
    else:
        outline=[(x+width,s*y,z),(x+width*.52,s*(y+.55),z+length*.52),
                 (x-width*.25,s*(y+1.0),z+length),(x-width*.65,s*(y+.8),z+length*.6),
                 (x-width,s*y,z)]
    mid=(sum(p[0] for p in outline)/len(outline),sum(p[1] for p in outline)/len(outline),sum(p[2] for p in outline)/len(outline))
    for yoff,color in ((.62,2 if drop else 0),(-.36,5)):
        center=mesh.vertex((mid[0],mid[1]+s*yoff,mid[2]),(.45,.48),"head")
        verts=[mesh.vertex(p,(.32,.7),"head") for p in outline]
        for i,v in enumerate(verts):
            tri=(center,v,verts[(i+1)%len(verts)])
            mesh.faces.append((str(color),tri if (side>0)==(yoff>0) else tri[::-1]))


def limb(mesh,joints,side,x,y,z,rear,wide,hoof,pig=False):
    key="leg"+str(len(joints));s=side
    kx=x+(2.8 if rear else -1.2);kz=z*(.53 if rear else .54)
    hx=x-(1.6 if rear else .5);hz=z*.26
    if pig:
        kx=x+(.74 if rear else -.48)
        hx=x+(.12 if rear else -.30)
    joints[key]=((x,s*y,z),(kx,s*y,kz),1 if (not rear)==(s>0) else -1)
    spindle(mesh,[(x,s*y,z,wide*1.14,wide*1.45),(x+(1.0 if rear else -.4),s*y,z*.78,wide*1.2,wide*1.3),
                  (kx,s*y,kz,wide*.62,wide*.66)],0,key)
    spindle(mesh,[(kx,s*y,kz,wide*.66,wide*.67),(hx,s*y,hz,wide*.46,wide*.49),
                  (hx+.7,s*y,wide*.68,wide*.39,wide*.44)],0 if hoof else 2,key+"L")
    if hoof:
        for toe in (-1,1):
            # Two side-by-side hard toes taper back into the pastern.
            centre=s*y+toe*wide*.23
            profile=[(-.22,.14),(-.21,.66),(.06,.94),(.40,.84),(.84,.38),(.88,.14)]
            halves=[]
            for cross in (-1,1):
                halves.append([mesh.vertex((hx+.7+dx*wide,centre+cross*wide*.21,dz*wide),
                              (.3,.55),key+"L") for dx,dz in profile])
            for a in range(len(profile)):
                b=(a+1)%len(profile)
                mesh.quad((halves[0][a],halves[0][b],halves[1][b],halves[1][a]),"2")
            for j,half in enumerate(halves):
                for a in range(1,len(half)-1):
                    f=(half[0],half[a],half[a+1]);mesh.faces.append(("2",f if j else f[::-1]))
    else:
        oval(mesh,(hx+1.10,s*y,wide*.47),(wide*.95,wide*.7,wide*.48),0,key+"L",10)
        for toe in (-1,0,1):
            oval(mesh,(hx+wide*1.04,s*y+toe*wide*.30,wide*.34),(wide*.45,wide*.28,wide*.28),0,key+"L",7)


def mammal(mesh,joints,kind):
    factor,L,W,Z,D,(hx,hz),(sx,sy,sz),muzzle,mw=PROFILE[kind]
    cat=kind.startswith("Cat");dog=kind.startswith("Dog");hoof=not (cat or dog)
    sheep=kind in ("Ewe","Ram")
    body(mesh,kind,L,W,Z,D)
    spindle(mesh,[(L*.57,0,Z+D*.3,W*.85,D*.83),(L*.9,0,(Z+hz)*.5,W*.67,D*.67),
                  (hx-1.7,0,hz-1,sy*.78,sz*.9)],0,"head")
    oval(mesh,(hx,0,hz),(sx,sy,sz),0,"head",16)
    if cat:
        for s in (-1,1):
            oval(mesh,(hx+sx*.53,s*sy*.49,hz-sz*.16),(sx*.53,sy*.49,sz*.43),1,"head")
    if sheep:
        # Overlapping locks follow the ribcage, brisket and lower flank.
        for s in (-1,1):
            for row in range(2):
                for n in range(9):
                    u=(n-4)*.195+.045*row
                    width=W*(.86-.33*abs(u))
                    height=Z+D*(.31-row*.65+.14*sin(n*1.7+row))
                    oval(mesh,(L*u,s*width,height),(3.2+.45*sin(n),1.35,2.65+.5*cos(n*1.5)),
                         1 if (n+row)%4==0 else 0,"body",8)
            for n in range(3):
                oval(mesh,(L*.9,s*W*(.29+n*.18),Z+D*(.55-n*.27)),(2.65,1.65,2.7),1,"body",8)
    # Snout starts beneath the cheekbone. Only the noseward length opens;
    # the mandibular condyle stays under the eye.
    hinge=(hx+sx*.32,hz-sz*.29);x0,z0=hinge
    reach=hx+sx*.72+muzzle
    upper=[(x0,z0,mw*.93,sz*.59),(hx+sx*.75,z0-.2,mw,sz*.55),
           (reach-muzzle*.31,z0-.39,mw*(1 if kind=="Pig" else .8),sz*.39),
           (reach,z0-.46,mw*(.94 if kind=="Pig" else .65),sz*.25)]
    lower=[(x,lip-.08,w*.94,sz*(.38 if i<2 else .19)) for i,(x,lip,w,d) in enumerate(upper)]
    shell(mesh,upper,True,0 if not sheep else 2);shell(mesh,lower,False,1)
    oval(mesh,(reach-muzzle*.35,0,z0-.23),(muzzle*.57,mw*.67,.27),7,"jaw")
    if not hoof:
        for s in (-1,1):tooth(mesh,reach-muzzle*.27,s*mw*.67,z0-.32,.23,-.80 if dog else -.50,"head")
    if kind=="Pig":
        oval(mesh,(reach+.08,0,z0+.30),(.8,mw,1.5),5,"head")
        for s in (-1,1):oval(mesh,(reach+.78,s*mw*.39,z0+.50),(.30,.47,.59),3,"head",8)
    elif cat or dog or kind=="Cow":
        oval(mesh,(reach-.12,0,z0+.48),(.74,mw*.72,.83 if not cat else .55),3 if kind!="Cow" else 5,"head",10)
        if kind=="Cow":
            for s in (-1,1):oval(mesh,(reach+.44,s*mw*.43,z0+.7),(.26,.45,.43),3,"head",8)
    for side in (-1,1):
        carve(mesh,"head",side,(hx+sx*.44,hz+sz*.24),(sx*(.21 if cat else .165),sz*(.17 if cat else .125)),sy*.07,0,3,4,3,elongated=hoof and kind!="Pig")
        if kind=="Ram":
            pts=[]
            for i in range(18):
                t=i/17;a=t*1.53*tau+.38
                rr=4.15*(1-.72*t);w=1.6*(1-.89*t)
                pts.append((hx-3+rr*cos(a),side*(sy*.69+2.8*t),hz+2.6+rr*sin(a),w,w*.92))
            spindle(mesh,pts,4,"head")
        if kind=="Cow":
            spindle(mesh,[(hx-1.8,side*(sy-.9),hz+sz*.7,1.1,1.3),(hx-2.7,side*(sy+2.1),hz+sz*.92,.92,.76),
                         (hx-1.6,side*(sy+4.1),hz+sz*1.22,.52,.54),(hx-.2,side*(sy+4.7),hz+sz*1.4,.10,.14)],4,"head")
        ear(mesh,side,hx-sx*(.26 if cat else .40),sy*(.89 if cat else .84),hz+sz*(.75 if cat or not hoof else .65),
            sz*(1.20 if kind=="DogCriollo" else .93 if cat else .88),sx*.53,
            drop=kind in ("DogMastiff","DogGreyhound","Ewe","Ram","Cow"),wide=hoof)
        for rear in (False,True):
            limb(mesh,joints,side,(-.70 if rear else .66)*L,W*.69,Z,rear,
                 W*(.43 if kind=="DogMastiff" else .28 if kind=="Pig" else .30 if cat else .36),hoof,kind=="Pig")
    if kind=="Cow":
        oval(mesh,(-L*.38,0,Z-D*.88),(4.5,3.3,2.4),5)
        for x in (-1,1):
            for y in (-1,1):oval(mesh,(-L*.38+x*1.8,y*1.35,Z-D*.98-1.8),(.48,.45,1.05),5)
    if kind=="CatAngora":
        for s in (-1,1):
            for n in range(4):
                spindle(mesh,[(hx-3,s*(sy*.65),hz+.6-n*.8,1.6,1.6),
                             (hx-6-n*.36,s*(sy+.48),hz-.6-n*.9,.18,.20)],1,"head",8)
    if kind=="Pig":
        pts=[]
        for i in range(20):
            t=i/19;a=t*tau*1.35
            pts.append((-L-.9-2.7*t,2.2*sin(a),Z+D*.51+2.0*(1-cos(a)),.85-.66*t,.78-.58*t))
    elif kind in ("Cow","Ewe","Ram"):
        pts=[(-L*.82,0,Z+D*.73,W*.23,W*.26),(-L*1.01,.3,Z+D*.52,W*.19,W*.23),
             (-L*1.05,1,Z*.86,W*.13,W*.16),(-L*1.06,1.55,Z*(.22 if kind=="Cow" else .68),W*.08,W*.09)]
    else:
        cat_tail=cat;plume=kind=="CatAngora"
        pts=[(-L*.83,0,Z+D*.59,W*.31,W*.30),(-L*1.16,.4,Z+D*.28,W*(.55 if plume else .27),W*(.46 if plume else .27)),
             (-L*1.49,1.25,Z+(D*.48 if cat_tail else -D*.69),W*(.53 if plume else .20),W*(.5 if plume else .22)),
             (-L*1.67,2.3,Z+(D*1.42 if cat_tail else -D*.93),W*(.39 if plume else .12),W*(.36 if plume else .15)),
             (-L*1.60,2.7,Z+(D*1.76 if cat_tail else -D*.80),W*.07,W*.08)]
    spindle(mesh,pts,0 if kind!="Cow" else 2,"tail")
    if kind=="Cow":oval(mesh,pts[-1][:3],(1.0,1.0,2.3),2,"tail")
    return factor


def pigeon(mesh,joints,kind):
    fan=kind=="PigeonFantail";crop=kind=="PigeonCropper"
    oval(mesh,(-1.2,0,7.1),(6.6,3.6,3.5),0)
    oval(mesh,(2.3,0,8.1),(3.5,3.40,3.5 if not crop else 5.1),1 if crop else 0)
    oval(mesh,(3.5,0,10.7),(2.5,2.65,3.7 if crop else 2.65),2)
    hz=13.8 if crop else 12.9;hx=4.4
    oval(mesh,(hx,0,hz),(2.6,2.15,2.33),0,"head",16)
    top=[(5.0,hz-.60,1.27,1.32),(6.4,hz-.56,1.05,1.04),(7.55,hz-.62,.72,.54),(8.75,hz-.85,.10,.12)]
    shell(mesh,top,True,3);shell(mesh,[(x,z-.045,w*.92,d*.53) for x,z,w,d in top],False,3)
    oval(mesh,(6.27,0,hz+.28),(1.03,.74,.54),1,"head")
    oval(mesh,(6.80,0,hz-.63),(1.04,.56,.12),7,"jaw")
    for s in (-1,1):
        carve(mesh,"head",s,(5.0,hz+.47),(.64,.55),.155,0,3,4,3)
        oval(mesh,(-1.9,s*2.65,7.6),(5.95,1.35,2.6),0,"wing"+str(s))
        for k in range(6):
            spindle(mesh,[(.94-k*.48,s*(3.3-k*.04),8.5-k*.26,1.0,.42),
                         (-3.8-k*.63,s*(3.35-k*.08),7.1-k*.21,.94,.37),
                         (-6.4-k*.5,s*(3.12-k*.12),5.95-k*.19,.15,.14)],
                    2 if k in (1,2,4) else 0,"wing"+str(s),8)
        key="leg"+str(len(joints));x=-.45;y=s*1.35
        joints[key]=((x,y,5.7),(x-.4,y,2.6),s)
        spindle(mesh,[(x,y,5.7,.71,.80),(x-.4,y,2.6,.40,.45)],0,key,8)
        spindle(mesh,[(x-.4,y,2.6,.40,.42),(x+.12,y,.59,.31,.33)],5,key+"L",8)
        for toe in (-1,0,1):
            spindle(mesh,[(x+.1,y,.57,.3,.25),(x+1.1,y+toe*.68,.30,.23,.19),
                         (x+2.0-abs(toe)*.38,y+toe*1.15,.22,.10,.09)],5,key+"L",7)
        spindle(mesh,[(x+.1,y,.56,.26,.27),(x-1.25,y,.29,.10,.09)],5,key+"L",7)
    for k in range(-5,6):
        side=k/5;xx=(-5.2 if fan else -5.9);zz=8.2 if fan else 6.9
        tip=(xx-(3.3+1.5*(1-abs(side)) if fan else 5.4),side*(7 if fan else 3.0),
             zz+(6.6+2.1*(1-abs(side)) if fan else -2.85))
        spindle(mesh,[(xx,side*1.45,zz,1.15,.40),
                     ((xx+tip[0])*.5,side*(3.8 if fan else 2.35),(zz+tip[2])*.5,1.23,.42),
                     (tip[0],tip[1],tip[2],.34,.21)],1 if fan else 2,"tail",8)
    return BIRDS[kind]


def sculpt(kind,mesh,joints):
    scale=pigeon(mesh,joints,kind) if kind in BIRDS else mammal(mesh,joints,kind)
    mesh.vertices=[tuple(scale*v for v in p) for p in mesh.vertices]
    for key,(h,k,sign) in joints.items():
        joints[key]=(tuple(scale*v for v in h),tuple(scale*v for v in k),sign)


def landmarks(kind):
    if kind in BIRDS:
        scale=BIRDS[kind];hz=13.8 if kind=="PigeonCropper" else 12.9
        return scale,(2.5,10.5),(5,hz-.60),28,(5.6,hz),(0,7.7)
    scale,L,W,Z,D,(hx,hz),(sx,sy,sz),length,mw=PROFILE[kind]
    return scale,(L*.63,Z+D*.5),(hx+sx*.32,hz-sz*.29),25 if kind.startswith(("Dog","Cat")) else 19,(hx+sx*.68,hz),(0,Z)


def pose(kind,part,x,y,z,phase,walking):
    if part=="jaw":
        scale,_,hinge,degrees,_,_=landmarks(kind)
        x,z=pitch(x,z,hinge[0]*scale,hinge[1]*scale,-radians(degrees)*(1-cos(phase))*.5*(.72 if walking else 1))
    return x,y,z


def move(kind,part,x,y,z,phase,walking):
    scale=BIRDS[kind] if kind in BIRDS else PROFILE[kind][0]
    if part=="tail":
        attach=-5.4 if kind in BIRDS else -PROFILE[kind][1]*.84
        weight=min(1.,max(0.,(attach*scale-x)/(scale*8)))
        y+=scale*(1.8 if walking else 1.0)*weight*sin(phase)
    if part.startswith("wing"):
        side=1 if part=="wing1" else -1
        y+=side*scale*.66*(1-cos(phase))*min(1,max(0,(-x+scale)/(5*scale)))
    return x,y,z
