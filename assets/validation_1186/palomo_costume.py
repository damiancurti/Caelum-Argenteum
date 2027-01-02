"""Palomo's traveling clothes, fitted to the PAID front, side and rear rotations."""
from sculpt import V, X, Y, Z, sin, cos, pi, tau, np, tilt
from tailoring import gloves, panel


def millinery(s):
    # Keep the resident's crown height and the narrow flare above the silk band.
    s.set("head")
    s.loft("Felt", [
        (.9,0,168.07,8.8,9.7),(.9,0,168.19,13,13.2),(.8,0,168.34,15.3,14.5),
        (.8,0,168.81,15.62,14.81),(.8,0,169.16,15.36,14.65),(.8,0,169.35,11.7,11.9),
        (.65,0,169.49,9.93,10.32)], 68)
    s.ring("Binding",168.82,15.55,14.73,.22,.8)
    s.loft("Felt", [
        (.65,0,168.76,9.96,10.38),(.38,0,170.8,9.72,10.12),
        (.18,0,173.1,9.52,10),(-.1,0,177.8,9.97,10.4),(-.47,0,182,10.68,11.04),
        (-.5,0,182.82,10.48,10.95),(-.5,0,183,9.99,10.48),(-.5,0,182.93,.01,.01)], 64)
    s.ring("Binding",182.71,10.47,10.93,.2,-.5)
    s.loft("Ribbon",[(.6,0,169.36,10.07,10.59),(.24,0,172.61,9.87,10.34)],64)
    s.ring("Binding",172.6,9.88,10.33,.19,.24)
    for a in (-1,1):
        s.oval("Ribbon",(.15+1.77*a,10.41,170.93),(2.1,.59,1.27),tilt(y=a*8))
    s.oval("Binding",(.1,10.7,171),(.85,.52,1.36))


def facing(s, material, rows, seam=None):
    # Front ribbons follow the lapel and shoulder, including the free edge.
    points = []
    for x,y,z,w in rows:
        points.append([(x+.2*(1-q*q), y+q*w, z) for q in np.linspace(-1,1,7)])
    s.grid(material, points, False)
    if seam:
        for edge in (0,-1):
            s.path(seam, [row[edge] for row in points], .115, 7)


def waistcoat(s):
    s.set("spine")
    s.loft("Waistcoat", [(0,0,90,13.2,18.5),(0,0,96,13.17,17.86),
                         (0,0,103,12.96,17.12),(0,0,112,13.37,18.82),(0,0,120,14.2,19.04)], 48)
    for a in [-1,1]:
        facing(s,"Waistcoat",[(12.9,5.46*a,86,.1),(13.8,5.46*a,90,4.1),
                               (13.56,5.14*a,94,5.2),(12.57,4.55*a,101,4.8)])
        s.path("Binding",[(13.06,5.46*a,86),(14.1,.21*a,92),(13.6,.17*a,102),(13.92,.22*a,113)],.18)
        s.path("Bottle",[(13.17,3.03*a,101),(12.48,8.33*a,102.1)],.56)
    for z in (94,100,106,112):
        s.oval("Button",(13.62,.49,z),(.58,.94,.94))
    s.set("chest")
    s.loft("Waistcoat",[(0,0,110,13.36,18.7),(0,0,121,14.24,19.26),
                         (0,0,130,14.21,20.14),(0,0,137,12.1,18.6),(0,0,141,8.5,13)],48)
    facing(s,"Shirt",[(14.55,0,113,.18),(14.86,0,120,4.82),(14.69,0,129,8.7),
                       (13.16,0,135,11.86),(10.48,0,141,10)])
    for a in [-1,1]:
        s.path("Bottle",[(14.86,0,113),(15.05,4.94*a,120),(14.73,8.74*a,129),
                         (13.29,11.31*a,135)],.52,10,12)
        facing(s,"Shirt",[(14.58,5.39*a,128,.18),(14.74,5.95*a,134,4.1),(12.57,6.74*a,140,3.8)])
    s.oval("Cravat",(14.85,0,135.52),(2.5,3.97,3.04))
    for a in [-1,1]:
        s.oval("Cravat",(13.76,5.23*a,136.85),(1.57,4.05,2.32),tilt(x=16*a))
    s.path("Cravat",[(15.71,0,135),(16.09,0,131),(15.88,.3,125),(15.36,.08,120)],
           [2.01,2.78,2.42,.13],14,13,.32,Y)


def frock(s):
    # Two independent tails split at centre back, moving with their thighs.
    for a,side in ((-1,"R"),(1,"L")):
        s.set("thigh."+side)
        rows = []
        for z,depth,width,start in [(39.4,20.43,32.5,.91),(40.2,20.29,32.4,.91),
                                    (54,18.66,30.21,.81),(68,17.48,27.4,.7),
                                    (82,16.86,25.71,.6),(90,16.04,23.9,.55),
                                    (97,14.41,20.6,.51),(102,13.83,19.07,.5)]:
            arc=np.linspace(start,pi-.012-max(0,81-z)*.00152,52)
            fold=(1.18-.011*(z-39))*(.61*np.sin(12*arc+z*.018)+.41*np.sin(7*arc))
            rows.append(np.stack(((depth+fold)*np.cos(arc)-.102*(100-z)+max(0,1-abs(z-81)/24)*np.maximum(0,np.cos(arc))*3.25,
                                  a*(width+fold)*np.sin(arc),
                                  z+np.maximum(0,56-z)*.1*np.cos(arc)+fold*.63),1))
        s.grid("Frock",rows,False,a<0)
        for k in (0,-1):
            s.path("Binding",[row[k] for row in rows],.38)
        s.path("Seam",rows[0],.36)
        s.path("Binding",[r[28] for r in rows],.23)
    s.set("spine")
    rows=[(93,15.45,21.8),(99,14.81,20.13),(105,14.27,19.2),(114,14.97,20.4),(119,15.17,21.39)]
    opening=V([.65,.56,.53,.52,.52])
    cloth=panel(s,"Frock",rows,opening,tau-opening)
    for k in (0,-1):
        s.path("Binding",cloth[:,k],.44)
    # Back half belt, stitched tabs and two brass buttons.
    panel(s,"Binding",[(96,15.74,21.52),(100,15.08,20.57)],[2.26]*2,[4.02]*2,0)
    for a in (-1,1):
        s.oval("Button",(-13.07,11.87*a,98.12),(.88,1.04,1.03))
    s.set("chest")
    rows=[(110,14.84,20.32),(119,15.21,21.32),(128,15.22,22.2),
          (134,14.83,23.83),(138,13.6,23.19),(141,12.7,18.2),(143,12.54,13.8)]
    opening=V([.52,.51,.55,.59,.66,.56,.38])
    cloth=panel(s,"Frock",rows,opening,tau-opening)
    for k in (0,-1):
        s.path("Binding",cloth[:,k],.39)
    for a in (-1,1):
        facing(s,"Lapel",[(13.33,10.2*a,108,.14),(14.29,11.37*a,119,1.94),
                           (13.43,13.56*a,129,3.36),(12.08,14.4*a,134,4.39)],"Seam")
        facing(s,"Lapel",[(14.25,11.07*a,130,.15),(12.13,13.27*a,136,4.49),
                           (9.53,11.48*a,141,3.28),(7.9,10.76*a,144,1.41)],"Seam")
        for z in (104,113,122):
            s.oval("Button",(13.19,11.62*a,z),(.5,.7,.72))
    # The left breast carries the silver rosette in the original PAID rotations.
    p=V((15.26,13.56,132.21))
    s.oval("Silver",p,(1.26,5.18,5.18),n=32)
    s.oval("Pewter",p+X*1.04,(.62,4.22,4.22),n=32)
    s.oval("Silver",p+X*1.43,(.55,3.27,3.27),n=32)
    for r in (2.24,4.61):
        s.path("Pewter" if r<4 else "Silver",
               [p+X*(2 if r<4 else 1)+V((0,r*cos(t),r*sin(t))) for t in np.linspace(0,tau,41)],.19)
    s.oval("Pewter",p+2*X,(.33,1.21,1.21))

def sleeves_and_breeches(s):
    for a,side in ((-1,"R"),(1,"L")):
        s.set("upper_arm."+side)
        s.loft("Frock",[(0,26.7*a,108.5,7,6.9),(.3,26.5*a,112.6,8,7.3),
                        (0,25.1*a,121,7.81,7.6),(0,23*a,130,9,8.5),
                        (0,21.2*a,135,8.54,8.91),(0,20.1*a,138.6,6.9,7.2),
                        (0,19*a,140.7,3.91,4.67), (0,19*a,141,.1,.1)],40,24,9,.025)
        s.set("forearm."+side)
        s.loft("Frock",[(2,30.5*a,89.5,6.79,7.01),(2,30.33*a,93,6.9,7.25),
                        (1,29.2*a,99,7.57,7.34),(1,28.32*a,105.83,7.85,7.45),
                        (.45,27*a,110.43,7.54,7.3),(0,26.65*a,115,7.29,7)],40,20,11,.034)
        s.loft("Lapel",[(2,30.56*a,89,7.23,7.46),(2,30.06*a,94.6,7.41,7.78)],40)
        s.ring("Seam",94.61,7.3,7.75,.25,2,30.06*a)
        s.ring("Shirt",89.26,6.94,7.27,.66,2,30.56*a)
        for h in (91,94):
            s.oval("Button",(3.81,37.6*a,h),(.73,.54,.79))
        q=11*a
        s.set("thigh."+side)
        s.loft("Breeches",[(0,q,44,6.54,6.75),(.8,q,45,7.7,7.34),
                            (1,q,46,8.84,8.27),(1.4,q,47,9.02,8.21),
                            (1.93,q,51,9.88,8.63),(.4,q,56,9.1,8.7),
                            (0,q,64,10.2,9.56),(0,q,73,10.25,9.82),
                            (0,q*.93,84,10.52,10.42),(0,q*.87,93,10.33,10.35)],42,34,9,.047)
        s.set("shin."+side)
        s.loft("Breeches",[(0,q,36,6.7,6.4),(0,q,41,7.7,7.35),(.4,q,46,8.5,7.9),
                            (1.25,q,50,9.37,8.5),(0,q,55,7.44,7.7)],32,12,10,.03)
        s.loft("Boot",[(0,q,5,6.5,6.44),(0,q,11,6.81,6.52),(0,q,15,6.71,6.3),
                        (0,q,19,6.11,5.9),(0,q,28,7.46,6.6),(0,q,36,7.92,7.48),
                        (0,q,40,8.31,7.96)],38,27,9,.025)
        s.loft("Leather",[(0,q,35.6,8.33,7.97),(0,q,40.5,8.64,8.09)],38)
        s.ring("Binding",40.37,8.63,8.12,.49,0,q)
        for h in (13.5,16.67):
            s.ring("Leather",h,7.06,6.53,.69,0,q)
        s.oval("Button",(2.91,q+5.96*a,15.43),(.97,.76,1.52))
    s.set("pelvis")
    s.loft("Breeches",[(0,0,81,5.21,14),(0,0,85,10.2,19.67),
                        (0,0,93,11.78,18.02),(0,0,98,12,17.81)],36)
    gloves(s,(18,13,23,30.7,11,.92),"GF",0)
    s.paint("Glove","56637e","Glove")


def satchel(s):
    # Both sides of the leather sling travel over the right shoulder.
    s.set("chest")
    path=[(-6,27.1,91.9),(-.8,26.1,90.4),(7,22.25,90.3),(12.35,17.93,94.24),(14.93,9,104),(16,3,112),
          (16.36,-4,121),(15.06,-10.2,130),(11.77,-15.38,137.12),
          (6.94,-16.95,141.12),(0,-16.2,142.24),(-7.3,-15.75,140.3),
          (-13.03,-13.28,135.77),(-15.46,-7.49,125),(-15.8,-.62,114),
          (-16,6.33,105),(-17.27,9.72,98),(-19,12.13,92)]
    s.path("Leather",path,2.36,16,72,.23,Y)
    for sign in (-1,1):
        s.path("Saddle",[(x+(.38 if x>0 else -.38),y+1.97*sign,z) for x,y,z in path],
               .135,7,56)
    for x,y,z in [(14.66,10,103),(11.73,18.66,93),(-17.72,11,95)]:
        s.path("Button",[(x,y+2.56*cos(a),z+2.57*sin(a)) for a in np.linspace(0,tau,26)],.49)
    # A curved flap with paired brass buckles, visible from the back.
    s.set("pelvis",(-13.6,20.66,80.6),tilt(z=53))
    s.loft("Leather",[(-1,0,-11,9.86,3.34),(-1,0,-10,11.25,4.41),
                       (0,0,-5,12.03,5.18),(0,0,7,11.34,5.03),
                       (0,0,10,10.84,4.52),(0,0,10.36,10.18,2.2)],40,19,4,-.08)
    for side in (-1,1):
        s.path("Leather",[(side*9.86,0,5),(side*10.61,0,10),(side*10,0,14)],1.5)
    s.loft("Saddle",[(0,2.83,.74,9.29,3.15),(0,2.64,2,10.44,3.92),
                      (0,1.64,8.24,11.22,4.43),(0,0,10.02,10.63,4.87),
                      (0,0,10.65,9.33,.11)],38,15)
    for sign in (-1,1):
        u=sign*5.12
        s.path("Leather",[(u,4.91,-6),(u,5.43,-2.34),(u,6.15,3),(u,5.77,8)],
               1.29,12,14,.37,X)
        s.path("Button",[(u+1.29*cos(t),6.07,1.37*sin(t)) for t in np.linspace(0,tau,20)],.32)
        s.oval("Button",(u,5.35,-4.2),(.42,.43,.42))


def outfit(s, source):
    for key, color, finish in [
        ("Felt","1c1c23","Broadcloth"),("Ribbon","38353c","Velvet"),
        ("Frock","383538","Broadcloth"),("Binding","201e21","Cord"),
        ("Lapel","28262b","Velvet"),("Seam","766256","Cord"),
        ("Shirt","ece1d5","Broadcloth"),("Waistcoat","28564c","Velvet"),
        ("Bottle","193d37","Cord"),("Cravat","1c191e","Velvet"),
        ("Silver","d3d3ce","Edge"),("Pewter","757a80","Steel"),
        ("Button","b88953","Brass"),("Breeches","90857b","Broadcloth"),
        ("Boot","3e2823","Hide"),("Leather","5c3829","Hide"),
        ("Piping","383538","Cord"),("Saddle","85563b","Hide")]:
        s.paint(key,color,finish)
    for (bone,mat),(p,f,_) in source.items():
        if bone.startswith("foot."):
            s.set(bone)
            s.add("Boot" if mat=="Hide" else "Pitch",p,f)
    millinery(s)
    sleeves_and_breeches(s)
    waistcoat(s)
    frock(s)
    satchel(s)
