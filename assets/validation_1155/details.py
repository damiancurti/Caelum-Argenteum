"""Hand-built attachments for the folklore catalogue, in normalized model space."""
from sculpt import BLAZE, EMBER, Shell, carrier, pipe, np, math


def beard(s,z,front,long):
    for k in range(-9,10):
        t=k/9
        length=(26 if long else 13)*(1-.54*t*t)+1.4*math.cos(k*2)
        col=(["silver","snow","white"] if long else ["slate","smoke","slate"])[k%3]
        x=front-4.8*t*t
        s.tube(col,[(x-1.3,6*t,z+5*t*t,1.06,1.66),(x+.7,6.6*t,z-2+3*t*t,1.22,1.49),
                    (x+1.6,6*t,z-length*.46,1.12,1.8),(x+1.7,5*t+.37,z-length*.77,.86,1.36),
                    (x+1.6,4*t,z-length,.09,.25)],8)
    for sign in (-1,1):
        s.tube("snow" if long else "smoke",[(front+.9,0,z+2.23,1.04),(front+.64,2.7*sign,z+1.85,1.19),
               (front-.6,4.85*sign,z+.91,1.14),(front-1.3,6*sign,z-1.91,.25)])


def horns(s):
    for sign in (-1,1):
        def section(t):
            r=9.3-1.15*t
            return (1.8+r*math.cos(t+1.32),sign*(6.1+2.74*t-.13*t*t),89+r*math.sin(t+1.32),
                    3.63-.53*t)
        path=[section(t) for t in np.linspace(0,6.37,34)]
        path.append((4.1,sign*18.2,92.2,.1))
        s.tube("horn",path,16)
        for t in np.linspace(.14,5.81,19):
            s.tube("wheat",[(*section(a)[:3],section(a)[3]+.165) for a in (t-.035,t+.035)],12)


def hat(s):
    for i,(mat,r1,r2,z) in enumerate([("wheat",20.8,18.4,95),("reed",20.1,17.8,95.55)]):
        s.tube(mat,[(0,0,z-.45,r1*.46,r2*.46),(0,0,z,r1,r2),(0,0,z+.35,r1,r2)],36)
    s.tube("reed",[(0,0,95,11,10),(0,0,97,10.6,10),(0,0,102,9.2,8.5),(-1,0,104,8.4,7.8)],32)
    s.tube("strap",[(0,0,96,11.2,10.6),(0,0,98,10.56,10.1)],32)
    s.tube("pine",[(3,-10.4,97,.7),(1,-11.55,101,1.5),(-4,-11.04,105,.1)])


def broom(s):
    s.tube("walnut",[(-42,0,45,1.76),(-21,0,45,1.54),(5,0,46,1.46),
                     (23,0,49,1.57),(40,0,56,1.26),(44,0,59,1.56)],14)
    s.tube("reed",[(-69,0,50,5.21,4.25),(-60,0,47,8,6),(-48,0,45,6,5),(-36,0,45,2.45)],16)
    for i in range(42):
        a=i*2.399963
        c,d=math.cos(a),math.sin(a)
        s.tube(["wheat","reed","horn"][i%3],[(-34,c*2,45+d*2,.55),(-43,c*4.9,45+d*4,1),
               (-54,c*7.59,47+d*6,1.27),(-64,c*8.44,49+d*6.7,1.2),
               (-69-i%7,9*c,52+8*d,.28)],6)
    for x,r in [(-44,6.38),(-41,5.81),(-36,4.17)]:
        s.tube("strap",[(x-1.1,0,45,r,r*.9),(x+.44,0,45,r-.16,r*.88)],16)
    for j in range(6):
        x=19+j*.71
        s.tube("copper" if j in (0,5) else "strap",[(x,0,49+(x-23)*.17,1.79),(x+.66,0,49+(x-22)*.17,1.74)])


def teeth(s):
    s.oval("gum",[22,0,36],[4.4,16.5,9.55],26)
    s.oval("ink",[23,0,36.65],[4.4,15.74,8.69],26)
    for j in range(-5,6):
        y=j*2.61
        x=27.65-.035*y*y
        top=43.4-.023*y*y
        fang=abs(j)==3
        s.tube("ivory",[(x-.75,y,top,1.35,1.7),(x,y,top-2.8,1.3,1.64),
                        (x+.21,y,top-(8.88 if fang else 5.6),.18 if fang else .97,1.04)],10)
        low=29.65+.02*y*y
        s.tube("white",[(x-.8,y,low,1.15,1.22),(x+.35,y,low+2.36,1.26,1.41),
                        (x+.41,y,low+4.46+.44*math.sin(j),.68,1.18)],9)


def chains(s):
    for sign in (-1,1):
        def link(t):
            return np.array([22-49*t,sign*(7.91+4.7*math.sin(math.pi*t)),69-16*t-18*math.sin(t*math.pi)])
        for i,t in enumerate(np.linspace(0,1,19)):
            direction=link(t+.01)-link(t-.01)
            a=direction/np.linalg.norm(direction)
            side=np.cross(a,[0,1,0])
            v=.94*side+.35*np.array([0,1,0]) if i%2 else .36*side+.93*np.array([0,1,0])
            s.loop("iron",link(t),a*2.85,v*1.61,.57,12)
        for j in range(6):
            s.loop("iron",[-27-j*.51,sign*10,51-3.05*j],[.48,0,2.31],
                   [1.56,.42,0] if j%2 else [.19,1.56,0],.52,12)
    s.loop("iron",[20,0,69],[0,8,0],[7.5,0,4],1.15,24)


def fire(s):
    for j in range(23):
        a=j*math.tau/23
        x=-2+31.2*math.cos(a)
        y=2+28*math.sin(a)
        h=9+7*math.sin(j*5)**2
        s.tube(BLAZE,[(x,y,8,2.55),(x,y,11,3.22),(x+1,y,12+h*.4,2.14),
                      (x-2.2,y+1,11+h*.82,.96),(x+.5,y,11+h,.06)],8)
    for x,y,z in [(-19,4,27),(-16,-6,34),(-11,-3,42),(-7,2,51),(-3,-1,58),
                  (-2,0,65),(0,0,72),(7,2,80),(11,-3,87),(16,3,88),(21,1,88)]:
        s.tube(BLAZE,[(x,y,z,2.45),(x-5,y,z+2,2.75),(x-8,y+1,z+8,1.61),
                      (x-11,y,z+13,.11)],9)


def second_head(s):
    # The leftward tip of the coiled tail carries a second, outward-facing snake.
    s.tube("slate",[(-88,18,16,3.8),(-94,19,19,4.88),(-98,18,29,5.1),
                    (-99,14,39,4.6),(-98,10,45,4.23),(-100,5,49,5.7)],16)
    s.tube("ivory",[(-92,14,17,1.26),(-95,12.4,26,2.17),(-96,9.4,37,2.1),(-96,4,46,1.58)])
    s.oval("slate",[-102,2,50],[10,7.91,6.44],18)
    s.oval("ink",[-111,-1,47.55],[7.9,5.41,1.96],14)
    s.oval("ivory",[-110,-.5,45.51],[8.76,5.46,1.9],16)
    s.oval("slate",[-110,-.85,50.13],[9.44,6.86,3.72],16)
    for sign in (-1,1):
        s.oval("gold",[-106,1+sign*6.65,51.55],[2.18,1.37,2.11])
        s.oval("ink",[-106.8,1+sign*7.64,51.86],[.54,.66,1.67])
        s.tube("horn",[(-105,2+5*sign,53,2.42),(-98,3+6.1*sign,56,1.94),(-94,1+sign*8,61,.08)])
        s.tube("white",[(-115,sign*3.87-1,49.2,.87),(-115,sign*3.76-1,45.81,.17)])
        s.tube("ruby",[(-116,-1,47.16,.43),(-121,-2,46,.31),(-124,2*sign-2,45,.05)],6)


def overskirt(s):
    # A pleated centre panel, using the existing green weave and gold hem.
    points=[]; faces=[]; st=[]
    n=24
    for j,(z,width,depth) in enumerate([(54,10.8,8.1),(50,12.5,9.2),(43,13.3,10.5),
                                        (32,15.6,12.1),(22,17.5,14.1),(14,18.6,15.9)]):
        for k in range(n+1):
            u=k/n
            a=(u-.5)*3.47
            wave=.67*math.cos(12*math.pi*u)*j/5
            points.append([(depth+wave)*math.cos(a),width*math.sin(a),z-3*(1-j/6)*math.cos(a)**2])
            st.append([.261+.226*u,.517+.215*j/5])
            if j and k:
                v=len(points)-1
                faces.extend(((v-n-2,v-n-1,v),(v-n-2,v,v-1)))
    s.add(points,faces,st,"models/caelum/folklore/forestguardians/materials.png")
    s.tube("gold",[(*p,.31) for p in points[-n-1:]],7)


def accessories(i,ref,frames,bank,fall):
    x,y,z=ref.T
    s=Shell()
    mask=z>84
    if i==1:
        broom(s)
        mask=(z>46)&(z<56)&(abs(y)<10)
    elif i in (10,11):
        mask=(z>75)&(z<89)&(abs(y)<8)
        beard(s,72.25 if i==10 else 82.1,9.62 if i==10 else 7.66,i==11)
        if i==11:
            horns(s)
    elif i==12:
        hat(s)
    elif i==13:
        s=pipe()
        for points,_,_,_ in s.items:
            points[:]=points*1.54
            points[:,1]-=points[:,0]*.44
            points+=np.array([7.2,-1.62,88.39])
    elif i==14:
        mask=(abs(y)<10)&(z>46)&(z<56)
        overskirt(s)
    elif i==28:
        mask=(abs(y)<23)&(x>10)
        teeth(s)
    elif i==29:
        mask=(z>42)&(z<61)&(x<17)&(x>-29)
        chains(s)
    elif i==51 and not fall:
        fire(s)
        # Each tongue of fire follows the nearest patch of scales.
        def flames(points):
            out=[]
            start=0
            for vertices,_,_,_ in s.items:
                origin=vertices[:8].mean(0)
                d=np.linalg.norm(ref-origin,axis=1)
                segment=carrier(ref,frames,d<=np.partition(d,48)[48])
                out.append(segment(points[start:start+len(vertices)]))
                start+=len(vertices)
            return np.concatenate(out,axis=1)
        s.attach(bank,flames)
        return
    elif i==56:
        mask=x<-81
        second_head(s)
    else:
        return
    s.attach(bank,carrier(ref,frames,mask))
